from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace

import marimo as mo

from functions.main_hub.views.config import (
    ConfigBuilderControls,
    ConfigBuilderState,
    build_config_selection_widgets,
    render_config_builder,
)


def _marker(label: str):
    return mo.md(label)


def _controls() -> ConfigBuilderControls:
    return ConfigBuilderControls(
        analysis_selector=_marker("ANALYSIS"),
        import_selector=_marker("IMPORT"),
        plotting_selector=_marker("PLOTTING"),
        preview_editor=_marker("EDITOR"),
        transform_selector=_marker("TRANSFORM"),
        write_button=_marker("WRITE"),
        write_confirm=_marker("CONFIRM"),
    )


def _state(**overrides) -> ConfigBuilderState:
    values = {
        "draft": None,
        "draft_error": None,
        "preview_error": None,
        "selected_rows": (),
        "write_error": None,
        "write_result": None,
    }
    values.update(overrides)
    return ConfigBuilderState(**values)


class MainHubConfigViewTests(unittest.TestCase):
    def test_pending_setup_uses_final_setup_save_not_standalone_write(self):
        panel = render_config_builder(_state(pending_setup=True), _controls())
        self.assertIn("Save Experiment Setup below", panel.text)
        self.assertNotIn(">WRITE<", panel.text)
        self.assertNotIn(">CONFIRM<", panel.text)

    def test_config_selection_widgets_prefer_canonical_modules(self):
        modules = (
            SimpleNamespace(
                step="data_import",
                file="importer",
                module_type="extract_2_wavelengths_timeseries_data",
                key="data_import:importer:extract_2_wavelengths_timeseries_data",
            ),
            SimpleNamespace(
                step="df_transform",
                file="transform",
                module_type="df_transform_data",
                key="df_transform:transform:df_transform_data",
            ),
            SimpleNamespace(
                step="data_analysis",
                file="analysis",
                module_type="fit",
                key="data_analysis:analysis:fit",
            ),
            SimpleNamespace(
                step="plotting",
                file="lum_graph",
                module_type="plot_lum_graph",
                key="plotting:lum_graph:plot_lum_graph",
            ),
        )

        widgets = build_config_selection_widgets(modules)

        self.assertIn("extract_2_wavelengths", widgets.import_selector.value)
        self.assertIn("df_transform_data", widgets.transform_selector.value)
        self.assertEqual(widgets.analysis_selector.value, [])
        self.assertIn("plot_lum_graph", widgets.plotting_selector.value)

    def test_missing_draft_renders_controls_and_waiting_notice(self):
        panel = render_config_builder(_state(), _controls())

        self.assertIn("Build", panel.text)
        self.assertIn("master_config.yaml", panel.text)
        self.assertIn("IMPORT", panel.text)
        self.assertIn("TRANSFORM", panel.text)
        self.assertIn("Select an experiment", panel.text)
        self.assertNotIn("Selected configuration modules", panel.text)

    def test_preview_error_takes_priority_over_draft_error(self):
        panel = render_config_builder(
            _state(
                preview_error="Preview failed.",
                draft_error="Draft failed.",
            ),
            _controls(),
        )

        self.assertIn("Preview failed.", panel.text)
        self.assertNotIn("Draft failed.", panel.text)

    def test_invalid_draft_renders_issues_and_selected_modules(self):
        draft = SimpleNamespace(
            valid=False,
            issues=(
                SimpleNamespace(
                    severity="error",
                    path="plotting.params",
                    message="Missing plotting parameters.",
                ),
            ),
        )
        panel = render_config_builder(
            _state(
                draft=draft,
                selected_rows=(
                    {
                        "Stage": "plotting",
                        "Python file": "lum_graph.py",
                    },
                ),
            ),
            _controls(),
        )

        self.assertIn("Resolve the configuration errors", panel.text)
        self.assertIn("Missing plotting parameters.", panel.text)
        self.assertIn("Selected configuration modules", panel.text)
        self.assertIn("lum_graph.py", panel.text)

    def test_valid_draft_and_changed_write_render_success(self):
        write_result = SimpleNamespace(
            changed=True,
            config_path=Path("/tmp/master_config.yaml"),
            backup_path=Path("/tmp/master_config.previous.yaml"),
        )
        panel = render_config_builder(
            _state(
                draft=SimpleNamespace(valid=True, issues=()),
                write_result=write_result,
            ),
            _controls(),
        )

        self.assertIn("satisfies the current master_main.py", panel.text)
        self.assertIn("Wrote", panel.text)
        self.assertIn("master_config.yaml", panel.text)
        self.assertIn("master_config.previous.yaml", panel.text)

    def test_unchanged_write_and_write_error_are_distinct(self):
        unchanged = render_config_builder(
            _state(
                draft=SimpleNamespace(valid=True, issues=()),
                write_result=SimpleNamespace(changed=False),
            ),
            _controls(),
        )
        failed = render_config_builder(
            _state(write_error="Write failed."),
            _controls(),
        )

        self.assertIn("already matches", unchanged.text)
        self.assertIn("Write failed.", failed.text)


if __name__ == "__main__":
    unittest.main()
