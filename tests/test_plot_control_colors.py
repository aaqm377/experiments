"""Mixed control/experimental colors and replicate-point border regressions."""

import copy
import unittest

import matplotlib.pyplot as plt
from matplotlib.colors import to_hex

from functions.plotting.plot_recipes import recipe_from_matplotlib, set_plot_recipe_context
from functions.main_hub.plot_recipe_adapter import render_plot_recipe, normalize_plot_recipe_overrides, PlotRecipeAdapterError


class PlotControlColorTests(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def recipe(self, bars=True):
        figure, axes = plt.subplots()
        ids = ("neg", "exp-a", "pos", "exp-b", "unknown")
        roles = ("negative", "experimental", "positive", "experimental", None)
        colors = ("#eeeeee", "#112233", "#555555", "#aabbcc", "#123456")
        for index, (identity, color) in enumerate(zip(ids, colors)):
            if bars:
                artist = axes.bar([index], [index + 1], color=color)[0]
            else:
                artist = axes.plot([0, 1], [index, index + 1], color=color, marker="o")[0]
            artist._experiment_condition_id = identity
            points = axes.scatter([index, index + .1], [index + 1, index + 1.1],
                                  color=["#663399", "#ff9900"], edgecolors="none")
            points._experiment_condition_id = identity
        set_plot_recipe_context(figure, {"conditions": [
            {"id": identity, "label": identity, "legend_metadata": {"control": role}}
            for identity, role in zip(ids, roles)
        ]})
        return recipe_from_matplotlib(figure, plot_key="mixed")

    def test_gradient_excludes_controls_and_unknown_roles_and_keeps_point_faces(self):
        recipe = self.recipe()
        original = copy.deepcopy(recipe)
        gradient = {"enabled": True, "palette": "Custom", "low": "#00ff00", "high": "#0000ff",
                    "negative": "#cccccc", "positive": "#333333", "flat": "#999999"}
        axes = render_plot_recipe(recipe, {"gradient": gradient, "point_borders": True}).figure.axes[0]
        self.assertEqual([to_hex(bar.get_facecolor()) for bar in axes.patches],
                         ["#cccccc", "#00ff00", "#333333", "#0000ff", "#123456"])
        for points in axes.collections:
            self.assertEqual([to_hex(color) for color in points.get_facecolors()], ["#663399", "#ff9900"])
            self.assertEqual([to_hex(color) for color in points.get_edgecolors()], ["#000000"])
            self.assertEqual(list(points.get_linewidths()), [1])
        self.assertEqual(recipe, original)

    def test_off_is_flat_controls_are_independent_and_point_borders_are_off(self):
        gradient = {"enabled": False, "flat": "#778899", "negative": "#abcdef", "positive": "#fedcba"}
        axes = render_plot_recipe(self.recipe(), {
            "gradient": gradient, "point_borders": False,
            "condition_colors": {"exp-a": "#ff00ff", "neg": "#010203"},
        }).figure.axes[0]
        self.assertEqual([to_hex(bar.get_facecolor()) for bar in axes.patches],
                         ["#010203", "#ff00ff", "#fedcba", "#778899", "#123456"])
        for points in axes.collections:
            self.assertEqual([to_hex(color) for color in points.get_facecolors()], ["#663399", "#ff9900"])
            self.assertEqual(len(points.get_edgecolors()), 0)
            self.assertEqual(list(points.get_linewidths()), [0])

    def test_line_graph_markers_can_follow_gradient_and_border_toggle(self):
        for border in (False, True):
            with self.subTest(border=border):
                axes = render_plot_recipe(self.recipe(bars=False), {
                    "gradient": {"enabled": True, "low": "#00ff00", "high": "#0000ff"},
                    "point_borders": border,
                }).figure.axes[0]
                self.assertEqual(to_hex(axes.lines[1].get_color()), "#00ff00")
                self.assertEqual(to_hex(axes.lines[3].get_color()), "#0000ff")
                self.assertEqual(to_hex(axes.lines[0].get_color()), "#eeeeee")
                self.assertEqual(axes.lines[1].get_markeredgecolor(), "black" if border else "none")
                self.assertEqual(to_hex(axes.collections[1].get_facecolors()[0]), "#00ff00")

    def test_control_hex_and_border_validation(self):
        for overrides in ({"gradient": {"negative": "invalid"}}, {"point_borders": "yes"}):
            with self.subTest(overrides=overrides), self.assertRaises(PlotRecipeAdapterError):
                normalize_plot_recipe_overrides(self.recipe(), overrides)

    def test_border_off_preserves_error_bar_caps(self):
        figure, axes = plt.subplots()
        axes.errorbar([1, 2], [3, 4], yerr=[.1, .2], capsize=5, fmt="none", color="black")
        recipe = recipe_from_matplotlib(figure, plot_key="caps")
        rendered = render_plot_recipe(recipe, {"point_borders": False}).figure.axes[0]
        caps = [line for line in rendered.lines if line.get_marker() == "_"]
        self.assertEqual(len(caps), 2)
        self.assertTrue(all(line.get_markeredgewidth() > 0 for line in caps))

    def test_filtered_shared_points_keep_their_original_face_colors(self):
        recipe = self.recipe()
        points = next(item for item in recipe["series"] if item["mark"] == "point")
        points.pop("condition_id")
        points["condition_ids"] = ["exp-a", "exp-b"]
        recipe["series"] = [*([item for item in recipe["series"] if item["mark"] == "bar"]), points]
        rendered = render_plot_recipe(recipe, {
            "included_conditions": ["exp-b"], "point_borders": True,
            "gradient": {"enabled": True},
        }).figure.axes[0]
        self.assertEqual(len(rendered.collections[0].get_offsets()), 1)
        self.assertEqual(to_hex(rendered.collections[0].get_facecolors()[0]), "#ff9900")
