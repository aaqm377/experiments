from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import to_rgba

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.plotting.lum_graph import (
    _add_temporal_normalization_variants,
    _apply_line_axes,
    _axis_variants,
    _condition_plot_subsets,
    export_plot_svg,
    plot_lum_graph,
)


def _pdf_page_count(path: Path) -> int:
    content = path.read_bytes()
    return len(re.findall(rb"/Type\s*/Page\b", content))


def _rows_for_label(label: str, plotting_label: str, p1_value: float):
    rows = []
    for time, mean, std, norm, norm_std in [
        (0.0, 100.0 * p1_value, 5.0, 1.0, 0.0),
        (1.0, 50.0 * p1_value, 3.0, 0.5, 0.03),
    ]:
        rows.append(
            {
                "time": time,
                "condition": "NanoLuc",
                "reporter": "NLuc",
                "selection": "FFz",
                "parameter_1": "OD600",
                "parameter_1_value": p1_value,
                "parameter_1_units": "AU",
                "parameter_2": "none",
                "parameter_2_value": 0.0,
                "parameter_2_units": "",
                "control": "experimental",
                "reference": "none",
                "condition_reporter": "NanoLuc",
                "unique_label": label,
                "plotting_label": plotting_label,
                "mean_Luminescence": mean,
                "std_Luminescence": std,
                "mean_Luminescence_norm0": norm,
                "std_Luminescence_norm0": norm_std,
                "count": 2,
            }
        )
    return rows


def _final_rows_for_label(label: str, plotting_label: str, p1_value: float):
    rows = []
    for replicate, scale in [(1, 1.0), (2, 1.1)]:
        for time, value in [(0.0, 100.0 * p1_value * scale), (1.0, 50.0 * p1_value * scale)]:
            rows.append(
                {
                    "position": f"A{replicate}",
                    "time": time,
                    "condition": "NanoLuc",
                    "reporter": "NLuc",
                    "selection": "FFz",
                    "parameter_1": "OD600",
                    "parameter_1_value": p1_value,
                    "parameter_1_units": "AU",
                    "parameter_2": "none",
                    "parameter_2_value": 0.0,
                    "parameter_2_units": "",
                    "replicate": replicate,
                    "control": "experimental",
                    "reference": "none",
                    "condition_reporter": "NanoLuc",
                    "unique_label": label,
                    "plotting_label": plotting_label,
                    "Luminescence": value,
                    "Luminescence_norm0": value / (100.0 * p1_value * scale),
                }
            )
    return rows


def _snap_rows_for_label(label: str, plotting_label: str, p1_value: float):
    return [
        {
            "time": 0.0,
            "condition": "NanoLuc",
            "reporter": "NLuc",
            "selection": "FFz",
            "parameter_1": "OD600",
            "parameter_1_value": p1_value,
            "parameter_1_units": "AU",
            "parameter_2": "none",
            "parameter_2_value": 0.0,
            "parameter_2_units": "",
            "control": "experimental",
            "reference": "none",
            "condition_reporter": "NanoLuc",
            "unique_label": label,
            "plotting_label": plotting_label,
            "mean_OD600": p1_value,
            "std_OD600": 0.02,
            "count": 2,
        }
    ]


def _snap_final_rows_for_label(label: str, plotting_label: str, p1_value: float):
    rows = []
    for replicate, delta in [(1, -0.01), (2, 0.01)]:
        rows.append(
            {
                "position": f"B{replicate}",
                "time": 0.0,
                "condition": "NanoLuc",
                "reporter": "NLuc",
                "selection": "FFz",
                "parameter_1": "OD600",
                "parameter_1_value": p1_value,
                "parameter_1_units": "AU",
                "parameter_2": "none",
                "parameter_2_value": 0.0,
                "parameter_2_units": "",
                "replicate": replicate,
                "control": "experimental",
                "reference": "none",
                "condition_reporter": "NanoLuc",
                "unique_label": label,
                "plotting_label": plotting_label,
                "OD600": p1_value + delta,
            }
        )
    return rows


def _single_source_grouped_rows():
    rows = []
    for time, od600, rfp in [(0.0, 0.5, 100.0), (1.0, 0.6, 150.0)]:
        ratio = rfp / od600
        rows.append(
            {
                "time": time,
                "condition": "OptoCre",
                "reporter": "RFP",
                "selection": "Amp",
                "parameter_1": "light",
                "parameter_1_value": 1.0,
                "parameter_1_units": "AU",
                "parameter_2": "none",
                "parameter_2_value": 0.0,
                "parameter_2_units": "",
                "control": "experimental",
                "reference": "none",
                "condition_reporter": "OptoCre\nRFP",
                "unique_label": "opto_rfp",
                "plotting_label": "OptoCre RFP",
                "mean_OD600": od600,
                "std_OD600": 0.02,
                "mean_OD600_norm0": od600 / 0.5,
                "std_OD600_norm0": 0.01,
                "mean_RFP": rfp,
                "std_RFP": 5.0,
                "mean_RFP_norm0": rfp / 100.0,
                "std_RFP_norm0": 0.03,
                "mean_RFP/OD600": ratio,
                "std_RFP/OD600": 4.0,
                "mean_RFP/OD600_norm0": ratio / 200.0,
                "std_RFP/OD600_norm0": 0.02,
                "count": 2,
            }
        )
    return rows


def _single_source_final_rows():
    rows = []
    for replicate, scale in [(1, 1.0), (2, 1.1)]:
        for time, od600, rfp in [(0.0, 0.5, 100.0), (1.0, 0.6, 150.0)]:
            scaled_rfp = rfp * scale
            ratio = scaled_rfp / od600
            rows.append(
                {
                    "position": f"A{replicate}",
                    "time": time,
                    "condition": "OptoCre",
                    "reporter": "RFP",
                    "selection": "Amp",
                    "parameter_1": "light",
                    "parameter_1_value": 1.0,
                    "parameter_1_units": "AU",
                    "parameter_2": "none",
                    "parameter_2_value": 0.0,
                    "parameter_2_units": "",
                    "replicate": replicate,
                    "control": "experimental",
                    "reference": "none",
                    "condition_reporter": "OptoCre\nRFP",
                    "unique_label": "opto_rfp",
                    "plotting_label": "OptoCre RFP",
                    "OD600": od600,
                    "OD600_norm0": od600 / 0.5,
                    "RFP": scaled_rfp,
                    "RFP_norm0": rfp / 100.0,
                    "RFP/OD600": ratio,
                    "RFP/OD600_norm0": ratio / (200.0 * scale),
                }
            )
    return rows


def _single_source_plot_config():
    return {
        "color_mapping": {"use_gradient": False},
        "palettes": {
            "control": {"negative": "#eaeaea", "positive": "#6f6f6f"},
            "experimental": {"blue": ["#d6eaff", "#1e5b99"]},
        },
        "legend_handles_case": "line",
        "line_graph_range": -1,
        "line_plot": {
            "xlim": None,
            "ylim": None,
            "normalized_ylim": [0, 2.0],
            "yaxis": "linear",
            "marker": "o",
            "style": "-",
            "axes_titlesize": 12,
            "axes_labelsize": 10,
            "legend_fontsize": 8,
            "xtick_labelsize": 8,
            "ytick_labelsize": 8,
            "xlabel": "Time (h)",
            "ylabel_wl": ["OD600", "RFP"],
            "fill": {"alpha": 0.2},
            "legend": {"value": True, "title": "Conditions", "loc": "best"},
        },
        "snapshot_time": [0, -1],
        "bar_plot": {
            "bar_width": 0.7,
            "xlim": None,
            "ylim": None,
            "yaxis": "linear",
            "axes_titlesize": 12,
            "axes_labelsize": 10,
            "legend_fontsize": 8,
            "xtick_labelsize": 8,
            "xtick_rotation": 45,
            "ytick_labelsize": 8,
            "show_xtick_labels": True,
            "show_xlabel": False,
            "data_labels": True,
            "data_labelsize": 8,
            "xlabel": "Conditions",
            "xlabel_labelsize": 10,
            "error_bars": {"label_padding": 2},
            "ind_data_points": {"size": 4},
            "legend": {"value": True, "title": "Conditions", "loc": "best"},
        },
        "od600_bar_plot": {"value": True, "ylabel": "OD600", "ylim": None, "yaxis": "linear"},
        "output_stem": "single_source_lum_test",
    }


class LumGraphPlotTests(unittest.TestCase):
    def test_experimental_condition_subsets_include_all_controls(self):
        grouped = pd.DataFrame(
            {
                "condition_reporter": [
                    "negative_a",
                    "positive_a",
                    "experiment_a",
                    "experiment_b",
                ],
                "control": [
                    "negative",
                    "positive",
                    "experimental",
                    "experimental",
                ],
                "unique_label": ["neg", "pos", "exp_a", "exp_b"],
                "plotting_label": ["Negative", "Positive", "A", "B"],
            }
        )
        final = grouped.assign(replicate=1)

        condition_grouped, condition_final = _condition_plot_subsets(
            grouped,
            final,
            "experiment_a",
            {},
        )

        self.assertEqual(
            condition_grouped["unique_label"].tolist(),
            ["neg", "pos", "exp_a"],
        )
        self.assertEqual(
            condition_grouped["control"].tolist(),
            ["negative", "positive", "experimental"],
        )
        self.assertEqual(
            condition_final["unique_label"].tolist(),
            ["neg", "pos", "exp_a"],
        )

    def test_control_condition_subsets_remain_control_specific(self):
        grouped = pd.DataFrame(
            {
                "condition_reporter": ["negative_a", "positive_a"],
                "control": ["negative", "positive"],
                "unique_label": ["neg", "pos"],
            }
        )

        condition_grouped, condition_final = _condition_plot_subsets(
            grouped,
            grouped.copy(),
            "negative_a",
            {},
        )

        self.assertEqual(condition_grouped["unique_label"].tolist(), ["neg"])
        self.assertEqual(condition_final["unique_label"].tolist(), ["neg"])

    def test_axis_variants_honor_each_configured_plot_family(self):
        config = {
            "line_plot": {"yaxis": "log"},
            "bar_plot": {"yaxis": "linear"},
        }

        self.assertEqual(
            _axis_variants(config, "line_plot"),
            (("log", "Log Y"),),
        )
        self.assertEqual(
            _axis_variants(config, "bar_plot"),
            (("linear", "Linear Y"),),
        )
        with self.assertRaisesRegex(ValueError, "linear.*log"):
            _axis_variants({"line_plot": {"yaxis": "both"}}, "line_plot")

    def test_temporal_normalization_builds_initial_and_peak_variants(self):
        final = pd.DataFrame(
            {
                "unique_label": ["sample"] * 4,
                "replicate": [1, 1, 2, 2],
                "time": [0.0, 1.0, 0.0, 1.0],
                "RFP": [2.0, 4.0, 4.0, 2.0],
            }
        )
        grouped = pd.DataFrame(
            {
                "unique_label": ["sample", "sample"],
                "time": [0.0, 1.0],
            }
        )

        normalized_grouped, normalized_final, variants = (
            _add_temporal_normalization_variants(grouped, final, ["RFP"])
        )

        self.assertEqual(
            variants,
            {
                "RFP": {
                    "initial": "RFP_norm_initial",
                    "peak": "RFP_norm_peak",
                }
            },
        )
        self.assertEqual(
            normalized_final["RFP_norm_initial"].tolist(),
            [1.0, 2.0, 1.0, 0.5],
        )
        self.assertEqual(
            normalized_final["RFP_norm_peak"].tolist(),
            [0.5, 1.0, 1.0, 0.5],
        )
        self.assertEqual(
            normalized_grouped["mean_RFP_norm_initial"].tolist(),
            [1.0, 1.25],
        )
        self.assertEqual(
            normalized_grouped["mean_RFP_norm_peak"].tolist(),
            [0.75, 0.75],
        )

    def test_line_axes_can_leave_raw_ylim_automatic(self):
        config = {
            "line_plot": {
                "xlim": None,
                "ylim": [0, 1],
                "normalized_ylim": [0, 2],
            }
        }
        fig, ax = plt.subplots()
        try:
            ax.plot([0, 1], [10, 20])
            automatic_ylim = ax.get_ylim()

            _apply_line_axes(ax, config, use_configured_ylim=False)

            self.assertEqual(ax.get_ylim(), automatic_ylim)
        finally:
            plt.close(fig)

    def test_line_axes_apply_configured_border_color(self):
        config = {
            "line_plot": {
                "xlim": None,
                "ylim": None,
                "normalized_ylim": None,
                "border_color": "black",
            }
        }
        for normalized in (False, True):
            fig, ax = plt.subplots()
            try:
                _apply_line_axes(ax, config, normalized=normalized)

                self.assertTrue(
                    all(
                        spine.get_edgecolor() == to_rgba("black")
                        for spine in ax.spines.values()
                    )
                )
            finally:
                plt.close(fig)

    def test_plot_lum_graph_adds_od600_bar_page_from_snap_data(self):
        labels = [("series_a", "0.5 AU", 0.5), ("series_b", "1.0 AU", 1.0)]
        grouped = pd.DataFrame([row for args in labels for row in _rows_for_label(*args)])
        final = pd.DataFrame([row for args in labels for row in _final_rows_for_label(*args)])
        snap_grouped = pd.DataFrame([row for args in labels for row in _snap_rows_for_label(*args)])
        snap_final = pd.DataFrame([row for args in labels for row in _snap_final_rows_for_label(*args)])
        config = {
            "color_mapping": {"use_gradient": False},
            "palettes": {
                "control": {"negative": "#eaeaea", "positive": "#6f6f6f"},
                "experimental": {"blue": ["#d6eaff", "#1e5b99"]},
            },
            "legend_handles_case": "line",
            "line_graph_range": -1,
            "line_plot": {
                "xlim": None,
                "ylim": None,
                "normalized_ylim": [0, 1.2],
                "yaxis": "linear",
                "marker": "o",
                "style": "-",
                "axes_titlesize": 12,
                "axes_labelsize": 10,
                "legend_fontsize": 8,
                "xtick_labelsize": 8,
                "ytick_labelsize": 8,
                "xlabel": "Time (h)",
                "ylabel_wl": ["Luminescence"],
                "fill": {"alpha": 0.2},
                "legend": {"value": True, "title": "Conditions", "loc": "best"},
            },
            "snapshot_time": [0, -1],
            "bar_plot": {
                "bar_width": 0.7,
                "xlim": None,
                "ylim": None,
                "yaxis": "linear",
                "axes_titlesize": 12,
                "axes_labelsize": 10,
                "legend_fontsize": 8,
                "xtick_labelsize": 8,
                "xtick_rotation": 45,
                "ytick_labelsize": 8,
                "show_xtick_labels": True,
                "show_xlabel": False,
                "data_labels": True,
                "data_labelsize": 8,
                "xlabel": "Conditions",
                "xlabel_labelsize": 10,
                "error_bars": {"label_padding": 2},
                "ind_data_points": {"size": 4},
                "legend": {"value": True, "title": "Conditions", "loc": "best"},
            },
            "od600_bar_plot": {"value": True, "ylabel": "OD600", "ylim": None, "yaxis": "linear"},
            "output_stem": "lum_test",
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            plot_lum_graph(
                {"time": grouped, "snap": snap_grouped},
                {"time": final, "snap": snap_final},
                tmpdir,
                {"time": ["Luminescence"], "snap": ["OD600"]},
                {},
                config,
            )
            pdf_path = Path(tmpdir) / "results" / "lum_test.pdf"
            svg_folder = Path(tmpdir) / "results" / "svg" / "lum_test"
            svg_paths = sorted(svg_folder.glob("*.svg"))
            plot_index = json.loads(
                (svg_folder / "plot_index.json").read_text(encoding="utf-8")
            )

            self.assertTrue(pdf_path.exists())
            self.assertEqual(_pdf_page_count(pdf_path), 12)
            self.assertEqual(len(plot_index["plots"]), 12)
            self.assertEqual(len(svg_paths), 0)
            self.assertTrue(
                all(not plot["title"].startswith("(") for plot in plot_index["plots"])
            )
            indexed_names = [plot["key"] for plot in plot_index["plots"]]
            self.assertTrue(any("od600_per_condition" in name for name in indexed_names))
            self.assertTrue(any("initial_normalized" in name for name in indexed_names))
            self.assertTrue(any("peak_normalized" in name for name in indexed_names))
            self.assertTrue(all("linear_y" in name for name in indexed_names))
            self.assertFalse(any("log_y" in name for name in indexed_names))

            selected = next(
                plot
                for plot in plot_index["plots"]
                if "od600_per_condition" in plot["key"]
            )
            svg_path = export_plot_svg(
                {"time": grouped, "snap": snap_grouped},
                {"time": final, "snap": snap_final},
                tmpdir,
                {"time": ["Luminescence"], "snap": ["OD600"]},
                {},
                config,
                selected["key"],
            )
            self.assertEqual(svg_path.parent, svg_folder.resolve())
            self.assertTrue(svg_path.is_file())
            self.assertNotIn(
                f"({selected['page']}) ",
                svg_path.read_text(encoding="utf-8"),
            )
            self.assertEqual(len(list(svg_folder.glob("*.svg"))), 1)

    def test_plot_lum_graph_accepts_standard_input_and_plots_reference_normalized_readouts(self):
        grouped = pd.DataFrame(_single_source_grouped_rows())
        final = pd.DataFrame(_single_source_final_rows())

        with tempfile.TemporaryDirectory() as tmpdir:
            stale_svg = (
                Path(tmpdir)
                / "results"
                / "svg"
                / "single_source_lum_test"
                / "stale_normalized_od600.svg"
            )
            stale_svg.parent.mkdir(parents=True)
            stale_svg.write_text("stale", encoding="utf-8")

            plot_lum_graph(
                grouped,
                final,
                tmpdir,
                ["OD600", "RFP"],
                ["RFP/OD600"],
                _single_source_plot_config(),
            )
            pdf_path = Path(tmpdir) / "results" / "single_source_lum_test.pdf"
            svg_paths = sorted(
                (Path(tmpdir) / "results" / "svg" / "single_source_lum_test").glob("*.svg")
            )
            plot_index = json.loads(
                (
                    Path(tmpdir)
                    / "results"
                    / "svg"
                    / "single_source_lum_test"
                    / "plot_index.json"
                ).read_text(encoding="utf-8")
            )

            self.assertTrue(pdf_path.exists())
            self.assertEqual(_pdf_page_count(pdf_path), 27)
            self.assertEqual(len(svg_paths), 0)
            indexed_names = [plot["key"] for plot in plot_index["plots"]]
            self.assertEqual(len(indexed_names), 27)
            self.assertTrue(any("rfp_od600" in name for name in indexed_names))
            self.assertTrue(any("initial_normalized_rfp" in name for name in indexed_names))
            self.assertTrue(any("peak_normalized_rfp_od600" in name for name in indexed_names))
            self.assertTrue(all("linear_y" in name for name in indexed_names))
            self.assertFalse(any("log_y" in name for name in indexed_names))
            self.assertFalse(any("normalized_od600" in name for name in indexed_names))
            self.assertFalse(stale_svg.exists())


if __name__ == "__main__":
    unittest.main()
