#!/usr/bin/env python3
"""Generate an offline HTML hub from persisted experiment-run artifacts."""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import quote

import pandas as pd
import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape
from openpyxl import load_workbook
from openpyxl.styles.colors import COLOR_INDEX

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if not __package__:
    sys.path.insert(0, str(PROJECT_ROOT))

from functions.plotting.plot_labels import is_analysis_plot


EXPERIMENT_ROOT = PROJECT_ROOT / "experiment_data"
TEMPLATE_ROOT = Path(__file__).resolve().parent / "templates"
DEFAULT_OUTPUT_FILE = "experiment_hub.html"
DEFAULT_PAGE_SIZE = 50
PLOT_PREVIEW_DIRNAME = ".plot_previews"
PLOT_PREVIEW_DPI = 120
PLOT_PREVIEW_QUALITY = 88


@dataclass(frozen=True)
class WorkbookSpec:
    path: Path
    section: str
    raw: bool = False


def _natural_key(value: str) -> list[Any]:
    return [int(part) if part.isdigit() else part.casefold() for part in re.split(r"(\d+)", value)]


def _is_visible_artifact(path: Path) -> bool:
    return not any(part.startswith(".") or part.startswith("~$") for part in path.parts)


def _relative_href(path: Path, output_dir: Path) -> str:
    relative = Path(os.path.relpath(path, output_dir)).as_posix()
    return quote(relative, safe="/._-()")


def _render_pdf_page_previews(
    pdf_path: Path,
    preview_folder: Path,
    pages: Iterable[int],
) -> dict[int, Path]:
    """Render indexed PDF pages into a reusable, low-resolution JPEG cache."""
    requested_page_set = set()
    for value in pages:
        try:
            page = int(value)
        except (TypeError, ValueError):
            continue
        if page > 0:
            requested_page_set.add(page)
    requested_pages = sorted(requested_page_set)
    if not requested_pages:
        return {}

    source_stat = pdf_path.stat()
    signature = {
        "source": str(pdf_path.resolve()),
        "mtime_ns": source_stat.st_mtime_ns,
        "size": source_stat.st_size,
        "last_page": requested_pages[-1],
        "dpi": PLOT_PREVIEW_DPI,
        "quality": PLOT_PREVIEW_QUALITY,
    }
    metadata_path = preview_folder / "source.json"
    expected = {
        page: preview_folder / f"{page:04d}.jpg"
        for page in requested_pages
    }
    try:
        cached_signature = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, json.JSONDecodeError):
        cached_signature = None
    if cached_signature == signature and all(path.is_file() for path in expected.values()):
        return expected

    ghostscript = shutil.which("gs")
    if ghostscript is None:
        return {}

    preview_folder.parent.mkdir(parents=True, exist_ok=True)
    temporary_folder = Path(
        tempfile.mkdtemp(prefix="plot-previews-", dir=preview_folder.parent)
    )
    try:
        subprocess.run(
            [
                ghostscript,
                "-q",
                "-dSAFER",
                "-dBATCH",
                "-dNOPAUSE",
                "-dUseCropBox",
                "-sDEVICE=jpeg",
                f"-dJPEGQ={PLOT_PREVIEW_QUALITY}",
                "-dTextAlphaBits=4",
                "-dGraphicsAlphaBits=4",
                f"-r{PLOT_PREVIEW_DPI}",
                "-dFirstPage=1",
                f"-dLastPage={requested_pages[-1]}",
                f"-sOutputFile={temporary_folder / '%04d.jpg'}",
                str(pdf_path),
            ],
            check=True,
            capture_output=True,
            timeout=120,
        )
        rendered = {
            page: temporary_folder / f"{page:04d}.jpg"
            for page in requested_pages
        }
        if not all(path.is_file() for path in rendered.values()):
            return {}

        preview_folder.mkdir(parents=True, exist_ok=True)
        for page, source in rendered.items():
            os.replace(source, expected[page])
        for stale_path in preview_folder.glob("*.jpg"):
            if stale_path not in expected.values():
                stale_path.unlink()
        _write_json_atomic(metadata_path, signature)
        return expected
    except (OSError, subprocess.SubprocessError):
        return {}
    finally:
        shutil.rmtree(temporary_folder, ignore_errors=True)


def _human_size(size: int) -> str:
    value = float(size)
    for unit in ("B", "KiB", "MiB", "GiB"):
        if value < 1024 or unit == "GiB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{size} B"


def _title_from_stem(stem: str) -> str:
    stem = re.sub(r"^\d+[_-]+", "", stem)
    words = stem.replace("_", " ").replace("-", " ").split()
    formatted = []
    for word in words:
        upper = word.upper()
        if upper in {"OD600", "OD700", "RFP", "GFP", "CFU", "MIC", "PDF", "SVG"}:
            formatted.append(upper)
        elif re.fullmatch(r"\d+(?:\.\d+)?h", word, flags=re.IGNORECASE):
            formatted.append(word)
        else:
            formatted.append(word.capitalize())
    return " ".join(formatted) or stem


def _numbered_plot_title(title: str, number: int, *, analysis: bool) -> str:
    """Prefix a Run Hub plot title with its stable page/file number."""
    if analysis:
        title = re.sub(r"^\(A?\d+\)\s+", "", title)
        return f"(A{number}) {title}"
    if re.match(r"^\(\d+\)\s+", title):
        return title
    return f"({number}) {title}"


def _group_label(relative_parent: Path) -> str:
    parts = [part for part in relative_parent.parts if part.casefold() != "svg"]
    if not parts:
        return "Plots"
    return " · ".join(_title_from_stem(part) for part in parts)


def _slugify(value: Any) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "_", str(value)).strip("_").casefold()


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
        if not math.isfinite(value):
            return None
        return value
    if isinstance(value, (str, int, bool)):
        return value
    return str(value)


def _json_for_html(value: Any) -> str:
    serialized = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return (
        serialized.replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
    )


def _unique_column_names(columns: Iterable[Any]) -> list[str]:
    counts: dict[str, int] = {}
    unique = []
    for index, column in enumerate(columns, start=1):
        base = str(column) if str(column).strip() else f"Column {index}"
        count = counts.get(base, 0) + 1
        counts[base] = count
        unique.append(base if count == 1 else f"{base} ({count})")
    return unique


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        loaded = yaml.safe_load(handle)
    return loaded if isinstance(loaded, dict) else {}


def _pipeline_summary(config: dict[str, Any]) -> dict[str, Any]:
    def stage_label(stage_name: str) -> str | None:
        stage = config.get(stage_name, {})
        if not isinstance(stage, dict):
            return None
        file_name = stage.get("file")
        params = stage.get("params", {})
        module_name = params.get("module_type") if isinstance(params, dict) else None
        if file_name and module_name:
            return f"{file_name}.{module_name}"
        return str(file_name or module_name) if file_name or module_name else None

    analysis_labels = []
    analysis = config.get("data_analysis", {})
    if isinstance(analysis, dict) and analysis.get("enabled", False):
        for script in analysis.get("scripts", []):
            if not isinstance(script, dict):
                continue
            file_name = script.get("file")
            params = script.get("params", {})
            module_name = params.get("module_type") if isinstance(params, dict) else None
            if file_name or module_name:
                analysis_labels.append(
                    f"{file_name}.{module_name}" if file_name and module_name else str(file_name or module_name)
                )

    return {
        "data_import": stage_label("data_import"),
        "transform": stage_label("df_transform"),
        "analysis": analysis_labels,
        "plotting": stage_label("plotting"),
    }


def _dot_path(segments: tuple[str, ...]) -> str:
    path = ""
    for segment in segments:
        if segment.startswith("["):
            path = f"{path}{segment}"
        else:
            path = f"{path}.{segment}" if path else segment
    return path or "(root)"


def _flatten_for_table(
    value: Any,
    segments: tuple[str, ...] = (),
) -> list[dict[str, Any]]:
    """Flatten nested YAML/JSON data while preserving every path component."""
    if isinstance(value, dict):
        if not value:
            return [
                {
                    "path": _dot_path(segments),
                    "segments": list(segments or ("(root)",)),
                    "value": "{}",
                    "type": "mapping",
                }
            ]
        rows = []
        for key, child in value.items():
            rows.extend(_flatten_for_table(child, (*segments, str(key))))
        return rows
    if isinstance(value, list):
        if not value:
            return [
                {
                    "path": _dot_path(segments),
                    "segments": list(segments or ("(root)",)),
                    "value": "[]",
                    "type": "list",
                }
            ]
        rows = []
        for index, child in enumerate(value):
            rows.extend(_flatten_for_table(child, (*segments, f"[{index}]")))
        return rows

    if value is None:
        display_value = "null"
        value_type = "null"
    elif isinstance(value, bool):
        display_value = "true" if value else "false"
        value_type = "boolean"
    else:
        display_value = str(_json_value(value))
        value_type = type(value).__name__
    return [
        {
            "path": _dot_path(segments),
            "segments": list(segments or ("(root)",)),
            "value": display_value,
            "type": value_type,
        }
    ]


def _settings_table(value: Any) -> dict[str, Any]:
    """Build headers and padded hierarchy cells for a nested settings table."""
    rows = _flatten_for_table(value)
    depth = max((len(row["segments"]) for row in rows), default=1)
    named_headers = (
        "Category",
        "Group",
        "Component",
        "Setting",
    )
    headers = []
    for index in range(depth):
        headers.append(
            named_headers[index]
            if index < len(named_headers)
            else f"Detail Level {index + 1}"
        )
    for row in rows:
        row["levels"] = [
            *row["segments"],
            *([""] * (depth - len(row["segments"]))),
        ]
    return {"headers": headers, "rows": rows}


def _discover_workbooks(experiment_path: Path) -> list[WorkbookSpec]:
    results = experiment_path / "results"
    workbooks: list[WorkbookSpec] = []

    raw_folder = experiment_path / "raw_data"
    if raw_folder.exists():
        for path in sorted(raw_folder.glob("*.xlsx"), key=lambda p: _natural_key(p.name)):
            if _is_visible_artifact(path):
                workbooks.append(WorkbookSpec(path=path, section="raw", raw=True))

    final_path = results / "final_data.xlsx"
    legacy_final_path = results / "final_data_legacy.xlsx"
    if final_path.exists():
        workbooks.append(WorkbookSpec(path=final_path, section="final"))
    elif legacy_final_path.exists():
        workbooks.append(WorkbookSpec(path=legacy_final_path, section="final"))
    else:
        final_candidates = sorted(
            (
                path
                for path in results.glob("final*.xlsx")
                if _is_visible_artifact(path)
            ),
            key=lambda p: _natural_key(p.name),
        )
        workbooks.extend(WorkbookSpec(path=path, section="final") for path in final_candidates)

    canonical_analysis_names: set[str] = set()
    analysis_workbook = results / "analysis.xlsx"
    if analysis_workbook.exists():
        workbooks.append(WorkbookSpec(path=analysis_workbook, section="analysis"))
        canonical_analysis_names.add(analysis_workbook.name)

    analysis_folder = results / "analysis"
    if analysis_folder.exists():
        for path in sorted(analysis_folder.glob("*.xlsx"), key=lambda p: _natural_key(p.name)):
            if _is_visible_artifact(path):
                workbooks.append(WorkbookSpec(path=path, section="analysis"))
                canonical_analysis_names.add(path.name)

    for path in sorted(results.glob("*analysis*.xlsx"), key=lambda p: _natural_key(p.name)):
        if _is_visible_artifact(path) and path.name not in canonical_analysis_names:
            workbooks.append(WorkbookSpec(path=path, section="analysis"))
            canonical_analysis_names.add(path.name)
    for path in sorted(results.glob("*fit*_results.xlsx"), key=lambda p: _natural_key(p.name)):
        if _is_visible_artifact(path) and path.name not in canonical_analysis_names:
            workbooks.append(WorkbookSpec(path=path, section="analysis"))
            canonical_analysis_names.add(path.name)

    return workbooks


def _serialize_workbook(
    spec: WorkbookSpec,
    output_dir: Path,
    dataset_start: int,
) -> tuple[list[dict[str, Any]], list[str]]:
    datasets = []
    warnings = []
    try:
        excel = pd.ExcelFile(spec.path)
    except Exception as exc:
        return [], [f"Could not open {spec.path.name}: {exc}"]

    try:
        for sheet_index, sheet_name in enumerate(excel.sheet_names, start=1):
            try:
                dataframe = pd.read_excel(
                    excel,
                    sheet_name=sheet_name,
                    header=None if spec.raw else 0,
                )
            except Exception as exc:
                warnings.append(f"Could not read {spec.path.name} / {sheet_name}: {exc}")
                continue

            if spec.raw:
                dataframe.columns = [f"Column {index}" for index in range(1, len(dataframe.columns) + 1)]
            else:
                dataframe.columns = _unique_column_names(dataframe.columns)

            rows = [
                [_json_value(value) for value in row]
                for row in dataframe.itertuples(index=False, name=None)
            ]
            dataset_id = f"dataset-{dataset_start + len(datasets)}"
            datasets.append(
                {
                    "id": dataset_id,
                    "section": spec.section,
                    "workbook": spec.path.name,
                    "sheet": str(sheet_name),
                    "label": f"{spec.path.name} · {sheet_name}",
                    "columns": [str(column) for column in dataframe.columns],
                    "rows": rows,
                    "row_count": len(rows),
                    "column_count": len(dataframe.columns),
                    "source_href": _relative_href(spec.path, output_dir),
                    "source_size": _human_size(spec.path.stat().st_size),
                    "sheet_index": sheet_index,
                }
            )
    finally:
        excel.close()

    return datasets, warnings


def _cell_fill_hex(cell: Any) -> str | None:
    """Return a solid Excel cell fill as a browser-safe RGB hex value."""
    fill = cell.fill
    if fill.fill_type != "solid":
        return None

    color = fill.fgColor
    raw_color: str | None = None
    if color.type == "rgb" and isinstance(color.rgb, str):
        raw_color = color.rgb[-6:]
    elif color.type == "indexed" and isinstance(color.indexed, int):
        if 0 <= color.indexed < len(COLOR_INDEX):
            raw_color = COLOR_INDEX[color.indexed][-6:]

    if raw_color and re.fullmatch(r"[0-9A-Fa-f]{6}", raw_color):
        return f"#{raw_color.upper()}"
    return None


def _contrast_text_color(background: str) -> str:
    """Choose readable text for a six-digit RGB background."""
    red, green, blue = (
        int(background[index : index + 2], 16)
        for index in (1, 3, 5)
    )
    luminance = (0.2126 * red) + (0.7152 * green) + (0.0722 * blue)
    return "#182124" if luminance >= 145 else "#FFFFFF"


def _serialize_plate_setup(
    experiment_path: Path,
    output_dir: Path,
) -> tuple[dict[str, Any] | None, list[str]]:
    """Serialize the plate workbook while preserving its generated grid and fills."""
    path = experiment_path / "plate_setup.xlsx"
    if not path.exists():
        return None, []

    try:
        workbook = load_workbook(path, data_only=True, read_only=False)
    except Exception as exc:
        return None, [f"Could not open {path.name}: {exc}"]

    sheets: list[dict[str, Any]] = []
    warnings: list[str] = []
    try:
        for worksheet in workbook.worksheets:
            row_positions = [
                (row_index, str(worksheet.cell(row_index, 1).value).strip().upper())
                for row_index in range(1, worksheet.max_row + 1)
                if isinstance(worksheet.cell(row_index, 1).value, str)
                and re.fullmatch(
                    r"[A-Za-z]+",
                    str(worksheet.cell(row_index, 1).value).strip(),
                )
            ]
            if not row_positions:
                warnings.append(
                    f"Could not find plate row labels in {path.name} / {worksheet.title}."
                )
                continue

            header_row = max(1, row_positions[0][0] - 1)
            populated_columns = [
                column_index
                for column_index in range(2, worksheet.max_column + 1)
                if worksheet.cell(header_row, column_index).value not in (None, "")
                or any(
                    worksheet.cell(row_index, column_index).value not in (None, "")
                    for row_index, _ in row_positions
                )
            ]
            if not populated_columns:
                warnings.append(
                    f"Could not find plate columns in {path.name} / {worksheet.title}."
                )
                continue

            last_column = max(populated_columns)
            column_headers = [
                str(
                    _json_value(worksheet.cell(header_row, column_index).value)
                    or column_index - 1
                )
                for column_index in range(2, last_column + 1)
            ]
            rows = []
            for row_index, row_label in row_positions:
                cells = []
                for offset, column_index in enumerate(range(2, last_column + 1)):
                    cell = worksheet.cell(row_index, column_index)
                    value = "" if cell.value is None else str(_json_value(cell.value))
                    fill_color = _cell_fill_hex(cell)
                    cells.append(
                        {
                            "well": f"{row_label}{column_headers[offset]}",
                            "value": value,
                            "fill_color": fill_color,
                            "text_color": (
                                _contrast_text_color(fill_color)
                                if fill_color
                                else None
                            ),
                        }
                    )
                rows.append({"label": row_label, "cells": cells})

            title_value = worksheet.cell(1, 2).value
            sheets.append(
                {
                    "name": worksheet.title,
                    "title": str(title_value or worksheet.title),
                    "column_headers": column_headers,
                    "rows": rows,
                }
            )
    finally:
        workbook.close()

    return (
        {
            "source_href": _relative_href(path, output_dir),
            "source_size": _human_size(path.stat().st_size),
            "sheets": sheets,
        },
        warnings,
    )


def _condition_scope_map(datasets: list[dict[str, Any]]) -> dict[str, str]:
    """Map filename-safe condition labels to control or experimental scopes."""
    scope_by_slug: dict[str, str] = {}
    for dataset in datasets:
        if dataset["section"] != "final":
            continue
        column_lookup = {
            str(column).strip().casefold(): index
            for index, column in enumerate(dataset["columns"])
        }
        label_index = next(
            (
                column_lookup[name]
                for name in ("condition_reporter", "reporter", "condition")
                if name in column_lookup
            ),
            None,
        )
        control_index = next(
            (
                column_lookup[name]
                for name in ("control", "control_type")
                if name in column_lookup
            ),
            None,
        )
        if label_index is None:
            continue

        for row in dataset["rows"]:
            if label_index >= len(row) or row[label_index] in (None, ""):
                continue
            label = str(row[label_index])
            slug = _slugify(label)
            control_value = ""
            if control_index is not None and control_index < len(row):
                control_value = str(row[control_index] or "").strip().casefold()

            if slug == "blank" or control_value in {"negative", "positive", "control"}:
                scope_by_slug[slug] = "Controls"
            elif control_value == "experimental":
                scope_by_slug[slug] = "Experimental conditions"
            else:
                scope_by_slug.setdefault(slug, "Other conditions")
    return scope_by_slug


def _classify_plot(
    path: Path,
    relative_parent: Path,
    condition_scopes: dict[str, str],
) -> dict[str, str]:
    """Classify a plot from its generated filename and persisted condition metadata."""
    stem = re.sub(r"^\d+[_-]+", "", path.stem.casefold())
    parent_text = relative_parent.as_posix().casefold()

    if "control_conditions" in stem:
        condition_scope = "Controls"
    else:
        condition_scope = ""
        for condition_slug in sorted(condition_scopes, key=len, reverse=True):
            if stem == condition_slug or stem.startswith(f"{condition_slug}_"):
                condition_scope = condition_scopes[condition_slug]
                break
        if not condition_scope:
            global_prefixes = (
                "absorbance",
                "cfp",
                "cfu",
                "fold",
                "gfp",
                "initial_normalized",
                "intensity",
                "luminescence",
                "mic",
                "normalized",
                "od",
                "peak_normalized",
                "rfp",
                "wavelength",
                "yfp",
            )
            condition_scope = (
                "All conditions"
                if stem.startswith(global_prefixes)
                else "Other conditions"
            )

    normalized = "normalized" in stem or "_norm0" in stem
    fold_change = "fold_change" in stem or "fold_ref" in stem
    ratio = bool(
        re.search(
            r"(?:cfp|gfp|intensity|luminescence|rfp|yfp)_od\d+",
            stem,
        )
    )
    intensity = "intensity" in stem or "luminescence" in stem
    wavelength = bool(
        re.search(r"(?:^|_)(?:cfp|gfp|od\d+|rfp|wavelength|yfp)(?:_|$)", stem)
    )

    if fold_change:
        plot_type = "Fold change"
    elif normalized and ratio:
        plot_type = "Normalized wavelength / OD"
    elif ratio:
        plot_type = "Wavelength / OD"
    elif normalized and intensity:
        plot_type = "Normalized intensity"
    elif intensity:
        plot_type = "Intensity"
    elif normalized and wavelength:
        plot_type = "Normalized wavelength"
    elif wavelength:
        plot_type = "Wavelength"
    elif "curve_fit" in parent_text:
        plot_type = "Curve fit"
    else:
        plot_type = "Other"

    if re.search(r"(?:^|_)log_y(?:_|$)", stem):
        axis_scale = "Log Y"
    elif re.search(r"(?:^|_)linear_y(?:_|$)", stem):
        axis_scale = "Linear Y"
    else:
        axis_scale = "Unspecified"

    if "initial_normalized" in stem:
        normalization_basis = "Initial"
    elif "peak_normalized" in stem:
        normalization_basis = "Peak"
    else:
        normalization_basis = "None"

    if "per_replicate" in stem:
        data_display = "Per replicate"
    elif "curve_fit" in parent_text:
        data_display = "Other"
    else:
        data_display = "Mean"

    return {
        "family": _group_label(relative_parent),
        "condition_scope": condition_scope,
        "plot_type": plot_type,
        "axis_scale": axis_scale,
        "normalization_basis": normalization_basis,
        "data_display": data_display,
    }


def _discover_plot_groups(
    results_folder: Path,
    condition_scopes: dict[str, str] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    condition_scopes = condition_scopes or {}
    pdf_paths = sorted(
        (
            path
            for path in results_folder.rglob("*.pdf")
            if _is_visible_artifact(path)
        ),
        key=lambda p: _natural_key(str(p.relative_to(results_folder))),
    )
    plot_groups = []
    covered_pdf_paths: set[Path] = set()
    indexed_parents: set[Path] = set()

    for index_path in sorted(
        results_folder.rglob("plot_index.json"),
        key=lambda path: _natural_key(str(path.relative_to(results_folder))),
    ):
        if not _is_visible_artifact(index_path):
            continue
        try:
            index = json.loads(index_path.read_text(encoding="utf-8"))
            output_stem = str(index["output_stem"])
            indexed_plots = index["plots"]
            pdf_path = (
                results_folder / str(index["pdf_relative_path"])
            ).resolve()
            pdf_path.relative_to(results_folder.resolve())
        except (
            OSError,
            KeyError,
            TypeError,
            ValueError,
            json.JSONDecodeError,
        ):
            continue
        if (
            not isinstance(indexed_plots, list)
            or not pdf_path.is_file()
            or not _is_visible_artifact(pdf_path)
        ):
            continue

        relative_parent = index_path.parent.relative_to(results_folder)
        analysis = is_analysis_plot(relative_parent, index.get("producer"))
        indexed_parents.add(index_path.parent.resolve())
        covered_pdf_paths.add(pdf_path)
        plots = []
        preview_paths: dict[int, Path] | None = None
        for value in indexed_plots:
            if not isinstance(value, dict):
                continue
            try:
                page = int(value["page"])
                key = str(value["key"])
                title = str(value["title"])
                svg_path = (
                    results_folder / str(value["svg_relative_path"])
                ).resolve()
                svg_path.relative_to(results_folder.resolve())
            except (KeyError, TypeError, ValueError):
                continue
            classification = _classify_plot(
                svg_path,
                relative_parent,
                condition_scopes,
            )
            svg_available = svg_path.is_file()
            if svg_available:
                preview_href = _relative_href(svg_path, results_folder)
                open_href = preview_href
                preview_kind = "svg"
            else:
                pdf_href = _relative_href(pdf_path, results_folder)
                if preview_paths is None:
                    preview_pages = [
                        indexed_value.get("page")
                        for indexed_value in indexed_plots
                        if isinstance(indexed_value, dict)
                    ]
                    preview_folder = (
                        index_path.parent
                        / PLOT_PREVIEW_DIRNAME
                        / re.sub(r"[^A-Za-z0-9_.-]+", "_", output_stem)
                    )
                    try:
                        preview_paths = _render_pdf_page_previews(
                            pdf_path,
                            preview_folder,
                            preview_pages,
                        )
                    except (OSError, TypeError, ValueError):
                        preview_paths = {}
                preview_path = preview_paths.get(page)
                if preview_path is not None:
                    preview_href = _relative_href(preview_path, results_folder)
                    open_href = preview_href
                    preview_kind = "image"
                else:
                    preview_href = f"{pdf_href}#page={page}"
                    open_href = preview_href
                    preview_kind = "pdf"
            plots.append(
                {
                    "key": key,
                    "svg_download_id": f"{output_stem}:{key}",
                    "title": _numbered_plot_title(title, page, analysis=analysis),
                    "href": preview_href,
                    "open_href": open_href,
                    "preview_kind": preview_kind,
                    "svg_available": svg_available,
                    **classification,
                    "search_text": (
                        f"{key} {output_stem} {title} "
                        f"{classification['family']} "
                        f"{classification['condition_scope']} "
                        f"{classification['plot_type']} "
                        f"{classification['axis_scale']} "
                        f"{classification['normalization_basis']} "
                        f"{classification['data_display']}"
                    )
                    .replace("_", " ")
                    .casefold(),
                }
            )
        if not plots:
            continue
        plot_groups.append(
            {
                "id": f"plot-group-{len(plot_groups) + 1}",
                "label": _group_label(relative_parent),
                "count": len(plots),
                "pdfs": [
                    {
                        "label": pdf_path.name,
                        "href": _relative_href(pdf_path, results_folder),
                        "size": _human_size(pdf_path.stat().st_size),
                    }
                ],
                "plots": plots,
            }
        )

    svg_paths = sorted(
        (
            path
            for path in results_folder.rglob("*.svg")
            if _is_visible_artifact(path)
            and path.parent.resolve() not in indexed_parents
        ),
        key=lambda p: (_natural_key(str(p.parent)), _natural_key(p.name)),
    )
    grouped: dict[str, list[Path]] = {}
    for path in svg_paths:
        relative_parent = path.parent.relative_to(results_folder)
        grouped.setdefault(relative_parent.as_posix(), []).append(path)

    for parent_string, paths in grouped.items():
        relative_parent = Path(parent_string)
        analysis = is_analysis_plot(relative_parent)
        group_stem = relative_parent.name
        matching_pdfs = [path for path in pdf_paths if path.stem == group_stem]
        covered_pdf_paths.update(matching_pdfs)
        plots = []
        for plot_position, path in enumerate(paths, start=1):
            classification = _classify_plot(path, relative_parent, condition_scopes)
            number_match = re.match(r"^(\d+)[_-]+", path.stem)
            plot_number = (
                int(number_match.group(1)) if number_match else plot_position
            )
            plots.append(
                {
                    "key": path.stem,
                    "svg_download_id": f"{group_stem}:{path.stem}",
                    "title": _numbered_plot_title(
                        _title_from_stem(path.stem),
                        plot_number,
                        analysis=analysis,
                    ),
                    "href": _relative_href(path, results_folder),
                    "open_href": _relative_href(path, results_folder),
                    "preview_kind": "svg",
                    "svg_available": True,
                    **classification,
                    "search_text": (
                        f"{path.stem} {parent_string} "
                        f"{classification['family']} "
                        f"{classification['condition_scope']} "
                        f"{classification['plot_type']} "
                        f"{classification['axis_scale']} "
                        f"{classification['normalization_basis']} "
                        f"{classification['data_display']}"
                    )
                    .replace("_", " ")
                    .casefold(),
                }
            )
        plot_groups.append(
            {
                "id": f"plot-group-{len(plot_groups) + 1}",
                "label": _group_label(relative_parent),
                "count": len(paths),
                "pdfs": [
                    {
                        "label": path.name,
                        "href": _relative_href(path, results_folder),
                        "size": _human_size(path.stat().st_size),
                    }
                    for path in matching_pdfs
                ],
                "plots": plots,
            }
        )

    pdf_fallbacks = [
        {
            "title": _title_from_stem(path.stem),
            "href": _relative_href(path, results_folder),
            "size": _human_size(path.stat().st_size),
        }
        for path in pdf_paths
        if path not in covered_pdf_paths
    ]
    return plot_groups, pdf_fallbacks


def _discover_file_links(
    experiment_path: Path,
    output_dir: Path,
    output_name: str = DEFAULT_OUTPUT_FILE,
) -> list[dict[str, Any]]:
    candidates = []
    for path in experiment_path.iterdir():
        if path.is_file() and _is_visible_artifact(path):
            candidates.append(path)
    for folder_name in ("raw_data", "results"):
        folder = experiment_path / folder_name
        if not folder.exists():
            continue
        for path in folder.rglob("*"):
            if not path.is_file() or not _is_visible_artifact(path):
                continue
            if path.suffix.casefold() == ".svg":
                continue
            if path.name in {DEFAULT_OUTPUT_FILE, output_name, "run_manifest.json"}:
                continue
            candidates.append(path)

    unique_paths = sorted(
        set(candidates),
        key=lambda p: _natural_key(str(p.relative_to(experiment_path))),
    )
    return [
        {
            "label": str(path.relative_to(experiment_path)),
            "href": _relative_href(path, output_dir),
            "kind": path.suffix.lstrip(".").upper() or "FILE",
            "size": _human_size(path.stat().st_size),
        }
        for path in unique_paths
    ]


def _deep_merge(base: dict[str, Any], update: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in update.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _write_json_atomic(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        suffix=".json",
        delete=False,
    )
    temp_path = Path(handle.name)
    try:
        with handle:
            json.dump(value, handle, indent=2, ensure_ascii=False, allow_nan=False)
            handle.write("\n")
        os.replace(temp_path, path)
    finally:
        if temp_path.exists():
            temp_path.unlink()


def _write_text_atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        suffix=".html",
        delete=False,
    )
    temp_path = Path(handle.name)
    try:
        with handle:
            handle.write(text)
        os.replace(temp_path, path)
    finally:
        if temp_path.exists():
            temp_path.unlink()


def generate_experiment_hub(
    experiment_path: str | Path,
    reporting_config: dict[str, Any] | None = None,
    run_manifest: dict[str, Any] | None = None,
) -> Path:
    """Generate ``results/experiment_hub.html`` from persisted run artifacts."""
    experiment_path = Path(experiment_path).expanduser().resolve()
    if not experiment_path.is_dir():
        raise FileNotFoundError(f"Experiment folder not found: {experiment_path}")

    reporting_config = dict(reporting_config or {})
    results_folder = experiment_path / "results"
    results_folder.mkdir(parents=True, exist_ok=True)

    output_name = str(reporting_config.get("output_file", DEFAULT_OUTPUT_FILE))
    if Path(output_name).name != output_name:
        raise ValueError("reporting.output_file must be a filename inside the results folder.")
    output_path = results_folder / output_name

    page_size = int(reporting_config.get("rows_per_page", DEFAULT_PAGE_SIZE))
    if page_size <= 0:
        raise ValueError("reporting.rows_per_page must be a positive integer.")

    config = _load_yaml(experiment_path / "master_config.yaml")
    datasets = []
    warnings = []
    section_enabled = {
        "raw": bool(reporting_config.get("include_raw_data", True)),
        "final": bool(reporting_config.get("include_final_data", True)),
        "analysis": bool(reporting_config.get("include_analysis", True)),
    }
    for spec in _discover_workbooks(experiment_path):
        if not section_enabled.get(spec.section, True):
            continue
        workbook_datasets, workbook_warnings = _serialize_workbook(
            spec,
            results_folder,
            len(datasets) + 1,
        )
        datasets.extend(workbook_datasets)
        warnings.extend(workbook_warnings)

    plate_setup, plate_setup_warnings = _serialize_plate_setup(
        experiment_path,
        results_folder,
    )
    warnings.extend(plate_setup_warnings)

    condition_scopes = _condition_scope_map(datasets)
    plot_groups, pdf_fallbacks = _discover_plot_groups(results_folder, condition_scopes)
    all_plots = [plot for group in plot_groups for plot in group["plots"]]
    plot_filters = {
        "families": sorted(
            {plot["family"] for plot in all_plots},
            key=_natural_key,
        ),
        "condition_scopes": [
            label
            for label in (
                "All conditions",
                "Experimental conditions",
                "Controls",
                "Other conditions",
            )
            if any(plot["condition_scope"] == label for plot in all_plots)
        ],
        "plot_types": [
            label
            for label in (
                "Intensity",
                "Normalized intensity",
                "Wavelength",
                "Normalized wavelength",
                "Wavelength / OD",
                "Normalized wavelength / OD",
                "Fold change",
                "Curve fit",
                "Other",
            )
            if any(plot["plot_type"] == label for plot in all_plots)
        ],
        "axis_scales": [
            label
            for label in ("Linear Y", "Log Y", "Unspecified")
            if any(plot["axis_scale"] == label for plot in all_plots)
        ],
        "normalization_bases": [
            label
            for label in ("Initial", "Peak", "None")
            if any(plot["normalization_basis"] == label for plot in all_plots)
        ],
        "data_displays": [
            label
            for label in ("Mean", "Per replicate", "Other")
            if any(plot["data_display"] == label for plot in all_plots)
        ],
    }
    file_links = _discover_file_links(experiment_path, results_folder, output_name)

    dataset_summary = {
        section: {
            "sheets": sum(dataset["section"] == section for dataset in datasets),
            "rows": sum(dataset["row_count"] for dataset in datasets if dataset["section"] == section),
        }
        for section in ("raw", "final", "analysis")
    }
    generated_at = datetime.now().astimezone().isoformat(timespec="seconds")
    base_manifest = {
        "experiment": experiment_path.name,
        "generated_at": generated_at,
        "status": "completed",
        "pipeline": _pipeline_summary(config),
        "datasets": dataset_summary,
        "artifacts": {
            "plate_setup_sheets": len(plate_setup["sheets"]) if plate_setup else 0,
            "plot_groups": len(plot_groups),
            "plots": sum(group["count"] for group in plot_groups),
            "pdf_fallbacks": len(pdf_fallbacks),
            "files": len(file_links),
        },
        "warnings": warnings,
        "report": str(output_path.relative_to(experiment_path)),
    }
    manifest = _deep_merge(base_manifest, run_manifest or {})
    manifest["generated_at"] = generated_at
    manifest["report"] = str(output_path.relative_to(experiment_path))
    manifest["warnings"] = list(dict.fromkeys(base_manifest["warnings"] + manifest.get("warnings", [])))

    manifest_path = results_folder / "run_manifest.json"
    _write_json_atomic(manifest_path, manifest)

    environment = Environment(
        loader=FileSystemLoader(TEMPLATE_ROOT),
        autoescape=select_autoescape(("html", "xml")),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    template = environment.get_template("experiment_hub.html.j2")
    html = template.render(
        experiment_name=experiment_path.name,
        generated_at=generated_at,
        manifest=manifest,
        pipeline=manifest.get("pipeline", {}),
        dataset_summary=dataset_summary,
        datasets=datasets,
        datasets_json=_json_for_html(datasets),
        plate_setup=plate_setup,
        plot_groups=plot_groups,
        plot_filters=plot_filters,
        pdf_fallbacks=pdf_fallbacks,
        file_links=file_links,
        config_table=_settings_table(config),
        manifest_table=_settings_table(manifest),
        page_size=page_size,
        page_sizes=sorted({25, 50, 100, 250, page_size}),
        config_href=(
            _relative_href(experiment_path / "master_config.yaml", results_folder)
            if (experiment_path / "master_config.yaml").exists()
            else None
        ),
        manifest_href=_relative_href(manifest_path, results_folder),
    )
    _write_text_atomic(output_path, html)
    print(f"Saved experiment hub to '{output_path}'.")
    return output_path


def resolve_experiment_folder(
    folder: str | Path,
    experiment_root: Path = EXPERIMENT_ROOT,
) -> Path:
    """Resolve an absolute path, folder name, or unique run prefix."""
    raw = Path(folder).expanduser()
    if raw.is_dir():
        return raw.resolve()

    direct = experiment_root / raw
    if direct.is_dir():
        return direct.resolve()

    matches = sorted(
        path
        for path in experiment_root.glob(f"{raw.name}*")
        if path.is_dir()
    )
    if len(matches) == 1:
        return matches[0].resolve()
    if not matches:
        raise FileNotFoundError(f"No experiment folder matched '{folder}'.")
    match_list = "\n".join(f"  - {path.name}" for path in matches)
    raise ValueError(f"Multiple experiment folders matched '{folder}':\n{match_list}")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate an offline HTML hub for a completed experiment run."
    )
    parser.add_argument(
        "folder",
        nargs="?",
        help="Experiment folder path, exact folder name, or unique run prefix.",
    )
    parser.add_argument(
        "--folder",
        dest="folder_option",
        help="Alternative named form of the experiment folder argument.",
    )
    parser.add_argument(
        "--output-file",
        default=DEFAULT_OUTPUT_FILE,
        help=f"HTML filename written inside results/ (default: {DEFAULT_OUTPUT_FILE}).",
    )
    parser.add_argument(
        "--rows-per-page",
        type=int,
        default=DEFAULT_PAGE_SIZE,
        help=f"Initial table page size (default: {DEFAULT_PAGE_SIZE}).",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    folder_value = args.folder_option or args.folder
    if not folder_value:
        raise SystemExit("Provide an experiment folder path, name, or unique prefix.")
    experiment_path = resolve_experiment_folder(folder_value)
    generate_experiment_hub(
        experiment_path,
        {
            "output_file": args.output_file,
            "rows_per_page": args.rows_per_page,
        },
    )


if __name__ == "__main__":
    main()
