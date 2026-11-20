"""Stateless Master Configuration presentation for the experiment main hub."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import marimo as mo

from ..config_builder import DEFAULT_SETUP_MODULE_TYPES, modules_for_step


@dataclass(frozen=True)
class ConfigBuilderState:
    draft: Any
    draft_error: str | None
    preview_error: str | None
    selected_rows: Sequence[Mapping[str, object]]
    write_error: str | None
    write_result: Any
    pending_setup: bool = False


@dataclass(frozen=True)
class ConfigBuilderControls:
    analysis_selector: Any
    import_selector: Any
    plotting_selector: Any
    preview_editor: Any
    transform_selector: Any
    write_button: Any
    write_confirm: Any


@dataclass(frozen=True)
class ConfigSelectionWidgets:
    analysis_selector: Any
    import_selector: Any
    plotting_selector: Any
    transform_selector: Any
    write_button: Any
    write_confirm: Any


def _module_options(config_modules: Sequence[Any], step: str) -> dict[str, str]:
    return {
        f"{option.file}.py → {option.module_type}": option.key
        for option in modules_for_step(config_modules, step)
    }


def _default_module_label(
    options: Mapping[str, str],
    preferred_module: str,
) -> str | None:
    return next(
        (
            label
            for label, key in options.items()
            if key.endswith(f":{preferred_module}")
        ),
        next(iter(options), None),
    )


def build_config_selection_widgets(
    config_modules: Sequence[Any],
) -> ConfigSelectionWidgets:
    """Build canonical stage selectors and guarded write controls."""
    import_options = _module_options(config_modules, "data_import")
    transform_options = _module_options(config_modules, "df_transform")
    analysis_options = _module_options(config_modules, "data_analysis")
    plotting_options = _module_options(config_modules, "plotting")
    return ConfigSelectionWidgets(
        import_selector=mo.ui.dropdown(
            options=import_options,
            value=_default_module_label(
                import_options,
                DEFAULT_SETUP_MODULE_TYPES["data_import"],
            ),
            allow_select_none=False,
            searchable=True,
            label="1 · Data import",
            full_width=True,
        ),
        transform_selector=mo.ui.dropdown(
            options=transform_options,
            value=_default_module_label(
                transform_options,
                DEFAULT_SETUP_MODULE_TYPES["df_transform"],
            ),
            allow_select_none=False,
            searchable=True,
            label="2 · Dataframe transform",
            full_width=True,
        ),
        analysis_selector=mo.ui.multiselect(
            options=analysis_options,
            value=[],
            label="3 · Data analysis · optional, executes in selection order",
            full_width=True,
        ),
        plotting_selector=mo.ui.dropdown(
            options=plotting_options,
            value=_default_module_label(
                plotting_options,
                DEFAULT_SETUP_MODULE_TYPES["plotting"],
            ),
            allow_select_none=False,
            searchable=True,
            label="4 · Plotting",
            full_width=True,
        ),
        write_confirm=mo.ui.checkbox(
            label=(
                "Replace this run's master_config.yaml with the validated "
                "preview. Keep the previous file as "
                "master_config.before-main-hub.yaml."
            )
        ),
        write_button=mo.ui.run_button(
            label="Write master_config.yaml",
            kind="success",
            full_width=True,
        ),
    )


def _validation_notice(state: ConfigBuilderState) -> Any:
    if state.preview_error:
        return mo.callout(state.preview_error, kind="danger")
    if state.draft_error:
        return mo.callout(state.draft_error, kind="danger")
    if state.draft is None:
        return mo.callout(
            "Select an experiment to build its configuration.",
            kind="warn",
        )
    if state.draft.valid:
        return mo.callout(
            "The edited draft satisfies the current master_main.py module and "
            "key contract.",
            kind="success",
        )
    return mo.vstack(
        [
            mo.callout(
                "Resolve the configuration errors before writing.",
                kind="danger",
            ),
            mo.ui.table(
                [
                    {
                        "Severity": issue.severity,
                        "Path": issue.path,
                        "Message": issue.message,
                    }
                    for issue in state.draft.issues
                ],
                selection=None,
                pagination=False,
                show_column_summaries=False,
                show_data_types=False,
                show_download=False,
                label="Configuration validation",
            ),
        ],
        gap=0.75,
    )


def _write_feedback(state: ConfigBuilderState) -> Any:
    if state.write_error:
        return mo.callout(state.write_error, kind="danger")
    if state.write_result is None:
        return mo.md("")
    if state.write_result.changed:
        backup_note = (
            f" Previous config saved as `{state.write_result.backup_path.name}`."
            if state.write_result.backup_path is not None
            else ""
        )
        return mo.callout(
            f"Wrote `{state.write_result.config_path.name}`.{backup_note}",
            kind="success",
        )
    return mo.callout(
        "`master_config.yaml` already matches this edited draft.",
        kind="info",
    )


def _selection_table(state: ConfigBuilderState) -> Any:
    if not state.selected_rows:
        return mo.md("")
    return mo.ui.table(
        list(state.selected_rows),
        selection=None,
        pagination=False,
        show_column_summaries=False,
        show_data_types=False,
        show_download=False,
        label="Selected configuration modules",
    )


def render_config_builder(
    state: ConfigBuilderState,
    controls: ConfigBuilderControls,
) -> Any:
    """Render Master Configuration selection, editing, and write feedback."""
    return mo.vstack(
        [
            mo.md(
                "### Build `master_config.yaml`\n"
                "Choose canonical step modules for the setup draft or selected experiment. Analysis "
                "is optional and may contain multiple modules; an empty selection "
                "writes `enabled: false`. Choose modules first, then edit their "
                "parameters in YAML. Changing a module selection regenerates the "
                "draft. The starting draft inherits the run's generated plate format "
                "and preserves its reporting settings."
            ),
            mo.hstack(
                [controls.import_selector, controls.transform_selector],
                widths="equal",
                align="end",
                wrap=True,
                gap=1,
            ),
            controls.analysis_selector,
            controls.plotting_selector,
            mo.accordion({"Selected module details": _selection_table(state)}, lazy=False)
                if state.selected_rows else mo.md(""),
            mo.accordion({"Edit generated YAML": controls.preview_editor}, lazy=False),
            _validation_notice(state),
            (mo.callout(
                "This YAML belongs to the unsaved setup draft. Review it, then "
                "open Review & save to save the full run together.",
                kind="info",
            ) if state.pending_setup else controls.write_confirm),
            mo.md("") if state.pending_setup else controls.write_button,
            mo.md("") if state.pending_setup else _write_feedback(state),
        ],
        gap=1,
    )
