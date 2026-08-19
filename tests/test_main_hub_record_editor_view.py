from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace

import marimo as mo

from functions.experiment_records.validation import ValidationIssue
from functions.main_hub.views.record_editor import (
    RecordEditorControls,
    RecordEditorState,
    render_record_editor,
)


def _marker(label: str):
    return mo.md(label)


class RecordEditorViewTests(unittest.TestCase):
    def _controls(self) -> RecordEditorControls:
        return RecordEditorControls(
            conclusion_evidence=_marker("CONCLUSION-EVIDENCE"),
            evidence_add=_marker("CURATE"),
            evidence_caption=_marker("CAPTION"),
            evidence_source=_marker("SVG-SOURCE"),
            entry_add=_marker("ADD"),
            entry_form=_marker("ENTRY-FORM"),
            entry_remove=_marker("REMOVE"),
            entry_section=_marker("ENTRY-SECTION"),
            entry_selector=_marker("ENTRY-SELECTOR"),
            narrative_editor=_marker("NARRATIVE-EDITOR"),
            narrative_section=_marker("NARRATIVE-SECTION"),
            reload=_marker("RELOAD"),
            save=_marker("SAVE"),
            save_confirm=_marker("CONFIRM"),
        )

    def test_load_error_keeps_reload_control_visible(self):
        panel = render_record_editor(
            RecordEditorState(
                error="Record is unavailable.",
                evidence_error=None,
                evidence_message=None,
                plan_error=None,
                record=None,
                plan=None,
                save_error=None,
                save_message=None,
            ),
            self._controls(),
        )

        self.assertIn("Record is unavailable.", panel.text)
        self.assertIn("RELOAD", panel.text)

    def test_record_view_shows_evidence_diff_and_blocking_issue(self):
        issue = ValidationIssue("note", "missing-conclusion", "Conclusion C01 is missing.")
        record = SimpleNamespace(
            metadata={
                "title": "Mag test",
                "family_id": "mag-test",
                "review_status": "needs-review",
            },
            requested_note_path=Path("260804_mag_test_r3.md"),
            canonical_note_path=Path("/tmp/260804_mag_test_r3.md"),
            canonical_run="260804_mag_test_r3",
            is_mirror=False,
            validation_issues=(),
            figures=(
                SimpleNamespace(
                    id="F01",
                    caption="OD600 per condition",
                    supports=("C01",),
                    snapshot_path=Path("/tmp/F01.svg"),
                ),
            ),
        )
        plan = SimpleNamespace(
            changed=True,
            diff_text="- old\n+ new\n",
            blocking_issues=(issue,),
            validation_issues=(issue,),
        )

        panel = render_record_editor(
            RecordEditorState(
                error=None,
                evidence_error=None,
                evidence_message="Created F02.",
                plan_error=None,
                record=record,
                plan=plan,
                save_error=None,
                save_message=None,
            ),
            self._controls(),
        )

        self.assertIn("Mag test", panel.text)
        self.assertIn("F01", panel.text)
        self.assertIn("Conclusion C01 is missing.", panel.text)
        self.assertIn("Review proposed Markdown diff", panel.text)
        self.assertIn("ENTRY-FORM", panel.text)
        self.assertIn("CONCLUSION-EVIDENCE", panel.text)
        self.assertIn("Created F02.", panel.text)


if __name__ == "__main__":
    unittest.main()
