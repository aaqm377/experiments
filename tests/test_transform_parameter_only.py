from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
import sys

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.df_transform.data_transform import df_transform_data


class TransformParameterOnlyTests(unittest.TestCase):
    def test_matching_wells_from_distinct_readout_plates_stay_separate(self):
        metadata = {"position": "A1", "condition": "strain", "reporter": "nluc",
                    "selection": "none", "replicate": 1, "control": "experimental", "reference": "ref"}
        rows = [
            {**metadata, "readout_plate": plate, "time": time, "OD600": start * (1 + time)}
            for plate, start in [(1, 1.0), (2, 3.0)] for time in (0, 1)
        ]
        config = {"plotting_label": {"condition": True, "reporter": False,
                                     "condition_reporter": False, "parameter_1": False, "parameter_2": False}}
        with tempfile.TemporaryDirectory() as tmpdir:
            _, data, _ = df_transform_data(tmpdir, pd.DataFrame(rows), ["OD600"], config)

        data = data.set_index(["readout_plate", "time"])
        self.assertEqual(data["OD600"].to_dict(), {(1, 0): 1.0, (1, 1): 2.0, (2, 0): 3.0, (2, 1): 6.0})
        self.assertEqual(data["OD600_norm0"].to_dict(), {(1, 0): 1.0, (1, 1): 2.0, (2, 0): 1.0, (2, 1): 2.0})

    def test_legacy_template_columns_are_canonicalized_to_parameter_only_outputs(self):
        input_df = pd.DataFrame(
            [
                {
                    "position": "A1",
                    "time": 0,
                    "condition": "strain",
                    "reporter": "nluc",
                    "selection": "none",
                    "inducer_1": "IPTG",
                    "inducer_1_concentration": 0,
                    "inducer_1_units": "uM",
                    "inducer_2": "OD600",
                    "inducer_2_concentration": 0.1,
                    "inducer_2_units": "abs",
                    "replicate": 1,
                    "control": "experimental",
                    "reference": "ref",
                    "OD600": 1.0,
                },
                {
                    "position": "A2",
                    "time": 0,
                    "condition": "strain",
                    "reporter": "nluc",
                    "selection": "none",
                    "inducer_1": "IPTG",
                    "inducer_1_concentration": 10,
                    "inducer_1_units": "uM",
                    "inducer_2": "OD600",
                    "inducer_2_concentration": 0.2,
                    "inducer_2_units": "abs",
                    "replicate": 2,
                    "control": "experimental",
                    "reference": "sample",
                    "OD600": 2.0,
                },
            ]
        )

        config = {
            "plotting_label": {
                "condition": True,
                "reporter": False,
                "condition_reporter": False,
                "parameter_1": True,
                "parameter_2": False,
                "inducer_1": True,
            }
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            grouped_df, final_df, _ = df_transform_data(tmpdir, input_df, ["OD600"], config)

        for df in (grouped_df, final_df):
            self.assertIn("parameter_1", df.columns)
            self.assertIn("parameter_1_value", df.columns)
            self.assertIn("parameter_1_units", df.columns)
            self.assertIn("parameter_2", df.columns)
            self.assertIn("parameter_2_value", df.columns)
            self.assertIn("parameter_2_units", df.columns)

            self.assertNotIn("inducer_1", df.columns)
            self.assertNotIn("inducer_1_value", df.columns)
            self.assertNotIn("inducer_1_units", df.columns)
            self.assertNotIn("inducer_1_concentration", df.columns)
            self.assertNotIn("inducer_2", df.columns)
            self.assertNotIn("inducer_2_value", df.columns)
            self.assertNotIn("inducer_2_units", df.columns)
            self.assertNotIn("inducer_2_concentration", df.columns)
            self.assertNotIn("parameter_1_concentration", df.columns)
            self.assertNotIn("parameter_2_concentration", df.columns)

    def test_parameter_alias_values_populate_unique_and_plotting_labels(self):
        input_df = pd.DataFrame(
            [
                {
                    "position": "A1",
                    "time": 0,
                    "condition": "strain",
                    "reporter": "nluc",
                    "selection": "none",
                    "parameter_1": None,
                    "parameter_1_value": None,
                    "parameter_1_units": None,
                    "parameter_2": None,
                    "parameter_2_value": None,
                    "parameter_2_units": None,
                    "inducer_1": "IPTG",
                    "inducer_1_value": 10.0,
                    "inducer_1_units": "uM",
                    "inducer_2": "Light",
                    "inducer_2_value": 2.0,
                    "inducer_2_units": "h",
                    "replicate": 1,
                    "control": "experimental",
                    "reference": "ref",
                    "OD600": 1.0,
                }
            ]
        )

        config = {
            "plotting_label": {
                "condition": False,
                "reporter": False,
                "condition_reporter": True,
                "parameter_1": True,
                "parameter_2": True,
            }
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            grouped_df, final_df, _ = df_transform_data(tmpdir, input_df, ["OD600"], config)

        expected_unique_label = "strain\nnluc\nIPTG (10uM)\nLight (2h)"
        expected_plotting_label = "strain (nluc)\nIPTG (10uM)\nLight (2h)"

        for df in (grouped_df, final_df):
            self.assertEqual(df["parameter_1"].iloc[0], "IPTG")
            self.assertEqual(df["parameter_1_value"].iloc[0], 10.0)
            self.assertEqual(df["parameter_1_units"].iloc[0], "uM")
            self.assertEqual(df["parameter_2"].iloc[0], "Light")
            self.assertEqual(df["parameter_2_value"].iloc[0], 2.0)
            self.assertEqual(df["parameter_2_units"].iloc[0], "h")
            self.assertEqual(df["unique_label"].iloc[0], expected_unique_label)
            self.assertEqual(df["plotting_label"].iloc[0], expected_plotting_label)
            self.assertNotIn("nan", df["unique_label"].iloc[0].lower())
            self.assertNotIn("nan", df["plotting_label"].iloc[0].lower())

    def test_normalization_method_init_uses_initial_value(self):
        input_df = pd.DataFrame(
            [
                {
                    "position": "A1",
                    "time": 0.0,
                    "condition": "strain",
                    "reporter": "nluc",
                    "selection": "none",
                    "parameter_1": "IPTG",
                    "parameter_1_value": 10,
                    "parameter_1_units": "uM",
                    "parameter_2": "none",
                    "parameter_2_value": 0,
                    "parameter_2_units": "",
                    "replicate": 1,
                    "control": "experimental",
                    "reference": "ref",
                    "OD600": 2.0,
                },
                {
                    "position": "A1",
                    "time": 1.0,
                    "condition": "strain",
                    "reporter": "nluc",
                    "selection": "none",
                    "parameter_1": "IPTG",
                    "parameter_1_value": 10,
                    "parameter_1_units": "uM",
                    "parameter_2": "none",
                    "parameter_2_value": 0,
                    "parameter_2_units": "",
                    "replicate": 1,
                    "control": "experimental",
                    "reference": "ref",
                    "OD600": 8.0,
                },
            ]
        )
        config = {
            "normalization": {"method": "init"},
            "plotting_label": {
                "condition": True,
                "reporter": False,
                "condition_reporter": False,
                "parameter_1": True,
                "parameter_2": False,
            },
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            _, final_df, _ = df_transform_data(tmpdir, input_df, ["OD600"], config, write_output=False)

        values = final_df.sort_values("time")["OD600_norm0"].tolist()
        self.assertEqual(values, [1.0, 4.0])

    def test_normalization_method_max_uses_series_maximum(self):
        input_df = pd.DataFrame(
            [
                {
                    "position": "A1",
                    "time": 0.0,
                    "condition": "strain",
                    "reporter": "nluc",
                    "selection": "none",
                    "parameter_1": "IPTG",
                    "parameter_1_value": 10,
                    "parameter_1_units": "uM",
                    "parameter_2": "none",
                    "parameter_2_value": 0,
                    "parameter_2_units": "",
                    "replicate": 1,
                    "control": "experimental",
                    "reference": "ref",
                    "OD600": 2.0,
                },
                {
                    "position": "A1",
                    "time": 1.0,
                    "condition": "strain",
                    "reporter": "nluc",
                    "selection": "none",
                    "parameter_1": "IPTG",
                    "parameter_1_value": 10,
                    "parameter_1_units": "uM",
                    "parameter_2": "none",
                    "parameter_2_value": 0,
                    "parameter_2_units": "",
                    "replicate": 1,
                    "control": "experimental",
                    "reference": "ref",
                    "OD600": 8.0,
                },
            ]
        )
        config = {
            "normalization": {"method": "max"},
            "plotting_label": {
                "condition": True,
                "reporter": False,
                "condition_reporter": False,
                "parameter_1": True,
                "parameter_2": False,
            },
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            _, final_df, _ = df_transform_data(tmpdir, input_df, ["OD600"], config, write_output=False)

        values = final_df.sort_values("time")["OD600_norm0"].tolist()
        self.assertEqual(values, [0.25, 1.0])


if __name__ == "__main__":
    unittest.main()
