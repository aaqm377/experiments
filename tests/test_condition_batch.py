"""Property-scoped batch edits, capabilities and separation from visibility."""

from copy import deepcopy
from types import SimpleNamespace
import unittest

from functions.main_hub.condition_batch import batch_appearance_summary, batch_appearance_update
from functions.main_hub.plot_editor import PlotEditorError


class ConditionBatchTests(unittest.TestCase):
    def setUp(self):
        self.plot = SimpleNamespace(recipe={"conditions": [{"id": identity} for identity in ("n", "a", "b", "c")],
            "series": [{"mark": "line", "condition_id": "n"}, {"mark": "line", "condition_id": "a"},
                       {"mark": "bar", "condition_id": "b"}, {"mark": "point", "condition_id": "c"}]})
        self.fields = {"condition_styles": {"n": "#111111 | -- | s", "a": "#222222 | - | o", "b": "#333333 | - | none"},
            "standard_error_colors": {"a": "#aaaaaa", "b": "#bbbbbb"}, "included_conditions": ("n", "b"),
            "gradient_enabled": True, "markers_visible": False, "title": "Untouched"}

    def test_mixed_summary_reports_independent_capabilities(self):
        summary = batch_appearance_summary(self.plot, self.fields, ("n", "a", "b", "c"))
        self.assertEqual(summary["color"], {"count": 3, "value": "Mixed"})
        self.assertEqual(summary["linestyle"]["count"], 2)
        self.assertEqual(summary["standard_error_color"]["count"], 2)
        self.assertEqual(batch_appearance_summary(self.plot, self.fields, ("c",))["color"]["value"], "Not available")

    def test_only_checked_properties_and_explicit_targets_change(self):
        before = deepcopy(self.fields)
        update = batch_appearance_update(self.plot, self.fields, ("b", "a", "c"),
            {"color": "#123456", "linestyle": ":", "marker": "|", "standard_error_color": "#abcdef"})
        self.assertEqual(update.changed_conditions, ("a", "b"))
        self.assertEqual(update.fields["condition_styles"]["a"], "#123456 | : | |")
        self.assertEqual(update.fields["condition_styles"]["b"], "#123456 | - | none")
        self.assertEqual(update.fields["condition_styles"]["n"], before["condition_styles"]["n"])
        self.assertEqual(update.fields["standard_error_colors"], {"a": "#abcdef", "b": "#abcdef"})
        self.assertEqual(len(update.warnings), 4)
        for name in ("included_conditions", "gradient_enabled", "markers_visible", "title"):
            self.assertEqual(update.fields[name], before[name])
        self.assertEqual(self.fields, before)

    def test_single_property_preserves_other_styles_and_errors(self):
        update = batch_appearance_update(self.plot, self.fields, ("a", "b"), {"color": "#123456"})
        self.assertEqual(update.fields["condition_styles"]["a"], "#123456 | - | o")
        self.assertEqual(update.fields["standard_error_colors"], self.fields["standard_error_colors"])
        self.assertFalse(update.warnings)

    def test_noop_and_invalid_requests_are_explicit(self):
        update = batch_appearance_update(self.plot, self.fields, ("a",), {"color": "#222222"})
        self.assertEqual(update.changed_conditions, ())
        self.assertEqual(update.fields, self.fields)
        for selected, changes in (((), {"color": "#123456"}), (("a",), {}), (("missing",), {"color": "#123456"}),
                                  (("c",), {"marker": "s"}), (("a",), {"color": "#"}), (("a",), {"marker": None})):
            with self.subTest(selected=selected, changes=changes), self.assertRaises(PlotEditorError):
                batch_appearance_update(self.plot, self.fields, selected, changes)


if __name__ == "__main__":
    unittest.main()
