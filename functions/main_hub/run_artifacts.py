"""Read persisted run artifacts for the native Run Hub, without HTML output."""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import yaml
from openpyxl import load_workbook
from openpyxl.styles.colors import COLOR_INDEX

from .controller import RunRecord, describe_run


def _natural_key(value: str) -> list[Any]:
    return [
        int(part) if part.isdigit() else part.casefold()
        for part in re.split(r"(\d+)", value)
    ]


def _is_visible(path: Path) -> bool:
    return not any(part.startswith((".", "~$")) for part in path.parts)


def _human_size(size: int) -> str:
    value = float(size)
    for unit in ("B", "KiB", "MiB", "GiB"):
        if value < 1024 or unit == "GiB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{size} B"


def _json_value(value: Any) -> Any:
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(value, (datetime, date, pd.Timestamp)):
        return value.isoformat()
    if hasattr(value, "item"):
        try:
            return _json_value(value.item())
        except (TypeError, ValueError):
            pass
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    return value if isinstance(value, (str, int, bool)) else str(value)


def _load_yaml(path: Path) -> dict[str, Any]:
    try:
        value = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return {}
    return value if isinstance(value, dict) else {}


def _pipeline_summary(config: dict[str, Any]) -> dict[str, Any]:
    def _stage_label(name: str) -> str | None:
        stage = config.get(name)
        if not isinstance(stage, dict):
            return None
        file_name = stage.get("file")
        params = stage.get("params")
        module_name = params.get("module_type") if isinstance(params, dict) else None
        return (
            f"{file_name}.{module_name}"
            if file_name and module_name
            else str(file_name or module_name) if file_name or module_name else None
        )

    analysis = config.get("data_analysis")
    scripts = analysis.get("scripts", []) if isinstance(analysis, dict) and analysis.get("enabled") else []
    analysis_labels = []
    for script in scripts:
        if not isinstance(script, dict):
            continue
        params = script.get("params")
        file_name = script.get("file")
        module_name = params.get("module_type") if isinstance(params, dict) else None
        if file_name or module_name:
            analysis_labels.append(
                f"{file_name}.{module_name}"
                if file_name and module_name
                else str(file_name or module_name)
            )
    return {
        "data_import": _stage_label("data_import"),
        "transform": _stage_label("df_transform"),
        "analysis": analysis_labels,
        "plotting": _stage_label("plotting"),
    }


def _dot_path(segments: tuple[str, ...]) -> str:
    path = ""
    for segment in segments:
        path = f"{path}{segment}" if segment.startswith("[") else f"{path}.{segment}" if path else segment
    return path or "(root)"


def _flatten(value: Any, segments: tuple[str, ...] = ()) -> list[dict[str, Any]]:
    if isinstance(value, dict):
        if not value:
            return [{"path": _dot_path(segments), "segments": list(segments or ("(root)",)), "value": "{}", "type": "mapping"}]
        return [row for key, child in value.items() for row in _flatten(child, (*segments, str(key)))]
    if isinstance(value, list):
        if not value:
            return [{"path": _dot_path(segments), "segments": list(segments or ("(root)",)), "value": "[]", "type": "list"}]
        return [row for index, child in enumerate(value) for row in _flatten(child, (*segments, f"[{index}]"))]
    if value is None:
        display, value_type = "null", "null"
    elif isinstance(value, bool):
        display, value_type = ("true" if value else "false"), "boolean"
    else:
        display, value_type = str(_json_value(value)), type(value).__name__
    return [{"path": _dot_path(segments), "segments": list(segments or ("(root)",)), "value": display, "type": value_type}]


def _settings_table(value: Any) -> dict[str, Any]:
    rows = _flatten(value)
    depth = max((len(row["segments"]) for row in rows), default=1)
    names = ("Category", "Group", "Component", "Setting")
    headers = [names[index] if index < len(names) else f"Detail Level {index + 1}" for index in range(depth)]
    for row in rows:
        row["levels"] = [*row["segments"], *([""] * (depth - len(row["segments"])))]
    return {"headers": headers, "rows": rows}


def _workbook_specs(record: RunRecord) -> tuple[tuple[Path, str, bool], ...]:
    results = record.path / "results"
    found: list[tuple[Path, str, bool]] = []
    raw = record.path / "raw_data"
    if raw.is_dir():
        found.extend((path, "raw", True) for path in sorted(raw.glob("*.xlsx"), key=lambda item: _natural_key(item.name)) if _is_visible(path))
    final = results / "final_data.xlsx"
    legacy_final = results / "final_data_legacy.xlsx"
    if final.is_file():
        found.append((final, "final", False))
    elif legacy_final.is_file():
        found.append((legacy_final, "final", False))
    else:
        found.extend((path, "final", False) for path in sorted(results.glob("final*.xlsx"), key=lambda item: _natural_key(item.name)) if _is_visible(path))
    names: set[str] = set()
    for path in [results / "analysis.xlsx", *sorted((results / "analysis").glob("*.xlsx") if (results / "analysis").is_dir() else (), key=lambda item: _natural_key(item.name)), *sorted(results.glob("*analysis*.xlsx"), key=lambda item: _natural_key(item.name)), *sorted(results.glob("*fit*_results.xlsx"), key=lambda item: _natural_key(item.name))]:
        if path.is_file() and _is_visible(path) and path.name not in names:
            found.append((path, "analysis", False))
            names.add(path.name)
    return tuple(found)


def _unique_columns(columns) -> list[str]:
    counts: dict[str, int] = {}
    values = []
    for index, column in enumerate(columns, start=1):
        base = str(column) if str(column).strip() else f"Column {index}"
        counts[base] = counts.get(base, 0) + 1
        values.append(base if counts[base] == 1 else f"{base} ({counts[base]})")
    return values


@dataclass(frozen=True)
class DatasetSheet:
    """One persisted workbook sheet prepared for a native searchable table."""

    id: str
    section: str
    label: str
    path: Path
    sheet: str
    rows: tuple[dict[str, object], ...]
    row_count: int
    column_count: int

    @property
    def table_row(self) -> dict[str, object]:
        return {
            "Section": self.section.title(),
            "Workbook sheet": self.label,
            "Rows": self.row_count,
            "Columns": self.column_count,
        }


@dataclass(frozen=True)
class RunArtifact:
    """A visible run-local file that can be opened from the native hub."""

    label: str
    path: Path
    kind: str
    size: str

    @property
    def table_row(self) -> dict[str, object]:
        return {"Path": self.label, "Type": self.kind, "Size": self.size}


@dataclass(frozen=True)
class RunArtifactState:
    """Read-only view model for native Run Hub artifact sections."""

    run: RunRecord
    manifest: dict[str, Any]
    pipeline: dict[str, Any]
    datasets: tuple[DatasetSheet, ...]
    artifacts: tuple[RunArtifact, ...]
    plate_setup: dict[str, Any] | None
    config_table: dict[str, Any]
    manifest_table: dict[str, Any]
    warnings: tuple[str, ...]
    plot_count: int

    @property
    def summary_rows(self) -> tuple[dict[str, object], ...]:
        by_section = {
            section: [sheet for sheet in self.datasets if sheet.section == section]
            for section in ("raw", "final", "analysis")
        }
        return (
            {
                "Item": "Plots",
                "Count": self.plot_count,
                "Detail": "Indexed canonical pages",
            },
            *(
                {
                    "Item": f"{section.title()} data",
                    "Count": sum(sheet.row_count for sheet in sheets),
                    "Detail": f"{len(sheets)} workbook sheet(s)",
                }
                for section, sheets in by_section.items()
            ),
        )


def _dataset_sheets(record: RunRecord) -> tuple[tuple[DatasetSheet, ...], tuple[str, ...]]:
    sheets: list[DatasetSheet] = []
    warnings: list[str] = []
    for path, section, raw in _workbook_specs(record):
        try:
            workbook = pd.ExcelFile(path)
        except Exception as exc:
            warnings.append(f"Could not open {path.name}: {exc}")
            continue
        try:
            for sheet_name in workbook.sheet_names:
                try:
                    frame = pd.read_excel(workbook, sheet_name=sheet_name, header=None if raw else 0)
                except Exception as exc:
                    warnings.append(f"Could not read {path.name} / {sheet_name}: {exc}")
                    continue
                columns = [f"Column {index}" for index in range(1, len(frame.columns) + 1)] if raw else _unique_columns(frame.columns)
                rows = tuple(
                    {
                        column: _json_value(value) if _json_value(value) is not None else ""
                        for column, value in zip(columns, row)
                    }
                    for row in frame.itertuples(index=False, name=None)
                )
                sheets.append(DatasetSheet(
                    id=f"dataset-{len(sheets) + 1}",
                    section=section,
                    label=f"{path.name} · {sheet_name}",
                    path=path.resolve(),
                    sheet=str(sheet_name),
                    rows=rows,
                    row_count=len(rows),
                    column_count=len(columns),
                ))
        finally:
            workbook.close()
    return tuple(sheets), tuple(warnings)


def _cell_fill_hex(cell: Any) -> str | None:
    fill = cell.fill
    if fill.fill_type != "solid":
        return None
    color = fill.fgColor
    raw = color.rgb[-6:] if color.type == "rgb" and isinstance(color.rgb, str) else (
        COLOR_INDEX[color.indexed][-6:]
        if color.type == "indexed" and isinstance(color.indexed, int) and 0 <= color.indexed < len(COLOR_INDEX)
        else None
    )
    return f"#{raw.upper()}" if raw and re.fullmatch(r"[0-9A-Fa-f]{6}", raw) else None


def _contrast_text_color(background: str) -> str:
    """Return a readable text color for a six-digit Excel fill color."""
    red, green, blue = (
        int(background[index : index + 2], 16)
        for index in (1, 3, 5)
    )
    luminance = (0.2126 * red) + (0.7152 * green) + (0.0722 * blue)
    return "#182124" if luminance >= 145 else "#FFFFFF"


def _plate_setup(record: RunRecord) -> tuple[dict[str, Any] | None, tuple[str, ...]]:
    path = record.path / "plate_setup.xlsx"
    if not path.is_file():
        return None, ()
    try:
        workbook = load_workbook(path, data_only=True, read_only=False)
    except Exception as exc:
        return None, (f"Could not open {path.name}: {exc}",)
    sheets: list[dict[str, Any]] = []
    warnings: list[str] = []
    try:
        for worksheet in workbook.worksheets:
            positions = [
                (index, str(worksheet.cell(index, 1).value).strip().upper())
                for index in range(1, worksheet.max_row + 1)
                if isinstance(worksheet.cell(index, 1).value, str)
                and re.fullmatch(r"[A-Za-z]+", str(worksheet.cell(index, 1).value).strip())
            ]
            if not positions:
                warnings.append(f"Could not find plate row labels in {path.name} / {worksheet.title}.")
                continue
            header_row = max(1, positions[0][0] - 1)
            columns = [
                index for index in range(2, worksheet.max_column + 1)
                if worksheet.cell(header_row, index).value not in (None, "")
                or any(worksheet.cell(row, index).value not in (None, "") for row, _ in positions)
            ]
            if not columns:
                warnings.append(f"Could not find plate columns in {path.name} / {worksheet.title}.")
                continue
            headers = [str(_json_value(worksheet.cell(header_row, index).value) or index - 1) for index in range(2, max(columns) + 1)]
            rows = []
            for row_index, row_label in positions:
                cells = []
                for offset, column_index in enumerate(range(2, max(columns) + 1)):
                    cell = worksheet.cell(row_index, column_index)
                    fill_color = _cell_fill_hex(cell)
                    cells.append({
                        "well": f"{row_label}{headers[offset]}",
                        "value": "" if cell.value is None else str(_json_value(cell.value)),
                        "fill_color": fill_color,
                        "text_color": _contrast_text_color(fill_color) if fill_color else None,
                    })
                rows.append({"label": row_label, "cells": cells})
            sheets.append({
                "name": worksheet.title,
                "title": str(worksheet.cell(1, 2).value or worksheet.title),
                "column_headers": headers,
                "rows": rows,
            })
    finally:
        workbook.close()
    return {"source_size": _human_size(path.stat().st_size), "sheets": sheets}, tuple(warnings)


def _artifacts(record: RunRecord) -> tuple[RunArtifact, ...]:
    ignored_names = {"experiment_hub.html", "run_manifest.json"}
    paths = [
        path for path in record.path.iterdir()
        if path.is_file() and _is_visible(path)
    ]
    for folder_name in ("raw_data", "results"):
        folder = record.path / folder_name
        if folder.is_dir():
            paths.extend(
                path for path in folder.rglob("*")
                if path.is_file() and _is_visible(path)
                and path.suffix.casefold() != ".svg"
                and path.name not in ignored_names
            )
    return tuple(
        RunArtifact(
            label=str(path.relative_to(record.path)),
            path=path.resolve(),
            kind=path.suffix.lstrip(".").upper() or "FILE",
            size=_human_size(path.stat().st_size),
        )
        for path in sorted(set(paths), key=lambda item: _natural_key(str(item.relative_to(record.path))))
    )


def _record(run: RunRecord | str | Path) -> RunRecord:
    return run if isinstance(run, RunRecord) else describe_run(run)


def _load_manifest(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def describe_run_artifacts(
    run: RunRecord | str | Path,
    *,
    plot_count: int = 0,
) -> RunArtifactState:
    """Collect native Run Hub summary, table, plate, and file information.

    This intentionally reads the same persisted inputs as portable report
    generation but neither writes ``experiment_hub.html`` nor refreshes the
    run manifest.
    """
    record = _record(run)
    config = _load_yaml(record.path / "master_config.yaml")
    manifest = _load_manifest(record.manifest_path)
    datasets, dataset_warnings = _dataset_sheets(record)
    plate_setup, plate_warnings = _plate_setup(record)
    artifacts = _artifacts(record)
    warnings = tuple(
        dict.fromkeys(
            [
                *dataset_warnings,
                *plate_warnings,
                *(str(value) for value in manifest.get("warnings", []) if value),
            ]
        )
    )
    return RunArtifactState(
        run=record,
        manifest=manifest,
        pipeline=_pipeline_summary(config),
        datasets=datasets,
        artifacts=artifacts,
        plate_setup=plate_setup,
        config_table=_settings_table(config),
        manifest_table=_settings_table(manifest),
        warnings=warnings,
        plot_count=plot_count,
    )
