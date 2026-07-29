from __future__ import annotations

import unittest
from types import SimpleNamespace

import marimo as mo

from functions.main_hub.views.common import render_command_feedback
from functions.main_hub.views.results import (
    PlotCompareControls,
    PlotCompareState,
    PlotRerunControls,
    PlotRerunState,
    ResultsPanels,
    ResultsWorkspaceControls,
    ResultsWorkspaceState,
    RunHubControls,
    RunHubState,
    RunListState,
    render_plot_compare,
    render_plot_comparison,
    render_plot_rerun,
    render_results_workspace,
    render_run_hub,
    render_run_list,
)


def _marker(label: str):
    return mo.md(label)


class MainHubResultsViewTests(unittest.TestCase):
    def test_run_list_renders_feedback_and_empty_state(self):
        notice, table = render_run_list(
            RunListState(
                open_error="Could not open the run.",
                open_message=None,
                rows=(),
            )
        )

        self.assertIn("Could not open the run.", notice.text)
        self.assertIn("No experiment folders found.", table.text)

    def test_run_hub_renders_svg_error_without_hiding_report(self):
        panel = render_run_hub(
            RunHubState(
                error=None,
                report=_marker("REPORT-CONTENT"),
                svg_error="SVG generation failed.",
            ),
            RunHubControls(
                svg_selector=_marker("SVG-SELECTOR"),
                svg_download=_marker("SVG-DOWNLOAD"),
            ),
        )

        self.assertIn("Current run hub", panel.text)
        self.assertIn("SVG generation failed.", panel.text)
        self.assertIn("REPORT-CONTENT", panel.text)

    def test_plot_rerun_renders_changed_draft_and_queued_attempt(self):
        panel = render_plot_rerun(
            PlotRerunState(
                config_draft=SimpleNamespace(
                    valid=True,
                    changed=True,
                    diff_text="plotting.params changed",
                    issues=(),
                ),
                config_draft_error=None,
                params_error=None,
                rerun_error=None,
                rerun_job=SimpleNamespace(id="plot-job-1"),
                rerun_plan=SimpleNamespace(ready=True, reason="Ready."),
            ),
            PlotRerunControls(
                confirm=_marker("CONFIRM"),
                editor=_marker("EDITOR"),
                notify_long_jobs=_marker("NOTIFY"),
                queue=_marker("QUEUE"),
                reload=_marker("RELOAD"),
            ),
        )

        self.assertIn("Modify and rerun all graphs", panel.text)
        self.assertIn("Review master_config.yaml difference", panel.text)
        self.assertIn("Queued plotting attempt", panel.text)
        self.assertIn("plot-job-1", panel.text)

    def test_plot_compare_renders_empty_versions_and_restore_error(self):
        panel = render_plot_compare(
            PlotCompareState(
                comparison_view=_marker("COMPARISON"),
                restore_error="Restore failed.",
                restore_job=None,
                selected_version=None,
                version_rows=(),
            ),
            PlotCompareControls(
                comparison_selector=_marker("COMPARISON-SELECTOR"),
                queue_restore=_marker("QUEUE-RESTORE"),
                restore_confirm=_marker("RESTORE-CONFIRM"),
                version_selector=_marker("VERSION-SELECTOR"),
            ),
        )

        self.assertIn("No previous graph versions exist yet.", panel.text)
        self.assertIn("Restore failed.", panel.text)
        self.assertIn("COMPARISON", panel.text)

    def test_plot_comparison_renders_missing_current_graph(self):
        panel = render_plot_comparison(
            SimpleNamespace(
                current_path=None,
                previous_path=None,
                status="Removed",
                title="Mean intensity",
            )
        )

        self.assertIn("Mean intensity", panel.text)
        self.assertIn("not present in the current set", panel.text)
        self.assertIn("not present in the saved version", panel.text)

    def test_results_workspace_uses_explicit_active_tab(self):
        tabs = mo.ui.tabs(
            {
                "Run hub": "",
                "Rerun graphs": "",
                "Compare & restore": "",
                "Runs": "",
            },
            value="Run hub",
        )
        panel = render_results_workspace(
            ResultsWorkspaceState(
                active_tab="Rerun graphs",
                browse_notice=_marker("BROWSE-NOTICE"),
                report_error=None,
                report_result=None,
            ),
            ResultsWorkspaceControls(
                open_folder=_marker("OPEN-FOLDER"),
                open_hub=_marker("OPEN-HUB"),
                regenerate=_marker("REGENERATE"),
                tabs=tabs,
            ),
            ResultsPanels(
                plot_compare=_marker("COMPARE-PANEL"),
                plot_rerun=_marker("RERUN-PANEL"),
                run_hub=_marker("RUN-HUB-PANEL"),
                runs=_marker("RUNS-PANEL"),
            ),
        )

        self.assertIn("RERUN-PANEL", panel.text)
        self.assertNotIn("RUN-HUB-PANEL", panel.text)
        self.assertIn("BROWSE-NOTICE", panel.text)

    def test_command_feedback_renders_result_summary_and_log(self):
        panel = render_command_feedback(
            SimpleNamespace(
                succeeded=True,
                returncode=0,
                duration_seconds=1.25,
                output="report output",
            ),
            None,
            "Report regeneration",
        )

        self.assertIn("Report regeneration completed", panel.text)
        self.assertIn("Console log", panel.text)


if __name__ == "__main__":
    unittest.main()
