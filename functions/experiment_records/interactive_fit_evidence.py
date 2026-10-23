"""Export immutable interactive fits and verify them for evidence promotion.

The module treats ``results/interactive_fits/IFNN.json`` as the source of
truth.  It renders that saved payload without rereading or changing a pipeline
workbook, and records a sidecar for each derived SVG/PNG artifact.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping
from xml.etree import ElementTree

from .run_identity import preserved_fit_identity


INTERACTIVE_FIT_DIRECTORY = "interactive_fits"
_FIT_ID = re.compile(r"^IF(?P<number>[0-9]+)$")
_FIT_RECORD_FILE = re.compile(r"^(?P<id>IF[0-9]+)(?:\.v(?P<revision>[0-9]+))?\.json$")
_SUPPORTED_FORMATS = frozenset({"svg", "png"})


class InteractiveFitEvidenceError(ValueError):
    """Raised when an interactive-fit export cannot be created or trusted."""


@dataclass(frozen=True)
class InteractiveFitRecord:
    """One validated immutable interactive-fit JSON record."""

    id: str
    relative_path: Path
    title: str
    record_sha256: str
    payload: Mapping[str, object]

    @property
    def revision(self) -> int:
        return int(self.payload.get("revision", 1))


@dataclass(frozen=True)
class InteractiveFitExport:
    """One exported, derivative representation of an immutable fit record."""

    fit_id: str
    format: str
    relative_path: Path
    sidecar_relative_path: Path
    artifact_sha256: str
    record_sha256: str


@dataclass(frozen=True)
class InteractiveFitSvg:
    """One verified SVG export eligible for ``F0X`` evidence curation."""

    fit_id: str
    relative_path: Path
    sidecar_relative_path: Path
    record_relative_path: Path
    record_sha256: str
    sidecar_sha256: str
    artifact_sha256: str
    data_fingerprint: str
    model_id: str
    title: str


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


def _json_mapping(path: Path, *, description: str) -> Mapping[str, object]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise InteractiveFitEvidenceError(f"Could not read {description}: {error}") from error
    if not isinstance(value, Mapping):
        raise InteractiveFitEvidenceError(f"{description} must be a JSON object")
    return value


def _root(run: Path | str) -> tuple[Path, Path]:
    run_path = Path(run).expanduser().resolve()
    return run_path, run_path / "results" / INTERACTIVE_FIT_DIRECTORY


def _validate_record(
    path: Path,
    *,
    run_path: Path,
    expected_sha256: str | None = None,
) -> InteractiveFitRecord:
    root = run_path / "results" / INTERACTIVE_FIT_DIRECTORY
    try:
        path.relative_to(root)
    except ValueError as error:
        raise InteractiveFitEvidenceError("Interactive-fit record must be inside results/interactive_fits/") from error
    match = _FIT_RECORD_FILE.fullmatch(path.name)
    if not path.is_file() or path.parent != root or match is None:
        raise InteractiveFitEvidenceError("Select an existing IFNN.json record")
    record_sha256 = _sha256_file(path)
    if expected_sha256 is not None and record_sha256 != expected_sha256:
        raise InteractiveFitEvidenceError(
            f"Interactive-fit record {path.name} changed after it was selected; reload first"
        )
    payload = _json_mapping(path, description=f"interactive-fit record {path}")
    fit_id = payload.get("id")
    source = payload.get("source")
    selection = payload.get("selection")
    model = payload.get("model")
    if (
        not isinstance(fit_id, str)
        or _FIT_ID.fullmatch(fit_id) is None
        or match.group("id") != fit_id
        or payload.get("revision", 1) != int(match.group("revision") or 1)
        or type(payload.get("revision", 1)) is not int
        or (match.group("revision") is not None and int(match.group("revision")) < 2)
        or payload.get("kind") != "interactive_curve_fit"
        or (payload.get("run_id") != run_path.name and not preserved_fit_identity(
            run_path, path, payload.get("run_id"), record_sha256,
        ))
        or not isinstance(source, Mapping)
        or not isinstance(selection, Mapping)
        or not isinstance(model, Mapping)
        or not isinstance(payload.get("data_fingerprint"), str)
        or not isinstance(selection.get("timepoints"), list)
        or not isinstance(selection.get("aggregate_values"), list)
        or not isinstance(model.get("id"), str)
    ):
        raise InteractiveFitEvidenceError(f"Interactive-fit record {path.name} is incomplete")
    if len(selection["timepoints"]) != len(selection["aggregate_values"]):
        raise InteractiveFitEvidenceError(
            f"Interactive-fit record {path.name} has mismatched selected data"
        )
    def finite_number(value):
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
    requested = selection.get("requested_range")
    deviations = selection.get("standard_deviations")
    if (not selection["timepoints"]
            or not all(finite_number(value) for value in selection["timepoints"] + selection["aggregate_values"])
            or (requested is not None and (not isinstance(requested, list) or len(requested) != 2 or not all(finite_number(value) for value in requested)))
            or (deviations is not None and (not isinstance(deviations, list) or len(deviations) != len(selection["timepoints"]) or not all(value is None or finite_number(value) for value in deviations)))
            or (payload.get("chart_settings") is not None and not isinstance(payload["chart_settings"], Mapping))
            or (payload.get("curve") is not None and not isinstance(payload["curve"], Mapping))
            or (payload.get("rationale") is not None and not isinstance(payload["rationale"], str))):
        raise InteractiveFitEvidenceError(f"Interactive-fit record {path.name} has invalid selection/rationale data")
    condition_id = source.get("condition_id")
    aggregate_column = source.get("aggregate_column")
    if not isinstance(condition_id, str) or not isinstance(aggregate_column, str):
        raise InteractiveFitEvidenceError(f"Interactive-fit record {path.name} lacks source identity")
    label = condition_id.replace("\n", " · ")
    title = f"{fit_id} · v{payload.get('revision', 1)} · {model['id']} · {label} · {aggregate_column}"
    return InteractiveFitRecord(
        id=fit_id,
        relative_path=path.relative_to(run_path),
        title=title,
        record_sha256=record_sha256,
        payload=dict(payload),
    )


def load_interactive_fit_record(run: Path | str, relative_path: Path | str, *, expected_sha256: str | None = None) -> InteractiveFitRecord:
    run_path, _ = _root(run)
    return _validate_record((run_path / relative_path).resolve(), run_path=run_path, expected_sha256=expected_sha256)


def list_interactive_fit_records(run: Path | str, *, include_history: bool = False) -> tuple[InteractiveFitRecord, ...]:
    """Return complete saved IF records in stable ID order, omitting malformed files."""
    run_path, root = _root(run)
    if not root.is_dir():
        return ()
    items: list[InteractiveFitRecord] = []
    for path in sorted(root.glob("IF*.json"), key=lambda item: item.name):
        try:
            items.append(_validate_record(path, run_path=run_path))
        except InteractiveFitEvidenceError:
            continue
    ordered = sorted(items, key=lambda item: (int(item.id[2:]), item.revision))
    if include_history:
        return tuple(ordered)
    latest = {item.id: item for item in ordered}
    return tuple(latest.values())


def _atomic_create(path: Path, writer) -> None:
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.stem}.", suffix=path.suffix, dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            writer(handle)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError as error:
            raise InteractiveFitEvidenceError(
                f"Interactive-fit export already exists: {path.name}"
            ) from error
    finally:
        temporary.unlink(missing_ok=True)


def _atomic_json(path: Path, value: Mapping[str, object]) -> None:
    try:
        content = json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False).encode("utf-8") + b"\n"
    except (TypeError, ValueError) as error:
        raise InteractiveFitEvidenceError("Interactive-fit export provenance is not JSON serializable") from error
    _atomic_create(path, lambda handle: handle.write(content))


def _atomic_render(path: Path, renderer) -> None:
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.stem}.", suffix=path.suffix, dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        os.close(descriptor)
        renderer(temporary)
        with temporary.open("rb") as handle:
            os.fsync(handle.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError as error:
            raise InteractiveFitEvidenceError(
                f"Interactive-fit export already exists: {path.name}"
            ) from error
    finally:
        temporary.unlink(missing_ok=True)


def _values(value: object, *, field: str) -> list[float]:
    if not isinstance(value, list):
        raise InteractiveFitEvidenceError(f"Saved interactive fit has no {field} values")
    try:
        return [float(item) for item in value]
    except (TypeError, ValueError) as error:
        raise InteractiveFitEvidenceError(f"Saved interactive fit has non-numeric {field} values") from error


def _format_number(value: object) -> str | None:
    try:
        numeric_value = float(value)
    except (TypeError, ValueError):
        return None
    return f"{numeric_value:.4g}" if math.isfinite(numeric_value) else None


def fit_legend_annotation(payload: Mapping[str, object]) -> str:
    """Format the saved model/diagnostics as the exported-fit legend title."""
    model = payload.get("model")
    diagnostics = payload.get("diagnostics")
    if not isinstance(model, Mapping):
        return "Saved interactive fit"
    equation = model.get("equation")
    lines = [str(equation)] if isinstance(equation, str) and equation else ["Saved interactive fit"]
    if isinstance(diagnostics, Mapping):
        for key, label in (("r_squared", "R²"), ("MASE", "MASE"), ("rmse", "RMSE")):
            formatted = _format_number(diagnostics.get(key))
            if formatted is not None:
                lines.append(f"{label} = {formatted}")
    parameters = model.get("parameters")
    if isinstance(parameters, Mapping):
        for name, parameter in parameters.items():
            details = parameter if isinstance(parameter, Mapping) else {}
            estimate = _format_number(details.get("estimate"))
            if estimate is None:
                continue
            standard_error = _format_number(details.get("standard_error"))
            suffix = f" ± {standard_error}" if standard_error is not None else ""
            lines.append(f"{name} = {estimate}{suffix}")
    return "\n".join(lines)


def _render_export(record: InteractiveFitRecord, path: Path, output_format: str) -> None:
    """Render only values embedded in a saved fit record to one derivative file."""
    import matplotlib.pyplot as plt

    payload = record.payload
    source = payload["source"]
    selection = payload["selection"]
    curve = payload.get("curve")
    settings = payload.get("chart_settings")
    legend_annotation = fit_legend_annotation(payload)
    source = source if isinstance(source, Mapping) else {}
    selection = selection if isinstance(selection, Mapping) else {}
    curve = curve if isinstance(curve, Mapping) else {}
    settings = settings if isinstance(settings, Mapping) else {}
    times = _values(selection.get("timepoints"), field="selected timepoint")
    values = _values(selection.get("aggregate_values"), field="selected aggregate")
    stds = selection.get("standard_deviations")
    errors: list[float] | None = None
    if isinstance(stds, list) and len(stds) == len(times) and all(item is not None for item in stds):
        errors = _values(stds, field="standard-deviation")
    curve_times = _values(curve.get("timepoints"), field="fitted curve timepoint")
    curve_values = _values(curve.get("values"), field="fitted curve")
    if len(curve_times) != len(curve_values):
        raise InteractiveFitEvidenceError("Saved interactive fit has mismatched fitted-curve values")

    height = settings.get("height", 560)
    try:
        height_inches = max(float(height) / 100.0, 3.0)
    except (TypeError, ValueError):
        height_inches = 5.6
    figure, axis = plt.subplots(figsize=(9.0, height_inches))
    if times:
        axis.axvspan(min(times), max(times), color="#1f77b4", alpha=0.08, label="Fitted range")
    axis.errorbar(
        times,
        values,
        yerr=errors,
        color="#1f77b4",
        marker="o",
        linewidth=2.5,
        capsize=4,
        label=f"Selected aggregate mean ({source.get('aggregate_column', 'value')})",
    )
    axis.plot(curve_times, curve_values, color="#d62728", linewidth=3, label="Fitted curve")
    title = settings.get("title") if isinstance(settings.get("title"), str) else record.title
    axis.set_title(title)
    axis.set_xlabel(str(settings.get("x_axis", "Elapsed time (h)")))
    axis.set_ylabel(str(settings.get("y_axis", source.get("aggregate_column", "Value"))))
    axis.grid(True, axis="both", alpha=0.3)
    axis.legend(loc="best", title=legend_annotation, title_fontsize=8, fontsize=8)
    figure.tight_layout()
    if output_format == "svg":
        from functions.plotting.svg_export import render_editable_svg
        path.write_text(render_editable_svg(figure), encoding="utf-8")
    else:
        figure.savefig(path, format=output_format, dpi=200)
    plt.close(figure)


def export_interactive_fit(
    run: Path | str,
    record: InteractiveFitRecord,
    *,
    output_format: str,
) -> InteractiveFitExport:
    """Export one selected IF record as a separately tracked SVG or PNG.

    The saved record is verified immediately before rendering. Existing
    artifacts are never overwritten; an identical previous export is returned
    only when its verified sidecar points to this exact record revision.
    """
    output_format = output_format.casefold().lstrip(".")
    if output_format not in _SUPPORTED_FORMATS:
        raise InteractiveFitEvidenceError("Export format must be SVG or PNG")
    run_path, root = _root(run)
    source_path = (run_path / record.relative_path).resolve()
    current = _validate_record(
        source_path,
        run_path=run_path,
        expected_sha256=record.record_sha256,
    )
    stem = current.relative_path.stem
    destination = root / f"{stem}.{output_format}"
    sidecar_path = root / f"{stem}.{output_format}.json"
    if destination.exists() or sidecar_path.exists():
        exports = list_interactive_fit_exports(run_path)
        existing = next(
            (
                item
                for item in exports
                if item.relative_path == destination.relative_to(run_path) and item.format == output_format
            ),
            None,
        )
        if existing is None:
            raise InteractiveFitEvidenceError(
                f"Existing {destination.name} is incomplete or does not match {current.id}.json"
            )
        return existing

    _atomic_render(destination, lambda path: _render_export(current, path, output_format))
    artifact_sha256 = _sha256_file(destination)
    source = current.payload["source"]
    model = current.payload["model"]
    assert isinstance(source, Mapping) and isinstance(model, Mapping)
    sidecar: dict[str, object] = {
        "schema_version": 1,
        "kind": "interactive_fit_export",
        "fit_id": current.id,
        "format": output_format,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "artifact_sha256": artifact_sha256,
        "record_path": current.relative_path.as_posix(),
        "record_sha256": current.record_sha256,
        "data_fingerprint": current.payload["data_fingerprint"],
        "condition_id": source["condition_id"],
        "aggregate_column": source["aggregate_column"],
        "model_id": model["id"],
    }
    try:
        _atomic_json(sidecar_path, sidecar)
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    return InteractiveFitExport(
        fit_id=current.id,
        format=output_format,
        relative_path=destination.relative_to(run_path),
        sidecar_relative_path=sidecar_path.relative_to(run_path),
        artifact_sha256=artifact_sha256,
        record_sha256=current.record_sha256,
    )


def list_interactive_fit_exports(run: Path | str) -> tuple[InteractiveFitExport, ...]:
    """List verified SVG and PNG exports that still match their IF record."""
    run_path, root = _root(run)
    if not root.is_dir():
        return ()
    exports: list[InteractiveFitExport] = []
    for path in sorted(root.glob("IF*.*"), key=lambda item: item.name):
        output_format = path.suffix.casefold().lstrip(".")
        if output_format not in _SUPPORTED_FORMATS or not path.is_file():
            continue
        sidecar_path = root / f"{path.name}.json"
        try:
            sidecar = _json_mapping(sidecar_path, description=f"interactive-fit export sidecar {sidecar_path}")
            fit_id = sidecar.get("fit_id")
            record_path = sidecar.get("record_path")
            record_sha256 = sidecar.get("record_sha256")
            if (
                sidecar.get("kind") != "interactive_fit_export"
                or sidecar.get("format") != output_format
                or not isinstance(fit_id, str)
                or path.stem != Path(str(record_path)).stem
                or not isinstance(record_path, str)
                or not isinstance(record_sha256, str)
                or sidecar.get("artifact_sha256") != _sha256_file(path)
            ):
                continue
            record = _validate_record(
                (run_path / record_path).resolve(),
                run_path=run_path,
                expected_sha256=record_sha256,
            )
            if record.id != fit_id or record.payload.get("data_fingerprint") != sidecar.get("data_fingerprint"):
                continue
        except InteractiveFitEvidenceError:
            continue
        exports.append(
            InteractiveFitExport(
                fit_id=fit_id,
                format=output_format,
                relative_path=path.relative_to(run_path),
                sidecar_relative_path=sidecar_path.relative_to(run_path),
                artifact_sha256=_sha256_file(path),
                record_sha256=record_sha256,
            )
        )
    return tuple(exports)


def list_interactive_fit_svgs(run: Path | str) -> tuple[InteractiveFitSvg, ...]:
    """Return SVG exports that remain traceable to an unchanged IF record."""
    run_path, _ = _root(run)
    items: list[InteractiveFitSvg] = []
    for export in list_interactive_fit_exports(run_path):
        if export.format != "svg":
            continue
        artifact_path = run_path / export.relative_path
        sidecar_path = run_path / export.sidecar_relative_path
        try:
            ElementTree.parse(artifact_path)
            sidecar = _json_mapping(sidecar_path, description=f"interactive-fit export sidecar {sidecar_path}")
            record_path = sidecar.get("record_path")
            record = _validate_record(
                (run_path / str(record_path)).resolve(),
                run_path=run_path,
                expected_sha256=export.record_sha256,
            )
            model = record.payload["model"]
            assert isinstance(model, Mapping)
        except (InteractiveFitEvidenceError, ElementTree.ParseError):
            continue
        items.append(
            InteractiveFitSvg(
                fit_id=export.fit_id,
                relative_path=export.relative_path,
                sidecar_relative_path=export.sidecar_relative_path,
                record_relative_path=record.relative_path,
                record_sha256=record.record_sha256,
                sidecar_sha256=_sha256_file(sidecar_path),
                artifact_sha256=export.artifact_sha256,
                data_fingerprint=str(record.payload["data_fingerprint"]),
                model_id=str(model["id"]),
                title=record.title,
            )
        )
    return tuple(items)
