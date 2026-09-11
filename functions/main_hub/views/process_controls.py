"""Reactive process-control widget factory for the experiment main hub."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Sequence

import marimo as mo


@dataclass(frozen=True)
class ProcessControlWidgets:
    notify_long_jobs: Any
    execution_mode: Any
    stage_selector: Any
    primary_source: Any
    confirm: Any
    secondary_source: Any


@dataclass(frozen=True)
class SelectedJobControls:
    cancel: Any
    selector: Any
    selected_job: Any


def _looks_like_od_reference(path: Path) -> bool:
    """Return whether a filename clearly identifies an OD600/OD700 export."""
    return bool(re.search(r"(?:^|[^a-z0-9])od(?:600|700)(?:[^a-z0-9]|$)", path.stem.casefold()))


def build_process_controls(
    drive_source_files: Sequence[Path],
    selected_run: Any,
) -> ProcessControlWidgets:
    """Build source-role and execution-scope controls for one selected run."""
    source_options: dict[str, str] = {}
    drive_labels = []
    for source_path in drive_source_files:
        label = f"Drive source · {source_path.name}"
        source_options[label] = str(source_path)
        drive_labels.append(label)
    raw_labels = []
    if selected_run is not None:
        for raw_path in selected_run.raw_files:
            label = f"Existing raw data · {raw_path.name}"
            source_options[label] = str(raw_path)
            raw_labels.append(label)

    if selected_run is not None and selected_run.requires_two_sources:
        candidate_labels = drive_labels if len(drive_labels) >= 2 else raw_labels
        od_label = next(
            (
                label for label in candidate_labels
                if _looks_like_od_reference(Path(source_options[label]))
            ),
            None,
        )
        # A generic filename is not enough evidence to assign the OD role.
        # Leave it unselected so confirmation requires an intentional choice.
        default_pair = (
            (od_label, next((label for label in candidate_labels if label != od_label), None))
            if od_label is not None
            else ()
        )
    else:
        default_pair = (drive_labels or raw_labels)[:1]
    primary_default = default_pair[0] if default_pair else None
    secondary_default = default_pair[1] if len(default_pair) > 1 else None
    return ProcessControlWidgets(
        primary_source=mo.ui.dropdown(
            options=source_options,
            value=primary_default,
            allow_select_none=True,
            searchable=True,
            label="Primary source · OD/reference or snapshot",
            full_width=True,
            disabled=not source_options,
        ),
        secondary_source=mo.ui.dropdown(
            options=source_options,
            value=secondary_default,
            allow_select_none=True,
            searchable=True,
            label=(
                "Secondary source · wavelength or time series"
                if selected_run is not None
                and selected_run.requires_two_sources
                else "Secondary source · not required"
            ),
            full_width=True,
            disabled=(
                not source_options
                or selected_run is None
                or not selected_run.requires_two_sources
            ),
        ),
        confirm=mo.ui.checkbox(
            label=(
                "I reviewed the selected run, execution plan, and any source "
                "roles. When Import runs, Drive files may replace same-named "
                "raw_data files."
            )
        ),
        execution_mode=mo.ui.radio(
            options={
                "Recommended rerun": "recommended",
                "Selected stage + downstream": "downstream",
                "Selected stage only": "only",
            },
            value="Recommended rerun",
            inline=True,
            label="Execution scope",
        ),
        stage_selector=mo.ui.dropdown(
            options={
                "Import": "data_import",
                "Transform": "df_transform",
                "Analysis": "data_analysis",
                "Plotting": "plotting",
                "Reporting": "reporting",
            },
            value="Plotting",
            allow_select_none=False,
            label="Selected or changed stage",
            full_width=True,
        ),
        notify_long_jobs=mo.ui.checkbox(
            value=True,
            label=(
                "Send a macOS notification when a queued job taking at least "
                "60 seconds finishes."
            ),
        ),
    )


def build_selected_job_controls(
    pipeline_jobs: Sequence[Any],
    *,
    requested_job_id: str | None,
    on_change: Callable[[str | None], None],
) -> SelectedJobControls:
    """Build the selected-attempt dropdown and its guarded cancel button."""
    job_options = {
        (
            f"{job.queued_at} · {job.run_name} · "
            f"{job.status.capitalize()} · {job.id}"
        ): job.id
        for job in pipeline_jobs
    }
    selected_job_id = (
        requested_job_id
        if requested_job_id in job_options.values()
        else next(iter(job_options.values()), None)
    )
    selected_job_label = next(
        (
            label
            for label, value in job_options.items()
            if value == selected_job_id
        ),
        next(iter(job_options), None),
    )
    selected_job = next(
        (job for job in pipeline_jobs if job.id == selected_job_id),
        None,
    )
    return SelectedJobControls(
        selector=mo.ui.dropdown(
            options=job_options,
            value=selected_job_label,
            allow_select_none=True,
            searchable=True,
            label="Selected attempt",
            full_width=True,
            disabled=not job_options,
            on_change=on_change,
        ),
        selected_job=selected_job,
        cancel=mo.ui.run_button(
            label="Cancel selected job",
            kind="danger",
            full_width=True,
            disabled=(
                selected_job is None
                or selected_job.status
                not in {"queued", "starting", "running", "cancelling"}
            ),
        ),
    )
