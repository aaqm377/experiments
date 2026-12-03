"""Tests for the repository-facing native plot-editor workflow."""

from __future__ import annotations

import json
import copy
from dataclasses import replace
import tempfile
import unittest
from pathlib import Path

import matplotlib.pyplot as plt
import yaml

from functions.main_hub.plot_editor import (
    PlotEditorError,
    PlotEditorBarTimepoint,
    build_plot_editor_overrides,
    condition_style_validation_errors,
    list_editable_plot_recipes,
    list_plot_editor_recreation_sources,
    master_visual_override_json,
    apply_master_visual_override,
    nearest_bar_timepoint,
    parse_master_visual_override,
    plot_editor_defaults,
    plot_editor_fields_from_recreation,
    preview_plot_editor,
    save_plot_editor_preview,
)
from functions.main_hub.plot_iterations import register_plot_iteration_baseline
from functions.plotting.plot_recipes import recipe_from_matplotlib
from functions.plotting.plot_recipes import set_plot_recipe_context
from functions.main_hub.plot_recipe_adapter import render_plot_recipe


class PlotEditorTests(unittest.TestCase):
    def test_automatic_preview_colors_follow_palette_and_inversion(self):
        from functions.main_hub.plot_editor import plot_editor_display_fields
        with tempfile.TemporaryDirectory() as tmpdir:
            plot = list_editable_plot_recipes(self._create_run(Path(tmpdir)))[0]
            fields = plot_editor_defaults(plot)
            fields.update(gradient_enabled=True, gradient_palette="Green",
                          gradient_low="#b3ffb3", gradient_high="#008000")
            fields = plot_editor_display_fields(plot, fields, build_plot_editor_overrides(plot, fields))
            self.assertTrue(fields["condition_styles"]["condition-a"].startswith("#b3ffb3"))
            fields.update(gradient_palette="Red", gradient_low="#cc0000", gradient_high="#ffb3b3")
            fields["condition_styles"]["condition-b"] = "#112233 | : | none"
            inverted = build_plot_editor_overrides(plot, fields)
            self.assertEqual(inverted["condition_colors"], {"condition-b": "#112233"})
            fields = plot_editor_display_fields(plot, fields, inverted)
            self.assertTrue(fields["condition_styles"]["condition-a"].startswith("#cc0000"))
            self.assertTrue(fields["condition_styles"]["condition-b"].startswith("#112233"))
            self.assertEqual(build_plot_editor_overrides(plot, fields), inverted)

    def test_apply_gradient_replaces_displayed_colors_preserves_other_styles_and_undo(self):
        from functions.main_hub.plot_editor import apply_gradient_to_displayed_conditions
        from functions.main_hub.plot_edit_history import EditHistory
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            plot = list_editable_plot_recipes(run)[0]
            plot.recipe["conditions"][0]["legend_metadata"]["control"] = "positive"
            defaults = plot_editor_defaults(plot)
            fields = copy.deepcopy(defaults)
            fields.update(gradient_enabled=True, gradient_control_mode="legacy", gradient_palette="Green",
                          gradient_low="#b3ffb3", gradient_high="#008000", included_conditions=("condition-a",))
            fields["condition_styles"]["condition-a"] = "#112233 | : | s"
            fields["condition_styles"]["condition-b"] = "#445566 | - | none"
            fields["series"] = json.dumps({"line-1": {"color": "#123456", "linewidth": 4}, "line-2": {"color": "#abcdef"}})
            original = copy.deepcopy(fields)
            updated = apply_gradient_to_displayed_conditions(plot, fields)
            self.assertEqual(fields, original)
            self.assertEqual(updated["gradient_control_mode"], "auto")
            self.assertEqual(updated["condition_styles"]["condition-a"], "#b3ffb3 | : | s")
            self.assertEqual(updated["condition_styles"]["condition-b"], original["condition_styles"]["condition-b"])
            self.assertEqual(json.loads(updated["series"]), {"line-1": {"linewidth": 4}, "line-2": {"color": "#abcdef"}})
            self.assertEqual(updated["standard_error_colors"], original["standard_error_colors"])
            preview = preview_plot_editor(run, plot, updated)
            self.assertEqual(render_plot_recipe(plot.recipe, preview.overrides).figure.axes[0].lines[0].get_color(), "#b3ffb3")
            self.assertNotIn("condition-a", preview.overrides.get("condition_colors", {}))
            self.assertEqual(preview.overrides["condition_colors"]["condition-b"], "#445566")
            gradient_off = build_plot_editor_overrides(plot, {**updated, "gradient_enabled": False})
            self.assertNotIn("condition-a", gradient_off.get("condition_colors", {}))
            save_plot_editor_preview(run, preview)
            restored = plot_editor_fields_from_recreation(plot, list_plot_editor_recreation_sources(run, plot)[0])
            self.assertEqual(restored["condition_styles"]["condition-a"], "#b3ffb3 | : | s")
            history = EditHistory.start("p", fields).record(updated)
            self.assertEqual(len(history.undo), 1)
            self.assertEqual(history.step().current, original)
            self.assertEqual(history.step().step(True).current, updated)
            updated["condition_styles"]["condition-a"] = "#ff00ff | : | s"
            self.assertEqual(preview_plot_editor(run, plot, updated).overrides["condition_colors"]["condition-a"], "#ff00ff")
            plot_with_errors = copy.deepcopy(plot)
            error_line = copy.deepcopy(plot_with_errors.recipe["series"][0])
            error_line.update(id="error-line", role="uncertainty", mark="line", condition_id="condition-a")
            plot_with_errors.recipe["series"].append(error_line)
            fields_with_errors = copy.deepcopy(original)
            fields_with_errors["series"] = json.dumps({"error-line": {"color": "#aabbcc"}})
            untouched = apply_gradient_to_displayed_conditions(plot_with_errors, fields_with_errors)
            self.assertEqual(json.loads(untouched["series"])["error-line"]["color"], "#aabbcc")

    def test_resets_use_loaded_iteration_and_leave_other_sections_editable(self):
        from functions.main_hub.plot_edit_changes import reset_section, reset_condition, SECTION_FIELDS
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            plot = list_editable_plot_recipes(run)[0]
            original = plot_editor_defaults(plot)
            self.assertFalse(set(original) - {key for fields in SECTION_FIELDS.values() for key in fields})
            saved = {**original, "title": "Saved reference", "line_width": 3.5}
            saved["condition_styles"] = {**original["condition_styles"], "condition-a": "#123456 | -- | D"}
            save_plot_editor_preview(run, preview_plot_editor(plot, saved))
            starting = plot_editor_fields_from_recreation(plot, list_plot_editor_recreation_sources(run, plot)[0])
            current = copy.deepcopy(starting)
            current.update(title="New title", line_width=6.0)
            current["condition_styles"]["condition-a"] = "#ffffff | : | o"
            reset = reset_condition(starting, current, "condition-a")
            self.assertEqual(reset["condition_styles"]["condition-a"], "#123456 | -- | D")
            self.assertEqual(reset["line_width"], 6)
            reset = reset_section(starting, reset, "Appearance")
            self.assertEqual(reset["line_width"], 3.5)
            self.assertEqual(reset["title"], "New title")
            preview = preview_plot_editor(plot, reset)
            self.assertEqual(preview.overrides["title"], "New title")
            self.assertEqual(preview.overrides["line_width"], 3.5)

    def test_batch_appearance_is_one_undoable_edit_and_survives_save_and_transfer(self):
        from functions.main_hub.condition_batch import batch_appearance_update
        from functions.main_hub.plot_edit_history import EditHistory
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            plot = list_editable_plot_recipes(run)[0]
            before = plot_editor_defaults(plot)
            proposal = batch_appearance_update(plot, before, ("condition-a", "condition-b"),
                {"color": "#123456", "linestyle": "--", "marker": "D"})
            history = EditHistory.start("plot", before).record(proposal.fields)
            self.assertEqual(len(history.undo), 1)
            self.assertEqual(history.step(False).current, before)
            self.assertEqual(proposal.fields["included_conditions"], before["included_conditions"])
            preview = preview_plot_editor(plot, proposal.fields)
            save_plot_editor_preview(run, preview)
            restored = plot_editor_fields_from_recreation(plot, list_plot_editor_recreation_sources(run, plot)[0])
            applied = apply_master_visual_override(plot, before, master_visual_override_json(plot, preview.overrides))
            for values in (restored, applied):
                for identity in ("condition-a", "condition-b"):
                    self.assertEqual(values["condition_styles"][identity], "#123456 | -- | D")
            rendered = render_plot_recipe(plot.recipe, preview.overrides)
            for line in rendered.figure.axes[0].lines:
                self.assertEqual((line.get_color(), line.get_linestyle(), line.get_marker()), ("#123456", "--", "D"))
            rendered.figure.clear()

    def test_paired_numeric_controls_preserve_precise_values_and_reject_invalid_entries(self):
        import marimo as mo
        from functions.main_hub.views.plot_range_controls import slider_number_input, number_value
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            plot = list_editable_plot_recipes(run)[0]
            original = plot_editor_defaults(plot)
            fields = {**original, "light_schedule_enabled": True}
            for name, value, minimum, maximum, step in (
                ("line_width", 3.75, 0.1, 30, 0.1),
                ("light_schedule_alpha", 0.3333333333333333, 0, 1, 0.01),
                ("x_tick_rotation", -12.5, -360, 360, 1),
            ):
                fields[name] = number_value(slider_number_input(mo, value, label=name,
                    minimum=minimum, maximum=maximum, step=step).value)
            preview = preview_plot_editor(plot, fields)
            save_plot_editor_preview(run, preview)
            restored = plot_editor_fields_from_recreation(plot, list_plot_editor_recreation_sources(run, plot)[0])
            applied = apply_master_visual_override(plot, original, master_visual_override_json(plot, preview.overrides))
            for values in (restored, applied):
                for name in ("line_width", "light_schedule_alpha", "x_tick_rotation"):
                    self.assertEqual(values[name], fields[name])
            rendered = render_plot_recipe(plot.recipe, preview.overrides)
            self.assertTrue(all(line.get_linewidth() == 3.75 for line in rendered.figure.axes[0].lines))
            self.assertEqual(rendered.figure.axes[0].patches[-1].get_alpha(), fields["light_schedule_alpha"])
            rendered.figure.clear()
            for name, invalid in (("line_width", 31.25), ("light_schedule_alpha", 1.1), ("x_tick_rotation", 361)):
                with self.subTest(name=name), self.assertRaises(PlotEditorError):
                    preview_plot_editor(plot, {**fields, name: invalid})
            cleared = number_value(slider_number_input(mo, None, label="Width", minimum=0.1,
                maximum=30, step=0.1, empty_label="Original widths").value)
            self.assertIsNone(cleared)
            self.assertNotIn("line_width", preview_plot_editor(plot, {**original, "line_width": cleared}).overrides)

    def test_structured_ranges_keep_precision_and_schedule_units_through_save_and_apply(self):
        import marimo as mo
        from functions.main_hub.views.plot_range_controls import axis_limit_input, interval_input
        from functions.main_hub.plot_edit_history import EditHistory
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            plot = list_editable_plot_recipes(run)[0]
            fields = plot_editor_defaults(plot)
            bounds = "[0.17497694316787282, 1.215724839009335]"
            fields.update(xlim="auto", ylim=bounds, light_schedule_enabled=True,
                          light_schedule_unit="minutes", light_schedule_intervals="[[60, 70], [120, 130]]")
            preview = preview_plot_editor(plot, fields)
            saved = save_plot_editor_preview(run, preview)
            original = saved.sidecar_path.read_bytes()
            restored = plot_editor_fields_from_recreation(plot, list_plot_editor_recreation_sources(run, plot)[0])
            for name in ("xlim", "ylim"):
                restored[name] = axis_limit_input(mo, name[0], restored[name]).value["value"]
            restored["light_schedule_intervals"] = interval_input(mo, restored["light_schedule_intervals"]).value["value"]
            self.assertEqual(json.loads(restored["ylim"]), json.loads(bounds))
            self.assertEqual(restored["xlim"], "auto")
            payload = master_visual_override_json(plot, build_plot_editor_overrides(plot, restored))
            applied = apply_master_visual_override(plot, plot_editor_defaults(plot), payload)
            self.assertEqual(applied["light_schedule_unit"], "minutes")
            self.assertEqual(json.loads(applied["light_schedule_intervals"]), [[60, 70], [120, 130]])
            history = EditHistory.start("plot", applied)
            for name, invalid in (("ylim", "[null, 2]"), ("light_schedule_intervals", "[[60,"),
                                  ("light_schedule_intervals", "[[70, 60]]")):
                broken = {**applied, name: invalid}
                with self.subTest(name=name, invalid=invalid), self.assertRaises(PlotEditorError):
                    preview_plot_editor(plot, broken)
                self.assertEqual(history.record(broken).step(False).current, applied)
            self.assertEqual(saved.sidecar_path.read_bytes(), original)

    def test_visual_inspector_choices_render_and_survive_copy_reload(self):
        import marimo as mo
        from functions.main_hub.views.plot_style_controls import condition_style_input, condition_style_texts
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            plot = list_editable_plot_recipes(run)[0]
            fields = plot_editor_defaults(plot)
            # Vertical markers contain the legacy field separator themselves.
            fields["condition_styles"]["condition-a"] = "#123456 | -- | |"
            preview = preview_plot_editor(plot, fields)
            save_plot_editor_preview(run, preview)
            restored = plot_editor_fields_from_recreation(plot, list_plot_editor_recreation_sources(run, plot)[0])
            widget = condition_style_input(mo, restored["condition_styles"]["condition-a"], has_line=True)
            values = condition_style_texts({"condition-a": {name: child.value for name, child in widget.elements.items()}})
            self.assertEqual(values["condition-a"], "#123456 | -- | |")
            payload = master_visual_override_json(plot, preview.overrides)
            applied = apply_master_visual_override(plot, plot_editor_defaults(plot), payload)
            self.assertEqual(applied["condition_styles"]["condition-a"], values["condition-a"])
            rendered = render_plot_recipe(plot.recipe, build_plot_editor_overrides(plot, applied))
            line = rendered.figure.axes[0].lines[0]
            self.assertEqual(line.get_marker(), "|")
            self.assertEqual(line.get_linestyle(), "--")
            self.assertEqual(line.get_color(), "#123456")
            rendered.figure.clear()

    def test_marker_and_error_controls_survive_save_reload_copy_and_apply(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            # Add a captured, condition-owned uncertainty band to the fixture.
            index_path = run / "results" / "svg" / "lum_graphs" / "plot_index.json"
            index = json.loads(index_path.read_text())
            index["plots"][0]["recipe"]["series"].append({"id": "band-a", "mark": "polygon", "condition_id": "condition-a",
                "polygons": [[[0, 0.8], [1, 1.8], [1, 2.2], [0, 1.2]]],
                "style": {"facecolor": "#8899aa", "alpha": 0.2}})
            index_path.write_text(json.dumps(index))
            plot = list_editable_plot_recipes(run)[0]
            fields = plot_editor_defaults(plot)
            fields.update(markers_visible=False, standard_error_visible=False, half_value_line_visible=False, line_width=4.25)
            fields["legend_identity_fields"] = {"parameter_1_value": True, "control": True}
            fields["standard_error_colors"]["condition-a"] = "#ff00ff"
            preview = preview_plot_editor(plot, fields)
            saved = save_plot_editor_preview(run, preview)
            original = saved.sidecar_path.read_bytes()
            restored = plot_editor_fields_from_recreation(plot, list_plot_editor_recreation_sources(run, plot)[0])
            self.assertFalse(restored["markers_visible"])
            self.assertFalse(restored["standard_error_visible"])
            self.assertFalse(restored["half_value_line_visible"])
            self.assertEqual(restored["line_width"], 4.25)
            self.assertEqual(restored["standard_error_colors"]["condition-a"], "#ff00ff")
            payload = master_visual_override_json(plot, preview.overrides)
            applied = apply_master_visual_override(plot, plot_editor_defaults(plot), payload)
            from functions.plotting.legend_labels import legend_field_options
            self.assertEqual(set(applied["legend_identity_fields"]), set(legend_field_options(plot.recipe)))
            self.assertEqual(build_plot_editor_overrides(plot, applied), preview.overrides)
            self.assertEqual(applied["line_width"], 4.25)
            applied["standard_error_visible"] = True
            rendered = render_plot_recipe(plot.recipe, build_plot_editor_overrides(plot, applied))
            self.assertEqual(len(rendered.figure.axes[0].patches), 1)
            self.assertEqual(rendered.figure.axes[0].patches[0].get_facecolor()[:3], (1, 0, 1))
            self.assertTrue(all(line.get_linewidth() == 4.25 for line in rendered.figure.axes[0].lines))
            rendered.figure.clear()
            applied["standard_error_colors"]["condition-a"] = "#"
            with self.assertRaisesRegex(PlotEditorError, "Standard error color"):
                build_plot_editor_overrides(plot, applied)
            self.assertEqual(saved.sidecar_path.read_bytes(), original)

    def test_cross_layout_apply_populates_controls_by_condition_not_artist_number(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            source = list_editable_plot_recipes(self._create_run(Path(tmpdir)))[0]
            target_recipe = copy.deepcopy(source.recipe)
            target_recipe["series"] = list(reversed(target_recipe["series"]))
            for index, item in enumerate(target_recipe["series"], 1):
                item["id"] = f"target-{index}"
            extra = copy.deepcopy(target_recipe["series"][0])
            extra.update(id="target-extra", condition_id="condition-c")
            target_recipe["series"].append(extra)
            target_recipe["conditions"].append({"id": "condition-c", "label": "Condition C"})
            target = replace(source, recipe=target_recipe)
            fields = plot_editor_defaults(source)
            fields["condition_styles"]["condition-a"] = "#123456 | : | s"
            fields.update(title="Shared style", x_tick_fontsize=17, light_schedule_enabled=True,
                          light_schedule_unit="minutes", light_schedule_intervals="[[60, 70]]")
            payload = master_visual_override_json(source, build_plot_editor_overrides(source, fields))
            warnings = []
            before = plot_editor_defaults(target)
            applied = apply_master_visual_override(target, before, payload, warnings=warnings)
            self.assertFalse(warnings)
            self.assertEqual(applied["condition_styles"]["condition-a"], "#123456 | : | s")
            self.assertEqual(applied["condition_styles"]["condition-b"], before["condition_styles"]["condition-b"])
            self.assertEqual(applied["condition_styles"]["condition-c"], before["condition_styles"]["condition-c"])
            self.assertEqual(applied["light_schedule_unit"], "minutes")
            self.assertEqual(json.loads(applied["light_schedule_intervals"]), [[60, 70]])
            self.assertEqual(applied["x_tick_fontsize"], 17)
            preview = preview_plot_editor(target, applied)
            self.assertIn("target-2", preview.overrides["series"])
            self.assertNotIn("target-1", preview.overrides["series"])

    def test_light_schedule_values_and_unit_survive_save_reload_copy_and_apply(self):
        for unit in ("hours", "minutes"):
            for schedule_type in ("intervals", "duty_cycle"):
                with self.subTest(unit=unit, schedule_type=schedule_type), tempfile.TemporaryDirectory() as tmpdir:
                    run = self._create_run(Path(tmpdir) / "source")
                    plot = list_editable_plot_recipes(run)[0]
                    fields = plot_editor_defaults(plot)
                    fields.update(light_schedule_enabled=True, light_schedule_type=schedule_type,
                                  light_schedule_unit=unit, light_schedule_intervals="[[60, 70], [120, 130]]",
                                  light_schedule_start=60, light_schedule_end=180,
                                  light_schedule_light_duration=10, light_schedule_dark_duration=50)
                    preview = preview_plot_editor(plot, fields)
                    saved = save_plot_editor_preview(run, preview)
                    original = saved.sidecar_path.read_bytes()
                    source = list_plot_editor_recreation_sources(run, plot)[0]
                    restored = plot_editor_fields_from_recreation(plot, source)
                    target = list_editable_plot_recipes(self._create_run(Path(tmpdir) / "target"))[0]
                    for _ in range(3):
                        payload = master_visual_override_json(plot, build_plot_editor_overrides(plot, restored))
                        restored = apply_master_visual_override(target, plot_editor_defaults(target), payload)
                        self.assertEqual(restored["light_schedule_unit"], unit)
                        if schedule_type == "intervals":
                            self.assertEqual(json.loads(restored["light_schedule_intervals"]), [[60, 70], [120, 130]])
                        else:
                            for name, expected in (("start", 60), ("end", 180), ("light_duration", 10), ("dark_duration", 50)):
                                self.assertEqual(restored[f"light_schedule_{name}"], expected)
                        rendered = render_plot_recipe(target.recipe, build_plot_editor_overrides(target, restored))
                        xs = rendered.figure.axes[0].patches[-2].get_xy()[:, 0]
                        self.assertAlmostEqual(xs.min(), 1 if unit == "minutes" else 60)
                        self.assertAlmostEqual(xs.max(), 70 / 60 if unit == "minutes" else 70)
                        rendered.figure.clear()
                    self.assertEqual(saved.sidecar_path.read_bytes(), original)

    def test_exact_baseline_limits_are_fixed_even_with_condition_auto_fit(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            plot = list_editable_plot_recipes(self._create_run(Path(tmpdir)))[0]
            plot.recipe["axes"]["y"]["limits"] = [0.17497694316787282, 1.215724839009335]
            fields = plot_editor_defaults(plot)
            fields.update(included_conditions=("condition-a",), auto_fit_conditions=True)
            fields["ylim"] = "[0.17497694316787282, 1.215724839009335]"
            overrides = build_plot_editor_overrides(plot, fields)
            self.assertEqual(overrides["ylim"], [0.17497694316787282, 1.215724839009335])
            rendered = render_plot_recipe(plot.recipe, overrides)
            self.assertEqual(rendered.figure.axes[0].get_ylim(), tuple(overrides["ylim"]))
            rendered.figure.clear()
            fields["ylim"] = "auto"
            auto = render_plot_recipe(plot.recipe, build_plot_editor_overrides(plot, fields))
            self.assertNotEqual(auto.figure.axes[0].get_ylim(), tuple(overrides["ylim"]))
            auto.figure.clear()

    def test_x_limits_auto_rescales_and_survives_override_transfer(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            plot = list_editable_plot_recipes(self._create_run(Path(tmpdir)))[0]
            plot.recipe["axes"]["x"]["limits"] = [-10, 10]
            fields = plot_editor_defaults(plot)
            fields["xlim"] = "auto"
            overrides = build_plot_editor_overrides(plot, fields)
            self.assertEqual(overrides["xlim"], "auto")
            axes = render_plot_recipe(plot.recipe, overrides).figure.axes[0]
            self.assertNotEqual(axes.get_xlim(), (-10, 10))
            applied = apply_master_visual_override(plot, plot_editor_defaults(plot), master_visual_override_json(plot, overrides))
            self.assertEqual(applied["xlim"], "auto")

    def test_recreated_auto_fit_edits_show_auto_for_omitted_axis_limits(self):
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as tmpdir:
            plot = list_editable_plot_recipes(self._create_run(Path(tmpdir)))[0]
            source = SimpleNamespace(reusable=True, overrides={
                "included_conditions": ["condition-a"], "auto_fit_conditions": True})
            fields = plot_editor_fields_from_recreation(plot, source)
            self.assertEqual((fields["xlim"], fields["ylim"]), ("auto", "auto"))
            source.overrides["ylim"] = [0, 3]
            fixed = plot_editor_fields_from_recreation(plot, source)
            self.assertEqual(json.loads(fixed["ylim"]), [0, 3])
            self.assertEqual(build_plot_editor_overrides(plot, fixed)["ylim"], [0, 3])

    def test_manual_invalid_inputs_are_recoverable_and_never_write_artifacts(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            plot = list_editable_plot_recipes(run)[0]
            originals = {p: p.read_bytes() for p in run.rglob("*") if p.is_file()}
            cases = [
                {"light_schedule_enabled": True, "light_schedule_intervals": value}
                for value in ("[", "[[0,]]", "null", "[[0]]", "[[2, 1]]", "[[NaN, 1]]", "[[0, Infinity]]")
            ] + [
                {"xlim": "["}, {"ylim": "[0]"}, {"ylim": "[0, Infinity]"},
                {"x_tick_rotation": None}, {"x_tick_rotation": "unfinished"},
                {"x_tick_fontsize": None}, {"y_tick_fontsize": float('nan')},
                {"x_label_fontsize": -1}, {"y_label_fontsize": 300},
                {"title_fontsize": None}, {"legend_fontsize": float('inf')},
                {"data_value_fontsize": 0}, {"width_inches": None},
                {"height_inches": float('inf')}, {"legend_location": "nowhere"},
                {"gradient_low": "#"}, {"gradient_high": "unfinished"},
                {"gradient_negative": ""}, {"gradient_positive": "#123"},
                {"series": "{"}, {"series": "[]"},
                {"series": '{"line-1":{"linewidth":NaN}}'},
                {"title": r"$\notacommand$"},
                {"light_schedule_enabled": True, "light_schedule_color": "#"},
                {"light_schedule_enabled": True, "light_schedule_alpha": None},
                {"light_schedule_enabled": True, "light_schedule_height": float('nan')},
                {"light_schedule_enabled": True, "light_schedule_type": "duty_cycle", "light_schedule_end": None},
                {"light_schedule_enabled": True, "light_schedule_type": "duty_cycle", "light_schedule_start": None},
                {"light_schedule_enabled": True, "light_schedule_type": "duty_cycle", "light_schedule_light_duration": None},
                {"light_schedule_enabled": True, "light_schedule_type": "duty_cycle", "light_schedule_dark_duration": -1},
                {"light_schedule_enabled": True, "light_schedule_type": "duty_cycle",
                 "light_schedule_light_duration": 1e-30, "light_schedule_dark_duration": 1e-30},
            ]
            for changes in cases:
                with self.subTest(changes=changes):
                    fields = {**plot_editor_defaults(plot), **changes}
                    with self.assertRaises(PlotEditorError):
                        preview_plot_editor(plot, fields)
                    recovered = preview_plot_editor(plot, plot_editor_defaults(plot))
                    self.assertIn('<svg', recovered.svg)
            self.assertEqual(originals, {p: p.read_bytes() for p in run.rglob("*") if p.is_file()})

    def test_bar_condition_hex_edit_overrides_gradient_and_survives_reload(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            index_path = run / "results/svg/lum_graphs/plot_index.json"
            index = json.loads(index_path.read_text())
            figure, axes = plt.subplots()
            bars = axes.bar([1, 2], [3, 4], color=["#336699", "#cc8844"])
            for bar, condition_id in zip(bars, ("condition-a", "condition-b")):
                bar._experiment_condition_id = condition_id
            set_plot_recipe_context(figure, {"conditions": index["plots"][0]["recipe"]["conditions"]})
            index["plots"][0]["recipe"] = recipe_from_matplotlib(figure, plot_key="01_signal_over_time")
            index_path.write_text(json.dumps(index))
            plot = list_editable_plot_recipes(run)[0]
            fields = plot_editor_defaults(plot)
            self.assertEqual(fields["condition_styles"]["condition-a"], "#1f77b4 | - | none")
            fields["gradient_enabled"] = True
            fields["condition_styles"]["condition-a"] = "#ff00ff | - | none"
            preview = preview_plot_editor(plot, fields)
            self.assertEqual(preview.overrides["condition_colors"], {"condition-a": "#ff00ff"})
            save_plot_editor_preview(run, preview)
            restored = plot_editor_fields_from_recreation(plot, list_plot_editor_recreation_sources(run, plot)[0])
            self.assertEqual(build_plot_editor_overrides(plot, restored), preview.overrides)

    def test_gradient_round_trip_and_manual_color_precedence(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            plot = list_editable_plot_recipes(run)[0]
            fields = plot_editor_defaults(plot)
            fields.update(gradient_enabled=True, gradient_parameter="parameter_2", gradient_palette="Green",
                          gradient_low="#eeeeee", gradient_high="#008000",
                          gradient_negative="#123456",
                          gradient_positive="#654321", point_borders=True)
            # A marker-only edit must not freeze the original color over the gradient.
            fields["condition_styles"]["condition-a"] = "#1f77b4 | -- | s"
            preview = preview_plot_editor(plot, fields)
            self.assertNotIn("color", preview.overrides["series"]["line-1"])
            fields["condition_styles"]["condition-b"] = "#ff00ff | - | none"
            preview = preview_plot_editor(plot, fields)
            self.assertEqual(preview.overrides["condition_colors"], {"condition-b": "#ff00ff"})
            self.assertEqual(parse_master_visual_override(
                plot, master_visual_override_json(plot, preview.overrides)
            ), preview.overrides)
            transferred = apply_master_visual_override(plot, plot_editor_defaults(plot),
                master_visual_override_json(plot, preview.overrides))
            self.assertEqual(transferred["gradient_parameter"], "parameter_2")
            self.assertEqual(transferred["gradient_control_mode"], "auto")
            save_plot_editor_preview(run, preview)
            source = list_plot_editor_recreation_sources(run, plot)[0]
            restored = plot_editor_fields_from_recreation(plot, source)
            self.assertTrue(restored["gradient_enabled"])
            self.assertEqual(restored["gradient_parameter"], "parameter_2")
            self.assertEqual(restored["gradient_control_mode"], "auto")
            self.assertEqual(restored["gradient_palette"], "Green")
            self.assertEqual(restored["gradient_low"], "#eeeeee")
            self.assertEqual(restored["gradient_high"], "#008000")
            self.assertEqual(restored["gradient_negative"], "#123456")
            self.assertEqual(restored["gradient_positive"], "#654321")
            self.assertNotIn("gradient_flat", restored)
            self.assertTrue(restored["point_borders"])
            self.assertEqual(build_plot_editor_overrides(plot, restored), preview.overrides)
            restored["gradient_enabled"] = False
            off = build_plot_editor_overrides(plot, restored)
            self.assertFalse(off["gradient"]["enabled"])
            self.assertEqual(off["condition_colors"], {"condition-b": "#ff00ff"})

    def tearDown(self) -> None:
        plt.close("all")

    def _create_run(self, root: Path) -> Path:
        run = root / "260817_plot_editor_r1"
        index_folder = run / "results" / "svg" / "lum_graphs"
        index_folder.mkdir(parents=True)
        (run / "master_config.yaml").write_text(
            yaml.safe_dump({"plotting": {"params": {"output_stem": "lum_graphs"}}}),
            encoding="utf-8",
        )
        (run / "results" / "lum_graphs.pdf").write_bytes(b"pdf")
        figure, axes = plt.subplots()
        line_a = axes.plot(
            [0, 1], [1, 2], label="Condition A", color="#336699", linestyle="--", marker="o"
        )[0]
        line_b = axes.plot([0, 1], [2, 3], label="Condition B", color="#cc8844")[0]
        line_a._experiment_condition_id = "condition-a"
        line_b._experiment_condition_id = "condition-b"
        axes._experiment_legend_conditions = {
            "Condition A": ("condition-a",),
            "Condition B": ("condition-b",),
        }
        axes.set_title("Signal over time")
        axes.set_xlabel("Hours")
        axes.set_ylabel("Signal")
        axes.legend(loc="upper left")
        set_plot_recipe_context(
            figure,
            {
                "conditions": [
                    {"id": "condition-a", "label": "Condition A", "label_metadata": {"condition": "A", "reporter": "GFP"},
                     "legend_metadata": {"condition_reporter": "A (GFP)", "parameter_1_value": "5", "control": "experimental"}},
                    {"id": "condition-b", "label": "Condition B", "label_metadata": {"condition": "B", "reporter": "GFP"},
                     "legend_metadata": {"condition_reporter": "B (GFP)", "parameter_1_value": "10", "control": "experimental"}},
                ]
            },
        )
        recipe = recipe_from_matplotlib(
            figure,
            plot_key="01_signal_over_time",
            producer={"module": "lum_graph"},
        )
        (index_folder / "plot_index.json").write_text(
            json.dumps(
                {
                    "version": 1,
                    "output_stem": "lum_graphs",
                    "pdf_relative_path": "lum_graphs.pdf",
                    "producer": {"stage": "plotting", "module": "lum_graph"},
                    "plots": [
                        {
                            "key": "01_signal_over_time",
                            "page": 1,
                            "title": "Signal over time",
                            "svg_relative_path": "svg/lum_graphs/01_signal_over_time.svg",
                            "recipe": recipe,
                        }
                    ],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        return run

    def test_preview_and_save_creates_one_immutable_plot_iteration(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            plots = list_editable_plot_recipes(run)
            self.assertEqual(len(plots), 1)
            self.assertEqual(plots[0].label, "(1) Signal over time · lum_graphs")
            fields = plot_editor_defaults(plots[0])
            fields["title"] = "Adjusted signal"
            fields["ylim"] = "auto"
            fields["series"] = '{"line-1": {"color": "#ff0000"}}'

            preview = preview_plot_editor(plots[0], fields)
            saved = save_plot_editor_preview(run, preview)

            self.assertIn("Adjusted signal", preview.svg)
            self.assertEqual(preview.overrides["title"], "Adjusted signal")
            self.assertEqual(preview.overrides["ylim"], "auto")
            self.assertEqual(saved.iteration, "v1")
            self.assertTrue(saved.artifact_path.is_file())
            sidecar = json.loads(saved.sidecar_path.read_text(encoding="utf-8"))
            self.assertEqual(sidecar["overrides"], preview.overrides)
            self.assertEqual(sidecar["renderer"]["name"], "plot_recipe_adapter")

    def test_filtered_iteration_records_included_condition_ids(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            plot = list_editable_plot_recipes(run)[0]
            fields = plot_editor_defaults(plot)
            fields["included_conditions"] = ("condition-a",)
            fields["auto_fit_conditions"] = True

            preview = preview_plot_editor(plot, fields)
            saved = save_plot_editor_preview(run, preview)

            sidecar = json.loads(saved.sidecar_path.read_text(encoding="utf-8"))
            self.assertEqual(sidecar["overrides"]["included_conditions"], ["condition-a"])
            self.assertTrue(sidecar["overrides"]["auto_fit_conditions"])

    def test_gradient_off_uses_standard_cycle_and_disables_point_borders(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            plot = list_editable_plot_recipes(self._create_run(Path(tmpdir)))[0]
            overrides = build_plot_editor_overrides(plot, plot_editor_defaults(plot))
            self.assertFalse(overrides["gradient"]["enabled"])
            self.assertNotIn("flat", overrides["gradient"])
            self.assertNotIn("gradient_flat", plot_editor_defaults(plot))
            axes = render_plot_recipe(plot.recipe, overrides).figure.axes[0]
            from matplotlib.colors import to_hex
            colors = [to_hex(line.get_color()) for line in axes.lines[:2]]
            self.assertEqual(colors, ["#1f77b4", "#ff7f0e"])
            self.assertEqual([to_hex(line.get_color()) for line in axes.get_legend().get_lines()], colors)
            self.assertEqual([text.split('|')[0].strip() for text in plot_editor_defaults(plot)["condition_styles"].values()], colors)
            self.assertFalse(overrides["point_borders"])

    def test_fonts_and_legend_fields_save_copy_and_recreate(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            plot = list_editable_plot_recipes(run)[0]
            fields = plot_editor_defaults(plot)
            edits = {"title_fontsize": 11, "x_tick_fontsize": 12, "y_tick_fontsize": 13, "x_label_fontsize": 14,
                     "y_label_fontsize": 15, "legend_fontsize": 16,
                     "data_value_fontsize": 17, "data_values_visible": True,
                     "legend_identity_fields": {"parameter_1_value": True, "control": True}}
            fields.update(edits)
            preview = preview_plot_editor(plot, fields)
            saved = save_plot_editor_preview(run, preview)
            self.assertEqual(json.loads(saved.sidecar_path.read_text())["overrides"], preview.overrides)
            payload = master_visual_override_json(plot, preview.overrides)
            copied = plot_editor_defaults(plot)
            copied = apply_master_visual_override(plot, copied, payload)
            self.assertEqual(build_plot_editor_overrides(plot, copied), preview.overrides)
            sources = list_plot_editor_recreation_sources(run, plot)
            replay = plot_editor_fields_from_recreation(plot, sources[0])
            for name in edits:
                if name == "legend_identity_fields":
                    self.assertEqual({k for k, v in replay[name].items() if v},
                                     {k for k, v in preview.overrides[name].items() if v})
                else:
                    self.assertEqual(replay[name], preview.overrides[name])

    def test_legend_title_preset_and_custom_titles_round_trip(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            plot = list_editable_plot_recipes(run)[0]
            fields = plot_editor_defaults(plot)
            self.assertEqual(fields["legend_title"], "Experimental Conditions")
            self.assertIn("Experimental Conditions</text>", preview_plot_editor(plot, fields).svg)

            for title in ("Light and IPTG", ""):
                with self.subTest(title=title):
                    fields["legend_title"] = title
                    preview = preview_plot_editor(plot, fields)
                    saved = save_plot_editor_preview(run, preview)
                    self.assertEqual(json.loads(saved.sidecar_path.read_text())["overrides"]["legend"]["title"], title)
                    source = next(item for item in list_plot_editor_recreation_sources(run, plot)
                                  if item.iteration == saved.iteration)
                    restored = plot_editor_fields_from_recreation(plot, source)
                    self.assertEqual(restored["legend_title"], title)
                    payload = master_visual_override_json(plot, preview.overrides)
                    transferred = apply_master_visual_override(plot, plot_editor_defaults(plot), payload)
                    axes = render_plot_recipe(plot.recipe, build_plot_editor_overrides(plot, transferred)).figure.axes[0]
                    self.assertEqual(axes.get_legend().get_title().get_text(), title)

    def test_master_visual_override_round_trips_to_a_compatible_plot(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            source = list_editable_plot_recipes(self._create_run(Path(tmpdir) / "source"))[0]
            source_fields = plot_editor_defaults(source)
            source_fields.update(
                {
                    "title": "Shared presentation",
                    "grid": True,
                    "legend_visible": True,
                    "legend_location": "lower right",
                }
            )
            source_preview = preview_plot_editor(source, source_fields)
            payload = master_visual_override_json(source, source_preview.overrides)

            self.assertNotIn("\n", payload)
            target = list_editable_plot_recipes(self._create_run(Path(tmpdir) / "target"))[0]
            target_fields = plot_editor_defaults(target)
            target_fields = apply_master_visual_override(target, target_fields, payload)
            target_preview = preview_plot_editor(target, target_fields)

            self.assertEqual(
                target_preview.overrides["title"], "Shared presentation"
            )
            self.assertTrue(target_preview.overrides["grid"])
            self.assertEqual(
                target_preview.overrides["legend"],
                {"visible": True, "location": "lower right", "title": "Experimental Conditions"},
            )
            self.assertEqual(target_fields["master_visual_override"], payload)
            target_fields["title"] = "Edited after Apply"
            target_fields["grid"] = False
            changed = preview_plot_editor(target, target_fields)
            self.assertEqual(changed.overrides["title"], "Edited after Apply")
            self.assertNotEqual(changed.overrides.get("grid"), True)

    def test_master_paste_is_inert_and_apply_is_atomic_and_partial(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            plot = list_editable_plot_recipes(self._create_run(Path(tmpdir)))[0]
            fields = plot_editor_defaults(plot)
            fields["title"] = "Keep this"
            original = copy.deepcopy(fields)
            for value in ('{', 'null', ''):
                pasted = {**fields, "master_visual_override": value}
                self.assertEqual(build_plot_editor_overrides(plot, pasted), build_plot_editor_overrides(plot, fields))
                with self.assertRaises(PlotEditorError):
                    apply_master_visual_override(plot, fields, value)
                self.assertEqual(fields, original)
            applied = apply_master_visual_override(plot, fields, master_visual_override_json(plot, {
                "grid": True, "x_tick_fontsize": 14,
                "gradient": {"enabled": True, "palette": "Custom", "low": "#123456", "high": "#abcdef"},
                "light_schedule": {"type": "intervals", "unit": "minutes", "intervals": [[0, 60]]},
            }))
            self.assertEqual(applied["title"], "Keep this")
            self.assertTrue(applied["grid"])
            self.assertTrue(applied["gradient_enabled"])
            self.assertEqual(applied["gradient_parameter"], "order")
            self.assertEqual(applied["gradient_control_mode"], "legacy")
            self.assertEqual(applied["gradient_low"], "#123456")
            self.assertEqual(applied["x_tick_fontsize"], 14)
            self.assertTrue(applied["light_schedule_enabled"])
            self.assertEqual(applied["light_schedule_unit"], "minutes")
            self.assertEqual(json.loads(applied["light_schedule_intervals"]), [[0, 60]])
            self.assertEqual(fields, original)
            fields["_history_aux"] = {"endpoints": {"Blue_low": "#ffffff", "Custom_low": "#000000"}}
            applied = apply_master_visual_override(plot, fields, master_visual_override_json(plot, {
                "gradient": {"enabled": True, "palette": "Custom", "low": "#123456", "high": "#abcdef"},
                "condition_colors": {"condition-a": "#654321"},
                "included_conditions": ["condition-a"],
                "auto_fit_conditions": True,
                "figure": {"width_inches": 10, "height_inches": 4},
                "point_borders": True,
            }))
            self.assertEqual(applied["_history_aux"]["endpoints"]["Custom_low"], "#123456")
            self.assertEqual(applied["_history_aux"]["endpoints"]["Blue_low"], "#ffffff")
            self.assertTrue(applied["condition_styles"]["condition-a"].startswith("#654321"))
            self.assertEqual(applied["included_conditions"], ("condition-a",))
            self.assertTrue(applied["auto_fit_conditions"])
            self.assertEqual((applied["width_inches"], applied["height_inches"]), (10, 4))
            self.assertTrue(applied["point_borders"])

    def test_fold_change_bar_accepts_formatting_from_signal_bars_with_error_artists(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            base = list_editable_plot_recipes(self._create_run(Path(tmpdir)))[0]

            def bar_plot(title, heights, *, errors=False):
                figure, axes = plt.subplots()
                bars = axes.bar([0, 1], heights)
                for bar, condition in zip(bars, ("condition-a", "condition-b")):
                    bar._experiment_condition_id = condition
                axes.set_title(title)
                context = {"conditions": base.recipe["conditions"]}
                if errors:
                    axes.errorbar([0, 1], heights, yerr=[0.1, 0.2], fmt="none")
                    context.update(plot_kind="condition_bar", data={"grouped": {"time": [1]}})
                set_plot_recipe_context(figure, context)
                return replace(base, title=title, recipe=recipe_from_matplotlib(
                    figure, plot_key=title, producer={"module": "bar_graph"},
                ))

            fold = bar_plot("Fold Change", [1, 2.5])
            for title, heights in (("Raw Signal", [10, 25]), ("Normalized Signal", [3, 7.5])):
                with self.subTest(title=title):
                    source = bar_plot(title, heights, errors=True)
                    segments = next(item["id"] for item in source.recipe["series"] if item["mark"] == "segments")
                    options = {"condition_colors": {"condition-a": "#123456"},
                               "included_conditions": ["condition-a"], "data_values_visible": True,
                               "data_value_fontsize": 17, "bar_timepoint": 2,
                               "series": {segments: {"linewidth": 2}}}
                    warnings = []
                    fields = apply_master_visual_override(
                        fold, plot_editor_defaults(fold), master_visual_override_json(source, options),
                        warnings=warnings,
                    )
                    overrides = build_plot_editor_overrides(fold, fields)
                    self.assertEqual(overrides["condition_colors"], options["condition_colors"])
                    self.assertEqual(overrides["included_conditions"], ["condition-a"])
                    self.assertTrue(overrides["data_values_visible"])
                    self.assertEqual(overrides["data_value_fontsize"], 17)
                    self.assertNotIn("bar_timepoint", overrides)
                    self.assertIn(segments, " ".join(warnings))
                    axes = render_plot_recipe(fold.recipe, overrides).figure.axes[0]
                    self.assertEqual([bar.get_height() for bar in axes.patches], [1])

    def test_master_visual_override_rejects_an_incompatible_plot_type(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            plot = list_editable_plot_recipes(self._create_run(Path(tmpdir)))[0]
            payload = json.loads(master_visual_override_json(plot, {"grid": True}))
            payload["plot_type"]["series_marks"] = ["bar", "line"]

            with self.assertRaisesRegex(PlotEditorError, "different plot type"):
                parse_master_visual_override(plot, json.dumps(payload))

    def test_transfer_updates_condition_controls_with_mixed_series_styles(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            index_path = run / "results" / "svg" / "lum_graphs" / "plot_index.json"
            index = json.loads(index_path.read_text())
            line = index["plots"][0]["recipe"]["series"][0]
            line["condition_ids"] = [line.pop("condition_id")]
            index_path.write_text(json.dumps(index))
            plot = list_editable_plot_recipes(run)[0]
            payload = master_visual_override_json(plot, {
                "condition_colors": {"condition-a": "#aa0000"},
                "series": {"line-1": {"color": "#123456", "linestyle": ":", "linewidth": 4.0}},
            })
            applied = apply_master_visual_override(plot, plot_editor_defaults(plot), payload)
            self.assertTrue(applied["condition_styles"]["condition-a"].startswith("#123456 | :"))
            self.assertEqual(json.loads(applied["series"])["line-1"], {"linewidth": 4.0})
            result = build_plot_editor_overrides(plot, applied)
            self.assertEqual(result["series"]["line-1"]["linewidth"], 4.0)
            self.assertEqual(result["series"]["line-1"]["color"], "#123456")

    def test_condition_style_boxes_reflect_and_override_owned_line_styles(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            plot = list_editable_plot_recipes(self._create_run(Path(tmpdir)))[0]
            fields = plot_editor_defaults(plot)
            self.assertEqual(
                fields["condition_styles"]["condition-a"],
                "#1f77b4 | -- | o",
            )
            fields["condition_styles"]["condition-a"] = "#ff0000 | : | s"

            preview = preview_plot_editor(plot, fields)

            self.assertEqual(
                preview.overrides["series"]["line-1"],
                {"color": "#ff0000", "linestyle": ":", "marker": "s"},
            )
            rendered = render_plot_recipe(plot.recipe, preview.overrides)
            self.assertEqual(rendered.figure.axes[0].get_legend().legend_handles[0].get_color(), "#ff0000")
            fields["condition_styles"]["condition-a"] = "1, 0, 0 | - | o"
            with self.assertRaisesRegex(PlotEditorError, "hex color"):
                build_plot_editor_overrides(plot, fields)
            self.assertEqual(
                condition_style_validation_errors(plot, fields["condition_styles"]),
                {
                    "condition-a": (
                        "Condition style for 'condition-a' must be a six-digit "
                        "hex color such as #3B82F6."
                    )
                },
            )

    def test_legacy_replicate_recipe_styles_all_replicates_per_condition(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            index_path = run / "results" / "svg" / "lum_graphs" / "plot_index.json"
            index = json.loads(index_path.read_text(encoding="utf-8"))
            recipe = index["plots"][0]["recipe"]
            original = recipe["series"][:2]
            recipe["series"] = [
                {key: value for key, value in item.items() if key != "condition_id"}
                for item in [*original, *original]
            ]
            for position, item in enumerate(recipe["series"], start=1):
                item["id"] = f"line-{position}"
            recipe["source"] = {"plot_kind": "replicate_line"}
            index_path.write_text(json.dumps(index), encoding="utf-8")

            plot = list_editable_plot_recipes(run)[0]
            fields = plot_editor_defaults(plot)
            self.assertEqual(len(fields["condition_styles"]), 2)
            fields["condition_styles"]["condition-a"] = "#ff0000 | : | s"

            preview = preview_plot_editor(plot, fields)

            self.assertEqual(
                preview.overrides["series"],
                {
                    "line-1": {"color": "#ff0000", "linestyle": ":", "marker": "s"},
                    "line-3": {"color": "#ff0000", "linestyle": ":", "marker": "s"},
                },
            )

    def test_shared_artist_condition_table_placeholders_are_not_overrides(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            plot = list_editable_plot_recipes(self._create_run(Path(tmpdir)))[0]
            fields = plot_editor_defaults(plot)
            # The view creates these disabled cells for condition rows that do
            # not own a line artist (such as categorical point plots).
            fields["condition_styles"]["condition-with-shared-artist"] = (
                "Shared artist (advanced JSON)"
            )

            overrides = build_plot_editor_overrides(plot, fields)

            self.assertNotIn("series", overrides)

    def test_recreation_restores_condition_styles_to_table_cells(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            original_plot = list_editable_plot_recipes(run)[0]
            original_fields = plot_editor_defaults(original_plot)
            original_fields["condition_styles"]["condition-a"] = "#ff0000 | : | s"
            old = save_plot_editor_preview(
                run,
                preview_plot_editor(original_plot, original_fields),
            )

            (run / "master_config.yaml").write_text(
                yaml.safe_dump({"plotting": {"params": {"output_stem": "lum_graphs", "ylim": "auto"}}}),
                encoding="utf-8",
            )
            register_plot_iteration_baseline(run)
            current_plot = list_editable_plot_recipes(run)[0]
            source = list_plot_editor_recreation_sources(run, current_plot)[0]

            fields = plot_editor_fields_from_recreation(current_plot, source)

            self.assertEqual(fields["condition_styles"]["condition-a"], "#ff0000 | : | s")
            self.assertEqual(fields["series"], "{}")
            self.assertEqual(
                preview_plot_editor(current_plot, fields).overrides["series"]["line-1"],
                {"color": "#ff0000", "linestyle": ":", "marker": "s"},
            )

    def test_bare_hex_series_color_is_normalized_for_preview(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            plot = list_editable_plot_recipes(self._create_run(Path(tmpdir)))[0]
            fields = plot_editor_defaults(plot)
            fields["series"] = '{"line-1": {"color": "ffaaff"}}'

            preview = preview_plot_editor(plot, fields)

            self.assertEqual(preview.overrides["series"]["line-1"]["color"], "#ffaaff")

    def test_selected_light_schedule_is_opt_in_and_saved_as_a_visual_override(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            plot = list_editable_plot_recipes(self._create_run(Path(tmpdir)))[0]
            fields = plot_editor_defaults(plot)
            self.assertNotIn("light_schedule", build_plot_editor_overrides(plot, fields))
            fields.update(
                {
                    "light_schedule_enabled": True,
                    "light_schedule_type": "intervals",
                    "light_schedule_unit": "hours",
                    "light_schedule_intervals": "[[1.5, 2.0]]",
                    "light_schedule_position": "bottom",
                    "light_schedule_height": 0.1,
                    "light_schedule_color": "#00ff00",
                    "light_schedule_alpha": 0.6,
                }
            )

            preview = preview_plot_editor(plot, fields)

            self.assertEqual(
                preview.overrides["light_schedule"],
                {
                    "type": "intervals",
                    "unit": "hours",
                    "intervals": [[1.5, 2.0]],
                    "position": "bottom",
                    "height": 0.1,
                    "color": "#00ff00",
                    "alpha": 0.6,
                },
            )
            self.assertTrue(preview.overrides["replace_light_overlay"])

            fields.update(
                {
                    "light_schedule_type": "duty_cycle",
                    "light_schedule_unit": "minutes",
                    "light_schedule_start": 0,
                    "light_schedule_end": 180,
                    "light_schedule_light_duration": 10,
                    "light_schedule_dark_duration": 50,
                }
            )
            duty_preview = preview_plot_editor(plot, fields)
            self.assertEqual(duty_preview.overrides["light_schedule"]["type"], "duty_cycle")
            self.assertEqual(
                duty_preview.overrides["light_schedule"],
                {
                    "type": "duty_cycle",
                    "unit": "minutes",
                    "start": 0,
                    "end": 180,
                    "light_duration": 10,
                    "dark_duration": 50,
                    "position": "bottom",
                    "height": 0.1,
                    "color": "#00ff00",
                    "alpha": 0.6,
                },
            )

    def test_minute_explicit_schedule_is_converted_once_for_rendering(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            plot = list_editable_plot_recipes(self._create_run(Path(tmpdir)))[0]
            fields = plot_editor_defaults(plot)
            fields.update(
                {
                    "light_schedule_enabled": True,
                    "light_schedule_type": "intervals",
                    "light_schedule_unit": "minutes",
                    "light_schedule_intervals": "[[60, 70]]",
                }
            )

            preview = preview_plot_editor(plot, fields)
            rendered = render_plot_recipe(plot.recipe, preview.overrides)
            try:
                axes = rendered.figure.axes[0]
                self.assertEqual(preview.overrides["light_schedule"]["intervals"], [[60, 70]])
                self.assertEqual(len(axes.patches), 1)
                self.assertEqual(
                    (axes.patches[0].get_xy()[:, 0].min(), axes.patches[0].get_xy()[:, 0].max()),
                    (1.0, 7 / 6),
                )
            finally:
                rendered.figure.clear()

    def test_master_config_light_schedule_seeds_editor_without_forcing_override(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            (run / "master_config.yaml").write_text(
                yaml.safe_dump(
                    {
                        "plotting": {"params": {"line_plot": {"light_overlay": {
                            "enabled": True,
                            "position": "bottom",
                            "height": 0.1,
                            "color": "#00ff00",
                            "alpha": 0.6,
                            "schedule": {
                                "type": "intervals", "unit": "minutes",
                                "intervals": [[0, 10], [60, 70]],
                            },
                        }}}}
                    }
                ),
                encoding="utf-8",
            )
            plot = list_editable_plot_recipes(run)[0]

            fields = plot_editor_defaults(plot)

            self.assertFalse(fields["light_schedule_enabled"])
            self.assertEqual(fields["light_schedule_type"], "intervals")
            self.assertEqual(fields["light_schedule_unit"], "minutes")
            self.assertEqual(fields["light_schedule_intervals"], "[[0, 10], [60, 70]]")
            self.assertEqual(fields["light_schedule_position"], "bottom")

    def test_bar_editor_snaps_timepoints_and_saves_rotation(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            run = root / "260819_bar_editor_r1"
            index_folder = run / "results" / "svg" / "lum_graphs"
            index_folder.mkdir(parents=True)
            (run / "master_config.yaml").write_text("plotting: {}\n", encoding="utf-8")
            (run / "results" / "lum_graphs.pdf").write_bytes(b"pdf")
            entries = []
            for page, hours in ((1, 0.0), (2, 4.0)):
                figure, axes = plt.subplots()
                bars = axes.bar([0, 1], [1.0 + hours, 2.0 + hours])
                for bar, condition in zip(bars, ("condition-a", "condition-b")):
                    bar._experiment_condition_id = condition
                axes.set_xticks([0, 1], ["Condition A", "Condition B"], rotation=45)
                axes.set_ylabel("Signal")
                set_plot_recipe_context(
                    figure,
                    {
                        "plot_kind": "condition_bar",
                        "conditions": [
                            {"id": "condition-a", "label": "Condition A"},
                            {"id": "condition-b", "label": "Condition B"},
                        ],
                        "data": {"grouped": {"time": [hours]}},
                        "encoding": {"x": "unique_label", "y": "mean_signal"},
                    },
                )
                recipe = recipe_from_matplotlib(figure, plot_key=f"{page:02d}_signal_{hours:.2f}h")
                entries.append(
                    {
                        "key": recipe["plot_key"],
                        "page": page,
                        "title": f"Signal ({hours:.2f}h Timepoint)",
                        "svg_relative_path": f"svg/lum_graphs/{recipe['plot_key']}.svg",
                        "recipe": recipe,
                    }
                )
            (index_folder / "plot_index.json").write_text(
                json.dumps(
                    {
                        "version": 1,
                        "output_stem": "lum_graphs",
                        "pdf_relative_path": "lum_graphs.pdf",
                        "plots": entries,
                    }
                ),
                encoding="utf-8",
            )

            plots = list_editable_plot_recipes(run)
            timepoints = (
                PlotEditorBarTimepoint(hours=0.0),
                PlotEditorBarTimepoint(hours=4.095),
                PlotEditorBarTimepoint(hours=4.145),
            )
            fields = plot_editor_defaults(plots[0])

            self.assertEqual(nearest_bar_timepoint(timepoints, 4.1), 4.095)
            self.assertEqual(nearest_bar_timepoint(timepoints, 4.14), 4.145)
            self.assertEqual(fields["x_tick_rotation"], 45.0)
            fields["bar_timepoint"] = 4.095
            self.assertEqual(
                build_plot_editor_overrides(plots[0], fields)["bar_timepoint"],
                4.095,
            )
            fields["bar_timepoint"] = 0.0
            fields["x_tick_rotation"] = 25
            self.assertEqual(
                preview_plot_editor(plots[0], fields).overrides["x_tick_rotation"],
                25.0,
            )

    def test_rejects_invalid_series_json_and_stale_preview(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            plot = list_editable_plot_recipes(run)[0]
            fields = plot_editor_defaults(plot)
            fields["series"] = "not json"
            with self.assertRaisesRegex(PlotEditorError, "JSON"):
                build_plot_editor_overrides(plot, fields)

            fields["series"] = "{}"
            preview = preview_plot_editor(plot, fields)
            plot.index_path.write_text(
                plot.index_path.read_text(encoding="utf-8").replace(
                    "Signal over time", "Changed canonical title", 1
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(PlotEditorError, "changed after this preview"):
                save_plot_editor_preview(run, preview)

    def test_stale_edit_can_be_reviewed_and_recreated_only_on_new_baseline(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            original_plot = list_editable_plot_recipes(run)[0]
            original_fields = plot_editor_defaults(original_plot)
            original_fields["title"] = "Reviewed title"
            old_preview = preview_plot_editor(original_plot, original_fields)
            old = save_plot_editor_preview(run, old_preview)
            old_bytes = old.artifact_path.read_bytes()

            config_path = run / "master_config.yaml"
            config_path.write_text(
                yaml.safe_dump(
                    {"plotting": {"params": {"output_stem": "lum_graphs", "ylim": "auto"}}}
                ),
                encoding="utf-8",
            )
            catalog = register_plot_iteration_baseline(run)
            current_plot = list_editable_plot_recipes(run)[0]

            sources = list_plot_editor_recreation_sources(run, current_plot)
            self.assertEqual(len(sources), 1)
            source = sources[0]
            self.assertTrue(source.reusable)
            self.assertEqual(source.iteration, "v1")
            self.assertEqual(source.label, "v1 · Reviewed title · previous baseline 1")
            self.assertEqual(source.baseline_id, old.baseline_id)
            self.assertNotEqual(source.baseline_id, catalog.current_baseline_id)
            self.assertEqual(source.artifact_path.read_bytes(), old_bytes)

            recreated_fields = plot_editor_fields_from_recreation(current_plot, source)
            self.assertEqual(recreated_fields["title"], "Reviewed title")
            recreated = save_plot_editor_preview(
                run,
                preview_plot_editor(current_plot, recreated_fields),
            )
            self.assertEqual(recreated.baseline_id, catalog.current_baseline_id)
            self.assertEqual(recreated.iteration, "v1")
            self.assertEqual(old.artifact_path.read_bytes(), old_bytes)

            config_path.write_text(
                yaml.safe_dump(
                    {"plotting": {"params": {"output_stem": "lum_graphs", "ylim": [0, 10]}}}
                ),
                encoding="utf-8",
            )
            register_plot_iteration_baseline(run)
            sources = list_plot_editor_recreation_sources(run, list_editable_plot_recipes(run)[0])
            self.assertEqual(
                {source.label: source.id for source in sources},
                {
                    "v1 · Reviewed title · previous baseline 1": f"{old.baseline_id}:v1",
                    "v1 · Reviewed title · previous baseline 2": f"{recreated.baseline_id}:v1",
                },
            )

    def test_current_baseline_saved_edit_is_available_to_load(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._create_run(Path(tmpdir))
            plot = list_editable_plot_recipes(run)[0]
            fields = plot_editor_defaults(plot)
            fields["title"] = "Current saved title"
            save_plot_editor_preview(run, preview_plot_editor(plot, fields))

            source = list_plot_editor_recreation_sources(run, plot)[0]

            self.assertEqual(source.iteration, "v1")
            self.assertFalse(source.stale)
            self.assertEqual(source.label, "v1 · Current saved title · current baseline")
            self.assertEqual(
                plot_editor_fields_from_recreation(plot, source)["title"],
                "Current saved title",
            )


if __name__ == "__main__":
    unittest.main()
