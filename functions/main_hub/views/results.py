"""Stateless results-workspace renderers for the experiment main hub."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import marimo as mo

from .common import render_command_feedback


@dataclass(frozen=True)
class RunListState:
    open_error: str | None
    open_message: str | None
    rows: Sequence[Mapping[str, object]]


@dataclass(frozen=True)
class RunHubState:
    error: str | None
    report: Any
    svg_error: str | None


@dataclass(frozen=True)
class RunHubControls:
    svg_selector: Any
    svg_download: Any


@dataclass(frozen=True)
class PlotRerunState:
    config_draft: Any
    config_draft_error: str | None
    params_error: str | None
    rerun_error: str | None
    rerun_job: Any
    rerun_plan: Any


@dataclass(frozen=True)
class PlotRerunControls:
    confirm: Any
    editor: Any
    notify_long_jobs: Any
    queue: Any
    reload: Any


@dataclass(frozen=True)
class PlotCompareState:
    comparison_view: Any
    restore_error: str | None
    restore_job: Any
    selected_version: Any
    version_rows: Sequence[Mapping[str, object]]


@dataclass(frozen=True)
class PlotCompareControls:
    comparison_selector: Any
    queue_restore: Any
    restore_confirm: Any
    version_selector: Any


@dataclass(frozen=True)
class ResultsPanels:
    plot_compare: Any
    plot_rerun: Any
    run_hub: Any
    runs: Any


@dataclass(frozen=True)
class ResultsWorkspaceState:
    active_tab: str
    browse_notice: Any
    report_error: str | None
    report_result: Any


@dataclass(frozen=True)
class ResultsWorkspaceControls:
    open_folder: Any
    open_hub: Any
    regenerate: Any
    tabs: Any


def render_run_list(state: RunListState) -> tuple[Any, Any]:
    """Render run-opening feedback and the discovered-runs table."""
    browse_notice = (
        mo.callout(state.open_error, kind="danger")
        if state.open_error
        else (
            mo.callout(state.open_message, kind="success")
            if state.open_message
            else mo.md("")
        )
    )
    run_table = (
        mo.ui.table(
            list(state.rows),
            selection=None,
            pagination=True,
            page_size=12,
            show_column_summaries=False,
            show_data_types=False,
            show_download=False,
            label="Discovered experiment runs",
        )
        if state.rows
        else mo.callout("No experiment folders found.", kind="warn")
    )
    return browse_notice, run_table


def render_run_hub(
    state: RunHubState,
    controls: RunHubControls,
) -> Any:
    """Render the embedded run report and graph-specific SVG download controls."""
    report_notice = (
        mo.callout(state.error, kind="danger") if state.error else mo.md("")
    )
    svg_notice = (
        mo.callout(state.svg_error, kind="danger")
        if state.svg_error
        else mo.md(
            "Choose an existing SVG or one indexed PDF page. Existing SVGs "
            "download immediately; indexed pages render only that graph, save "
            "it in the run's `results/svg/` plot folder, and download the same "
            "file."
        )
    )
    return mo.vstack(
        [
            mo.md(
                "### Current run hub\n"
                "The run-local report is displayed here with its existing plot "
                "filters, tables, and navigation. It refreshes automatically after "
                "a queued Reporting stage succeeds."
            ),
            report_notice,
            mo.hstack(
                [controls.svg_selector, controls.svg_download],
                widths=[3, 1],
                align="end",
                wrap=True,
                gap=1,
            ),
            svg_notice,
            state.report,
        ],
        gap=1,
    )


def _plot_draft_notice(state: PlotRerunState) -> Any:
    if state.params_error:
        return mo.callout(state.params_error, kind="danger")
    if state.config_draft_error:
        return mo.callout(state.config_draft_error, kind="danger")
    if state.config_draft is None:
        return mo.callout(
            "Select a configured run to edit its plotting parameters.",
            kind="info",
        )
    if not state.config_draft.valid:
        issue_text = "\n".join(
            f"- `{issue.path}`: {issue.message}"
            for issue in state.config_draft.issues
            if issue.severity == "error"
        )
        return mo.callout(
            "Resolve these configuration errors before queuing:\n" + issue_text,
            kind="danger",
        )
    if state.rerun_plan is None or not state.rerun_plan.ready:
        return mo.callout(
            (
                state.rerun_plan.reason
                if state.rerun_plan is not None
                else "Plotting prerequisites are unavailable."
            ),
            kind="danger",
        )
    if not state.config_draft.changed:
        return mo.callout(
            "The plotting draft matches the current master configuration.",
            kind="info",
        )
    return mo.callout(
        "The draft changes only `plotting.params`; Import and Transform "
        "will be reused while all graphs and the report are regenerated.",
        kind="success",
    )


def _plot_config_diff(state: PlotRerunState) -> Any:
    return (
        mo.accordion(
            {
                "Review master_config.yaml difference": mo.plain_text(
                    state.config_draft.diff_text
                )
            },
            lazy=False,
        )
        if state.config_draft is not None and state.config_draft.changed
        else mo.md("")
    )


def _plot_rerun_feedback(state: PlotRerunState) -> Any:
    if state.rerun_error:
        return mo.callout(state.rerun_error, kind="danger")
    if state.rerun_job is not None:
        return mo.callout(
            (
                f"Queued plotting attempt `{state.rerun_job.id}`. Its worker will "
                "snapshot the current configuration and graph set before applying "
                "this draft."
            ),
            kind="success",
        )
    return mo.md("")


def render_plot_rerun(
    state: PlotRerunState,
    controls: PlotRerunControls,
) -> Any:
    """Render plotting-parameter validation, diff, and rerun controls."""
    return mo.vstack(
        [
            mo.md(
                "### Modify and rerun all graphs\n"
                "Edit the selected run's plotting parameters. The background "
                "worker reruns Plotting → Reporting and rolls back automatically "
                "if the attempt fails or is canceled."
            ),
            controls.reload,
            controls.editor,
            _plot_draft_notice(state),
            _plot_config_diff(state),
            controls.notify_long_jobs,
            controls.confirm,
            controls.queue,
            _plot_rerun_feedback(state),
        ],
        gap=1,
    )


def render_plot_comparison(selected_comparison: Any) -> Any:
    """Render one current-versus-saved graph comparison."""
    if selected_comparison is None:
        return mo.callout(
            "Choose a saved version to compare its graphs with the current set.",
            kind="info",
        )
    current_plot = (
        mo.image(
            selected_comparison.current_path,
            width="100%",
            alt=f"Current {selected_comparison.title}",
        )
        if selected_comparison.current_path is not None
        else mo.callout(
            "This graph is not present in the current set.",
            kind="warn",
        )
    )
    previous_plot = (
        mo.image(
            selected_comparison.previous_path,
            width="100%",
            alt=f"Previous {selected_comparison.title}",
        )
        if selected_comparison.previous_path is not None
        else mo.callout(
            "This graph was not present in the saved version.",
            kind="warn",
        )
    )
    return mo.vstack(
        [
            mo.callout(
                f"**{selected_comparison.title}** · {selected_comparison.status}",
                kind=(
                    "info"
                    if selected_comparison.status == "Unchanged"
                    else "warn"
                ),
            ),
            mo.hstack(
                [
                    mo.vstack([mo.md("#### Current"), current_plot]),
                    mo.vstack([mo.md("#### Previous"), previous_plot]),
                ],
                widths="equal",
                align="start",
                wrap=True,
                gap=1,
            ),
        ],
        gap=0.75,
    )


def render_plot_compare(
    state: PlotCompareState,
    controls: PlotCompareControls,
) -> Any:
    """Render saved plot versions, comparison, and restoration controls."""
    versions_table = (
        mo.ui.table(
            list(state.version_rows),
            selection=None,
            pagination=True,
            page_size=8,
            show_column_summaries=False,
            show_data_types=False,
            show_download=False,
            show_search=False,
            label="Saved graph versions",
        )
        if state.version_rows
        else mo.callout(
            "No previous graph versions exist yet. The first interactive rerun "
            "will snapshot the current graph set.",
            kind="info",
        )
    )
    if state.restore_error:
        restore_feedback = mo.callout(state.restore_error, kind="danger")
    elif state.restore_job is not None:
        restore_feedback = mo.callout(
            (
                f"Queued restore attempt `{state.restore_job.id}` for "
                f"`{state.selected_version.id}`. The current state will be "
                "snapshotted before restoration."
            ),
            kind="success",
        )
    else:
        restore_feedback = mo.md("")

    return mo.vstack(
        [
            mo.md(
                "### Compare and restore graph versions\n"
                "Choose a saved version, then inspect matching SVG graphs side by "
                "side. Matching ignores the numeric page prefix used in filenames."
            ),
            versions_table,
            controls.version_selector,
            controls.comparison_selector,
            state.comparison_view,
            mo.md("### Restore the selected version"),
            controls.restore_confirm,
            controls.queue_restore,
            restore_feedback,
        ],
        gap=1,
    )


def render_results_workspace(
    state: ResultsWorkspaceState,
    controls: ResultsWorkspaceControls,
    panels: ResultsPanels,
) -> Any:
    """Render the selected results sub-workspace."""
    available_panels = {
        "Run hub": panels.run_hub,
        "Rerun graphs": panels.plot_rerun,
        "Compare & restore": panels.plot_compare,
        "Runs": panels.runs,
    }
    active_panel = available_panels.get(state.active_tab, panels.run_hub)
    return mo.vstack(
        [
            mo.md(
                "### Browse completed runs\n"
                "View the run hub internally, rerun plots, compare versions, or "
                "restore an earlier configuration and graph set."
            ),
            mo.hstack(
                [controls.open_hub, controls.open_folder, controls.regenerate],
                justify="start",
                wrap=True,
                gap=0.75,
            ),
            state.browse_notice,
            render_command_feedback(
                state.report_result,
                state.report_error,
                "Report regeneration",
            ),
            controls.tabs,
            active_panel,
        ],
        gap=1,
    )
