"""Disposable, single-page plot previews for the native Run Hub gallery."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
import pandas as pd

from .controller import RunRecord, describe_run
from .plot_workspace import SvgPlotDownload, list_svg_plot_downloads


PREVIEW_DIRNAME = ".plot_previews"
PREVIEW_DPI = 120
PREVIEW_QUALITY = 88


@dataclass(frozen=True)
class PlotPreview:
    """One canonical plot and its existing native-gallery visual source."""

    plot: SvgPlotDownload
    path: Path | None
    kind: str
    plot_set: str
    condition_scope: str
    plot_type: str
    data_display: str
    axis_scale: str
    normalization_basis: str

    @property
    def available(self) -> bool:
        return self.path is not None

    @property
    def search_text(self) -> str:
        """Stable, user-visible metadata searched by the native gallery."""
        return " ".join(
            (
                self.plot.label,
                self.plot.id,
                self.plot.key,
                self.plot.output_stem,
                self.plot_set,
                self.condition_scope,
                self.plot_type,
                self.data_display,
                self.axis_scale,
                self.normalization_basis,
            )
        ).replace("_", " ").casefold()


def _record(run: RunRecord | str | Path) -> RunRecord:
    return run if isinstance(run, RunRecord) else describe_run(run)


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


def _plot_set(relative_parent: Path) -> str:
    parts = [part for part in relative_parent.parts if part.casefold() != "svg"]
    return " · ".join(_title_from_stem(part) for part in parts) if parts else "Plots"


def _slugify(value: object) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "_", str(value)).strip("_").casefold()


def _final_workbook(record: RunRecord) -> Path | None:
    results = record.path / "results"
    for candidate in (results / "final_data.xlsx", results / "final_data_legacy.xlsx"):
        if candidate.is_file():
            return candidate
    return next(iter(sorted(results.glob("final*.xlsx"))), None)


def _condition_scopes(record: RunRecord) -> dict[str, str]:
    """Read persisted condition/control labels without importing HTML reporting."""
    workbook_path = _final_workbook(record)
    if workbook_path is None:
        return {}
    try:
        workbook = pd.ExcelFile(workbook_path)
    except (OSError, ValueError):
        return {}

    scope_by_slug: dict[str, str] = {}
    try:
        for sheet_name in workbook.sheet_names:
            try:
                frame = pd.read_excel(workbook, sheet_name=sheet_name)
            except (OSError, ValueError):
                continue
            column_lookup = {
                str(column).strip().casefold(): column for column in frame.columns
            }
            label_column = next(
                (
                    column_lookup[name]
                    for name in ("condition_reporter", "reporter", "condition")
                    if name in column_lookup
                ),
                None,
            )
            control_column = next(
                (
                    column_lookup[name]
                    for name in ("control", "control_type")
                    if name in column_lookup
                ),
                None,
            )
            if label_column is None:
                continue
            for _, row in frame.iterrows():
                label = row[label_column]
                if pd.isna(label) or str(label).strip() == "":
                    continue
                slug = _slugify(label)
                control = ""
                if control_column is not None:
                    value = row[control_column]
                    control = "" if pd.isna(value) else str(value).strip().casefold()
                if slug == "blank" or control in {"negative", "positive", "control"}:
                    scope_by_slug[slug] = "Controls"
                elif control == "experimental":
                    scope_by_slug[slug] = "Experimental conditions"
                else:
                    scope_by_slug.setdefault(slug, "Other conditions")
    finally:
        workbook.close()
    return scope_by_slug


def _relative_parent(record: RunRecord, plot: SvgPlotDownload) -> Path:
    results = (record.path / "results").resolve()
    parent = plot.index_path.parent if plot.index_path is not None else plot.svg_path.parent
    try:
        return parent.resolve().relative_to(results)
    except ValueError:
        return Path()


def _classify_plot(
    record: RunRecord,
    plot: SvgPlotDownload,
    condition_scopes: dict[str, str],
) -> dict[str, str]:
    """Match the portable report's plot classification without an HTML dependency."""
    stem = re.sub(r"^\d+[_-]+", "", plot.svg_path.stem.casefold())
    relative_parent = _relative_parent(record, plot)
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
                "absorbance", "cfp", "cfu", "fold", "gfp", "initial_normalized",
                "intensity", "luminescence", "mic", "normalized", "od",
                "peak_normalized", "rfp", "wavelength", "yfp",
            )
            condition_scope = "All conditions" if stem.startswith(global_prefixes) else "Other conditions"

    normalized = "normalized" in stem or "_norm0" in stem
    fold_change = "fold_change" in stem or "fold_ref" in stem
    ratio = bool(re.search(r"(?:cfp|gfp|intensity|luminescence|rfp|yfp)_od\d+", stem))
    intensity = "intensity" in stem or "luminescence" in stem
    wavelength = bool(re.search(r"(?:^|_)(?:cfp|gfp|od\d+|rfp|wavelength|yfp)(?:_|$)", stem))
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

    axis_scale = (
        "Log Y" if re.search(r"(?:^|_)log_y(?:_|$)", stem)
        else "Linear Y" if re.search(r"(?:^|_)linear_y(?:_|$)", stem)
        else "Unspecified"
    )
    normalization_basis = (
        "Initial" if "initial_normalized" in stem
        else "Peak" if "peak_normalized" in stem
        else "None"
    )
    data_display = (
        "Per replicate" if "per_replicate" in stem
        else "Other" if "curve_fit" in parent_text
        else "Mean"
    )
    return {
        "plot_set": _plot_set(relative_parent),
        "condition_scope": condition_scope,
        "plot_type": plot_type,
        "data_display": data_display,
        "axis_scale": axis_scale,
        "normalization_basis": normalization_basis,
    }


def _index_payload(plot: SvgPlotDownload) -> dict | None:
    if plot.index_path is None:
        return None
    try:
        value = json.loads(plot.index_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return value if isinstance(value, dict) else None


def _indexed_pdf_path(record: RunRecord, plot: SvgPlotDownload) -> Path | None:
    payload = _index_payload(plot)
    if payload is None:
        return None
    try:
        candidate = (record.path / "results" / str(payload["pdf_relative_path"])).resolve()
        candidate.relative_to((record.path / "results").resolve())
    except (KeyError, TypeError, ValueError):
        return None
    return candidate if candidate.is_file() else None


def _preview_folder(plot: SvgPlotDownload) -> Path | None:
    if plot.index_path is None:
        return None
    safe_stem = re.sub(r"[^A-Za-z0-9_.-]+", "_", plot.output_stem)
    return plot.index_path.parent / PREVIEW_DIRNAME / safe_stem


def _cached_preview(record: RunRecord, plot: SvgPlotDownload) -> Path | None:
    folder = _preview_folder(plot)
    if folder is None:
        return None
    path = folder / f"{plot.page:04d}.jpg"
    if not path.is_file():
        return None
    pdf_path = _indexed_pdf_path(record, plot)
    metadata_path = folder / "source.json"
    if pdf_path is None or not metadata_path.is_file():
        return path
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    source = pdf_path.stat()
    current = {
        "source": str(pdf_path.resolve()),
        "mtime_ns": source.st_mtime_ns,
        "size": source.st_size,
        "dpi": PREVIEW_DPI,
        "quality": PREVIEW_QUALITY,
    }
    cached_pages = metadata.get("pages")
    if isinstance(cached_pages, list):
        try:
            contains_page = plot.page in {int(page) for page in cached_pages}
        except (TypeError, ValueError):
            return None
    else:
        try:
            contains_page = int(metadata.get("last_page", 0)) >= plot.page
        except (TypeError, ValueError):
            return None
    return (
        path
        if all(metadata.get(key) == value for key, value in current.items())
        and contains_page
        else None
    )


def list_plot_previews(
    run: RunRecord | str | Path,
    plots: tuple[SvgPlotDownload, ...] | None = None,
) -> tuple[PlotPreview, ...]:
    """List gallery sources without generating SVGs or image previews."""
    record = _record(run)
    candidates = plots if plots is not None else list_svg_plot_downloads(record)
    condition_scopes = _condition_scopes(record)
    previews = []
    for plot in candidates:
        cached_path = _cached_preview(record, plot)
        classification = _classify_plot(record, plot, condition_scopes)
        previews.append(
            PlotPreview(
                plot=plot,
                path=plot.svg_path if plot.svg_path.is_file() else cached_path,
                kind="svg" if plot.svg_path.is_file() else "image" if cached_path else "missing",
                **classification,
            )
        )
    return tuple(previews)


def _write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        suffix=".tmp",
        delete=False,
    ) as handle:
        json.dump(value, handle, indent=2, sort_keys=True)
        handle.write("\n")
        temporary_path = Path(handle.name)
    temporary_path.replace(path)


def _render_index_previews(
    record: RunRecord,
    plots: tuple[SvgPlotDownload, ...],
) -> int:
    first_plot = plots[0]
    pdf_path = _indexed_pdf_path(record, first_plot)
    folder = _preview_folder(first_plot)
    if pdf_path is None or folder is None:
        return 0
    pages = sorted({plot.page for plot in plots})
    if not pages:
        return 0
    ghostscript = shutil.which("gs")
    if ghostscript is None:
        raise RuntimeError("Ghostscript `gs` is required to prepare PDF plot previews.")
    source = pdf_path.stat()
    signature = {
        "source": str(pdf_path.resolve()),
        "mtime_ns": source.st_mtime_ns,
        "size": source.st_size,
        "dpi": PREVIEW_DPI,
        "quality": PREVIEW_QUALITY,
    }
    metadata_path = folder / "source.json"
    try:
        cached_signature = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        cached_signature = None
    cached_pages = set()
    if isinstance(cached_signature, dict) and all(
        cached_signature.get(key) == value for key, value in signature.items()
    ):
        raw_pages = cached_signature.get("pages")
        if isinstance(raw_pages, list):
            try:
                cached_pages = {int(page) for page in raw_pages}
            except (TypeError, ValueError):
                cached_pages = set()
        else:
            try:
                cached_pages = set(range(1, int(cached_signature.get("last_page", 0)) + 1))
            except (TypeError, ValueError):
                cached_pages = set()
    expected = {page: folder / f"{page:04d}.jpg" for page in pages}
    pages_to_render = [
        page for page in pages
        if page not in cached_pages or not expected[page].is_file()
    ]
    if not pages_to_render:
        return 0
    folder.parent.mkdir(parents=True, exist_ok=True)
    temporary_folder = Path(tempfile.mkdtemp(prefix="run-hub-previews-", dir=folder.parent))
    try:
        rendered = {}
        for page in pages_to_render:
            temporary_path = temporary_folder / f"{page:04d}.jpg"
            subprocess.run(
                [
                    ghostscript,
                    "-q",
                    "-dSAFER",
                    "-dBATCH",
                    "-dNOPAUSE",
                    "-dUseCropBox",
                    "-sDEVICE=jpeg",
                    f"-dJPEGQ={PREVIEW_QUALITY}",
                    "-dTextAlphaBits=4",
                    "-dGraphicsAlphaBits=4",
                    f"-r{PREVIEW_DPI}",
                    f"-dFirstPage={page}",
                    f"-dLastPage={page}",
                    f"-sOutputFile={temporary_path}",
                    str(pdf_path),
                ],
                check=True,
                capture_output=True,
                timeout=120,
            )
            rendered[page] = temporary_path
        if not all(path.is_file() for path in rendered.values()):
            raise RuntimeError(f"Ghostscript did not render all selected pages for {pdf_path.name}.")
        folder.mkdir(parents=True, exist_ok=True)
        for page, source_path in rendered.items():
            source_path.replace(expected[page])
        metadata = {
            **signature,
            "pages": sorted(cached_pages | set(pages_to_render)),
            "last_page": max(cached_pages | set(pages_to_render)),
        }
        _write_json(metadata_path, metadata)
        return len(rendered)
    finally:
        shutil.rmtree(temporary_folder, ignore_errors=True)


def prepare_plot_previews(
    run: RunRecord | str | Path,
    plot_ids: tuple[str, ...] | None = None,
) -> int:
    """Build disposable JPEG previews for selected indexed plots, never SVGs."""
    record = _record(run)
    selected = tuple(
        plot
        for plot in list_svg_plot_downloads(record)
        if plot_ids is None or plot.id in plot_ids
    )
    by_index: dict[Path, list[SvgPlotDownload]] = {}
    for plot in selected:
        if plot.svg_path.is_file() or plot.index_path is None:
            continue
        by_index.setdefault(plot.index_path, []).append(plot)
    return sum(
        _render_index_previews(record, tuple(group))
        for group in by_index.values()
    )
