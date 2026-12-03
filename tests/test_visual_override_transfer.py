"""Cross-plot transfer must use ownership, never positional artist numbers."""

import copy
import unittest

from functions.main_hub.visual_override_transfer import (
    remap_visual_overrides, visual_override_source_layout,
)


def recipe(conditions):
    return {"conditions": [{"id": value} for value in conditions], "series": [
        {"id": f"line-{index}", "mark": "line", "condition_id": value}
        for index, value in enumerate(conditions, 1)]}


def signature(data):
    return {"producer_module": "lum_graph", "series_marks": [s["mark"] for s in data["series"]]}


def transfer(source, target, overrides, layout=True):
    return remap_visual_overrides(signature(source), signature(target),
        visual_override_source_layout(source) if layout else None, target, overrides)


class VisualOverrideTransferTests(unittest.TestCase):
    def test_counts_and_order_may_differ_but_styles_follow_condition_identity(self):
        source, target = recipe(["A", "B"]), recipe(["B", "extra", "A"])
        options = {"title": "Shared", "x_tick_fontsize": 16, "light_schedule": {
            "type": "intervals", "unit": "minutes", "intervals": [[60, 70]]},
            "series": {"line-1": {"color": "#123456"}}}
        original = copy.deepcopy((source, target, options))
        mapped, warnings = transfer(source, target, options)
        self.assertEqual(mapped["series"], {"line-3": {"color": "#123456"}})
        self.assertEqual(mapped["light_schedule"], options["light_schedule"])
        self.assertEqual(mapped["x_tick_fontsize"], 16)
        self.assertFalse(warnings)
        self.assertEqual((source, target, options), original)

    def test_missing_source_conditions_are_skipped_and_reported(self):
        source, target = recipe(["A", "B", "C"]), recipe(["B"])
        mapped, warnings = transfer(source, target, {
            "title": "Shared", "condition_colors": {"A": "red", "B": "blue"},
            "standard_error_colors": {"A": "red", "B": "cyan"},
            "included_conditions": ["A", "B"], "auto_fit_conditions": True,
            "series": {"line-1": {"marker": "s"}, "line-2": {"marker": "o"}}})
        self.assertEqual(mapped["condition_colors"], {"B": "blue"})
        self.assertEqual(mapped["standard_error_colors"], {"B": "cyan"})
        self.assertEqual(mapped["included_conditions"], ["B"])
        self.assertEqual(mapped["series"], {"line-1": {"marker": "o"}})
        self.assertIn("Unmatched source conditions", " ".join(warnings))
        self.assertIn("line-1", " ".join(warnings))

    def test_no_selection_match_keeps_target_selection_instead_of_blanking(self):
        mapped, warnings = transfer(recipe(["A"]), recipe(["B"]), {
            "included_conditions": ["A"], "auto_fit_conditions": True, "grid": True})
        self.assertEqual(mapped, {"grid": True})
        self.assertIn("target selection was kept", " ".join(warnings))

    def test_ambiguous_source_or_target_ownership_never_guesses(self):
        for source, target in ((recipe(["A", "A"]), recipe(["A"])),
                               (recipe(["A"]), recipe(["A", "A"]))):
            mapped, warnings = transfer(source, target, {"series": {"line-1": {"color": "red"}}})
            self.assertEqual(mapped["series"], {})
            self.assertIn("ambiguous", " ".join(warnings))

    def test_unowned_styles_are_not_matched_even_by_equal_artist_numbers(self):
        source = recipe(["A"])
        source["series"][0].pop("condition_id")
        mapped, warnings = transfer(source, source, {"series": {"line-1": {"color": "red"}}})
        self.assertEqual(mapped["series"], {})
        self.assertTrue(warnings)

    def test_legacy_payload_can_transfer_general_options_but_not_positional_styles(self):
        mapped, warnings = transfer(recipe(["A"]), recipe(["B", "C"]),
            {"grid": True, "series": {"line-1": {"color": "red"}}}, layout=False)
        self.assertEqual(mapped, {"grid": True})
        self.assertIn("Copy fresh JSON", " ".join(warnings))

    def test_chart_types_must_match_even_with_overlapping_artist_kinds(self):
        target_type = {"producer_module": "bar_graph", "series_marks": ["bar", "line", "point"]}
        source_type = {"producer_module": "bar_graph", "series_marks": ["line", "point"]}
        for source, target in ((source_type, target_type), (target_type, source_type)):
            with self.assertRaisesRegex(ValueError, "different plot type"):
                remap_visual_overrides(source, target, None, recipe(["B"]), {"grid": True})

    def test_line_formatting_transfers_across_producers_and_optional_bands(self):
        source, target = recipe(["A"]), recipe(["A"])
        source["series"].append({"id": "band", "mark": "polygon", "condition_id": "A"})
        target_type = {**signature(target), "producer_module": "another_line_producer"}
        mapped, warnings = remap_visual_overrides(
            signature(source), target_type, visual_override_source_layout(source), target,
            {"grid": True, "series": {"line-1": {"linewidth": 3}, "band": {"alpha": 0.5}}},
        )
        self.assertEqual(mapped, {"grid": True, "series": {"line-1": {"linewidth": 3}}})
        self.assertIn("band", " ".join(warnings))

    def test_invalid_chart_metadata_is_rejected(self):
        for marks in (None, "line", [1]):
            with self.assertRaisesRegex(ValueError, "valid series marks"):
                remap_visual_overrides({"series_marks": marks}, signature(recipe(["B"])), None, {}, {})

    def test_duplicate_or_malformed_ownership_metadata_is_rejected(self):
        source = recipe(["A"])
        for layout in ({"series": [None]}, {"series": [{"id": "line-1"}]},
                       {"series": visual_override_source_layout(source)["series"] * 2}):
            with self.assertRaisesRegex(ValueError, "ownership metadata"):
                remap_visual_overrides(signature(source), signature(source), layout,
                    source, {"series": {"line-1": {"color": "red"}}})


if __name__ == "__main__":
    unittest.main()
