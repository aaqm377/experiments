import unittest
from copy import deepcopy
from types import SimpleNamespace

import marimo as mo
from functions.main_hub.plot_edit_history import EditHistory
from functions.main_hub.condition_presets import condition_presets, apply_condition_presets, group_condition_presets, FIELD_LABELS
from functions.main_hub.views import plot_editor as view
from test_plot_editor_controls import _cell_defining


class PlotEditHistoryTests(unittest.TestCase):
    def test_leaf_deltas_preserve_unchanged_values_and_exact_null_and_missing(self):
        initial = {"title": "", "condition_styles": {"a": "#123456", "b": "unchanged"},
                   "width": 8, "nullable": None, "selection": ["a", "b"]}
        changed = {**initial, "title": "new", "width": None,
                   "condition_styles": {"a": "#654321", "b": "unchanged"}}
        history = EditHistory.start("plot", initial).record(changed)
        self.assertEqual({change.path for change in history.undo[-1]},
                         {("title",), ("width",), ("condition_styles", "a")})
        self.assertEqual(history.step().current, initial)
        self.assertEqual(history.step().step(True).current, changed)
        removed = deepcopy(changed)
        del removed["nullable"]
        self.assertEqual(history.record(removed).step().current, changed)
        changed["title"] = "external mutation"
        self.assertEqual(history.current["title"], "new")

    def test_redo_branch_bounds_and_noop(self):
        history = EditHistory.start("plot", {"title": "0"}, limit=2)
        for value in ("1", "2", "3"):
            history = history.record({"title": value})
        self.assertEqual(len(history.undo), 2)
        self.assertIs(history.record(history.current), history)
        undone = history.step()
        self.assertEqual(undone.current["title"], "2")
        branched = undone.record({"title": "different"})
        self.assertFalse(branched.redo)
        self.assertIs(branched.step(True), branched)
        self.assertEqual(history.step().step().step().current["title"], "1")

    def test_plot_context_changes_do_not_reuse_an_old_restore_seed(self):
        seed, _ = _cell_defining("plot_editor_default_values")
        restore = [("plot-a", 2, {"title": "edited"})]
        setters = lambda value: restore.__setitem__(0, value)
        values, revision = seed(lambda: restore[0], "plot-b", {"title": "baseline-b"}, setters)
        self.assertEqual((values, revision), ({"title": "baseline-b"}, 0))
        self.assertIsNone(restore[0][0])
        self.assertEqual(seed(lambda: restore[0], "plot-a", {"title": "baseline-a"}, setters)[0], {"title": "baseline-a"})

    def test_raw_invalid_json_and_palette_endpoints_restore_exactly(self):
        before = {"intervals": "[[0,1]]", "_history_aux": {"endpoints": {"Blue_low": "#123456", "Red_low": "#abcdef"}}}
        after = deepcopy(before)
        after["intervals"] = "[[0,"
        after["_history_aux"]["endpoints"]["Red_low"] = "#fedcba"
        history = EditHistory.start("plot", before).record(after)
        self.assertEqual(history.step().current, before)
        self.assertEqual(history.step().step(True).current, after)

    def test_restore_controls_clear_numbers_without_changing_unrelated_fields(self):
        factory, _ = _cell_defining("plot_editor_title")
        values = {"title": "Restored", "width_inches": None, "light_schedule_type": "intervals",
                  "light_schedule_intervals": "[[0,", "x_tick_rotation": None, "light_schedule_alpha": None}
        controls = factory(mo, values, object(), view)
        # These are returned widget values, not private Marimo implementation state.
        self.assertIn("Restored", [item.value for item in controls if hasattr(item, "value")])
        decoded = [view.range_controls.number_value(item.value)
                   if isinstance(item.value, dict) and item.value.get("kind") == "number" else item.value
                   for item in controls if hasattr(item, "value")]
        self.assertGreaterEqual(sum(value is None for value in decoded), 3)
        self.assertIsNone(view.restorable_number(mo, start=2, stop=30, value=None).value)

    def test_history_buttons_replay_without_writing_or_recording_an_extra_step(self):
        factory, _ = _cell_defining("plot_editor_history_controls")
        history = [EditHistory.start("key", {"title": "a"}).record({"title": "b"})]
        restore = [(None, 0, {})]
        pending = [None]
        buttons = []
        def button(**kwargs):
            buttons.append(kwargs)
            return mo.md(kwargs['label'])
        ui = SimpleNamespace(hstack=mo.hstack, ui=SimpleNamespace(button=button))
        factory(ui, lambda: history[0], lambda: restore[0], lambda: pending[0], "key",
                lambda value: history.__setitem__(0, value), lambda value: restore.__setitem__(0, value),
                lambda value: pending.__setitem__(0, value))
        buttons[0]['on_click'](None)
        self.assertEqual(history[0].current, {"title": "a"})
        self.assertEqual(restore[0], ("key", 1, {"title": "a"}))
        pending[0] = None  # The widget-restoration observer acknowledges completion.
        buttons[1]['on_click'](None)
        self.assertEqual(history[0].current, {"title": "b"})
        self.assertEqual(len(history[0].undo), 1)

    def test_observer_ignores_intermediate_widget_values_during_restore(self):
        observe, _ = _cell_defining("pending")
        history = [EditHistory.start("key", {"title": "a"}).record({"title": "b"}).step()]
        pending = [("key", history[0].current)]
        def run(values):
            observe(EditHistory, lambda: history[0], lambda: pending[0], "key", values,
                    lambda value: history.__setitem__(0, value), lambda value: pending.__setitem__(0, value))
        run({"title": "b"})
        self.assertTrue(history[0].redo)
        self.assertIsNotNone(pending[0])
        run({"title": "a"})
        self.assertIsNone(pending[0])
        self.assertTrue(history[0].redo)
        run({"title": "c"})
        self.assertFalse(history[0].redo)
        self.assertEqual(history[0].current, {"title": "c"})
        pending[0] = ("key", {"title": "unacknowledged"})
        observe(EditHistory, lambda: history[0], lambda: pending[0], None, {},
                lambda value: history.__setitem__(0, value), lambda value: pending.__setitem__(0, value))
        self.assertIsNone(history[0])
        self.assertIsNone(pending[0])


class ConditionPresetTests(unittest.TestCase):
    def test_grouped_builder_preserves_choices_and_applies_or_groups_in_source_order(self):
        presets = condition_presets(self.recipe())
        groups = group_condition_presets(presets)
        self.assertEqual([p.value for p in groups["parameter_2_value"]], ["0", "100", "200"])
        factory, dependencies = _cell_defining("plot_editor_preset_values")
        self.assertNotIn("plot_editor_condition_key", dependencies)
        field, values = factory(mo, groups, FIELD_LABELS)
        values._update({"parameter_2_value": ["100"]})
        field._update(["Selection"])
        values._update({"selection": ["amp"]})
        self.assertEqual(values.value["parameter_2_value"], [next(p.id for p in groups["parameter_2_value"] if p.value == "100")])
        render, _ = _cell_defining("plot_editor_presets_panel")
        buttons, applied = [], []
        def button(**options):
            buttons.append(options)
            return mo.md(options["label"])
        ui = SimpleNamespace(ui=SimpleNamespace(button=button), md=mo.md)
        panel, = render(ui, apply_condition_presets, SimpleNamespace(recipe=self.recipe()), presets,
            groups, field, values, FIELD_LABELS, "key", False, applied.append, view)
        self.assertIn("Parameter 2 value", panel.text)
        self.assertIn("Selection", panel.text)
        buttons[0]["on_click"](None)
        self.assertEqual(applied, [("key", ("n", "a", "b", "p", "c"), False)])

    def recipe(self):
        return {"conditions": [
            {"id": "n", "legend_metadata": {"control": "negative", "parameter_2_value": 0}},
            {"id": "a", "legend_metadata": {"control": "experimental", "parameter_2_value": 100, "selection": "kan"}},
            {"id": "b", "legend_metadata": {"control": "experimental", "parameter_2_value": "100.0", "selection": "kan"}},
            {"id": "p", "legend_metadata": {"control": "positive", "parameter_2_value": 0}},
            {"id": "c", "legend_metadata": {"control": "experimental", "parameter_2_value": 200, "selection": "amp"}},
        ]}

    def test_numeric_sets_include_every_control_and_allow_independent_changes(self):
        recipe = self.recipe()
        original = deepcopy(recipe)
        presets = condition_presets(recipe)
        preset = next(p for p in presets if p.label.startswith("parameter_2_value = 100 "))
        self.assertEqual(preset.condition_ids, ("n", "a", "b", "p"))
        selected = list(apply_condition_presets(presets, [preset.id]))
        selected.remove("a")
        selected.append("c")
        self.assertNotIn("a", selected)
        self.assertIn("c", selected)
        self.assertEqual(recipe, original)
        self.assertEqual(preset.condition_ids, ("n", "a", "b", "p"))

    def test_multiple_presets_union_and_unknown_ids_rejected(self):
        presets = condition_presets(self.recipe())
        selected = [p.id for p in presets if p.label.startswith("parameter_2_value = ")]
        self.assertEqual(set(apply_condition_presets(presets, selected)), {"a", "b", "c", "n", "p"})
        with self.assertRaises(ValueError):
            apply_condition_presets(presets, ["missing"])
        self.assertEqual(condition_presets({}), ())

    def test_precise_numeric_values_are_not_rounded_into_another_preset(self):
        recipe = self.recipe()
        recipe["conditions"][-1]["legend_metadata"]["parameter_2_value"] = "100.00000000000000001"
        presets = condition_presets(recipe)
        hundred = next(p for p in presets if p.label.startswith("parameter_2_value = 100 "))
        self.assertNotIn("c", hundred.condition_ids)
        self.assertTrue(any("100.00000000000000001" in p.label for p in presets))


if __name__ == "__main__":
    unittest.main()
