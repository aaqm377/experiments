"""Immutable persistence for approved Run Hub interactive curve fits.

Interactive-fit records deliberately live outside pipeline outputs.  They are
small, self-describing JSON artifacts that preserve a reviewed exploratory fit
without changing raw data, canonical PDFs, transform results, or configuration.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Mapping

from functions.data_analysis.fit_core import fit_family_spec
from functions.experiment_records.interactive_fit_evidence import (
    InteractiveFitRecord, InteractiveFitEvidenceError,
    list_interactive_fit_records, load_interactive_fit_record,
)

from .interactive_curve_fit import (
    CurveFitComputedResult,
    CurveFitDataCatalog,
    CurveFitTimeSelection,
    CurveFitCatalogError,
    load_curve_fit_series,
)


INTERACTIVE_FIT_DIRECTORY = "interactive_fits"
INTERACTIVE_FIT_SCHEMA_VERSION = 1
_INTERACTIVE_FIT_ID = re.compile(r"^IF(?P<number>[0-9]+)(?:\.v[0-9]+)?\.json$")
_PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_FIT_CHART_SETTINGS = {
    "renderer": "plotly",
    "template": "plotly_white",
    "height": 560,
    "legend_location": "best",
    "x_axis": "Elapsed time (h)",
    "selected_encoding": "blue aggregate mean with visible standard-deviation bars when available",
    "excluded_encoding": "muted gray aggregate and replicate observations",
    "fit_encoding": "red fitted curve limited to the selected range",
}


class InteractiveFitRecordError(ValueError):
    """Raised when an interactive fit cannot be made into an immutable record."""


@dataclass(frozen=True)
class InteractiveFitSaveResult:
    """One newly persisted, immutable interactive-fit record."""

    id: str
    path: Path
    payload: Mapping[str, object]


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256_path(path: Path) -> str | None:
    if not path.is_file():
        return None
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _json_text(value: Mapping[str, object]) -> str:
    try:
        return json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    except (TypeError, ValueError) as exc:
        raise InteractiveFitRecordError("Interactive-fit provenance must be JSON serializable.") from exc


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _git_revision() -> Mapping[str, object]:
    try:
        revision = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=_PROJECT_ROOT,
            capture_output=True,
            check=True,
            text=True,
        ).stdout.strip()
        dirty = bool(
            subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=_PROJECT_ROOT,
                capture_output=True,
                check=True,
                text=True,
            ).stdout.strip()
        )
    except (OSError, subprocess.CalledProcessError):
        return {"git_commit": None, "dirty": None}
    return {"git_commit": revision or None, "dirty": dirty}


def _record_root(catalog: CurveFitDataCatalog) -> Path:
    return catalog.run.path.resolve() / "results" / INTERACTIVE_FIT_DIRECTORY


@contextmanager
def _record_lock(root: Path) -> Iterator[None]:
    root.mkdir(parents=True, exist_ok=True)
    lock_path = root / ".interactive_fit.lock"
    with lock_path.open("a+", encoding="utf-8") as handle:
        locked = False
        try:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            locked = True
            yield
        finally:
            if locked:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _next_id(root: Path) -> str:
    used = [
        int(match.group("number"))
        for path in root.glob("IF*.json")
        if (match := _INTERACTIVE_FIT_ID.fullmatch(path.name)) is not None
    ]
    return f"IF{max(used, default=0) + 1:02d}"


def _atomic_create(path: Path, text: str) -> None:
    if path.exists():
        raise InteractiveFitRecordError(f"Interactive-fit record already exists: {path.name}")
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.stem}.", suffix=".json", dir=path.parent, text=True
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            # A hard link is an atomic create: unlike os.replace(), it cannot
            # overwrite an existing immutable record if something else creates
            # the same ID between the initial check and this operation.
            os.link(temporary, path)
        except FileExistsError as exc:
            raise InteractiveFitRecordError(
                f"Interactive-fit record already exists: {path.name}"
            ) from exc
    finally:
        temporary.unlink(missing_ok=True)


def _selected_data_fingerprint(
    catalog: CurveFitDataCatalog,
    computation: CurveFitComputedResult,
    selection: CurveFitTimeSelection,
) -> str:
    payload = {
        "workbook": catalog.workbook_path.name,
        "workbook_sha256": _sha256_path(catalog.workbook_path),
        "grouped_sheet": catalog.grouped_sheet,
        "condition_id": computation.condition_id,
        "output_id": computation.output_id,
        "x_column": catalog.x_column,
        "timepoints": computation.timepoints,
        "aggregate_values": computation.aggregate_values,
        "standard_deviations": computation.standard_deviations,
        "requested_range": selection.requested_range,
    }
    return _sha256_bytes(_json_text(payload).encode("utf-8"))


def _validate_request(
    catalog: CurveFitDataCatalog,
    computation: CurveFitComputedResult,
    selection: CurveFitTimeSelection,
) -> None:
    if not computation.succeeded or computation.fit_result is None:
        raise InteractiveFitRecordError("Only a successful interactive fit can be saved.")
    condition = catalog.condition(computation.condition_id)
    output = catalog.output(computation.output_id)
    if condition is None or output is None:
        raise InteractiveFitRecordError("The calculated condition/output is no longer in this run's catalog.")
    if tuple(computation.timepoints) != tuple(selection.timepoints):
        raise InteractiveFitRecordError(
            "The selected time range changed after calculation; calculate the fit again before saving."
        )
    if not computation.timepoints:
        raise InteractiveFitRecordError("A saved fit must include at least one exact selected timepoint.")
    try:
        current = load_curve_fit_series(catalog, condition_id=computation.condition_id, output_id=computation.output_id)
    except CurveFitCatalogError as error:
        raise InteractiveFitRecordError(str(error)) from error
    rows = [(x, y, sd) for x, y, sd in zip(current.aggregate_timepoints, current.aggregate_values, current.standard_deviations)
            if x in selection.timepoints]
    if (tuple(row[0] for row in rows) != computation.timepoints
            or tuple(row[1] for row in rows) != computation.aggregate_values
            or tuple(row[2] for row in rows) != computation.standard_deviations):
        raise InteractiveFitRecordError("Finalized data changed after calculation; reload and calculate the fit again before saving.")


def save_interactive_fit_record(
    catalog: CurveFitDataCatalog,
    computation: CurveFitComputedResult,
    selection: CurveFitTimeSelection,
    *,
    chart_settings: Mapping[str, object] | None = None,
    update_record: InteractiveFitRecord | None = None,
) -> InteractiveFitSaveResult:
    """Atomically save one approved calculation without modifying pipeline artifacts."""
    _validate_request(catalog, computation, selection)
    assert computation.fit_result is not None
    output = catalog.output(computation.output_id)
    assert output is not None
    spec = fit_family_spec(computation.fit_family)
    root = _record_root(catalog)
    selected_fingerprint = _selected_data_fingerprint(catalog, computation, selection)
    config_path = catalog.run.path / "master_config.yaml"
    fit_result = dict(computation.fit_result)
    settings = dict(DEFAULT_FIT_CHART_SETTINGS)
    condition = catalog.condition(computation.condition_id)
    assert condition is not None
    settings.update(
        {
            "title": f"Fit result — {condition.label} — {output.label}",
            "y_axis": output.aggregate_column,
            "x_axis": condition.x_label,
            "range_shading": "selected interval",
        }
    )
    if update_record is not None:
        old_source = update_record.payload["source"]
        old_settings = update_record.payload.get("chart_settings")
        if (isinstance(old_settings, Mapping) and old_source.get("condition_id") == computation.condition_id
                and old_source.get("output_id") == computation.output_id
                and old_source.get("x_column", "time") == catalog.x_column):
            settings.update(old_settings)
    if chart_settings is not None:
        settings.update(dict(chart_settings))

    with _record_lock(root):
        revision = 1
        parent = None
        if update_record is None:
            fit_id = _next_id(root)
            destination = root / f"{fit_id}.json"
        else:
            try:
                parent = load_interactive_fit_record(catalog.run.path, update_record.relative_path,
                                                    expected_sha256=update_record.record_sha256)
                latest = next((item for item in list_interactive_fit_records(catalog.run.path) if item.id == parent.id), None)
                if latest is None or latest.record_sha256 != parent.record_sha256:
                    raise InteractiveFitRecordError("This IF fit has a newer revision; reload it before updating.")
            except InteractiveFitEvidenceError as error:
                raise InteractiveFitRecordError(str(error)) from error
            fit_id = parent.id
            revision = parent.revision + 1
            destination = root / f"{fit_id}.v{revision}.json"
        payload: dict[str, object] = {
            "schema_version": INTERACTIVE_FIT_SCHEMA_VERSION,
            "id": fit_id,
            "revision": revision,
            "created_at": _now(),
            "run_id": catalog.run.name,
            "kind": "interactive_curve_fit",
            "source": {
                "workbook": str(catalog.workbook_path.relative_to(catalog.run.path)),
                "workbook_sha256": _sha256_path(catalog.workbook_path),
                "grouped_sheet": catalog.grouped_sheet,
                "final_sheet": catalog.final_sheet,
                "condition_id": computation.condition_id,
                "output_id": computation.output_id,
                "aggregate_column": output.aggregate_column,
                "replicate_column": output.replicate_column,
                "std_column": output.std_column,
                "x_column": catalog.x_column,
                "x_label": condition.x_label,
            },
            "selection": {
                "requested_range": list(selection.requested_range) if selection.requested_range else None,
                "timepoints": list(computation.timepoints),
                "aggregate_values": list(computation.aggregate_values),
                "standard_deviations": list(computation.standard_deviations),
            },
            "data_fingerprint": selected_fingerprint,
            "model": {
                "id": computation.fit_family,
                "equation": computation.equation,
                "parameters": {
                    name: {
                        "estimate": fit_result.get(name),
                        "standard_error": fit_result.get(f"{name}_std_err"),
                        "initial_guess": fit_result.get(f"initial_{name}"),
                    }
                    for name in spec.param_names
                },
            },
            "diagnostics": {
                key: value
                for key, value in fit_result.items()
                if key in {"rmse", "MASE", "r_squared", "n_points", "initial_value", "half_value", "t_half"}
            },
            "curve": {
                "timepoints": list(computation.curve_timepoints),
                "values": list(computation.curve_values),
            },
            "chart_settings": settings,
            "rationale": computation.rationale,
            "provenance": {
                "master_config": {
                    "path": "master_config.yaml",
                    "sha256": _sha256_path(config_path),
                },
                "code": _git_revision(),
            },
        }
        if parent is not None:
            payload["revises"] = {"path": parent.relative_path.as_posix(), "sha256": parent.record_sha256,
                                  "revision": parent.revision}
        _atomic_create(destination, _json_text(payload))
    return InteractiveFitSaveResult(id=fit_id, path=destination, payload=payload)
