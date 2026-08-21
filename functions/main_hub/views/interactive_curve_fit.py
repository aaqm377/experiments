"""Stateless presentation helpers for the Run Hub Interactive Curve Fit tab."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import marimo as mo

from functions.main_hub.interactive_curve_fit import (
    CurveFitCondition,
    CurveFitDataCatalog,
    CurveFitOutput,
    CurveFitReadiness,
    CurveFitSeries,
    CurveFitTimeSelection,
)


@dataclass(frozen=True)
class InteractiveCurveFitState:
    catalog: CurveFitDataCatalog | None
    condition: CurveFitCondition | None
    error: str | None
    output: CurveFitOutput | None
    readiness: CurveFitReadiness | None
    selection: CurveFitTimeSelection | None
    series: CurveFitSeries | None


@dataclass(frozen=True)
class InteractiveCurveFitControls:
    condition_selector: Any
    model_selector: Any
    output_selector: Any
    reload: Any
    time_series_plot: Any


def build_time_series_figure(
    series: CurveFitSeries,
    *,
    condition: CurveFitCondition,
    output: CurveFitOutput,
):
    """Build the horizontal-brush Plotly view for one catalog selection."""
    import plotly.graph_objects as go

    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=series.replicate_timepoints,
            y=series.replicate_values,
            mode="markers",
            name=f"Replicate points ({output.replicate_column})",
            marker={"color": "#5f6368", "size": 7, "opacity": 0.55},
            hovertemplate="Time: %{x:.4g} h<br>Value: %{y:.5g}<extra>Replicate</extra>",
        )
    )
    error_values = [value if value is not None else 0.0 for value in series.standard_deviations]
    has_error = any(value is not None for value in series.standard_deviations)
    figure.add_trace(
        go.Scatter(
            x=series.aggregate_timepoints,
            y=series.aggregate_values,
            mode="lines+markers",
            name=f"Aggregate mean ({output.aggregate_column})",
            line={"color": "#1f77b4", "width": 2.5},
            marker={"color": "#1f77b4", "size": 9},
            error_y=(
                {
                    "type": "data",
                    "array": error_values,
                    "visible": True,
                    "color": "#1f77b4",
                    "thickness": 1.2,
                    "width": 4,
                }
                if has_error
                else None
            ),
            hovertemplate="Time: %{x:.4g} h<br>Mean: %{y:.5g}<extra>Aggregate</extra>",
        )
    )
    figure.update_layout(
        title={"text": f"{condition.label} — {output.label}", "x": 0.01},
        xaxis={"title": "Elapsed time (h)"},
        yaxis={"title": output.aggregate_column},
        hovermode="closest",
        dragmode="select",
        selectdirection="h",
        legend={"orientation": "h", "y": -0.2},
        margin={"l": 70, "r": 30, "t": 70, "b": 90},
        height=560,
        template="plotly_white",
    )
    return figure


def _selection_notice(state: InteractiveCurveFitState) -> Any:
    if state.selection is None:
        return mo.callout("Choose a condition and compatible output to inspect timepoints.", kind="info")
    if state.selection.is_empty:
        return mo.callout(
            "The horizontal brush did not include a measured aggregate timepoint. Drag across one or more points.",
            kind="warn",
        )
    timepoints = state.selection.timepoints
    if state.selection.requested_range is None:
        return mo.callout(
            "No brush selection yet; using all "
            f"{len(timepoints)} measured timepoints ({timepoints[0]:g}–{timepoints[-1]:g} h).",
            kind="info",
        )
    selected = ", ".join(f"{timepoint:g} h" for timepoint in timepoints)
    return mo.callout(f"Brush selection snapped to: {selected}.", kind="info")


def _readiness_notice(readiness: CurveFitReadiness | None) -> Any:
    if readiness is None:
        return mo.md("")
    return mo.callout(
        readiness.message,
        kind="success" if readiness.compatible else "warn",
    )


def render_interactive_curve_fit(
    state: InteractiveCurveFitState,
    controls: InteractiveCurveFitControls,
) -> Any:
    """Render the Stage 4 selection and horizontal-brush analysis surface."""
    if state.error:
        body = mo.callout(state.error, kind="danger")
    elif state.catalog is None:
        body = mo.callout(
            "Select a processed time-series run, then reload its finalized data.",
            kind="info",
        )
    else:
        body = mo.hstack(
            [
                mo.vstack(
                    [
                        mo.md("#### Fit inputs"),
                        controls.condition_selector,
                        controls.output_selector,
                        controls.model_selector,
                        controls.reload,
                        _selection_notice(state),
                        _readiness_notice(state.readiness),
                    ],
                    gap=0.75,
                ).style({"min-width": "300px", "max-width": "360px"}),
                mo.vstack(
                    [
                        mo.md("#### Select a time range"),
                        mo.md(
                            "Drag horizontally across the aggregate series. The selected interval is snapped to exact measured timepoints."
                        ),
                        controls.time_series_plot,
                    ],
                    gap=0.5,
                ),
            ],
            widths=[0.3, 0.7],
            align="start",
            wrap=True,
            gap=1,
        )
    return mo.vstack(
        [
            mo.md(
                "### Interactive Curve Fit\n"
                "Choose a complete base condition, a finalized raw or normalized output, and a fit model. "
                "This Stage 4 surface only selects data; it does not calculate or save a fit yet."
            ),
            body,
        ],
        gap=1,
    )
