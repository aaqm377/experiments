from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import yaml

from functions.experiment_records.hypothesis_reviews import (
    plan_hypothesis_review,
    plan_hypothesis_reviews,
    render_review_index,
    write_hypothesis_reviews,
)
from functions.experiment_records.migrate_obsidian import MigrationError


class ExperimentRecordHypothesisReviewTests(unittest.TestCase):
    def _record(
        self,
        root: Path,
        *,
        run_id: str = "250701_aqm_optowell_trial_r1",
    ) -> tuple[Path, Path]:
        experiment_root = root / "experiment_data"
        run = experiment_root / run_id
        (run / "evidence").mkdir(parents=True)
        metadata = {
            "schema_version": 1,
            "type": "experiment",
            "experiment_id": "250701-aqm-optowell-trial-r1",
            "title": "OptoWell Trial — Replicate 1",
            "project": "AQM",
            "family_id": "aqm-optowell-trial",
            "experiment_date": "2025-07-01",
            "replicate": 1,
            "note_role": "canonical",
            "local_run": run_id,
            "canonical_run": run_id,
            "run_ids": [run_id],
            "plate_setup": {
                "source": "plate_setup.xlsx",
                "source_sha256": "0" * 64,
            },
            "evidence_manifest": "evidence/manifest.yaml",
            "review_status": "needs-review",
            "tags": ["experiment"],
        }
        note = run / f"{run_id}.md"
        note.write_text(
            "---\n"
            + yaml.safe_dump(metadata, sort_keys=False)
            + "---\n\n"
            + "# OptoWell Trial\n\n"
            + "## Goal\n\nReplicate the reference response.\n\n"
            + "## Rationale\n\nLearn the OptoWell workflow.\n\n"
            + "## Results\n\nA result that must not inform H01.\n\n"
            + "## Conclusions\n\nA conclusion that must not inform H01.\n",
            encoding="utf-8",
        )
        return note, experiment_root

    def test_review_uses_goal_and_rationale_without_result_hindsight(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            note, experiment_root = self._record(Path(tmpdir))

            plan = plan_hypothesis_review(
                note,
                experiment_root=experiment_root,
            )

            self.assertIn("Replicate the reference response.", plan.review_text)
            self.assertIn("Learn the OptoWell workflow.", plan.review_text)
            self.assertNotIn("A result that must not inform H01", plan.review_text)
            self.assertNotIn("A conclusion that must not inform H01", plan.review_text)
            self.assertIn("### H01 —", plan.review_text)
            self.assertIn("- **Proposed statement:**", plan.review_text)
            self.assertIn("- **Weakening result:**", plan.review_text)
            self.assertIn("- **Disposition:** `pending`", plan.review_text)
            self.assertFalse(plan.review_complete)

    def test_approved_decision_survives_forced_regeneration(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            note, experiment_root = self._record(root)
            first = plan_hypothesis_review(
                note,
                experiment_root=experiment_root,
            )
            index = root / "hypothesis-review-index.md"
            write_hypothesis_reviews([first], index_path=index)
            edited = first.review_path.read_text(encoding="utf-8").replace(
                "- **Disposition:** `pending`",
                "- **Disposition:** `accept-revised`",
            ).replace(
                "- **Final statement:** " + first.draft.statement,
                "- **Final statement:** Reviewer-authored statement.",
            )
            first.review_path.write_text(edited, encoding="utf-8")

            regenerated = plan_hypothesis_review(
                note,
                experiment_root=experiment_root,
            )

            self.assertIn("`accept-revised`", regenerated.review_text)
            self.assertIn("Reviewer-authored statement.", regenerated.review_text)
            self.assertTrue(regenerated.review_complete)

    def test_batch_rejects_an_unregistered_canonical_run(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            note, experiment_root = self._record(
                Path(tmpdir),
                run_id="260999_unregistered_r1",
            )

            with self.assertRaisesRegex(MigrationError, "Missing H01 drafts"):
                plan_hypothesis_reviews(
                    [note],
                    experiment_root=experiment_root,
                )

    def test_index_links_review_and_reports_approval_totals(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            note, experiment_root = self._record(root)
            plan = plan_hypothesis_review(
                note,
                experiment_root=experiment_root,
            )

            index = render_review_index(
                [plan],
                index_path=root / "docs" / "hypothesis-review-index.md",
            )

            self.assertIn("Canonical records: 1", index)
            self.assertIn("Approved H01 proposals: 0", index)
            self.assertIn("250701_aqm_optowell_trial_r1", index)
            self.assertIn("hypothesis-review.md", index)


if __name__ == "__main__":
    unittest.main()
