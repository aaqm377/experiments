#!/usr/bin/env python3
"""Integrated experiment setup and plate-workbook generation for the main hub."""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import shutil
import tempfile
from dataclasses import dataclass
from datetime import datetime
from io import BytesIO
from itertools import combinations
from pathlib import Path
from typing import Iterable, Mapping, Sequence

import yaml
from openpyxl import load_workbook
from openpyxl.styles import PatternFill

from functions.data_import.plate_mapping import write_plate_map
from functions.experiment_records.plate_layouts import (
    plan_plate_layout,
    write_plate_layouts,
)
from functions.experiment_records.research_records import ensure_research_record

from .condition_planning import (
    load_condition_plan_from_note,
    normalize_condition_plan,
    write_condition_plan_to_note,
)
from .setup_persistence import SETUP_FILES, prune_setup_backups, same_setup
from .controller import EXPERIMENT_ROOT, PROJECT_ROOT, RunRecord, _is_within


REFERENCE_ROOT = PROJECT_ROOT / "functions" / "gen_template"
TEMPLATE_REFERENCE = REFERENCE_ROOT / "template_REF.xlsx"
PLATE_SETUP_REFERENCE = REFERENCE_ROOT / "plate_setup_REF.xlsx"
MASTER_CONFIG_REFERENCE = REFERENCE_ROOT / "master_config_REF.yaml"
GEN_TEMPLATE_INFO_NAME = "gen_template_info.yaml"

PLATE_GEOMETRIES = {
    6: (("A", "B"), 3),
    12: (("A", "B", "C"), 4),
    24: (("A", "B", "C", "D"), 6),
    48: (("A", "B", "C", "D", "E", "F"), 8),
    96: (("A", "B", "C", "D", "E", "F", "G", "H"), 12),
}
LAYOUT_FIELDS = (
    "condition",
    "reporter",
    "selection",
    "parameter_1",
    "parameter_1_value",
    "parameter_1_units",
    "parameter_2",
    "parameter_2_value",
    "parameter_2_units",
    "replicate",
    "control",
    "reference",
)
CONTROL_OPTIONS = ("", "negative", "positive", "experimental", "blank")
REFERENCE_OPTIONS = ("", "fold", "ref")
PLATE_TYPE_OPTIONS = ("Exposure", "Readout")
_SELECTION_BASE = ("cm", "kan", "amp", "spec")
SELECTION_OPTIONS = (
    "",
    "none",
    *(
        "/".join(values)
        for size in (1, 2, 3)
        for values in combinations(_SELECTION_BASE, size)
    ),
)
BASE_SELECTION_COLORS = {
    "cm": "#99ccff",
    "kan": "#fade57",
    "amp": "#fa5570",
    "spec": "#99fb86",
    "none": "#ffffff",
}
BLANK_PRESET = {
    "condition": "blank",
    "selection": "none",
    "parameter_1": "[parameter]",
    "parameter_1_value": "0",
    "parameter_1_units": "[unit]",
    "parameter_2": "[parameter]",
    "parameter_2_value": "0",
    "parameter_2_units": "[unit]",
    "control": None,
    "reference": "fold",
}
_RUN_NAME_PATTERN = re.compile(
    r"^(?P<date>\d{6})_(?P<family>.+)_r(?P<replicate>\d+)(?:_.+)?$"
)
_FAMILY_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")


@dataclass(frozen=True)
class ParsedRunName:
    run_date: str
    family: str
    replicate: int


@dataclass(frozen=True)
class SetupProposal:
    experiment_name: str
    run_date: str
    family: str
    replicate: int
    source_path: Path | None


@dataclass(frozen=True)
class SetupDraft:
    """Canonical setup state with one record per plate well."""

    experiment_name: str
    mode: str
    source_path: Path | None
    plate_format: int
    plate_types: tuple[str, ...]
    records: tuple[dict[str, object], ...]

    @property
    def num_plates(self) -> int:
        return len(self.plate_types)

    @property
    def fingerprint(self) -> str:
        encoded = json.dumps(
            self.to_spec(),
            sort_keys=True,
            default=str,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def to_spec(self) -> dict[str, object]:
        return {
            "metadata": {
                "experiment_name": self.experiment_name,
                "plate_format": self.plate_format,
                "num_plates": self.num_plates,
                "plate_types": {
                    index: plate_type
                    for index, plate_type in enumerate(self.plate_types, start=1)
                },
            },
            "layout_columns": ["plate", "well", "row", "col", *LAYOUT_FIELDS],
            "layout_records": [copy.deepcopy(record) for record in self.records],
        }


@dataclass(frozen=True)
class SheetPreview:
    name: str
    rows: tuple[dict[str, object], ...]
    fills: tuple[dict[str, str | None], ...]


@dataclass(frozen=True)
class SetupWorkbookPreview:
    workbook_path: Path
    sheets: tuple[SheetPreview, ...]
    draft_fingerprint: str


@dataclass(frozen=True)
class SetupSaveResult:
    run_path: Path
    files: tuple[Path, ...]
    cloned_from: Path | None
    overwritten: bool = False
    backup_path: Path | None = None
    unchanged: bool = False


@dataclass(frozen=True)
class WellEditorSelection:
    """Canonical selected-well data supplied to the reactive field editor."""

    available: bool
    targets: tuple[tuple[int, str], ...]
    values: Mapping[str, object]


def parse_run_name(name: str) -> ParsedRunName | None:
    match = _RUN_NAME_PATTERN.fullmatch(name.strip())
    if match is None:
        return None
    return ParsedRunName(
        run_date=match.group("date"),
        family=match.group("family"),
        replicate=int(match.group("replicate")),
    )


def validate_run_date(value: str) -> str:
    run_date = value.strip()
    try:
        datetime.strptime(run_date, "%y%m%d")
    except ValueError as exc:
        raise ValueError("Run date must be a real date in YYMMDD format.") from exc
    return run_date


def validate_family_name(value: str) -> str:
    family = value.strip().strip("_")
    if not family or not _FAMILY_PATTERN.fullmatch(family):
        raise ValueError(
            "Family names must start with a letter or number and use only "
            "letters, numbers, underscores, periods, or hyphens."
        )
    return family


def next_replicate_number(
    family: str,
    existing_names: Iterable[str],
) -> int:
    normalized = validate_family_name(family).casefold()
    replicates = [
        parsed.replicate
        for name in existing_names
        if (parsed := parse_run_name(name)) is not None
        and parsed.family.casefold() == normalized
    ]
    return max(replicates, default=0) + 1


def propose_setup(
    *,
    mode: str,
    run_date: str,
    family: str,
    existing_runs: Iterable[RunRecord | str | Path],
    source_run: RunRecord | str | Path | None = None,
) -> SetupProposal:
    date_value = validate_run_date(run_date)
    names = [
        run.name if isinstance(run, RunRecord) else Path(run).name
        for run in existing_runs
    ]
    source_path = None
    if mode == "clone":
        if source_run is None:
            raise ValueError("Choose a previous experiment family to clone.")
        source_path = (
            source_run.path
            if isinstance(source_run, RunRecord)
            else Path(source_run).expanduser().resolve()
        )
        parsed_source = parse_run_name(source_path.name)
        source_family = parsed_source.family if parsed_source else ""
        family_value = validate_family_name(family or source_family)
    elif mode == "new":
        family_value = validate_family_name(family)
    else:
        raise ValueError(f"Unknown setup mode: {mode}")
    replicate = next_replicate_number(family_value, names)
    return SetupProposal(
        experiment_name=f"{date_value}_{family_value}_r{replicate}",
        run_date=date_value,
        family=family_value,
        replicate=replicate,
        source_path=source_path,
    )


def _blank_records(plate_format: int, num_plates: int) -> tuple[dict, ...]:
    if plate_format not in PLATE_GEOMETRIES:
        raise ValueError(f"Unsupported plate format: {plate_format}")
    if not 1 <= num_plates <= 8:
        raise ValueError("Number of plates must be between 1 and 8.")
    rows, num_columns = PLATE_GEOMETRIES[plate_format]
    records = []
    for plate in range(1, num_plates + 1):
        for row in rows:
            for column in range(1, num_columns + 1):
                record = {
                    "plate": plate,
                    "well": f"{row}{column}",
                    "row": row,
                    "col": column,
                }
                record.update({field: None for field in LAYOUT_FIELDS})
                records.append(record)
    return tuple(records)


def create_setup_draft(
    proposal: SetupProposal,
    *,
    plate_format: int = 96,
    num_plates: int = 1,
    default_plate_type: str = "Readout",
) -> SetupDraft:
    if proposal.source_path is not None:
        return clone_setup_draft(proposal)
    if default_plate_type not in PLATE_TYPE_OPTIONS:
        raise ValueError(f"Unsupported plate type: {default_plate_type}")
    return SetupDraft(
        experiment_name=proposal.experiment_name,
        mode="new",
        source_path=None,
        plate_format=plate_format,
        plate_types=tuple(default_plate_type for _ in range(num_plates)),
        records=_blank_records(plate_format, num_plates),
    )


def _canonical_record(record: Mapping[str, object]) -> dict[str, object]:
    aliases = {
        "inducer_1": "parameter_1",
        "inducer_1_value": "parameter_1_value",
        "inducer_1_concentration": "parameter_1_value",
        "inducer_1_units": "parameter_1_units",
        "inducer_2": "parameter_2",
        "inducer_2_value": "parameter_2_value",
        "inducer_2_concentration": "parameter_2_value",
        "inducer_2_units": "parameter_2_units",
    }
    normalized = dict(record)
    for old, new in aliases.items():
        if new not in normalized and old in normalized:
            normalized[new] = normalized[old]
    result = {
        "plate": int(normalized["plate"]),
        "well": str(normalized["well"]).upper(),
        "row": str(normalized["row"]).upper(),
        "col": int(normalized["col"]),
    }
    for field in LAYOUT_FIELDS:
        value = normalized.get(field)
        result[field] = None if value == "" else value
    return result


def _load_setup_draft(
    source_path: Path,
    *,
    experiment_name: str,
    mode: str,
) -> SetupDraft:
    info_path = source_path / GEN_TEMPLATE_INFO_NAME
    if not info_path.is_file():
        raise FileNotFoundError(f"Source run has no {GEN_TEMPLATE_INFO_NAME}: {info_path}")
    loaded = yaml.safe_load(info_path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict):
        raise ValueError(f"Invalid setup metadata in {info_path}")
    metadata = loaded.get("metadata", {})
    records = loaded.get("layout_records", [])
    if not isinstance(metadata, dict) or not isinstance(records, list):
        raise ValueError(f"Invalid setup metadata in {info_path}")
    plate_format = int(metadata.get("plate_format", 96))
    num_plates = int(metadata.get("num_plates", 1))
    plate_types_data = metadata.get("plate_types", {})
    if not isinstance(plate_types_data, dict):
        plate_types_data = {}
    plate_types = tuple(
        str(plate_types_data.get(plate, plate_types_data.get(str(plate), "Exposure")))
        for plate in range(1, num_plates + 1)
    )
    canonical = {
        (int(record["plate"]), str(record["well"]).upper()): _canonical_record(record)
        for record in records
        if isinstance(record, dict) and record.get("plate") and record.get("well")
    }
    completed = []
    for blank in _blank_records(plate_format, num_plates):
        completed.append(canonical.get((blank["plate"], blank["well"]), blank))
    return SetupDraft(
        experiment_name=experiment_name,
        mode=mode,
        source_path=source_path.resolve(),
        plate_format=plate_format,
        plate_types=plate_types,
        records=tuple(completed),
    )


def clone_setup_draft(proposal: SetupProposal) -> SetupDraft:
    if proposal.source_path is None:
        raise ValueError("Clone proposals require a source run.")
    return _load_setup_draft(
        proposal.source_path,
        experiment_name=proposal.experiment_name,
        mode="clone",
    )


def load_existing_setup_draft(
    run: RunRecord | str | Path,
    *,
    experiment_root: str | Path = EXPERIMENT_ROOT,
) -> SetupDraft:
    """Load a run's persisted plate layout for safe in-place editing."""
    run_path = (
        run.path if isinstance(run, RunRecord) else Path(run).expanduser().resolve()
    )
    root = Path(experiment_root).expanduser().resolve()
    if not _is_within(run_path, root):
        raise ValueError(f"Run folder is outside the experiment root: {run_path}")
    if not run_path.is_dir():
        raise FileNotFoundError(f"Run folder not found: {run_path}")
    config_path = run_path / "master_config.yaml"
    if not config_path.is_file():
        raise FileNotFoundError(f"Run has no master_config.yaml: {config_path}")
    return _load_setup_draft(
        run_path,
        experiment_name=run_path.name,
        mode="edit",
    )


def load_existing_master_config(
    run: RunRecord | str | Path,
    *,
    experiment_root: str | Path = EXPERIMENT_ROOT,
) -> str:
    """Read an editable run's configuration after enforcing the run root."""
    draft = load_existing_setup_draft(run, experiment_root=experiment_root)
    config_path = draft.source_path / "master_config.yaml"
    return config_path.read_text(encoding="utf-8")


def resize_setup_plates(
    draft: SetupDraft,
    num_plates: int,
    *,
    default_plate_type: str = "Exposure",
) -> SetupDraft:
    """Resize a draft, preserving retained plates and adding blank trailing plates."""
    requested = int(num_plates)
    if not 1 <= requested <= 8:
        raise ValueError("Number of plates must be between 1 and 8.")
    if default_plate_type not in PLATE_TYPE_OPTIONS:
        raise ValueError(f"Unsupported plate type: {default_plate_type}")
    if requested == draft.num_plates:
        return draft

    plate_types = list(draft.plate_types[:requested])
    plate_types.extend(
        default_plate_type for _ in range(requested - len(plate_types))
    )
    existing = {
        (int(record["plate"]), str(record["well"]).upper()): copy.deepcopy(record)
        for record in draft.records
        if int(record["plate"]) <= requested
    }
    records = tuple(
        existing.get((blank["plate"], blank["well"]), blank)
        for blank in _blank_records(draft.plate_format, requested)
    )
    return SetupDraft(
        experiment_name=draft.experiment_name,
        mode=draft.mode,
        source_path=draft.source_path,
        plate_format=draft.plate_format,
        plate_types=tuple(plate_types),
        records=records,
    )


def remove_setup_plate(draft: SetupDraft, plate: int) -> SetupDraft:
    """Remove one plate and renumber later plates without changing their wells."""
    requested = int(plate)
    if draft.num_plates <= 1:
        raise ValueError("A layout must contain at least one plate.")
    if not 1 <= requested <= draft.num_plates:
        raise ValueError(f"Plate {requested} is outside this layout.")

    plate_types = tuple(
        plate_type
        for index, plate_type in enumerate(draft.plate_types, start=1)
        if index != requested
    )
    records = []
    for source in draft.records:
        source_plate = int(source["plate"])
        if source_plate == requested:
            continue
        record = copy.deepcopy(source)
        if source_plate > requested:
            record["plate"] = source_plate - 1
        records.append(record)
    return SetupDraft(
        experiment_name=draft.experiment_name,
        mode=draft.mode,
        source_path=draft.source_path,
        plate_format=draft.plate_format,
        plate_types=plate_types,
        records=tuple(records),
    )


def _normalize_value(value: object) -> object:
    if isinstance(value, str):
        stripped = value.strip()
        return stripped if stripped else None
    return value


def apply_well_values(
    draft: SetupDraft,
    wells: Iterable[tuple[int, str]],
    values: Mapping[str, object],
) -> SetupDraft:
    targets = {(int(plate), str(well).upper()) for plate, well in wells}
    if not targets:
        raise ValueError("Select one or more plate wells first.")
    invalid_fields = set(values) - set(LAYOUT_FIELDS)
    if invalid_fields:
        raise ValueError(f"Unknown layout fields: {sorted(invalid_fields)}")
    normalized_values = {
        field: _normalize_value(value)
        for field, value in values.items()
    }
    records = []
    found = set()
    for source in draft.records:
        record = copy.deepcopy(source)
        key = (int(record["plate"]), str(record["well"]).upper())
        if key in targets:
            record.update(normalized_values)
            found.add(key)
        records.append(record)
    missing = targets - found
    if missing:
        raise ValueError(f"Selected wells are outside this layout: {sorted(missing)}")
    return SetupDraft(
        experiment_name=draft.experiment_name,
        mode=draft.mode,
        source_path=draft.source_path,
        plate_format=draft.plate_format,
        plate_types=draft.plate_types,
        records=tuple(records),
    )


def clear_wells(
    draft: SetupDraft,
    wells: Iterable[tuple[int, str]],
) -> SetupDraft:
    return apply_well_values(
        draft,
        wells,
        {field: None for field in LAYOUT_FIELDS},
    )


def set_plate_type(
    draft: SetupDraft,
    plate: int,
    plate_type: str,
) -> SetupDraft:
    if not 1 <= plate <= draft.num_plates:
        raise ValueError(f"Plate {plate} is outside this layout.")
    if plate_type not in PLATE_TYPE_OPTIONS:
        raise ValueError(f"Unsupported plate type: {plate_type}")
    plate_types = list(draft.plate_types)
    plate_types[plate - 1] = plate_type
    return SetupDraft(
        experiment_name=draft.experiment_name,
        mode=draft.mode,
        source_path=draft.source_path,
        plate_format=draft.plate_format,
        plate_types=tuple(plate_types),
        records=draft.records,
    )


def _is_present(value: object) -> bool:
    return value is not None and (not isinstance(value, str) or bool(value.strip()))


def plate_setup_cell_text(record: Mapping[str, object]) -> str | None:
    lines = []
    if _is_present(record.get("condition")):
        lines.append(str(record["condition"]))
    reporter_selection = [
        str(record[field])
        for field in ("reporter", "selection")
        if _is_present(record.get(field))
    ]
    if reporter_selection:
        lines.append(", ".join(reporter_selection))
    for index in (1, 2):
        name = record.get(f"parameter_{index}")
        value = record.get(f"parameter_{index}_value")
        units = record.get(f"parameter_{index}_units")
        if not _is_present(name):
            continue
        value_units = " ".join(
            str(item) for item in (value, units) if _is_present(item)
        )
        lines.append(f"{name} ({value_units})" if value_units else str(name))
    if _is_present(record.get("control")):
        lines.append(str(record["control"]))
    return "\n".join(lines) if lines else None


def plate_grid_rows(draft: SetupDraft, plate: int) -> list[dict[str, str]]:
    if not 1 <= plate <= draft.num_plates:
        raise ValueError(f"Plate {plate} is outside this layout.")
    rows, num_columns = PLATE_GEOMETRIES[draft.plate_format]
    by_well = {
        str(record["well"]): record
        for record in draft.records
        if int(record["plate"]) == plate
    }
    output = []
    for row in rows:
        row_data = {"Row": row}
        for column in range(1, num_columns + 1):
            well = f"{row}{column}"
            text = _plate_editor_cell_text(by_well[well])
            row_data[str(column)] = text or well
        output.append(row_data)
    return output


def _plate_editor_cell_text(record: Mapping[str, object]) -> str | None:
    """Append within-plate replicate identity without changing workbook labels."""
    text = plate_setup_cell_text(record)
    replicate = record.get("replicate")
    if not _is_present(replicate):
        return text
    if isinstance(replicate, float) and replicate.is_integer():
        replicate = int(replicate)
    replicate_line = f"Rep{str(replicate).strip()}"
    return f"{text}\n{replicate_line}" if text else replicate_line


def plate_widget_cells(
    draft: SetupDraft,
    plate: int,
) -> list[dict[str, object]]:
    """Return compact, color-aware cell records for the drag-selection widget."""
    if not 1 <= plate <= draft.num_plates:
        raise ValueError(f"Plate {plate} is outside this layout.")
    output = []
    for record in draft.records:
        if int(record["plate"]) != plate:
            continue
        well = str(record["well"])
        text = _plate_editor_cell_text(record)
        output.append(
            {
                "well": well,
                "text": text or well,
                "summary": f"{well}: {text}" if text else f"{well}: empty",
                "color": _selection_color(record.get("selection")),
            }
        )
    return output


def selected_well_targets(
    selected_wells: Sequence[str],
    *,
    plate: int,
    plate_format: int,
) -> tuple[tuple[int, str], ...]:
    """Convert widget well IDs into validated canonical plate/well targets."""
    rows, num_columns = PLATE_GEOMETRIES[plate_format]
    valid = {
        f"{row}{column}"
        for row in rows
        for column in range(1, num_columns + 1)
    }
    targets = []
    for well in selected_wells:
        normalized = str(well).strip().upper()
        if normalized in valid:
            targets.append((plate, normalized))
    return tuple(dict.fromkeys(targets))


def selected_well_values(
    draft: SetupDraft,
    wells: Sequence[tuple[int, str]],
) -> dict[str, object]:
    """Return values for one well, or common values shared by many wells."""
    targets = {(int(plate), str(well).upper()) for plate, well in wells}
    records = [
        record
        for record in draft.records
        if (int(record["plate"]), str(record["well"]).upper()) in targets
    ]
    if not records:
        return {field: None for field in LAYOUT_FIELDS}
    return {
        field: (
            records[0].get(field)
            if all(record.get(field) == records[0].get(field) for record in records)
            else None
        )
        for field in LAYOUT_FIELDS
    }


def prepare_well_editor_selection(
    draft: SetupDraft | None,
    selected_wells: Sequence[str],
    *,
    plate: int,
) -> WellEditorSelection:
    """Resolve widget selection into the values shown by the well editor."""
    if draft is None:
        return WellEditorSelection(
            available=False,
            targets=(),
            values={},
        )
    targets = (
        selected_well_targets(
            selected_wells,
            plate=plate,
            plate_format=draft.plate_format,
        )
        if selected_wells
        else ()
    )
    return WellEditorSelection(
        available=True,
        targets=targets,
        values=selected_well_values(draft, targets) if targets else {},
    )


def build_layout_clipboard(
    draft: SetupDraft,
    wells: Sequence[tuple[int, str]],
) -> dict[str, object]:
    """Copy one well or a rectangular/sparse block using gen_template semantics."""
    targets = tuple(
        dict.fromkeys(
            (int(plate), str(well).upper())
            for plate, well in wells
        )
    )
    if not targets:
        raise ValueError("Select one or more wells to copy.")
    source_plate = targets[0][0]
    if any(plate != source_plate for plate, _ in targets):
        raise ValueError("Copied wells must come from one plate.")
    rows, num_columns = PLATE_GEOMETRIES[draft.plate_format]
    by_target = {
        (int(record["plate"]), str(record["well"]).upper()): record
        for record in draft.records
    }
    indexed = []
    for plate, well in targets:
        record = by_target.get((plate, well))
        if record is None:
            raise ValueError(f"Well P{plate}:{well} is outside this layout.")
        row = str(record["row"])
        column = int(record["col"])
        if row not in rows or not 1 <= column <= num_columns:
            raise ValueError(f"Well P{plate}:{well} is outside this layout.")
        indexed.append((plate, well, rows.index(row), column - 1, record))
    if len(indexed) == 1:
        plate, well, _, _, record = indexed[0]
        return {
            "mode": "single",
            "source_plate": plate,
            "source_well": well,
            "values": {
                field: copy.deepcopy(record.get(field))
                for field in LAYOUT_FIELDS
            },
        }
    min_row = min(item[2] for item in indexed)
    min_column = min(item[3] for item in indexed)
    return {
        "mode": "block",
        "source_plate": source_plate,
        "source_anchor": f"{rows[min_row]}{min_column + 1}",
        "cells": [
            {
                "row_offset": row_index - min_row,
                "column_offset": column_index - min_column,
                "source_well": well,
                "values": {
                    field: copy.deepcopy(record.get(field))
                    for field in LAYOUT_FIELDS
                },
            }
            for _, well, row_index, column_index, record in sorted(
                indexed,
                key=lambda item: (item[2], item[3]),
            )
        ],
    }


def paste_layout_clipboard(
    draft: SetupDraft,
    destination_wells: Sequence[tuple[int, str]],
    clipboard: Mapping[str, object],
) -> tuple[SetupDraft, int]:
    """Paste a single well into many targets or a copied block from one anchor."""
    destinations = tuple(
        dict.fromkeys(
            (int(plate), str(well).upper())
            for plate, well in destination_wells
        )
    )
    if not destinations:
        raise ValueError("Select one or more destination wells.")
    mode = clipboard.get("mode")
    if mode == "single":
        values = clipboard.get("values")
        if not isinstance(values, Mapping):
            raise ValueError("The copied well has no layout values.")
        return apply_well_values(draft, destinations, values), len(destinations)
    if mode != "block":
        raise ValueError("Copy one or more wells before pasting.")
    if len(destinations) != 1:
        raise ValueError(
            "For a copied block, select exactly one destination anchor well."
        )
    destination_plate, destination_anchor = destinations[0]
    rows, num_columns = PLATE_GEOMETRIES[draft.plate_format]
    anchor_record = next(
        (
            record
            for record in draft.records
            if int(record["plate"]) == destination_plate
            and str(record["well"]).upper() == destination_anchor
        ),
        None,
    )
    if anchor_record is None:
        raise ValueError(
            f"Destination P{destination_plate}:{destination_anchor} is outside "
            "this layout."
        )
    anchor_row = rows.index(str(anchor_record["row"]))
    anchor_column = int(anchor_record["col"]) - 1
    cells = clipboard.get("cells")
    if not isinstance(cells, Sequence):
        raise ValueError("The copied block has no layout values.")
    updates = []
    for cell in cells:
        if not isinstance(cell, Mapping):
            raise ValueError("The copied block contains invalid cell data.")
        row_index = anchor_row + int(cell.get("row_offset", 0))
        column_index = anchor_column + int(cell.get("column_offset", 0))
        if not 0 <= row_index < len(rows) or not 0 <= column_index < num_columns:
            raise ValueError("The copied block would extend outside the plate.")
        values = cell.get("values")
        if not isinstance(values, Mapping):
            raise ValueError("The copied block contains a cell with no values.")
        updates.append(
            (
                (destination_plate, f"{rows[row_index]}{column_index + 1}"),
                values,
            )
        )
    updated = draft
    for target, values in updates:
        updated = apply_well_values(updated, [target], values)
    return updated, len(updates)


def selected_cells_to_wells(
    cells: Sequence[object],
    *,
    plate: int,
    plate_format: int,
) -> tuple[tuple[int, str], ...]:
    rows, num_columns = PLATE_GEOMETRIES[plate_format]
    wells = []
    for cell in cells:
        row_index = getattr(cell, "row", None)
        column = getattr(cell, "column", None)
        if isinstance(cell, dict):
            row_index = cell.get("row", row_index)
            column = cell.get("column", column)
        if column == "Row":
            continue
        try:
            row = rows[int(row_index)]
            column_number = int(str(column))
        except (TypeError, ValueError, IndexError):
            continue
        if 1 <= column_number <= num_columns:
            wells.append((plate, f"{row}{column_number}"))
    return tuple(dict.fromkeys(wells))


def _selection_color(selection: object) -> str | None:
    if not _is_present(selection):
        return None
    value = str(selection).strip().lower()
    if value == "none":
        return BASE_SELECTION_COLORS["none"]
    colors = [
        BASE_SELECTION_COLORS[token]
        for token in value.split("/")
        if token in BASE_SELECTION_COLORS
    ]
    if not colors:
        return None
    channels = [
        tuple(int(color[index : index + 2], 16) for index in (1, 3, 5))
        for color in colors
    ]
    averaged = tuple(round(sum(values) / len(values)) for values in zip(*channels))
    return "#" + "".join(f"{value:02x}" for value in averaged)


def _copy_references(target: Path, config_source: Path | None) -> None:
    for reference in (TEMPLATE_REFERENCE, PLATE_SETUP_REFERENCE, MASTER_CONFIG_REFERENCE):
        if not reference.is_file():
            raise FileNotFoundError(f"Missing setup reference: {reference}")
    shutil.copy2(TEMPLATE_REFERENCE, target / "template.xlsx")
    shutil.copy2(PLATE_SETUP_REFERENCE, target / "plate_setup.xlsx")
    config_template = (
        config_source
        if config_source is not None and config_source.is_file()
        else MASTER_CONFIG_REFERENCE
    )
    config_text = config_template.read_text(encoding="utf-8")
    replacement = f"data_file: {target.name}.xlsx"
    if re.search(r"(?m)^data_file\s*:", config_text):
        config_text = re.sub(
            r"(?m)^data_file\s*:.*$",
            replacement,
            config_text,
            count=1,
        )
    else:
        config_text = replacement + "\n" + config_text
    (target / "master_config.yaml").write_text(config_text, encoding="utf-8")


def _write_template(target: Path, draft: SetupDraft) -> None:
    workbook_path = target / "template.xlsx"
    workbook = load_workbook(BytesIO(workbook_path.read_bytes()))
    if "Sheet1" not in workbook.sheetnames:
        raise KeyError(f"Expected Sheet1 in {workbook_path}")
    base_sheet = workbook["Sheet1"]
    for plate in range(2, draft.num_plates + 1):
        sheet_name = f"Sheet{plate}"
        if sheet_name not in workbook.sheetnames:
            copied = workbook.copy_worksheet(base_sheet)
            copied.title = sheet_name
    for plate in range(1, draft.num_plates + 1):
        worksheet = workbook[f"Sheet{plate}"]
        by_well = {
            str(record["well"]): record
            for record in draft.records
            if int(record["plate"]) == plate
        }
        for row_index in range(2, worksheet.max_row + 1):
            well = worksheet.cell(row=row_index, column=1).value
            if well not in by_well:
                continue
            record = by_well[well]
            for column_index, field in enumerate(LAYOUT_FIELDS, start=2):
                value = record.get(field)
                if not _is_present(value) and field in {"parameter_1", "parameter_2"}:
                    value = "[parameter]"
                elif not _is_present(value) and field in {
                    "parameter_1_value",
                    "parameter_2_value",
                }:
                    value = "0"
                elif not _is_present(value) and field in {
                    "parameter_1_units",
                    "parameter_2_units",
                }:
                    value = "[unit]"
                worksheet.cell(row=row_index, column=column_index).value = value
    write_plate_map(workbook, draft.plate_types)
    workbook.save(workbook_path)
    workbook.close()


def _write_plate_setup(target: Path, draft: SetupDraft) -> None:
    workbook_path = target / "plate_setup.xlsx"
    workbook = load_workbook(BytesIO(workbook_path.read_bytes()))
    if "Use" not in workbook.sheetnames:
        raise KeyError(f"Expected Use in {workbook_path}")
    base_sheet = workbook["Use"]
    rows, num_columns = PLATE_GEOMETRIES[draft.plate_format]
    type_counts: dict[str, int] = {}
    for plate, plate_type in enumerate(draft.plate_types, start=1):
        type_counts[plate_type] = type_counts.get(plate_type, 0) + 1
        type_index = type_counts[plate_type]
        worksheet = workbook.copy_worksheet(base_sheet)
        worksheet.title = f"{plate_type} #{type_index}"
        worksheet.cell(row=1, column=2).value = f"{plate_type} Plate #{type_index}"
        by_well = {
            str(record["well"]): record
            for record in draft.records
            if int(record["plate"]) == plate
        }
        row_indices = {
            str(worksheet.cell(row=index, column=1).value).strip().upper(): index
            for index in range(1, worksheet.max_row + 1)
            if str(worksheet.cell(row=index, column=1).value).strip().upper() in rows
        }
        for row in rows:
            for column in range(1, num_columns + 1):
                well = f"{row}{column}"
                cell = worksheet.cell(
                    row=row_indices[row],
                    column=column + 1,
                )
                record = by_well[well]
                cell.value = plate_setup_cell_text(record)
                color = _selection_color(record.get("selection"))
                if color:
                    argb = "FF" + color.lstrip("#").upper()
                    cell.fill = PatternFill(
                        fill_type="solid",
                        start_color=argb,
                        end_color=argb,
                    )
    workbook.remove(base_sheet)
    workbook.save(workbook_path)
    workbook.close()


def _write_spec(target: Path, draft: SetupDraft) -> None:
    (target / GEN_TEMPLATE_INFO_NAME).write_text(
        yaml.safe_dump(draft.to_spec(), sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )


def _materialize(
    target: Path,
    draft: SetupDraft,
    *,
    master_config_text: str | None = None,
) -> tuple[Path, ...]:
    target.mkdir(parents=True, exist_ok=False)
    (target / "raw_data").mkdir()
    config_source = (
        draft.source_path / "master_config.yaml"
        if draft.source_path is not None
        else None
    )
    _copy_references(target, config_source)
    if master_config_text is not None:
        (target / "master_config.yaml").write_text(
            master_config_text,
            encoding="utf-8",
        )
    _write_template(target, draft)
    _write_plate_setup(target, draft)
    _write_spec(target, draft)
    return tuple(
        target / name
        for name in (
            "template.xlsx",
            "plate_setup.xlsx",
            "master_config.yaml",
            GEN_TEMPLATE_INFO_NAME,
        )
    )


def _read_plate_setup_preview(
    workbook_path: Path,
    draft: SetupDraft,
) -> tuple[SheetPreview, ...]:
    workbook = load_workbook(
        BytesIO(workbook_path.read_bytes()),
        data_only=True,
    )
    rows, num_columns = PLATE_GEOMETRIES[draft.plate_format]
    previews = []
    for worksheet in workbook.worksheets:
        row_indices = {
            str(worksheet.cell(row=index, column=1).value).strip().upper(): index
            for index in range(1, worksheet.max_row + 1)
            if str(worksheet.cell(row=index, column=1).value).strip().upper() in rows
        }
        table_rows = []
        table_fills = []
        for row in rows:
            values = {"Row": row}
            fills: dict[str, str | None] = {"Row": None}
            for column in range(1, num_columns + 1):
                cell = worksheet.cell(
                    row=row_indices[row],
                    column=column + 1,
                )
                value = cell.value
                values[str(column)] = value or ""
                color = None
                if cell.fill.fill_type == "solid":
                    rgb = cell.fill.fgColor.rgb
                    if isinstance(rgb, str) and len(rgb) in {6, 8}:
                        color = "#" + rgb[-6:]
                fills[str(column)] = color
            table_rows.append(values)
            table_fills.append(fills)
        previews.append(
            SheetPreview(
                worksheet.title,
                tuple(table_rows),
                tuple(table_fills),
            )
        )
    workbook.close()
    return tuple(previews)


def build_plate_setup_preview(
    draft: SetupDraft,
    *,
    preview_root: str | Path | None = None,
) -> SetupWorkbookPreview:
    root = (
        Path(preview_root).expanduser().resolve()
        if preview_root is not None
        else Path(tempfile.mkdtemp(prefix="main-hub-setup-preview-"))
    )
    root.mkdir(parents=True, exist_ok=True)
    target = root / draft.experiment_name
    _materialize(target, draft)
    workbook_path = target / "plate_setup.xlsx"
    return SetupWorkbookPreview(
        workbook_path=workbook_path.resolve(),
        sheets=_read_plate_setup_preview(workbook_path, draft),
        draft_fingerprint=draft.fingerprint,
    )


def save_integrated_setup(
    draft: SetupDraft,
    *,
    experiment_root: str | Path = EXPERIMENT_ROOT,
    master_config_text: str | None = None,
    condition_plan_rows: object | None = None,
    overwrite_existing: bool = False,
) -> SetupSaveResult:
    root = Path(experiment_root).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    target = root / draft.experiment_name
    if not _is_within(target, root):
        raise ValueError(f"Target folder is outside the experiment root: {target}")
    is_edit = draft.mode == "edit"
    if target.exists() and not is_edit:
        raise FileExistsError(
            f"Experiment folder already exists: {target}. Choose another family, "
            "date, or replicate."
        )
    if is_edit:
        source = draft.source_path.resolve() if draft.source_path else None
        if source != target:
            raise ValueError("Edit drafts may only overwrite their original run folder.")
        if not target.is_dir():
            raise FileNotFoundError(f"Run folder not found: {target}")
        if not overwrite_existing:
            raise FileExistsError(
                "Editing an existing run requires explicit overwrite confirmation."
            )
    elif overwrite_existing:
        raise ValueError("Only an edit draft may overwrite an existing run.")
    if master_config_text is not None:
        try:
            parsed_config = yaml.safe_load(master_config_text)
        except yaml.YAMLError as exc:
            raise ValueError(f"Invalid master_config.yaml: {exc}") from exc
        if not isinstance(parsed_config, dict):
            raise ValueError("master_config.yaml must contain one top-level mapping.")
        expected_data_file = f"{draft.experiment_name}.xlsx"
        if parsed_config.get("data_file") != expected_data_file:
            raise ValueError(
                f"master_config.yaml must use data_file: {expected_data_file}"
            )

    note_path = target / f"{draft.experiment_name}.md"
    old_plan = (
        load_condition_plan_from_note(note_path)
        if is_edit and note_path.is_file() else ()
    )
    requested_plan = normalize_condition_plan(condition_plan_rows)
    plan_changed = bool(requested_plan) and requested_plan != old_plan
    setup_changed = True
    temporary = Path(
        tempfile.mkdtemp(
            prefix=f".{draft.experiment_name}.",
            dir=root,
        )
    )
    staged = temporary / draft.experiment_name
    backup_path = None
    try:
        staged_files = _materialize(
            staged,
            draft,
            master_config_text=master_config_text,
        )
        setup_changed = not is_edit or not same_setup(target, staged)
        if not is_edit:
            os.replace(staged, target)
        elif setup_changed or plan_changed:
            backup_path = target / "setup_backups" / datetime.now().strftime(
                "%Y%m%d-%H%M%S-%f"
            )
            backup_path.mkdir(parents=True)
            filenames = tuple(path.name for path in staged_files)
            for name in filenames:
                current = target / name
                if current.is_file():
                    shutil.copy2(current, backup_path / name)
            (backup_path / "condition_plan.json").write_text(
                json.dumps(old_plan, indent=2) + "\n", encoding="utf-8"
            )
            replaced: list[str] = []
            try:
                for name in filenames if setup_changed else ():
                    current = target / name
                    os.replace(staged / name, current)
                    replaced.append(name)
            except Exception:
                for name in replaced:
                    backup = backup_path / name
                    if backup.is_file():
                        shutil.copy2(backup, target / name)
                    else:
                        (target / name).unlink(missing_ok=True)
                raise
        else:
            setup_changed = False
    finally:
        shutil.rmtree(temporary, ignore_errors=True)
    if is_edit and not setup_changed and not plan_changed:
        prune_setup_backups(target)
        return SetupSaveResult(
            run_path=target, files=tuple(target / name for name in SETUP_FILES),
            cloned_from=draft.source_path, overwritten=False, unchanged=True,
        )
    record_plan = ensure_research_record(target)
    if condition_plan_rows is not None:
        write_condition_plan_to_note(
            record_plan.note_path,
            condition_plan_rows,
        )
    plate_plan = plan_plate_layout(
        record_plan.note_path,
        check_files=not is_edit,
    )
    write_plate_layouts(
        [plate_plan],
        force=plate_plan.csv_path.exists(),
    )
    record_files = [record_plan.note_path, plate_plan.csv_path]
    manifest_path = target / "evidence" / "manifest.yaml"
    if manifest_path.is_file():
        record_files.append(manifest_path)
    if is_edit:
        prune_setup_backups(target)
    return SetupSaveResult(
        run_path=target.resolve(),
        files=tuple(
            (target / name).resolve()
            for name in (
                "template.xlsx",
                "plate_setup.xlsx",
                "master_config.yaml",
                GEN_TEMPLATE_INFO_NAME,
            )
        )
        + tuple(path.resolve() for path in record_files),
        cloned_from=draft.source_path,
        overwritten=is_edit,
        backup_path=backup_path.resolve() if backup_path else None,
    )
