"""Stateless process-workspace renderers for the experiment main hub."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import marimo as mo


@dataclass(frozen=True)
class PipelineExecutionState:
    has_selected_run: bool
    pipeline_error: str | None
    pipeline_job: Any
    pipeline_plan: Any
    queued_source_names: Sequence[str]
    source_count: int


@dataclass(frozen=True)
class PipelineExecutionControls:
    confirm: Any
    execution_mode: Any
    notify_long_jobs: Any
    primary_source: Any
    process: Any
    secondary_source: Any
    stage_selector: Any


@dataclass(frozen=True)
class JobManagementState:
    cancel_error: str | None
    cancel_result: Any
    job_rows: Sequence[Mapping[str, object]]
    pipeline_plan: Any
    selected_job: Any
    selected_job_log: str


@dataclass(frozen=True)
class JobManagementControls:
    cancel: Any
    refresh: Any
    search: Any
    selected_job: Any
    status_filter: Any


def _queued_source_notice(state: PipelineExecutionState) -> Any:
    if not state.queued_source_names:
        return mo.md("")
    return mo.callout(
        "Sources scheduled: " + ", ".join(state.queued_source_names),
        kind="info",
    )


def _pipeline_queue_feedback(state: PipelineExecutionState) -> Any:
    if state.pipeline_error:
        return mo.callout(state.pipeline_error, kind="danger")
    if state.pipeline_job is not None:
        return mo.callout(
            (
                f"Queued `{state.pipeline_job.id}` for "
                f"`{state.pipeline_job.run_name}`. The scheduler will start it "
                "when a worker is available."
            ),
            kind="success",
        )
    return mo.md("")


def _pipeline_plan_content(state: PipelineExecutionState) -> tuple[Any, Any, bool]:
    plan = state.pipeline_plan
    if plan is None:
        return (
            mo.callout(
                "Select an experiment to inspect stage readiness.",
                kind="warn",
            ),
            mo.md(""),
            False,
        )

    status_table = mo.ui.table(
        [status.table_row() for status in plan.statuses],
        selection=None,
        pagination=False,
        show_column_summaries=False,
        show_data_types=False,
        show_download=False,
        show_search=False,
        label="Pipeline stage readiness",
    )
    plan_text = (
        " → ".join(
            status.label for status in plan.statuses if status.name in plan.stages
        )
        or "No stages"
    )
    notice = mo.callout(
        f"Execution plan: **{plan_text}**. {plan.reason}",
        kind="success" if plan.ready else "danger",
    )
    return notice, status_table, "data_import" in plan.stages


def _source_controls(
    state: PipelineExecutionState,
    controls: PipelineExecutionControls,
    *,
    runs_import: bool,
) -> Any:
    if not runs_import:
        return mo.callout(
            "This plan reuses persisted upstream artifacts; raw source "
            "selection and copying are skipped.",
            kind="info",
        )
    source_note = (
        f"{state.source_count} date-matched Drive workbook(s) found."
        if state.has_selected_run
        else "Select an experiment to inspect source files."
    )
    return mo.vstack(
        [
            mo.callout(source_note, kind="info"),
            mo.hstack(
                [controls.primary_source, controls.secondary_source],
                widths="equal",
                align="end",
                wrap=True,
                gap=1,
            ),
        ],
        gap=0.75,
    )


def render_pipeline_execution(
    state: PipelineExecutionState,
    controls: PipelineExecutionControls,
) -> Any:
    """Render pipeline readiness, sources, and submission feedback."""
    plan_notice, status_table, runs_import = _pipeline_plan_content(state)
    return mo.vstack(
        [
            mo.md(
                "### Process an existing run\n"
                "Choose one stage, its required downstream reruns, or the "
                "automatically recommended plan. Import and Transform persist "
                "reusable runtime caches, so plotting-only changes keep successful "
                "upstream results."
            ),
            plan_notice,
            _source_controls(state, controls, runs_import=runs_import),
            mo.accordion({"Execution options and stage readiness": mo.vstack([
                mo.hstack([controls.execution_mode, controls.stage_selector], widths="equal",
                    align="end", wrap=True, gap=1), status_table,
            ], gap=0.75)}, lazy=False),
            controls.notify_long_jobs,
            controls.confirm,
            controls.process,
            _queued_source_notice(state),
            _pipeline_queue_feedback(state),
        ],
        gap=1,
    )


def _job_table(state: JobManagementState) -> Any:
    if not state.job_rows:
        return mo.callout(
            "No queued or historical attempts match the current filters.",
            kind="info",
        )
    return mo.ui.table(
        list(state.job_rows),
        selection=None,
        pagination=True,
        page_size=12,
        show_column_summaries=False,
        show_data_types=False,
        show_download=False,
        show_search=False,
        label="Pipeline job attempts",
    )


def _cancel_feedback(state: JobManagementState) -> Any:
    if state.cancel_error:
        return mo.callout(state.cancel_error, kind="danger")
    if state.cancel_result is not None:
        return mo.callout(
            (
                f"Cancellation requested for `{state.cancel_result.id}`. "
                f"Current status: **{state.cancel_result.status}**."
            ),
            kind="warn",
        )
    return mo.md("")


def _current_stage_label(state: JobManagementState) -> str:
    job = state.selected_job
    if job is None or job.current_stage is None:
        return job.current_stage if job is not None else "—"
    if state.pipeline_plan is None:
        return job.current_stage
    return next(
        (
            status.label
            for status in state.pipeline_plan.statuses
            if status.name == job.current_stage
        ),
        job.current_stage,
    )


def _selected_job_details(state: JobManagementState) -> Any:
    job = state.selected_job
    if job is None:
        return mo.md("")
    return mo.vstack(
        [
            mo.hstack(
                [
                    mo.stat(job.status.capitalize(), label="Attempt status"),
                    mo.stat(
                        f"{job.progress_percent}%",
                        label="Stage progress",
                    ),
                    mo.stat(
                        _current_stage_label(state),
                        label="Current stage",
                    ),
                ],
                widths="equal",
                wrap=True,
                gap=1,
            ),
            mo.accordion(
                {
                    f"Attempt log · {job.id}": mo.plain_text(
                        state.selected_job_log
                        or "(Log has not been created yet.)"
                    )
                },
                lazy=False,
            ),
        ],
        gap=0.75,
    )


def render_job_management(
    state: JobManagementState,
    controls: JobManagementControls,
) -> Any:
    """Render background-job filtering, selection, details, and feedback."""
    return mo.vstack(
        [
            mo.md(
                "### Background jobs\n"
                "Up to two different runs execute concurrently. Additional "
                "attempts remain queued, and attempts for the same run execute "
                "one at a time. The queue and logs survive hub restarts."
            ),
            mo.accordion({"Filter and browse attempts": mo.vstack([
                mo.hstack([controls.search, controls.status_filter, controls.refresh],
                    widths=[2, 1, 1], align="end", wrap=True, gap=1),
                _job_table(state),
            ], gap=0.75)}, lazy=False),
            controls.selected_job,
            _selected_job_details(state),
            controls.cancel,
            _cancel_feedback(state),
        ],
        gap=0.75,
    )


def render_process_workspace(
    pipeline_execution_panel: Any,
    job_management_panel: Any,
) -> Any:
    """Compose the process workflow from its two independently reactive panels."""
    return mo.vstack(
        [
            pipeline_execution_panel,
            mo.md("---"),
            job_management_panel,
        ],
        gap=1,
    )

