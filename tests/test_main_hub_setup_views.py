from __future__ import annotations

import unittest
import ast
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import marimo as mo

from functions.main_hub.views.setup import (
    SetupIdentityState,
    SetupLayoutControls,
    SetupLayoutState,
    SetupReviewControls,
    SetupReviewState,
    SetupStartControls,
    preview_cell_style,
    render_legacy_setup,
    render_integrated_setup,
)


FIELD_NAMES = (
    "condition",
    "reporter",
    "selection",
    "replicate",
    "parameter_1",
    "parameter_1_value",
    "parameter_1_units",
    "parameter_2",
    "parameter_2_value",
    "parameter_2_units",
    "control",
    "reference",
)


def _marker(label: str):
    return mo.md(label)


def _start_controls() -> SetupStartControls:
    return SetupStartControls(
        mode=_marker("MODE"),
        run_date=_marker("RUN-DATE"),
        family=_marker("FAMILY"),
        clone_source=_marker("CLONE-SOURCE"),
        edit_source=_marker("EDIT-SOURCE"),
        plate_format=_marker("PLATE-FORMAT"),
        plate_count=_marker("PLATE-COUNT"),
        default_plate_type=_marker("DEFAULT-PLATE-TYPE"),
        initialize=_marker("INITIALIZE"),
    )


def _layout_controls() -> SetupLayoutControls:
    return SetupLayoutControls(
        condition_plan_editor=_marker("CONDITION-PLAN-EDITOR"),
        condition_plan_downloads=_marker("CONDITION-PLAN-DOWNLOADS"),
        condition_plan_preview=_marker("CONDITION-PLAN-PREVIEW"),
        plate_grid=_marker("PLATE-GRID"),
        plate_selector=_marker("PLATE-SELECTOR"),
        plate_type=_marker("PLATE-TYPE"),
        apply_plate_type=_marker("APPLY-PLATE-TYPE"),
        new_plate_type=_marker("NEW-PLATE-TYPE"),
        add_plate=_marker("ADD-PLATE"),
        remove_plate=_marker("REMOVE-PLATE"),
        well_preset=_marker("WELL-PRESET"),
        check_all=_marker("CHECK-ALL"),
        uncheck_all=_marker("UNCHECK-ALL"),
        field_checks={
            field: _marker(f"CHECK-{field}") for field in FIELD_NAMES
        },
        field_inputs={
            field: _marker(f"INPUT-{field}") for field in FIELD_NAMES
        },
        apply_values=_marker("APPLY-VALUES"),
        clear_values=_marker("CLEAR-VALUES"),
    )


def _review_controls() -> SetupReviewControls:
    return SetupReviewControls(
        edit_config_editor=_marker("CONFIG-EDITOR"),
        preview=_marker("PREVIEW"),
        save_confirm=_marker("SAVE-CONFIRM"),
        overwrite_name=_marker("OVERWRITE-NAME"),
        save=_marker("SAVE"),
    )


def _identity(
    *,
    mode: str = "new",
    draft=None,
    proposal=None,
    proposal_error: str | None = None,
) -> SetupIdentityState:
    return SetupIdentityState(
        mode=mode,
        proposal_error=proposal_error,
        proposal=proposal,
        initialize_error=None,
        initialize_message=None,
        draft=draft,
    )


def _layout(**overrides) -> SetupLayoutState:
    values = {
        "layout_error": None,
        "layout_message": None,
        "resize_error": None,
        "resize_message": None,
        "clipboard_feedback": None,
        "clipboard": None,
        "selected_targets": (),
    }
    values.update(overrides)
    return SetupLayoutState(**values)


def _review(**overrides) -> SetupReviewState:
    values = {
        "edit_config_error": None,
        "edit_config_draft": None,
        "preview_error": None,
        "workbook_preview": None,
        "save_error": None,
        "save_result": None,
    }
    values.update(overrides)
    return SetupReviewState(**values)


class MainHubSetupViewTests(unittest.TestCase):
    def test_saved_condition_plan_is_visible_in_plate_layout(self):
        from functions.main_hub.condition_planning import condition_plan_table_markdown, normalize_condition_plan

        source = Path(__file__).resolve().parents[1] / "main_hub.py"
        module = ast.parse(source.read_text())
        cell = next(node for node in module.body if isinstance(node, ast.FunctionDef) and any(
            isinstance(item, ast.Name) and isinstance(item.ctx, ast.Store) and item.id == "condition_plan_save"
            for item in ast.walk(node)))
        cell.decorator_list = []
        namespace = {}
        exec(compile(ast.Module(body=[cell], type_ignores=[]), str(source), "exec"), namespace)
        factory = namespace["_"]
        rows = [{"Condition": "Induced", "Reporter": "GFP"}]
        setter = Mock()
        button, reference = factory(condition_plan_table_markdown, SimpleNamespace(value=rows),
                                    lambda: [], mo, normalize_condition_plan, setter)
        self.assertNotIn("Induced", reference.text)
        button._on_click(None)
        saved = setter.call_args.args[0]
        self.assertEqual(saved[0]["Condition"], "Induced")
        _, reference = factory(condition_plan_table_markdown, SimpleNamespace(value=rows),
                               lambda: saved, mo, normalize_condition_plan, setter)
        panel = render_integrated_setup(
            _identity(), _start_controls(), _layout(), replace(_layout_controls(), condition_plan_reference=reference),
            _review(), _review_controls(), section=SimpleNamespace(value="Plate layout"))
        self.assertIn("Saved condition plan", panel.text)
        self.assertIn("Induced", panel.text)
        self.assertIn("GFP", panel.text)

    def test_stage_buttons_drive_content_in_sticky_navigation(self):
        from functions.main_hub.views.setup_stage import SetupStageSelector
        selector = mo.ui.anywidget(SetupStageSelector())
        self.assertEqual(selector.value["value"], "Start")
        selector.widget.value = "Configuration"
        panel = render_integrated_setup(
            _identity(), _start_controls(), _layout(), _layout_controls(), _review(), _review_controls(),
            configuration_panel=_marker("YAML-BUILDER"), section=selector,
        )
        self.assertIn("YAML-BUILDER", panel.text)
        self.assertIn("position:sticky", panel.text)
        self.assertIn("max-height:calc(100vh - 2rem)", panel.text)
        self.assertIn("aria-current", SetupStageSelector._esm)

    def test_rename_controls_are_on_start_stage(self):
        panel = render_integrated_setup(
            _identity(), _start_controls(), _layout(), _layout_controls(), _review(), _review_controls(),
            rename_panel=_marker("RENAME-CONTROLS"), section=SimpleNamespace(value="Start"),
        )
        self.assertIn("RENAME-CONTROLS", panel.text)

    def test_setup_stages_show_relevant_controls_and_keep_save_after_configuration(self):
        from types import SimpleNamespace
        panels = {stage: render_integrated_setup(
            _identity(), _start_controls(), _layout(), _layout_controls(), _review(), _review_controls(),
            configuration_panel=_marker("YAML-BUILDER"), section=SimpleNamespace(value=stage)).text
            for stage in ("Start", "Conditions", "Plate layout", "Configuration", "Review & save")}
        self.assertIn("Experimental condition plan", panels["Conditions"])
        self.assertNotIn("Experimental condition plan", panels["Plate layout"])
        self.assertIn("Plate layout", panels["Plate layout"])
        self.assertIn("YAML-BUILDER", panels["Configuration"])
        self.assertNotIn("YAML-BUILDER", panels["Review & save"])
        self.assertIn("Workbook preview", panels["Review & save"])
        self.assertIn("SAVE-CONFIRM", panels["Review & save"])
        self.assertIn(">SAVE<", panels["Review & save"])
        self.assertNotIn(">SAVE<", panels["Start"])

    def test_setup_stage_displays_errors_from_other_stages(self):
        from types import SimpleNamespace
        panel = render_integrated_setup(
            _identity(), _start_controls(), _layout(layout_error="Invalid well"), _layout_controls(),
            _review(preview_error="Preview failed"), _review_controls(),
            section=SimpleNamespace(value="Conditions"))
        self.assertIn("Plate layout: Invalid well", panel.text)
        self.assertIn("Preview failed", panel.text)

    def test_review_checklist_detects_stale_preview_and_invalid_configuration(self):
        from types import SimpleNamespace
        draft = SimpleNamespace(mode="new", fingerprint="current", experiment_name="test", plate_format=96, num_plates=1)
        config = SimpleNamespace(draft=SimpleNamespace(valid=False), draft_error=None, preview_error=None)
        def render(preview, confirmed, cfg):
            return render_integrated_setup(
                _identity(draft=draft), _start_controls(), _layout(), _layout_controls(),
                _review(workbook_preview=preview), _review_controls(),
                section=SimpleNamespace(value="Review & save"), configuration_state=cfg, confirmed=confirmed).text
        sheet = SimpleNamespace(name="Plate 1", rows=({"Row": "A", "1": "sample"},), fills=({"Row": None, "1": "#99ccff"},))
        stale = render(SimpleNamespace(draft_fingerprint="old", sheets=[sheet], workbook_path=Path("/tmp/plate_setup.xlsx")), False, config)
        self.assertIn("○ Current workbook preview", stale)
        self.assertIn("○ Configuration valid", stale)
        self.assertIn("○ Preview reviewed", stale)
        ready = render(SimpleNamespace(draft_fingerprint="current", sheets=[sheet], workbook_path=Path("/tmp/plate_setup.xlsx")), True,
            SimpleNamespace(draft=SimpleNamespace(valid=True), draft_error=None, preview_error=None))
        self.assertIn("✓ Current workbook preview", ready)
        self.assertIn("✓ Configuration valid", ready)
        self.assertIn("✓ Preview reviewed", ready)

    def test_configuration_builder_precedes_final_save(self):
        panel = render_integrated_setup(
            _identity(), _start_controls(), _layout(), _layout_controls(),
            _review(), _review_controls(), configuration_panel=_marker("YAML-BUILDER"),
        )
        self.assertLess(panel.text.index("Workbook preview"), panel.text.index("YAML-BUILDER"))
        self.assertLess(panel.text.index("YAML-BUILDER"), panel.text.index("SAVE-CONFIRM"))
        self.assertLess(panel.text.index("SAVE-CONFIRM"), panel.text.index(">SAVE<"))

    def test_bulk_field_buttons_update_checked_fields(self):
        source = Path(__file__).resolve().parents[1] / "main_hub.py"
        module = ast.parse(source.read_text(encoding="utf-8"))
        cell = next(
            node for node in module.body
            if isinstance(node, ast.FunctionDef)
            and any(
                isinstance(item, ast.Name)
                and item.id == "integrated_uncheck_all_button"
                for item in ast.walk(node)
            )
        )
        cell.decorator_list = []
        namespace = {}
        exec(compile(ast.Module(body=[cell], type_ignores=[]), str(source), "exec"), namespace)
        for draft in (None, object()):
            with self.subTest(draft_available=draft is not None):
                updates = []
                buttons = namespace[cell.name](
                    LAYOUT_FIELDS=FIELD_NAMES,
                    integrated_setup_draft=draft,
                    mo=SimpleNamespace(ui=SimpleNamespace(button=lambda **kwargs: SimpleNamespace(**kwargs))),
                    set_setup_checked_fields=updates.append,
                )
                self.assertEqual(updates, [])
                check_all, uncheck_all = buttons
                self.assertEqual(check_all.label, "Check All")
                self.assertEqual(uncheck_all.label, "Uncheck All")
                self.assertEqual(uncheck_all.disabled, draft is None)
                if draft is not None:
                    check_all.on_click(None)
                    uncheck_all.on_click(None)
                    check_all.on_click(None)
                    self.assertEqual(updates, [FIELD_NAMES, (), FIELD_NAMES])

    def test_legacy_setup_renders_launch_feedback(self):
        panel = render_legacy_setup(
            setup_button=_marker("SETUP-BUTTON"),
            setup_error=None,
            setup_launch=SimpleNamespace(pid=1234),
            setup_name=_marker("SETUP-NAME"),
            setup_plate_format=_marker("PLATE-FORMAT"),
        )

        self.assertIn("Legacy desktop plate-layout designer", panel.text)

    def test_new_setup_without_draft_renders_starting_controls(self):
        panel = render_integrated_setup(
            _identity(proposal_error="Choose a valid family."),
            _start_controls(),
            _layout(),
            _layout_controls(),
            _review(),
            _review_controls(),
        )

        self.assertIn("Integrated experiment setup", panel.text)
        self.assertIn("RUN-DATE", panel.text)
        self.assertIn("PLATE-FORMAT", panel.text)
        self.assertIn("Choose a valid family.", panel.text)
        self.assertIn("create a draft to unlock", panel.text)
        self.assertIn("CONDITION-PLAN-EDITOR", panel.text)
        self.assertIn("Planning only", panel.text)
        self.assertNotIn("OVERWRITE-NAME", panel.text)

    def test_clone_setup_renders_source_and_proposal(self):
        proposal = SimpleNamespace(
            experiment_name="260728_test_r2",
            replicate=2,
            source_path=Path("/tmp/260727_test_r1"),
        )
        panel = render_integrated_setup(
            _identity(mode="clone", proposal=proposal),
            _start_controls(),
            _layout(),
            _layout_controls(),
            _review(),
            _review_controls(),
        )

        self.assertIn("CLONE-SOURCE", panel.text)
        self.assertIn("260728_test_r2", panel.text)
        self.assertIn("260727_test_r1", panel.text)
        self.assertIn("will be copied", panel.text)

    def test_layout_renders_selected_wells_and_clipboard_feedback(self):
        draft = SimpleNamespace(
            experiment_name="260728_test_r1",
            mode="new",
            plate_format=96,
            num_plates=2,
        )
        panel = render_integrated_setup(
            _identity(draft=draft),
            _start_controls(),
            _layout(
                layout_message="Applied values.",
                clipboard_feedback={
                    "message": "Copied 2 wells.",
                    "kind": "success",
                },
                selected_targets=((1, "A1"), (1, "A2")),
            ),
            _layout_controls(),
            _review(),
            _review_controls(),
        )

        self.assertIn("260728_test_r1", panel.text)
        self.assertIn("96-well", panel.text)
        self.assertIn("A1, A2", panel.text)
        self.assertIn("Applied values.", panel.text)
        self.assertIn("Copied 2 wells.", panel.text)
        self.assertIn("CHECK-ALL", panel.text)
        self.assertIn("UNCHECK-ALL", panel.text)
        self.assertIn("grid-template-columns:minmax(0,1fr)", panel.text)
        self.assertIn("clamp(18rem,34vw,24rem)", panel.text)
        self.assertIn("min-width:0", panel.text)

    def test_edit_setup_renders_invalid_config_and_overwrite_control(self):
        draft = SimpleNamespace(
            experiment_name="260728_test_r1",
            mode="edit",
            plate_format=24,
            num_plates=1,
        )
        config = SimpleNamespace(
            valid=False,
            issues=(
                SimpleNamespace(
                    path="plotting.params",
                    message="Missing plotting parameters.",
                ),
            ),
        )
        panel = render_integrated_setup(
            _identity(mode="edit", draft=draft),
            _start_controls(),
            _layout(),
            _layout_controls(),
            _review(edit_config_draft=config),
            _review_controls(),
        )

        self.assertIn("edits the selected run in place", panel.text)
        self.assertIn("EDIT-SOURCE", panel.text)
        self.assertIn("Run configuration", panel.text)
        self.assertIn("Missing plotting parameters.", panel.text)
        self.assertIn("OVERWRITE-NAME", panel.text)

    def test_preview_and_created_run_feedback_are_rendered(self):
        preview = SimpleNamespace(
            workbook_path=Path("/tmp/plate_setup.xlsx"),
            sheets=(
                SimpleNamespace(
                    name="Plate 1",
                    rows=({"Row": "A", "1": "sample"},),
                    fills=({"Row": None, "1": "#99ccff"},),
                ),
            ),
        )
        save_result = SimpleNamespace(
            run_path=Path("/tmp/260728_test_r1"),
            cloned_from=Path("/tmp/260727_test_r1"),
            overwritten=False,
            backup_path=None,
        )
        panel = render_integrated_setup(
            _identity(),
            _start_controls(),
            _layout(),
            _layout_controls(),
            _review(
                workbook_preview=preview,
                save_result=save_result,
            ),
            _review_controls(),
        )

        self.assertIn("Preview generated", panel.text)
        self.assertIn("Plate 1 worksheet preview", panel.text)
        self.assertIn("Created", panel.text)
        self.assertIn("260728_test_r1", panel.text)
        self.assertIn("260727_test_r1", panel.text)

    def test_preview_cell_style_uses_workbook_fill_and_handles_missing_cells(self):
        sheet = SimpleNamespace(
            fills=({"Row": None, "1": "#99ccff"},),
        )

        self.assertEqual(
            preview_cell_style(sheet, 0, "1"),
            {"backgroundColor": "#99ccff", "color": "#111827"},
        )
        self.assertEqual(preview_cell_style(sheet, 0, "Row"), {})
        self.assertEqual(preview_cell_style(sheet, 20, "1"), {})


if __name__ == "__main__":
    unittest.main()
