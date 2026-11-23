"""Exercise the notebook's reactive legend/typography cell boundaries."""

import ast
import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
import unittest

import marimo as mo
from functions.main_hub.plot_editor import PlotEditorError, nearest_bar_timepoint
from functions.main_hub.views import plot_editor as editor_view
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
    def test_gradient_apply_commits_one_history_action_and_consumes_click(self):
        from functions.main_hub.plot_edit_history import EditHistory
        factory, _ = _cell_defining("plot_gradient_applied")
        before = {"condition_styles": {"a": "#123456 | - | o"}}
        after = {"condition_styles": {"a": "#abcdef | - | o"}}
        setters = {name: Mock() for name in ("set_plot_edit_pending", "set_plot_edit_history", "set_plot_edit_restore", "set_gradient_apply_consumed", "set_gradient_apply_feedback")}
        arguments = dict(EditHistory=EditHistory, PlotEditorError=PlotEditorError,
            plot_gradient_apply_button=SimpleNamespace(value=1), plot_edit_context="key", plot_editor_fields=before,
            selected_editable_plot=object(), selected_run=object(), preview_plot_editor=Mock(),
            get_plot_edit_pending=lambda: None, get_plot_edit_history=lambda: EditHistory.start("key", before),
            get_plot_edit_restore=lambda: ("key", 0, {}), get_gradient_apply_consumed=lambda: None, **setters)
        with patch("functions.main_hub.plot_editor.apply_gradient_to_displayed_conditions", return_value=after):
            factory(**arguments)
            history = setters["set_plot_edit_history"].call_args.args[0]
            self.assertEqual(history.step().current, before)
            self.assertEqual(setters["set_plot_edit_restore"].call_args.args[0], ("key", 1, after))
            for setter in setters.values(): setter.reset_mock()
            arguments["get_gradient_apply_consumed"] = lambda: ("key", 1)
            factory(**arguments)
            for setter in setters.values(): setter.assert_not_called()
            arguments["get_gradient_apply_consumed"] = lambda: None
            arguments["preview_plot_editor"].side_effect = PlotEditorError("Invalid gradient")
            factory(**arguments)
            for name in ("set_plot_edit_pending", "set_plot_edit_history", "set_plot_edit_restore"):
                setters[name].assert_not_called()
            setters["set_gradient_apply_feedback"].assert_called_once_with(("key", "warn", "Invalid gradient"))

    def test_starting_reference_is_captured_once_and_changes_with_plot_context(self):
        from copy import deepcopy
        factory, _ = _cell_defining("plot_editor_starting_fields")
        state = [(None, {})]
        setter = lambda value: state.__setitem__(0, value)
        initial = {"title": "Loaded v3"}
        self.assertEqual(factory(lambda: state[0], setter, "v3", initial, deepcopy), (initial,))
        changed = {"title": "Edited"}
        self.assertEqual(factory(lambda: state[0], setter, "v3", changed, deepcopy), (initial,))
        self.assertEqual(factory(lambda: state[0], setter, "v4", changed, deepcopy), (changed,))
        initial["title"] = "Mutated caller"
        self.assertEqual(state[0][1], changed)

    def test_reset_callbacks_restore_one_history_step_without_cross_scope_changes(self):
        from functions.main_hub.plot_edit_changes import reset_section, reset_condition, describe_changes
        from functions.main_hub.plot_edit_history import EditHistory
        factory, _ = _cell_defining("plot_editor_reset_section")
        starting = {"title": "Loaded", "line_width": 2, "condition_styles": {"a": "#123456 | - | o"}}
        current = {**starting, "title": "Edited", "line_width": 4}
        pending = [None]
        buttons = {}
        def button(**options):
            buttons[options['label']] = options
            return options
        setters = {name: Mock() for name in ("set_plot_edit_pending", "set_plot_edit_history", "set_plot_edit_restore")}
        factory(mo=SimpleNamespace(ui=SimpleNamespace(button=button)), EditHistory=EditHistory,
            reset_section=reset_section, reset_condition=reset_condition,
            plot_editor_view=SimpleNamespace(changes_summary=lambda changes: changes),
            plot_editor_changes=describe_changes(starting, current), plot_editor_starting_fields=starting,
            plot_editor_fields=current, plot_editor_section=SimpleNamespace(value="Appearance"),
            plot_editor_inspected_id="a", plot_edit_context="key", get_plot_edit_pending=lambda: pending[0],
            get_plot_edit_history=lambda: EditHistory.start("key", current), get_plot_edit_restore=lambda: ("key", 0, {}), **setters)
        self.assertTrue(buttons["Reset condition appearance"]["disabled"])
        buttons["Reset section"]["on_click"](None)
        history = setters["set_plot_edit_history"].call_args.args[0]
        self.assertEqual(history.current["title"], "Edited")
        self.assertEqual(history.current["line_width"], 2)
        self.assertEqual(len(history.undo), 1)
        self.assertEqual(history.step().current, current)
        pending[0] = ("key", history.current)
        for setter in setters.values(): setter.reset_mock()
        buttons["Reset section"]["on_click"](None)
        for setter in setters.values(): setter.assert_not_called()

    def test_styling_selection_is_independent_of_visibility_and_visual_history(self):
        factory, dependencies = _cell_defining("plot_batch_targets")
        for name in ("plot_editor_condition_selection", "plot_editor_default_values", "plot_editor_fields"):
            self.assertNotIn(name, dependencies)
        plot = SimpleNamespace(recipe={"conditions": [{"id": "a"}, {"id": "b"}]})
        widget, = factory(mo, (("a",), 1), plot)
        widget._update(["a", "b"])
        collect, _ = _cell_defining("plot_batch_selected")
        self.assertEqual(collect(widget), (("a", "b"),))
        seed, _ = _cell_defining("plot_batch_target_seed")
        self.assertEqual(seed(lambda: ("old", ("a",), 3), "new"), (((), 3),))

    def test_batch_apply_is_atomic_and_consumes_each_click_once(self):
        from functions.main_hub.plot_edit_history import EditHistory
        factory, _ = _cell_defining("plot_batch_applied")
        before = {"condition_styles": {"a": "#111111 | - | o"}, "included_conditions": ("a", "b")}
        after = {**before, "condition_styles": {"a": "#123456 | - | o"}}
        setters = {name: Mock() for name in ("set_batch_consumed", "set_batch_feedback", "set_plot_edit_pending", "set_plot_edit_history", "set_plot_edit_restore")}
        propose = Mock(return_value=SimpleNamespace(fields=after, changed_conditions=("a",), warnings=()))
        preview = Mock()
        arguments = dict(PlotEditorError=PlotEditorError, EditHistory=EditHistory, batch_appearance_update=propose,
            plot_batch_apply=SimpleNamespace(value=1), plot_batch_selected=("a",),
            plot_batch_flags=SimpleNamespace(elements={name: SimpleNamespace(value=name == "color") for name in ("color", "linestyle", "marker", "standard_error_color")}),
            plot_batch_color=SimpleNamespace(value={"value": "#123456"}), plot_batch_error_color=SimpleNamespace(value={"value": "#888888"}),
            plot_batch_line=SimpleNamespace(value="-"), plot_batch_marker=SimpleNamespace(value="o"),
            selected_editable_plot=object(), selected_run=object(), plot_editor_fields=before, plot_edit_context="key",
            preview_plot_editor=preview, get_batch_consumed=lambda: None, get_plot_edit_pending=lambda: None,
            get_plot_edit_history=lambda: EditHistory.start("key", before), get_plot_edit_restore=lambda: ("key", 0, {}), **setters)
        factory(**arguments)
        self.assertEqual(propose.call_args.args[-1], {"color": "#123456"})
        history = setters["set_plot_edit_history"].call_args.args[0]
        self.assertEqual(len(history.undo), 1)
        self.assertEqual(history.step(False).current, before)
        self.assertEqual(setters["set_plot_edit_restore"].call_args.args[0], ("key", 1, after))
        for setter in setters.values(): setter.reset_mock()
        arguments["get_batch_consumed"] = lambda: ("key", 1)
        propose.reset_mock()
        factory(**arguments)
        propose.assert_not_called()
        for setter in setters.values(): setter.assert_not_called()
        arguments["get_batch_consumed"] = lambda: None
        preview.side_effect = PlotEditorError("Invalid draft")
        factory(**arguments)
        for name in ("set_plot_edit_history", "set_plot_edit_pending", "set_plot_edit_restore"):
            setters[name].assert_not_called()
        setters["set_batch_feedback"].assert_called_once_with(("key", "warn", "Invalid draft"))

    def test_apply_commits_one_history_change_and_rejects_invalid_input_atomically(self):
        from functions.main_hub.plot_edit_history import EditHistory
        factory, _ = _cell_defining("plot_editor_master_apply_ran")
        key, fields = ("run", "plot"), {"title": "Before", "master_visual_override": "payload"}
        updated = {**fields, "title": "Applied"}
        button = Mock(return_value=mo.md("Apply"))
        setters = {name: Mock() for name in ("set_plot_edit_history", "set_plot_edit_pending",
                    "set_plot_edit_restore", "set_master_apply_feedback")}
        args = dict(mo=SimpleNamespace(ui=SimpleNamespace(button=button), vstack=mo.vstack,
                    callout=mo.callout, md=mo.md), PlotEditorError=PlotEditorError, EditHistory=EditHistory,
                    plot_editor_fields=fields, plot_editor_master_visual_override=SimpleNamespace(value="payload"),
                    plot_editor_master_apply_button=SimpleNamespace(value=1),
                    get_master_apply_consumed=lambda: None, set_master_apply_consumed=Mock(),
                    plot_edit_context=key, selected_editable_plot=object(), selected_run=object(),
                    preview_plot_editor=Mock(return_value=SimpleNamespace(overrides={})),
                    get_plot_edit_history=lambda: EditHistory.start(key, fields), get_plot_edit_pending=lambda: None,
                    get_plot_edit_restore=lambda: (key, 0, {}), **setters)
        with patch('functions.main_hub.plot_editor.apply_master_visual_override', return_value=updated):
            factory(**args)
        history = setters["set_plot_edit_history"].call_args.args[0]
        self.assertEqual(len(history.undo), 1)
        self.assertEqual(history.step(False).current, fields)
        self.assertEqual(setters["set_plot_edit_restore"].call_args.args[0], (key, 1, updated))
        for setter in setters.values():
            setter.reset_mock()
        def apply_with_warning(*_, warnings):
            warnings.append("Unmatched source conditions: PBS")
            return updated
        with patch('functions.main_hub.plot_editor.apply_master_visual_override', side_effect=apply_with_warning):
            factory(**args)
        feedback = setters["set_master_apply_feedback"].call_args.args[0]
        self.assertEqual(feedback[1], "warn")
        self.assertIn("Applied to editor controls", feedback[2])
        self.assertIn("PBS", feedback[2])
        for setter in setters.values():
            setter.reset_mock()
        with patch('functions.main_hub.plot_editor.apply_master_visual_override', side_effect=PlotEditorError("Invalid JSON")):
            factory(**args)
        for name in ("set_plot_edit_history", "set_plot_edit_pending", "set_plot_edit_restore"):
            setters[name].assert_not_called()
        setters["set_master_apply_feedback"].assert_called_once_with((key, "warn", "Invalid JSON"))
        for setter in setters.values():
            setter.reset_mock()
        args["get_master_apply_consumed"] = lambda: (key, 1)
        with patch('functions.main_hub.plot_editor.apply_master_visual_override') as apply:
            factory(**args)
            apply.assert_not_called()
        for setter in setters.values():
            setter.assert_not_called()

    def test_apply_button_is_stable_across_edits_and_action_requires_click(self):
        factory, dependencies = _cell_defining("plot_editor_master_apply_button")
        self.assertEqual(dependencies, ["mo", "selected_editable_plot"])
        button, = factory(mo, object())
        self.assertFalse(button.value)
        self.assertIn("Apply visual options", button.text)

    def test_plot_editor_wrapping_css_is_loaded_and_widget_scoped(self):
        root = Path(__file__).resolve().parents[1]
        tree = ast.parse((root / "main_hub.py").read_text())
        app = next(node.value for node in tree.body if isinstance(node, ast.Assign)
                   and any(isinstance(target, ast.Name) and target.id == "app" for target in node.targets))
        css_file = ast.literal_eval(next(arg.value for arg in app.keywords if arg.arg == "css_file"))
        css = (root / css_file).read_text()
        rules = re.sub(r"/\*.*?\*/", "", css, flags=re.S).strip().split("}")
        for rule in filter(str.strip, rules):
            selectors = rule.split("{", 1)[0].split(",")
            self.assertTrue(all(selector.strip().startswith(
                (':host(marimo-multiselect[data-label*="Condition presets"])',
                 ':host(marimo-multiselect[data-label*="Conditions to style"])',
                 ':host(marimo-code-editor[data-label*="Master Visual Override"])',
                 ':host(marimo-code-editor[data-label*="Visual Override Review"])',
                 '.plot-editor-panes > div > div')) for selector in selectors))
        for declaration in ("white-space: normal", "overflow-wrap: anywhere",
                            "height: auto", "flex-wrap: wrap", "min-width: 0", "max-width: 100%"):
            self.assertIn(declaration, css)
        content_rule = css.split(".cm-content {", 1)[1].split("}", 1)[0]
        for declaration in ("flex-shrink: 1", "min-width: 0", "white-space: pre-wrap"):
            self.assertIn(declaration, content_rule)
        self.assertIn('overflow-wrap: anywhere;', css)

    def test_review_json_and_actual_flex_wrappers_are_bounded(self):
        payload = '{"title":"' + 'long text ' * 100 + '"}'
        state = SimpleNamespace(preview=SimpleNamespace(svg='<svg/>', overrides={}),
                                plot=SimpleNamespace(title='Signal'), recreation_source=None)
        with patch.object(editor_view, 'master_visual_override_json', return_value=payload):
            preview = editor_view._preview(state)
        self.assertIn('Visual Override Review', preview.text)
        self.assertIn('max-width:100%;height:auto;', preview.text)
        panes = editor_view._bounded_editor_panes(mo.hstack([mo.md('Controls'), preview], widths=[3, 7]))
        self.assertIn('class="plot-editor-panes"', panes.text)
        self.assertIn('flex: 7', panes.text)


    def test_invalid_input_keeps_same_plot_preview_and_blocks_save_until_recovered(self):
        factory, _ = _cell_defining("plot_editor_preview")
        plot, run = SimpleNamespace(id="plot-a", index_sha256="index-a"), SimpleNamespace(name="run-a")
        cached = SimpleNamespace(changed=True)
        render, store = Mock(side_effect=PlotEditorError("Light intervals must be JSON")), Mock()
        args = dict(PlotEditorError=PlotEditorError, get_plot_editor_preview_state=lambda: ((run.name, plot.id, "index-a"), "valid", cached),
                    nearest_bar_timepoint=nearest_bar_timepoint, plot_editor_bar_timepoint_input=SimpleNamespace(value=0),
                    plot_editor_bar_timepoint_options=(), plot_editor_condition_style_errors={}, plot_editor_fields={},
                    preview_plot_editor=render, selected_editable_plot=plot, selected_run=run,
                    set_plot_editor_preview_state=store)
        preview, error = factory(**args)
        self.assertIs(preview, cached)
        self.assertIn("JSON", error)
        store.assert_not_called()
        confirm, _ = _cell_defining("plot_editor_save_confirm")
        button, _ = _cell_defining("plot_editor_save_button")
        # Capture widget contracts instead of relying on Marimo internals.
        ui = SimpleNamespace(ui=SimpleNamespace(checkbox=lambda **kw: kw, run_button=lambda **kw: kw))
        self.assertTrue(confirm(ui, {}, cached, error, plot)[0]["disabled"])
        self.assertTrue(button(ui, {}, cached, error, SimpleNamespace(value=True), plot)[0]["disabled"])
        args["selected_editable_plot"] = SimpleNamespace(id="plot-b", index_sha256="index-a")
        self.assertIsNone(factory(**args)[0])  # Never show another plot's cached preview.
        args["selected_editable_plot"] = SimpleNamespace(id="plot-a", index_sha256="index-b")
        self.assertIsNone(factory(**args)[0])  # Nor an obsolete canonical baseline.
        args["selected_editable_plot"] = plot
        render.side_effect = None
        render.return_value = cached
        self.assertEqual(factory(**args), (cached, None))
        self.assertFalse(button(ui, {}, cached, None, SimpleNamespace(value=True), plot)[0]["disabled"])
        store.assert_called_once()

    def test_invalid_input_cannot_save_a_retained_preview_even_with_forced_click(self):
        function, _ = _cell_defining("plot_editor_save_message")
        run, plot = SimpleNamespace(name="run"), SimpleNamespace(id="plot")
        save, feedback = Mock(), Mock()
        error, message = function(
            PlotEditorError=PlotEditorError,
            get_plot_editor_feedback=lambda: (("run", "plot"), None, None),
            plot_editor_condition_style_errors={}, plot_editor_preview=SimpleNamespace(changed=True),
            plot_editor_preview_error="Light intervals must be JSON",
            plot_editor_save_button=SimpleNamespace(value=True), save_plot_editor_preview=save,
            selected_editable_plot=plot, selected_run=run, set_plot_editor_feedback=feedback,
        )
        self.assertIn("Fix the invalid plot input", error)
        self.assertIsNone(message)
        save.assert_not_called()

    def test_cleared_or_invalid_typed_bar_time_does_not_crash_callback(self):
        factory, _ = _cell_defining("plot_editor_bar_timepoint_input")
        options = (SimpleNamespace(hours=0., label="0h"), SimpleNamespace(hours=2., label="2h"))
        create = lambda **kw: SimpleNamespace(**kw)
        ui = SimpleNamespace(ui=SimpleNamespace(slider=create, number=create))
        setter = Mock()
        number, _ = factory(ui, nearest_bar_timepoint, "key", options, 0., setter, {}, editor_view)
        for value in (None, "unfinished", float('nan'), float('inf')):
            number.on_change(value)
        setter.assert_not_called()
        number.on_change(1.8)
        setter.assert_called_once_with(("key", 2.))

    def test_widgets_use_captured_defaults_and_fields_read_their_values(self):
        fonts = {"title_fontsize": 11, "x_tick_fontsize": 12, "y_tick_fontsize": 13,
                 "x_label_fontsize": 14, "y_label_fontsize": 15, "legend_fontsize": 16,
                 "data_value_fontsize": 17}
        defaults = {**fonts, "data_values_visible": True,
                    "legend_identity_fields": {"parameter_1_value": True, "control": True}}
        factory, _ = _cell_defining("plot_editor_font_sizes")
        data_values, font_control, legend_control, options = factory(legend_field_options, mo, defaults, SimpleNamespace(recipe={}), editor_view)
        self.assertTrue(data_values.value)
        self.assertEqual(font_control.value, fonts)
        self.assertEqual(legend_control.value, ["parameter_1_value", "control"])
        self.assertEqual(options, LEGEND_IDENTITY_FIELDS)
        self.assertNotIn("condition", options)
        self.assertNotIn("reporter", options)
        assemble, arguments = _cell_defining("plot_editor_fields")
        values = {name: SimpleNamespace(value=0) for name in arguments}
        values.update(plot_editor_font_sizes=font_control, plot_editor_legend_label_fields=legend_control,
                      plot_editor_legend_title=SimpleNamespace(value="Light and IPTG"),
                      plot_editor_xlim_value="[-1, 2]", plot_editor_ylim_value="auto",
                      plot_editor_interval_value="[[60, 70]]",
                      plot_editor_line_width_value=3.75, plot_editor_light_alpha_value=0.3333333333333333,
                      plot_editor_rotation_value=-12.5,
                      plot_editor_condition_style_values={"a": "#123456 | -- | o"},
                      plot_editor_standard_error_color_values={"a": "#abcdef"},
                      plot_editor_legend_options=options, plot_editor_default_values=defaults,
                      plot_editor_gradient_palette=SimpleNamespace(value="Blue"),
                      plot_editor_gradient_endpoints=SimpleNamespace(value={"Blue_low": "#d6eaff", "Blue_high": "#1e5b99"}),
                      plot_editor_color_options=SimpleNamespace(value={"gradient_negative": "#eaeaea", "gradient_positive": "#6f6f6f", "point_borders": False}),
                      plot_editor_x_label_fields=SimpleNamespace(value=[]), plot_editor_data_values=data_values)
        fields, = assemble(**values)
        for name, size in fonts.items():
            self.assertEqual(fields[name], size)
        self.assertTrue(fields["data_values_visible"])
        self.assertEqual(fields["xlim"], "[-1, 2]")
        self.assertEqual(fields["ylim"], "auto")
        self.assertEqual(fields["light_schedule_intervals"], "[[60, 70]]")
        self.assertEqual(fields["line_width"], 3.75)
        self.assertEqual(fields["light_schedule_alpha"], 0.3333333333333333)
        self.assertEqual(fields["x_tick_rotation"], -12.5)
        self.assertEqual(fields["condition_styles"], {"a": "#123456 | -- | o"})
        self.assertEqual(fields["standard_error_colors"], {"a": "#abcdef"})
        self.assertEqual(fields["legend_title"], "Light and IPTG")
        self.assertEqual(fields["legend_identity_fields"], {field: field in legend_control.value for field in options})

    def test_parameter_response_uses_its_own_legend_identity_fields(self):
        factory, _ = _cell_defining("plot_editor_font_sizes")
        _, _, _, options = factory(legend_field_options, mo, {}, SimpleNamespace(recipe={"source": {"plot_family": "mic"}}), editor_view)
        self.assertEqual(options, PARAMETER_RESPONSE_LEGEND_FIELDS)
        self.assertIn("selection", options)
        self.assertIn("reference", options)
        self.assertNotIn("parameter_1_value", options)

    def test_gradient_widgets_restore_endpoints_and_toggle_visibility_without_reset(self):
        factory, args = _cell_defining("plot_editor_gradient_enabled")
        self.assertEqual(set(args), {"mo", "plot_editor_default_values", "selected_editable_plot"})
        enabled, palette, endpoints, parameter, control_mode = factory(mo, {
            "gradient_enabled": True, "gradient_palette": "Red",
            "gradient_low": "#abcdef", "gradient_high": "#123456",
        }, object())
        self.assertTrue(enabled.value)
        self.assertEqual(palette.value, "Red")
        self.assertEqual(parameter.value, "parameter_1")
        self.assertEqual(endpoints.value["Red_low"], "#abcdef")
        self.assertEqual(endpoints.value["Blue_high"], "#1e5b99")
        self.assertEqual(set(key.split("_")[0] for key in endpoints.value), {"Blue", "Green", "Red", "Custom"})
        render, _ = _cell_defining("plot_editor_gradient_panel")
        options_factory, _ = _cell_defining("plot_editor_color_options")
        options, = options_factory(mo, {}, object())
        apply = mo.ui.button(label="Apply gradient")
        on, = render(mo, enabled, palette, endpoints, options, parameter, control_mode, apply, lambda: None, "context")
        off, = render(mo, SimpleNamespace(value=False), palette, endpoints, options, parameter, control_mode, apply, lambda: None, "context")
        self.assertIn("Gradient palette", on.text)
        self.assertIn("Gradient by", on.text)
        self.assertIn("Apply gradient", on.text)
        self.assertNotIn("Apply gradient", off.text)
        self.assertIn("Light / low-value HEX", on.text)
        self.assertIn("Dark / high-value HEX", on.text)
        self.assertNotIn("Gradient palette", off.text)
        for panel in (on, off):
            self.assertIn("Control gradient low HEX", panel.text)
            self.assertIn("Control gradient high HEX", panel.text)
            self.assertIn("Black data-point borders", panel.text)
            self.assertLess(panel.text.index("Show markers"), panel.text.index("Black data-point borders"))
        self.assertNotIn("Experimental flat HEX", off.text)
        self.assertIn("Standard unique condition colors", off.text)
        self.assertEqual(endpoints.value["Red_low"], "#abcdef")

    def test_standard_error_widgets_restore_without_selection_dependencies(self):
        factory, dependencies = _cell_defining("plot_editor_standard_error_visible")
        self.assertNotIn("plot_editor_condition_selection", dependencies)
        visible, colors = factory(mo, {"standard_error_visible": False,
                                     "standard_error_colors": {"a": "#123456"}}, object(), editor_view)
        self.assertFalse(visible.value)
        collect, _ = _cell_defining("plot_editor_standard_error_color_values")
        self.assertEqual(collect(colors, editor_view), ({"a": "#123456"},))
        self.assertNotIn("Standard error HEX", colors.text)

    def test_line_width_control_preserves_blank_and_restores_numbers(self):
        factory, dependencies = _cell_defining("plot_editor_line_width")
        self.assertNotIn("plot_editor_condition_selection", dependencies)
        plot = SimpleNamespace(recipe={"series": [{"mark": "line"}]})
        original, = factory(mo, {}, plot, editor_view)
        restored, = factory(mo, {"line_width": 3.5}, plot, editor_view)
        self.assertIsNone(editor_view.range_controls.number_value(original.value))
        self.assertEqual(editor_view.range_controls.number_value(restored.value), 3.5)
        self.assertEqual(original.value["empty_label"], "Original widths")

    def test_numeric_pairs_keep_exact_entries_without_clamping_or_coarse_rounding(self):
        collect, dependencies = _cell_defining("plot_editor_line_width_value")
        self.assertNotIn("plot_editor_section", dependencies)
        self.assertNotIn("plot_editor_condition_selection", dependencies)
        widget = editor_view.range_controls.slider_number_input
        width = widget(mo, 3.75, label="Width", minimum=0.1, maximum=30, step=0.1)
        alpha = widget(mo, 0.3333333333333333, label="Opacity", minimum=0, maximum=1, step=0.01)
        rotation = widget(mo, -12.5, label="Rotation", minimum=-360, maximum=360, step=1)
        self.assertEqual(collect(width, alpha, rotation, editor_view), (3.75, 0.3333333333333333, -12.5))
        outside = widget(mo, 31.25, label="Width", minimum=0.1, maximum=30, step=0.1)
        self.assertEqual(editor_view.range_controls.number_value(outside.value), 31.25)
        empty = widget(mo, None, label="Width", minimum=0.1, maximum=30, step=0.1, empty_label="Original widths")
        self.assertIsNone(editor_view.range_controls.number_value(empty.value))

    def test_range_controls_restore_exact_values_without_unit_or_view_dependencies(self):
        factory, dependencies = _cell_defining("plot_editor_xlim")
        self.assertNotIn("plot_editor_light_schedule_unit", dependencies)
        self.assertNotIn("plot_editor_section", dependencies)
        bounds = "[0.17497694316787282, 1.215724839009335]"
        plot = SimpleNamespace(recipe={"axes": {"x": {"limits": [-1, 2]}, "y": {"limits": [0, 1]}}})
        fields = {"xlim": "auto", "ylim": bounds, "light_schedule_intervals": "[[60, 70], [120, 130]]"}
        x, y, intervals = factory(mo, fields, plot, editor_view)
        collect, _ = _cell_defining("plot_editor_xlim_value")
        self.assertEqual(collect(x, y, intervals), ("auto", bounds, fields["light_schedule_intervals"]))
        self.assertEqual(x.value["seed"], "[-1, 2]")
        incomplete = {"xlim": "[null, 2]", "ylim": "[1, 1]", "light_schedule_intervals": "[[0,"}
        self.assertEqual(collect(*factory(mo, incomplete, plot, editor_view)),
                         (incomplete["xlim"], incomplete["ylim"], incomplete["light_schedule_intervals"]))

    def test_visual_style_widgets_round_trip_legacy_fields_without_navigation_dependencies(self):
        factory, dependencies = _cell_defining("plot_editor_condition_style_fields")
        self.assertNotIn("plot_editor_inspected_id", dependencies)
        self.assertNotIn("plot_editor_section", dependencies)
        collect, _ = _cell_defining("plot_editor_condition_style_values")
        for text in ("#123456 | -- | o", "#abcdef | none | |", "#112233 | None | None"):
            with self.subTest(text=text):
                fields, = factory(mo, {"condition_styles": {"a": text}},
                                  SimpleNamespace(recipe={"series": [{"mark": "line", "condition_id": "a"}]}), editor_view)
                self.assertEqual(collect(fields, editor_view), ({"a": text},))
                self.assertIn("Line style", fields.text)
                self.assertIn("Marker symbol", fields.text)
                inspector = editor_view.condition_inspector(mo.ui.dropdown(["a"], value="a"), fields.elements["a"], None, None)
                self.assertIn("Main color", inspector.text)

    def test_single_condition_list_owner_enables_line_style_controls(self):
        factory, _ = _cell_defining("plot_editor_condition_style_fields")
        fields, = factory(mo, {"condition_styles": {"a": "#123456 | -- | o"}},
                          SimpleNamespace(recipe={"series": [{"mark": "line", "condition_ids": ["a"]}]}), editor_view)
        self.assertFalse(fields.elements["a"].elements["linestyle"]._component_args["disabled"])

    def test_inspector_follows_display_selection_without_changing_visual_history(self):
        factory, deps = _cell_defining("plot_editor_inspector_selector")
        self.assertNotIn("plot_editor_default_values", deps)
        self.assertNotIn("plot_editor_condition_selection", deps)
        set_inspector, set_section = Mock(), Mock()
        plot = SimpleNamespace(id="p", index_sha256="sha")
        conditions = lambda _: [SimpleNamespace(id="a"), SimpleNamespace(id="b")]
        select, _ = _cell_defining("plot_editor_inspected_id")
        current, key, choices, all_conditions = select(lambda: (("p", "sha"), "b"), plot, conditions, ("a", "b"))
        selector, buttons = factory(mo, set_inspector, set_section, key, current, choices, all_conditions)
        self.assertEqual(current, "b")
        self.assertEqual(selector.value, "b")
        buttons["a"]._on_click(None)
        set_inspector.assert_called_once_with((("p", "sha"), "a"))
        set_section.assert_called_once_with("Appearance")
        reset, _, _, _ = select(lambda: (("other", "sha"), "b"), plot, conditions, ("a", "b"))
        self.assertEqual(reset, "a")
        current, key, choices, all_conditions = select(lambda: (("p", "sha"), "b"), plot, conditions, ("a",))
        selector, buttons = factory(mo, set_inspector, set_section, key, current, choices, all_conditions)
        self.assertEqual(current, "a")
        self.assertEqual([item.id for item in choices], ["a"])
        self.assertIn("data-disabled='true'", buttons["b"].text)
        current, key, choices, all_conditions = select(lambda: (("p", "sha"), "b"), plot, conditions, ())
        selector, buttons = factory(mo, set_inspector, set_section, key, current, choices, all_conditions)
        self.assertIsNone(current)
        self.assertIn("data-disabled='true'", selector.text)

    def test_sections_group_fonts_with_objects_and_omit_bar_controls_for_lines(self):
        from dataclasses import fields
        controls = SimpleNamespace(**{field.name: mo.md(field.name) for field in fields(editor_view.PlotEditorControls)})
        controls.font_sizes = SimpleNamespace(elements={name: mo.md(name) for name in (
            "title_fontsize", "legend_fontsize", "x_label_fontsize", "x_tick_fontsize",
            "y_label_fontsize", "y_tick_fontsize", "data_value_fontsize")})
        lines = editor_view.editor_sections(controls, mo.md("condition selection"), has_bars=False)
        self.assertEqual(tuple(lines), ("Conditions", "Appearance", "Axes", "Title & legend", "Light schedule", "Figure", "Transfer & advanced"))
        self.assertIn("x_tick_fontsize", lines["Axes"].text)
        self.assertIn("legend_fontsize", lines["Title & legend"].text)
        self.assertIn("legend_title", lines["Title & legend"].text)
        self.assertNotIn("bar_timepoint_slider", lines["Conditions"].text)
        self.assertNotIn("x_label_fields", lines["Axes"].text)
        self.assertNotIn("data_value_fontsize", lines["Figure"].text)
        bars = editor_view.editor_sections(controls, mo.md("condition selection"), has_bars=True)
        self.assertIn("bar_timepoint_slider", bars["Conditions"].text)
        self.assertIn("x_label_fields", bars["Axes"].text)
        self.assertIn("data_value_fontsize", bars["Figure"].text)

    def test_shared_main_artists_do_not_hide_independently_owned_error_color(self):
        inspector = editor_view.condition_inspector(mo.md("selector"), None, mo.md("StdE color widget"), None, "Condition <A>")
        self.assertIn("shared artists", inspector.text)
        self.assertIn("StdE color widget", inspector.text)
        self.assertIn("Condition &lt;A&gt;", inspector.text)

    def test_compact_condition_rows_escape_names_and_keep_gray_separators(self):
        row = editor_view.condition_list_row(mo.ui.checkbox(), "Condition <A>", mo.ui.button(label="Edit appearance"), "#123456 | - | o")
        self.assertNotIn("Main color", row.text)
        self.assertIn("Edit appearance", row.text)
        self.assertIn("border-bottom:1px solid #d1d5db", row.text)
        self.assertIn("white-space:pre-wrap", row.text)
        self.assertIn("overflow-wrap:anywhere", row.text)
        self.assertNotIn("Condition <A>", row.text)
        last = editor_view.condition_list_row(mo.ui.checkbox(), "A", mo.ui.button(), None, separator=False)
        self.assertIn("border-bottom:none", last.text)


if __name__ == "__main__":
    unittest.main()
