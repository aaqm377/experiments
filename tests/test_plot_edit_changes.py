"""Scoped recovery preserves other edits and the loaded version's reference."""
from copy import deepcopy
import unittest

from functions.main_hub.plot_edit_changes import describe_changes, reset_section, reset_condition
from functions.main_hub.plot_edit_history import EditHistory


class PlotEditChangesTests(unittest.TestCase):
    def setUp(self):
        self.starting = {"title": "Saved v3 title", "xlim": "[0, 10]", "ylim": "[0, 1]",
            "included_conditions": ("a", "b"), "line_width": 2.5,
            "condition_styles": {"a": "#123456 | -- | |", "b": "#654321 | - | o"},
            "standard_error_colors": {"a": "#777777"},
            "_history_aux": {"endpoints": {"Blue_low": "#123456"}}, "series": "{}"}

    def test_summary_groups_actual_changes_and_ignores_equivalent_json_and_navigation(self):
        current = deepcopy(self.starting)
        current.update(xlim="[0.0,10.0]", included_conditions=["a", "b"], inspector="a", section="Axes")
        self.assertFalse(describe_changes(self.starting, current))
        current.update(title="<script>", ylim="unfinished", line_width=4)
        current["condition_styles"]["a"] = "#abcdef | : | D"
        changes = describe_changes(self.starting, current)
        self.assertEqual({item.section for item in changes}, {"Title & legend", "Axes", "Appearance"})
        self.assertEqual(len(changes), 4)
        self.assertEqual(next(item.after for item in changes if item.field == "condition_styles"), "1 entry changed")
        details = next(item.details for item in changes if item.field == "condition_styles")
        self.assertEqual(details, (("a", "Color", "#123456", "#abcdef"), ("a", "Line style", "--", ":"), ("a", "Marker", "|", "D")))
        from functions.main_hub.views.plot_editor import changes_summary
        rendered = changes_summary(changes).text
        self.assertIn("#123456 → #abcdef", rendered)
        self.assertIn("Marker: | → D", rendered)

    def test_section_reset_is_atomic_preserves_other_invalid_drafts_and_palette_memory(self):
        current = deepcopy(self.starting)
        current.update(title="Another title", ylim="bad", line_width=8)
        current["_history_aux"]["endpoints"]["Blue_low"] = "#ffffff"
        frozen = deepcopy(current)
        reset = reset_section(self.starting, current, "Appearance")
        self.assertEqual(current, frozen)
        self.assertEqual(reset["line_width"], 2.5)
        self.assertEqual(reset["_history_aux"], self.starting["_history_aux"])
        self.assertEqual((reset["title"], reset["ylim"]), ("Another title", "bad"))
        history = EditHistory.start("v3", current).record(reset)
        self.assertEqual(len(history.undo), 1)
        self.assertEqual(history.step().current, current)
        self.assertEqual(history.step().step(True).current, reset)
        self.assertIs(history.record(reset), history)

    def test_condition_reset_keeps_visibility_other_conditions_and_global_settings(self):
        current = deepcopy(self.starting)
        current["condition_styles"] = {"a": "#ffffff | : | D", "b": "#abcdef | -. | s"}
        current["standard_error_colors"]["a"] = "#888888"
        current.update(included_conditions=("b",), line_width=9, gradient_enabled=True)
        reset = reset_condition(self.starting, current, "a")
        self.assertEqual(reset["condition_styles"]["a"], self.starting["condition_styles"]["a"])
        self.assertEqual(reset["standard_error_colors"]["a"], "#777777")
        self.assertEqual(reset["condition_styles"]["b"], current["condition_styles"]["b"])
        for field in ("included_conditions", "line_width", "gradient_enabled"):
            self.assertEqual(reset[field], current[field])
        self.assertEqual(reset_condition(self.starting, current, None), current)

    def test_summary_escapes_user_text_and_shows_reference(self):
        from functions.main_hub.views.plot_editor import changes_summary
        current = {**self.starting, "title": "<script>alert(1)</script>"}
        text = changes_summary(describe_changes(self.starting, current)).text
        self.assertIn("Saved v3 title", text)
        self.assertIn("&lt;script&gt;", text)
        self.assertNotIn("<script>", text)
        self.assertIn("Changes from starting settings (1)", text)

    def test_condition_and_error_color_details_are_escaped(self):
        from functions.main_hub.views.plot_editor import changes_summary
        initial = {"standard_error_colors": {"<condition>": "#111111"}}
        current = {"standard_error_colors": {"<condition>": "#222222"}}
        text = changes_summary(describe_changes(initial, current)).text
        self.assertIn("&lt;condition&gt;", text)
        self.assertIn("StdE color: #111111 → #222222", text)
        self.assertNotIn("<condition>", text)
