import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from functions.main_hub.interactive_curve_fit import (
    load_curve_fit_catalog, load_curve_fit_series, calculate_curve_fit,
    snap_curve_fit_time_selection, CurveFitCatalogError,
)
from functions.main_hub.interactive_fit_records import save_interactive_fit_record
from functions.main_hub.views.interactive_curve_fit import (
    build_fitted_time_series_figure,
    build_time_series_figure,
)
from functions.parameter_series import parameter_series_frame
from functions.experiment_records.interactive_fit_evidence import list_interactive_fit_records, export_interactive_fit


def response_frames():
    records = []
    for time in (0.0, 1.0):
        for light in (0.0, 100.0):
            for x in (0.0, 0.25, 0.5, 1.0):
                records.append(dict(
                    condition="strain", reporter=None, selection="kan", parameter_1="OD600",
                    parameter_1_units="AU", parameter_1_value=x, parameter_2="Light",
                    parameter_2_units="%", parameter_2_value=light, control="experimental",
                    reference="fold", time=time, unique_label=f"strain-{x}-{light}",
                    mean_OD600=2*x+1+light+time, std_OD600=0.01,
                    OD600=2*x+1+light+time, condition_reporter="strain", count=3,
                ))
    grouped = pd.DataFrame(records)
    final = pd.concat([grouped.assign(replicate=i) for i in (1, 2, 3)], ignore_index=True)
    return grouped, final


class ParameterResponseTests(unittest.TestCase):
    def test_parameter_fit_groups_fixed_time_and_parameter2_and_saves_axis(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / "260929_test_r1"
            (run / "results").mkdir(parents=True)
            (run / "master_config.yaml").write_text("{}")
            grouped, final = response_frames()
            with pd.ExcelWriter(run / "results/final_data.xlsx") as writer:
                grouped.to_excel(writer, sheet_name="grouped_df", index=False)
                final.to_excel(writer, sheet_name="final_combined_df", index=False)
            catalog = load_curve_fit_catalog(run, x_column="parameter_1_value")
            self.assertEqual(len(catalog.conditions), 4)
            condition = catalog.conditions[0]
            output = catalog.outputs[0]
            series = load_curve_fit_series(catalog, condition_id=condition.id, output_id=output.id)
            self.assertEqual(series.aggregate_timepoints, (0, 0.25, 0.5, 1))
            self.assertEqual(len(series.replicate_values), 12)
            selection = snap_curve_fit_time_selection(series, None)
            fit = calculate_curve_fit(series, selection, fit_family="linear")
            self.assertTrue(fit.succeeded)
            self.assertAlmostEqual(fit.fit_result["m"], 2)
            self.assertAlmostEqual(fit.fit_result["b"], 1)
            figure = build_time_series_figure(series, condition=condition, output=output)
            self.assertEqual(figure.layout.xaxis.title.text, "OD600 (AU)")
            edited = build_fitted_time_series_figure(
                series, fit, condition=condition, output=output,
                title="Edited response", x_axis_label="Dose (AU)", y_axis_label="Relative RLU (%)",
            )
            self.assertEqual(edited.layout.title.text, "Edited response")
            self.assertEqual(edited.layout.xaxis.title.text, "Dose (AU)")
            self.assertEqual(edited.layout.yaxis.title.text, "Relative RLU (%)")
            self.assertEqual(edited.layout.legend.x, 0.99)
            self.assertIn("m =", edited.layout.legend.title.text)
            saved = save_interactive_fit_record(catalog, fit, selection)
            self.assertEqual(saved.payload["source"]["x_column"], "parameter_1_value")
            self.assertEqual(saved.payload["chart_settings"]["x_axis"], "OD600 (AU)")
            record = list_interactive_fit_records(run)[0]
            from functions.main_hub.interactive_fit_reload import interactive_fit_defaults, restored_fit_computation
            self.assertEqual(interactive_fit_defaults(record)["x_column"], "parameter_1_value")
            restored = restored_fit_computation(record, catalog, series, selection, fit_family="linear", rationale="")
            self.assertEqual(restored.curve_values, fit.curve_values)
            updated = save_interactive_fit_record(catalog, fit, selection, update_record=record)
            self.assertEqual(updated.id, "IF01")
            self.assertEqual(updated.payload["revision"], 2)
            exported = export_interactive_fit(run, record, output_format="svg")
            self.assertIn("OD600 (AU)", (run / exported.relative_path).read_text())
            # Legacy mode still isolates each concentration and varies time.
            legacy = load_curve_fit_catalog(run)
            self.assertEqual(len(legacy.conditions), 8)
            self.assertEqual(legacy.availability[0].timepoints, (0, 1))

    def test_metadata_and_numeric_x_are_preserved_without_mutating_input(self):
        grouped, _ = response_frames()
        original = grouped.copy(deep=True)
        prepared = parameter_series_frame(grouped)
        pd.testing.assert_frame_equal(grouped, original)
        self.assertEqual(prepared.unique_label.nunique(), 4)
        self.assertEqual(prepared._source_condition_id.tolist(), original.unique_label.tolist())

    def test_bars_use_shared_renderer_for_every_readout_and_time(self):
        from functions.plotting.MIC_graph import plot_mic_graph
        grouped, final = response_frames()
        for frame in (grouped, final):
            frame["mean_GFP"] = frame.mean_OD600 * 10
            frame["std_GFP"] = 0.1
            frame["GFP"] = frame.OD600 * 10
        config = {"bar_plot": {}, "line_plot": {"legend": {"value": False}}, "_export_pdf": False}
        with tempfile.TemporaryDirectory() as tmp, patch("functions.plotting.MIC_graph.build_color_mapping", return_value=({}, [], [])), patch("functions.plotting.MIC_graph.resolve_color", return_value="blue"), patch("functions.plotting.MIC_graph.plot_bar_graph") as bars, patch("functions.plotting.MIC_graph.save_figure_pdf_and_svg") as save:
            plot_mic_graph(grouped, final, tmp, ["OD600", "GFP"], [], config)
            self.assertEqual(save.call_count, 4)
            self.assertEqual(bars.call_count, 4)
            self.assertEqual([call.args[3] for call in bars.call_args_list], [["OD600"], ["GFP"], ["OD600"], ["GFP"]])
            self.assertTrue(all(call.args[0].time.nunique() == 1 for call in bars.call_args_list))

    def test_parameter_response_captures_its_actual_legend_identities(self):
        from functions.plotting.MIC_graph import plot_mic_graph
        from functions.plotting.legend_labels import PARAMETER_RESPONSE_LEGEND_FIELDS
        from functions.plotting.plot_recipes import recipe_from_matplotlib, set_plot_recipe_context
        from functions.main_hub.plot_recipe_adapter import render_plot_recipe
        import matplotlib.pyplot as plt
        grouped, final = response_frames()
        recipes = []
        def capture(*args, recipe_context, **kwargs):
            figure = plt.gcf()
            set_plot_recipe_context(figure, recipe_context)
            recipes.append(recipe_from_matplotlib(figure, plot_key="01_response"))
        config = {"include_bar_plots": False, "line_plot": {"legend": {"value": True}}, "_export_pdf": False}
        with tempfile.TemporaryDirectory() as tmp, patch("functions.plotting.MIC_graph.build_color_mapping", return_value=({}, [], [])), patch("functions.plotting.MIC_graph.resolve_color", return_value="blue"), patch("functions.plotting.MIC_graph.save_figure_pdf_and_svg", side_effect=capture):
            plot_mic_graph(grouped, final, tmp, ["OD600"], [], config)
        for recipe in recipes:
            self.assertEqual(recipe["axes"]["legend"]["identity_fields"], list(PARAMETER_RESPONSE_LEGEND_FIELDS))
            self.assertTrue(all(item["condition_ids"] for item in recipe["axes"]["legend"]["items"]))
            render = render_plot_recipe(recipe, {"legend_identity_fields": {"selection": True, "reference": True}})
            self.assertTrue(render.figure.axes[0].get_legend().get_texts())
            render.figure.clear()


if __name__ == "__main__":
    unittest.main()
