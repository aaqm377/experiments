"""Read-only restoration of saved fit inputs and compatible saved calculations."""

import hashlib
from typing import Mapping

from functions.experiment_records.interactive_fit_evidence import InteractiveFitRecord
from .interactive_curve_fit import CurveFitComputedResult, CurveFitDataCatalog, CurveFitSeries, CurveFitTimeSelection


def _workbook_matches(record: InteractiveFitRecord, catalog: CurveFitDataCatalog) -> bool:
    try:
        return hashlib.sha256(catalog.workbook_path.read_bytes()).hexdigest() == record.payload["source"].get("workbook_sha256")
    except OSError:
        return False


def interactive_fit_defaults(record: InteractiveFitRecord | None) -> dict[str, object]:
    if record is None:
        return {"x_column": "time", "condition_id": None, "output_id": None,
                "fit_family": None, "rationale": "", "range": None,
                "title": None, "x_axis": None, "y_axis": None}
    payload = record.payload
    source = payload["source"]
    selection = payload["selection"]
    requested = selection.get("requested_range")
    points = selection["timepoints"]
    bounds = tuple(requested) if isinstance(requested, list) and len(requested) == 2 else (
        (min(points), max(points)) if points else None
    )
    settings = payload.get("chart_settings")
    settings = settings if isinstance(settings, Mapping) else {}
    return {"x_column": source.get("x_column", "time"), "condition_id": source["condition_id"],
            "output_id": source.get("output_id"), "fit_family": payload["model"]["id"],
            "rationale": payload.get("rationale") or "", "range": bounds,
            "title": settings.get("title"), "x_axis": settings.get("x_axis"),
            "y_axis": settings.get("y_axis")}


def interactive_fit_reload_notice(record: InteractiveFitRecord | None, catalog: CurveFitDataCatalog | None) -> str | None:
    if record is None:
        return None
    message = f"Editing {record.id} v{record.revision}. Updating creates a new revision under the same ID; earlier fits and evidence stay unchanged."
    if catalog is None:
        return message
    source = record.payload["source"]
    if catalog.condition(source["condition_id"]) is None or catalog.output(source.get("output_id")) is None:
        return message + " The saved condition/output is unavailable in current finalized data. Select valid inputs and calculate a new fit."
    if not _workbook_matches(record, catalog):
        return message + " The source workbook has changed. The saved result is historical; calculate and review a new fit against current data before updating."
    return message + " Saved settings and calculation restored. Changing inputs requires Calculate fit."


def restored_fit_computation(
    record: InteractiveFitRecord | None,
    catalog: CurveFitDataCatalog | None,
    series: CurveFitSeries | None,
    selection: CurveFitTimeSelection | None,
    *, fit_family: str, rationale: str,
) -> CurveFitComputedResult | None:
    """Restore a saved result only while its exact source and inputs still match."""
    if record is None or catalog is None or series is None or selection is None:
        return None
    payload = record.payload
    source = payload["source"]
    saved = payload["selection"]
    if (source.get("x_column", "time") != catalog.x_column
            or source["condition_id"] != series.condition_id
            or source.get("output_id") != series.output_id
            or payload["model"]["id"] != fit_family
            or (payload.get("rationale") or "").strip() != rationale.strip()
            or tuple(saved["timepoints"]) != selection.timepoints
            or not _workbook_matches(record, catalog)):
        return None
    selected = [(x, y, sd) for x, y, sd in zip(series.aggregate_timepoints, series.aggregate_values, series.standard_deviations)
                if x in selection.timepoints]
    if (tuple(row[1] for row in selected) != tuple(saved["aggregate_values"])
            or tuple(row[2] for row in selected) != tuple(saved.get("standard_deviations", []))):
        return None
    diagnostics = payload.get("diagnostics", {})
    parameters = payload["model"].get("parameters", {})
    curve = payload.get("curve", {})
    if not isinstance(diagnostics, Mapping) or not isinstance(parameters, Mapping) or not isinstance(curve, Mapping):
        return None
    result = dict(diagnostics)
    for name, values in parameters.items():
        if not isinstance(values, Mapping):
            return None
        result[name] = values.get("estimate")
        result[f"{name}_std_err"] = values.get("standard_error")
        result[f"initial_{name}"] = values.get("initial_guess")
    if (not result or not isinstance(curve.get("timepoints"), list) or not isinstance(curve.get("values"), list)
            or not curve["timepoints"] or len(curve["timepoints"]) != len(curve["values"])):
        return None
    return CurveFitComputedResult(
        condition_id=series.condition_id, output_id=series.output_id, fit_family=fit_family,
        equation=str(payload["model"].get("equation", "")), timepoints=selection.timepoints,
        aggregate_values=tuple(saved["aggregate_values"]), standard_deviations=tuple(saved.get("standard_deviations", [])),
        fit_result=result, curve_timepoints=tuple(curve["timepoints"]), curve_values=tuple(curve["values"]),
        error=None, rationale=rationale.strip() or None,
    )
