"""Curate an exact Run Hub SVG artifact into canonical ``FNN`` evidence.

This service deliberately owns the multi-file evidence transaction: an existing
plot SVG becomes an immutable run-local snapshot, the evidence manifest gains a
provenance entry, and the generated gallery in the canonical Markdown note is
refreshed together.  It is separate from the mapping-review curator because a
scientist can select newly generated plots directly in the Run Hub.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping
from xml.etree import ElementTree

import yaml

from .interactive_fit_evidence import InteractiveFitSvg
from .record_editor import ExperimentRecord
from .research_records import CURATED_END_MARKER, CURATED_START_MARKER


NUMBERED_SVG = re.compile(r"^(?:[0-9]+[_-]+)?(?P<name>.+)$")
_SAVED_ITERATION = re.compile(r"^v[1-9][0-9]*$")


class ManualEvidenceError(ValueError):
    """Raised when an on-demand SVG cannot become durable evidence."""


@dataclass(frozen=True)
class DownloadedSvg:
    """One existing SVG generated or downloaded from a run's result plots."""

    relative_path: Path
    title: str
    plot_id: str


@dataclass(frozen=True)
class PlotIterationSvg:
    """One verified, immutable ``v1+`` SVG available for F0X curation."""

    relative_path: Path
    sidecar_relative_path: Path
    title: str
    output_stem: str
    plot_key: str
    baseline_id: str
    iteration: str
    source_data_fingerprint: str
    master_config_sha256: str
    plot_index_sha256: str
    overrides: Mapping[str, object]
    artifact_sha256: str
    sidecar_sha256: str


@dataclass(frozen=True)
class ManualEvidencePlan:
    """A verified, not-yet-written immutable evidence addition."""

    record: ExperimentRecord
    source_run: str
    source_path: Path
    source_sha256: str
    source_metadata: Mapping[str, object]
    source_sidecar_path: Path | None
    source_sidecar_sha256: str | None
    source_dependency_paths: tuple[tuple[Path, str], ...]
    figure_id: str
    caption: str
    snapshot_path: Path
    manifest_path: Path
    manifest_sha256: str
    manifest_text: str
    note_text: str


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _title_from_path(path: Path) -> str:
    match = NUMBERED_SVG.fullmatch(path.stem)
    stem = match.group("name") if match else path.stem
    return " ".join(word.capitalize() for word in stem.replace("_", " ").split())


def _svg_root(run_path: Path) -> Path:
    return (run_path.resolve() / "results" / "svg").resolve()


def list_downloaded_svgs(run: Path | str) -> tuple[DownloadedSvg, ...]:
    """List only SVGs already present in a run's dedicated SVG output folder."""

    run_path = Path(run).expanduser().resolve()
    root = _svg_root(run_path)
    if not root.is_dir():
        return ()
    items: list[DownloadedSvg] = []
    for path in sorted(root.rglob("*.svg"), key=lambda item: str(item).casefold()):
        if not path.is_file() or any(part.startswith(".") for part in path.relative_to(root).parts):
            continue
        items.append(
            DownloadedSvg(
                relative_path=path.relative_to(run_path),
                title=_title_from_path(path),
                plot_id=path.stem,
            )
        )
    return tuple(items)


def list_plot_iteration_svgs(run: Path | str) -> tuple[PlotIterationSvg, ...]:
    """List verified saved plot iterations without exposing mutable previews.

    The iteration sidecar is the authority for this list.  Invalid, incomplete,
    or changed SVG/sidecar pairs are omitted rather than offered as evidence.
    """
    run_path = Path(run).expanduser().resolve()
    root = run_path / "results" / "plot_iterations"
    if not root.is_dir():
        return ()
    items: list[PlotIterationSvg] = []
    for sidecar_path in sorted(root.rglob("*.json"), key=lambda path: str(path).casefold()):
        if sidecar_path.name == "index.json" or not sidecar_path.is_file():
            continue
        try:
            payload = json.loads(sidecar_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            continue
        if not isinstance(payload, Mapping) or payload.get("run_id") != run_path.name:
            continue
        source = payload.get("source")
        overrides = payload.get("overrides")
        artifact_sha256 = payload.get("artifact_sha256")
        required = (
            "output_stem",
            "plot_key",
            "baseline_id",
            "iteration",
        )
        if (
            not isinstance(source, Mapping)
            or not isinstance(overrides, Mapping)
            or not isinstance(artifact_sha256, str)
            or not artifact_sha256
            or any(not isinstance(payload.get(key), str) or not payload[key] for key in required)
            or not _SAVED_ITERATION.fullmatch(str(payload.get("iteration") or ""))
        ):
            continue
        artifact_path = sidecar_path.with_suffix(".svg")
        if not artifact_path.is_file() or _sha256_file(artifact_path) != artifact_sha256:
            continue
        source_values = {
            key: source.get(key)
            for key in (
                "transform_fingerprint",
                "master_config_sha256",
                "plot_index_sha256",
            )
        }
        if not all(isinstance(value, str) and value for value in source_values.values()):
            continue
        try:
            relative_path = artifact_path.relative_to(run_path)
            sidecar_relative_path = sidecar_path.relative_to(run_path)
        except ValueError:
            continue
        plot_key = str(payload["plot_key"])
        iteration = str(payload["iteration"])
        items.append(
            PlotIterationSvg(
                relative_path=relative_path,
                sidecar_relative_path=sidecar_relative_path,
                title=f"{iteration} · {_title_from_path(Path(plot_key + '.svg'))}",
                output_stem=str(payload["output_stem"]),
                plot_key=plot_key,
                baseline_id=str(payload["baseline_id"]),
                iteration=iteration,
                source_data_fingerprint=str(source_values["transform_fingerprint"]),
                master_config_sha256=str(source_values["master_config_sha256"]),
                plot_index_sha256=str(source_values["plot_index_sha256"]),
                overrides=dict(overrides),
                artifact_sha256=artifact_sha256,
                sidecar_sha256=_sha256_file(sidecar_path),
            )
        )
    return tuple(items)


def _manifest_path(record: ExperimentRecord) -> Path:
    value = record.metadata.get("evidence_manifest")
    if not isinstance(value, str) or not value:
        raise ManualEvidenceError("Canonical record has no evidence_manifest path")
    path = (record.canonical_note_path.parent / value).resolve()
    if not path.is_file():
        raise ManualEvidenceError(f"Evidence manifest does not exist: {path}")
    return path


def _manifest(path: Path) -> dict[str, Any]:
    try:
        value = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as error:
        raise ManualEvidenceError(f"Could not read evidence manifest {path}: {error}") from error
    if not isinstance(value, dict) or not isinstance(value.get("figures"), list):
        raise ManualEvidenceError(f"{path}: expected an evidence manifest with a figures list")
    return value


def _next_figure_id(figures: list[Any]) -> str:
    numbers = [
        int(str(figure.get("id"))[1:])
        for figure in figures
        if isinstance(figure, dict)
        and re.fullmatch(r"F[0-9]{2,}", str(figure.get("id") or ""))
    ]
    return f"F{max(numbers, default=0) + 1:02d}"


def _portable_path(path: Path, base: Path) -> str:
    return Path(os.path.relpath(path, base)).as_posix()


def _gallery(manifest: dict[str, Any], *, note_directory: Path) -> str:
    blocks = [CURATED_START_MARKER]
    for figure in manifest["figures"]:
        if not isinstance(figure, dict):
            raise ManualEvidenceError("Evidence manifest contains a non-mapping figure")
        figure_id = figure.get("id")
        caption = figure.get("caption")
        snapshot = figure.get("snapshot")
        if not all(isinstance(value, str) and value.strip() for value in (figure_id, caption, snapshot)):
            raise ManualEvidenceError("Evidence manifest figure is missing id, caption, or snapshot")
        relative = _portable_path((note_directory / "evidence" / snapshot).resolve(), note_directory)
        destination = f"<{relative}>" if any(char.isspace() for char in relative) else relative
        blocks.extend(["", f"### {figure_id} — {caption}", "", f"![{caption}]({destination})"])
        source = figure.get("source")
        if isinstance(source, Mapping) and source.get("kind") == "plot_iteration":
            overrides = source.get("overrides")
            overrides_text = (
                json.dumps(overrides, sort_keys=True)
                if isinstance(overrides, Mapping)
                else "{}"
            )
            blocks.extend(
                [
                    "",
                    "- Iteration source: "
                    f"`{source.get('output_stem')}` / `{source.get('plot_key')}` "
                    f"/ baseline `{source.get('baseline_id')}` / `{source.get('iteration')}`",
                    f"- Source data fingerprint: `{source.get('source_data_fingerprint')}`",
                    f"- Saved visual overrides: `{overrides_text}`",
                ]
            )
        elif isinstance(source, Mapping) and source.get("kind") == "interactive_fit":
            blocks.extend(
                [
                    "",
                    "- Interactive-fit source: "
                    f"`{source.get('fit_id')}` / model `{source.get('model_id')}`",
                    f"- Source data fingerprint: `{source.get('data_fingerprint')}`",
                    f"- Immutable fit record: `{source.get('record_path')}`",
                ]
            )
    blocks.extend(["", CURATED_END_MARKER])
    return "\n".join(blocks)


def _updated_note(record: ExperimentRecord, manifest: dict[str, Any]) -> str:
    original = record.text
    if original.count(CURATED_START_MARKER) != 1 or original.count(CURATED_END_MARKER) != 1:
        raise ManualEvidenceError("Canonical record has invalid curated-evidence markers")
    start = original.index(CURATED_START_MARKER)
    end = original.index(CURATED_END_MARKER) + len(CURATED_END_MARKER)
    gallery = _gallery(manifest, note_directory=record.canonical_note_path.parent)
    return original[:start] + gallery + original[end:]


def _plan_evidence(
    record: ExperimentRecord,
    *,
    source_run: Path,
    source: Path,
    caption: str,
    source_metadata: Mapping[str, object],
    source_sidecar_path: Path | None = None,
    source_sidecar_sha256: str | None = None,
    source_dependency_paths: tuple[tuple[Path, str], ...] = (),
) -> ManualEvidencePlan:
    """Build one atomic evidence plan from a validated source SVG."""
    run_id = source_run.name
    declared_runs = record.metadata.get("run_ids")
    if not isinstance(declared_runs, list) or run_id not in declared_runs:
        raise ManualEvidenceError(
            f"{run_id} is not one of this canonical record's declared source runs"
        )
    if not source.is_file():
        raise ManualEvidenceError(f"Evidence SVG does not exist: {source}")
    try:
        ElementTree.parse(source)
    except ElementTree.ParseError as error:
        raise ManualEvidenceError(f"Selected SVG is invalid: {error}") from error
    caption = caption.strip()
    if not caption or "\n" in caption:
        raise ManualEvidenceError("Evidence caption must be one non-empty line")

    manifest_path = _manifest_path(record)
    manifest_text = manifest_path.read_text(encoding="utf-8")
    manifest = _manifest(manifest_path)
    figure_id = _next_figure_id(manifest["figures"])
    source_relative_to_manifest = _portable_path(source, manifest_path.parent)
    for figure in manifest["figures"]:
        if isinstance(figure, dict) and isinstance(figure.get("source"), dict):
            source_info = figure["source"]
            if (
                source_info.get("run_id") == run_id
                and source_info.get("path") == source_relative_to_manifest
            ):
                raise ManualEvidenceError("This SVG source is already curated as evidence")

    source_hash = _sha256_file(source)
    snapshot = manifest_path.parent / f"{figure_id}.svg"
    if snapshot.exists():
        raise ManualEvidenceError(f"Evidence snapshot already exists: {snapshot}")
    figure = {
        "id": figure_id,
        "caption": caption,
        "snapshot": snapshot.name,
        "sha256": source_hash,
        "source": {
            "run_id": run_id,
            "path": source_relative_to_manifest,
            "sha256": source_hash,
            **dict(source_metadata),
        },
        "supports": [],
        "selected_by": "run-hub",
    }
    manifest["figures"].append(figure)
    rendered_manifest = yaml.safe_dump(manifest, sort_keys=False, allow_unicode=True)
    return ManualEvidencePlan(
        record=record,
        source_run=run_id,
        source_path=source,
        source_sha256=source_hash,
        source_metadata=dict(source_metadata),
        source_sidecar_path=source_sidecar_path,
        source_sidecar_sha256=source_sidecar_sha256,
        source_dependency_paths=source_dependency_paths,
        figure_id=figure_id,
        caption=caption,
        snapshot_path=snapshot,
        manifest_path=manifest_path,
        manifest_sha256=_sha256_bytes(manifest_text.encode("utf-8")),
        manifest_text=rendered_manifest,
        note_text=_updated_note(record, manifest),
    )


def plan_manual_svg_evidence(
    record: ExperimentRecord,
    *,
    source_run_path: Path | str,
    source_relative_path: Path | str,
    caption: str,
) -> ManualEvidencePlan:
    """Preflight adding one existing downloaded SVG as the next ``FNN`` figure."""
    source_run = Path(source_run_path).expanduser().resolve()
    relative = Path(source_relative_path)
    if relative.is_absolute() or relative.suffix.casefold() != ".svg":
        raise ManualEvidenceError("Select an existing relative SVG path")
    source = (source_run / relative).resolve()
    try:
        source.relative_to(_svg_root(source_run))
    except ValueError as error:
        raise ManualEvidenceError("Selected SVG must be inside results/svg/") from error
    return _plan_evidence(
        record,
        source_run=source_run,
        source=source,
        caption=caption,
        source_metadata={"kind": "downloaded_svg", "plot_id": source.stem},
    )


def plan_plot_iteration_evidence(
    record: ExperimentRecord,
    *,
    source_run_path: Path | str,
    source: PlotIterationSvg,
    caption: str,
) -> ManualEvidencePlan:
    """Preflight curating one exact saved ``vN`` iteration as the next F0X."""
    source_run = Path(source_run_path).expanduser().resolve()
    artifact_path = (source_run / source.relative_path).resolve()
    sidecar_path = (source_run / source.sidecar_relative_path).resolve()
    iteration_root = (source_run / "results" / "plot_iterations").resolve()
    try:
        artifact_path.relative_to(iteration_root)
        sidecar_path.relative_to(iteration_root)
    except ValueError as error:
        raise ManualEvidenceError("Selected iteration must be inside results/plot_iterations/") from error
    if not artifact_path.is_file() or _sha256_file(artifact_path) != source.artifact_sha256:
        raise ManualEvidenceError("Selected iteration SVG changed after it was listed; reload before curating evidence")
    if not sidecar_path.is_file() or _sha256_file(sidecar_path) != source.sidecar_sha256:
        raise ManualEvidenceError("Selected iteration sidecar changed after it was listed; reload before curating evidence")
    manifest_directory = _manifest_path(record).parent
    metadata = {
        "kind": "plot_iteration",
        "plot_id": f"{source.output_stem}:{source.plot_key}",
        "output_stem": source.output_stem,
        "plot_key": source.plot_key,
        "baseline_id": source.baseline_id,
        "iteration": source.iteration,
        "source_data_fingerprint": source.source_data_fingerprint,
        "master_config_sha256": source.master_config_sha256,
        "plot_index_sha256": source.plot_index_sha256,
        "overrides": dict(source.overrides),
        "iteration_sidecar_path": _portable_path(sidecar_path, manifest_directory),
        "iteration_sidecar_sha256": source.sidecar_sha256,
    }
    return _plan_evidence(
        record,
        source_run=source_run,
        source=artifact_path,
        caption=caption,
        source_metadata=metadata,
        source_sidecar_path=sidecar_path,
        source_sidecar_sha256=source.sidecar_sha256,
    )


def plan_interactive_fit_evidence(
    record: ExperimentRecord,
    *,
    source_run_path: Path | str,
    source: InteractiveFitSvg,
    caption: str,
) -> ManualEvidencePlan:
    """Preflight curating one exact exported ``IFNN.svg`` as the next F0X."""
    source_run = Path(source_run_path).expanduser().resolve()
    artifact_path = (source_run / source.relative_path).resolve()
    sidecar_path = (source_run / source.sidecar_relative_path).resolve()
    record_path = (source_run / source.record_relative_path).resolve()
    root = (source_run / "results" / "interactive_fits").resolve()
    try:
        artifact_path.relative_to(root)
        sidecar_path.relative_to(root)
        record_path.relative_to(root)
    except ValueError as error:
        raise ManualEvidenceError("Selected interactive fit must be inside results/interactive_fits/") from error
    if not artifact_path.is_file() or _sha256_file(artifact_path) != source.artifact_sha256:
        raise ManualEvidenceError("Selected interactive-fit SVG changed after it was listed; reload before curating evidence")
    if not sidecar_path.is_file() or _sha256_file(sidecar_path) != source.sidecar_sha256:
        raise ManualEvidenceError("Selected interactive-fit export sidecar changed after it was listed; reload before curating evidence")
    if not record_path.is_file() or _sha256_file(record_path) != source.record_sha256:
        raise ManualEvidenceError("Selected interactive-fit record changed after it was listed; reload before curating evidence")
    manifest_directory = _manifest_path(record).parent
    metadata = {
        "kind": "interactive_fit",
        "fit_id": source.fit_id,
        "model_id": source.model_id,
        "data_fingerprint": source.data_fingerprint,
        "record_path": _portable_path(record_path, manifest_directory),
        "record_sha256": source.record_sha256,
        "export_sidecar_path": _portable_path(sidecar_path, manifest_directory),
        "export_sidecar_sha256": source.sidecar_sha256,
    }
    return _plan_evidence(
        record,
        source_run=source_run,
        source=artifact_path,
        caption=caption,
        source_metadata=metadata,
        source_sidecar_path=sidecar_path,
        source_sidecar_sha256=source.sidecar_sha256,
        source_dependency_paths=((record_path, source.record_sha256),),
    )


def _atomic_text(path: Path, text: str) -> None:
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.stem}.", suffix=path.suffix, dir=path.parent, text=True
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def write_manual_svg_evidence(plan: ManualEvidencePlan) -> Path:
    """Write a planned snapshot, manifest, and gallery after conflict checks."""

    note = plan.record.canonical_note_path
    if _sha256_bytes(note.read_bytes()) != plan.record.source_sha256:
        raise ManualEvidenceError(f"{note} changed after it was loaded; reload before curating evidence")
    if _sha256_bytes(plan.manifest_path.read_bytes()) != plan.manifest_sha256:
        raise ManualEvidenceError("Evidence manifest changed after it was loaded; reload before curating evidence")
    if _sha256_file(plan.source_path) != plan.source_sha256:
        raise ManualEvidenceError("Selected SVG changed after it was selected; reload before curating evidence")
    if (
        plan.source_sidecar_path is not None
        and (
            plan.source_sidecar_sha256 is None
            or not plan.source_sidecar_path.is_file()
            or _sha256_file(plan.source_sidecar_path) != plan.source_sidecar_sha256
        )
    ):
        raise ManualEvidenceError(
            "Selected iteration sidecar changed after it was selected; reload before curating evidence"
        )
    for dependency_path, dependency_sha256 in plan.source_dependency_paths:
        if (
            not dependency_path.is_file()
            or _sha256_file(dependency_path) != dependency_sha256
        ):
            raise ManualEvidenceError(
                "Selected evidence provenance changed after it was selected; reload before curating evidence"
            )
    if plan.snapshot_path.exists():
        raise ManualEvidenceError(f"Evidence snapshot already exists: {plan.snapshot_path}")

    plan.snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{plan.figure_id}.", suffix=".svg", dir=plan.snapshot_path.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as handle, plan.source_path.open("rb") as source:
            shutil.copyfileobj(source, handle)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, plan.snapshot_path)
    finally:
        temporary.unlink(missing_ok=True)
    _atomic_text(plan.manifest_path, plan.manifest_text)
    _atomic_text(note, plan.note_text)
    return plan.snapshot_path
