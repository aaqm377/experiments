"""Read-only finalized-data catalog for the planned Interactive Curve Fit tab.

The catalog is intentionally separate from Marimo state and from the pipeline
curve-fit adapter.  It discovers only persisted time-series transform outputs;
it neither recalculates data nor writes results.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping

import numpy as np
import pandas as pd

from functions.data_analysis.fit_core import (
    build_fit_curve,
    fit_family_spec,
    fit_model_family,
    resolve_fit_family,
)

from .controller import RunRecord, describe_run


class CurveFitCatalogError(ValueError):
    """Raised when finalized time-series data cannot form an analysis catalog."""


@dataclass(frozen=True)
class CurveFitCondition:
    """One stable base condition available in finalized time-series data."""

    id: str
    label: str
    x_label: str = "Elapsed time (h)"


@dataclass(frozen=True)
class CurveFitOutput:
    """One aggregate output and its paired replicate/uncertainty columns."""

    id: str
    label: str
    source_name: str
    aggregate_column: str
    replicate_column: str | None
    std_column: str | None
    normalization: str
    compatible: bool
    message: str | None


@dataclass(frozen=True)
class CurveFitAvailability:
    """Usable aggregate timepoints for one condition/output pair."""

    condition_id: str
    output_id: str
    timepoints: tuple[float, ...]
    aggregate_rows: int


@dataclass(frozen=True)
class CurveFitReadiness:
    """Whether an output can be fit by a requested model over a time range."""

    condition_id: str
    output_id: str
    fit_family: str
    timepoints: tuple[float, ...]
    compatible: bool
    message: str


@dataclass(frozen=True)
class CurveFitSeries:
    """Persisted aggregate and replicate observations for one catalog choice."""

    condition_id: str
    output_id: str
    aggregate_timepoints: tuple[float, ...]
    aggregate_values: tuple[float, ...]
    standard_deviations: tuple[float | None, ...]
    replicate_timepoints: tuple[float, ...]
    replicate_values: tuple[float, ...]


@dataclass(frozen=True)
class CurveFitTimeSelection:
    """An inclusive horizontal brush snapped to measured aggregate timepoints."""

    requested_range: tuple[float, float] | None
    timepoints: tuple[float, ...]

    @property
    def is_empty(self) -> bool:
        return not self.timepoints


@dataclass(frozen=True)
class CurveFitComputedResult:
    """One in-memory fit over an explicitly selected aggregate time interval."""

    condition_id: str
    output_id: str
    fit_family: str
    equation: str
    timepoints: tuple[float, ...]
    aggregate_values: tuple[float, ...]
    standard_deviations: tuple[float | None, ...]
    fit_result: Mapping[str, float | int] | None
    curve_timepoints: tuple[float, ...]
    curve_values: tuple[float, ...]
    error: str | None
    rationale: str | None

    @property
    def succeeded(self) -> bool:
        return self.error is None and self.fit_result is not None


@dataclass(frozen=True)
class CurveFitDataCatalog:
    """A read-only catalog of finalized time-series fit inputs for one run."""

    run: RunRecord
    workbook_path: Path
    grouped_sheet: str
    final_sheet: str
    source_name: str
    conditions: tuple[CurveFitCondition, ...]
    outputs: tuple[CurveFitOutput, ...]
    availability: tuple[CurveFitAvailability, ...]
    warnings: tuple[str, ...]
    x_column: str = "time"

    def output(self, output_id: str) -> CurveFitOutput | None:
        return next((item for item in self.outputs if item.id == output_id), None)

    def condition(self, condition_id: str) -> CurveFitCondition | None:
        return next((item for item in self.conditions if item.id == condition_id), None)

    def availability_for(
        self,
        condition_id: str,
        output_id: str,
    ) -> CurveFitAvailability | None:
        return next(
            (
                item
                for item in self.availability
                if item.condition_id == condition_id and item.output_id == output_id
            ),
            None,
        )


_REQUIRED_COLUMNS = {"time", "unique_label"}
_NON_OUTPUT_COLUMNS = {
    "mean_time",
    "mean_count",
    "mean_replicate",
}

_FIT_MODEL_ASSUMPTIONS = {
    "single_exponential_decay": "a nonnegative decaying exponential with a nonnegative baseline is appropriate.",
    "linear": "the selected response is adequately described by a straight-line trend.",
    "logarithmic": "all selected X values are greater than zero and a logarithmic response is appropriate.",
    "hill": "all selected X values are nonnegative and a sigmoidal Hill response is appropriate.",
    "sinusoidal": "the selected response has a repeatable periodic component.",
}


def _record(run: RunRecord | str | Path) -> RunRecord:
    return run if isinstance(run, RunRecord) else describe_run(run)


def _numeric_series(frame: pd.DataFrame, column: str) -> pd.Series:
    return pd.to_numeric(frame[column], errors="coerce")


def _has_numeric_values(frame: pd.DataFrame, column: str) -> bool:
    return column in frame.columns and _numeric_series(frame, column).notna().any()


def _time_sheet_pair(workbook: pd.ExcelFile) -> tuple[str, str, str]:
    """Find the persisted grouped/final pair for time-series output only."""
    sheets = set(workbook.sheet_names)
    if {"time_grouped_df", "time_final_combined_df"}.issubset(sheets):
        return "time_grouped_df", "time_final_combined_df", "time"
    if {"grouped_df", "final_combined_df"}.issubset(sheets):
        # A single-source transform writes these names and represents time data
        # when it contains the required elapsed-time column.
        return "grouped_df", "final_combined_df", "time"
    raise CurveFitCatalogError(
        "Interactive Curve Fit requires finalized time-series sheets "
        "('grouped_df'/'final_combined_df' or their 'time_' equivalents)."
    )


def _normalization_label(readout: str) -> str:
    lowered = readout.casefold()
    if "fold/ref" in lowered:
        return "Reference-fold normalized"
    if "_norm0" in lowered:
        return "Time-zero normalized"
    if "_normmax" in lowered or "_norm_max" in lowered:
        return "Maximum normalized"
    if "_norm" in lowered:
        return "Normalized"
    return "Raw pipeline output"


def fit_model_assumption(fit_family: str) -> str:
    """Return the user-facing assumption for one registered model family."""
    canonical_family = resolve_fit_family(fit_family)
    return _FIT_MODEL_ASSUMPTIONS.get(
        canonical_family,
        "the selected data satisfy the model's declared mathematical constraints.",
    )


def _output_candidates(grouped: pd.DataFrame) -> tuple[str, ...]:
    """Return aggregate measurement columns in their persisted sheet order."""
    return tuple(
        column
        for column in grouped.columns
        if column.startswith("mean_")
        and column not in _NON_OUTPUT_COLUMNS
        and _has_numeric_values(grouped, column)
    )


def _paired_columns(
    grouped: pd.DataFrame,
    final: pd.DataFrame,
    aggregate_column: str,
) -> tuple[str, str | None, str | None, str | None]:
    """Return readout/replicate/SD columns and any display-readiness warning."""
    readout = aggregate_column.removeprefix("mean_")
    replicate_column = readout if _has_numeric_values(final, readout) else None
    std_candidate = f"std_{readout}"
    std_column = std_candidate if _has_numeric_values(grouped, std_candidate) else None
    message = None
    if replicate_column is None:
        message = (
            f"Cannot display replicate points because finalized individual data "
            f"does not contain numeric column '{readout}'."
        )
    return readout, replicate_column, std_column, message


def _condition_rows(grouped: pd.DataFrame) -> tuple[CurveFitCondition, ...]:
    values = grouped["unique_label"].dropna().astype(str)
    values = values[values.str.strip().ne("")]
    return tuple(
        CurveFitCondition(id=value, label=value)
        for value in dict.fromkeys(values.tolist())
    )


def _availability(
    grouped: pd.DataFrame,
    conditions: tuple[CurveFitCondition, ...],
    outputs: tuple[CurveFitOutput, ...],
) -> tuple[CurveFitAvailability, ...]:
    availability: list[CurveFitAvailability] = []
    labels = grouped["unique_label"].astype(str)
    numeric_time = _numeric_series(grouped, "time")
    for output in outputs:
        numeric_values = _numeric_series(grouped, output.aggregate_column)
        for condition in conditions:
            mask = (labels == condition.id) & numeric_time.notna() & numeric_values.notna()
            times = tuple(sorted(set(float(value) for value in numeric_time.loc[mask])))
            availability.append(
                CurveFitAvailability(
                    condition_id=condition.id,
                    output_id=output.id,
                    timepoints=times,
                    aggregate_rows=int(mask.sum()),
                )
            )
    return tuple(availability)


def load_curve_fit_catalog(run: RunRecord | str | Path, *, x_column: str = "time") -> CurveFitDataCatalog:
    """Load one run's compatible finalized time-series condition/output catalog.

    This is deliberately a persisted-artifact reader. A missing or unsuitable
    final workbook produces an explanatory error instead of falling back to a
    transform cache or to raw input workbooks.
    """
    record = _record(run)
    workbook_path = record.path / "results" / "final_data.xlsx"
    if not workbook_path.is_file():
        raise CurveFitCatalogError(
            "Interactive Curve Fit requires results/final_data.xlsx. "
            "Run Transform first."
        )

    try:
        with pd.ExcelFile(workbook_path) as workbook:
            grouped_sheet, final_sheet, source_name = _time_sheet_pair(workbook)
            grouped = pd.read_excel(workbook, sheet_name=grouped_sheet)
            final = pd.read_excel(workbook, sheet_name=final_sheet)
    except CurveFitCatalogError:
        raise
    except Exception as exc:
        raise CurveFitCatalogError(
            f"Could not read finalized time-series data from {workbook_path.name}: {exc}"
        ) from exc

    missing_grouped = sorted(_REQUIRED_COLUMNS - set(grouped.columns))
    missing_final = sorted(_REQUIRED_COLUMNS - set(final.columns))
    if missing_grouped or missing_final:
        missing = []
        if missing_grouped:
            missing.append(f"{grouped_sheet}: {', '.join(missing_grouped)}")
        if missing_final:
            missing.append(f"{final_sheet}: {', '.join(missing_final)}")
        raise CurveFitCatalogError(
            "Interactive Curve Fit requires time and unique_label columns in finalized data ("
            + "; ".join(missing)
            + ")."
        )

    if x_column not in {"time", "parameter_1_value"}:
        raise CurveFitCatalogError(f"Unsupported fit X variable: {x_column}")
    if x_column == "parameter_1_value":
        from functions.parameter_series import parameter_series_frame, parameter_axis_label
        try:
            grouped = parameter_series_frame(grouped)
            final = parameter_series_frame(final)
        except ValueError as exc:
            raise CurveFitCatalogError(str(exc)) from exc
        source_name = "parameter_1"
        conditions = tuple(
            CurveFitCondition(
                id=identity,
                label=" | ".join(
                    f"{key}={subset.iloc[0][key]}"
                    for key in ("condition", "reporter", "selection", "parameter_1", "parameter_1_units",
                                "parameter_2", "parameter_2_value", "parameter_2_units", "control", "reference", "_source_time")
                    if pd.notna(subset.iloc[0][key])
                ),
                x_label=parameter_axis_label(subset),
            )
            for identity, subset in grouped.groupby("unique_label", sort=False)
        )
    else:
        conditions = _condition_rows(grouped)
    if not conditions:
        raise CurveFitCatalogError(
            f"{grouped_sheet} has no non-empty unique_label values for base-condition selection."
        )

    outputs: list[CurveFitOutput] = []
    warnings: list[str] = []
    for aggregate_column in _output_candidates(grouped):
        readout, replicate_column, std_column, message = _paired_columns(
            grouped,
            final,
            aggregate_column,
        )
        output = CurveFitOutput(
            id=f"{source_name}:{aggregate_column}",
            label=f"{readout} — {_normalization_label(readout)} ({aggregate_column})",
            source_name=source_name,
            aggregate_column=aggregate_column,
            replicate_column=replicate_column,
            std_column=std_column,
            normalization=_normalization_label(readout),
            compatible=replicate_column is not None,
            message=message,
        )
        outputs.append(output)
        if message:
            warnings.append(f"{aggregate_column}: {message}")

    if not outputs:
        raise CurveFitCatalogError(
            f"{grouped_sheet} has no numeric mean_<readout> columns for curve fitting."
        )

    output_tuple = tuple(outputs)
    return CurveFitDataCatalog(
        run=record,
        workbook_path=workbook_path,
        grouped_sheet=grouped_sheet,
        final_sheet=final_sheet,
        source_name=source_name,
        conditions=conditions,
        outputs=output_tuple,
        availability=_availability(grouped, conditions, output_tuple),
        warnings=tuple(warnings),
        x_column=x_column,
    )


def load_curve_fit_series(
    catalog: CurveFitDataCatalog,
    *,
    condition_id: str,
    output_id: str,
) -> CurveFitSeries:
    """Load display observations for one compatible condition/output choice."""
    condition = catalog.condition(condition_id)
    output = catalog.output(output_id)
    if condition is None:
        raise CurveFitCatalogError("Selected base condition is not in this run's catalog.")
    if output is None:
        raise CurveFitCatalogError("Selected output is not in this run's catalog.")
    if not output.compatible or output.replicate_column is None:
        raise CurveFitCatalogError(
            output.message or "Selected output lacks compatible replicate display data."
        )

    try:
        with pd.ExcelFile(catalog.workbook_path) as workbook:
            grouped = pd.read_excel(workbook, sheet_name=catalog.grouped_sheet)
            final = pd.read_excel(workbook, sheet_name=catalog.final_sheet)
    except Exception as exc:
        raise CurveFitCatalogError(
            f"Could not reload finalized time-series data from {catalog.workbook_path.name}: {exc}"
        ) from exc

    if catalog.x_column == "parameter_1_value":
        from functions.parameter_series import parameter_series_frame
        grouped = parameter_series_frame(grouped)
        final = parameter_series_frame(final)

    grouped_rows = grouped.loc[
        grouped["unique_label"].astype(str).eq(condition.id),
        ["time", output.aggregate_column, *([output.std_column] if output.std_column else [])],
    ].copy()
    grouped_rows["time"] = pd.to_numeric(grouped_rows["time"], errors="coerce")
    grouped_rows[output.aggregate_column] = pd.to_numeric(
        grouped_rows[output.aggregate_column], errors="coerce"
    )
    grouped_rows = grouped_rows.dropna(subset=["time", output.aggregate_column]).sort_values("time")
    if catalog.x_column != "time" and grouped_rows["time"].duplicated().any():
        raise CurveFitCatalogError("Multiple aggregate rows share a Parameter 1 value in this series; resolve duplicate metadata before fitting.")
    if grouped_rows.empty:
        raise CurveFitCatalogError(
            "Selected condition/output has no usable aggregate time-series observations."
        )

    if output.std_column:
        std_values = pd.to_numeric(grouped_rows[output.std_column], errors="coerce")
        standard_deviations = tuple(
            float(value) if pd.notna(value) and float(value) >= 0 else None
            for value in std_values
        )
    else:
        standard_deviations = (None,) * len(grouped_rows)

    replicate_rows = final.loc[
        final["unique_label"].astype(str).eq(condition.id),
        ["time", output.replicate_column],
    ].copy()
    replicate_rows["time"] = pd.to_numeric(replicate_rows["time"], errors="coerce")
    replicate_rows[output.replicate_column] = pd.to_numeric(
        replicate_rows[output.replicate_column], errors="coerce"
    )
    replicate_rows = replicate_rows.dropna(subset=["time", output.replicate_column]).sort_values("time")
    if replicate_rows.empty:
        raise CurveFitCatalogError(
            "Selected condition/output has no usable replicate time-series observations."
        )

    return CurveFitSeries(
        condition_id=condition.id,
        output_id=output.id,
        aggregate_timepoints=tuple(float(value) for value in grouped_rows["time"]),
        aggregate_values=tuple(float(value) for value in grouped_rows[output.aggregate_column]),
        standard_deviations=standard_deviations,
        replicate_timepoints=tuple(float(value) for value in replicate_rows["time"]),
        replicate_values=tuple(float(value) for value in replicate_rows[output.replicate_column]),
    )


def plotly_x_range(ranges: object) -> tuple[float, float] | None:
    """Read a horizontal Plotly brush range without depending on Marimo widgets."""
    if not isinstance(ranges, Mapping):
        return None
    for key in ("x", "xaxis"):
        value = ranges.get(key)
        if not isinstance(value, (list, tuple)) or len(value) != 2:
            continue
        try:
            start, end = (float(value[0]), float(value[1]))
        except (TypeError, ValueError):
            continue
        if np.isfinite(start) and np.isfinite(end):
            return min(start, end), max(start, end)
    return None


def snap_curve_fit_time_selection(
    series: CurveFitSeries,
    requested_range: tuple[float, float] | None,
) -> CurveFitTimeSelection:
    """Snap an inclusive horizontal brush to measured aggregate timepoints."""
    measured = tuple(sorted(set(series.aggregate_timepoints)))
    if requested_range is None:
        return CurveFitTimeSelection(requested_range=None, timepoints=measured)
    start, end = sorted((float(requested_range[0]), float(requested_range[1])))
    tolerance = 1e-9
    return CurveFitTimeSelection(
        requested_range=(start, end),
        timepoints=tuple(
            timepoint
            for timepoint in measured
            if start - tolerance <= timepoint <= end + tolerance
        ),
    )


def calculate_curve_fit(
    series: CurveFitSeries,
    selection: CurveFitTimeSelection,
    *,
    fit_family: str,
    rationale: str | None = None,
) -> CurveFitComputedResult:
    """Fit one selected aggregate range without writing an analysis artifact.

    The configured pipeline fits the grouped mean series. This service uses the
    same source and shared fit core, while preserving individual standard
    deviations for display only. Weighting is intentionally unchanged from the
    configured pipeline.
    """
    canonical_family = resolve_fit_family(fit_family)
    clean_rationale = rationale.strip() if rationale and rationale.strip() else None
    try:
        spec = fit_family_spec(canonical_family)
    except NotImplementedError as exc:
        return CurveFitComputedResult(
            condition_id=series.condition_id,
            output_id=series.output_id,
            fit_family=canonical_family,
            equation="",
            timepoints=(),
            aggregate_values=(),
            standard_deviations=(),
            fit_result=None,
            curve_timepoints=(),
            curve_values=(),
            error=str(exc),
            rationale=clean_rationale,
        )

    selected_times = tuple(sorted(set(float(value) for value in selection.timepoints)))
    selected_mask = np.asarray(
        [
            any(np.isclose(timepoint, selected, rtol=0.0, atol=1e-9) for selected in selected_times)
            for timepoint in series.aggregate_timepoints
        ],
        dtype=bool,
    )
    selected_x = np.asarray(series.aggregate_timepoints, dtype=float)[selected_mask]
    selected_y = np.asarray(series.aggregate_values, dtype=float)[selected_mask]
    selected_std = tuple(
        standard_deviation
        for standard_deviation, include in zip(series.standard_deviations, selected_mask)
        if include
    )
    selected_timepoints = tuple(float(value) for value in selected_x)
    selected_values = tuple(float(value) for value in selected_y)

    if not len(selected_x):
        error = "Select at least one measured aggregate timepoint before calculating a fit."
    elif len(selected_x) < spec.min_points:
        error = f"{canonical_family} requires at least {spec.min_points} data points."
    else:
        try:
            fit_result = fit_model_family(selected_x, selected_y, canonical_family)
            curve = build_fit_curve(
                fit_result,
                canonical_family,
                x_min=float(selected_x.min()),
                x_max=float(selected_x.max()),
            )
            return CurveFitComputedResult(
                condition_id=series.condition_id,
                output_id=series.output_id,
                fit_family=canonical_family,
                equation=spec.equation,
                timepoints=selected_timepoints,
                aggregate_values=selected_values,
                standard_deviations=selected_std,
                fit_result={key: value.item() if isinstance(value, np.generic) else value for key, value in fit_result.items()},
                curve_timepoints=tuple(float(value) for value in curve["x"]),
                curve_values=tuple(float(value) for value in curve["y"]),
                error=None,
                rationale=clean_rationale,
            )
        except RuntimeError as exc:
            error = (
                f"{canonical_family} could not converge for the selected range. "
                "Try a simpler model, a different time interval, or inspect the aggregate series. "
                f"Detail: {exc}"
            )
        except ValueError as exc:
            error = f"{canonical_family} is unsuitable for the selected range: {exc}"
        except Exception as exc:
            error = f"{canonical_family} failed while fitting the selected range: {exc}"

    return CurveFitComputedResult(
        condition_id=series.condition_id,
        output_id=series.output_id,
        fit_family=canonical_family,
        equation=spec.equation,
        timepoints=selected_timepoints,
        aggregate_values=selected_values,
        standard_deviations=selected_std,
        fit_result=None,
        curve_timepoints=(),
        curve_values=(),
        error=error,
        rationale=clean_rationale,
    )


def curve_fit_catalog_readiness(
    catalog: CurveFitDataCatalog,
    *,
    condition_id: str,
    output_id: str,
    fit_family: str,
    timepoints: Iterable[float] | None = None,
) -> CurveFitReadiness:
    """Describe whether a selected catalog source is suitable for a fit family.

    When ``timepoints`` is supplied, it must be an exact subset of the catalog's
    measured timepoints. Stage 4 will pass the snapped brush selection here.
    """
    output = catalog.output(output_id)
    if output is None:
        return CurveFitReadiness(
            condition_id, output_id, fit_family, (), False, "Selected output is not in this run's catalog."
        )
    if catalog.condition(condition_id) is None:
        return CurveFitReadiness(
            condition_id, output_id, fit_family, (), False, "Selected base condition is not in this run's catalog."
        )
    if not output.compatible:
        return CurveFitReadiness(
            condition_id,
            output_id,
            fit_family,
            (),
            False,
            output.message or "Selected output is incompatible with interactive curve fitting.",
        )

    point_name = "timepoints" if catalog.x_column == "time" else "X values"
    available = catalog.availability_for(condition_id, output_id)
    available_times = available.timepoints if available is not None else ()
    requested_times = available_times if timepoints is None else tuple(
        sorted(set(float(value) for value in timepoints))
    )
    unavailable = sorted(set(requested_times) - set(available_times))
    if unavailable:
        return CurveFitReadiness(
            condition_id,
            output_id,
            fit_family,
            requested_times,
            False,
            f"Selected {point_name} are not measured for this condition/output: "
            + ", ".join(f"{value:g}" for value in unavailable),
        )

    canonical_family = resolve_fit_family(fit_family)
    try:
        spec = fit_family_spec(canonical_family)
    except NotImplementedError as exc:
        return CurveFitReadiness(
            condition_id, output_id, canonical_family, requested_times, False, str(exc)
        )
    if len(requested_times) < spec.min_points:
        return CurveFitReadiness(
            condition_id,
            output_id,
            canonical_family,
            requested_times,
            False,
            f"{canonical_family} requires at least {spec.min_points} measured {point_name}; "
            f"{len(requested_times)} are available.",
        )
    try:
        if spec.validate is not None:
            spec.validate(np.asarray(requested_times, dtype=float), np.zeros(len(requested_times)))
    except ValueError as exc:
        return CurveFitReadiness(
            condition_id, output_id, canonical_family, requested_times, False, str(exc)
        )
    return CurveFitReadiness(
        condition_id,
        output_id,
        canonical_family,
        requested_times,
        True,
        f"{len(requested_times)} measured {point_name} are compatible with {canonical_family}. "
        f"Model assumption: {fit_model_assumption(canonical_family)}",
    )
