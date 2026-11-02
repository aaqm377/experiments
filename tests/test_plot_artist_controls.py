"""Marker and uncertainty controls preserve means, caps and scientific data."""

import copy
import unittest
import matplotlib.pyplot as plt
from matplotlib.colors import to_hex

from functions.main_hub.plot_artist_controls import (
    prepare_artist_controls, standard_error_color_defaults, uncertainty_series_ids,
)
from functions.main_hub.plot_recipe_adapter import render_plot_recipe, PlotRecipeAdapterError
from functions.plotting.plot_recipes import recipe_from_matplotlib, set_plot_recipe_context, tag_errorbar_artists


def example_recipe(bar=False):
    figure, axes = plt.subplots()
    if bar:
        bars = axes.bar([0, 1], [2, 4], color=["#112233", "#445566"])
        for patch, identity in zip(bars, ("a", "b")):
            patch._experiment_condition_id = identity
        fmt = "none"
    else:
        fmt = "o-"
        band = axes.fill_between([0, 1], [1.8, 3.8], [2.2, 4.2], color="#aa8844", alpha=0.2)
        band._experiment_condition_id = "a"
    errors = axes.errorbar([0, 1], [2, 4], yerr=[0.2, 0.3], fmt=fmt, capsize=4, color="#336699")
    tag_errorbar_artists(errors, ["a", "b"])
    points = axes.scatter([0, 1], [2.05, 4.05], color=["#ee2211", "#11ee22"])
    points._experiment_condition_ids = ["a", "b"]
    set_plot_recipe_context(figure, {"conditions": [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}]})
    recipe = recipe_from_matplotlib(figure, plot_key="example", producer={"module": "test"})
    plt.close(figure)
    return recipe


class PlotArtistControlTests(unittest.TestCase):
    def test_line_width_changes_only_data_lines_without_mutating_recipe(self):
        recipe = example_recipe()
        original = copy.deepcopy(recipe)
        mean = next(item for item in recipe["series"] if item.get("role") == "data")
        baseline = render_plot_recipe(recipe).figure.axes[0]
        rendered = render_plot_recipe(recipe, {"line_width": 4.25, "series": {mean["id"]: {"linewidth": 8}}})
        axes = rendered.figure.axes[0]
        data_line = next(line for line in axes.lines if line.get_marker() == "o")
        self.assertEqual(data_line.get_linewidth(), 4.25)
        self.assertEqual([line.get_linewidth() for line in axes.lines if line.get_marker() == "_"],
                         [line.get_linewidth() for line in baseline.lines if line.get_marker() == "_"])
        self.assertEqual([line.get_linewidth() for line in axes.get_xgridlines()],
                         [line.get_linewidth() for line in baseline.get_xgridlines()])
        self.assertEqual(recipe, original)
        rendered.figure.clear()
        baseline.figure.clear()

    def test_blank_line_width_preserves_original_and_invalid_widths_are_rejected(self):
        recipe = example_recipe()
        baseline = render_plot_recipe(recipe)
        original = render_plot_recipe(recipe, {"line_width": None})
        self.assertEqual([line.get_linewidth() for line in original.figure.axes[0].lines],
                         [line.get_linewidth() for line in baseline.figure.axes[0].lines])
        baseline.figure.clear()
        original.figure.clear()
        for width in (-1, 0, 0.01, 31, True, "4", float("nan"), float("inf")):
            with self.subTest(width=width), self.assertRaises(PlotRecipeAdapterError):
                render_plot_recipe(recipe, {"line_width": width})

    def test_capture_marks_caps_and_segments_but_not_mean_as_uncertainty(self):
        recipe = example_recipe()
        errors = uncertainty_series_ids(recipe)
        means = [s for s in recipe["series"] if s["mark"] == "line"]
        self.assertTrue(means)
        self.assertTrue(all(s["id"] not in errors for s in means))
        self.assertTrue(any(s.get("role") == "uncertainty" for s in recipe["series"]))
        self.assertEqual(set(standard_error_color_defaults(recipe)), {"a", "b"})

    def test_markers_off_keeps_means_and_error_caps_but_hides_scatter(self):
        recipe = example_recipe()
        before = copy.deepcopy(recipe)
        rendered = render_plot_recipe(recipe, {"markers_visible": False})
        axes = rendered.figure.axes[0]
        self.assertTrue(any(line.get_marker() == "none" and line.get_linestyle() != "None" for line in axes.lines))
        self.assertEqual(sum(line.get_marker() == "_" for line in axes.lines), 2)
        self.assertEqual(len(axes.collections), 1)  # Error segments remain; scatter does not.
        self.assertEqual(recipe, before)
        rendered.figure.clear()

    def test_error_visibility_is_independent_of_markers_and_preserves_bar_heights(self):
        recipe = example_recipe(bar=True)
        rendered = render_plot_recipe(recipe, {"standard_error_visible": False})
        axes = rendered.figure.axes[0]
        self.assertEqual([bar.get_height() for bar in axes.patches], [2, 4])
        self.assertFalse(axes.lines)  # No caps.
        self.assertEqual(len(axes.collections), 1)  # Replicate points remain.
        rendered.figure.clear()
        hidden = render_plot_recipe(recipe, {"standard_error_visible": False, "markers_visible": False})
        self.assertFalse(hidden.figure.axes[0].collections)
        self.assertEqual([bar.get_height() for bar in hidden.figure.axes[0].patches], [2, 4])
        hidden.figure.clear()

    def test_condition_error_colors_split_aligned_caps_and_segments_without_recoloring_data(self):
        for bar in (False, True):
            recipe = example_recipe(bar=bar)
            original = copy.deepcopy(recipe)
            rendered = render_plot_recipe(recipe, {"standard_error_colors": {"a": "#ff00ff", "b": "#00ffff"}})
            axes = rendered.figure.axes[0]
            caps = [line for line in axes.lines if line.get_marker() == "_"]
            self.assertEqual({to_hex(line.get_color()) for line in caps}, {"#ff00ff", "#00ffff"})
            segments = [collection for collection in axes.collections if hasattr(collection, "get_segments")]
            self.assertEqual({to_hex(collection.get_colors()[0]) for collection in segments}, {"#ff00ff", "#00ffff"})
            scatter = [collection for collection in axes.collections if hasattr(collection, "get_offsets") and not hasattr(collection, "get_segments")]
            self.assertEqual([to_hex(c) for c in scatter[0].get_facecolors()], ["#ee2211", "#11ee22"])
            if bar:
                self.assertEqual([to_hex(p.get_facecolor()) for p in axes.patches], ["#112233", "#445566"])
            else:
                self.assertEqual(to_hex(axes.patches[0].get_facecolor()), "#ff00ff")
                self.assertEqual(to_hex(next(line for line in axes.lines if line.get_marker() == "o").get_color()), "#336699")
            self.assertEqual(recipe, original)
            rendered.figure.clear()

    def test_legacy_owned_caps_are_detected_without_hiding_unowned_geometry(self):
        recipe = example_recipe()
        for item in recipe["series"]:
            item.pop("role", None)
        unowned = {"id": "unowned", "mark": "polygon", "polygons": [], "style": {}}
        recipe["series"].append(unowned)
        errors = uncertainty_series_ids(recipe)
        self.assertNotIn("unowned", errors)
        self.assertTrue(any(s["id"] in errors and s["mark"] == "point" for s in recipe["series"]))

    def test_error_color_keeps_alpha_embedded_in_captured_rgba(self):
        recipe = example_recipe()
        band = next(item for item in recipe["series"] if item["mark"] == "polygon")
        band["style"].update(facecolor=[[0.1, 0.2, 0.3, 0.25]], alpha=None)
        rendered = render_plot_recipe(recipe, {"standard_error_colors": {"a": "#ff00ff"}})
        self.assertEqual(rendered.figure.axes[0].patches[0].get_facecolor(), (1, 0, 1, 0.25))
        rendered.figure.clear()

    def test_explicit_data_role_prevents_underscore_markers_becoming_error_caps(self):
        recipe = example_recipe()
        mean = next(item for item in recipe["series"] if item.get("role") == "data")
        mean["mark"] = "point"
        mean["style"].update(marker="_", linestyle="none")
        self.assertNotIn(mean["id"], uncertainty_series_ids(recipe))
        _, effective = prepare_artist_controls(recipe, {}, markers_visible=False)
        self.assertFalse(effective[mean["id"]]["visible"])

    def test_manual_invalid_options_are_rejected(self):
        recipe = example_recipe()
        for options in ({"markers_visible": "false"}, {"standard_error_visible": 0},
                        {"standard_error_colors": {"unknown": "red"}}, {"standard_error_colors": {"a": "#"}}):
            with self.subTest(options=options), self.assertRaises(PlotRecipeAdapterError):
                render_plot_recipe(recipe, options)

    def test_controls_override_advanced_marker_choices_but_on_preserves_choices(self):
        recipe = example_recipe()
        line = next(s for s in recipe["series"] if s["mark"] == "line")
        _, off = prepare_artist_controls(recipe, {line["id"]: {"marker": "s"}}, markers_visible=False)
        self.assertEqual(off[line["id"]]["marker"], "none")
        _, on = prepare_artist_controls(recipe, {line["id"]: {"marker": "s"}}, markers_visible=True)
        self.assertEqual(on[line["id"]]["marker"], "s")


if __name__ == "__main__":
    unittest.main()
