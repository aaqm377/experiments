"""Stateless presentation for the native, plot-local Run Hub editor."""

from __future__ import annotations

import base64
from dataclasses import dataclass
from html import escape
from typing import Any

import marimo as mo

from functions.main_hub.plot_editor import master_visual_override_json


@dataclass(frozen=True)
class PlotEditorState:
    error: str | None
    plot: Any
    plot_count: int
    preview: Any
    save_error: str | None
    save_message: str | None
    condition_filter_message: str | None = None
    recreation_source: Any = None
    recreation_error: str | None = None
    input_warning: str | None = None


@dataclass(frozen=True)
class PlotEditorControls:
    confirm_save: Any
    figure_height: Any
    figure_width: Any
    grid: Any
    legend_location: Any
    legend_visible: Any
    plot_selector: Any
    reload: Any
    save: Any
    series_styles: Any
    title: Any
    xlabel: Any
    xlim: Any
    xscale: Any
    ylabel: Any
    ylim: Any
    yscale: Any
    auto_fit_conditions: Any = None
    condition_clear_all: Any = None
    condition_select_all: Any = None
    condition_table: Any = None
    gradient: Any = None
    bar_timepoint_input: Any = None
    bar_timepoint_slider: Any = None
    recreation_selector: Any = None
    x_tick_rotation: Any = None
    x_label_fields: Any = None
    legend_label_fields: Any = None
    font_sizes: Any = None
    data_values: Any = None
    light_interval: Any = None
    master_visual_override: Any = None
    pane_split: Any = None
    history: Any = None
    condition_presets: Any = None
    master_apply: Any = None
    standard_error_visible: Any = None
    line_width: Any = None


def condition_property_fields(properties: Any, standard_error: Any = None) -> Any:
    """Keep bold labels beside their fields without widening a narrow pane."""
    error_field = standard_error if standard_error is not None else mo.md("Not available")
    return mo.Html(
        '<div class="plot-condition-property-fields" style="display:grid;'
        'grid-template-columns:max-content minmax(0,1fr);align-items:center;'
        'column-gap:0.35rem;row-gap:0.3rem;min-width:0;max-width:100%;">'
        '<strong>Properties:</strong><div style="min-width:0;max-width:100%;">'
        f'{properties.text}</div>'
        '<strong>StdE:</strong><div style="min-width:0;max-width:100%;">'
        f'{error_field.text}</div></div>'
    )


def condition_property_row(include: Any, condition: str, properties: Any,
                           standard_error: Any = None, *, separator: bool = True) -> Any:
    fields = condition_property_fields(properties, standard_error)
    border = "1px solid #d1d5db" if separator else "none"
    return mo.Html(
        '<div class="plot-condition-row" style="display:flex;flex-wrap:wrap;'
        'align-items:center;gap:0.5rem;min-width:0;max-width:100%;'
        f'border-bottom:{border};padding:0.25rem 0 0.5rem;">'
        f'<div style="min-width:0;flex:0 0 1.25rem;">{include.text}</div>'
        '<div style="min-width:0;flex:1 1 8rem;overflow-wrap:anywhere;white-space:pre-wrap;'
        f'font-family:monospace;font-size:0.85em;">{escape(condition)}</div>'
        f'<div style="min-width:0;max-width:100%;flex:1.25 1 13rem;">{fields.text}</div></div>'
    )


def restorable_number(ui, **options):
    """A cleared numeric editor must remain cleared during Undo/Redo."""
    if options.get("value") is None:
        options.pop("start", None)
        options.pop("stop", None)
    return ui.ui.number(**options)


def _feedback(state: PlotEditorState) -> Any:
    if state.save_error:
        return mo.callout(state.save_error, kind="danger")
    if state.save_message:
        return mo.callout(state.save_message, kind="success")
    if state.preview is None:
        return mo.callout(
            "Adjust a value to build a preview, or select another recipe.",
            kind="info",
        )
    if not state.preview.changed:
        return mo.callout(
            "This preview matches canonical `v0`; change at least one visual "
            "property before saving an iteration.",
            kind="info",
        )
    return mo.callout(
        "This is an unsaved visual preview. It does not change the canonical "
        "PDF, `master_config.yaml`, or other plots.",
        kind="warn",
    )


def _preview(state: PlotEditorState) -> Any:
    if state.preview is None:
        return mo.md("")
    svg_data = base64.b64encode(state.preview.svg.encode("utf-8")).decode("ascii")
    preview_image = mo.Html(
        '<img '
        f'src="data:image/svg+xml;base64,{svg_data}" '
        f'alt="{escape(f"Preview of {state.plot.title}")}" '
        'style="display:block;max-width:100%;height:auto;" />'
    )
    current_preview = mo.vstack(
        [
            mo.md("#### Live preview"),
            preview_image,
            mo.accordion(
                {
                    "Review visual overrides": mo.ui.code_editor(
                        value=master_visual_override_json(
                            state.plot, state.preview.overrides
                        ),
                        language="json",
                        min_height=80,
                        max_height=120,
                        label="Visual Override Review (one-line JSON)",
                        show_copy_button=True,
                        disabled=True,
                    )
                },
                lazy=False,
            ),
        ],
        gap=0.5,
    )
    source = state.recreation_source
    if source is None:
        return current_preview
    previous_preview = mo.vstack(
        [
            mo.md(f"Baseline `{source.baseline_id}`"),
            mo.image(
                source.artifact_path,
                width="100%",
                alt=f"Previous {source.title}",
            ),
        ],
        gap=0.5,
    )
    return mo.vstack(
        [
            current_preview,
            mo.accordion(
                {f"Previous saved `{source.iteration}`": previous_preview},
                lazy=True,
            ),
        ],
        gap=1,
    )


def _bounded_editor_panes(panes: Any) -> Any:
    """Constrain the actual flex-item wrappers, not only their children."""
    return mo.Html(f'<div class="plot-editor-panes" style="min-width:0;max-width:100%;">{panes.text}</div>')


def render_plot_editor(state: PlotEditorState, controls: PlotEditorControls) -> Any:
    """Render recipe selection, visual controls, live preview, and save gate."""
    if state.error:
        body = mo.callout(state.error, kind="danger")
    elif state.plot is None:
        body = mo.callout(
            "No editable plot recipes are available for this run yet. New plots "
            "gain recipes after a normal Plotting run; legacy indexed PDF pages "
            "remain browsable and downloadable.",
            kind="info",
        )
    else:
        recreation_notice = (
            mo.callout(state.recreation_error, kind="warn")
            if state.recreation_error
            else mo.callout(
                (
                    f"Reviewing saved `{state.recreation_source.iteration}` from the "
                    f"{'stale' if getattr(state.recreation_source, 'stale', True) else 'current'} "
                    f"baseline `{state.recreation_source.baseline_id}`. The live "
                    "preview applies its saved visual overrides to the current "
                    "canonical baseline only; saving creates a new current-baseline "
                    "iteration and never changes the old artifact."
                ),
                kind="info",
            )
            if state.recreation_source is not None
            else mo.md("")
        )
        if state.condition_filter_message:
            condition_section = mo.vstack([
                mo.callout(state.condition_filter_message, kind="info"),
                controls.line_width if controls.line_width is not None else mo.md(""),
            ])
        elif controls.condition_table is None:
            condition_section = controls.line_width if controls.line_width is not None else mo.md("")
        else:
            condition_section = mo.vstack(
                [
                    controls.condition_presets if controls.condition_presets is not None else mo.md(""),
                    mo.hstack(
                        [
                            controls.condition_select_all,
                            controls.condition_clear_all,
                        ],
                        widths="equal",
                        gap=0.5,
                    ),
                    controls.condition_table,
                    controls.line_width if controls.line_width is not None else mo.md(""),
                    controls.auto_fit_conditions,
                    mo.md("Numeric X/Y limits stay fixed, including canonical ranges. Enter `auto` for an axis to rescale with the selected conditions."),
                ],
                gap=0.5,
            )
        control_panel = mo.vstack(
            [
                mo.md("#### Visual controls"),
                mo.callout(
                    f"{state.input_warning} Fix the input to update the preview or save. "
                    "Any visible preview is the last valid version, not the invalid edits.",
                    kind="warn",
                ) if state.input_warning else mo.md(""),
                controls.title,
                controls.bar_timepoint_slider,
                controls.bar_timepoint_input,
                controls.xlabel,
                controls.x_tick_rotation,
                controls.x_label_fields,
                controls.ylabel,
                controls.xscale,
                controls.xlim,
                controls.yscale,
                controls.ylim,
                controls.grid,
                controls.legend_visible,
                controls.legend_location,
                controls.legend_label_fields if controls.legend_label_fields is not None else mo.md(""),
                mo.accordion({"Font sizes (points)": mo.vstack([
                    controls.data_values if controls.data_values is not None else mo.md(""),
                    controls.font_sizes,
                ])}, lazy=False)
                if controls.font_sizes is not None else mo.md(""),
                controls.figure_width,
                controls.figure_height,
                controls.light_interval or mo.md(""),
                controls.series_styles,
                mo.md("#### Colors and data points"),
                controls.gradient if controls.gradient is not None else mo.md(""),
                mo.md("#### Conditions"),
                controls.standard_error_visible if controls.standard_error_visible is not None else mo.md(""),
                condition_section,
                mo.md("#### Master Visual Override"),
                mo.md(
                    "Paste a one-line payload copied from **Review visual overrides** "
                    "and click **Apply visual options** to populate this plot's controls. "
                    "Pasting alone changes nothing; applied options remain individually editable."
                ),
                controls.master_visual_override or mo.md(""),
                controls.master_apply if controls.master_apply is not None else mo.md(""),
                _feedback(state),
                mo.md("#### Save an immutable iteration"),
                controls.confirm_save,
                controls.save,
            ],
            gap=0.75,
        ).style(
            {
                "align-self": "flex-start",
                "box-sizing": "border-box",
                "max-height": "calc(100vh - 12rem)",
                "min-width": "0",
                "width": "100%",
                "max-width": "100%",
                "overflow-y": "auto",
                "padding-right": "0.5rem",
            }
        )
        preview_panel = _preview(state).style(
            {
                "align-self": "flex-start",
                "min-width": "0",
                "position": "sticky",
                "top": "1rem",
            }
        )
        body = mo.vstack(
            [
                mo.md(
                    f"**Selected canonical plot:** `{state.plot.identity.output_stem}` / "
                    f"`{state.plot.identity.plot_key}`"
                ),
                controls.recreation_selector,
                recreation_notice,
                mo.md("Drag to resize the Conditions editor and Live Preview:"),
                mo.hstack([
                    controls.history if controls.history is not None else mo.md(""),
                    controls.pane_split if controls.pane_split is not None else mo.md(""),
                ], widths=[1, 4], align="center", gap=0.5),
                _bounded_editor_panes(mo.hstack(
                    [
                        control_panel,
                        preview_panel,
                    ],
                    widths=(
                        [int(controls.pane_split.value), 100 - int(controls.pane_split.value)]
                        if controls.pane_split is not None and controls.pane_split.value is not None
                        else [3, 7]
                    ),
                    align="start",
                    wrap=False,
                    gap=1,
                )),
            ],
            gap=0.75,
        )
    return mo.vstack(
        [
            mo.md(
                "### Edit one plot\n"
                "Use this plot-local editor for a visual correction after normal "
                "pipeline output has been generated. Scientific transformations, "
                "normalization, aggregation, and data selection remain controlled "
                "by `master_config.yaml` and a pipeline rerun."
            ),
            mo.hstack([controls.reload, controls.plot_selector], widths=[1, 3], align="end", wrap=True, gap=0.75),
            mo.md(f"{state.plot_count} recipe-backed plot(s) available in this run."),
            body,
        ],
        gap=1,
    )
