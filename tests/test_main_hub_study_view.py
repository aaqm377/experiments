from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace

import marimo as mo

from functions.main_hub.views.study import StudyHubControls, StudyHubState, render_study_hub


class StudyHubViewTests(unittest.TestCase):
    @staticmethod
    def _controls() -> StudyHubControls:
        return StudyHubControls(
            dossier_selector=mo.md("DOSSIER-SELECTOR"),
            open_dossier=mo.md("OPEN-DOSSIER"),
            open_run=mo.md("OPEN-RUN"),
            reload=mo.md("RELOAD"),
            run_selector=mo.md("RUN-SELECTOR"),
            feedback=mo.md("FEEDBACK"),
        )

    def test_renders_selected_dossier_and_handoff_controls(self):
        dossier = SimpleNamespace(
            family_id="mag-test",
            run_ids=("260721_mag_test_r2",),
            conclusion_count=2,
            observation_count=1,
            has_curated_interpretation=True,
            body="# Mag Test — Family synthesis\n\n## Run progression",
            table_row={"Family": "mag-test"},
            path=Path("/tmp/mag-test.md"),
        )
        panel = render_study_hub(
            StudyHubState(error=None, dossiers=(dossier,), selected=dossier),
            self._controls(),
        )

        self.assertIn("mag-test", panel.text)
        self.assertIn("Recorded", panel.text)
        self.assertIn("OPEN-DOSSIER", panel.text)
        self.assertIn("OPEN-RUN", panel.text)
        self.assertIn("FEEDBACK", panel.text)
        self.assertIn("Read selected source ledger", panel.text)

    def test_error_keeps_reload_available(self):
        panel = render_study_hub(
            StudyHubState(error="Dossier is malformed.", dossiers=(), selected=None),
            self._controls(),
        )

        self.assertIn("Dossier is malformed.", panel.text)
        self.assertIn("RELOAD", panel.text)


if __name__ == "__main__":
    unittest.main()
