from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from functions.experiment_records.study_records import (
    StudyRecordConflictError,
    StudyUpdate,
    load_family_study,
    plan_study_create,
    plan_study_update,
    source_from_dossier,
    write_study_create,
    write_study_update,
)


class FamilyStudyRecordTests(unittest.TestCase):
    def _source(self, root: Path, text: str = "# Source\n"):
        dossier = root / "families" / "alpha.md"
        dossier.parent.mkdir(exist_ok=True)
        dossier.write_text(text, encoding="utf-8")
        return source_from_dossier(
            family_id="alpha",
            title="Alpha family",
            dossier_path=dossier,
            run_ids=("260101_alpha_r1",),
        )

    def test_creates_edits_and_refreshes_only_source_context(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = self._source(root)
            created = plan_study_create(source, directory=root / "studies")
            self.assertIn("### SC01", created.text)
            write_study_create(created)
            study = load_family_study(source, directory=root / "studies")
            self.assertIsNotNone(study)

            plan = plan_study_update(
                study,
                StudyUpdate(text_by_section={"Study question": "Does alpha respond?"}),
            )
            self.assertIn("Does alpha respond?", plan.diff_text)
            write_study_update(plan)

            changed_source = self._source(root, "# Source\n\nChanged\n")
            stale = load_family_study(changed_source, directory=root / "studies")
            self.assertFalse(stale.source_is_current)
            refreshed = plan_study_update(stale, StudyUpdate(refresh_source=True))
            self.assertIn("source_dossier_sha256", refreshed.diff_text)
            self.assertIn("Does alpha respond?", refreshed.text)
            write_study_update(refreshed)
            self.assertTrue(
                load_family_study(changed_source, directory=root / "studies").source_is_current
            )

    def test_refuses_to_overwrite_external_edit(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = self._source(root)
            created = plan_study_create(source, directory=root / "studies")
            write_study_create(created)
            study = load_family_study(source, directory=root / "studies")
            plan = plan_study_update(
                study,
                StudyUpdate(text_by_section={"Notes": "Hub edit."}),
            )
            study.path.write_text(study.text + "\nExternal edit.\n", encoding="utf-8")
            with self.assertRaises(StudyRecordConflictError):
                write_study_update(plan)


if __name__ == "__main__":
    unittest.main()
