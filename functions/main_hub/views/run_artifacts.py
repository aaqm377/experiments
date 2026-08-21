"""Native Run Hub rendering for persisted summary, artifacts, and tables."""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
import re
from typing import Any

import marimo as mo


@dataclass(frozen=True)
class RunArtifactsControls:
    artifact_selector: Any
    dataset_selector: Any
    open_artifact: Any
    open_dataset: Any
    open_plate_setup: Any
    plot_download: Any
    plot_prepare: Any
    plot_selector: Any


@dataclass(frozen=True)
class PlotGalleryControls:
    build_previews: Any
    reload: Any
    search: Any
    plot_set: Any
    condition_scope: Any
    plot_type: Any
    data_display: Any
    axis_scale: Any
    normalization_basis: Any


def _table(rows, *, label: str, page_size: int = 12) -> Any:
    return mo.ui.table(
        list(rows),
        selection=None,
        pagination=True,
        page_size=page_size,
        show_column_summaries=False,
        show_data_types=False,
        show_download=False,
        show_search=True,
        label=label,
    )


def _settings_rows(table: dict[str, object]) -> list[dict[str, object]]:
    headers = [str(value) for value in table.get("headers", [])]
    rows = []
    for value in table.get("rows", []):
        if not isinstance(value, dict):
            continue
        levels = list(value.get("levels", []))
        rows.append(
            {
                **{
                    header: levels[index] if index < len(levels) else ""
                    for index, header in enumerate(headers)
                },
                "Value": value.get("value", ""),
                "Type": value.get("type", ""),
                "Path": value.get("path", ""),
            }
        )
    return rows


def _plate_panel(state) -> Any:
    plate_setup = state.plate_setup
    if not plate_setup or not plate_setup.get("sheets"):
        return mo.callout("No plate_setup.xlsx was found for this run.", kind="info")

    def _text(value: object) -> str:
        return escape(str(value or "")).replace("\n", "<br>")

    def _sheet_panel(sheet: dict[str, object]) -> Any:
        headers = [str(value) for value in sheet.get("column_headers", [])]
        header_cells = "".join(
            (
                '<th scope="col" style="min-width:3rem;padding:.5rem;'
                'border-right:1px solid #d9dee7;border-bottom:1px solid #d9dee7;'
                'text-align:center;background:#f7f9fc;">'
                f"{_text(header)}</th>"
            )
            for header in headers
        )
        body_rows = []
        for row in sheet.get("rows", []):
            if not isinstance(row, dict):
                continue
            cells_markup = []
            for cell in row.get("cells", []):
                if not isinstance(cell, dict):
                    continue
                fill_color = cell.get("fill_color")
                color = cell.get("text_color") or "#182124"
                color_style = (
                    f"background-color:{escape(str(fill_color))};color:{escape(str(color))};"
                    if fill_color
                    else "background-color:#ffffff;color:#182124;"
                )
                well = _text(cell.get("well", ""))
                value = _text(cell.get("value", ""))
                cells_markup.append(
                    '<td aria-label="'
                    f"{well}{(': ' + value) if value else ': empty'}"
                    '" style="width:180px;min-width:180px;height:110px;padding:.55rem .65rem;'
                    'vertical-align:top;white-space:normal;overflow-wrap:anywhere;'
                    'border-right:1px solid #d9dee7;border-bottom:1px solid #d9dee7;'
                    f'{color_style}">'
                    '<span style="display:block;margin-bottom:.3rem;font-family:monospace;'
                    'font-size:.7rem;font-weight:700;opacity:.78;">'
                    f"{well}</span>"
                    + (
                        '<span style="display:block;white-space:pre-line;">'
                        f"{value}</span>"
                        if value
                        else ""
                    )
                    + "</td>"
                )
            body_rows.append(
                '<tr><th scope="row" style="position:sticky;left:0;z-index:2;'
                'min-width:44px;padding:.5rem;text-align:center;background:#f7f9fc;'
                'border-right:1px solid #d9dee7;border-bottom:1px solid #d9dee7;">'
                f"{_text(row.get('label', ''))}</th>{''.join(cells_markup)}</tr>"
            )
        title = _text(sheet.get("title", sheet.get("name", "Plate")))
        name = _text(sheet.get("name", ""))
        return mo.Html(
            '<article style="overflow:hidden;border:1px solid #d9dee7;border-radius:.65rem;'
            'background:#fff;box-shadow:0 1px 2px rgb(0 0 0 / 5%);">'
            '<div style="display:flex;justify-content:space-between;gap:1rem;align-items:baseline;'
            'padding:.8rem 1rem;border-bottom:1px solid #d9dee7;">'
            f'<strong>{title}</strong><span style="color:#687385;font-size:.82rem;">Worksheet: {name}</span>'
            '</div><div style="max-width:100%;overflow:auto;">'
            '<table style="width:max-content;min-width:100%;border-collapse:separate;border-spacing:0;font-size:.8rem;">'
            '<thead><tr><th scope="col" aria-label="Plate row" style="position:sticky;left:0;z-index:3;'
            'min-width:44px;background:#f7f9fc;border-right:1px solid #d9dee7;border-bottom:1px solid #d9dee7;"></th>'
            f"{header_cells}</tr></thead><tbody>{''.join(body_rows)}</tbody></table></div></article>"
        )

    panels = []
    for sheet in plate_setup["sheets"]:
        if isinstance(sheet, dict):
            panels.append(_sheet_panel(sheet))
    return mo.vstack(panels, gap=0.5)


def render_plot_gallery(
    previews,
    *,
    controls: PlotGalleryControls,
    download_buttons: dict[str, Any],
    feedback: Any,
    total_count: int,
) -> Any:
    """Render a responsive browse-first gallery without bulk SVG export."""
    def _image(preview: Any) -> Any:
        if not preview.available:
            return mo.callout(
                "No thumbnail is cached yet. Build gallery previews to render a small JPEG from this plot's PDF page; no SVG is created.",
                kind="info",
            )
        thumbnail = mo.image(
            preview.path,
            width="100%",
            rounded=True,
            alt=preview.plot.label,
            style={"cursor": "zoom-in"},
        )
        source_match = re.search(r"src=['\"]([^'\"]+)", thumbnail.text)
        if source_match is None:
            return thumbnail
        source = escape(source_match.group(1), quote=True)
        return mo.Html(
            '<a href="'
            f'{source}" target="_blank" rel="noopener" '
            'title="Open this plot in a separate tab" '
            'style="display:block;">'
            f"{thumbnail.text}</a>"
        )
    if not previews:
        return mo.vstack(
            [
                mo.md(f"**0 of {total_count} plots shown.**"),
                controls.search,
                mo.hstack(
                    [controls.plot_set, controls.condition_scope, controls.plot_type],
                    widths="equal",
                    wrap=True,
                    gap=0.75,
                ),
                mo.hstack(
                    [
                        controls.data_display,
                        controls.axis_scale,
                        controls.normalization_basis,
                    ],
                    widths="equal",
                    wrap=True,
                    gap=0.75,
                ),
                mo.hstack(
                    [controls.build_previews, controls.reload],
                    widths=[3, 2],
                    wrap=True,
                    gap=0.75,
                ),
                feedback,
                mo.callout("No plots match the current gallery filters.", kind="info"),
            ],
            gap=0.75,
        )
    cards = []
    for preview in previews:
        plot = preview.plot
        image = _image(preview)
        source = (
            "Canonical SVG"
            if preview.kind == "svg"
            else "Cached PDF-page preview"
            if preview.kind == "image"
            else "Preview not prepared"
        )
        cards.append(
            mo.vstack(
                [
                    mo.md(f"#### {plot.label}\n{source}"),
                    image,
                    download_buttons[plot.id],
                ],
                gap=0.5,
            )
        )
    rows = [
        mo.hstack(cards[index : index + 3], widths="equal", align="start", gap=1)
        for index in range(0, len(cards), 3)
    ]
    return mo.vstack(
        [
            mo.md(
                f"**{len(previews)} of {total_count} plot{'s' if total_count != 1 else ''} shown.** "
                "Downloading a card creates only that SVG if it is not already saved."
            ),
            controls.search,
            mo.hstack(
                [controls.plot_set, controls.condition_scope, controls.plot_type],
                widths="equal",
                wrap=True,
                gap=0.75,
            ),
            mo.hstack(
                [
                    controls.data_display,
                    controls.axis_scale,
                    controls.normalization_basis,
                ],
                widths="equal",
                wrap=True,
                gap=0.75,
            ),
            mo.hstack(
                [controls.build_previews, controls.reload],
                widths=[3, 2],
                wrap=True,
                gap=0.75,
            ),
            feedback,
            *rows,
        ],
        gap=1,
    )


def render_run_artifacts(
    *,
    state,
    controls: RunArtifactsControls,
    selected_dataset,
    selected_plot,
    plot_preview: Any,
    plot_gallery: Any,
    feedback: Any,
) -> Any:
    """Render all former report sections as native Marimo components."""
    if state is None:
        return mo.callout("Select a run to inspect its persisted artifacts.", kind="info")
    pipeline_rows = [
        {"Stage": "Import", "Configured module": state.pipeline.get("data_import") or "Not recorded"},
        {"Stage": "Transform", "Configured module": state.pipeline.get("transform") or "Not recorded"},
        {"Stage": "Analysis", "Configured module": ", ".join(state.pipeline.get("analysis") or []) or "Not configured"},
        {"Stage": "Plotting", "Configured module": state.pipeline.get("plotting") or "Not recorded"},
    ]
    dataset_panel = (
        mo.vstack(
            [
                controls.dataset_selector,
                _table(selected_dataset.rows, label=selected_dataset.label, page_size=25),
                controls.open_dataset,
            ],
            gap=0.5,
        )
        if selected_dataset is not None
        else mo.callout("No persisted workbook sheets were found.", kind="info")
    )
    plot_inspector = mo.vstack(
        [
            mo.md("#### Inspect one plot at full size"),
            controls.plot_selector,
            mo.hstack([controls.plot_prepare, controls.plot_download], wrap=True, gap=0.5),
            plot_preview,
        ],
        gap=0.5,
    )
    warnings = (
        mo.callout("\n".join(f"- {warning}" for warning in state.warnings), kind="warn")
        if state.warnings
        else mo.md("")
    )
    return mo.vstack(
        [
            mo.md(f"### {state.run.name}\nNative view of persisted run artifacts. Portable HTML remains an optional export."),
            feedback,
            _table(state.summary_rows, label="Run summary", page_size=8),
            _table(pipeline_rows, label="Configured pipeline", page_size=8),
            warnings,
            mo.accordion(
                {
                    "Canonical plots": mo.vstack(
                        [
                            plot_gallery,
                            mo.accordion({"Selected plot inspector": plot_inspector}, lazy=True),
                        ],
                        gap=1,
                    )
                },
                lazy=False,
            ),
            mo.accordion(
                {"Plate setup": mo.vstack([controls.open_plate_setup, _plate_panel(state)], gap=0.5)},
                lazy=False,
            ),
            mo.accordion({"Raw, finalized, and analysis tables": dataset_panel}, lazy=False),
            mo.accordion(
                {"Master configuration": _table(_settings_rows(state.config_table), label="Master configuration", page_size=20)},
                lazy=False,
            ),
            mo.accordion(
                {"Run manifest": _table(_settings_rows(state.manifest_table), label="Run manifest", page_size=20)},
                lazy=False,
            ),
            mo.accordion(
                {
                    "Run files": mo.vstack(
                        [
                            _table([artifact.table_row for artifact in state.artifacts], label="Visible run artifacts", page_size=20)
                            if state.artifacts else mo.callout("No visible run artifacts were found.", kind="info"),
                            controls.artifact_selector,
                            controls.open_artifact,
                        ],
                        gap=0.5,
                    )
                },
                lazy=False,
            ),
        ],
        gap=1,
    )
