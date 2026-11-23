"""Behavior tests for the framework-free per-plot recipe adapter."""

from __future__ import annotations

import unittest
import warnings
import copy

import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Rectangle
from matplotlib.colors import to_hex

from functions.main_hub.plot_recipe_adapter import (
    PlotRecipeAdapterError,
    normalize_plot_recipe_overrides,
    render_plot_recipe,
    render_plot_recipe_svg,
)
from functions.plotting.plot_recipes import recipe_from_matplotlib, set_plot_recipe_context


class PlotRecipeAdapterTests(unittest.TestCase):
    def test_normalized_half_line_spans_axis_and_can_be_hidden(self):
        recipe = self._recipe()
        recipe["plot_key"] = "initial_normalized_intensity_per_condition"
        recipe["series"].append({"id": "half", "mark": "line", "x": [0.0, 1.0],
                                 "y": [0.5, 0.5], "style": {"color": "red", "linestyle": "--"}})
        axes = render_plot_recipe(recipe, {"xlim": [-1, 4]}).figure.axes[0]
        line = next(line for line in axes.lines if list(line.get_ydata()) == [0.5, 0.5])
        self.assertEqual(list(line.get_xdata()), [0, 1])
        self.assertEqual(line.get_transform(), axes.get_yaxis_transform())
        self.assertEqual(axes.get_xlim(), (-1, 4))
        hidden = render_plot_recipe(recipe, {"half_value_line_visible": False}).figure.axes[0]
        self.assertFalse(any(list(line.get_ydata()) == [0.5, 0.5] for line in hidden.lines))

    def test_light_schedule_validation_preserves_units_and_is_idempotent(self):
        recipe = self._recipe()
        for unit, scale in (("minutes", 1 / 60), ("hours", 1)):
            for schedule in (
                {"type": "intervals", "unit": unit, "intervals": [[60, 70], [120, 130]]},
                {"type": "duty_cycle", "unit": unit, "start": 60, "end": 180,
                 "light_duration": 10, "dark_duration": 50},
                {"type": "duty_cycle", "unit": unit, "intervals": [[60, 70], [120, 130]]},
            ):
                with self.subTest(schedule=schedule):
                    normalized = normalize_plot_recipe_overrides(recipe, {"light_schedule": schedule})
                    self.assertEqual(normalized["light_schedule"]["unit"], unit)
                    self.assertEqual(normalized["light_schedule"]["intervals"], [[60, 70], [120, 130]])
                    for _ in range(3):
                        self.assertEqual(normalize_plot_recipe_overrides(recipe, normalized), normalized)
                    rendered = render_plot_recipe(recipe, normalized)
                    patch = rendered.figure.axes[0].patches[-2]
                    xs = patch.get_xy()[:, 0]
                    self.assertAlmostEqual(xs.min(), 60 * scale)
                    self.assertAlmostEqual(xs.max(), 70 * scale)
                    rendered.figure.clear()

    def test_gradient_endpoints_and_individual_colors_render_without_mutating_data(self):
        recipe = self._condition_recipe()
        original = copy.deepcopy(recipe)
        gradient = {"enabled": True, "palette": "Custom", "low": "#112233", "high": "#aabbcc"}
        render = render_plot_recipe(recipe, {"gradient": gradient})
        axes = render.figure.axes[0]
        self.assertEqual(to_hex(axes.lines[0].get_color()), "#112233")
        self.assertEqual(to_hex(axes.lines[1].get_color()), "#aabbcc")
        self.assertEqual([to_hex(bar.get_facecolor()) for bar in axes.patches[:2]], ["#112233", "#aabbcc"])
        self.assertEqual([to_hex(line.get_color()) for line in axes.get_legend().get_lines()], ["#112233", "#aabbcc"])
        self.assertEqual(recipe, original)
        tuned = render_plot_recipe(recipe, {
            "gradient": gradient, "condition_colors": {"condition-a": "#ff00ff"},
        }).figure.axes[0]
        self.assertEqual(to_hex(tuned.lines[0].get_color()), "#ff00ff")
        self.assertEqual(to_hex(tuned.patches[0].get_facecolor()), "#ff00ff")
        self.assertEqual(to_hex(tuned.lines[1].get_color()), "#aabbcc")
        self.assertEqual([to_hex(line.get_color()) for line in tuned.get_legend().get_lines()], ["#ff00ff", "#aabbcc"])
        off = render_plot_recipe(recipe, {
            "gradient": {**gradient, "enabled": False},
            "condition_colors": {"condition-a": "#ff00ff"},
        }).figure.axes[0]
        self.assertEqual(to_hex(off.lines[0].get_color()), "#ff00ff")
        self.assertEqual(to_hex(off.lines[1].get_color()), "#ff7f0e")

    def test_parameter_gradient_recolors_bars_lines_and_legend_by_value(self):
        recipe = self._condition_recipe()
        for condition, value in zip(recipe["conditions"], (100, 0)):
            condition["legend_metadata"] = {"control": "experimental", "parameter_2_value": value}
        gradient = {"enabled": True, "parameter": "parameter_2", "low": "#112233", "high": "#aabbcc"}
        axes = render_plot_recipe(recipe, {"gradient": gradient}).figure.axes[0]
        self.assertEqual([to_hex(line.get_color()) for line in axes.lines[:2]], ["#aabbcc", "#112233"])
        self.assertEqual([to_hex(bar.get_facecolor()) for bar in axes.patches[:2]], ["#aabbcc", "#112233"])
        self.assertEqual([to_hex(line.get_color()) for line in axes.get_legend().get_lines()], ["#aabbcc", "#112233"])

    def test_control_only_filter_uses_selected_palette_and_mixed_uses_control_gradient(self):
        recipe = self._condition_recipe()
        recipe["conditions"][0]["legend_metadata"] = {"control": "negative", "parameter_1_value": 0}
        recipe["conditions"][1]["legend_metadata"] = {"control": "experimental", "parameter_1_value": 1}
        gradient = {"enabled": True, "parameter": "parameter_1", "control_mode": "auto",
                    "low": "#112233", "high": "#aabbcc", "negative": "#888888", "positive": "#eeeeee"}
        mixed = render_plot_recipe(recipe, {"gradient": gradient}).figure.axes[0]
        self.assertEqual(to_hex(mixed.patches[0].get_facecolor()), "#888888")
        control_only = render_plot_recipe(recipe, {"gradient": gradient, "included_conditions": ["condition-a"]}).figure.axes[0]
        self.assertEqual(to_hex(control_only.patches[0].get_facecolor()), "#112233")

    def test_standard_cycle_recolors_controls_and_splits_grouped_legend_swatches(self):
        recipe = self._condition_recipe()
        recipe["conditions"][0]["control"] = "negative"
        recipe["conditions"][1]["control"] = "positive"
        recipe["axes"]["legend"]["items"] = [{
            "label": "Controls", "mark": "patch", "condition_ids": ["condition-a", "condition-b"],
            "style": {"facecolor": "#999999"},
        }]
        off = {"enabled": False, "negative": "#111111", "positive": "#222222"}
        axes = render_plot_recipe(recipe, {"gradient": off}).figure.axes[0]
        colors = ["#1f77b4", "#ff7f0e"]
        self.assertEqual([to_hex(p.get_facecolor()) for p in axes.patches[:2]], colors)
        self.assertEqual([to_hex(p.get_facecolor()) for p in axes.get_legend().get_patches()], colors)
        filtered = render_plot_recipe(recipe, {"gradient": off, "included_conditions": ["condition-b"]}).figure.axes[0]
        self.assertEqual(to_hex(filtered.patches[0].get_facecolor()), colors[1])
        self.assertEqual(to_hex(filtered.get_legend().get_patches()[0].get_facecolor()), colors[1])

    def test_standard_cycle_bar_legend_ignores_replicate_point_color(self):
        recipe = self._condition_recipe()
        point = copy.deepcopy(recipe["series"][0])
        point.update(id="replicate-point")
        point["style"].update(color="#030303", linestyle="none", marker="o")
        recipe["series"].insert(0, point)
        recipe["axes"]["legend"]["items"][0]["mark"] = "patch"
        axes = render_plot_recipe(recipe, {"gradient": {"enabled": False}}).figure.axes[0]
        self.assertEqual(to_hex(axes.lines[0].get_color()), "#030303")
        self.assertEqual(to_hex(axes.patches[0].get_facecolor()), "#1f77b4")
        self.assertEqual(to_hex(axes.get_legend().get_patches()[0].get_facecolor()), "#1f77b4")

    def test_grouped_bar_legend_uses_the_rendered_condition_color(self):
        recipe = self._condition_recipe()
        recipe["axes"]["legend"]["items"] = [
            {
                "label": "Experimental",
                "mark": "patch",
                "condition_ids": ["condition-a", "condition-b"],
                "style": {"facecolor": "#cccccc", "edgecolor": "black"},
            }
        ]

        axes = render_plot_recipe(
            recipe,
            {"condition_colors": {"condition-a": "#5875a4", "condition-b": "#5875a4"}},
        ).figure.axes[0]

        bars = [patch for patch in axes.patches if isinstance(patch, Rectangle)]
        self.assertEqual([to_hex(bar.get_facecolor()) for bar in bars], ["#5875a4", "#5875a4"])
        self.assertEqual(to_hex(axes.get_legend().get_patches()[0].get_facecolor()), "#5875a4")

    def test_gradient_validation_rejects_invalid_hex_and_missing_provenance(self):
        recipe = self._condition_recipe()
        for bad in ("blue", "#123", "#zzzzzz"):
            with self.subTest(color=bad), self.assertRaises(PlotRecipeAdapterError):
                normalize_plot_recipe_overrides(recipe, {
                    "gradient": {"enabled": True, "low": bad, "high": "#ffffff"},
                })
        with self.assertRaises(PlotRecipeAdapterError):
            normalize_plot_recipe_overrides(self._recipe(), {"gradient": {"enabled": True}})

    def test_condition_filter_does_not_reassign_gradient_colors(self):
        recipe = self._condition_recipe()
        axes = render_plot_recipe(recipe, {
            "gradient": {"enabled": True, "low": "#ffffff", "high": "#0000ff"},
            "included_conditions": ["condition-b"],
        }).figure.axes[0]
        self.assertEqual(to_hex(axes.lines[0].get_color()), "#0000ff")

    def test_condition_filtered_bars_reflow_and_expand_to_fill_the_plot(self):
        recipe = self._condition_recipe()

        axes = render_plot_recipe(recipe, {"included_conditions": ["condition-b"]}).figure.axes[0]

        bars = [patch for patch in axes.patches if isinstance(patch, Rectangle)]
        self.assertEqual(len(bars), 1)
        self.assertAlmostEqual(bars[0].get_width(), 0.8)
        self.assertAlmostEqual(bars[0].get_x() + bars[0].get_width() / 2, 0.0)
        self.assertEqual(tuple(round(value, 6) for value in axes.get_xlim()), (-0.5, 0.5))
        error_segments = [collection for collection in axes.collections if isinstance(collection, LineCollection)]
        self.assertTrue(error_segments)
        self.assertTrue(all(point[0] == 0.0 for point in error_segments[0].get_segments()[0]))

    def test_bar_data_values_use_the_requested_font_size(self):
        axes = render_plot_recipe(
            self._condition_recipe(),
            {"data_values_visible": True, "data_value_fontsize": 17},
        ).figure.axes[0]

        self.assertEqual([text.get_text() for text in axes.texts], ["2", "4"])
        self.assertTrue(all(text.get_fontsize() == 17 for text in axes.texts))
        self.assertTrue(all(text.get_bbox_patch().get_facecolor() == (1.0, 1.0, 1.0, 0.5) for text in axes.texts))

    def test_fold_change_bar_values_display_at_most_one_decimal(self):
        recipe = self._condition_recipe()
        heights = [0.620743, 15.847523]
        bars = next(item for item in recipe["series"] if item["mark"] == "bar")
        for bar, height in zip(bars["values"], heights):
            bar["y"] = height

        ordinary = render_plot_recipe(recipe, {"data_values_visible": True}).figure.axes[0]
        self.assertEqual([text.get_text() for text in ordinary.texts], ["0.620743", "15.8475"])

        recipe["plot_key"] = "04_rfp_fold_change_per_condition"
        fold = render_plot_recipe(recipe, {"data_values_visible": True, "title": "Edited title"}).figure.axes[0]
        self.assertEqual([text.get_text() for text in fold.texts], ["0.6", "15.8"])
        self.assertEqual([patch.get_height() for patch in fold.patches if isinstance(patch, Rectangle)], heights)

    def tearDown(self) -> None:
        plt.close("all")

    @staticmethod
    def _recipe() -> dict[str, object]:
        figure, axes = plt.subplots(figsize=(6, 4))
        axes.plot([0, 1, 2], [1, 2, 4], label="Mean", marker="o", color="#336699")
        axes.fill_between([0, 1, 2], [0.8, 1.7, 3.5], [1.2, 2.3, 4.5], alpha=0.2)
        axes.axvspan(0.25, 0.5, ymin=0.8, ymax=1, color="#00c0ff", alpha=0.35)
        axes.errorbar([0, 1, 2], [1, 2, 4], yerr=[0.2, 0.3, 0.5], fmt="none")
        axes.scatter([0.5, 1.5], [1.2, 3.1], color="#111111", s=16)
        axes.bar([3], [2.5], width=0.5, color="#cc8844")
        axes.set_title("Canonical title")
        axes.set_xlabel("Hours")
        axes.set_ylabel("Signal")
        axes.legend(title="Conditions", loc="upper left")
        return recipe_from_matplotlib(figure, plot_key="01_example")

    @staticmethod
    def _condition_recipe() -> dict[str, object]:
        figure, axes = plt.subplots(figsize=(6, 4))
        line_a = axes.plot([0, 1], [1, 2], label="Condition A", color="#336699")[0]
        line_b = axes.plot([0, 1], [3, 4], label="Condition B", color="#cc8844")[0]
        band_a = axes.fill_between([0, 1], [0.8, 1.8], [1.2, 2.2], alpha=0.2)
        band_b = axes.fill_between([0, 1], [2.8, 3.8], [3.2, 4.2], alpha=0.2)
        bars = axes.bar([2, 3], [2, 4], width=0.6)
        errors = axes.errorbar([2, 3], [2, 4], yerr=[0.2, 0.3], fmt="none")
        points = axes.scatter([2, 3], [1.8, 3.8], color="black")
        line_a._experiment_condition_id = "condition-a"
        line_b._experiment_condition_id = "condition-b"
        band_a._experiment_condition_id = "condition-a"
        band_b._experiment_condition_id = "condition-b"
        bars[0]._experiment_condition_id = "condition-a"
        bars[1]._experiment_condition_id = "condition-b"
        for artist_group in errors.lines:
            if artist_group is None:
                continue
            for artist in artist_group if isinstance(artist_group, tuple) else (artist_group,):
                artist._experiment_condition_ids = ("condition-a", "condition-b")
        points._experiment_condition_ids = ("condition-a", "condition-b")
        axes._experiment_legend_conditions = {
            "Condition A": ("condition-a",),
            "Condition B": ("condition-b",),
        }
        axes.legend(title="Conditions", loc="upper left")
        axes.set_xlim(-2, 10)
        set_plot_recipe_context(
            figure,
            {
                "conditions": [
                    {"id": "condition-a", "label": "Condition A", "control": "experimental"},
                    {"id": "condition-b", "label": "Condition B", "control": "experimental"},
                ]
            },
        )
        return recipe_from_matplotlib(figure, plot_key="01_conditions")

    def test_renders_all_supported_recipe_marks_with_visual_overrides(self):
        recipe = self._recipe()
        marks = {item["mark"] for item in recipe["series"]}
        self.assertTrue({"line", "point", "bar", "segments", "polygon", "span"} <= marks)
        self.assertEqual(recipe["axes"]["legend"]["title"], "Conditions")

        svg, normalized, renderer = render_plot_recipe_svg(
            recipe,
            {
                "title": "Adjusted title",
                "xlabel": "Elapsed hours",
                "yscale": "log",
                "ylim": [0.1, 10],
                "grid": True,
                "legend": {"visible": True, "location": "upper left"},
                "figure": {"width_inches": 8},
                "series": {
                    "line-1": {"color": "#ff0000", "linewidth": 3},
                    "bars": {"alpha": 0.5},
                },
            },
        )

        self.assertIn("Adjusted title", svg)
        self.assertEqual(normalized["yscale"], "log")
        self.assertEqual(normalized["ylim"], [0.1, 10.0])
        self.assertEqual(renderer["name"], "plot_recipe_adapter")

        rendered = render_plot_recipe(recipe, {"title": "Preview"})
        self.assertEqual(rendered.figure.axes[0].get_title(), "Preview")
        self.assertEqual(rendered.figure.axes[0].get_legend().get_title().get_text(), "Conditions")
        self.assertGreaterEqual(len(rendered.figure.axes[0].patches), 2)
        rendered.figure.clear()

    def test_rejects_data_changing_or_invalid_visual_overrides(self):
        recipe = self._recipe()
        with self.assertRaisesRegex(PlotRecipeAdapterError, "normalization"):
            normalize_plot_recipe_overrides(recipe, {"normalization": "max"})
        with self.assertRaisesRegex(PlotRecipeAdapterError, "positive"):
            normalize_plot_recipe_overrides(
                recipe,
                {"yscale": "log", "ylim": [0, 10]},
            )
        with self.assertRaisesRegex(PlotRecipeAdapterError, "Unknown recipe series"):
            normalize_plot_recipe_overrides(
                recipe,
                {"series": {"not-present": {"color": "red"}}},
            )
        with self.assertRaisesRegex(PlotRecipeAdapterError, "x_tick_rotation"):
            normalize_plot_recipe_overrides(recipe, {"x_tick_rotation": 361})

    def test_independent_font_sizes_preserve_other_styles_and_data(self):
        recipe = self._recipe()
        baseline = render_plot_recipe(recipe).figure.axes[0]
        for key, getter in (
            ("title_fontsize", lambda ax: ax.title.get_fontsize()),
            ("x_tick_fontsize", lambda ax: ax.get_xticklabels()[0].get_fontsize()),
            ("y_tick_fontsize", lambda ax: ax.get_yticklabels()[0].get_fontsize()),
            ("x_label_fontsize", lambda ax: ax.xaxis.label.get_fontsize()),
            ("y_label_fontsize", lambda ax: ax.yaxis.label.get_fontsize()),
            ("legend_fontsize", lambda ax: ax.get_legend().get_texts()[0].get_fontsize()),
        ):
            with self.subTest(key=key):
                axes = render_plot_recipe(recipe, {key: 23.5}).figure.axes[0]
                self.assertEqual(getter(axes), 23.5)
                self.assertEqual(axes.lines[0].get_ydata().tolist(), baseline.lines[0].get_ydata().tolist())
                if key != "title_fontsize":
                    self.assertEqual(axes.title.get_fontsize(), baseline.title.get_fontsize())
                if key != "x_label_fontsize":
                    self.assertEqual(axes.xaxis.label.get_fontsize(), baseline.xaxis.label.get_fontsize())
                if key != "legend_fontsize":
                    self.assertEqual(axes.get_legend().get_texts()[0].get_fontsize(), baseline.get_legend().get_texts()[0].get_fontsize())
        for value in (0, -1, 201, True, "large", float("nan"), float("inf")):
            with self.subTest(value=value), self.assertRaises(PlotRecipeAdapterError):
                normalize_plot_recipe_overrides(recipe, {"x_tick_fontsize": value})

    def test_legend_label_fields_follow_metadata_and_condition_filter(self):
        recipe = self._condition_recipe()
        for item, name in zip(recipe["conditions"], ("A", "B")):
            item["label_metadata"] = {"condition": name, "reporter": "GFP", "parameter_1": "IPTG (5mM)"}
        overrides = {"legend_label_fields": {"condition_reporter": True, "parameter_1": True}}
        axes = render_plot_recipe(recipe, overrides).figure.axes[0]
        self.assertEqual([text.get_text() for text in axes.get_legend().get_texts()],
                         ["A (GFP)\nIPTG (5mM)", "B (GFP)\nIPTG (5mM)"])
        overrides["included_conditions"] = ["condition-b"]
        axes = render_plot_recipe(recipe, overrides).figure.axes[0]
        self.assertEqual([text.get_text() for text in axes.get_legend().get_texts()], ["B (GFP)\nIPTG (5mM)"])
        self.assertEqual(recipe["axes"]["legend"]["items"][0]["label"], "Condition A")

    def test_legend_fields_reject_unknown_empty_and_missing_metadata(self):
        recipe = self._condition_recipe()
        for selection in ({}, {"bad": True}, {"condition": "yes"}, {"condition": True}):
            with self.subTest(selection=selection), self.assertRaises(PlotRecipeAdapterError):
                normalize_plot_recipe_overrides(recipe, {"legend_label_fields": selection})
        recipe["conditions"][0]["label_metadata"] = {"condition": "A"}
        with self.assertRaisesRegex(PlotRecipeAdapterError, "every linked condition"):
            render_plot_recipe(recipe, {"legend_label_fields": {"condition": True}})
        with self.assertRaisesRegex(PlotRecipeAdapterError, "empty"):
            render_plot_recipe(recipe, {"included_conditions": ["condition-a"], "legend_label_fields": {"reporter": True}})

    def test_grouped_bar_legend_labels_follow_visible_conditions(self):
        recipe = self._condition_recipe()
        for item, name in zip(recipe["conditions"], ("A", "B")):
            item["label_metadata"] = {"condition": name, "reporter": "GFP"}
        legend = recipe["axes"]["legend"]
        legend["items"] = [
            {"label": "GFP", "mark": "patch", "condition_ids": ["condition-a", "condition-b"],
             "style": {"facecolor": "#336699"}},
            {"label": "Fit", "mark": "line", "style": {"color": "black"}},
        ]
        axes = render_plot_recipe(recipe, {"legend_label_fields": {"condition": True}}).figure.axes[0]
        self.assertEqual([text.get_text() for text in axes.get_legend().get_texts()], ["A / B", "Fit"])
        axes = render_plot_recipe(recipe, {"legend_label_fields": {"reporter": True}}).figure.axes[0]
        self.assertEqual([text.get_text() for text in axes.get_legend().get_texts()], ["GFP", "Fit"])
        axes = render_plot_recipe(recipe, {"legend_label_fields": {"condition": True},
                                         "included_conditions": ["condition-b"]}).figure.axes[0]
        self.assertEqual([text.get_text() for text in axes.get_legend().get_texts()], ["B", "Fit"])

    def test_hidden_bar_legend_can_be_built_from_captured_bars(self):
        recipe = self._condition_recipe()
        recipe["axes"]["legend"].update(visible=False, items=[])
        for item, value in zip(recipe["conditions"], (0, 100)):
            item["legend_metadata"] = {"parameter_2": "Light", "parameter_2_value": str(value),
                                       "parameter_2_units": "%", "control": "experimental"}
            item["label_metadata"] = {"parameter_2": f"Light ({value}%)"}
        self.assertIsNone(render_plot_recipe(recipe).figure.axes[0].get_legend())
        overrides = {
            "legend": {"visible": True},
            "legend_identity_fields": {"parameter_2": True, "parameter_2_value": True, "parameter_2_units": True},
            "included_conditions": ["condition-b"],
            "gradient": {"enabled": True, "palette": "Red", "parameter": "parameter_2"},
        }
        axes = render_plot_recipe(recipe, overrides).figure.axes[0]
        legend = axes.get_legend()
        self.assertEqual([text.get_text() for text in legend.get_texts()], ["Light (100%)"])
        self.assertEqual(to_hex(legend.get_patches()[0].get_facecolor()), "#cc0000")
        self.assertEqual(to_hex(axes.patches[0].get_facecolor()), "#cc0000")
        del overrides["legend_identity_fields"]
        overrides["legend_label_fields"] = {"parameter_2": True}
        legacy = render_plot_recipe(recipe, overrides).figure.axes[0].get_legend()
        self.assertEqual([text.get_text() for text in legacy.get_texts()], ["Light (100%)"])

    def test_legend_collapses_matching_parameter_labels_and_swatches(self):
        figure, axes = plt.subplots()
        conditions = []
        colors = ["#ffffbb", "#e5f2ff", "#ffdddd", "#ddffdd"] * 3
        for reporter in ("Reporter A", "Reporter B", "Reporter C"):
            for iptg, light in ((0, 0), (100, 0), (0, 100), (100, 100)):
                identity = f"{reporter} {iptg}:{light}"
                conditions.append({"id": identity, "label": identity, "legend_metadata": {
                    "condition_reporter": reporter, "parameter_1": "IPTG", "parameter_1_value": str(iptg),
                    "parameter_2": "Light", "parameter_2_value": str(light),
                }})
        bars = axes.bar(range(12), range(1, 13), color=colors)
        for bar, condition in zip(bars, conditions):
            bar._experiment_condition_id = condition["id"]
        set_plot_recipe_context(figure, {"conditions": conditions})
        recipe = recipe_from_matplotlib(figure, plot_key="01_repeated_parameters")
        fields = dict.fromkeys(("parameter_1", "parameter_1_value", "parameter_2", "parameter_2_value"), True)
        overrides = {"legend": {"visible": True}, "legend_identity_fields": fields}

        rendered = render_plot_recipe(recipe, overrides).figure.axes[0]
        legend = rendered.get_legend()
        self.assertEqual([text.get_text() for text in legend.get_texts()],
                         ["IPTG (0) | Light (0)", "IPTG (100) | Light (0)",
                          "IPTG (0) | Light (100)", "IPTG (100) | Light (100)"])
        self.assertEqual([to_hex(patch.get_facecolor()) for patch in legend.get_patches()], colors[:4])
        self.assertTrue(all(to_hex(patch.get_edgecolor()) == "#333333" for patch in legend.get_patches()))
        self.assertEqual(len(rendered.patches), 12)
        self.assertEqual(rendered.patches[0].get_edgecolor(), bars[0].get_edgecolor())

        overrides["condition_colors"] = {conditions[0]["id"]: "#444444"}
        distinct_color = render_plot_recipe(recipe, overrides).figure.axes[0].get_legend()
        self.assertEqual(len(distinct_color.get_texts()), 5)
        fields["condition_reporter"] = True
        distinct_reporters = render_plot_recipe(recipe, overrides).figure.axes[0].get_legend()
        self.assertEqual(len(distinct_reporters.get_texts()), 12)

    def test_legend_keeps_distinct_line_styles_and_outlines_only_swatches(self):
        recipe = self._condition_recipe()
        for condition in recipe["conditions"]:
            condition["legend_metadata"] = {"parameter_2_value": "100"}
        overrides = {"legend_identity_fields": {"parameter_2_value": True},
                     "condition_colors": {"condition-a": "#ffffbb", "condition-b": "#ffffbb"}}
        axes = render_plot_recipe(recipe, overrides).figure.axes[0]
        self.assertEqual(len(axes.get_legend().get_lines()), 1)
        self.assertTrue(axes.get_legend().get_lines()[0].get_path_effects())
        self.assertFalse(axes.lines[0].get_path_effects())

        overrides["series"] = {"line-2": {"linestyle": "--"}}
        distinct = render_plot_recipe(recipe, overrides).figure.axes[0].get_legend().get_lines()
        self.assertEqual([line.get_linestyle() for line in distinct], ["-", "--"])

    def test_legend_identity_components_are_separate_from_bar_label_components(self):
        recipe = self._condition_recipe()
        for item, value in zip(recipe["conditions"], (5, 10)):
            item["legend_metadata"] = {"condition_reporter": "WT (GFP)", "parameter_1": "IPTG",
                                       "parameter_1_value": str(value), "parameter_1_units": "mM", "control": "experimental"}
        overrides = {"legend_identity_fields": {"parameter_1_value": True, "parameter_1_units": True, "control": True}}
        axes = render_plot_recipe(recipe, overrides).figure.axes[0]
        self.assertEqual([text.get_text() for text in axes.get_legend().get_texts()],
                         ["5mM | experimental", "10mM | experimental"])
        overrides["included_conditions"] = ["condition-b"]
        axes = render_plot_recipe(recipe, overrides).figure.axes[0]
        self.assertEqual([text.get_text() for text in axes.get_legend().get_texts()], ["10mM | experimental"])
        for fields in ({"condition": True}, {"reference": True}, {}, {"control": "true"}):
            with self.subTest(fields=fields), self.assertRaises(PlotRecipeAdapterError):
                normalize_plot_recipe_overrides(recipe, {"legend_identity_fields": fields})
        legacy = self._condition_recipe()
        for item, value in zip(legacy["conditions"], (5, 10)):
            item["label_metadata"] = {
                "condition_reporter": "WT (GFP)",
                "parameter_1": f"IPTG ({value}mM)",
                "parameter_2": "Light (100%)",
            }
        axes = render_plot_recipe(
            legacy,
            {"legend_identity_fields": {"parameter_1_value": True, "parameter_1_units": True}},
        ).figure.axes[0]
        self.assertEqual([text.get_text() for text in axes.get_legend().get_texts()], ["5mM", "10mM"])

    def test_legacy_legend_entries_infer_unique_condition_links(self):
        recipe = self._condition_recipe()
        for item, name in zip(recipe["conditions"], ("A", "B")):
            item["label_metadata"] = {"condition_reporter": name, "parameter_1": "IPTG (5mM)"}
        for item in recipe["axes"]["legend"]["items"]:
            item.pop("condition_ids")
            item["label"] = item["label"].replace("Condition ", "") + " | legacy"
        axes = render_plot_recipe(
            recipe, {"legend_identity_fields": {"condition_reporter": True}},
        ).figure.axes[0]
        self.assertEqual([text.get_text() for text in axes.get_legend().get_texts()], ["A", "B"])

    def test_x_tick_rotation_is_captured_and_replayed_as_a_visual_override(self):
        recipe = self._recipe()
        self.assertIn("tick_label_rotation", recipe["axes"]["x"])

        rendered = render_plot_recipe(recipe, {"x_tick_rotation": 55})

        self.assertEqual(rendered.overrides["x_tick_rotation"], 55.0)
        self.assertTrue(
            all(label.get_rotation() == 55 for label in rendered.figure.axes[0].get_xticklabels())
        )
        rendered.figure.clear()

    def test_auto_ylim_uses_a_fresh_tick_grid(self):
        recipe = self._recipe()
        recipe["axes"]["y"]["limits"] = [0, 20]
        recipe["axes"]["y"]["ticks"] = [0, 5, 10, 15, 20]

        rendered = render_plot_recipe(recipe, {"ylim": "auto"})
        axes = rendered.figure.axes[0]

        self.assertLess(axes.get_ylim()[1], 10)
        self.assertLess(max(axes.get_yticks()), 10)
        rendered.figure.clear()

    def test_custom_continuous_xlim_uses_a_fresh_tick_grid(self):
        recipe = self._recipe()
        recipe["axes"]["x"]["ticks"] = [0]
        recipe["axes"]["x"]["tick_labels"] = ["0.0 h"]

        rendered = render_plot_recipe(recipe, {"xlim": [-1, 2]})
        axes = rendered.figure.axes[0]
        visible_ticks = [tick for tick in axes.get_xticks() if -1 <= tick <= 2]

        self.assertEqual(axes.get_xlim(), (-1.0, 2.0))
        self.assertGreater(len(visible_ticks), 1)
        self.assertIn(1.0, visible_ticks)
        rendered.figure.clear()

    def test_manual_ylim_extends_ticks_and_keeps_bar_category_labels(self):
        figure, axes = plt.subplots(figsize=(6, 4))
        for bar, label in zip(axes.bar([0, 1], [0.6, 0.8]), ("A", "B")):
            bar._experiment_condition_id = label
        axes.scatter([0, 1], [0.6, 0.8])
        axes.set_xticks([0, 1], ["Condition A", "Condition B"])
        axes.set_yticks([0, 0.5, 1])
        set_plot_recipe_context(figure, {"conditions": [
            {"id": "A", "label": "Condition A"}, {"id": "B", "label": "Condition B"},
        ]})
        recipe = recipe_from_matplotlib(figure, plot_key="01_bars")

        rendered = render_plot_recipe(recipe, {"xlim": [-0.5, 1.5], "ylim": [0, 2.5]}).figure.axes[0]
        self.assertEqual(rendered.get_ylim(), (0, 2.5))
        self.assertIn(2.5, rendered.get_yticks())
        self.assertEqual([tick.get_text() for tick in rendered.get_xticklabels()], ["Condition A", "Condition B"])
        self.assertIn("2.5", [tick.get_text() for tick in rendered.get_yticklabels()])

    def test_manual_log_range_uses_scale_ticks_on_both_axes(self):
        recipe = self._recipe()
        recipe["axes"]["x"]["ticks"] = [1]
        recipe["axes"]["y"]["ticks"] = [1]
        rendered = render_plot_recipe(recipe, {
            "xscale": "log", "yscale": "log", "xlim": [1, 100], "ylim": [1, 100],
        }).figure.axes[0]
        self.assertEqual(rendered.get_xlim(), (1, 100))
        self.assertEqual(rendered.get_ylim(), (1, 100))
        self.assertIn(10, rendered.get_xticks())
        self.assertIn(10, rendered.get_yticks())

    def test_manual_xlim_extends_ticks_on_numeric_bar_axes(self):
        figure, axes = plt.subplots(figsize=(6, 4))
        axes.bar([0, 1, 2], [4, 5, 6])
        axes.set_xticks([0, 1, 2])
        recipe = recipe_from_matplotlib(figure, plot_key="01_numeric_bars")

        rendered = render_plot_recipe(recipe, {"xlim": [0, 5]}).figure.axes[0]
        self.assertEqual(rendered.get_xlim(), (0, 5))
        self.assertIn(5, rendered.get_xticks())

    def test_bar_preview_preserves_error_caps_and_grid_layering(self):
        figure, axes = plt.subplots()
        axes.set_axisbelow(True)
        axes.grid(True)
        axes.bar([0, 1], [2, 3], color="#336699")
        axes.errorbar([0, 1], [2, 3], yerr=[0.2, 0.3], fmt="none", capsize=5)
        axes.scatter([0, 1], [1.8, 3.2], color="black")
        recipe = recipe_from_matplotlib(figure, plot_key="01_bar_layers")

        rendered = render_plot_recipe(recipe)
        rendered_axes = rendered.figure.axes[0]
        cap_lines = [line for line in rendered_axes.lines if line.get_marker() == "_"]

        self.assertEqual(len(cap_lines), 2)
        self.assertTrue(rendered_axes.get_axisbelow())
        self.assertGreater(
            min(line.get_zorder() for line in cap_lines),
            max(patch.get_zorder() for patch in rendered_axes.patches),
        )
        rendered.figure.clear()

    def test_log_scale_uses_autoscale_when_canonical_limit_is_non_positive(self):
        recipe = self._recipe()
        recipe["axes"]["x"]["limits"] = [-0.5, 3.5]

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            rendered = render_plot_recipe(recipe, {"xscale": "log"})

        self.assertEqual(rendered.figure.axes[0].get_xscale(), "log")
        self.assertFalse(
            any("non-positive xlim" in str(warning.message) for warning in caught)
        )
        rendered.figure.clear()

    def test_condition_filter_removes_all_linked_artists_and_legend_entries(self):
        recipe = self._condition_recipe()
        rendered = render_plot_recipe(
            recipe,
            {
                "included_conditions": ["condition-a"],
                "auto_fit_conditions": True,
            },
        )
        axes = rendered.figure.axes[0]
        self.assertEqual(rendered.overrides["included_conditions"], ["condition-a"])
        self.assertTrue(rendered.overrides["auto_fit_conditions"])
        self.assertEqual(len(axes.lines), 1)
        self.assertEqual(
            len([patch for patch in axes.patches if isinstance(patch, Rectangle)]),
            1,
        )
        self.assertEqual(len(axes.collections[0].get_paths()), 1)
        error_bars = [
            collection
            for collection in axes.collections
            if isinstance(collection, LineCollection)
        ]
        self.assertEqual(len(error_bars), 1)
        self.assertEqual(len(error_bars[0].get_segments()), 1)
        self.assertEqual(len(axes.collections[-1].get_offsets()), 1)
        self.assertEqual(
            [text.get_text() for text in axes.get_legend().get_texts()],
            ["Condition A"],
        )
        self.assertLess(axes.get_xlim()[1], 5)
        rendered.figure.clear()

    def test_condition_filter_rejects_legacy_recipe_without_provenance(self):
        with self.assertRaisesRegex(PlotRecipeAdapterError, "requires a normal Plotting rerun"):
            normalize_plot_recipe_overrides(
                self._recipe(),
                {"included_conditions": ["condition-a"]},
            )


if __name__ == "__main__":
    unittest.main()
