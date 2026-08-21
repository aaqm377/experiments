from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from functions.main_hub.interactive_curve_fit import (
    CurveFitCatalogError,
    calculate_curve_fit,
    curve_fit_catalog_readiness,
    fit_model_assumption,
    load_curve_fit_catalog,
    load_curve_fit_series,
    plotly_x_range,
    snap_curve_fit_time_selection,
)


class InteractiveCurveFitCatalogTests(unittest.TestCase):
    def _write_standard_time_series(self, run: Path) -> None:
        results = run / "results"
        results.mkdir(parents=True)
        grouped = pd.DataFrame(
            {
                "time": [0.0, 1.0, 2.0, 0.0, 1.0, 2.0],
                "unique_label": ["control\nreporter", "control\nreporter", "control\nreporter", "treated\nreporter", "treated\nreporter", "treated\nreporter"],
                "mean_Luminescence": [10.0, 8.0, 5.0, 11.0, 9.0, 6.0],
                "std_Luminescence": [0.3, 0.2, 0.4, 0.2, 0.3, 0.3],
                "mean_Luminescence_norm0": [1.0, 0.8, 0.5, 1.0, 0.82, 0.55],
                "std_Luminescence_norm0": [0.03, 0.02, 0.04, 0.02, 0.03, 0.03],
                "mean_missing_replicates": [1.0, 2.0, 3.0, 2.0, 3.0, 4.0],
            }
        )
        final = pd.DataFrame(
            {
                "time": [0.0, 1.0, 2.0, 0.0, 1.0, 2.0],
                "unique_label": ["control\nreporter", "control\nreporter", "control\nreporter", "treated\nreporter", "treated\nreporter", "treated\nreporter"],
                "Luminescence": [10.0, 8.0, 5.0, 11.0, 9.0, 6.0],
                "Luminescence_norm0": [1.0, 0.8, 0.5, 1.0, 0.82, 0.55],
            }
        )
        with pd.ExcelWriter(results / "final_data.xlsx") as writer:
            grouped.to_excel(writer, sheet_name="grouped_df", index=False)
            final.to_excel(writer, sheet_name="final_combined_df", index=False)

    def test_catalog_lists_stable_conditions_and_labeled_outputs(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            run = Path(temp_dir) / "260821_fit_catalog_r1"
            self._write_standard_time_series(run)

            catalog = load_curve_fit_catalog(run)

        self.assertEqual(catalog.source_name, "time")
        self.assertEqual([item.id for item in catalog.conditions], ["control\nreporter", "treated\nreporter"])
        raw = catalog.output("time:mean_Luminescence")
        normalized = catalog.output("time:mean_Luminescence_norm0")
        missing = catalog.output("time:mean_missing_replicates")
        self.assertIsNotNone(raw)
        self.assertEqual(raw.replicate_column, "Luminescence")
        self.assertEqual(raw.std_column, "std_Luminescence")
        self.assertIn("Raw pipeline output", raw.label)
        self.assertIn("mean_Luminescence", raw.label)
        self.assertIsNotNone(normalized)
        self.assertEqual(normalized.normalization, "Time-zero normalized")
        self.assertIn("mean_Luminescence_norm0", normalized.label)
        self.assertFalse(missing.compatible)
        self.assertIn("mean_missing_replicates", " ".join(catalog.warnings))

    def test_readiness_reports_model_and_selected_timepoint_constraints(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            run = Path(temp_dir) / "260821_fit_readiness_r1"
            self._write_standard_time_series(run)
            catalog = load_curve_fit_catalog(run)

        condition_id = "control\nreporter"
        output_id = "time:mean_Luminescence"
        linear = curve_fit_catalog_readiness(
            catalog,
            condition_id=condition_id,
            output_id=output_id,
            fit_family="line",
        )
        logarithmic = curve_fit_catalog_readiness(
            catalog,
            condition_id=condition_id,
            output_id=output_id,
            fit_family="logarithmic",
        )
        short_hill = curve_fit_catalog_readiness(
            catalog,
            condition_id=condition_id,
            output_id=output_id,
            fit_family="hill",
        )
        unmeasured = curve_fit_catalog_readiness(
            catalog,
            condition_id=condition_id,
            output_id=output_id,
            fit_family="linear",
            timepoints=[0.0, 1.5],
        )

        self.assertTrue(linear.compatible)
        self.assertEqual(linear.fit_family, "linear")
        self.assertIn("Model assumption", linear.message)
        self.assertIn("straight-line", fit_model_assumption("linear"))
        self.assertFalse(logarithmic.compatible)
        self.assertIn("greater than 0", logarithmic.message)
        self.assertFalse(short_hill.compatible)
        self.assertIn("at least 4", short_hill.message)
        self.assertFalse(unmeasured.compatible)
        self.assertIn("not measured", unmeasured.message)

    def test_catalog_prefers_explicit_mixed_time_sheets(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            run = Path(temp_dir) / "260821_mixed_fit_catalog_r1"
            results = run / "results"
            results.mkdir(parents=True)
            grouped = pd.DataFrame(
                {
                    "time": [0.0, 1.0],
                    "unique_label": ["time condition", "time condition"],
                    "mean_signal": [1.0, 2.0],
                }
            )
            final = pd.DataFrame(
                {
                    "time": [0.0, 1.0],
                    "unique_label": ["time condition", "time condition"],
                    "signal": [1.0, 2.0],
                }
            )
            snap = grouped.assign(mean_signal=99.0)
            with pd.ExcelWriter(results / "final_data.xlsx") as writer:
                snap.to_excel(writer, sheet_name="snap_grouped_df", index=False)
                snap.to_excel(writer, sheet_name="snap_final_combined_df", index=False)
                grouped.to_excel(writer, sheet_name="time_grouped_df", index=False)
                final.to_excel(writer, sheet_name="time_final_combined_df", index=False)

            catalog = load_curve_fit_catalog(run)

        self.assertEqual(catalog.grouped_sheet, "time_grouped_df")
        self.assertEqual(catalog.final_sheet, "time_final_combined_df")
        self.assertEqual(catalog.outputs[0].aggregate_column, "mean_signal")

    def test_catalog_requires_persisted_finalized_time_series(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            run = Path(temp_dir) / "260821_no_final_r1"
            run.mkdir()

            with self.assertRaisesRegex(CurveFitCatalogError, "final_data.xlsx"):
                load_curve_fit_catalog(run)

    def test_series_loads_replicates_and_snaps_a_horizontal_brush(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            run = Path(temp_dir) / "260821_fit_series_r1"
            self._write_standard_time_series(run)
            catalog = load_curve_fit_catalog(run)
            series = load_curve_fit_series(
                catalog,
                condition_id="control\nreporter",
                output_id="time:mean_Luminescence",
            )

        self.assertEqual(series.aggregate_timepoints, (0.0, 1.0, 2.0))
        self.assertEqual(series.aggregate_values, (10.0, 8.0, 5.0))
        self.assertEqual(series.standard_deviations, (0.3, 0.2, 0.4))
        self.assertEqual(series.replicate_timepoints, (0.0, 1.0, 2.0))
        self.assertEqual(plotly_x_range({"x": [0.2, 1.8]}), (0.2, 1.8))
        self.assertIsNone(plotly_x_range({"y": [0.2, 1.8]}))
        self.assertEqual(
            snap_curve_fit_time_selection(series, (0.2, 1.8)).timepoints,
            (1.0,),
        )
        self.assertEqual(
            snap_curve_fit_time_selection(series, None).timepoints,
            (0.0, 1.0, 2.0),
        )

    def test_calculation_uses_only_selected_aggregate_points_and_range(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            run = Path(temp_dir) / "260821_fit_calculation_r1"
            self._write_standard_time_series(run)
            catalog = load_curve_fit_catalog(run)
            series = load_curve_fit_series(
                catalog,
                condition_id="control\nreporter",
                output_id="time:mean_Luminescence",
            )

        selection = snap_curve_fit_time_selection(series, (1.0, 2.0))
        computation = calculate_curve_fit(
            series,
            selection,
            fit_family="linear",
            rationale="The response is stable after the initial transition.",
        )

        self.assertTrue(computation.succeeded)
        self.assertEqual(computation.timepoints, (1.0, 2.0))
        self.assertEqual(computation.aggregate_values, (8.0, 5.0))
        self.assertEqual(computation.standard_deviations, (0.2, 0.4))
        self.assertEqual(computation.fit_result["n_points"], 2)
        self.assertAlmostEqual(computation.fit_result["m"], -3.0)
        self.assertAlmostEqual(computation.fit_result["b"], 11.0)
        self.assertEqual(computation.curve_timepoints[0], 1.0)
        self.assertEqual(computation.curve_timepoints[-1], 2.0)
        self.assertEqual(
            computation.rationale,
            "The response is stable after the initial transition.",
        )

    def test_calculation_returns_model_domain_error_without_writing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            run = Path(temp_dir) / "260821_fit_calculation_error_r1"
            self._write_standard_time_series(run)
            catalog = load_curve_fit_catalog(run)
            series = load_curve_fit_series(
                catalog,
                condition_id="control\nreporter",
                output_id="time:mean_Luminescence",
            )

        computation = calculate_curve_fit(
            series,
            snap_curve_fit_time_selection(series, None),
            fit_family="logarithmic",
        )

        self.assertFalse(computation.succeeded)
        self.assertIn("greater than 0", computation.error)
        self.assertEqual(computation.curve_timepoints, ())

    def test_calculation_explains_convergence_failure(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            run = Path(temp_dir) / "260821_fit_convergence_error_r1"
            self._write_standard_time_series(run)
            catalog = load_curve_fit_catalog(run)
            series = load_curve_fit_series(
                catalog,
                condition_id="control\nreporter",
                output_id="time:mean_Luminescence",
            )

        with patch(
            "functions.main_hub.interactive_curve_fit.fit_model_family",
            side_effect=RuntimeError("maximum function evaluations exceeded"),
        ):
            computation = calculate_curve_fit(
                series,
                snap_curve_fit_time_selection(series, None),
                fit_family="linear",
            )

        self.assertFalse(computation.succeeded)
        self.assertIn("could not converge", computation.error)
        self.assertIn("different time interval", computation.error)


if __name__ == "__main__":
    unittest.main()
