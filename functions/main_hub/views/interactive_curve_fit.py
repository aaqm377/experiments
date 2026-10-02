"""Stateless presentation helpers for the Run Hub Interactive Curve Fit tab."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import marimo as mo
from functions.experiment_records.interactive_fit_evidence import InteractiveFitRecord, fit_legend_annotation

from functions.main_hub.interactive_curve_fit import (
    CurveFitComputedResult,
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
    computation: CurveFitComputedResult | None
    condition: CurveFitCondition | None
    error: str | None
    output: CurveFitOutput | None
    readiness: CurveFitReadiness | None
    selection: CurveFitTimeSelection | None
    series: CurveFitSeries | None
    export_error: str | None
    export_message: str | None
    save_error: str | None
    save_id: str | None
    reload_notice: str | None = None
    saved_fit: InteractiveFitRecord | None = None


@dataclass(frozen=True)
class InteractiveCurveFitControls:
    calculate_fit: Any
    condition_selector: Any
    model_selector: Any
    output_selector: Any
    rationale: Any
    export_fit: Any
    export_format: Any
    export_record: Any
    save_confirm: Any
    save_fit: Any
    reload: Any
    fit_plot: Any
    time_series_plot: Any
    x_selector: Any = None
    saved_fit_selector: Any = None
    reload_saved: Any = None
    range_inputs: Any = None
    chart_title: Any = None
    x_axis_label: Any = None
    y_axis_label: Any = None


def _best_legend_layout(*, title: str | None = None) -> dict[str, object]:
    """Use a readable in-plot equivalent of Matplotlib's ``loc='best'``.

    Plotly has no automatic ``best`` legend location.  Keeping the legend in
    the upper-right plot corner is its closest stable equivalent, while its
    opaque background keeps data and fit diagnostics legible.
    """
    layout: dict[str, object] = {
        "x": 0.99,
        "xanchor": "right",
        "y": 0.99,
        "yanchor": "top",
        "bgcolor": "rgba(255,255,255,0.88)",
        "bordercolor": "rgba(0,0,0,0.2)",
        "borderwidth": 1,
        "font": {"size": 11},
    }
    if title:
        layout["title"] = {"text": title, "font": {"size": 10}}
    return layout


def _live_fit_legend_annotation(computation: CurveFitComputedResult) -> str:
    """Format every saved fit detail for the live Plotly legend title."""
    if not computation.succeeded or computation.fit_result is None:
        return "Fit details unavailable"
    parameter_names = {
        "single_exponential_decay": ("A", "k", "C"),
        "linear": ("m", "b"),
        "logarithmic": ("A", "B"),
        "hill": ("bottom", "top", "ec50", "hill_coefficient"),
        "sinusoidal": ("amplitude", "angular_frequency", "phase", "offset"),
    }.get(computation.fit_family, ())
    result = computation.fit_result
    lines = [computation.equation or computation.fit_family]
    for key, label in (("r_squared", "R²"), ("MASE", "MASE"), ("rmse", "RMSE")):
        value = _format_number(result.get(key))
        if value != "not available":
            lines.append(f"{label} = {value}")
    for name in parameter_names:
        estimate = _format_number(result.get(name))
        if estimate == "not available":
            continue
        standard_error = _format_number(result.get(f"{name}_std_err"))
        suffix = f" ± {standard_error}" if standard_error != "not available" else ""
        lines.append(f"{name} = {estimate}{suffix}")
    return "<br>".join(lines)


def build_time_series_figure(
    series: CurveFitSeries,
    *,
    condition: CurveFitCondition,
    output: CurveFitOutput,
    selected_range: tuple[float, float] | None = None,
    title: str | None = None,
    x_axis_label: str | None = None,
    y_axis_label: str | None = None,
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
            hovertemplate=condition.x_label + ": %{x:.4g}<br>Value: %{y:.5g}<extra>Replicate</extra>",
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
            hovertemplate=condition.x_label + ": %{x:.4g}<br>Mean: %{y:.5g}<extra>Aggregate</extra>",
        )
    )
    figure.update_layout(
        title={"text": title or f"{condition.label} — {output.label}", "x": 0.01},
        xaxis={"title": x_axis_label or condition.x_label},
        yaxis={"title": y_axis_label or output.aggregate_column},
        hovermode="closest",
        dragmode="select",
        selectdirection="h",
        legend=_best_legend_layout(),
        margin={"l": 70, "r": 30, "t": 70, "b": 60},
        height=560,
        template="plotly_white",
    )
    if selected_range is not None:
        figure.add_vrect(x0=min(selected_range), x1=max(selected_range), fillcolor="#1f77b4", opacity=0.08, line_width=0)
    return figure


def _point_mask(timepoints: tuple[float, ...], selected: tuple[float, ...]) -> list[bool]:
    return [
        any(abs(timepoint - selected_timepoint) <= 1e-9 for selected_timepoint in selected)
        for timepoint in timepoints
    ]


def build_fitted_time_series_figure(
    series: CurveFitSeries,
    computation: CurveFitComputedResult,
    *,
    condition: CurveFitCondition,
    output: CurveFitOutput,
    title: str | None = None,
    x_axis_label: str | None = None,
    y_axis_label: str | None = None,
):
    """Render a reviewed fit with selected and excluded observations distinct."""
    import plotly.graph_objects as go

    selected_times = computation.timepoints
    aggregate_selected = _point_mask(series.aggregate_timepoints, selected_times)
    replicate_selected = _point_mask(series.replicate_timepoints, selected_times)

    figure = go.Figure()
    for included, label, color, opacity in (
        (False, "Excluded replicate points", "#9ca3af", 0.3),
        (True, "Selected replicate points", "#4b5563", 0.7),
    ):
        x_values = [
            timepoint
            for timepoint, is_selected in zip(series.replicate_timepoints, replicate_selected)
            if is_selected is included
        ]
        y_values = [
            value
            for value, is_selected in zip(series.replicate_values, replicate_selected)
            if is_selected is included
        ]
        if x_values:
            figure.add_trace(
                go.Scatter(
                    x=x_values,
                    y=y_values,
                    mode="markers",
                    name=label,
                    marker={"color": color, "size": 7, "opacity": opacity},
                    hovertemplate=condition.x_label + ": %{x:.4g}<br>Value: %{y:.5g}<extra>Replicate</extra>",
                )
            )

    for included, label, color in (
        (False, "Excluded aggregate mean", "#9ca3af"),
        (True, "Selected aggregate mean", "#1f77b4"),
    ):
        indices = [
            index
            for index, is_selected in enumerate(aggregate_selected)
            if is_selected is included
        ]
        if not indices:
            continue
        standard_deviations = [series.standard_deviations[index] for index in indices]
        has_error = any(value is not None for value in standard_deviations)
        figure.add_trace(
            go.Scatter(
                x=[series.aggregate_timepoints[index] for index in indices],
                y=[series.aggregate_values[index] for index in indices],
                mode="lines+markers",
                name=label,
                line={"color": color, "width": 2.5 if included else 1.5, "dash": "solid" if included else "dot"},
                marker={"color": color, "size": 9, "opacity": 1.0 if included else 0.45},
                error_y=(
                    {
                        "type": "data",
                        "array": [value if value is not None else 0.0 for value in standard_deviations],
                        "visible": True,
                        "color": color,
                        "thickness": 1.2,
                        "width": 4,
                    }
                    if has_error
                    else None
                ),
                hovertemplate=condition.x_label + ": %{x:.4g}<br>Mean: %{y:.5g}<extra>Aggregate</extra>",
            )
        )

    if computation.succeeded:
        figure.add_trace(
            go.Scatter(
                x=computation.curve_timepoints,
                y=computation.curve_values,
                mode="lines",
                name="Fitted curve (selected range)",
                line={"color": "#d62728", "width": 3},
                hovertemplate=condition.x_label + ": %{x:.4g}<br>Fit: %{y:.5g}<extra>Fit</extra>",
            )
        )
    if computation.timepoints:
        figure.add_vrect(
            x0=min(computation.timepoints),
            x1=max(computation.timepoints),
            fillcolor="#1f77b4",
            opacity=0.08,
            line_width=0,
            annotation_text="Fitted range",
            annotation_position="top left",
        )
    figure.update_layout(
        title={"text": title or f"Fit result — {condition.label} — {output.label}", "x": 0.01},
        xaxis={"title": x_axis_label or condition.x_label},
        yaxis={"title": y_axis_label or output.aggregate_column},
        hovermode="closest",
        legend=_best_legend_layout(title=_live_fit_legend_annotation(computation)),
        margin={"l": 70, "r": 30, "t": 70, "b": 60},
        height=560,
        template="plotly_white",
    )
    return figure


def _selection_notice(state: InteractiveCurveFitState) -> Any:
    if state.selection is None:
        return mo.callout("Choose a series and compatible output to inspect measured X values.", kind="info")
    if state.selection.is_empty:
        return mo.callout(
            "The horizontal brush did not include a measured aggregate point. Drag across one or more points.",
            kind="warn",
        )
    timepoints = state.selection.timepoints
    if state.selection.requested_range is None:
        return mo.callout(
            "No brush selection yet; using all "
            f"{len(timepoints)} measured X values ({timepoints[0]:g}–{timepoints[-1]:g}).",
            kind="info",
        )
    selected = ", ".join(f"{timepoint:g}" for timepoint in timepoints)
    return mo.callout(f"Brush selection snapped to: {selected}.", kind="info")


def _readiness_notice(readiness: CurveFitReadiness | None) -> Any:
    if readiness is None:
        return mo.md("")
    return mo.callout(
        readiness.message,
        kind="success" if readiness.compatible else "warn",
    )


def _format_number(value: object) -> str:
    try:
        numeric_value = float(value)
    except (TypeError, ValueError):
        return "not available"
    if numeric_value != numeric_value:
        return "not estimable"
    return f"{numeric_value:.6g}"


def _fit_summary(computation: CurveFitComputedResult | None) -> Any:
    if computation is None:
        return mo.callout(
            "Choose a compatible range, then click **Calculate fit**. Changing inputs alone never runs the optimizer.",
            kind="info",
        )
    if not computation.succeeded or computation.fit_result is None:
        return mo.callout(
            f"Fit could not be calculated: {computation.error or 'Unknown fit error.'}",
            kind="danger",
        )

    result = computation.fit_result
    parameter_names = {
        "single_exponential_decay": ("A", "k", "C"),
        "linear": ("m", "b"),
        "logarithmic": ("A", "B"),
        "hill": ("bottom", "top", "ec50", "hill_coefficient"),
        "sinusoidal": ("amplitude", "angular_frequency", "phase", "offset"),
    }.get(computation.fit_family, ())
    parameter_rows = "\n".join(
        f"| {name} | {_format_number(result.get(name))} ± {_format_number(result.get(f'{name}_std_err'))} |"
        for name in parameter_names
    )
    derived_rows = ""
    if "t_half" in result:
        derived_rows = (
            "\n\n#### Derived metrics\n\n"
            "| Metric | Value |\n| --- | ---: |\n"
            f"| Initial value | {_format_number(result.get('initial_value'))} |\n"
            f"| Half value | {_format_number(result.get('half_value'))} |\n"
            f"| Half-response X value | {_format_number(result.get('t_half'))} |"
        )
    rationale = (
        f"\n\n**Range rationale:** {computation.rationale}"
        if computation.rationale
        else ""
    )
    return mo.md(
        "#### Fit result\n\n"
        f"**Model:** `{computation.fit_family}`  \n"
        f"**Equation:** {computation.equation}  \n"
        f"**Fitted range:** {min(computation.timepoints):g}–{max(computation.timepoints):g} "
        f"({len(computation.timepoints)} aggregate points)\n\n"
        "| Diagnostic | Value |\n| --- | ---: |\n"
        f"| RMSE | {_format_number(result.get('rmse'))} |\n"
        f"| MASE | {_format_number(result.get('MASE'))} |\n"
        f"| R² | {_format_number(result.get('r_squared'))} |\n"
        f"| Point count | {_format_number(result.get('n_points'))} |\n\n"
        "#### Parameters\n\n"
        "| Parameter | Estimate ± standard error |\n| --- | ---: |\n"
        f"{parameter_rows}{derived_rows}{rationale}"
    )


def _save_notice(state: InteractiveCurveFitState) -> Any:
    if state.save_error:
        return mo.callout(state.save_error, kind="danger")
    if state.save_id:
        return mo.callout(
            f"Saved approved immutable interactive-fit record **{state.save_id}** in "
            "`results/interactive_fits/`. The pipeline data and canonical outputs were not changed.",
            kind="success",
        )
    return mo.md("")


def _export_notice(state: InteractiveCurveFitState) -> Any:
    if state.export_error:
        return mo.callout(state.export_error, kind="danger")
    if state.export_message:
        return mo.callout(state.export_message, kind="success")
    return mo.md("")


def build_saved_fit_figure(record: InteractiveFitRecord):
    """Display the immutable saved snapshot, never current workbook observations."""
    import plotly.graph_objects as go
    payload = record.payload
    selected = payload["selection"]
    settings = payload.get("chart_settings") or {}
    curve = payload.get("curve") or {}
    figure = go.Figure()
    deviations = selected.get("standard_deviations")
    figure.add_trace(go.Scatter(
        x=selected["timepoints"], y=selected["aggregate_values"], mode="markers", name="Saved aggregate mean",
        error_y={"type": "data", "array": [value or 0 for value in deviations], "visible": True} if deviations else None,
    ))
    figure.add_trace(go.Scatter(x=curve.get("timepoints", []), y=curve.get("values", []), mode="lines", name="Saved fitted curve"))
    figure.update_layout(
        title=(
            f"{settings.get('title', f'Saved {record.id} v{record.revision}')}"
            " — historical snapshot"
        ),
        xaxis_title=settings.get("x_axis", payload["source"].get("x_label", "Elapsed time (h)")),
        yaxis_title=settings.get("y_axis", payload["source"]["aggregate_column"]),
        legend=_best_legend_layout(title=fit_legend_annotation(payload).replace("\n", "<br>")),
        template="plotly_white", height=500,
    )
    return figure


def render_interactive_curve_fit(
    state: InteractiveCurveFitState,
    controls: InteractiveCurveFitControls,
) -> Any:
    """Render the Stage 5 selection, explicit-fit, and diagnostics surface."""
    if state.error:
        body = mo.callout(state.error, kind="danger")
    elif state.catalog is None:
        body = mo.callout(
            "Select a processed run, then reload its finalized data.",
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
                        controls.rationale,
                        mo.md("#### Chart labels"),
                        controls.chart_title if controls.chart_title is not None else mo.md(""),
                        controls.x_axis_label if controls.x_axis_label is not None else mo.md(""),
                        controls.y_axis_label if controls.y_axis_label is not None else mo.md(""),
                        controls.range_inputs if controls.range_inputs is not None else mo.md(""),
                        controls.reload,
                        _selection_notice(state),
                        _readiness_notice(state.readiness),
                        controls.calculate_fit,
                        _fit_summary(state.computation),
                        mo.md("#### Save approved fit"),
                        controls.save_confirm,
                        controls.save_fit,
                        _save_notice(state),
                        mo.md("#### Export saved fit"),
                        mo.md(
                            "Export an immutable saved `IFNN` fit as SVG or PNG. "
                            "An exported SVG can then be promoted to `F0X` evidence in Experiment record."
                        ),
                        controls.export_record,
                        controls.export_format,
                        controls.export_fit,
                        _export_notice(state),
                    ],
                    gap=0.75,
                ).style({"min-width": "300px", "max-width": "360px"}),
                mo.vstack(
                    [
                        mo.md("#### Select an X range"),
                        mo.md(
                            "Drag horizontally across the aggregate series. The selected interval is snapped to exact measured X values."
                        ),
                        controls.time_series_plot,
                        controls.fit_plot if controls.fit_plot is not None else mo.md(""),
                        mo.accordion({f"Saved {state.saved_fit.id} v{state.saved_fit.revision} snapshot": mo.vstack([
                            mo.md("This is the exact saved analysis, independent of current finalized data. Updating never changes this revision."),
                            mo.ui.plotly(build_saved_fit_figure(state.saved_fit), config={"displaylogo": False, "responsive": True}),
                        ])}, lazy=False) if state.saved_fit is not None else mo.md(""),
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
                "A fit uses only the snapped aggregate range after you explicitly click **Calculate fit**; it is not saved yet."
            ),
            *([controls.saved_fit_selector, controls.reload_saved] if controls.saved_fit_selector is not None else []),
            *([controls.x_selector] if controls.x_selector is not None else []),
            mo.callout(state.reload_notice, kind="info") if state.reload_notice else mo.md(""),
            body,
        ],
        gap=1,
    )
