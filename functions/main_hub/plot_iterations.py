"""Durable, per-plot iteration records for the future interactive Run Hub.

The module deliberately does not render a graph or import Marimo.  It derives
canonical ``v0`` records from existing plot indexes and owns the immutable
filesystem lifecycle for later plot-adapter output.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator, Mapping
from xml.etree import ElementTree

from functions.pipeline_stages import load_pipeline_state

from .controller import RunRecord, describe_run


ITERATION_SCHEMA_VERSION = 1
ITERATION_DIRECTORY = "plot_iterations"
ITERATION_INDEX_NAME = "index.json"
PLOT_INDEX_NAME = "plot_index.json"
_SAFE_IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")


class PlotIterationError(ValueError):
    """Raised when an iteration record is invalid or cannot be safely saved."""


@dataclass(frozen=True)
class PlotIdentity:
    """The producer-scoped identity of one generated graph."""

    output_stem: str
    plot_key: str


@dataclass(frozen=True)
class PlotBaseline:
    """The immutable canonical context from which iterations are derived."""

    id: str
    created_at: str
    master_config_sha256: str
    transform_fingerprint: str
    plot_indexes: tuple[Mapping[str, object], ...]


@dataclass(frozen=True)
class PlotIteration:
    """One canonical or edited representation of a plot."""

    identity: PlotIdentity
    baseline_id: str
    iteration: str
    kind: str
    title: str
    parent: str | None
    created_at: str | None
    pdf_path: Path | None
    page: int | None
    svg_path: Path | None
    artifact_path: Path | None
    sidecar_path: Path | None
    artifact_sha256: str | None
    active: bool
    stale: bool
    baseline_number: int

    @property
    def baseline_label(self) -> str:
        return f"previous baseline {self.baseline_number}" if self.stale else "current baseline"

    @property
    def label(self) -> str:
        state = " · active" if self.active else ""
        baseline = f" · {self.baseline_label}" if self.stale else ""
        return f"{self.iteration} · {self.title}{baseline}{state}"


@dataclass(frozen=True)
class PlotIterationEntry:
    """A plot identity, its active pointer, and all known iterations."""

    identity: PlotIdentity
    active_baseline_id: str
    active_iteration: str
    iterations: tuple[PlotIteration, ...]

    def find(self, baseline_id: str, iteration: str) -> PlotIteration:
        for value in self.iterations:
            if value.baseline_id == baseline_id and value.iteration == iteration:
                return value
        raise PlotIterationError(
            f"Unknown iteration {iteration!r} for {self.identity.output_stem}:"
            f"{self.identity.plot_key} in baseline {baseline_id!r}."
        )


@dataclass(frozen=True)
class PlotIterationCatalog:
    """The complete persisted or derived iteration view for one run."""

    run_path: Path
    index_path: Path
    persisted: bool
    current_baseline_id: str
    baselines: tuple[PlotBaseline, ...]
    plots: tuple[PlotIterationEntry, ...]

    def plot(self, output_stem: str, plot_key: str) -> PlotIterationEntry:
        identity = PlotIdentity(output_stem, plot_key)
        for value in self.plots:
            if value.identity == identity:
                return value
        raise PlotIterationError(
            f"No indexed plot {output_stem!r}:{plot_key!r} exists for {self.run_path.name}."
        )


@dataclass(frozen=True)
class PlotIterationComparison:
    """The active and explicitly selected versions of one plot."""

    active: PlotIteration
    selected: PlotIteration


def _record(run: RunRecord | str | Path) -> RunRecord:
    return run if isinstance(run, RunRecord) else describe_run(run)


def _sha256_path(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _validate_identifier(value: str, *, field: str) -> str:
    candidate = str(value).strip()
    if not _SAFE_IDENTIFIER.fullmatch(candidate):
        raise PlotIterationError(
            f"{field} must contain only letters, numbers, '.', '_' or '-'."
        )
    return candidate


def _relative_path(results: Path, value: object, *, field: str) -> Path:
    candidate = Path(str(value))
    if candidate.is_absolute() or ".." in candidate.parts:
        raise PlotIterationError(f"{field} must be a safe path relative to results/.")
    resolved = (results / candidate).resolve()
    try:
        resolved.relative_to(results)
    except ValueError as error:
        raise PlotIterationError(f"{field} escapes results/.") from error
    return candidate


def _results_path(record: RunRecord) -> Path:
    return (record.path / "results").resolve()


def _iteration_root(record: RunRecord) -> Path:
    return _results_path(record) / ITERATION_DIRECTORY


def _index_path(record: RunRecord) -> Path:
    return _iteration_root(record) / ITERATION_INDEX_NAME


def _load_json_mapping(path: Path, *, required: bool) -> dict[str, object] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        if required:
            raise PlotIterationError(f"Iteration index is missing: {path}") from None
        return None
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise PlotIterationError(f"Could not read {path}: {error}") from error
    if not isinstance(value, dict):
        raise PlotIterationError(f"{path}: expected one JSON object.")
    return value


def _pipeline_transform_fingerprint(record: RunRecord) -> str:
    state = load_pipeline_state(record.path)
    stages = state.get("stages", {}) if isinstance(state, Mapping) else {}
    transform = stages.get("df_transform", {}) if isinstance(stages, Mapping) else {}
    if isinstance(transform, Mapping):
        for key in ("completion_signature", "input_fingerprint"):
            value = transform.get(key)
            if isinstance(value, str) and value:
                return value
    final_data = _results_path(record) / "final_data.xlsx"
    return _sha256_path(final_data) if final_data.is_file() else "unavailable"


def _discover_index_payloads(record: RunRecord) -> tuple[dict[str, object], ...]:
    results = _results_path(record)
    if not results.is_dir():
        raise PlotIterationError(f"{record.name} has no results/ folder.")
    discovered = []
    for index_path in sorted(
        results.rglob(PLOT_INDEX_NAME), key=lambda path: str(path).casefold()
    ):
        relative_index = index_path.relative_to(results)
        if any(part.startswith(".") for part in relative_index.parts):
            continue
        payload = _load_json_mapping(index_path, required=True)
        assert payload is not None
        output_stem = _validate_identifier(
            str(payload.get("output_stem") or ""), field="output_stem"
        )
        plots = payload.get("plots")
        pdf_relative_path = _relative_path(
            results, payload.get("pdf_relative_path"), field="pdf_relative_path"
        )
        if not isinstance(plots, list):
            raise PlotIterationError(f"{index_path}: plots must be a list.")
        producer = payload.get("producer")
        if producer is not None and not isinstance(producer, Mapping):
            raise PlotIterationError(f"{index_path}: producer must be a mapping.")
        values = []
        for raw in plots:
            if not isinstance(raw, Mapping):
                raise PlotIterationError(f"{index_path}: each plot must be a mapping.")
            key = _validate_identifier(str(raw.get("key") or ""), field="plot_key")
            title = str(raw.get("title") or "").strip()
            if not title:
                raise PlotIterationError(f"{index_path}: plot {key!r} has no title.")
            try:
                page = int(raw.get("page"))
            except (TypeError, ValueError) as error:
                raise PlotIterationError(
                    f"{index_path}: plot {key!r} has an invalid page."
                ) from error
            if page < 1:
                raise PlotIterationError(f"{index_path}: plot {key!r} page must be positive.")
            svg_relative_path = _relative_path(
                results,
                raw.get("svg_relative_path"),
                field=f"svg_relative_path for {key!r}",
            )
            values.append(
                {
                    "key": key,
                    "page": page,
                    "title": title,
                    "svg_relative_path": svg_relative_path.as_posix(),
                }
            )
        discovered.append(
            {
                "relative_path": relative_index.as_posix(),
                "sha256": _sha256_path(index_path),
                "output_stem": output_stem,
                "pdf_relative_path": pdf_relative_path.as_posix(),
                "producer": dict(producer or {}),
                "plots": values,
            }
        )
    if not discovered:
        raise PlotIterationError(f"{record.name} has no visible {PLOT_INDEX_NAME} files.")
    return tuple(discovered)


def _current_baseline(record: RunRecord) -> tuple[PlotBaseline, tuple[dict[str, object], ...]]:
    config_path = record.path / "master_config.yaml"
    if not config_path.is_file():
        raise PlotIterationError(f"Configuration not found: {config_path}")
    indexes = _discover_index_payloads(record)
    config_hash = _sha256_path(config_path)
    transform_fingerprint = _pipeline_transform_fingerprint(record)
    combined_index_hash = hashlib.sha256(
        "".join(str(item["sha256"]) for item in indexes).encode("utf-8")
    ).hexdigest()
    baseline = PlotBaseline(
        id=(
            f"b-{config_hash[:12]}-{transform_fingerprint[:12]}-"
            f"{combined_index_hash[:8]}"
        ),
        created_at=_now(),
        master_config_sha256=config_hash,
        transform_fingerprint=transform_fingerprint,
        plot_indexes=tuple(
            {
                "output_stem": item["output_stem"],
                "relative_path": item["relative_path"],
                "sha256": item["sha256"],
                "producer": item["producer"],
            }
            for item in indexes
        ),
    )
    return baseline, indexes


def _baseline_mapping(value: PlotBaseline) -> dict[str, object]:
    return {
        "id": value.id,
        "created_at": value.created_at,
        "master_config_sha256": value.master_config_sha256,
        "transform_fingerprint": value.transform_fingerprint,
        "plot_indexes": [dict(item) for item in value.plot_indexes],
    }


def _baseline_from_mapping(value: Mapping[str, object], *, path: Path) -> PlotBaseline:
    try:
        identifier = str(value["id"])
        created_at = str(value["created_at"])
        config_hash = str(value["master_config_sha256"])
        transform = str(value["transform_fingerprint"])
        indexes = value["plot_indexes"]
    except KeyError as error:
        raise PlotIterationError(f"{path}: baseline is missing {error.args[0]!r}.") from error
    if not identifier.startswith("b-") or not config_hash or not transform:
        raise PlotIterationError(f"{path}: invalid baseline metadata.")
    if not isinstance(indexes, list) or not all(isinstance(item, Mapping) for item in indexes):
        raise PlotIterationError(f"{path}: baseline plot_indexes must be mappings.")
    return PlotBaseline(
        id=identifier,
        created_at=created_at,
        master_config_sha256=config_hash,
        transform_fingerprint=transform,
        plot_indexes=tuple(dict(item) for item in indexes),
    )


def _new_registry(record: RunRecord, baseline: PlotBaseline, indexes: tuple[dict[str, object], ...]) -> dict[str, object]:
    plots = []
    for index in indexes:
        for plot in index["plots"]:
            assert isinstance(plot, Mapping)
            plots.append(
                {
                    "output_stem": index["output_stem"],
                    "plot_key": plot["key"],
                    "active": {"baseline_id": baseline.id, "iteration": "v0"},
                    "iterations": [
                        {
                            "baseline_id": baseline.id,
                            "iteration": "v0",
                            "kind": "canonical",
                            "title": plot["title"],
                            "pdf_relative_path": index["pdf_relative_path"],
                            "page": plot["page"],
                            "svg_relative_path": plot["svg_relative_path"],
                            "svg_materialized": (
                                (_results_path(record) / str(plot["svg_relative_path"])).is_file()
                            ),
                        }
                    ],
                }
            )
    return {
        "schema_version": ITERATION_SCHEMA_VERSION,
        "run_id": record.name,
        "current_baseline_id": baseline.id,
        "baselines": [_baseline_mapping(baseline)],
        "plots": plots,
    }


def _parse_catalog(record: RunRecord, raw: Mapping[str, object], *, persisted: bool) -> PlotIterationCatalog:
    path = _index_path(record)
    if raw.get("schema_version") != ITERATION_SCHEMA_VERSION:
        raise PlotIterationError(f"{path}: unsupported iteration schema.")
    if raw.get("run_id") != record.name:
        raise PlotIterationError(f"{path}: run_id does not match the selected run.")
    current_baseline_id = str(raw.get("current_baseline_id") or "")
    baselines_raw = raw.get("baselines")
    plots_raw = raw.get("plots")
    if not isinstance(baselines_raw, list) or not isinstance(plots_raw, list):
        raise PlotIterationError(f"{path}: baselines and plots must be lists.")
    baselines = tuple(
        _baseline_from_mapping(item, path=path)
        for item in baselines_raw
        if isinstance(item, Mapping)
    )
    if len(baselines) != len(baselines_raw) or not any(
        baseline.id == current_baseline_id for baseline in baselines
    ):
        raise PlotIterationError(f"{path}: current baseline is invalid.")
    baseline_numbers = {baseline.id: number for number, baseline in enumerate(baselines, start=1)}
    results = _results_path(record)
    entries = []
    for raw_entry in plots_raw:
        if not isinstance(raw_entry, Mapping):
            raise PlotIterationError(f"{path}: plot entry must be a mapping.")
        identity = PlotIdentity(
            _validate_identifier(str(raw_entry.get("output_stem") or ""), field="output_stem"),
            _validate_identifier(str(raw_entry.get("plot_key") or ""), field="plot_key"),
        )
        active = raw_entry.get("active")
        values = raw_entry.get("iterations")
        if not isinstance(active, Mapping) or not isinstance(values, list):
            raise PlotIterationError(f"{path}: invalid plot entry for {identity.plot_key!r}.")
        active_baseline = str(active.get("baseline_id") or "")
        active_iteration = str(active.get("iteration") or "")
        parsed = []
        for raw_iteration in values:
            if not isinstance(raw_iteration, Mapping):
                raise PlotIterationError(f"{path}: iteration must be a mapping.")
            baseline_id = str(raw_iteration.get("baseline_id") or "")
            iteration = str(raw_iteration.get("iteration") or "")
            kind = str(raw_iteration.get("kind") or "")
            if baseline_id not in baseline_numbers:
                raise PlotIterationError(f"{path}: iteration has an unknown baseline.")
            if kind not in {"canonical", "edited"} or not re.fullmatch(r"v[0-9]+", iteration):
                raise PlotIterationError(f"{path}: invalid iteration metadata.")
            title = str(raw_iteration.get("title") or "").strip()
            if not title:
                raise PlotIterationError(f"{path}: iteration title is required.")
            if kind == "canonical":
                pdf_relative = _relative_path(results, raw_iteration.get("pdf_relative_path"), field="pdf_relative_path")
                svg_relative = _relative_path(results, raw_iteration.get("svg_relative_path"), field="svg_relative_path")
                pdf_path = results / pdf_relative
                svg_path = results / svg_relative
                artifact_path = None
                sidecar_path = None
                page = int(raw_iteration.get("page"))
                parent = None
                created_at = None
                artifact_sha256 = None
            else:
                artifact_relative = _relative_path(results, raw_iteration.get("artifact_relative_path"), field="artifact_relative_path")
                sidecar_relative = _relative_path(results, raw_iteration.get("sidecar_relative_path"), field="sidecar_relative_path")
                artifact_path = results / artifact_relative
                sidecar_path = results / sidecar_relative
                pdf_path = None
                svg_path = artifact_path
                page = None
                parent = str(raw_iteration.get("parent") or "") or None
                created_at = str(raw_iteration.get("created_at") or "") or None
                artifact_sha256 = str(raw_iteration.get("artifact_sha256") or "") or None
                if parent is None or created_at is None or artifact_sha256 is None:
                    raise PlotIterationError(f"{path}: edited iteration metadata is incomplete.")
            parsed.append(
                PlotIteration(
                    identity=identity,
                    baseline_id=baseline_id,
                    iteration=iteration,
                    kind=kind,
                    title=title,
                    parent=parent,
                    created_at=created_at,
                    pdf_path=(
                        pdf_path.resolve()
                        if pdf_path is not None and pdf_path.is_file()
                        else None
                    ),
                    page=page,
                    svg_path=(
                        svg_path.resolve()
                        if svg_path is not None and svg_path.is_file()
                        else None
                    ),
                    artifact_path=(
                        artifact_path.resolve()
                        if artifact_path is not None and artifact_path.is_file()
                        else artifact_path
                    ),
                    sidecar_path=(
                        sidecar_path.resolve()
                        if sidecar_path is not None and sidecar_path.is_file()
                        else sidecar_path
                    ),
                    artifact_sha256=artifact_sha256,
                    active=(baseline_id == active_baseline and iteration == active_iteration),
                    stale=baseline_id != current_baseline_id,
                    baseline_number=baseline_numbers[baseline_id],
                )
            )
        if not any(item.active for item in parsed):
            raise PlotIterationError(f"{path}: active iteration is not present.")
        entries.append(
            PlotIterationEntry(
                identity=identity,
                active_baseline_id=active_baseline,
                active_iteration=active_iteration,
                iterations=tuple(parsed),
            )
        )
    return PlotIterationCatalog(
        run_path=record.path.resolve(),
        index_path=path.resolve(),
        persisted=persisted,
        current_baseline_id=current_baseline_id,
        baselines=baselines,
        plots=tuple(sorted(entries, key=lambda item: (item.identity.output_stem, item.identity.plot_key))),
    )


def inspect_plot_iterations(run: RunRecord | str | Path) -> PlotIterationCatalog:
    """Read saved records or derive an unsaved canonical ``v0`` inventory."""
    record = _record(run)
    raw = _load_json_mapping(_index_path(record), required=False)
    if raw is not None:
        return _parse_catalog(record, raw, persisted=True)
    baseline, indexes = _current_baseline(record)
    return _parse_catalog(record, _new_registry(record, baseline, indexes), persisted=False)


@contextmanager
def _index_lock(path: Path) -> Iterator[None]:
    """Serialize allocation of iteration numbers on the local filesystem."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_suffix(path.suffix + ".lock")
    with lock_path.open("a+", encoding="utf-8") as handle:
        try:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            yield
        finally:
            try:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
            except UnboundLocalError:
                pass


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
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


def _atomic_write_bytes(path: Path, value: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.stem}.", suffix=path.suffix, dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(value)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _write_registry(record: RunRecord, raw: Mapping[str, object]) -> None:
    _atomic_write_text(
        _index_path(record), json.dumps(raw, indent=2, sort_keys=True) + "\n"
    )


def _register_current_baseline_locked(record: RunRecord) -> dict[str, object]:
    baseline, indexes = _current_baseline(record)
    raw = _load_json_mapping(_index_path(record), required=False)
    if raw is None:
        raw = _new_registry(record, baseline, indexes)
        _write_registry(record, raw)
        return raw
    catalog = _parse_catalog(record, raw, persisted=True)
    if catalog.current_baseline_id == baseline.id:
        return raw
    baselines = raw["baselines"]
    plots = raw["plots"]
    assert isinstance(baselines, list) and isinstance(plots, list)
    if not any(isinstance(value, Mapping) and value.get("id") == baseline.id for value in baselines):
        baselines.append(_baseline_mapping(baseline))
    by_identity = {
        (str(value.get("output_stem")), str(value.get("plot_key"))): value
        for value in plots
        if isinstance(value, dict)
    }
    for index in indexes:
        for plot in index["plots"]:
            assert isinstance(plot, Mapping)
            identity = (str(index["output_stem"]), str(plot["key"]))
            entry = by_identity.get(identity)
            canonical = {
                "baseline_id": baseline.id,
                "iteration": "v0",
                "kind": "canonical",
                "title": plot["title"],
                "pdf_relative_path": index["pdf_relative_path"],
                "page": plot["page"],
                "svg_relative_path": plot["svg_relative_path"],
                "svg_materialized": (
                    (_results_path(record) / str(plot["svg_relative_path"])).is_file()
                ),
            }
            if entry is None:
                entry = {
                    "output_stem": identity[0],
                    "plot_key": identity[1],
                    "active": {"baseline_id": baseline.id, "iteration": "v0"},
                    "iterations": [canonical],
                }
                plots.append(entry)
                by_identity[identity] = entry
                continue
            entries = entry.get("iterations")
            if not isinstance(entries, list):
                raise PlotIterationError("Existing plot entry has invalid iterations.")
            if not any(
                isinstance(value, Mapping)
                and value.get("baseline_id") == baseline.id
                and value.get("iteration") == "v0"
                for value in entries
            ):
                entries.append(canonical)
            entry["active"] = {"baseline_id": baseline.id, "iteration": "v0"}
    raw["current_baseline_id"] = baseline.id
    _write_registry(record, raw)
    return raw


def register_plot_iteration_baseline(run: RunRecord | str | Path) -> PlotIterationCatalog:
    """Persist the current canonical plot baseline and reset affected plots to ``v0``."""
    record = _record(run)
    path = _index_path(record)
    with _index_lock(path):
        raw = _register_current_baseline_locked(record)
    return _parse_catalog(record, raw, persisted=True)


def _find_raw_plot_entry(raw: Mapping[str, object], identity: PlotIdentity) -> dict[str, object]:
    plots = raw.get("plots")
    if not isinstance(plots, list):
        raise PlotIterationError("Iteration registry has no plots list.")
    for value in plots:
        if (
            isinstance(value, dict)
            and value.get("output_stem") == identity.output_stem
            and value.get("plot_key") == identity.plot_key
        ):
            return value
    raise PlotIterationError(
        f"No indexed plot {identity.output_stem!r}:{identity.plot_key!r} exists."
    )


def mark_canonical_svg_materialized(
    run: RunRecord | str | Path,
    output_stem: str,
    plot_key: str,
) -> PlotIterationCatalog:
    """Record that the current baseline's on-demand canonical SVG now exists."""
    record = _record(run)
    identity = PlotIdentity(
        _validate_identifier(output_stem, field="output_stem"),
        _validate_identifier(plot_key, field="plot_key"),
    )
    with _index_lock(_index_path(record)):
        raw = _register_current_baseline_locked(record)
        entry = _find_raw_plot_entry(raw, identity)
        active = entry.get("active")
        if not isinstance(active, Mapping):
            raise PlotIterationError("Plot entry has no active iteration.")
        baseline_id = str(raw["current_baseline_id"])
        iterations = entry.get("iterations")
        assert isinstance(iterations, list)
        canonical = next(
            (
                value
                for value in iterations
                if isinstance(value, dict)
                and value.get("baseline_id") == baseline_id
                and value.get("iteration") == "v0"
            ),
            None,
        )
        if canonical is None:
            raise PlotIterationError("Current baseline has no canonical iteration.")
        svg_relative = _relative_path(
            _results_path(record), canonical.get("svg_relative_path"), field="svg_relative_path"
        )
        if not (_results_path(record) / svg_relative).is_file():
            raise PlotIterationError("Canonical SVG has not been generated yet.")
        canonical["svg_materialized"] = True
        _write_registry(record, raw)
    return _parse_catalog(record, raw, persisted=True)


def _validate_svg(svg: str | bytes) -> bytes:
    value = svg.encode("utf-8") if isinstance(svg, str) else bytes(svg)
    try:
        root = ElementTree.fromstring(value)
    except ElementTree.ParseError as error:
        raise PlotIterationError("Iteration artifact must be valid SVG XML.") from error
    if root.tag.rsplit("}", 1)[-1].casefold() != "svg":
        raise PlotIterationError("Iteration artifact root element must be <svg>.")
    return value


def _json_mapping(value: Mapping[str, object], *, field: str) -> dict[str, object]:
    try:
        normalized = json.loads(json.dumps(dict(value), sort_keys=True))
    except (TypeError, ValueError) as error:
        raise PlotIterationError(f"{field} must be JSON serializable.") from error
    return normalized


def save_plot_iteration(
    run: RunRecord | str | Path,
    output_stem: str,
    plot_key: str,
    *,
    svg: str | bytes,
    overrides: Mapping[str, object],
    renderer: Mapping[str, object],
    title: str | None = None,
    plot_spec_version: int = 1,
    parent_iteration: str | None = None,
) -> PlotIteration:
    """Persist the next immutable edited iteration for the current baseline.

    The caller supplies a fully rendered SVG.  Plot-specific reconstruction and
    live controls intentionally belong to later adapter and UI stages.
    """
    record = _record(run)
    identity = PlotIdentity(
        _validate_identifier(output_stem, field="output_stem"),
        _validate_identifier(plot_key, field="plot_key"),
    )
    svg_bytes = _validate_svg(svg)
    normalized_overrides = _json_mapping(overrides, field="overrides")
    normalized_renderer = _json_mapping(renderer, field="renderer")
    if not normalized_renderer.get("name"):
        raise PlotIterationError("renderer.name is required.")
    if not isinstance(plot_spec_version, int) or plot_spec_version < 1:
        raise PlotIterationError("plot_spec_version must be a positive integer.")
    with _index_lock(_index_path(record)):
        raw = _register_current_baseline_locked(record)
        current_baseline = str(raw["current_baseline_id"])
        entry = _find_raw_plot_entry(raw, identity)
        iterations = entry.get("iterations")
        if not isinstance(iterations, list):
            raise PlotIterationError("Plot entry has invalid iterations.")
        canonical = next(
            (
                value
                for value in iterations
                if isinstance(value, Mapping)
                and value.get("baseline_id") == current_baseline
                and value.get("iteration") == "v0"
            ),
            None,
        )
        if canonical is None:
            raise PlotIterationError("Current baseline has no canonical iteration.")
        active = entry.get("active")
        if not isinstance(active, Mapping):
            raise PlotIterationError("Plot entry has no active iteration.")
        default_parent = (
            str(active.get("iteration"))
            if active.get("baseline_id") == current_baseline
            else "v0"
        )
        parent = str(parent_iteration or default_parent)
        if not any(
            isinstance(value, Mapping)
            and value.get("baseline_id") == current_baseline
            and value.get("iteration") == parent
            for value in iterations
        ):
            raise PlotIterationError("parent_iteration must exist in the current baseline.")
        used_numbers = [
            int(str(value.get("iteration"))[1:])
            for value in iterations
            if isinstance(value, Mapping)
            and value.get("baseline_id") == current_baseline
            and re.fullmatch(r"v[0-9]+", str(value.get("iteration")))
        ]
        iteration = f"v{max(used_numbers, default=0) + 1}"
        target_dir = _iteration_root(record) / identity.output_stem / identity.plot_key / current_baseline
        artifact_path = target_dir / f"{identity.plot_key}_{iteration}.svg"
        sidecar_path = target_dir / f"{identity.plot_key}_{iteration}.json"
        if artifact_path.exists() or sidecar_path.exists():
            raise PlotIterationError(f"Refusing to overwrite existing {iteration} artifacts.")
        index_hashes = {
            str(item.get("output_stem")): str(item.get("sha256"))
            for baseline in raw.get("baselines", [])
            if isinstance(baseline, Mapping) and baseline.get("id") == current_baseline
            for item in baseline.get("plot_indexes", [])
            if isinstance(item, Mapping)
        }
        created_at = _now()
        resolved_title = str(title or canonical.get("title") or "").strip()
        if not resolved_title:
            raise PlotIterationError("Iteration title is required.")
        artifact_hash = _sha256_bytes(svg_bytes)
        sidecar = {
            "schema_version": ITERATION_SCHEMA_VERSION,
            "run_id": record.name,
            "output_stem": identity.output_stem,
            "plot_key": identity.plot_key,
            "baseline_id": current_baseline,
            "iteration": iteration,
            "parent": parent,
            "created_at": created_at,
            "source": {
                "master_config_sha256": next(
                    str(value.get("master_config_sha256"))
                    for value in raw.get("baselines", [])
                    if isinstance(value, Mapping) and value.get("id") == current_baseline
                ),
                "transform_fingerprint": next(
                    str(value.get("transform_fingerprint"))
                    for value in raw.get("baselines", [])
                    if isinstance(value, Mapping) and value.get("id") == current_baseline
                ),
                "plot_index_sha256": index_hashes.get(identity.output_stem, ""),
                "plot_spec_version": plot_spec_version,
            },
            "overrides": normalized_overrides,
            "renderer": normalized_renderer,
            "artifact_sha256": artifact_hash,
        }
        _atomic_write_bytes(artifact_path, svg_bytes)
        _atomic_write_text(sidecar_path, json.dumps(sidecar, indent=2, sort_keys=True) + "\n")
        relative_artifact = artifact_path.relative_to(_results_path(record)).as_posix()
        relative_sidecar = sidecar_path.relative_to(_results_path(record)).as_posix()
        iterations.append(
            {
                "baseline_id": current_baseline,
                "iteration": iteration,
                "kind": "edited",
                "title": resolved_title,
                "parent": parent,
                "artifact_relative_path": relative_artifact,
                "sidecar_relative_path": relative_sidecar,
                "created_at": created_at,
                "artifact_sha256": artifact_hash,
            }
        )
        entry["active"] = {"baseline_id": current_baseline, "iteration": iteration}
        _write_registry(record, raw)
    catalog = _parse_catalog(record, raw, persisted=True)
    return catalog.plot(identity.output_stem, identity.plot_key).find(current_baseline, iteration)


def activate_plot_iteration(
    run: RunRecord | str | Path,
    output_stem: str,
    plot_key: str,
    baseline_id: str,
    iteration: str,
) -> PlotIterationCatalog:
    """Explicitly point one plot at a saved canonical or edited iteration."""
    record = _record(run)
    identity = PlotIdentity(
        _validate_identifier(output_stem, field="output_stem"),
        _validate_identifier(plot_key, field="plot_key"),
    )
    with _index_lock(_index_path(record)):
        raw = _register_current_baseline_locked(record)
        entry = _find_raw_plot_entry(raw, identity)
        values = entry.get("iterations")
        if not isinstance(values, list) or not any(
            isinstance(value, Mapping)
            and value.get("baseline_id") == baseline_id
            and value.get("iteration") == iteration
            for value in values
        ):
            raise PlotIterationError("Selected iteration does not exist.")
        entry["active"] = {"baseline_id": baseline_id, "iteration": iteration}
        _write_registry(record, raw)
    return _parse_catalog(record, raw, persisted=True)


def compare_plot_iterations(
    run: RunRecord | str | Path,
    output_stem: str,
    plot_key: str,
    baseline_id: str,
    iteration: str,
) -> PlotIterationComparison:
    """Return the active and selected artifacts for a future side-by-side view."""
    entry = inspect_plot_iterations(run).plot(output_stem, plot_key)
    active = entry.find(entry.active_baseline_id, entry.active_iteration)
    return PlotIterationComparison(active=active, selected=entry.find(baseline_id, iteration))
