"""Exercise the notebook's reactive legend/typography cell boundaries."""

import ast
from pathlib import Path
from types import SimpleNamespace
import unittest

import marimo as mo


def _cell_defining(name):
    path = Path(__file__).resolve().parents[1] / "main_hub.py"
    tree = ast.parse(path.read_text())
    cell = next(
        node for node in tree.body if isinstance(node, ast.FunctionDef)
        and any(isinstance(item, ast.Name) and isinstance(item.ctx, ast.Store)
                and item.id == name for item in ast.walk(node))
    )
    cell.decorator_list = []
    namespace = {}
    exec(compile(ast.Module(body=[cell], type_ignores=[]), str(path), "exec"), namespace)
    return namespace["_"], [arg.arg for arg in cell.args.args]


class PlotEditorControlTests(unittest.TestCase):
    def test_widgets_use_captured_defaults_and_fields_read_their_values(self):
        fonts = {"x_tick_fontsize": 12, "y_tick_fontsize": 13,
                 "x_label_fontsize": 14, "y_label_fontsize": 15, "legend_fontsize": 16}
        defaults = {**fonts, "legend_label_fields": {"condition": True, "parameter_1": True}}
        factory, _ = _cell_defining("plot_editor_font_sizes")
        font_control, legend_control = factory(mo, defaults, object())
        self.assertEqual(font_control.value, fonts)
        self.assertEqual(legend_control.value, ["condition", "parameter_1"])
        assemble, arguments = _cell_defining("plot_editor_fields")
        values = {name: SimpleNamespace(value=0) for name in arguments}
        values.update(plot_editor_font_sizes=font_control, plot_editor_legend_label_fields=legend_control,
                      plot_editor_x_label_fields=SimpleNamespace(value=[]))
        fields, = assemble(**values)
        for name, size in fonts.items():
            self.assertEqual(fields[name], size)
        self.assertEqual(fields["legend_label_fields"], {
            "condition": True, "reporter": False, "condition_reporter": False,
            "parameter_1": True, "parameter_2": False,
        })


if __name__ == "__main__":
    unittest.main()
