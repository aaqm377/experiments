"""Generate normalized plate-layout CSV files and Markdown summaries.

The workbook remains authoritative. Newer `gen_template_info.yaml` records add
semantic fields when they agree with, or can be reconciled to, the rendered
workbook cells. Older workbooks retain their exact cell text and expose any
unparsed lines explicitly rather than guessing.
"""

from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import io
import json
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping

import yaml
from openpyxl import load_workbook
from openpyxl.styles.colors import COLOR_INDEX

from .migrate_obsidian import MigrationError
from .plate_contract import (
    PLATE_LAYOUT_CSV_FIELDS,
    PLATE_LAYOUT_HASH_MARKER_TEMPLATE,
    PLATE_LAYOUT_SCHEMA_VERSION,
)
from .validation import (
    PLATE_END_MARKER,
    PLATE_START_MARKER,
    _sha256,
    _split_frontmatter,
    validate_experiment_note,
)


SEMANTIC_FIELDS = (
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
PLATE_GEOMETRIES = {
    6: (("A", "B"), 3),
    12: (("A", "B", "C"), 4),
    24: (("A", "B", "C", "D"), 6),
    48: (("A", "B", "C", "D", "E", "F"), 8),
    96: (("A", "B", "C", "D", "E", "F", "G", "H"), 12),
}
CONTROL_VALUES = {"negative", "positive", "experimental", "blank"}
PARAMETER_LINE = re.compile(r"^(?P<name>.+?) \((?P<value_units>.*)\)$")
PLATE_TYPE = re.compile(r"\b(Exposure|Readout)\b", re.IGNORECASE)


@dataclass(frozen=True)
class WorkbookCell:
    """One physical well discovered in a workbook plate block."""

    plate: int
    plate_name: str
    plate_type: str
    source_sheet: str
    source_block: int
    well: str
    row: str
    column: int
    source_text: str
    source_fill_color: str


@dataclass(frozen=True)
class PlateLayoutPlan:
    """Rendered Stage 4 artifacts for one run-local note."""

    note_path: Path
    csv_path: Path
    csv_text: str
    note_text: str
    row_count: int
    occupied_count: int
    plate_count: int
    semantic_counts: tuple[tuple[str, int], ...]


def _clean(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str):
        stripped = value.strip()
        return stripped or None
    return value


def _text(value: Any) -> str:
    cleaned = _clean(value)
    return "" if cleaned is None else str(cleaned)


def _cell_fill_hex(cell: Any) -> str:
    fill = cell.fill
    if fill is None or fill.fill_type != "solid":
        return ""
    color = fill.fgColor
    raw_color: str | None = None
    if color.type == "rgb" and color.rgb:
        raw_color = str(color.rgb)[-6:]
    elif color.type == "indexed" and isinstance(color.indexed, int):
        if 0 <= color.indexed < len(COLOR_INDEX):
            raw_color = COLOR_INDEX[color.indexed][-6:]
    if raw_color and re.fullmatch(r"[0-9A-Fa-f]{6}", raw_color):
        return f"#{raw_color.upper()}"
    return ""


def _plate_type(name: str, sheet_name: str) -> str:
    match = PLATE_TYPE.search(name) or PLATE_TYPE.search(sheet_name)
    return match.group(1).title() if match else ""


def _numeric_headers(worksheet: Any, row: int, start: int) -> list[int]:
    headers: list[int] = []
    expected = 1
    column = start
    while column <= worksheet.max_column:
        value = worksheet.cell(row, column).value
        try:
            number = int(value)
        except (TypeError, ValueError):
            break
        if number != expected:
            break
        headers.append(number)
        expected += 1
        column += 1
    return headers


def _row_labels(worksheet: Any, header_row: int, label_column: int) -> list[str]:
    labels: list[str] = []
    expected = ord("A")
    row = header_row + 1
    while row <= worksheet.max_row:
        value = worksheet.cell(row, label_column).value
        label = str(value).strip().upper() if isinstance(value, str) else ""
        if label != chr(expected):
            break
        labels.append(label)
        expected += 1
        row += 1
    return labels


def read_plate_workbook(path: Path | str) -> tuple[WorkbookCell, ...]:
    """Read every physical plate block from legacy and current workbooks."""

    workbook_path = Path(path).resolve()
    try:
        workbook = load_workbook(
            workbook_path,
            data_only=True,
            read_only=False,
        )
    except Exception as error:
        raise MigrationError(
            f"Could not open plate workbook {workbook_path}: {error}"
        ) from error

    blocks: list[tuple[Any, int, int, list[int], list[str], str]] = []
    try:
        for worksheet in workbook.worksheets:
            if worksheet.title.strip().casefold() == "layouts":
                continue
            for row in range(1, worksheet.max_row + 1):
                for start in range(2, worksheet.max_column + 1):
                    if worksheet.cell(row, start).value != 1:
                        continue
                    headers = _numeric_headers(worksheet, row, start)
                    labels = _row_labels(worksheet, row, start - 1)
                    if len(headers) < 3 or len(labels) < 2:
                        continue
                    if len(headers) * len(labels) not in {6, 12, 24, 48, 96}:
                        continue
                    title = _text(worksheet.cell(max(1, row - 1), start).value)
                    occupied = any(
                        _clean(worksheet.cell(row + offset, start + column).value)
                        is not None
                        for offset in range(1, len(labels) + 1)
                        for column in range(len(headers))
                    )
                    if not occupied and not title:
                        continue
                    blocks.append(
                        (worksheet, row, start, headers, labels, title)
                    )

        cells: list[WorkbookCell] = []
        for plate, block in enumerate(blocks, start=1):
            worksheet, header_row, start, headers, labels, title = block
            same_sheet_index = (
                sum(1 for prior in blocks[:plate] if prior[0] is worksheet)
            )
            name = title or (
                worksheet.title
                if sum(1 for item in blocks if item[0] is worksheet) == 1
                else f"{worksheet.title} block {same_sheet_index}"
            )
            for row_offset, row_label in enumerate(labels, start=1):
                for column_offset, column_header in enumerate(headers):
                    cell = worksheet.cell(
                        header_row + row_offset,
                        start + column_offset,
                    )
                    source_text = _text(cell.value).replace("\r\n", "\n")
                    cells.append(
                        WorkbookCell(
                            plate=plate,
                            plate_name=name,
                            plate_type=_plate_type(name, worksheet.title),
                            source_sheet=worksheet.title,
                            source_block=same_sheet_index,
                            well=f"{row_label}{column_header}",
                            row=row_label,
                            column=column_header,
                            source_text=source_text,
                            source_fill_color=_cell_fill_hex(cell),
                        )
                    )
        if not cells:
            raise MigrationError(
                f"No physical plate blocks were found in {workbook_path}"
            )
        return tuple(cells)
    finally:
        workbook.close()


def _canonical_structured_record(record: Mapping[str, Any]) -> dict[str, Any]:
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
    return {
        field: _clean(normalized.get(field))
        for field in SEMANTIC_FIELDS
    }


def _structured_records(run_directory: Path) -> dict[tuple[int, str], dict[str, Any]]:
    path = run_directory / "gen_template_info.yaml"
    if not path.is_file():
        return {}
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise MigrationError(f"Invalid setup metadata in {path}: {error}") from error
    records = loaded.get("layout_records") if isinstance(loaded, dict) else None
    if not isinstance(records, list):
        raise MigrationError(f"Invalid setup metadata in {path}")
    output: dict[tuple[int, str], dict[str, Any]] = {}
    for record in records:
        if not isinstance(record, dict):
            continue
        plate = _clean(record.get("plate"))
        well = _clean(record.get("well"))
        if plate is None or well is None:
            continue
        key = (int(plate), str(well).upper())
        if key in output:
            raise MigrationError(f"Duplicate structured well {key} in {path}")
        output[key] = _canonical_structured_record(record)
    return output


def _configured_well_keys(
    run_directory: Path,
) -> set[tuple[int, str]] | None:
    """Return wells declared by current setup metadata, when available."""

    path = run_directory / "gen_template_info.yaml"
    if not path.is_file():
        return None
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise MigrationError(f"Invalid setup metadata in {path}: {error}") from error
    metadata = loaded.get("metadata") if isinstance(loaded, dict) else None
    if not isinstance(metadata, dict):
        return None
    plate_format = _clean(metadata.get("plate_format"))
    plate_count = _clean(metadata.get("num_plates"))
    if plate_format is None or plate_count is None:
        return None
    try:
        rows, columns = PLATE_GEOMETRIES[int(plate_format)]
        count = int(plate_count)
    except (KeyError, TypeError, ValueError) as error:
        raise MigrationError(f"Invalid plate geometry in {path}") from error
    if count < 1:
        raise MigrationError(f"Invalid plate count in {path}: {count}")
    return {
        (plate, f"{row}{column}")
        for plate in range(1, count + 1)
        for row in rows
        for column in range(1, columns + 1)
    }


def _structured_text(record: Mapping[str, Any]) -> str:
    lines: list[str] = []
    for field in ("condition",):
        if _clean(record.get(field)) is not None:
            lines.append(str(record[field]))
    reporter_selection = [
        str(record[field])
        for field in ("reporter", "selection")
        if _clean(record.get(field)) is not None
    ]
    if reporter_selection:
        lines.append(", ".join(reporter_selection))
    for index in (1, 2):
        name = _clean(record.get(f"parameter_{index}"))
        if name is None:
            continue
        value_units = " ".join(
            str(value)
            for value in (
                _clean(record.get(f"parameter_{index}_value")),
                _clean(record.get(f"parameter_{index}_units")),
            )
            if value is not None
        )
        lines.append(f"{name} ({value_units})" if value_units else str(name))
    if _clean(record.get("control")) is not None:
        lines.append(str(record["control"]))
    return "\n".join(lines)


def _parameter_parts(line: str) -> tuple[str, str, str] | None:
    match = PARAMETER_LINE.fullmatch(line)
    if match is None:
        return None
    name = match.group("name").strip()
    value_units = match.group("value_units").strip()
    if not value_units:
        return name, "", ""
    parts = value_units.split(maxsplit=1)
    return name, parts[0], parts[1] if len(parts) == 2 else ""


def _reporter_selection(line: str) -> tuple[str, str]:
    if ", " not in line:
        return line, ""
    reporter, selection = line.rsplit(", ", 1)
    return reporter, selection


def _parse_with_hint(
    source_text: str,
    hint: Mapping[str, Any],
) -> tuple[dict[str, Any], list[str]]:
    lines = source_text.splitlines() if source_text else []
    parsed = {field: _clean(hint.get(field)) for field in SEMANTIC_FIELDS}
    remaining = list(lines)
    if _clean(hint.get("condition")) is not None and remaining:
        parsed["condition"] = remaining.pop(0)
    if (
        _clean(hint.get("reporter")) is not None
        or _clean(hint.get("selection")) is not None
    ) and remaining:
        parsed["reporter"], parsed["selection"] = _reporter_selection(
            remaining.pop(0)
        )
    for index in (1, 2):
        if _clean(hint.get(f"parameter_{index}")) is None or not remaining:
            continue
        parts = _parameter_parts(remaining.pop(0))
        if parts is None:
            continue
        (
            parsed[f"parameter_{index}"],
            parsed[f"parameter_{index}_value"],
            parsed[f"parameter_{index}_units"],
        ) = parts
    if _clean(hint.get("control")) is not None and remaining:
        parsed["control"] = remaining.pop(-1)
    return parsed, remaining


def _parse_without_hint(source_text: str) -> tuple[dict[str, Any], list[str]]:
    lines = source_text.splitlines() if source_text else []
    parsed = {field: None for field in SEMANTIC_FIELDS}
    if lines and lines[-1].casefold() in CONTROL_VALUES:
        parsed["control"] = lines.pop(-1)
    parameter_index = 1
    remaining: list[str] = []
    for line in lines:
        parts = _parameter_parts(line)
        if parts is None or parameter_index > 2:
            remaining.append(line)
            continue
        (
            parsed[f"parameter_{parameter_index}"],
            parsed[f"parameter_{parameter_index}_value"],
            parsed[f"parameter_{parameter_index}_units"],
        ) = parts
        parameter_index += 1
    return parsed, remaining


def normalized_rows(
    run_directory: Path | str,
) -> tuple[dict[str, Any], ...]:
    """Return deterministic, one-row-per-well normalized records."""

    run_path = Path(run_directory).resolve()
    cells = read_plate_workbook(run_path / "plate_setup.xlsx")
    configured_keys = _configured_well_keys(run_path)
    if configured_keys is not None:
        workbook_keys = {(cell.plate, cell.well) for cell in cells}
        missing = sorted(configured_keys - workbook_keys)
        if missing:
            raise MigrationError(
                f"{run_path}: configured wells are absent from plate_setup.xlsx: "
                + ", ".join(f"{plate}:{well}" for plate, well in missing)
            )
        cells = tuple(
            cell
            for cell in cells
            if (cell.plate, cell.well) in configured_keys
        )
    structured = _structured_records(run_path)
    workbook_keys = {(cell.plate, cell.well) for cell in cells}
    extra_structured = sorted(set(structured) - workbook_keys)
    if extra_structured:
        workbook_plates = sorted({plate for plate, _ in workbook_keys})
        extra_plates = sorted({plate for plate, _ in extra_structured})
        for extra_plate in extra_plates:
            extra_signature = {
                well: structured[(plate, well)]
                for plate, well in structured
                if plate == extra_plate
            }
            duplicate = any(
                extra_signature
                == {
                    well: structured[(plate, well)]
                    for plate, well in structured
                    if plate == workbook_plate
                }
                for workbook_plate in workbook_plates
            )
            if not duplicate:
                raise MigrationError(
                    f"{run_path}: structured plate {extra_plate} does not exist "
                    "in the workbook and is not a duplicate of a workbook plate"
                )
        structured = {
            key: value
            for key, value in structured.items()
            if key in workbook_keys
        }

    output: list[dict[str, Any]] = []
    for cell in cells:
        key = (cell.plate, cell.well)
        hint = structured.get(key)
        if hint is None:
            parsed, unparsed = _parse_without_hint(cell.source_text)
            semantic_source = "workbook-text"
        elif _structured_text(hint) == cell.source_text:
            parsed = dict(hint)
            unparsed = []
            semantic_source = "structured"
        else:
            parsed, unparsed = _parse_with_hint(cell.source_text, hint)
            semantic_source = "reconciled"

        row: dict[str, Any] = {
            "schema_version": PLATE_LAYOUT_SCHEMA_VERSION,
            "run_id": run_path.name,
            "plate": cell.plate,
            "plate_name": cell.plate_name,
            "plate_type": cell.plate_type,
            "source_sheet": cell.source_sheet,
            "source_block": cell.source_block,
            "well": cell.well,
            "row": cell.row,
            "column": cell.column,
            "occupied": bool(cell.source_text),
            **parsed,
            "unparsed_lines_json": json.dumps(
                unparsed,
                ensure_ascii=False,
                separators=(",", ":"),
            ),
            "source_text": cell.source_text,
            "source_fill_color": cell.source_fill_color,
            "semantic_source": semantic_source,
        }
        output.append(row)
    return tuple(output)


def _csv_text(rows: Iterable[Mapping[str, Any]]) -> str:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(
        stream,
        fieldnames=PLATE_LAYOUT_CSV_FIELDS,
        lineterminator="\n",
        extrasaction="raise",
    )
    writer.writeheader()
    for source in rows:
        row = {
            field: (
                "true"
                if source.get(field) is True
                else "false"
                if source.get(field) is False
                else _text(source.get(field))
            )
            for field in PLATE_LAYOUT_CSV_FIELDS
        }
        writer.writerow(row)
    return stream.getvalue()


def _content_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _markdown(value: Any) -> str:
    text = _text(value).replace("|", "\\|").replace("\n", "<br>")
    return text or "—"


def _definition(row: Mapping[str, Any]) -> str:
    semantic = [
        _text(row.get(field))
        for field in ("condition", "reporter", "selection")
        if _text(row.get(field))
    ]
    unparsed = json.loads(_text(row.get("unparsed_lines_json")) or "[]")
    semantic.extend(str(value) for value in unparsed)
    return " · ".join(semantic) or _text(row.get("source_text")) or "—"


def _parameters(row: Mapping[str, Any]) -> str:
    values = []
    for index in (1, 2):
        name = _text(row.get(f"parameter_{index}"))
        if not name:
            continue
        value_units = " ".join(
            value
            for value in (
                _text(row.get(f"parameter_{index}_value")),
                _text(row.get(f"parameter_{index}_units")),
            )
            if value
        )
        values.append(f"{name} ({value_units})" if value_units else name)
    return "; ".join(values) or "—"


def _well_sort_key(well: str) -> tuple[str, int]:
    match = re.fullmatch(r"([A-Za-z]+)([0-9]+)", well)
    return (
        (match.group(1).upper(), int(match.group(2)))
        if match
        else (well, 0)
    )


def render_plate_summary(
    rows: Iterable[Mapping[str, Any]],
    *,
    csv_hash: str,
) -> str:
    """Render the generated Markdown placed between the plate markers."""

    row_list = list(rows)
    blocks = [
        PLATE_LAYOUT_HASH_MARKER_TEMPLATE.format(digest=csv_hash),
        "",
        (
            "[Open the normalized one-row-per-well plate layout]"
            "(plate_layout.csv)"
        ),
        "",
        (
            "`plate_layout.csv` preserves exact workbook cell text and exposes "
            "structured fields only where they can be reconciled to the source."
        ),
    ]
    by_plate: dict[int, list[Mapping[str, Any]]] = defaultdict(list)
    for row in row_list:
        by_plate[int(row["plate"])].append(row)
    for plate in sorted(by_plate):
        plate_rows = by_plate[plate]
        name = _text(plate_rows[0].get("plate_name")) or f"Plate {plate}"
        blocks.extend(["", f"### Plate {plate} — {name}", ""])
        occupied = [row for row in plate_rows if row.get("occupied") is True]
        if not occupied:
            blocks.append("_No occupied wells._")
            continue
        grouped: dict[tuple[str, ...], list[Mapping[str, Any]]] = defaultdict(list)
        for row in occupied:
            key = (
                _definition(row),
                _parameters(row),
                _text(row.get("control")),
                _text(row.get("reference")),
            )
            grouped[key].append(row)
        blocks.extend(
            [
                "| Definition | Parameters | Role | Reference | Replicates | n | Wells |",
                "|---|---|---|---|---|---:|---|",
            ]
        )
        for key in sorted(grouped, key=lambda value: tuple(part.casefold() for part in value)):
            group = grouped[key]
            replicates = sorted(
                {
                    _text(row.get("replicate"))
                    for row in group
                    if _text(row.get("replicate"))
                }
            )
            wells = sorted(
                (_text(row.get("well")) for row in group),
                key=_well_sort_key,
            )
            blocks.append(
                "| "
                + " | ".join(
                    [
                        _markdown(key[0]),
                        _markdown(key[1]),
                        _markdown(key[2]),
                        _markdown(key[3]),
                        _markdown(", ".join(replicates)),
                        str(len(group)),
                        _markdown(", ".join(wells)),
                    ]
                )
                + " |"
            )
    return "\n".join(blocks)


def _render_note(metadata: Mapping[str, Any], body: str) -> str:
    return (
        "---\n"
        + yaml.safe_dump(
            dict(metadata),
            sort_keys=False,
            allow_unicode=True,
        )
        + "---\n\n"
        + body.rstrip()
        + "\n"
    )


def plan_plate_layout(
    note_path: Path | str,
    *,
    check_files: bool = True,
) -> PlateLayoutPlan:
    """Render one CSV and note update without writing either file.

    Set ``check_files`` to false when deliberately refreshing a layout after
    its authoritative workbook has changed. Structural note validation still
    runs, while stale workbook and normalized-layout hashes are replaced by
    this plan.
    """

    note = Path(note_path).resolve()
    issues = validate_experiment_note(note, check_files=check_files)
    if issues:
        raise MigrationError(
            f"{note}: record validation failed: "
            + "; ".join(str(issue) for issue in issues)
        )
    metadata, body, parse_issues = _split_frontmatter(
        note.read_text(encoding="utf-8"),
        location=str(note),
    )
    if parse_issues:
        raise MigrationError("; ".join(str(issue) for issue in parse_issues))
    rows = normalized_rows(note.parent)
    csv_text = _csv_text(rows)
    csv_hash = _content_sha256(csv_text)
    plate_setup = copy.deepcopy(metadata.get("plate_setup"))
    if not isinstance(plate_setup, dict):
        raise MigrationError(f"{note}: missing plate_setup metadata")
    plate_setup["source_sha256"] = _sha256(note.parent / "plate_setup.xlsx")
    plate_setup["normalized"] = "plate_layout.csv"
    plate_setup["normalized_sha256"] = csv_hash
    metadata["plate_setup"] = plate_setup

    start = body.find(PLATE_START_MARKER)
    end = body.find(PLATE_END_MARKER)
    if start < 0 or end < 0 or start > end:
        raise MigrationError(f"{note}: invalid generated plate-summary markers")
    summary = render_plate_summary(rows, csv_hash=csv_hash)
    updated_body = (
        body[: start + len(PLATE_START_MARKER)]
        + "\n\n"
        + summary
        + "\n\n"
        + body[end:]
    )
    counts = Counter(str(row["semantic_source"]) for row in rows)
    return PlateLayoutPlan(
        note_path=note,
        csv_path=note.parent / "plate_layout.csv",
        csv_text=csv_text,
        note_text=_render_note(metadata, updated_body),
        row_count=len(rows),
        occupied_count=sum(row["occupied"] is True for row in rows),
        plate_count=len({int(row["plate"]) for row in rows}),
        semantic_counts=tuple(sorted(counts.items())),
    )


def discover_experiment_notes(experiment_root: Path | str) -> tuple[Path, ...]:
    from .run_identity import is_run_alias

    root = Path(experiment_root).resolve()
    return tuple(
        sorted(
            path
            for path in root.glob("*/*.md")
            if path.stem == path.parent.name and not is_run_alias(path.parent)
        )
    )


def plan_plate_layouts(
    note_paths: Iterable[Path | str],
) -> tuple[PlateLayoutPlan, ...]:
    plans = tuple(plan_plate_layout(path) for path in note_paths)
    if not plans:
        raise MigrationError("No run-local experiment notes were found")
    targets = [plan.csv_path for plan in plans]
    duplicates = sorted(
        {str(target) for target in targets if targets.count(target) > 1}
    )
    if duplicates:
        raise MigrationError(
            "Duplicate normalized plate targets: " + ", ".join(duplicates)
        )
    return plans


def write_plate_layouts(
    plans: Iterable[PlateLayoutPlan],
    *,
    force: bool = False,
) -> tuple[Path, ...]:
    plan_list = tuple(plans)
    existing = sorted(plan.csv_path for plan in plan_list if plan.csv_path.exists())
    if existing and not force:
        raise MigrationError(
            "Refusing to overwrite existing normalized plate layouts: "
            + ", ".join(str(path) for path in existing)
        )
    written: list[Path] = []
    for plan in plan_list:
        plan.csv_path.write_text(plan.csv_text, encoding="utf-8", newline="")
        plan.note_path.write_text(plan.note_text, encoding="utf-8")
        written.extend([plan.csv_path, plan.note_path])
    return tuple(written)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Generate normalized plate-layout CSV files and Markdown summaries."
        )
    )
    parser.add_argument(
        "--experiment-root",
        required=True,
        type=Path,
        help="Repository experiment_data directory.",
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Write CSV files and update notes. The default is a dry run.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Replace existing CSV files (only valid with --write).",
    )
    args = parser.parse_args()
    if args.force and not args.write:
        parser.error("--force requires --write")
    try:
        plans = plan_plate_layouts(
            discover_experiment_notes(args.experiment_root)
        )
        if args.write:
            write_plate_layouts(plans, force=args.force)
    except MigrationError as error:
        parser.error(str(error))

    action = "WROTE" if args.write else "DRY RUN"
    for plan in plans:
        semantic = ", ".join(
            f"{name}={count}" for name, count in plan.semantic_counts
        )
        print(
            f"{action}: {plan.note_path.parent.name}: "
            f"{plan.plate_count} plate(s), {plan.row_count} well(s), "
            f"{plan.occupied_count} occupied ({semantic})"
        )
    print(
        f"{action}: {len(plans)} layout(s), "
        f"{sum(plan.plate_count for plan in plans)} plate(s), "
        f"{sum(plan.row_count for plan in plans)} well row(s), "
        f"{sum(plan.occupied_count for plan in plans)} occupied well(s)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
