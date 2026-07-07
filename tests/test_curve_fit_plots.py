from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.data_analysis.curve_fit import (
    _build_fit_curve,
    _format_fit_annotation,
    analyze_curve_fit,
    hill,
    linear,
    logarithmic,
    sinusoidal,
    single_exponential_decay,
)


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
                "A": 5.0,
                "k": 0.7,
                "C": 1.0,
                "t_half": 0.99,
            }
        )

        annotation = _format_fit_annotation(fit_result)

        self.assertTrue(annotation.startswith("y = A * exp(-k * x) + C"))
        self.assertIn("R^2 = 0.9500", annotation)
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
            pdf_path = Path(tmpdir) / "curve_fit_plots.pdf"

            self.assertTrue(pdf_path.exists())
            self.assertGreater(pdf_path.stat().st_size, 0)
            self.assertEqual(_pdf_page_count(pdf_path), 2)

        self.assertEqual(results["status"].tolist(), ["success", "success"])
        self.assertTrue((results["r_squared"] > 0.999).all())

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

            self.assertTrue((Path(tmpdir) / "curve_fit_results.xlsx").exists())
            self.assertFalse((Path(tmpdir) / "curve_fit_plots.pdf").exists())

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
            pdf_path = Path(tmpdir) / "curve_fit_plots.pdf"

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
