from __future__ import annotations

import unittest
from dataclasses import replace
from unittest.mock import patch
from types import SimpleNamespace

import marimo as mo

from functions.main_hub.run_artifacts import RunArtifactState
from functions.main_hub.views.common import render_command_feedback
from functions.main_hub.views.run_artifacts import (
    RunArtifactsControls,
    PlotGalleryControls,
    _plate_panel,
    render_plot_gallery,
    render_run_artifacts,
)
from functions.main_hub.views.results import (
    PlotCompareControls,
    PlotCompareState,
    PlotRerunControls,
    PlotRerunState,
    ResultsPanels,
    ResultsWorkspaceControls,
    ResultsWorkspaceState,
    RunListState,
    render_plot_compare,
    render_plot_comparison,
    render_plot_rerun,
    render_results_workspace,
    render_run_list,
)
from functions.main_hub.views.plot_editor import (
    PlotEditorControls,
    PlotEditorState,
    render_plot_editor,
)
from functions.main_hub.views.interactive_curve_fit import (
    InteractiveCurveFitControls,
    InteractiveCurveFitState,
    render_interactive_curve_fit,
)
from functions.main_hub.interactive_curve_fit import CurveFitComputedResult


def _marker(label: str):
    return mo.md(label)


class MainHubResultsViewTests(unittest.TestCase):
    def test_plate_setup_renders_workbook_sized_colored_grid(self):
        panel = _plate_panel(
            SimpleNamespace(
                plate_setup={
                    "sheets": [
                        {
                            "name": "Readout",
                            "title": "Readout plate",
                            "column_headers": ["1", "2"],
                            "rows": [
                                {
                                    "label": "A",
                                    "cells": [
                                        {
                                            "well": "A1",
                                            "value": "sample",
                                            "fill_color": "#112233",
                                            "text_color": "#FFFFFF",
                                        },
                                        {
                                            "well": "A2",
                                            "value": "",
                                            "fill_color": None,
                                            "text_color": None,
                                        },
                                    ],
                                }
                            ],
                        }
                    ]
                }
            )
        )

        self.assertIn("Readout plate", panel.text)
        self.assertIn("background-color:#112233", panel.text)
        self.assertIn("width:180px;min-width:180px;height:110px", panel.text)
        self.assertIn("A1", panel.text)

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

    def test_native_run_artifacts_renders_summary_and_persisted_sections(self):
        panel = render_run_artifacts(
            state=RunArtifactState(
                run=SimpleNamespace(name="260818_native_hub_r1"),
                manifest={},
                pipeline={
                    "data_import": "importer",
                    "transform": "transformer",
                    "analysis": (),
                    "plotting": "plotter",
                },
                datasets=(),
                artifacts=(),
                plate_setup=None,
                config_table={"headers": [], "rows": []},
                manifest_table={"headers": [], "rows": []},
                warnings=(),
                plot_count=2,
            ),
            controls=RunArtifactsControls(
                artifact_selector=_marker("ARTIFACT-SELECTOR"),
                dataset_selector=_marker("DATASET-SELECTOR"),
                open_artifact=_marker("OPEN-ARTIFACT"),
                open_dataset=_marker("OPEN-DATASET"),
                open_plate_setup=_marker("OPEN-PLATE"),
                plot_download=_marker("DOWNLOAD-SVG"),
                plot_prepare=_marker("PREPARE-SVG"),
                plot_selector=_marker("PLOT-SELECTOR"),
            ),
            selected_dataset=None,
            selected_plot=None,
            plot_gallery=_marker("PLOT-GALLERY"),
            plot_preview=_marker("PLOT-PREVIEW"),
            feedback=_marker("ARTIFACT-FEEDBACK"),
        )

        self.assertIn("Native view of persisted run artifacts", panel.text)
        self.assertIn("Canonical plots", panel.text)
        self.assertIn("Master configuration", panel.text)
        self.assertIn("PLOT-GALLERY", panel.text)

    def test_plot_gallery_renders_existing_preview_and_card_download(self):
        preview = SimpleNamespace(
            available=True,
            path="/tmp/plot.svg",
            kind="svg",
            plot=SimpleNamespace(
                id="lum:01_signal",
                label="(L1) Signal over time · lum page 1",
            ),
        )
        panel = render_plot_gallery(
            (preview,),
            controls=PlotGalleryControls(
                axis_scale=_marker("AXIS-SCALE"),
                build_previews=_marker("BUILD-PREVIEWS"),
                condition_scope=_marker("CONDITION-SCOPE"),
                data_display=_marker("DATA-DISPLAY"),
                normalization_basis=_marker("NORMALIZATION"),
                plot_set=_marker("PLOT-SET"),
                plot_type=_marker("PLOT-TYPE"),
                reload=_marker("RELOAD-PLOTS"),
                search=_marker("GALLERY-SEARCH"),
            ),
            download_buttons={preview.plot.id: _marker("DOWNLOAD-CARD")},
            feedback=_marker("GALLERY-FEEDBACK"),
            total_count=3,
        )

        self.assertIn("1 of 3 plots shown", panel.text)
        self.assertIn("Signal over time", panel.text)
        self.assertIn("DOWNLOAD-CARD", panel.text)
        self.assertIn("PLOT-SET", panel.text)
        self.assertIn("NORMALIZATION", panel.text)
        self.assertIn("RELOAD-PLOTS", panel.text)
        self.assertIn('target="_blank"', panel.text)
        self.assertIn("Open this plot in a separate tab", panel.text)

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
                comparison_error="Selected version was removed.",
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
        self.assertIn("Selected version was removed.", panel.text)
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
                "Interactive Curve Fit": "",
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
                experiment_record=_marker("RECORD-PANEL"),
                interactive_curve_fit=_marker("INTERACTIVE-FIT-PANEL"),
                plot_editor=_marker("PLOT-EDITOR-PANEL"),
                plot_compare=_marker("COMPARE-PANEL"),
                plot_recompute=_marker("RECOMPUTE-PANEL"),
                plot_rerun=_marker("RERUN-PANEL"),
                run_hub=_marker("RUN-HUB-PANEL"),
                runs=_marker("RUNS-PANEL"),
            ),
        )

        self.assertIn("RERUN-PANEL", panel.text)
        self.assertNotIn("RUN-HUB-PANEL", panel.text)
        self.assertIn("BROWSE-NOTICE", panel.text)

    def test_results_workspace_renders_interactive_curve_fit_tab(self):
        tabs = mo.ui.tabs(
            {"Run hub": "", "Interactive Curve Fit": ""},
            value="Interactive Curve Fit",
        )
        panel = render_results_workspace(
            ResultsWorkspaceState(
                active_tab="Interactive Curve Fit",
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
                experiment_record=_marker("RECORD-PANEL"),
                interactive_curve_fit=_marker("INTERACTIVE-FIT-PANEL"),
                plot_editor=_marker("PLOT-EDITOR-PANEL"),
                plot_compare=_marker("COMPARE-PANEL"),
                plot_recompute=_marker("RECOMPUTE-PANEL"),
                plot_rerun=_marker("RERUN-PANEL"),
                run_hub=_marker("RUN-HUB-PANEL"),
                runs=_marker("RUNS-PANEL"),
            ),
        )

        self.assertIn("INTERACTIVE-FIT-PANEL", panel.text)
        self.assertNotIn("RUN-HUB-PANEL", panel.text)

    def test_interactive_curve_fit_view_explains_brush_selection(self):
        panel = render_interactive_curve_fit(
            InteractiveCurveFitState(
                catalog=object(),
                computation=None,
                condition=None,
                error=None,
                output=None,
                readiness=None,
                selection=None,
                series=None,
                export_error=None,
                export_message=None,
                save_error=None,
                save_id=None,
            ),
            InteractiveCurveFitControls(
                calculate_fit=_marker("CALCULATE-FIT"),
                condition_selector=_marker("CONDITION"),
                model_selector=_marker("MODEL"),
                output_selector=_marker("OUTPUT"),
                rationale=_marker("RATIONALE"),
                export_fit=_marker("EXPORT-FIT"),
                export_format=_marker("EXPORT-FORMAT"),
                export_record=_marker("EXPORT-RECORD"),
                save_confirm=_marker("SAVE-CONFIRM"),
                save_fit=_marker("SAVE-FIT"),
                reload=_marker("RELOAD"),
                fit_plot=_marker("FIT-PLOT"),
                time_series_plot=_marker("TIME-SERIES-PLOT"),
                saved_fit_selector=_marker("RELOAD-IF-SELECTOR"),
                reload_saved=_marker("RELOAD-SAVED-FITS"),
                range_inputs=_marker("FIT-RANGE-INPUTS"),
            ),
        )

        self.assertIn("Interactive Curve Fit", panel.text)
        self.assertIn("RELOAD-IF-SELECTOR", panel.text)
        self.assertIn("RELOAD-SAVED-FITS", panel.text)
        self.assertIn("FIT-RANGE-INPUTS", panel.text)
        self.assertIn("Drag horizontally", panel.text)
        self.assertIn("TIME-SERIES-PLOT", panel.text)
        self.assertIn("CALCULATE-FIT", panel.text)
        self.assertIn("FIT-PLOT", panel.text)
        self.assertIn("RATIONALE", panel.text)
        self.assertIn("SAVE-CONFIRM", panel.text)
        self.assertIn("SAVE-FIT", panel.text)
        self.assertIn("EXPORT-FIT", panel.text)
        self.assertIn("EXPORT-FORMAT", panel.text)
        self.assertIn("EXPORT-RECORD", panel.text)

    def test_interactive_curve_fit_view_renders_a_successful_fit_and_saved_id(self):
        panel = render_interactive_curve_fit(
            InteractiveCurveFitState(
                catalog=object(),
                computation=CurveFitComputedResult(
                    condition_id="condition",
                    output_id="output",
                    fit_family="linear",
                    equation="y = m x + b",
                    timepoints=(1.0, 2.0),
                    aggregate_values=(4.0, 6.0),
                    standard_deviations=(0.2, 0.3),
                    fit_result={
                        "m": 2.0,
                        "m_std_err": 0.1,
                        "b": 2.0,
                        "b_std_err": 0.1,
                        "rmse": 0.0,
                        "MASE": 0.0,
                        "r_squared": 1.0,
                        "n_points": 2,
                    },
                    curve_timepoints=(1.0, 2.0),
                    curve_values=(4.0, 6.0),
                    error=None,
                    rationale="Use the stable response interval.",
                ),
                condition=None,
                error=None,
                output=None,
                readiness=None,
                selection=None,
                series=None,
                export_error=None,
                export_message="Exported IF01 as IF01.svg.",
                save_error=None,
                save_id="IF01",
            ),
            InteractiveCurveFitControls(
                calculate_fit=_marker("CALCULATE-FIT"),
                condition_selector=_marker("CONDITION"),
                model_selector=_marker("MODEL"),
                output_selector=_marker("OUTPUT"),
                rationale=_marker("RATIONALE"),
                export_fit=_marker("EXPORT-FIT"),
                export_format=_marker("EXPORT-FORMAT"),
                export_record=_marker("EXPORT-RECORD"),
                save_confirm=_marker("SAVE-CONFIRM"),
                save_fit=_marker("SAVE-FIT"),
                reload=_marker("RELOAD"),
                fit_plot=_marker("FIT-PLOT"),
                time_series_plot=_marker("TIME-SERIES-PLOT"),
            ),
        )

        self.assertIn("Fit result", panel.text)
        self.assertIn("IF01", panel.text)
        self.assertIn("Range rationale", panel.text)
        self.assertIn("Exported IF01", panel.text)

    @patch("functions.main_hub.views.plot_editor.master_visual_override_json", return_value="{}")
    def test_plot_editor_renders_unsaved_preview_and_save_controls(self, _json):
        panel = render_plot_editor(
            PlotEditorState(
                error=None,
                plot=SimpleNamespace(
                    title="Signal over time",
                    recipe={},
                    identity=SimpleNamespace(
                        output_stem="lum_graphs",
                        plot_key="01_signal_over_time",
                    ),
                ),
                plot_count=3,
                preview=SimpleNamespace(
                    changed=True,
                    svg='<svg xmlns="http://www.w3.org/2000/svg"></svg>',
                    overrides={"title": "Adjusted"},
                ),
                save_error=None,
                save_message=None,
            ),
            PlotEditorControls(
                confirm_save=_marker("SAVE-CONFIRM"),
                figure_height=_marker("HEIGHT"),
                figure_width=_marker("WIDTH"),
                grid=_marker("GRID"),
                legend_location=_marker("LEGEND-LOCATION"),
                legend_visible=_marker("LEGEND-VISIBLE"),
                plot_selector=_marker("PLOT-SELECTOR"),
                reload=_marker("RELOAD"),
                save=_marker("SAVE"),
                series_styles=_marker("SERIES"),
                title=_marker("TITLE"),
                xlabel=_marker("XLABEL"),
                xlim=_marker("XLIM"),
                xscale=_marker("XSCALE"),
                ylabel=_marker("YLABEL"),
                ylim=_marker("YLIM"),
                yscale=_marker("YSCALE"),
            ),
        )

        self.assertIn("Edit one plot", panel.text)
        self.assertIn("Signal over time", panel.text)
        self.assertIn("Visual controls", panel.text)
        self.assertIn("Unsaved visual changes", panel.text)
        self.assertIn("SAVE-CONFIRM", panel.text)
        self.assertIn("data:image/svg+xml;base64", panel.text)

    def test_plot_editor_renders_condition_controls_and_legacy_notice(self):
        state = PlotEditorState(
            error=None,
            plot=SimpleNamespace(
                title="Signal",
                recipe={},
                identity=SimpleNamespace(output_stem="lum", plot_key="01_signal"),
            ),
            plot_count=1,
            preview=None,
            save_error=None,
            save_message=None,
        )
        controls = PlotEditorControls(
            confirm_save=_marker("SAVE-CONFIRM"), figure_height=_marker("HEIGHT"),
            figure_width=_marker("WIDTH"), grid=_marker("GRID"),
            legend_location=_marker("LEGEND-LOCATION"), legend_visible=_marker("LEGEND-VISIBLE"),
            plot_selector=_marker("PLOT-SELECTOR"), reload=_marker("RELOAD"), save=_marker("SAVE"),
            series_styles=_marker("SERIES"), title=_marker("TITLE"), xlabel=_marker("XLABEL"),
            xlim=_marker("XLIM"), xscale=_marker("XSCALE"), ylabel=_marker("YLABEL"),
            ylim=_marker("YLIM"), yscale=_marker("YSCALE"),
            condition_select_all=_marker("SELECT-ALL"), condition_clear_all=_marker("CLEAR-ALL"),
            condition_table=_marker("CONDITIONS"), auto_fit_conditions=_marker("AUTO-FIT"),
            legend_label_fields=_marker("LEGEND-FIELDS"),
            font_sizes=SimpleNamespace(elements={name: _marker("FONT-SIZES") for name in
                ("title_fontsize", "legend_fontsize", "x_label_fontsize", "x_tick_fontsize", "y_label_fontsize", "y_tick_fontsize", "data_value_fontsize")}),
            history=_marker("UNDO-REDO"), condition_presets=_marker("CONDITION-PRESETS"),
            standard_error_visible=_marker("ERROR-TOGGLE"),
            line_width=_marker("LINE-WIDTH"),
        )
        self.assertIn("SELECT-ALL", render_plot_editor(state, controls).text)
        text_controls = replace(controls, section=SimpleNamespace(value="Title & legend"))
        self.assertIn("LEGEND-FIELDS", render_plot_editor(state, text_controls).text)
        self.assertIn("FONT-SIZES", render_plot_editor(state, text_controls).text)
        self.assertIn("UNDO-REDO", render_plot_editor(state, controls).text)
        self.assertIn("CONDITION-PRESETS", render_plot_editor(state, controls).text)
        panel_text = render_plot_editor(state, controls).text
        appearance = render_plot_editor(state, replace(controls, section=SimpleNamespace(value="Appearance"), batch_appearance=_marker("BATCH-STYLE"))).text
        self.assertIn("ERROR-TOGGLE", appearance)
        self.assertIn("LINE-WIDTH", appearance)
        self.assertIn("BATCH-STYLE", appearance)
        self.assertNotIn("CONDITION-PRESETS", appearance)
        invalid = PlotEditorState(**{**state.__dict__, "input_warning": "Light intervals must be JSON"})
        for section, label in (("Title & legend", "TITLE"), ("Axes", "XLIM"), ("Transfer & advanced", "SERIES")):
            invalid_panel = render_plot_editor(invalid, replace(controls, section=SimpleNamespace(value=section))).text
            for text in (label, "SAVE-CONFIRM", "Light intervals must be JSON", "last valid version"):
                self.assertIn(text, invalid_panel)
        legacy = PlotEditorState(**{**state.__dict__, "condition_filter_message": "Rerun Plotting"})
        self.assertIn("Rerun Plotting", render_plot_editor(legacy, controls).text)

    def test_plot_editor_explains_explicit_stale_iteration_recreation(self):
        state = PlotEditorState(
            error=None,
            plot=SimpleNamespace(
                title="Signal",
                recipe={},
                identity=SimpleNamespace(output_stem="lum", plot_key="01_signal"),
            ),
            plot_count=1,
            preview=None,
            recreation_source=SimpleNamespace(
                iteration="v1",
                baseline_id="b-old",
                stale=True,
                title="Signal",
                artifact_path="/tmp/old.svg",
            ),
            save_error=None,
            save_message=None,
        )
        controls = PlotEditorControls(
            confirm_save=_marker("SAVE-CONFIRM"), figure_height=_marker("HEIGHT"),
            figure_width=_marker("WIDTH"), grid=_marker("GRID"),
            legend_location=_marker("LEGEND-LOCATION"), legend_visible=_marker("LEGEND-VISIBLE"),
            plot_selector=_marker("PLOT-SELECTOR"), recreation_selector=_marker("STALE-SELECTOR"),
            reload=_marker("RELOAD"), save=_marker("SAVE"), series_styles=_marker("SERIES"),
            title=_marker("TITLE"), xlabel=_marker("XLABEL"), xlim=_marker("XLIM"),
            xscale=_marker("XSCALE"), ylabel=_marker("YLABEL"), ylim=_marker("YLIM"), yscale=_marker("YSCALE"),
        )

        panel = render_plot_editor(state, controls)

        self.assertIn("STALE-SELECTOR", panel.text)
        self.assertIn("Reviewing saved `v1`", panel.text)
        self.assertIn("never changes the old artifact", panel.text)

    @patch("functions.main_hub.views.plot_editor.master_visual_override_json", return_value="{}")
    def test_plot_editor_places_stale_preview_below_live_preview_in_accordion(self, _json):
        state = PlotEditorState(
            error=None,
            plot=SimpleNamespace(
                title="Signal",
                recipe={},
                identity=SimpleNamespace(output_stem="lum", plot_key="01_signal"),
            ),
            plot_count=1,
            preview=SimpleNamespace(
                changed=True,
                svg='<svg xmlns="http://www.w3.org/2000/svg"></svg>',
                overrides={},
            ),
            recreation_source=SimpleNamespace(
                iteration="v2",
                baseline_id="b-old",
                title="Signal",
                artifact_path="/tmp/old.svg",
            ),
            save_error=None,
            save_message=None,
        )
        controls = PlotEditorControls(
            confirm_save=_marker("SAVE-CONFIRM"), figure_height=_marker("HEIGHT"),
            figure_width=_marker("WIDTH"), grid=_marker("GRID"),
            legend_location=_marker("LEGEND-LOCATION"), legend_visible=_marker("LEGEND-VISIBLE"),
            plot_selector=_marker("PLOT-SELECTOR"), reload=_marker("RELOAD"), save=_marker("SAVE"),
            series_styles=_marker("SERIES"), title=_marker("TITLE"), xlabel=_marker("XLABEL"),
            xlim=_marker("XLIM"), xscale=_marker("XSCALE"), ylabel=_marker("YLABEL"),
            ylim=_marker("YLIM"), yscale=_marker("YSCALE"),
        )

        panel = render_plot_editor(state, controls)

        self.assertIn("Live preview", panel.text)
        self.assertIn("Previous saved", panel.text)
        self.assertIn("v2", panel.text)
        self.assertLess(panel.text.index("Live preview"), panel.text.index("Previous saved"))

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
