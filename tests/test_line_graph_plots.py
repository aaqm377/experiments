"""Regression coverage for canonical all-condition Line-graph Bar output."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from functions.main_hub.plot_editor import (
    list_editable_plot_recipes,
    plot_editor_bar_timepoints,
    plot_editor_defaults,
    preview_plot_editor,
)
from functions.main_hub.plot_recipe_adapter import recipe_supports_condition_filter
from functions.pipeline_stages import save_stage_cache
from functions.plotting.line_graph import plot_line_graph


def _condition_rows() -> tuple[pd.DataFrame, pd.DataFrame]:
    grouped_rows = []
    individual_rows = []
    for condition, label, display, baseline in (
        ("strain_a", "strain_a | RFP | 1 uM", "A", 0.5),
        ("strain_b", "strain_b | RFP | 2 uM", "B", 0.8),
    ):
        for timepoint in (0.0, 2.0):
            grouped_rows.append(
                {
                    "time": timepoint,
                    "condition_reporter": condition,
                    "unique_label": label,
                    "plotting_label": display,
                    "count": 2,
                    "mean_OD600": baseline + timepoint,
                    "std_OD600": 0.05,
                    "control": "experimental",
                    "parameter_1": "Dose",
                    "parameter_1_value": 1,
                    "parameter_2": "none",
                    "parameter_2_value": 0,
                }
            )
            for replicate, offset in ((1, 0.0), (2, 0.02)):
                individual_rows.append(
                    {
                        "time": timepoint,
                        "condition_reporter": condition,
                        "unique_label": label,
                        "plotting_label": display,
                        "replicate": replicate,
                        "OD600": baseline + timepoint + offset,
                        "control": "experimental",
                        "parameter_1": "Dose",
                        "parameter_1_value": 1,
                        "parameter_2": "none",
                        "parameter_2_value": 0,
                    }
                )
    return pd.DataFrame(grouped_rows), pd.DataFrame(individual_rows)


def _config() -> dict:
    return {
        "color_mapping": {"use_gradient": False},
        "palettes": {
            "control": {"negative": "#eaeaea", "positive": "#6f6f6f"},
            "experimental": {"blue": ["#d6eaff", "#1e5b99"]},
        },
        "legend_handles_case": "line",
        "line_graph_range": -1,
        "line_plot": {
            "marker": "o",
            "style": "-",
            "fill": {"alpha": 0.2},
            "legend": {"value": False, "title": "Conditions", "loc": "best"},
            "axes_titlesize": 12,
            "axes_labelsize": 10,
            "legend_fontsize": 8,
            "xtick_labelsize": 8,
            "ytick_labelsize": 8,
            "xlabel": "Time (h)",
            "ylabel_wl": ["OD600"],
        },
        "bar_plot": {
            "bar_width": 0.7,
            "yaxis": "linear",
            "axes_titlesize": 12,
            "axes_labelsize": 10,
            "legend_fontsize": 8,
            "xtick_labelsize": 8,
            "xtick_rotation": 45,
            "ytick_labelsize": 8,
            "data_labels": False,
            "xlabel": "Conditions",
            "ylabel_wl": ["OD600"],
            "error_bars": {"label_padding": 2},
            "ind_data_points": {"size": 4},
            "legend": {"value": False, "title": "Conditions", "loc": "best"},
        },
        "output_stem": "line_test",
    }


class LineGraphPlotTests(unittest.TestCase):
    def test_only_initial_all_condition_bar_is_canonical_and_editable(self):
        grouped, individual = _condition_rows()
        with tempfile.TemporaryDirectory() as temporary_directory:
            plot_line_graph(
                grouped,
                individual,
                temporary_directory,
                ["OD600"],
                [],
                _config(),
            )
            index_path = (
                Path(temporary_directory)
                / "results"
                / "svg"
                / "line_test"
                / "plot_index.json"
            )
            index = json.loads(index_path.read_text(encoding="utf-8"))
            save_stage_cache(
                temporary_directory,
                "df_transform",
                {"grouped": grouped, "df": individual},
            )
            bar_plot = next(
                plot
                for plot in list_editable_plot_recipes(temporary_directory)
                if plot.recipe["source"].get("plot_kind") == "condition_bar"
            )
            timepoints = plot_editor_bar_timepoints(temporary_directory, bar_plot)
            fields = plot_editor_defaults(bar_plot)
            fields["bar_timepoint"] = 2.0
            preview = preview_plot_editor(temporary_directory, bar_plot, fields)

        bars = [
            entry["recipe"]
            for entry in index["plots"]
            if entry["recipe"]["source"].get("plot_kind") == "condition_bar"
        ]
        self.assertEqual(len(bars), 1)
        recipe = bars[0]
        self.assertEqual(recipe["source"]["data"]["grouped"]["time"], [0.0])
        self.assertEqual(recipe["source"]["encoding"], {
            "x": "unique_label",
            "y": "mean_OD600",
            "error": "std_OD600",
            "color": "unique_label",
        })
        self.assertTrue(recipe_supports_condition_filter(recipe))
        self.assertEqual([timepoint.hours for timepoint in timepoints], [0.0, 2.0])
        self.assertEqual(preview.overrides["bar_timepoint"], 2.0)
        self.assertIn("(2h Timepoint)", preview.overrides["title"])


if __name__ == "__main__":
    unittest.main()
