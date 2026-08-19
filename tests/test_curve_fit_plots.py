from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.data_analysis.curve_fit import (
    _build_fit_curve,
    _format_fit_annotation,
    analyze_curve_fit,
    export_plot_svg,
    hill,
    linear,
    logarithmic,
    sinusoidal,
    single_exponential_decay,
)
from functions.main_hub.plot_recipe_adapter import recipe_supports_condition_filter


def _pdf_page_count(path: Path) -> int:
    content = path.read_bytes()
    return len(re.findall(rb"/Type\s*/Page\b", content))


class CurveFitPlotTests(unittest.TestCase):
    def test_fit_annotation_starts_with_family_equation(self):
        fit_result = pd.Series(
            {
                "fit_family": "single_exponential_decay",
                "status": "success",
                "r_squared": 0.95,
                "MASE": 0.25,
                "A": 5.0,
                "k": 0.7,
                "C": 1.0,
                "t_half": 0.99,
            }
        )

        annotation = _format_fit_annotation(fit_result)

        self.assertTrue(annotation.startswith("y = A * exp(-k * x) + C"))
        self.assertIn("R^2 = 0.9500", annotation)
        self.assertIn("MASE = 0.2500", annotation)
        self.assertIn("A = 5", annotation)

    def test_build_fit_curve_uses_requested_resolution_and_model(self):
        fit_result = {"A": 5.0, "k": 0.7, "C": 1.0}

        curve = _build_fit_curve(
            fit_result,
            fit_family="single_exponential_decay",
            x_min=0,
            x_max=10,
            num_points=25,
        )

        self.assertEqual(len(curve), 25)
        self.assertEqual(curve["x"].iloc[0], 0)
        self.assertEqual(curve["x"].iloc[-1], 10)
        np.testing.assert_allclose(
            curve["y"].to_numpy(),
            single_exponential_decay(curve["x"].to_numpy(), 5.0, 0.7, 1.0),
        )

    def test_analyze_curve_fit_writes_one_diagnostic_page_per_group(self):
        times = np.linspace(0, 5, 8)
        df = pd.DataFrame(
            {
                "time": list(times) + list(times),
                "signal": list(single_exponential_decay(times, 5.0, 0.7, 1.0))
                + list(single_exponential_decay(times, 3.0, 0.4, 0.5)),
                "unique_label": ["series_a"] * len(times) + ["series_b"] * len(times),
            }
        )
        config = {
            "fit_family": "single_exponential_decay",
            "analysis_target": "signal",
            "group_by": ["unique_label"],
            "plot_fits": True,
            "fit_plot_points": 40,
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            results = analyze_curve_fit(df, df, tmpdir, [], [], config)
            analysis_path = Path(tmpdir) / "analysis"
            pdf_path = analysis_path / "curve_fit_plots.pdf"
            svg_paths = sorted((analysis_path / "svg" / "curve_fit_plots").glob("*.svg"))
            index_path = analysis_path / "svg" / "curve_fit_plots" / "plot_index.json"

            self.assertTrue(analysis_path.exists())
            self.assertTrue(pdf_path.exists())
            self.assertGreater(pdf_path.stat().st_size, 0)
            self.assertEqual(_pdf_page_count(pdf_path), 2)
            self.assertEqual(len(svg_paths), 0)
            plot_index = json.loads(index_path.read_text(encoding="utf-8"))
            self.assertEqual(len(plot_index["plots"]), 2)
            self.assertEqual(
                plot_index["producer"],
                {"stage": "data_analysis", "module": "curve_fit"},
            )
            selected = plot_index["plots"][0]
            self.assertEqual(selected["recipe"]["source"]["plot_family"], "curve_fit")
            self.assertEqual(
                selected["recipe"]["source"]["recompute_controls"]["fit_model"],
                "data_analysis",
            )
            self.assertTrue(recipe_supports_condition_filter(selected["recipe"]))
            generated = export_plot_svg(tmpdir, config, selected["key"])
            self.assertEqual(generated.name, selected["svg_filename"])
            self.assertEqual(len(list(generated.parent.glob("*.svg"))), 1)

        self.assertEqual(results["status"].tolist(), ["success", "success"])
        self.assertTrue((results["r_squared"] > 0.999).all())
        self.assertIn("MASE", results.columns)
        self.assertTrue((results["MASE"] < 1e-6).all())

    def test_analyze_curve_fit_plots_input_standard_deviation_when_available(self):
        times = np.linspace(0, 5, 8)
        std_values = np.linspace(0.05, 0.2, len(times))
        df = pd.DataFrame(
            {
                "time": times,
                "mean_signal": single_exponential_decay(times, 5.0, 0.7, 1.0),
                "std_signal": std_values,
                "unique_label": ["series_a"] * len(times),
            }
        )
        config = {
            "fit_family": "single_exponential_decay",
            "analysis_target": "mean_signal",
            "group_by": ["unique_label"],
            "plot_fits": True,
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("matplotlib.axes.Axes.errorbar", autospec=True) as errorbar:
                analyze_curve_fit(df, df, tmpdir, [], [], config)
            fit_input = pd.read_excel(Path(tmpdir) / "analysis" / "curve_fit_results.xlsx", sheet_name="fit_input")

        self.assertIn("std_signal", fit_input.columns)
        errorbar.assert_called_once()
        np.testing.assert_allclose(errorbar.call_args.kwargs["yerr"].to_numpy(), std_values)
        self.assertEqual(errorbar.call_args.kwargs["label"], "Input SD")

    def test_single_exponential_decay_constrains_baseline_to_nonnegative_values(self):
        times = np.linspace(0, 4, 97)
        signal = 1171.275 * np.exp(-0.240336 * times)
        signal += 35 * np.sin(times * 4)
        df = pd.DataFrame(
            {
                "time": times,
                "signal": signal,
                "unique_label": ["series_a"] * len(times),
            }
        )
        config = {
            "fit_family": "single_exponential_decay",
            "analysis_target": "signal",
            "group_by": ["unique_label"],
            "plot_fits": False,
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            results = analyze_curve_fit(df, df, tmpdir, [], [], config)

        self.assertEqual(results["status"].tolist(), ["success"])
        self.assertGreaterEqual(results["C"].iloc[0], 0)
        self.assertLess(results["t_half"].iloc[0], 10)

    def test_analyze_curve_fit_writes_rows_and_pages_for_multiple_targets(self):
        times = np.linspace(0, 5, 8)
        df = pd.DataFrame(
            {
                "time": times,
                "signal": single_exponential_decay(times, 5.0, 0.7, 1.0),
                "signal_norm0": single_exponential_decay(times, 1.0, 0.7, 0.2),
                "unique_label": ["series_a"] * len(times),
            }
        )
        config = {
            "fit_family": "single_exponential_decay",
            "analysis_target": ["signal", "signal_norm0"],
            "group_by": ["unique_label"],
            "plot_fits": True,
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            results = analyze_curve_fit(df, df, tmpdir, [], [], config)
            fit_input = pd.read_excel(Path(tmpdir) / "analysis" / "curve_fit_results.xlsx", sheet_name="fit_input")
            pdf_path = Path(tmpdir) / "analysis" / "curve_fit_plots.pdf"

            self.assertEqual(_pdf_page_count(pdf_path), 2)

        self.assertEqual(results["y_column"].tolist(), ["signal", "signal_norm0"])
        self.assertEqual(fit_input["analysis_target"].drop_duplicates().tolist(), ["signal", "signal_norm0"])
        self.assertTrue((results["r_squared"] > 0.999).all())

    def test_nested_fit_plot_config_controls_diagnostic_output_names(self):
        times = np.linspace(0, 5, 8)
        df = pd.DataFrame(
            {
                "time": times,
                "signal": single_exponential_decay(times, 5.0, 0.7, 1.0),
                "unique_label": ["series_a"] * len(times),
            }
        )
        config = {
            "fit_family": "single_exponential_decay",
            "analysis_target": "signal",
            "group_by": ["unique_label"],
            "plot_fits": True,
            "fit_plot": {
                "output_stem": "custom_curve_fit",
                "points": 12,
                "figsize": [8, 4],
                "input": {"color": "#111111", "size": 20},
                "fit": {"color": "#3366aa", "linewidth": 1.5},
                "legend": {"value": True, "loc": "upper right"},
            },
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            analyze_curve_fit(df, df, tmpdir, [], [], config)
            analysis_path = Path(tmpdir) / "analysis"
            pdf_path = analysis_path / "custom_curve_fit.pdf"
            svg_paths = sorted((analysis_path / "svg" / "custom_curve_fit").glob("*.svg"))
            index_path = analysis_path / "svg" / "custom_curve_fit" / "plot_index.json"

            self.assertTrue(pdf_path.exists())
            self.assertEqual(_pdf_page_count(pdf_path), 1)
            self.assertEqual(len(svg_paths), 0)
            self.assertTrue(index_path.is_file())

    def test_mase_scales_fit_error_against_naive_step_error(self):
        times = np.arange(4, dtype=float)
        y = np.array([1.0, 3.0, 7.0, 13.0])
        df = pd.DataFrame(
            {
                "time": times,
                "signal": y,
                "unique_label": ["series_a"] * len(times),
            }
        )
        config = {
            "fit_family": "linear",
            "analysis_target": "signal",
            "group_by": ["unique_label"],
            "plot_fits": False,
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            results = analyze_curve_fit(df, df, tmpdir, [], [], config)

        fitted = linear(times, results["m"].iloc[0], results["b"].iloc[0])
        expected_mase = np.mean(np.abs(y - fitted)) / np.mean(np.abs(np.diff(y)))
        self.assertAlmostEqual(results["MASE"].iloc[0], expected_mase)

    def test_plot_fits_false_skips_diagnostic_pdf(self):
        times = np.linspace(0, 5, 8)
        df = pd.DataFrame(
            {
                "time": times,
                "signal": single_exponential_decay(times, 5.0, 0.7, 1.0),
                "unique_label": ["series_a"] * len(times),
            }
        )
        config = {
            "fit_family": "single_exponential_decay",
            "analysis_target": "signal",
            "group_by": ["unique_label"],
            "plot_fits": False,
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            analyze_curve_fit(df, df, tmpdir, [], [], config)

            self.assertTrue((Path(tmpdir) / "analysis" / "curve_fit_results.xlsx").exists())
            self.assertFalse((Path(tmpdir) / "analysis" / "curve_fit_plots.pdf").exists())

    def test_failed_fit_still_writes_data_only_diagnostic_page(self):
        df = pd.DataFrame(
            {
                "time": [0.0, 1.0],
                "signal": [5.0, 3.0],
                "unique_label": ["short_series", "short_series"],
            }
        )
        config = {
            "fit_family": "single_exponential_decay",
            "analysis_target": "signal",
            "group_by": ["unique_label"],
            "plot_fits": True,
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            results = analyze_curve_fit(df, df, tmpdir, [], [], config)
            pdf_path = Path(tmpdir) / "analysis" / "curve_fit_plots.pdf"

            self.assertTrue(pdf_path.exists())
            self.assertEqual(_pdf_page_count(pdf_path), 1)

        self.assertEqual(results["status"].tolist(), ["failed"])
        self.assertIn("at least 3 data points", results["message"].iloc[0])

    def test_registered_fit_families_run_through_analyze_curve_fit(self):
        cases = [
            ("linear", np.linspace(0, 5, 8), linear, (2.5, 1.0), {"m": 2.5, "b": 1.0}),
            ("logarithmic", np.linspace(1, 8, 8), logarithmic, (3.0, 0.5), {"A": 3.0, "B": 0.5}),
            ("hill", np.linspace(0, 10, 12), hill, (0.2, 5.0, 3.0, 1.5), {"bottom": 0.2, "top": 5.0}),
            (
                "sinusoidal",
                np.linspace(0, 2 * np.pi, 24),
                sinusoidal,
                (2.0, 1.0, 0.25, 0.5),
                {"amplitude": 2.0, "offset": 0.5},
            ),
        ]

        for fit_family, x_values, model, params, expected_params in cases:
            with self.subTest(fit_family=fit_family):
                df = pd.DataFrame(
                    {
                        "time": x_values,
                        "signal": model(x_values, *params),
                        "unique_label": [fit_family] * len(x_values),
                    }
                )
                config = {
                    "fit_family": fit_family,
                    "analysis_target": "signal",
                    "group_by": ["unique_label"],
                    "plot_fits": False,
                }

                with tempfile.TemporaryDirectory() as tmpdir:
                    results = analyze_curve_fit(df, df, tmpdir, [], [], config)

                self.assertEqual(results["status"].tolist(), ["success"])
                self.assertGreater(results["r_squared"].iloc[0], 0.999)
                for param_name, expected_value in expected_params.items():
                    self.assertAlmostEqual(results[param_name].iloc[0], expected_value, places=3)

    def test_logarithmic_fit_rejects_nonpositive_x_values(self):
        df = pd.DataFrame(
            {
                "time": [0.0, 1.0, 2.0],
                "signal": [1.0, 2.0, 3.0],
                "unique_label": ["bad_log"] * 3,
            }
        )
        config = {
            "fit_family": "logarithmic",
            "analysis_target": "signal",
            "group_by": ["unique_label"],
            "plot_fits": False,
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            results = analyze_curve_fit(df, df, tmpdir, [], [], config)

        self.assertEqual(results["status"].tolist(), ["failed"])
        self.assertIn("greater than 0", results["message"].iloc[0])


if __name__ == "__main__":
    unittest.main()
