"""Stateless integrated-setup renderers for the experiment main hub."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import marimo as mo


_FIELD_ORDER = (
    "condition",
    "reporter",
    "selection",
    "replicate",
    "parameter_1",
    "parameter_1_value",
    "parameter_1_units",
    "parameter_2",
    "parameter_2_value",
    "parameter_2_units",
    "control",
    "reference",
)


@dataclass(frozen=True)
class SetupIdentityState:
    mode: str
    proposal_error: str | None
    proposal: Any
    initialize_error: str | None
    initialize_message: str | None
    draft: Any


@dataclass(frozen=True)
class SetupStartControls:
    mode: Any
    run_date: Any
    family: Any
    clone_source: Any
    edit_source: Any
    plate_format: Any
    plate_count: Any
    default_plate_type: Any
    initialize: Any


@dataclass(frozen=True)
class SetupLayoutState:
    layout_error: str | None
    layout_message: str | None
    resize_error: str | None
    resize_message: str | None
    clipboard_feedback: Mapping[str, str] | None
    clipboard: Mapping[str, object] | None
    selected_targets: Sequence[tuple[int, str]]


@dataclass(frozen=True)
class SetupLayoutControls:
    condition_plan_editor: Any
    condition_plan_downloads: Any
    condition_plan_preview: Any
    plate_grid: Any
    plate_selector: Any
    plate_type: Any
    apply_plate_type: Any
    new_plate_type: Any
    add_plate: Any
    remove_plate: Any
    well_preset: Any
    check_all: Any
    uncheck_all: Any
    field_checks: Mapping[str, Any]
    field_inputs: Mapping[str, Any]
    apply_values: Any
    clear_values: Any
    condition_plan_save: Any = None
    condition_plan_reference: Any = None


@dataclass(frozen=True)
class SetupReviewState:
    edit_config_error: str | None
    edit_config_draft: Any
    preview_error: str | None
    workbook_preview: Any
    save_error: str | None
    save_result: Any


@dataclass(frozen=True)
class SetupReviewControls:
    edit_config_editor: Any
    preview: Any
    save_confirm: Any
    overwrite_name: Any
    save: Any



def _message_notice(
    error: str | None,
    message: str | None,
) -> Any:
    if error:
        return mo.callout(error, kind="danger")
    if message:
        return mo.callout(message, kind="success")
    return mo.md("")


def _proposal_notice(state: SetupIdentityState) -> Any:
    if state.mode == "edit":
        return mo.callout(
            (
                "This mode edits the selected run in place. Raw data, results, "
                "plots, reports, and analysis artifacts are preserved."
            ),
            kind="warn",
        )
    if state.proposal_error:
        return mo.callout(state.proposal_error, kind="warn")
    if state.proposal is None:
        return mo.md("")
    source_note = (
        f" Cloning `{state.proposal.source_path.name}`."
        if state.proposal.source_path is not None
        else ""
    )
    return mo.callout(
        (
            f"Next run: **{state.proposal.experiment_name}** "
            f"(replicate {state.proposal.replicate}).{source_note}"
        ),
        kind="info",
    )


def _source_control(
    state: SetupIdentityState,
    controls: SetupStartControls,
) -> Any:
    if state.mode == "clone":
        return controls.clone_source
    if state.mode == "edit":
        return controls.edit_source
    return mo.md("")


def _run_identity_controls(
    state: SetupIdentityState,
    controls: SetupStartControls,
) -> Any:
    if state.mode == "edit":
        return mo.md("")
    return mo.hstack(
        [controls.run_date, controls.family],
        widths="equal",
        align="end",
        wrap=True,
        gap=1,
    )


def _new_plate_controls(
    state: SetupIdentityState,
    controls: SetupStartControls,
) -> Any:
    if state.mode == "new":
        return mo.hstack(
            [
                controls.plate_format,
                controls.plate_count,
                controls.default_plate_type,
            ],
            widths="equal",
            align="end",
            wrap=True,
            gap=1,
        )
    if state.mode == "edit":
        return mo.callout(
            "Plate format, plate types, well assignments, and configuration "
            "will be loaded from the selected run and edited in place.",
            kind="warn",
        )
    return mo.callout(
        "Plate format, plate types, and well assignments will be copied "
        "from the selected run and can be edited before saving.",
        kind="info",
    )


def _draft_summary(state: SetupIdentityState) -> Any:
    if state.draft is None:
        return mo.callout(
            "Choose a starting point and create a draft to unlock the plate editor.",
            kind="warn",
        )
    return mo.hstack(
        [
            mo.stat(state.draft.experiment_name, label="Draft run"),
            mo.stat(
                f"{state.draft.plate_format}-well",
                label="Plate format",
            ),
            mo.stat(
                str(state.draft.num_plates),
                label="Plates",
                caption={
                    "clone": "Cloned layout",
                    "edit": "Editing in place",
                }.get(state.draft.mode, "New layout"),
            ),
        ],
        widths="equal",
        wrap=True,
        gap=1,
    )


def _clipboard_notice(state: SetupLayoutState) -> Any:
    if state.clipboard_feedback is not None:
        return mo.callout(
            state.clipboard_feedback["message"],
            kind=state.clipboard_feedback["kind"],
        )
    if state.clipboard is None:
        return mo.md("")
    clipboard_count = (
        len(state.clipboard["cells"])
        if state.clipboard["mode"] == "block"
        else 1
    )
    return mo.callout(
        (
            f"Clipboard ready: **{state.clipboard['mode']}** copy with "
            f"{clipboard_count} well(s)."
        ),
        kind="info",
    )


def _field_control(
    field: str,
    controls: SetupLayoutControls,
) -> Any:
    return mo.hstack(
        [
            controls.field_checks[field],
            controls.field_inputs[field],
        ],
        widths=[0, 1],
        align="end",
        gap=0.25,
    )


def _plate_and_fields(
    state: SetupLayoutState,
    controls: SetupLayoutControls,
) -> Any:
    selected_well_label = (
        ", ".join(well for _, well in state.selected_targets)
        if state.selected_targets
        else "None"
    )
    plate_surface = mo.vstack(
        [
            controls.plate_grid,
            mo.callout(
                f"Selected wells: **{selected_well_label}**",
                kind="info",
            ),
        ],
        gap=0.75,
    ).style(
        {
            "min-width": "0",
            "max-width": "100%",
            "overflow": "hidden",
        }
    )
    field_editor = mo.vstack(
        [
            controls.well_preset,
            mo.hstack(
                [controls.check_all, controls.uncheck_all],
                widths="equal",
                gap=0.5,
            ),
            *[
                _field_control(field, controls)
                for field in _FIELD_ORDER
            ],
            mo.vstack(
                [controls.apply_values, controls.clear_values],
                gap=0.75,
            ),
            _message_notice(state.layout_error, state.layout_message),
            _clipboard_notice(state),
        ],
        gap=0.5,
    ).style(
        {
            "min-width": "0",
            "max-width": "100%",
            "width": "100%",
        }
    )
    return mo.Html(
        (
            '<div style="display:grid;'
            'grid-template-columns:minmax(0,1fr) '
            'clamp(18rem,34vw,24rem);'
            'gap:1rem;max-width:100%;width:100%;min-width:0;">'
            '<div style="min-width:0;max-width:100%;overflow:hidden;">'
            f"{plate_surface.text}"
            "</div>"
            '<div style="min-width:0;max-width:100%;overflow:hidden;">'
            f"{field_editor.text}"
            "</div>"
            "</div>"
        )
    )


def _layout_editor(
    state: SetupLayoutState,
    controls: SetupLayoutControls,
    section: str | None = None,
) -> Any:
    items = [
            mo.md(
                "### Experimental condition plan (optional)\n"
                "Use this table to plan conditions before assigning wells."
            ),
            mo.callout(
                "Planning only: this table is saved in the experiment note "
                "and can be exported, but it never populates or replaces the "
                "Plate layout, `plate_setup.xlsx`, or downstream plate table.",
                kind="info",
            ),
            controls.condition_plan_editor,
            controls.condition_plan_save if controls.condition_plan_save is not None else mo.md(""),
            controls.condition_plan_downloads,
            mo.accordion(
                {"Markdown preview": controls.condition_plan_preview},
                lazy=False,
            ),
            mo.vstack([mo.md("### Plate layout"), mo.accordion({
                "How to select and copy wells": mo.md(
                    "Click a well or drag across a rectangle to select wells. "
                    "Hold Control or Command to add a region. Use **Control/Command+C** "
                    "and **Control/Command+V** while the plate is focused to copy and paste. "
                    "Selecting one well loads its values in the editor.")}, lazy=False)], gap=0.5),
            mo.hstack(
                [
                    controls.plate_selector,
                    controls.plate_type,
                    controls.apply_plate_type,
                ],
                widths=[1, 1, 1],
                align="end",
                wrap=True,
                gap=1,
            ),
            mo.accordion({"Manage plates": mo.vstack([
                mo.hstack([controls.new_plate_type, controls.add_plate, controls.remove_plate],
                    widths=[1, 1, 1], align="end", wrap=True, gap=1),
                mo.md("Adding creates a blank plate. Removing deletes the selected plate's "
                    "unsaved layout and renumbers later plates."),
            ], gap=0.5)}, lazy=False),
            _message_notice(state.resize_error, state.resize_message),
            _plate_and_fields(state, controls),
        ]
    if section == "Conditions":
        return mo.vstack(items[:6], gap=1)
    if section == "Plate layout":
        return mo.vstack([controls.condition_plan_reference if controls.condition_plan_reference is not None else mo.md(""), *items[6:]], gap=1)
    return mo.vstack(items, gap=1)


def _edit_config_section(
    identity: SetupIdentityState,
    review: SetupReviewState,
    controls: SetupReviewControls,
) -> Any:
    if identity.draft is None or identity.draft.mode != "edit":
        return mo.md("")
    if review.edit_config_error:
        config_notice = mo.callout(
            review.edit_config_error,
            kind="danger",
        )
    elif review.edit_config_draft is None:
        config_notice = mo.callout(
            "Load the run's configuration to edit it.",
            kind="warn",
        )
    elif review.edit_config_draft.valid:
        config_notice = mo.callout(
            "The edited configuration is valid for this run.",
            kind="success",
        )
    else:
        config_notice = mo.vstack(
            [
                mo.callout(
                    "Resolve these configuration issues before saving.",
                    kind="danger",
                ),
                mo.ui.table(
                    [
                        {
                            "Path": issue.path,
                            "Message": issue.message,
                        }
                        for issue in review.edit_config_draft.issues
                    ],
                    selection=None,
                    pagination=False,
                    show_download=False,
                    show_search=False,
                ),
            ],
            gap=0.75,
        )
    return mo.vstack(
        [
            mo.md(
                "### Run configuration\n"
                "This is the run's current `master_config.yaml`. It is "
                "validated before the in-place save is allowed."
            ),
            controls.edit_config_editor,
            config_notice,
        ],
        gap=0.75,
    )


def preview_cell_style(
    sheet: Any,
    row_id: object,
    column_name: str,
) -> dict[str, str]:
    """Return the workbook-derived color style for one preview table cell."""
    try:
        color = sheet.fills[int(row_id)].get(column_name)
    except (IndexError, KeyError, TypeError, ValueError):
        color = None
    return (
        {"backgroundColor": color, "color": "#111827"}
        if color
        else {}
    )


def _sheet_cell_style(sheet: Any):
    def style(row_id: object, column_name: str, _value: object):
        return preview_cell_style(sheet, row_id, column_name)

    return style


def _preview_content(state: SetupReviewState) -> Any:
    if state.preview_error:
        return mo.callout(state.preview_error, kind="danger")
    if state.workbook_preview is None:
        return mo.callout(
            "Generate a preview after the plate layout is ready. Saving is "
            "blocked until the current draft has been previewed.",
            kind="info",
        )
    sheet_tables = {
        sheet.name: mo.ui.table(
            list(sheet.rows),
            selection=None,
            pagination=False,
            show_column_summaries=False,
            show_data_types=False,
            show_download=False,
            show_search=False,
            wrapped_columns=[
                key
                for key in sheet.rows[0]
                if key != "Row"
            ],
            freeze_columns_left=["Row"],
            style_cell=_sheet_cell_style(sheet),
            label=f"{sheet.name} worksheet preview",
        )
        for sheet in state.workbook_preview.sheets
    }
    return mo.vstack(
        [
            mo.callout(
                (
                    "Preview generated from the current draft as "
                    f"`{state.workbook_preview.workbook_path.name}`. "
                    "The table colors are read directly from the generated "
                    "workbook's Selection fills."
                ),
                kind="success",
            ),
            mo.accordion(sheet_tables, lazy=False),
        ],
        gap=1,
    )


def _save_notice(state: SetupReviewState) -> Any:
    if state.save_error:
        return mo.callout(state.save_error, kind="danger")
    if state.save_result is None:
        return mo.md("")
    if getattr(state.save_result, "unchanged", False):
        return mo.callout("Setup is unchanged. No files were replaced or backed up.", kind="success")
    clone_note = (
        f" Layout and configuration cloned from "
        f"`{state.save_result.cloned_from.name}`."
        if state.save_result.cloned_from is not None
        else ""
    )
    if state.save_result.overwritten:
        return mo.callout(
            (
                f"Updated `{state.save_result.run_path.name}` in place. "
                "Raw data and existing outputs were preserved. The previous "
                "setup files are available in "
                f"`{state.save_result.backup_path.relative_to(state.save_result.run_path)}`."
            ),
            kind="success",
        )
    return mo.callout(
        (
            f"Created `{state.save_result.run_path.name}` with "
            "`template.xlsx`, `plate_setup.xlsx`, `master_config.yaml`, "
            f"and `gen_template_info.yaml`.{clone_note} Refresh the "
            "experiment list to select it for processing."
        ),
        kind="success",
    )


def render_integrated_setup(
    identity: SetupIdentityState,
    start_controls: SetupStartControls,
    layout: SetupLayoutState,
    layout_controls: SetupLayoutControls,
    review: SetupReviewState,
    review_controls: SetupReviewControls,
    *,
    configuration_panel: Any = None,
    rename_panel: Any = None,
    section: Any = None,
    configuration_state: Any = None,
    confirmed: bool = False,
    overwrite_name: str = "",
) -> Any:
    """Render the integrated setup workflow from explicit state and controls."""
    items = [
            mo.md(
                "## Integrated experiment setup\n"
                "Start a family from scratch, inherit a previous layout, or "
                "edit a current run in place. New replicates are selected "
                "across all matching runs, regardless of run date."
            ),
            start_controls.mode,
            _run_identity_controls(identity, start_controls),
            _source_control(identity, start_controls),
            _new_plate_controls(identity, start_controls),
            _proposal_notice(identity),
            start_controls.initialize,
            _message_notice(
                identity.initialize_error,
                identity.initialize_message,
            ),
            _draft_summary(identity),
            rename_panel if rename_panel is not None else mo.md(""),
            _layout_editor(layout, layout_controls),
            _edit_config_section(identity, review, review_controls),
            mo.md("### Workbook preview"),
            review_controls.preview,
            _preview_content(review),
            configuration_panel if configuration_panel is not None else mo.md(""),
            mo.md("### Save experiment setup"),
            review_controls.save_confirm,
            (
                review_controls.overwrite_name
                if identity.draft is not None
                and identity.draft.mode == "edit"
                else mo.md("")
            ),
            review_controls.save,
            _save_notice(review),
        ]
    if section is None:
        return mo.vstack(items, gap=1)
    current = section.value
    if isinstance(current, Mapping):
        current = current["value"]
    draft = identity.draft
    preview = review.workbook_preview
    checks = [("Setup draft", draft is not None),
              ("Current workbook preview", bool(draft and preview and
                   getattr(preview, "draft_fingerprint", None) == getattr(draft, "fingerprint", None))),
              ("Preview reviewed", confirmed)]
    if draft and draft.mode == "new":
        checks.append(("Configuration valid", bool(configuration_state and configuration_state.draft
            and configuration_state.draft.valid and not configuration_state.draft_error and not configuration_state.preview_error)))
    if draft and draft.mode == "edit":
        checks.extend([("Configuration valid", bool(review.edit_config_draft and review.edit_config_draft.valid and not review.edit_config_error)),
                       ("Run name confirmed", overwrite_name.strip() == draft.experiment_name)])
    checklist = mo.vstack([mo.md("### Before saving"), *[mo.md(f"{'✓' if ready else '○'} {label}")
        for label, ready in checks], mo.md("Save rechecks these requirements against the current draft.")], gap=0.25)
    stages = {
        "Start": items[1:10],
        "Conditions": [_layout_editor(layout, layout_controls, "Conditions")],
        "Plate layout": [_layout_editor(layout, layout_controls, "Plate layout")],
        "Configuration": [items[11], items[15]],
        "Review & save": [checklist] + items[12:15] + items[16:],
    }
    status = ("Draft ready" if identity.draft else "Create a draft to continue")
    preview_status = "Current preview ready" if checks[1][1] else "Current preview needed before saving"
    problems = []
    if identity.initialize_error:
        problems.append("Start: " + identity.initialize_error)
    if layout.layout_error or layout.resize_error:
        problems.append("Plate layout: " + (layout.layout_error or layout.resize_error))
    if review.edit_config_error:
        problems.append("Configuration: " + review.edit_config_error)
    if review.preview_error or review.save_error:
        problems.append("Review & save: " + (review.preview_error or review.save_error))
    navigation = mo.vstack([section], gap=0).style({"position": "sticky", "top": "1rem",
        "max-height": "calc(100vh - 2rem)", "overflow-y": "auto", "min-width": "0"})
    content = mo.vstack([mo.md(f"**Setup:** {status} · **Review:** {preview_status}"),
        mo.callout("\n\n".join(problems), kind="warn") if problems else mo.md(""), *stages[current]], gap=1).style({"min-width": "0"})
    return mo.vstack([items[0], mo.hstack([navigation, content], widths=[1, 4], align="stretch", gap=1)], gap=1)


def render_legacy_setup(
    *,
    setup_button: Any,
    setup_error: str | None,
    setup_launch: Any,
    setup_name: Any,
    setup_plate_format: Any,
) -> Any:
    """Render the collapsible legacy desktop setup launcher."""
    feedback = (
        mo.callout(setup_error, kind="danger")
        if setup_error
        else (
            mo.callout(
                (
                    f"Designer launched as process `{setup_launch.pid}`. "
                    "After generating the run folder, use "
                    "**Refresh experiment list**."
                ),
                kind="success",
            )
            if setup_launch
            else mo.md("")
        )
    )
    return mo.accordion(
        {
            "Legacy desktop plate-layout designer": mo.vstack(
                [
                    mo.md(
                        "Use the original `gen_template.py` desktop interface "
                        "when you need its clipboard workflow or want to "
                        "compare behavior."
                    ),
                    mo.hstack(
                        [setup_name, setup_plate_format],
                        widths=[2, 1],
                        align="end",
                        wrap=True,
                        gap=1,
                    ),
                    setup_button,
                    feedback,
                ],
                gap=1,
            )
        },
        lazy=True,
    )
