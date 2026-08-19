from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace

import marimo as mo

from functions.main_hub.views.study_editor import (
    StudyEditorControls,
    StudyEditorState,
    render_study_editor,
)


def _controls() -> StudyEditorControls:
    return StudyEditorControls(
        create=mo.md("CREATE"),
        create_confirm=mo.md("CREATE-CONFIRM"),
        editor=mo.md("EDITOR"),
        refresh_source=mo.md("REFRESH-SOURCE"),
        reload=mo.md("RELOAD"),
        save=mo.md("SAVE"),
        save_confirm=mo.md("SAVE-CONFIRM"),
        section=mo.md("SECTION"),
    )


class StudyEditorViewTests(unittest.TestCase):
    def test_renders_create_workflow(self):
        panel = render_study_editor(
            StudyEditorState(
                error=None,
                study=None,
                create_plan=SimpleNamespace(text="# Alpha — Family study"),
                update_plan=None,
                save_error=None,
                save_message=None,
            ),
            _controls(),
        )
        self.assertIn("CREATE", panel.text)
        self.assertIn("Preview initial family study", panel.text)

    def test_renders_stale_source_and_edit_controls(self):
        study = SimpleNamespace(
            path=Path("/tmp/alpha.md"),
            source=SimpleNamespace(
                family_id="alpha",
                dossier_path=Path("/tmp/alpha-dossier.md"),
            ),
            source_is_current=False,
        )
        panel = render_study_editor(
            StudyEditorState(
                error=None,
                study=study,
                create_plan=None,
                update_plan=SimpleNamespace(changed=True, diff_text="study diff"),
                save_error=None,
                save_message="Saved.",
            ),
            _controls(),
        )
        self.assertIn("REFRESH-SOURCE", panel.text)
        self.assertIn("study diff", panel.text)
        self.assertIn("Saved.", panel.text)


if __name__ == "__main__":
    unittest.main()
