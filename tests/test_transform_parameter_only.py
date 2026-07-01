from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
import sys

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.df_transform.data_transform import df_transform_data


class TransformParameterOnlyTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
