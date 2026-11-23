from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import matplotlib.pyplot as plt

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.plotting.bar_graph import _apply_bar_axes, _plot_fold_reference_page, plot_bar_graph
from functions.plotting.plotting_functions import targeted_svg_export
from functions.main_hub.plot_recipe_adapter import (
    recipe_supports_condition_filter,
    render_plot_recipe,
)


def _row(unique_label, plotting_label, condition, replicate, od, lum):
    return {
        "time": 0.0,
        "condition": condition,
        "reporter": "",
        "selection": "kan",
        "parameter_1": "Dose",
        "parameter_1_value": replicate,
        "parameter_1_units": "uM",
        "parameter_2": "none",
        "parameter_2_value": 0,
        "parameter_2_units": "",
        "replicate": replicate,
        "control": "experimental",
        "reference": "ref" if replicate == 1 else "fold",
        "condition_reporter": condition,
        "unique_label": unique_label,
        "plotting_label": plotting_label,
        "OD600": od,
        "Luminescence": lum,
        "Luminescence/OD600": lum / od,
        "mean_Luminescence/OD600 - fold/ref": lum / 100.0,
    }


def _grouped_row(unique_label, plotting_label, condition, od, lum):
    return {
        "time": 0.0,
        "condition": condition,
        "reporter": "",
        "selection": "kan",
        "parameter_1": "Dose",
        "parameter_1_value": od,
        "parameter_1_units": "uM",
        "parameter_2": "none",
        "parameter_2_value": 0,
        "parameter_2_units": "",
        "control": "experimental",
        "reference": "ref" if od == 1 else "fold",
        "condition_reporter": condition,
        "unique_label": unique_label,
        "plotting_label": plotting_label,
        "mean_OD600": od,
        "std_OD600": 0.01,
        "mean_Luminescence": lum,
        "std_Luminescence": 5.0,
        "mean_Luminescence/OD600": lum / od,
        "std_Luminescence/OD600": 3.0,
        "mean_Luminescence/OD600 - fold/ref": lum / 100.0,
        "count": 2,
    }


class BarGraphAxesTests(unittest.TestCase):
    def test_auto_ylim_reserves_headroom_for_bar_value_labels(self):
        figure, axes = plt.subplots()
        axes.bar([0], [10])
        _apply_bar_axes(axes, {"bar_plot": {"ylim": "auto", "yaxis": "linear"}})
        _, upper = axes.get_ylim()
        plt.close(figure)

        self.assertGreater(upper, 10.5)

    def test_fold_reference_page_formats_optional_bar_labels(self):
        grouped = pd.DataFrame([
            _grouped_row("series_a", "A", "strain_a", 1.0, 100.0),
            _grouped_row("series_b", "B", "strain_b", 2.0, 164.8),
        ])
        individual = pd.DataFrame([
            _row("series_a", "A", "strain_a", 1, 1.0, 100.0),
            _row("series_b", "B", "strain_b", 1, 2.0, 164.8),
        ])
        config = {"bar_plot": {"bar_width": 0.7, "data_labels": True,
                               "error_bars": {}, "ind_data_points": {"size": 4},
                               "yaxis": "linear", "axes_titlesize": 12, "show_xlabel": False}}
        labels = []
        with patch("functions.plotting.bar_graph._plot_legend"), patch("functions.plotting.bar_graph._apply_x_axis_labels"):
            with patch("functions.plotting.bar_graph.save_figure_pdf_and_svg",
                       side_effect=lambda *args, **kwargs: labels.extend(text.get_text() for text in plt.gca().texts)):
                _plot_fold_reference_page(
                    pdf=None, grouped=grouped, individual=individual, config=config,
                    palette={"series_a": "blue", "series_b": "green"}, color_mapping={},
                    fold_column="mean_Luminescence/OD600 - fold/ref", title="Fold Change",
                    ylabel="Fold change", results_folder="", svg_stem="", page_index=1,
                    jitter_value=0, apply_full_axes=False,
                )
        self.assertEqual(labels, ["1", "1.6"])

    def test_single_wavelength_run_writes_only_applicable_pages(self):
        grouped = pd.DataFrame(
            [
                _grouped_row("series_a", "A", "strain_a", 1.0, 100.0),
                _grouped_row("series_b", "B", "strain_b", 2.0, 300.0),
            ]
        )
        final = pd.DataFrame(
            [
                _row("series_a", "A", "strain_a", 1, 1.0, 100.0),
                _row("series_a", "A", "strain_a", 2, 1.1, 110.0),
                _row("series_b", "B", "strain_b", 1, 2.0, 300.0),
                _row("series_b", "B", "strain_b", 2, 2.1, 330.0),
            ]
        )
        config = {
            "color_mapping": {"use_gradient": False},
            "palettes": {
                "control": {"negative": "#eaeaea", "positive": "#6f6f6f"},
                "experimental": {"blue": ["#d6eaff", "#1e5b99"]},
            },
            "legend_handles_case": "bar",
            "bar_plot": {
                "bar_width": 0.7,
                "ylim": [0, 500],
                "yaxis": "linear",
                "axes_titlesize": 12,
                "axes_labelsize": 10,
                "legend_fontsize": 8,
                "xtick_labelsize": 8,
                "xtick_rotation": 45,
                "ytick_labelsize": 8,
                "ytick_rotation": 0,
                "show_xtick_labels": True,
                "show_xlabel": False,
                "data_labels": False,
                "xlabel": "Conditions",
                "error_bars": {"label_padding": 2},
                "ind_data_points": {"size": 4},
                "legend": {
                    "value": False,
                    "title": "Conditions",
                    "loc": "best",
                },
            },
            "output_stem": "od600_0h",
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            plot_bar_graph(
                grouped,
                final,
                tmpdir,
                ["OD600"],
                [],
                config,
            )
            svgs = list(
                (Path(tmpdir) / "results" / "svg" / "od600_0h").glob(
                    "*.svg"
                )
            )
            plot_index = json.loads(
                (
                    Path(tmpdir)
                    / "results"
                    / "svg"
                    / "od600_0h"
                    / "plot_index.json"
                ).read_text(encoding="utf-8")
            )
            pdf_path = Path(tmpdir) / "results" / "od600_0h.pdf"
            pdf_mtime = pdf_path.stat().st_mtime_ns
            selected_key = plot_index["plots"][0]["key"]
            with targeted_svg_export(selected_key):
                plot_bar_graph(
                    grouped,
                    final,
                    tmpdir,
                    ["OD600"],
                    [],
                    config | {"_export_pdf": False},
                )
            generated_svgs = list(
                (Path(tmpdir) / "results" / "svg" / "od600_0h").glob(
                    "*.svg"
                )
            )
            pdf_mtime_after_export = pdf_path.stat().st_mtime_ns

        self.assertEqual(len(svgs), 0)
        self.assertEqual(len(plot_index["plots"]), 1)
        self.assertEqual(
            plot_index["producer"],
            {"stage": "plotting", "module": "shared_pdf_bundle"},
        )
        recipe = plot_index["plots"][0]["recipe"]
        self.assertEqual(recipe["plot_key"], selected_key)
        self.assertEqual(recipe["renderer"], "matplotlib")
        self.assertTrue(recipe["series"])
        self.assertTrue(recipe_supports_condition_filter(recipe))
        self.assertEqual(
            [condition["id"] for condition in recipe["conditions"]],
            ["series_a", "series_b"],
        )
        filtered = render_plot_recipe(
            recipe,
            {"included_conditions": ["series_a"]},
        )
        self.assertEqual(len(filtered.figure.axes[0].patches), 1)
        self.assertEqual(len(generated_svgs), 1)
        self.assertEqual(pdf_mtime_after_export, pdf_mtime)

    def test_initial_non_od_all_condition_bar_pages_apply_configured_ylim(self):
        grouped = pd.DataFrame(
            [
                _grouped_row("series_a", "A", "strain_a", 1.0, 100.0),
                _grouped_row("series_b", "B", "strain_b", 2.0, 300.0),
            ]
        )
        final = pd.DataFrame(
            [
                _row("series_a", "A", "strain_a", 1, 1.0, 100.0),
                _row("series_a", "A", "strain_a", 2, 1.1, 110.0),
                _row("series_b", "B", "strain_b", 1, 2.0, 300.0),
                _row("series_b", "B", "strain_b", 2, 2.1, 330.0),
            ]
        )
        config = {
            "color_mapping": {"use_gradient": False},
            "palettes": {
                "control": {"negative": "#eaeaea", "positive": "#6f6f6f"},
                "experimental": {"blue": ["#d6eaff", "#1e5b99"]},
            },
            "legend_handles_case": "bar",
            "bar_plot": {
                "bar_width": 0.7,
                "ylim": [0, 500],
                "yaxis": "linear",
                "axes_titlesize": 12,
                "axes_labelsize": 10,
                "legend_fontsize": 8,
                "xtick_labelsize": 8,
                "xtick_rotation": 45,
                "ytick_labelsize": 8,
                "ytick_rotation": 0,
                "show_xtick_labels": True,
                "show_xlabel": False,
                "data_labels": False,
                "data_labelsize": 8,
                "xlabel": "Conditions",
                "error_bars": {"label_padding": 2},
                "ind_data_points": {"size": 4},
                "legend": {"value": False, "title": "Conditions", "loc": "best"},
            },
            "output_stem": "bar_test",
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("matplotlib.axes.Axes.set_ylim", autospec=True) as set_ylim:
                plot_bar_graph(
                    grouped,
                    final,
                    tmpdir,
                    ["OD600", "Luminescence"],
                    ["Luminescence/OD600"],
                    config,
                )

        matching_calls = [call for call in set_ylim.call_args_list if call.args[1] == [0, 500]]
        self.assertGreaterEqual(len(matching_calls), 3)


if __name__ == "__main__":
    unittest.main()
