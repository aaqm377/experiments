from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

import pandas as pd


def _load_plotting_functions():
    root = Path(__file__).resolve().parents[1]
    module_path = root / "functions" / "plotting" / "plotting_functions.py"
    spec = importlib.util.spec_from_file_location("plotting_functions", module_path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


plotting_functions = _load_plotting_functions()


class SortControlsFirstTests(unittest.TestCase):
    def test_sorts_controls_then_inducer_1(self):
        df = pd.DataFrame(
            {
                "control": ["experimental", "negative", "experimental", "positive", "experimental", "experimental"],
                "condition_reporter": ["b", "neg", "a", "pos", "b", "a"],
                "inducer_1_concentration": [10, None, 0.1, None, 1.0, 0.5],
                "inducer_2_concentration": [None, None, None, None, None, None],
                "unique_label": ["exp10", "neg", "exp01", "pos", "exp1", "exp05"],
            }
        )

        sorted_df = plotting_functions.sort_controls_first(
            df,
            {"color_mapping": {"gradient_by": "inducer_1"}},
        )

        self.assertEqual(sorted_df["control"].tolist()[:2], ["negative", "positive"])
        self.assertEqual(sorted_df["condition_reporter"].tolist()[2:], ["a", "a", "b", "b"])
        self.assertEqual(sorted_df["inducer_1_concentration"].tolist()[2:], [0.1, 0.5, 1.0, 10.0])

    def test_sorts_controls_then_inducer_2(self):
        df = pd.DataFrame(
            {
                "Control": ["experimental", "positive", "experimental", "negative", "experimental"],
                "Condition_Reporter": ["x", "pos", "y", "neg", "z"],
                "inducer_1_concentration": [None, None, None, None, None],
                "inducer_2_concentration": [20, None, 5, None, 10],
                "unique_label": ["exp20", "pos", "exp5", "neg", "exp10"],
            }
        )

        sorted_df = plotting_functions.sort_controls_first(
            df,
            {"color_mapping": {"gradient_by": "inducer_2"}},
        )

        self.assertEqual(sorted_df["Control"].tolist()[:2], ["negative", "positive"])
        self.assertEqual(sorted_df["Condition_Reporter"].tolist()[2:], ["x", "y", "z"])
        self.assertEqual(sorted_df["inducer_2_concentration"].tolist()[2:], [20.0, 5.0, 10.0])

    def test_groups_experimental_rows_by_condition_reporter_before_concentration(self):
        df = pd.DataFrame(
            {
                "control": ["experimental", "experimental", "experimental", "experimental"],
                "condition_reporter": ["beta", "alpha", "beta", "alpha"],
                "inducer_1_concentration": [10, 1, 2, 5],
                "inducer_2_concentration": [None, None, None, None],
                "unique_label": ["b10", "a1", "b2", "a5"],
            }
        )

        sorted_df = plotting_functions.sort_controls_first(
            df,
            {"color_mapping": {"gradient_by": "inducer_1"}},
        )

        self.assertEqual(sorted_df["condition_reporter"].tolist(), ["alpha", "alpha", "beta", "beta"])
        self.assertEqual(sorted_df["inducer_1_concentration"].tolist(), [1.0, 5.0, 2.0, 10.0])

    def test_returns_all_controls_for_condition_plots(self):
        grouped = pd.DataFrame(
            {
                "control": ["negative", "positive", "negative", "experimental"],
                "condition": ["host_a", "other_host", "other_host", "host_a"],
                "condition_reporter": ["n1", "p1", "n2", "x"],
            }
        )
        final_combined_df = grouped.copy()

        neg_group, pos_group, neg_final, pos_final = plotting_functions.resolve_control_subsets(
            grouped,
            final_combined_df,
            host_condition="host_a",
        )

        self.assertEqual(neg_group["condition_reporter"].tolist(), ["n1", "n2"])
        self.assertEqual(pos_group["condition_reporter"].tolist(), ["p1"])
        self.assertEqual(neg_final["condition_reporter"].tolist(), ["n1", "n2"])
        self.assertEqual(pos_final["condition_reporter"].tolist(), ["p1"])

    def test_excludes_reporter_from_control_subsets(self):
        grouped = pd.DataFrame(
            {
                "control": ["negative", "positive", "positive"],
                "condition": ["host_a", "host_a", "host_a"],
                "reporter": ["keep_neg", "pBbAW4k-loxP_mCherry", "keep_pos"],
                "condition_reporter": ["n", "p", "p2"],
            }
        )
        final_combined_df = grouped.copy()

        neg_group, pos_group, neg_final, pos_final = plotting_functions.resolve_control_subsets(
            grouped,
            final_combined_df,
            host_condition="host_a",
            exclude_control_reporters=["pBbAW4k-loxP_mCherry"],
        )

        self.assertEqual(neg_group["reporter"].tolist(), ["keep_neg"])
        self.assertEqual(pos_group["reporter"].tolist(), ["keep_pos"])
        self.assertEqual(neg_final["reporter"].tolist(), ["keep_neg"])
        self.assertEqual(pos_final["reporter"].tolist(), ["keep_pos"])

    def test_sorts_control_comparison_rows_by_control_column(self):
        df = pd.DataFrame(
            {
                "Condition": [
                    "host_b",
                    "host_a",
                    "host_b",
                    "host_a",
                    "host_b",
                    "host_a",
                ],
                "Reporter": [
                    "loxP_rfp",
                    None,
                    "loxP_TT_loxP_rfp",
                    "loxP_TT_loxP_rfp",
                    None,
                    "loxP_rfp",
                ],
                "Control": [
                    "positive",
                    "negative",
                    "negative",
                    "negative",
                    "negative",
                    "positive",
                ],
                "unique_label": [
                    "hb_pos",
                    "ha_neg_blank",
                    "hb_neg_tt",
                    "ha_neg_tt",
                    "hb_neg_blank",
                    "ha_pos",
                ],
            }
        )

        sorted_df = plotting_functions.sort_control_comparison_rows(df)

        self.assertEqual(
            sorted_df["unique_label"].tolist(),
            ["ha_neg_blank", "ha_neg_tt", "ha_pos", "hb_neg_blank", "hb_neg_tt", "hb_pos"],
        )


if __name__ == "__main__":
    unittest.main()
