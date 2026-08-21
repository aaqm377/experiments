from __future__ import annotations

import unittest

import numpy as np

from functions.data_analysis.fit_core import (
    build_fit_curve,
    fit_model_family,
    linear,
    logarithmic,
    resolve_fit_family,
    supported_fit_families,
)


class FitCoreTests(unittest.TestCase):
    def test_registered_families_and_aliases_are_stable(self):
        self.assertEqual(
            supported_fit_families(),
            (
                "single_exponential_decay",
                "linear",
                "logarithmic",
                "hill",
                "sinusoidal",
            ),
        )
        self.assertEqual(resolve_fit_family("line"), "linear")
        self.assertEqual(resolve_fit_family("dose_response"), "hill")
        self.assertEqual(resolve_fit_family(None), "single_exponential_decay")

    def test_fit_and_curve_use_the_same_registered_model(self):
        x_values = np.linspace(0, 5, 8)
        y_values = linear(x_values, 2.5, 1.0)

        result = fit_model_family(x_values, y_values, "linear")
        curve = build_fit_curve(result, "linear", x_min=0, x_max=5, num_points=25)

        self.assertAlmostEqual(result["m"], 2.5, places=6)
        self.assertAlmostEqual(result["b"], 1.0, places=6)
        self.assertAlmostEqual(result["r_squared"], 1.0, places=6)
        np.testing.assert_allclose(
            curve["y"].to_numpy(),
            linear(curve["x"].to_numpy(), 2.5, 1.0),
        )

    def test_domain_validation_remains_in_the_shared_core(self):
        with self.assertRaisesRegex(ValueError, "greater than 0"):
            fit_model_family(
                np.array([0.0, 1.0, 2.0]),
                logarithmic(np.array([1.0, 2.0, 3.0]), 1.0, 0.0),
                "logarithmic",
            )

    def test_minimum_point_validation_remains_in_the_shared_core(self):
        with self.assertRaisesRegex(ValueError, "at least 4 data points"):
            fit_model_family(
                np.array([0.0, 1.0, 2.0]),
                np.array([0.0, 1.0, 2.0]),
                "hill",
            )


if __name__ == "__main__":
    unittest.main()
