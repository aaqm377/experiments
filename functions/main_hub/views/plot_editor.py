"""Stateless presentation for the native, plot-local Run Hub editor."""

from __future__ import annotations

import base64
from dataclasses import dataclass
from html import escape
from typing import Any

import marimo as mo

from functions.main_hub.plot_editor import master_visual_override_json
from functions.main_hub.views import plot_style_controls as style_controls
from functions.main_hub.views import plot_range_controls as range_controls


def preset_builder(field, values, selections, matched_count, apply):
    summary = "".join(f'<li><strong>{escape(label)}:</strong> {escape(", ".join(items))}</li>'
                      for label, items in selections.items())
    return mo.vstack([
        field, values,
        mo.Html(f'<div style="overflow-wrap:anywhere;min-width:0;"><ul>{summary}</ul></div>') if summary else mo.md("Choose a field, then one or more values."),
        mo.md(f"**{matched_count} conditions**, including controls."),
        apply,
        mo.md("Switch fields to add groups. Groups use OR and include controls. Apply once, then edit visibility freely."),
    ], gap=0.5)


def batch_appearance_panel(targets, actions, count, summary, flags, enabled, proposed, apply, feedback):
    rows = [mo.md("Styling selection is separate from plot visibility."), targets, actions,
            mo.md(f"**{count} conditions selected for styling**")]
    for name in ("color", "linestyle", "marker", "standard_error_color"):
        current = summary.get(name, {"count": 0, "value": "Not available"})
        display = current["value"]
        catalog = style_controls.LINE_CHOICES if name == "linestyle" else style_controls.MARKER_CHOICES if name == "marker" else {}
        display = next((label for label, value in catalog.items() if value == display), display)
        rows.extend([flags[name], mo.Html('<div style="font-size:.85em;overflow-wrap:anywhere;">'
            f'Current individual setting: <strong>{escape(str(display))}</strong> · {current["count"]} editable</div>')])
        rows.append(proposed[name])
    rows.extend([apply, feedback,
                 mo.md("Unchecked properties stay unchanged. Controls are styled only when selected. Global marker visibility still applies.")])
    return mo.vstack(rows, gap=0.5)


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
    legend_title: Any = None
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
    half_value_line_visible: Any = None
    line_width: Any = None
    section: Any = None
    condition_inspector: Any = None
    batch_appearance: Any = None
    changes: tuple = ()
    reset_section: Any = None
    reset_condition: Any = None
    changes_summary: Any = None


def condition_list_row(include: Any, condition: str, edit: Any, style: str | None,
                       *, separator: bool = True) -> Any:
    border = "1px solid #d1d5db" if separator else "none"
    swatch = style_controls.style_swatch(style) if style else ""
    return mo.Html(
        '<div class="plot-condition-list-row" style="display:flex;flex-wrap:wrap;'
        f'gap:.4rem;align-items:center;min-width:0;border-bottom:{border};padding:.35rem 0;">'
        f'<span style="flex:0 0 1.25rem;">{include.text}</span>{swatch}'
        '<span style="flex:1 1 10rem;min-width:0;overflow-wrap:anywhere;white-space:pre-wrap;">'
        f'{escape(condition)}</span><span>{edit.text}</span></div>')


def condition_inspector(selector: Any, style: Any, error_color: Any, error: str | None,
                        identity: str | None = None) -> Any:
    if identity is None and style is None:
        body = mo.callout("Select a condition to display before editing its appearance.", kind="info")
    elif style is None:
        body = mo.callout("This condition has shared artists. Use advanced series JSON for its appearance.", kind="info")
    else:
        body = mo.vstack([
            style.elements["color"],
            mo.hstack([style.elements["linestyle"], style.elements["marker"]], widths="equal", wrap=True),
        ], gap=0.6)
    return mo.vstack([
        mo.md("#### Individual condition appearance"), selector,
        mo.Html('<div style="white-space:pre-wrap;overflow-wrap:anywhere;min-width:0;">'
                f'<strong>{escape(identity or "")}</strong></div>'), body,
        error_color if error_color is not None else mo.md("**StdE:** No independently editable uncertainty.") if identity is not None else mo.md(""),
        mo.callout(error, kind="warn") if error else mo.md(""),
        mo.md("Main color edits override the palette for this condition. After Apply gradient, this field shows the original individual color while the plot uses the gradient; change it to set a new override. StdE color is independent. Line and marker choices apply to condition-owned data lines."),
    ], gap=0.5)


def _font(controls: PlotEditorControls, name: str) -> Any:
    return controls.font_sizes.elements[name] if controls.font_sizes is not None else mo.md("")


def _optional(widget: Any) -> Any:
    return widget if widget is not None else mo.md("")


def editor_sections(controls: PlotEditorControls, condition_section: Any, *, has_bars: bool = True) -> dict[str, Any]:
    """Group existing live controls without owning or rebuilding their state."""
    return {
        "Conditions": mo.vstack([
            mo.md("#### Conditions to display"),
            *([controls.bar_timepoint_slider, controls.bar_timepoint_input] if has_bars else []), condition_section,
        ], gap=0.65),
        "Appearance": mo.vstack([
            mo.md("#### Plot appearance"),
            mo.accordion({"Plot defaults: colors, lines, markers & standard error": mo.vstack([
                controls.gradient, controls.line_width, controls.standard_error_visible, _optional(controls.half_value_line_visible),
            ], gap=0.65)}, lazy=False),
            mo.accordion({"Batch appearance": controls.batch_appearance}, lazy=False)
            if controls.batch_appearance is not None else mo.md(""),
            _optional(controls.condition_inspector),
            _optional(controls.reset_condition),
            mo.md("Reset restores this condition's individual style and StdE color. The plot palette still applies."),
        ], gap=0.65),
        "Axes": mo.vstack([
            mo.md("#### X axis"), controls.xscale, controls.xlim, controls.xlabel,
            _font(controls, "x_label_fontsize"), _font(controls, "x_tick_fontsize"),
            controls.x_tick_rotation, *([controls.x_label_fields] if has_bars else []),
            mo.md("#### Y axis"), controls.yscale, controls.ylim, controls.ylabel,
            _font(controls, "y_label_fontsize"), _font(controls, "y_tick_fontsize"),
            controls.grid, controls.auto_fit_conditions,
            mo.md("Manual limits stay fixed. Choose Auto for an axis to rescale with the selected conditions."),
        ], gap=0.65),
        "Title & legend": mo.vstack([
            mo.md("#### Title"), controls.title, _font(controls, "title_fontsize"),
            mo.md("#### Legend"), controls.legend_visible, _optional(controls.legend_title), controls.legend_location,
            _optional(controls.legend_label_fields), _font(controls, "legend_fontsize"),
        ], gap=0.65),
        "Light schedule": mo.vstack([mo.md("#### Light schedule"), _optional(controls.light_interval)]),
        "Figure": mo.vstack([
            mo.md("#### Figure dimensions"), controls.figure_width, controls.figure_height,
            *([mo.md("#### Bar data labels"), _optional(controls.data_values),
               _font(controls, "data_value_fontsize")] if has_bars else []),
        ], gap=0.65),
        "Transfer & advanced": mo.vstack([
            mo.md("#### Master Visual Override"),
            mo.md("Paste one-line JSON from **Review visual overrides** and click **Apply visual options** to populate the controls. Applied options remain editable."),
            _optional(controls.master_visual_override), _optional(controls.master_apply),
            mo.accordion({"Advanced series-style JSON": controls.series_styles}, lazy=False),
        ], gap=0.65),
    }


def restorable_number(ui, **options):
    """A cleared numeric editor must remain cleared during Undo/Redo."""
    if options.get("value") is None:
        options.pop("start", None)
        options.pop("stop", None)
    return ui.ui.number(**options)


def changes_summary(changes):
    """Escaped, compact review against the loaded starting settings."""
    groups = []
    for section in dict.fromkeys(change.section for change in changes):
        entries = []
        for change in (item for item in changes if item.section == section):
            if change.details:
                for identity, name, before, after in change.details:
                    entries.append(f'<li><strong style="white-space:pre-wrap">{escape(identity)}</strong><br>'
                        f'{escape(name)}: {escape(before)} → {escape(after)}</li>')
            else:
                entries.append(f'<li><strong>{escape(change.label)}</strong><br>'
                    f'{escape(change.before)} → {escape(change.after)}</li>')
        groups.append(f'<div><strong>{escape(section)}</strong><ul>{"".join(entries)}</ul></div>')
    body = mo.Html('<div style="max-height:16rem;overflow:auto;min-width:0;overflow-wrap:anywhere;font-size:.9em;">'
        + ''.join(groups) + '</div>') if groups else mo.md("No changes from the loaded starting settings.")
    return mo.accordion({f"Changes from starting settings ({len(changes)})": mo.vstack([
        mo.md("Compared with the version opened in this editor. Pasted JSON is a draft until Apply."), body])}, lazy=False)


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
        "Unsaved visual changes. Save to create a new iteration.",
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
            condition_section = mo.callout(state.condition_filter_message, kind="info")
        elif controls.condition_table is None:
            condition_section = mo.md("")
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
                ],
                gap=0.5,
            )
        sections = editor_sections(controls, condition_section, has_bars=any(
            item.get("mark") == "bar" for item in state.plot.recipe.get("series", [])))
        active = controls.section.value if controls.section is not None else "Conditions"
        section_body = sections[active].style({
            "max-height": "55vh", "overflow-y": "auto", "min-width": "0",
            "max-width": "100%", "padding-right": "0.5rem",
        })
        control_panel = mo.vstack(
            [
                controls.section if controls.section is not None else mo.md("#### Visual controls"),
                mo.Html('<div style="font-size:.85em;overflow-wrap:anywhere;">Edited sections: '
                    + escape(", ".join(dict.fromkeys(item.section for item in controls.changes))) + '</div>')
                    if controls.changes else mo.md("No sections edited from starting settings."),
                _optional(controls.reset_section),
                mo.callout(
                    f"{state.input_warning} Fix the input to update the preview or save. "
                    "Any visible preview is the last valid version, not the invalid edits.",
                    kind="warn",
                ) if state.input_warning else mo.md(""),
                section_body,
                _feedback(state),
                _optional(controls.changes_summary),
                controls.confirm_save,
                controls.save,
            ],
            gap=0.75,
        ).style(
            {
                "align-self": "flex-start",
                "box-sizing": "border-box",
                "min-width": "0",
                "width": "100%",
                "max-width": "100%",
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
                mo.md("Resize the editor and Live Preview:"),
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
