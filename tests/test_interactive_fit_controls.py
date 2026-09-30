"""Notebook reload defaults and explicit revision-save wiring."""

import ast
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

import marimo as mo


def _cell(name):
    path = Path(__file__).resolve().parents[1] / "main_hub.py"
    module = ast.parse(path.read_text())
    function = next(node for node in module.body if isinstance(node, ast.FunctionDef)
                    and any(isinstance(item, ast.Name) and isinstance(item.ctx, ast.Store) and item.id == name
                            for item in ast.walk(node)))
    function.decorator_list = []
    namespace = {}
    exec(compile(ast.Module(body=[function], type_ignores=[]), str(path), "exec"), namespace)
    return namespace["_"]


class InteractiveFitControlTests(unittest.TestCase):
    def test_reload_seeds_selectors_range_and_rationale_not_first_choices(self):
        defaults = {"x_column": "parameter_1_value", "condition_id": "wanted", "output_id": "signal",
                    "fit_family": "linear", "range": (1, 2), "rationale": "Saved rationale"}
        catalog = SimpleNamespace(
            conditions=[SimpleNamespace(label="Other", id="other"), SimpleNamespace(label="Wanted", id="wanted")],
            outputs=[SimpleNamespace(label="Other output", id="other"), SimpleNamespace(label="Signal", id="signal")],
        )
        factory = _cell("interactive_curve_fit_condition_selector")
        condition, model, output = factory(catalog, defaults, object(), mo, lambda: ("hill", "linear"))
        self.assertEqual((condition.value, output.value, model.value), ("wanted", "signal", "linear"))
        x, = _cell("interactive_curve_fit_x_selector")(defaults, mo)
        self.assertEqual(x.value, "parameter_1_value")
        series = SimpleNamespace(condition_id="wanted", output_id="signal", aggregate_timepoints=(0, 1, 2, 3))
        bounds, = _cell("interactive_curve_fit_range")(series, defaults, mo)
        self.assertEqual(bounds.value, {"start": 1, "end": 2})
        rationale, = _cell("interactive_curve_fit_rationale")(defaults, mo)
        self.assertEqual(rationale.value, "Saved rationale")
        missing, _, _ = factory(catalog, {**defaults, "condition_id": "absent"}, object(), mo, lambda: ("linear",))
        self.assertIsNone(missing.value)

    def test_new_fit_option_and_explicit_update_pass_selected_record(self):
        record = SimpleNamespace(id="IF01", title="IF01 v2", relative_path=Path("results/interactive_fits/IF01.v2.json"))
        selector, = _cell("interactive_curve_fit_edit_selector")((record,), mo)
        self.assertIsNone(selector.value)
        save = Mock(return_value=SimpleNamespace(id="IF01"))
        function = _cell("interactive_curve_fit_save_result")
        import inspect
        arguments = {name: object() for name in inspect.signature(function).parameters}
        arguments.update(InteractiveFitRecordError=ValueError, interactive_curve_fit_save_button=SimpleNamespace(value=True),
                         interactive_curve_fit_edit_record=record, save_interactive_fit_record=save)
        error, result = function(**arguments)
        self.assertIsNone(error)
        self.assertEqual(result.id, "IF01")
        self.assertIs(save.call_args.kwargs["update_record"], record)
