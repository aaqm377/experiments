"""Exercise the notebook's reactive legend/typography cell boundaries."""

import ast
from pathlib import Path
from types import SimpleNamespace
import unittest

import marimo as mo
from functions.plotting.legend_labels import legend_field_options, LEGEND_IDENTITY_FIELDS, PARAMETER_RESPONSE_LEGEND_FIELDS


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
        fonts = {"title_fontsize": 11, "x_tick_fontsize": 12, "y_tick_fontsize": 13,
                 "x_label_fontsize": 14, "y_label_fontsize": 15, "legend_fontsize": 16,
                 "data_value_fontsize": 17}
        defaults = {**fonts, "data_values_visible": True,
                    "legend_identity_fields": {"parameter_1_value": True, "control": True}}
        factory, _ = _cell_defining("plot_editor_font_sizes")
        data_values, font_control, legend_control, options = factory(legend_field_options, mo, defaults, SimpleNamespace(recipe={}))
        self.assertTrue(data_values.value)
        self.assertEqual(font_control.value, fonts)
        self.assertEqual(legend_control.value, ["parameter_1_value", "control"])
        self.assertEqual(options, LEGEND_IDENTITY_FIELDS)
        self.assertNotIn("condition", options)
        self.assertNotIn("reporter", options)
        assemble, arguments = _cell_defining("plot_editor_fields")
        values = {name: SimpleNamespace(value=0) for name in arguments}
        values.update(plot_editor_font_sizes=font_control, plot_editor_legend_label_fields=legend_control,
                      plot_editor_legend_options=options, plot_editor_default_values=defaults,
                      plot_editor_gradient_palette=SimpleNamespace(value="Blue"),
                      plot_editor_gradient_endpoints=SimpleNamespace(value={"Blue_low": "#d6eaff", "Blue_high": "#1e5b99"}),
                      plot_editor_color_options=SimpleNamespace(value={"gradient_flat": "#999999", "gradient_negative": "#eaeaea", "gradient_positive": "#6f6f6f", "point_borders": False}),
                      plot_editor_x_label_fields=SimpleNamespace(value=[]), plot_editor_data_values=data_values)
        fields, = assemble(**values)
        for name, size in fonts.items():
            self.assertEqual(fields[name], size)
        self.assertTrue(fields["data_values_visible"])
        self.assertEqual(fields["legend_identity_fields"], {field: field in legend_control.value for field in options})

    def test_parameter_response_uses_its_own_legend_identity_fields(self):
        factory, _ = _cell_defining("plot_editor_font_sizes")
        _, _, _, options = factory(legend_field_options, mo, {}, SimpleNamespace(recipe={"source": {"plot_family": "mic"}}))
        self.assertEqual(options, PARAMETER_RESPONSE_LEGEND_FIELDS)
        self.assertIn("selection", options)
        self.assertIn("reference", options)
        self.assertNotIn("parameter_1_value", options)

    def test_gradient_widgets_restore_endpoints_and_toggle_visibility_without_reset(self):
        factory, args = _cell_defining("plot_editor_gradient_enabled")
        self.assertEqual(set(args), {"mo", "plot_editor_default_values", "selected_editable_plot"})
        enabled, palette, endpoints = factory(mo, {
            "gradient_enabled": True, "gradient_palette": "Red",
            "gradient_low": "#abcdef", "gradient_high": "#123456",
        }, object())
        self.assertTrue(enabled.value)
        self.assertEqual(palette.value, "Red")
        self.assertEqual(endpoints.value["Red_low"], "#abcdef")
        self.assertEqual(endpoints.value["Blue_high"], "#1e5b99")
        self.assertEqual(set(key.split("_")[0] for key in endpoints.value), {"Blue", "Green", "Red", "Custom"})
        render, _ = _cell_defining("plot_editor_gradient_panel")
        options_factory, _ = _cell_defining("plot_editor_color_options")
        options, = options_factory(mo, {}, object())
        on, = render(mo, enabled, palette, endpoints, options)
        off, = render(mo, SimpleNamespace(value=False), palette, endpoints, options)
        self.assertIn("Gradient palette", on.text)
        self.assertNotIn("Gradient palette", off.text)
        for panel in (on, off):
            self.assertIn("Negative control HEX", panel.text)
            self.assertIn("Positive control HEX", panel.text)
            self.assertIn("Black data-point borders", panel.text)
        self.assertIn("Experimental flat HEX", off.text)
        self.assertEqual(endpoints.value["Red_low"], "#abcdef")


if __name__ == "__main__":
    unittest.main()
