from __future__ import annotations

import unittest
from types import SimpleNamespace

import marimo as mo

from functions.main_hub.views.process import (
    JobManagementControls,
    JobManagementState,
    PipelineExecutionControls,
    PipelineExecutionState,
    render_job_management,
    render_pipeline_execution,
    render_process_workspace,
)


def _marker(label: str):
    return mo.md(label)


def _pipeline_controls() -> PipelineExecutionControls:
    return PipelineExecutionControls(
        confirm=_marker("CONFIRM"),
        execution_mode=_marker("EXECUTION-MODE"),
        notify_long_jobs=_marker("NOTIFY"),
        primary_source=_marker("PRIMARY-SOURCE"),
        process=_marker("PROCESS"),
        secondary_source=_marker("SECONDARY-SOURCE"),
        stage_selector=_marker("STAGE-SELECTOR"),
    )


def _job_controls() -> JobManagementControls:
    return JobManagementControls(
        cancel=_marker("CANCEL"),
        refresh=_marker("REFRESH"),
        search=_marker("SEARCH"),
        selected_job=_marker("SELECTED-JOB"),
        status_filter=_marker("STATUS-FILTER"),
    )


class MainHubProcessViewTests(unittest.TestCase):
    def test_pipeline_without_plan_renders_waiting_state(self):
        panel = render_pipeline_execution(
            PipelineExecutionState(
                has_selected_run=False,
                pipeline_error=None,
                pipeline_job=None,
                pipeline_plan=None,
                queued_source_names=(),
                source_count=0,
            ),
            _pipeline_controls(),
        )

        self.assertIn("Select an experiment to inspect stage readiness.", panel.text)
        self.assertIn("reuses persisted upstream artifacts", panel.text)

    def test_import_plan_renders_sources_and_queued_job(self):
        status = SimpleNamespace(
            name="data_import",
            label="Import",
            table_row=lambda: {"Stage": "Import", "Ready": "Yes"},
        )
        panel = render_pipeline_execution(
            PipelineExecutionState(
                has_selected_run=True,
                pipeline_error=None,
                pipeline_job=SimpleNamespace(id="job-1", run_name="run-r1"),
                pipeline_plan=SimpleNamespace(
                    statuses=(status,),
                    stages=("data_import",),
                    reason="Inputs are ready.",
                    ready=True,
                ),
                queued_source_names=("primary.xlsx", "secondary.xlsx"),
                source_count=2,
            ),
            _pipeline_controls(),
        )

        self.assertIn("Execution plan", panel.text)
        self.assertIn("Pipeline stage readiness", panel.text)
        self.assertIn("2 date-matched Drive workbook", panel.text)
        self.assertIn("Sources scheduled", panel.text)
        self.assertIn("primary.xlsx", panel.text)
        self.assertIn("Queued", panel.text)
        self.assertIn("job-1", panel.text)

    def test_job_management_renders_empty_and_cancel_error_states(self):
        panel = render_job_management(
            JobManagementState(
                cancel_error="Cancellation failed.",
                cancel_result=None,
                job_rows=(),
                pipeline_plan=None,
                selected_job=None,
                selected_job_log="",
            ),
            _job_controls(),
        )

        self.assertIn("No queued or historical attempts", panel.text)
        self.assertIn("Cancellation failed.", panel.text)
        self.assertIn("Background jobs", panel.text)

    def test_selected_job_uses_pipeline_stage_label(self):
        status = SimpleNamespace(name="plotting", label="Plotting")
        selected_job = SimpleNamespace(
            current_stage="plotting",
            id="job-2",
            progress_percent=75,
            status="running",
        )
        panel = render_job_management(
            JobManagementState(
                cancel_error=None,
                cancel_result=None,
                job_rows=({"Attempt": "job-2"},),
                pipeline_plan=SimpleNamespace(statuses=(status,)),
                selected_job=selected_job,
                selected_job_log="plot output",
            ),
            _job_controls(),
        )

        self.assertIn("Running", panel.text)
        self.assertIn("75%", panel.text)
        self.assertIn("Plotting", panel.text)
        self.assertIn("Attempt log", panel.text)

    def test_process_workspace_composes_both_panels(self):
        panel = render_process_workspace(
            _marker("PIPELINE-PANEL"),
            _marker("JOB-PANEL"),
        )

        self.assertIn("PIPELINE-PANEL", panel.text)
        self.assertIn("JOB-PANEL", panel.text)


if __name__ == "__main__":
    unittest.main()
