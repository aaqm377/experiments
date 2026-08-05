#!/usr/bin/env python3
"""Embedded results, plotting drafts, and restorable plot-version snapshots."""

from __future__ import annotations

import copy
import difflib
import hashlib
import importlib
import json
import os
import re
import shutil
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Mapping
from urllib.parse import unquote, urlparse

import yaml

from .config_builder import parse_master_config_draft
from .controller import EXPERIMENT_ROOT, RunRecord, _is_within, describe_run
from functions.pipeline_stages import load_stage_cache


VERSION_FOLDER_NAME = ".plot_versions"
PLOT_SUFFIXES = {".pdf", ".png", ".svg"}
PLOT_INDEX_NAME = "plot_index.json"
VERSION_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]+$")
TOP_LEVEL_KEY_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*\s*:")
LOCAL_ASSET_PATTERN = re.compile(
    r"(?P<prefix>\b(?:src|href|data)=(?P<quote>[\"']))"
    r"(?P<value>[^\"']+)"
    r"(?P=quote)"
)
PLOT_CARD_TITLE_PATTERN = re.compile(
    r'(?P<prefix><figure\s+class="plot-card".*?'
    r'data-plot-key="(?P<key>[^"]+)".*?'
    r'<span\s+class="plot-title">)'
    r'(?P<title>.*?)'
    r'(?P<suffix></span>)',
    re.DOTALL,
)
EMBEDDED_REPORT_FORMAT_VERSION = 4


@dataclass(frozen=True)
class PlotConfigDraft:
    """A plotting-only configuration edit ready for a queued rerun."""

    params: dict
    config_text: str
    diff_text: str
    issues: tuple

    @property
    def valid(self) -> bool:
        return not any(issue.severity == "error" for issue in self.issues)

    @property
    def changed(self) -> bool:
        return bool(self.diff_text.strip())


@dataclass(frozen=True)
class PlotVersion:
    """One immutable snapshot of a run's plotting configuration and outputs."""

    id: str
    path: Path
    run_name: str
    created_at: str
    reason: str
    job_id: str | None
    plots: tuple[dict, ...]

    @classmethod
    def from_path(cls, path: Path) -> "PlotVersion":
        metadata_path = path / "metadata.json"
        value = json.loads(metadata_path.read_text(encoding="utf-8"))
        return cls(
            id=str(value["id"]),
            path=path.resolve(),
            run_name=str(value["run_name"]),
            created_at=str(value["created_at"]),
            reason=str(value.get("reason") or "Plot snapshot"),
            job_id=str(value["job_id"]) if value.get("job_id") else None,
            plots=tuple(
                dict(plot)
                for plot in value.get("plots", ())
                if isinstance(plot, Mapping)
            ),
        )

    def table_row(self) -> dict[str, object]:
        return {
            "Version": self.id,
            "Created": self.created_at,
            "Reason": self.reason,
            "Plots": len(self.plots),
            "Job": self.job_id or "—",
        }


@dataclass(frozen=True)
class PlotComparison:
    """One stable plot identity across the current and selected version."""

    key: str
    title: str
    status: str
    current_path: Path | None
    previous_path: Path | None

    @property
    def label(self) -> str:
        return f"{self.title} · {self.status}"


@dataclass(frozen=True)
class SvgPlotDownload:
    """One indexed PDF page that can be regenerated as a specific SVG."""

    id: str
    key: str
    title: str
    page: int
    output_stem: str
    svg_path: Path
    index_path: Path | None

    @property
    def label(self) -> str:
        return (
            f"{_numbered_plot_title(self.title, self.page)} · "
            f"{self.output_stem} page {self.page}"
        )


def _numbered_plot_title(title: str, number: int) -> str:
    """Prefix a human-facing plot title without duplicating indexed titles."""
    if re.match(r"^\(\d+\)\s+", title):
        return title
    return f"({number}) {title}"


def _record(run: RunRecord | str | Path) -> RunRecord:
    return run if isinstance(run, RunRecord) else describe_run(run)


def _load_mapping(path: Path) -> dict:
    try:
        value = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise FileNotFoundError(f"Configuration not found: {path}") from None
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"Expected a YAML mapping in {path}.")
    return value


def plotting_params_yaml(run: RunRecord | str | Path) -> str:
    """Return only the editable plotting parameters for a run."""
    record = _record(run)
    config = _load_mapping(record.path / "master_config.yaml")
    plotting = config.get("plotting")
    params = plotting.get("params") if isinstance(plotting, dict) else None
    if not isinstance(params, dict):
        raise ValueError("master_config.yaml has no plotting.params mapping.")
    return yaml.safe_dump(
        params,
        sort_keys=False,
        default_flow_style=False,
        width=1000,
    )


def _replace_top_level_section(
    text: str,
    section: str,
    replacement: str,
) -> str:
    lines = text.splitlines(keepends=True)
    start = next(
        (
            index
            for index, line in enumerate(lines)
            if re.match(rf"^{re.escape(section)}\s*:", line)
        ),
        None,
    )
    if start is None:
        raise ValueError(f"master_config.yaml has no top-level {section!r} section.")
    end = len(lines)
    for index in range(start + 1, len(lines)):
        line = lines[index]
        if line.strip() and not line[0].isspace() and TOP_LEVEL_KEY_PATTERN.match(line):
            end = index
            break
    normalized = replacement.rstrip() + "\n"
    return "".join((*lines[:start], normalized, *lines[end:]))


def build_plot_config_draft(
    run: RunRecord | str | Path,
    params_text: str,
) -> PlotConfigDraft:
    """Validate a plotting-parameter edit while preserving all other sections."""
    record = _record(run)
    config_path = record.path / "master_config.yaml"
    current_text = config_path.read_text(encoding="utf-8")
    current = _load_mapping(config_path)
    try:
        params = yaml.safe_load(params_text)
    except yaml.YAMLError as exc:
        raise ValueError(f"Plotting parameter YAML is invalid: {exc}") from exc
    if not isinstance(params, dict):
        raise ValueError("Plotting parameters must contain one YAML mapping.")

    plotting = current.get("plotting")
    if not isinstance(plotting, dict):
        raise ValueError("master_config.yaml has no plotting section.")
    current_params = plotting.get("params")
    if not isinstance(current_params, dict):
        raise ValueError("master_config.yaml has no plotting.params mapping.")
    if params.get("module_type") != current_params.get("module_type"):
        raise ValueError(
            "The plotting module cannot be changed from the results workspace."
        )

    updated = copy.deepcopy(current)
    updated["plotting"]["params"] = params
    plotting_block = yaml.safe_dump(
        {"plotting": updated["plotting"]},
        sort_keys=False,
        default_flow_style=False,
        width=1000,
    )
    updated_text = _replace_top_level_section(
        current_text,
        "plotting",
        plotting_block,
    )
    preview = parse_master_config_draft(
        updated_text,
        expected_data_file=str(current.get("data_file") or ""),
    )
    diff = "".join(
        difflib.unified_diff(
            current_text.splitlines(keepends=True),
            updated_text.splitlines(keepends=True),
            fromfile="current/master_config.yaml",
            tofile="draft/master_config.yaml",
        )
    )
    return PlotConfigDraft(
        params=params,
        config_text=updated_text,
        diff_text=diff,
        issues=preview.issues,
    )


def validate_queued_plot_config(
    run: RunRecord | str | Path,
    config_text: str,
) -> None:
    """Ensure a worker-time config changes only the plotting section."""
    record = _record(run)
    current = _load_mapping(record.path / "master_config.yaml")
    preview = parse_master_config_draft(
        config_text,
        expected_data_file=str(current.get("data_file") or ""),
    )
    if not preview.valid:
        messages = "; ".join(
            f"{issue.path}: {issue.message}"
            for issue in preview.issues
            if issue.severity == "error"
        )
        raise ValueError(f"Queued plotting configuration is invalid: {messages}")
    candidate = copy.deepcopy(preview.config)
    current_without_plotting = copy.deepcopy(current)
    candidate_plotting = candidate.pop("plotting", None)
    current_plotting = current_without_plotting.pop("plotting", None)
    if candidate != current_without_plotting:
        raise ValueError(
            "Queued plotting reruns may change only the plotting section."
        )
    if not isinstance(candidate_plotting, dict) or not isinstance(
        current_plotting, dict
    ):
        raise ValueError("Both configurations must contain a plotting section.")
    if candidate_plotting.get("file") != current_plotting.get("file"):
        raise ValueError("Queued plotting reruns cannot change plotting.file.")
    candidate_module = candidate_plotting.get("params", {}).get("module_type")
    current_module = current_plotting.get("params", {}).get("module_type")
    if candidate_module != current_module:
        raise ValueError(
            "Queued plotting reruns cannot change plotting.params.module_type."
        )


def write_config_atomic(run_path: str | Path, config_text: str) -> Path:
    """Replace a run configuration atomically."""
    run_path = Path(run_path).expanduser().resolve()
    config_path = run_path / "master_config.yaml"
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=".master_config.plot-rerun.",
        suffix=".yaml",
        dir=run_path,
        text=True,
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(config_text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, config_path)
    finally:
        temporary.unlink(missing_ok=True)
    return config_path.resolve()


def _is_plot_artifact(path: Path) -> bool:
    return (
        path.suffix.casefold() in PLOT_SUFFIXES
        or path.name == PLOT_INDEX_NAME
    )


def _visible_plot_paths(results_path: Path) -> tuple[Path, ...]:
    if not results_path.is_dir():
        return ()
    return tuple(
        sorted(
            (
                path.resolve()
                for path in results_path.rglob("*")
                if path.is_file()
                and _is_plot_artifact(path)
                and not any(
                    part.startswith(".")
                    for part in path.relative_to(results_path).parts
                )
            ),
            key=lambda path: str(path.relative_to(results_path)).casefold(),
        )
    )


def list_svg_plot_downloads(
    run: RunRecord | str | Path,
) -> tuple[SvgPlotDownload, ...]:
    """Return indexed or existing graphs available for one-click SVG download."""
    record = _record(run)
    results = (record.path / "results").resolve()
    downloads = []
    known_svg_paths: set[Path] = set()
    used_plot_numbers: dict[str, set[int]] = {}
    for index_path in sorted(
        results.rglob(PLOT_INDEX_NAME),
        key=lambda path: str(path).casefold(),
    ):
        if any(
            part.startswith(".")
            for part in index_path.relative_to(results).parts
        ):
            continue
        try:
            payload = json.loads(index_path.read_text(encoding="utf-8"))
            output_stem = str(payload["output_stem"])
            plots = payload["plots"]
        except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError):
            continue
        if not isinstance(plots, list):
            continue
        for value in plots:
            if not isinstance(value, Mapping):
                continue
            try:
                key = str(value["key"])
                title = str(value["title"])
                page = int(value["page"])
                relative_svg = Path(str(value["svg_relative_path"]))
            except (KeyError, TypeError, ValueError):
                continue
            svg_path = (results / relative_svg).resolve()
            try:
                svg_path.relative_to(results)
            except ValueError:
                continue
            downloads.append(
                SvgPlotDownload(
                    id=f"{output_stem}:{key}",
                    key=key,
                    title=title,
                    page=page,
                    output_stem=output_stem,
                    svg_path=svg_path,
                    index_path=index_path.resolve(),
                )
            )
            known_svg_paths.add(svg_path)
            used_plot_numbers.setdefault(output_stem, set()).add(page)

    if results.is_dir():
        for svg_path in sorted(
            results.rglob("*.svg"),
            key=lambda path: str(path).casefold(),
        ):
            svg_path = svg_path.resolve()
            if svg_path in known_svg_paths or any(
                part.startswith(".")
                for part in svg_path.relative_to(results).parts
            ):
                continue
            output_stem = svg_path.parent.name
            page_match = re.match(r"^(?P<page>\d+)[_-]+", svg_path.stem)
            if page_match:
                page = int(page_match.group("page"))
            else:
                page = 1
                used = used_plot_numbers.setdefault(output_stem, set())
                while page in used:
                    page += 1
            used_plot_numbers.setdefault(output_stem, set()).add(page)
            downloads.append(
                SvgPlotDownload(
                    id=f"{output_stem}:{svg_path.stem}",
                    key=svg_path.stem,
                    title=_plot_title(svg_path),
                    page=page,
                    output_stem=output_stem,
                    svg_path=svg_path,
                    index_path=None,
                )
            )
    downloads.sort(
        key=lambda item: (
            item.output_stem.casefold(),
            item.page,
            item.title.casefold(),
        )
    )
    return tuple(downloads)


def generate_plot_svg(
    run: RunRecord | str | Path,
    download_id: str,
) -> Path:
    """Generate exactly one indexed graph as an SVG in its plot SVG folder."""
    record = _record(run)
    selected = next(
        (
            item
            for item in list_svg_plot_downloads(record)
            if item.id == download_id
        ),
        None,
    )
    if selected is None:
        raise ValueError(f"Unknown SVG plot selection: {download_id}")
    if selected.svg_path.is_file():
        return selected.svg_path

    config = _load_mapping(record.path / "master_config.yaml")
    producer = {}
    if selected.index_path is not None:
        try:
            index_payload = json.loads(
                selected.index_path.read_text(encoding="utf-8")
            )
            producer_value = index_payload.get("producer", {})
            if isinstance(producer_value, dict):
                producer = producer_value
        except (OSError, TypeError, ValueError, json.JSONDecodeError):
            producer = {}

    if producer.get("stage") == "data_analysis":
        analysis = config.get("data_analysis")
        scripts = analysis.get("scripts", []) if isinstance(analysis, dict) else []
        producer_module = str(producer.get("module") or "")
        script = next(
            (
                value
                for value in scripts
                if isinstance(value, dict)
                and str(value.get("file") or "") == producer_module
            ),
            None,
        )
        analysis_params = script.get("params") if isinstance(script, dict) else None
        if not isinstance(analysis_params, dict):
            raise ValueError(
                "The indexed analysis graph no longer matches an active analysis script."
            )
        fit_plot = analysis_params.get("fit_plot")
        configured_stem = (
            fit_plot.get("output_stem", "curve_fit_plots")
            if isinstance(fit_plot, dict)
            else analysis_params.get("fit_plot_output_stem", "curve_fit_plots")
        )
        if str(configured_stem) != selected.output_stem:
            raise ValueError(
                "The analysis plot index does not match the configured output_stem. "
                "Rerun Analysis first."
            )
        module = importlib.import_module(
            f"functions.data_analysis.{producer_module}"
        )
        exporter = getattr(module, "export_plot_svg", None)
        if not callable(exporter):
            raise ValueError(
                f"Analysis module {producer_module!r} does not support on-demand SVG export."
            )
        svg_path = Path(
            exporter(
                record.path / "results",
                analysis_params,
                selected.key,
            )
        ).resolve()
        if svg_path != selected.svg_path:
            raise RuntimeError(
                f"SVG exporter returned an unexpected path: {svg_path}"
            )
        return svg_path

    plotting = config.get("plotting")
    transform = config.get("df_transform")
    if not isinstance(plotting, dict) or not isinstance(transform, dict):
        raise ValueError("The run configuration is missing plotting or transform settings.")
    plotting_file = plotting.get("file")
    plotting_params = plotting.get("params")
    transform_params = transform.get("params")
    if (
        not isinstance(plotting_file, str)
        or not isinstance(plotting_params, dict)
        or not isinstance(transform_params, dict)
    ):
        raise ValueError("The run configuration has invalid plotting settings.")
    if producer.get("module") == "shared_pdf_bundle":
        configured_stem = plotting_params.get("output_stem")
        if configured_stem is not None and str(configured_stem) != selected.output_stem:
            raise ValueError(
                "The plot index does not match the current output_stem. "
                "Rerun Plotting first."
            )
        module = importlib.import_module(f"functions.plotting.{plotting_file}")
        plotter_name = plotting_params.get("module_type")
        plotter = getattr(module, str(plotter_name or ""), None)
        if not callable(plotter):
            raise ValueError(
                f"Plotting module {plotting_file!r} has no active plot function."
            )
        payload = load_stage_cache(record.path, "df_transform")
        if not isinstance(payload, dict):
            raise TypeError("The Transform cache has an invalid payload.")
        from functions.plotting.plotting_functions import targeted_svg_export

        targeted_params = plotting_params | transform_params | {
            "_export_pdf": False,
        }
        with targeted_svg_export(selected.key):
            plotter(
                payload["grouped"],
                payload["df"],
                str(record.path),
                payload["wavelength_payload"],
                payload["norm_string"],
                targeted_params,
            )
        if not selected.svg_path.is_file():
            raise RuntimeError(
                "The plotting module completed without generating the selected SVG."
            )
        return selected.svg_path

    if str(plotting_params.get("output_stem", "lum_graphs")) != selected.output_stem:
        raise ValueError(
            "The plot index does not match the current output_stem. Rerun Plotting first."
        )

    module = importlib.import_module(f"functions.plotting.{plotting_file}")
    exporter = getattr(module, "export_plot_svg", None)
    if not callable(exporter):
        raise ValueError(
            f"Plotting module {plotting_file!r} does not support on-demand SVG export."
        )
    payload = load_stage_cache(record.path, "df_transform")
    if not isinstance(payload, dict):
        raise TypeError("The Transform cache has an invalid payload.")
    svg_path = Path(
        exporter(
            payload["grouped"],
            payload["df"],
            str(record.path),
            payload["wavelength_payload"],
            payload["norm_string"],
            plotting_params | transform_params,
            selected.key,
        )
    ).resolve()
    if svg_path != selected.svg_path:
        raise RuntimeError(
            f"SVG exporter returned an unexpected path: {svg_path}"
        )
    return svg_path


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _plot_key(path: Path) -> str:
    return re.sub(r"^\d+[_-]+", "", path.stem).casefold()


def _plot_title(path: Path) -> str:
    stem = re.sub(r"^\d+[_-]+", "", path.stem)
    return " ".join(word.capitalize() for word in stem.replace("_", " ").split())


def _version_root(run_path: Path) -> Path:
    return run_path / "results" / VERSION_FOLDER_NAME


def snapshot_plot_version(
    run: RunRecord | str | Path,
    version_id: str,
    *,
    reason: str,
    job_id: str | None = None,
    experiment_root: str | Path = EXPERIMENT_ROOT,
) -> PlotVersion:
    """Snapshot the current config, plot outputs, report, and pipeline state."""
    if not VERSION_ID_PATTERN.fullmatch(version_id):
        raise ValueError(f"Invalid plot version id: {version_id!r}")
    record = _record(run)
    root = Path(experiment_root).expanduser().resolve()
    if not _is_within(record.path, root):
        raise ValueError(f"Run folder is outside the experiment root: {record.path}")
    results = record.path / "results"
    versions = _version_root(record.path)
    versions.mkdir(parents=True, exist_ok=True)
    destination = versions / version_id
    if destination.exists():
        raise FileExistsError(f"Plot version already exists: {version_id}")
    temporary = Path(
        tempfile.mkdtemp(prefix=f".{version_id}.", dir=versions)
    )
    try:
        artifacts_root = temporary / "artifacts"
        plots = []
        for source in _visible_plot_paths(results):
            relative = source.relative_to(results)
            target = artifacts_root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            plots.append(
                {
                    "relative_path": relative.as_posix(),
                    "key": _plot_key(source),
                    "title": _plot_title(source),
                    "size": source.stat().st_size,
                    "sha256": _sha256(source),
                }
            )

        config_path = record.path / "master_config.yaml"
        if config_path.is_file():
            shutil.copy2(config_path, temporary / "master_config.yaml")
        for name in ("experiment_hub.html", "run_manifest.json"):
            source = results / name
            if source.is_file():
                shutil.copy2(source, temporary / name)
        state_path = results / ".pipeline_state.json"
        if state_path.is_file():
            shutil.copy2(state_path, temporary / "pipeline_state.json")

        metadata = {
            "id": version_id,
            "run_name": record.name,
            "created_at": datetime.now().astimezone().isoformat(
                timespec="seconds"
            ),
            "reason": reason,
            "job_id": job_id,
            "plots": plots,
        }
        (temporary / "metadata.json").write_text(
            json.dumps(metadata, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        os.replace(temporary, destination)
    finally:
        if temporary.exists():
            shutil.rmtree(temporary)
    return PlotVersion.from_path(destination)


def list_plot_versions(
    run: RunRecord | str | Path,
) -> tuple[PlotVersion, ...]:
    """Return valid snapshots newest first."""
    record = _record(run)
    root = _version_root(record.path)
    if not root.is_dir():
        return ()
    versions = []
    for path in root.iterdir():
        if not path.is_dir() or path.name.startswith("."):
            continue
        try:
            versions.append(PlotVersion.from_path(path))
        except (OSError, ValueError, KeyError, json.JSONDecodeError):
            continue
    versions.sort(key=lambda version: (version.created_at, version.id), reverse=True)
    return tuple(versions)


def get_plot_version(
    run: RunRecord | str | Path,
    version_id: str,
) -> PlotVersion:
    if not VERSION_ID_PATTERN.fullmatch(version_id):
        raise ValueError(f"Invalid plot version id: {version_id!r}")
    record = _record(run)
    path = _version_root(record.path) / version_id
    if not path.is_dir():
        raise FileNotFoundError(f"Plot version not found: {version_id}")
    version = PlotVersion.from_path(path)
    if version.run_name != record.name:
        raise ValueError("Plot version belongs to a different run.")
    return version


def restore_plot_version(
    run: RunRecord | str | Path,
    version_id: str,
    *,
    experiment_root: str | Path = EXPERIMENT_ROOT,
) -> PlotVersion:
    """Restore one exact plotting configuration and output set."""
    record = _record(run)
    root = Path(experiment_root).expanduser().resolve()
    if not _is_within(record.path, root):
        raise ValueError(f"Run folder is outside the experiment root: {record.path}")
    version = get_plot_version(record, version_id)
    results = record.path / "results"
    results.mkdir(parents=True, exist_ok=True)

    for path in _visible_plot_paths(results):
        path.unlink()
    artifacts = version.path / "artifacts"
    if artifacts.is_dir():
        for source in artifacts.rglob("*"):
            if not source.is_file():
                continue
            relative = source.relative_to(artifacts)
            target = results / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)

    config_source = version.path / "master_config.yaml"
    if config_source.is_file():
        write_config_atomic(
            record.path,
            config_source.read_text(encoding="utf-8"),
        )
    for source_name, target_name in (
        ("experiment_hub.html", "experiment_hub.html"),
        ("run_manifest.json", "run_manifest.json"),
        ("pipeline_state.json", ".pipeline_state.json"),
    ):
        source = version.path / source_name
        target = results / target_name
        if source.is_file():
            shutil.copy2(source, target)
        elif target.exists() and target_name in {
            "experiment_hub.html",
            "run_manifest.json",
        }:
            target.unlink()
    return version


def remove_recorded_plot_artifacts(
    run: RunRecord | str | Path,
) -> tuple[Path, ...]:
    """Remove only artifacts owned by the last successful plotting stage."""
    record = _record(run)
    results = (record.path / "results").resolve()
    state_path = results / ".pipeline_state.json"
    try:
        state = json.loads(state_path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return ()
    stages = state.get("stages", {}) if isinstance(state, dict) else {}
    plotting = stages.get("plotting", {}) if isinstance(stages, dict) else {}
    artifacts = plotting.get("artifacts", []) if isinstance(plotting, dict) else []
    removed = []
    for value in artifacts if isinstance(artifacts, list) else ():
        path = Path(str(value)).expanduser()
        path = path.resolve() if path.is_absolute() else (record.path / path).resolve()
        try:
            path.relative_to(results)
        except ValueError:
            continue
        if not _is_plot_artifact(path) or not path.is_file():
            continue
        path.unlink()
        removed.append(path)
        parent = path.parent
        while parent != results:
            try:
                parent.rmdir()
            except OSError:
                break
            parent = parent.parent
    return tuple(removed)


def compare_plot_version(
    run: RunRecord | str | Path,
    version_id: str,
) -> tuple[PlotComparison, ...]:
    """Match current and historical SVGs by their semantic filename."""
    record = _record(run)
    version = get_plot_version(record, version_id)
    current_paths = {
        _plot_key(path): path
        for path in _visible_plot_paths(record.path / "results")
        if path.suffix.casefold() == ".svg"
    }
    artifacts = version.path / "artifacts"
    previous_paths = {
        _plot_key(path): path
        for path in _visible_plot_paths(artifacts)
        if path.suffix.casefold() == ".svg"
    }
    comparisons = []
    for key in sorted(set(current_paths) | set(previous_paths)):
        current = current_paths.get(key)
        previous = previous_paths.get(key)
        if current is None:
            status = "Removed"
        elif previous is None:
            status = "Added"
        elif _sha256(current) == _sha256(previous):
            status = "Unchanged"
        else:
            status = "Changed"
        source = current or previous
        comparisons.append(
            PlotComparison(
                key=key,
                title=_plot_title(source),
                status=status,
                current_path=current,
                previous_path=previous,
            )
        )
    return tuple(comparisons)


def embedded_report_revision(
    run: RunRecord | str | Path,
) -> tuple[str, int, int, int] | None:
    """Return a cheap report revision key for reactive refresh."""
    record = _record(run)
    path = record.path / "results" / "experiment_hub.html"
    if not path.is_file():
        return None
    stat = path.stat()
    return (
        record.name,
        EMBEDDED_REPORT_FORMAT_VERSION,
        stat.st_mtime_ns,
        stat.st_size,
    )


def plot_versions_revision(
    run: RunRecord | str | Path,
) -> tuple[tuple[str, int, int, int] | None, tuple[tuple[str, int, int], ...]]:
    """Return a cheap revision key for a run's report and version metadata."""
    record = _record(run)
    version_root = record.path / "results" / VERSION_FOLDER_NAME
    metadata_revision = (
        tuple(
            sorted(
                (
                    path.parent.name,
                    path.stat().st_mtime_ns,
                    path.stat().st_size,
                )
                for path in version_root.glob("*/metadata.json")
                if path.is_file()
            )
        )
        if version_root.is_dir()
        else ()
    )
    return embedded_report_revision(record), metadata_revision


def prepare_embedded_report(
    run: RunRecord | str | Path,
    asset_url: Callable[[Path], str],
) -> str:
    """Rewrite local plot-image references for a Marimo iframe."""
    record = _record(run)
    results = record.path / "results"
    report = results / "experiment_hub.html"
    html = report.read_text(encoding="utf-8")

    def _replace(match: re.Match) -> str:
        value = match.group("value")
        parsed = urlparse(value)
        if parsed.scheme or value.startswith(("#", "data:")):
            return match.group(0)
        candidate = (results / unquote(parsed.path)).resolve()
        try:
            candidate.relative_to(record.path)
        except ValueError:
            return match.group(0)
        if not candidate.is_file() or candidate.suffix.casefold() not in {
            ".jpg",
            ".jpeg",
            ".pdf",
            ".png",
            ".svg",
        }:
            return match.group(0)
        replacement = asset_url(candidate)
        if replacement.startswith("./@file/"):
            # The report itself is served from Marimo's /@file/ namespace.
            # Keeping the leading "./" would resolve plot assets beneath
            # /@file/@file/ and leave every embedded image broken.
            replacement = replacement[1:]
        if parsed.query:
            replacement = f"{replacement}?{parsed.query}"
        if parsed.fragment:
            replacement = f"{replacement}#{parsed.fragment}"
        quote = match.group("quote")
        return f"{match.group('prefix')}{replacement}{quote}"

    embedded = LOCAL_ASSET_PATTERN.sub(_replace, html)
    fallback_number = 0

    def _number_card_title(match: re.Match) -> str:
        nonlocal fallback_number
        fallback_number += 1
        title = match.group("title")
        if re.match(r"^\(\d+\)\s+", title):
            return match.group(0)
        key_number = re.match(r"^(\d+)[_-]+", match.group("key"))
        number = int(key_number.group(1)) if key_number else fallback_number
        return (
            f"{match.group('prefix')}({number}) {title}"
            f"{match.group('suffix')}"
        )

    return PLOT_CARD_TITLE_PATTERN.sub(_number_card_title, embedded)
