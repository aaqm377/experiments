"""Pure Experiment Hub lifecycle summaries.

The lifecycle is deliberately an interpretation of already-discovered run and
pipeline state.  It neither reads files nor queues work, which keeps setup,
processing, and presentation owners independent.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class LifecycleStep:
    """One visible experiment-workflow checkpoint."""

    key: str
    label: str
    state: str
    detail: str


@dataclass(frozen=True)
class ExperimentLifecycle:
    """A concise setup → source → pipeline → review summary for one run."""

    run_name: str | None
    steps: tuple[LifecycleStep, ...]
    next_action: str

    @property
    def setup_complete(self) -> bool:
        return bool(self.steps) and self.steps[0].state == "complete"

    @property
    def results_available(self) -> bool:
        return bool(self.steps) and self.steps[-1].state == "complete"


def _stage_labels(plan: Any) -> str:
    stages = getattr(plan, "stages", ()) if plan is not None else ()
    labels = {
        "data_import": "Import",
        "df_transform": "Transform",
        "data_analysis": "Analysis",
        "plotting": "Plotting",
        "reporting": "Reporting",
    }
    return " → ".join(labels.get(str(stage), str(stage)) for stage in stages)


def describe_experiment_lifecycle(
    run: Any | None,
    pipeline_plan: Any | None,
) -> ExperimentLifecycle:
    """Describe the next responsible action without performing it."""

    if run is None:
        return ExperimentLifecycle(
            run_name=None,
            steps=(
                LifecycleStep("setup", "1 · Set up", "current", "Create or load a run layout."),
                LifecycleStep("source", "2 · Add data", "waiting", "Available after setup."),
                LifecycleStep("process", "3 · Process", "waiting", "Available after source data."),
                LifecycleStep("review", "4 · Review", "waiting", "Available after reporting."),
            ),
            next_action="Create or select an experiment run.",
        )

    missing_setup = [
        label
        for label, available in (
            ("master configuration", bool(getattr(run, "has_config", False))),
            ("template", bool(getattr(run, "has_template", False))),
            ("plate setup", bool(getattr(run, "has_plate_setup", False))),
        )
        if not available
    ]
    setup_complete = not missing_setup
    source_count = len(getattr(run, "raw_files", ()) or ())
    source_required = int(getattr(run, "minimum_raw_files", 1))
    sources_ready = source_count >= source_required
    has_hub = bool(getattr(run, "has_hub", False))

    setup = LifecycleStep(
        "setup",
        "1 · Set up",
        "complete" if setup_complete else "blocked",
        "Setup files are ready." if setup_complete else "Missing: " + ", ".join(missing_setup) + ".",
    )
    source = LifecycleStep(
        "source",
        "2 · Add data",
        "complete" if sources_ready else ("waiting" if setup_complete else "blocked"),
        (
            f"{source_count}/{source_required} required raw workbook(s) available."
            if sources_ready
            else f"{source_count}/{source_required} required raw workbook(s) available."
        ),
    )
    if has_hub:
        process = LifecycleStep("process", "3 · Process", "complete", "Reporting output is available.")
        review = LifecycleStep("review", "4 · Review", "complete", "Open the selected run in Run Hub.")
        next_action = "Review the completed run in Run Hub."
    elif not setup_complete:
        process = LifecycleStep("process", "3 · Process", "blocked", "Complete setup first.")
        review = LifecycleStep("review", "4 · Review", "waiting", "Available after reporting.")
        next_action = "Complete the missing setup files: " + ", ".join(missing_setup) + "."
    elif not sources_ready:
        process = LifecycleStep("process", "3 · Process", "waiting", "Select the required source workbook(s).")
        review = LifecycleStep("review", "4 · Review", "waiting", "Available after reporting.")
        next_action = "Add source data, then queue the recommended pipeline plan."
    elif pipeline_plan is not None and bool(getattr(pipeline_plan, "ready", False)):
        plan_labels = _stage_labels(pipeline_plan)
        process = LifecycleStep("process", "3 · Process", "current", f"Ready: {plan_labels}.")
        review = LifecycleStep("review", "4 · Review", "waiting", "Available after Reporting succeeds.")
        next_action = f"Queue the ready plan: {plan_labels}."
    else:
        reason = str(getattr(pipeline_plan, "reason", "Inspect stage readiness."))
        process = LifecycleStep("process", "3 · Process", "blocked", reason)
        review = LifecycleStep("review", "4 · Review", "waiting", "Available after Reporting succeeds.")
        next_action = "Resolve the pipeline readiness issue."
    return ExperimentLifecycle(
        run_name=str(getattr(run, "name", "Selected run")),
        steps=(setup, source, process, review),
        next_action=next_action,
    )
