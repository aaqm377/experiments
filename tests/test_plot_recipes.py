"""Tests for portable recipes recorded with canonical plotting output."""

from __future__ import annotations

import unittest

import matplotlib.pyplot as plt
import pandas as pd

from functions.plotting.plot_recipes import (
    condition_recipe_context,
    artist_snapshot,
    recipe_from_matplotlib,
    set_plot_recipe_context,
    tag_errorbar_artists,
    tag_new_category_bars,
    tag_new_category_points,
    tag_new_condition_artists,
    validate_plot_recipe,
)


class PlotRecipeTests(unittest.TestCase):
    def tearDown(self) -> None:
        plt.close("all")

    def test_recipe_preserves_rendered_series_axes_and_context(self):
        figure, axes = plt.subplots(figsize=(6, 4))
        line = axes.plot([0, 1], [2, 4], label="mean", color="#123456", marker="o")[0]
        points = axes.scatter([0.5], [3], s=20)
        bars = axes.bar([2], [5], width=0.8, color="#abcdef")
        line._experiment_condition_id = "condition-a"
        points._experiment_condition_ids = ("condition-a",)
        bars[0]._experiment_condition_id = "condition-a"
        axes.axvspan(0.25, 0.5, ymin=0.8, ymax=1, color="#00c0ff", alpha=0.35)
        axes.set_title("Example plot")
        axes.set_xlabel("Hours")
        axes.set_ylabel("Signal")
        axes.set_yscale("log")
        axes.title.set_fontsize(20)
        axes.xaxis.label.set_fontsize(16)
        axes.tick_params(axis="x", labelsize=12)
        set_plot_recipe_context(
            figure,
            {
                "plot_kind": "mean_line",
                "encoding": {"x": "time", "y": "mean_signal"},
                "data": {"grouped": {"row_count": 2}},
                "conditions": [{"id": "condition-a", "label": "Condition A"}],
            },
        )

        recipe = recipe_from_matplotlib(
            figure,
            plot_key="01_example_plot",
            producer={"module": "test"},
        )

        validate_plot_recipe(recipe)
        self.assertEqual(recipe["plot_key"], "01_example_plot")
        self.assertEqual(recipe["axes"]["x"]["label"], "Hours")
        self.assertEqual(recipe["axes"]["y"]["scale"], "log")
        self.assertEqual(recipe["source"]["plot_kind"], "mean_line")
        self.assertEqual(recipe["series"][0]["x"], [0.0, 1.0])
        self.assertTrue(any(item["mark"] == "point" for item in recipe["series"]))
        self.assertTrue(any(item["mark"] == "bar" for item in recipe["series"]))
        span = next(item for item in recipe["series"] if item["mark"] == "span")
        self.assertEqual(span["x_start"], 0.25)
        self.assertEqual(span["ymin"], 0.8)
        self.assertEqual(recipe["axes"]["title_style"]["fontsize"], 20.0)
        self.assertEqual(recipe["axes"]["x"]["label_style"]["fontsize"], 16.0)
        self.assertEqual(recipe["axes"]["x"]["tick_label_style"]["fontsize"], 12.0)
        self.assertEqual(recipe["conditions"], [{"id": "condition-a", "label": "Condition A"}])
        self.assertEqual(recipe["series"][0]["condition_id"], "condition-a")
        self.assertEqual(
            next(item for item in recipe["series"] if item["mark"] == "bar")["values"][0]["condition_id"],
            "condition-a",
        )

    def test_recipe_requires_a_stable_plot_key(self):
        figure, _ = plt.subplots()
        recipe = recipe_from_matplotlib(figure, plot_key="01_example")
        recipe["plot_key"] = ""
        with self.assertRaisesRegex(ValueError, "plot_key"):
            validate_plot_recipe(recipe)

    def test_recipe_ignores_non_bar_patch_overlays(self):
        figure, axes = plt.subplots()
        axes.plot([0, 1], [2, 3], label="signal")
        axes.axvspan(0.25, 0.75, alpha=0.2)

        recipe = recipe_from_matplotlib(figure, plot_key="01_overlay")

        self.assertFalse(any(item["mark"] == "bar" for item in recipe["series"]))

    def test_condition_context_uses_full_unique_label_identity(self):
        context = condition_recipe_context(
            pd.DataFrame(
                {
                    "unique_label": [
                        "A | RFP | 1 uM",
                        "A | RFP | 1 uM",
                        "B | GFP | 2 uM",
                    ],
                    "condition_reporter": ["A", "A", "B"],
                }
            ),
            plot_family="line",
            recompute_controls={"normalization": "df_transform"},
        )

        self.assertEqual(context["condition_identity"]["column"], "unique_label")
        self.assertEqual(len(context["conditions"]), 2)
        self.assertEqual(
            context["recompute_controls"]["normalization"], "df_transform"
        )
        self.assertEqual(context["conditions"][0]["id"], "A | RFP | 1 uM")

    def test_shared_provenance_helpers_tag_line_bar_error_and_points(self):
        figure, axes = plt.subplots()
        before = artist_snapshot(axes)
        axes.plot([0, 1], [1, 2])
        axes.fill_between([0, 1], [0.8, 1.8], [1.2, 2.2])
        tag_new_condition_artists(axes, before, "condition-a")
        errorbars = axes.errorbar([0, 1], [1, 2], yerr=[0.1, 0.2], fmt="none")
        tag_errorbar_artists(errorbars, ("condition-a", "condition-b"))
        before = artist_snapshot(axes)
        axes.bar([0, 1], [2, 3])
        tag_new_category_bars(axes, before, ("condition-a", "condition-b"))
        before = artist_snapshot(axes)
        axes.scatter([0, 1], [1.5, 2.5])
        tag_new_category_points(axes, before, ("condition-a", "condition-b"))

        recipe = recipe_from_matplotlib(figure, plot_key="01_tagged")
        self.assertEqual(recipe["series"][0]["condition_id"], "condition-a")
        bar_values = next(series for series in recipe["series"] if series["mark"] == "bar")["values"]
        self.assertEqual([value["condition_id"] for value in bar_values], ["condition-a", "condition-b"])


if __name__ == "__main__":
    unittest.main()
