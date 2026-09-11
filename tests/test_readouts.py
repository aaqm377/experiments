from __future__ import annotations

import tempfile
import unittest

import pandas as pd

from functions.df_transform.data_transform import df_transform_data
from functions.data_analysis.curve_fit import _candidate_target_columns
from functions.readouts import order_readouts_by_od, order_wavelength_payload


class ReadoutOrderingTests(unittest.TestCase):
    def test_od600_or_od700_becomes_the_normalization_denominator(self):
        self.assertEqual(
            order_readouts_by_od(["Luminescence", "OD600"]),
            ["OD600", "Luminescence"],
        )
        self.assertEqual(
            order_readouts_by_od(["GFP", "OD700"]),
            ["OD700", "GFP"],
        )
        self.assertEqual(
            order_readouts_by_od(["Luminescence", "GFP"]),
            ["Luminescence", "GFP"],
        )

    def test_mixed_payload_orders_each_source_independently(self):
        payload = {
            "snap": ["Luminescence", "OD600"],
            "time": ["RFP", "OD700"],
        }

        self.assertEqual(
            order_wavelength_payload(payload),
            {
                "snap": ["OD600", "Luminescence"],
                "time": ["OD700", "RFP"],
            },
        )

    def test_implicit_curve_fit_target_prefers_a_non_od_readout(self):
        frame = pd.DataFrame(
            {
                "time": [0.0, 1.0],
                "mean_OD600": [0.2, 0.4],
                "mean_Luminescence": [10.0, 20.0],
            }
        )

        self.assertEqual(
            _candidate_target_columns({}, frame, frame)[:2],
            ["mean_Luminescence", "mean_OD600"],
        )

    def test_transform_uses_od600_when_luminescence_is_listed_first(self):
        rows = []
        for position, replicate, luminescence, od600 in (
            ("A1", 1, 100.0, 2.0),
            ("A2", 2, 150.0, 3.0),
        ):
            rows.append(
                {
                    "position": position,
                    "time": 0.0,
                    "condition": "test",
                    "reporter": "nluc",
                    "selection": "none",
                    "parameter_1": "none",
                    "parameter_1_value": 0,
                    "parameter_1_units": "",
                    "parameter_2": "none",
                    "parameter_2_value": 0,
                    "parameter_2_units": "",
                    "replicate": replicate,
                    "control": "experimental",
                    "reference": "ref",
                    "Luminescence": luminescence,
                    "OD600": od600,
                }
            )

        config = {"plotting_label": {"condition": True}}
        with tempfile.TemporaryDirectory() as tmpdir:
            grouped, final, norm_string = df_transform_data(
                tmpdir,
                pd.DataFrame(rows),
                ["Luminescence", "OD600"],
                config,
                write_output=False,
            )

        self.assertEqual(norm_string, ["Luminescence/OD600"])
        self.assertIn("Luminescence/OD600", final.columns)
        self.assertNotIn("OD600/Luminescence", final.columns)
        self.assertEqual(final["Luminescence/OD600"].tolist(), [50.0, 50.0])
        self.assertIn("mean_Luminescence/OD600", grouped.columns)

    def test_transform_marks_nonpositive_blank_corrected_od_as_missing(self):
        row = {
            "position": "A1", "time": 0.0, "condition": "test",
            "reporter": "nluc", "selection": "none", "parameter_1": "none",
            "parameter_1_value": 0, "parameter_1_units": "",
            "parameter_2": "none", "parameter_2_value": 0,
            "parameter_2_units": "", "replicate": 1,
            "control": "experimental", "reference": "ref",
            "Luminescence": 100.0, "OD600": 0.0,
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            _, final, _ = df_transform_data(
                tmpdir, pd.DataFrame([row]), ["OD600", "Luminescence"],
                {"plotting_label": {"condition": True}}, write_output=False,
            )

        self.assertTrue(pd.isna(final.loc[0, "Luminescence/OD600"]))


if __name__ == "__main__":
    unittest.main()
