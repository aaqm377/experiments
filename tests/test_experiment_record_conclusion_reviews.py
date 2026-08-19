from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.experiment_records.conclusion_reviews import (
    clean_results_narrative,
    plan_conclusion_promotions,
    plan_conclusion_review,
    render_review_index,
    write_conclusion_promotions,
    write_conclusion_reviews,
)
from functions.experiment_records.research_records import extract_record_entities


class ExperimentRecordConclusionReviewTests(unittest.TestCase):
    def _record(
        self,
        root: Path,
        *,
        results: str,
    ) -> tuple[Path, Path]:
        run_id = "260715_claim_test_r1"
        run = root / "experiment_data" / run_id
        evidence = run / "evidence"
        evidence.mkdir(parents=True)
        for figure_id in ("F01", "F02"):
            (evidence / f"{figure_id}.svg").write_text(
                '<svg xmlns="http://www.w3.org/2000/svg"/>',
                encoding="utf-8",
            )
        manifest = {
            "schema_version": 1,
            "experiment_id": "260715-claim-test-r1",
            "figures": [
                {
                    "id": "F01",
                    "caption": "Luminescence per Condition",
                    "snapshot": "F01.svg",
                    "source": {
                        "run_id": run_id,
                        "path": "../results/svg/luminescence.svg",
                        "sha256": "0" * 64,
                        "plot_id": "luminescence_per_condition",
                    },
                    "sha256": "0" * 64,
                    "supports": [],
                },
                {
                    "id": "F02",
                    "caption": "OD600 per Condition",
                    "snapshot": "F02.svg",
                    "source": {
                        "run_id": run_id,
                        "path": "../results/svg/od600.svg",
                        "sha256": "0" * 64,
                        "plot_id": "od600_per_condition",
                    },
                    "sha256": "0" * 64,
                    "supports": [],
                },
            ],
        }
        (evidence / "manifest.yaml").write_text(
            yaml.safe_dump(manifest, sort_keys=False),
            encoding="utf-8",
        )
        metadata = {
            "schema_version": 1,
            "type": "experiment",
            "experiment_id": "260715-claim-test-r1",
            "title": "Claim test",
            "project": "AQM",
            "family_id": "claim-test",
            "experiment_date": "2026-07-15",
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
            + "# Claim test\n\n"
            + "## Results\n\n"
            + results
            + "\n\n### Legacy evidence inventory\n\n- `legacy.png`\n\n"
            + "## Conclusions\n\n"
            + "_The migrated source analysis has not yet been separated into structured claims; see Results._\n\n"
            + "## Limitations\n\n_Not recorded._\n\n"
            + "## Ideas\n\n_Not recorded._\n\n"
            + "## Next experiments\n\n_Not recorded._\n",
            encoding="utf-8",
        )
        return note, root / "experiment_data"

    def test_cleaning_removes_plot_labels_and_layout_dump(self):
        body = (
            "## Results\n\n"
            "260715 - Luminescence per Co ndition "
            "Signal increased. This could reflect feedback. "
            "260715 test - Layout1 A B C D\n\n"
            "## Conclusions\n"
        )

        cleaned = clean_results_narrative(body)

        self.assertEqual(
            cleaned,
            "Signal increased. This could reflect feedback",
        )

    def test_plan_labels_evidence_inference_and_action(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            note, experiment_root = self._record(
                Path(tmpdir),
                results=(
                    "260715 - Luminescence per Condition "
                    "Luminescence increased. "
                    "This could reflect positive feedback. "
                    "The next experiment will test the mechanism."
                ),
            )

            plan = plan_conclusion_review(
                note,
                experiment_root=experiment_root,
            )

            self.assertEqual(
                [statement.evidence_class for statement in plan.statements],
                ["E", "I", "U"],
            )
            self.assertEqual(plan.statements[0].suggested_figures, ("F01",))
            self.assertEqual(plan.statements[2].suggested_figures, ())
            self.assertIn("`[I]` interpretation", plan.review_text)

    def test_existing_decision_block_survives_regeneration(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            note, experiment_root = self._record(
                root,
                results="Signal increased.",
            )
            first = plan_conclusion_review(
                note,
                experiment_root=experiment_root,
            )
            index = root / "review-index.md"
            write_conclusion_reviews([first], index_path=index)
            edited = first.review_path.read_text().replace(
                "- **Disposition:** `pending`",
                "- **Disposition:** `promote`",
            )
            first.review_path.write_text(edited, encoding="utf-8")

            regenerated = plan_conclusion_review(
                note,
                experiment_root=experiment_root,
            )

            self.assertIn(
                "- **Disposition:** `promote`",
                regenerated.review_text,
            )
            self.assertTrue(regenerated.review_complete)

    def test_manual_statements_survive_empty_results_regeneration(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            note, experiment_root = self._record(root, results="")
            first = plan_conclusion_review(note, experiment_root=experiment_root)
            index = root / "review-index.md"
            write_conclusion_reviews([first], index_path=index)
            edited = first.review_path.read_text(encoding="utf-8").replace(
                "_No narrative interpretation was recorded in Results._",
                "A scientist-authored observation.",
            ).replace(
                "_No claim draft was generated because the source contains "
                "figures without narrative interpretation._",
                "### S01 — `[E]` candidate conclusion\n\n"
                "> Signal increased.\n\n"
                "<!-- conclusion-review:S01:start -->\n"
                "- **Disposition:** `promote`\n"
                "- **Final claim:** Signal increased.\n"
                "- **Evidence figures:** `F01`\n"
                "- **Reviewer notes:** Reviewed.\n"
                "<!-- conclusion-review:S01:end -->",
            )
            first.review_path.write_text(edited, encoding="utf-8")

            regenerated = plan_conclusion_review(
                note,
                experiment_root=experiment_root,
            )

            self.assertEqual(len(regenerated.statements), 1)
            self.assertEqual(regenerated.evidence_count, 1)
            self.assertIn("A scientist-authored observation.", regenerated.review_text)
            self.assertIn("- **Disposition:** `promote`", regenerated.review_text)
            self.assertTrue(regenerated.review_complete)

    def test_empty_narrative_is_explicit_in_review_and_index(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            note, experiment_root = self._record(root, results="")
            plan = plan_conclusion_review(
                note,
                experiment_root=experiment_root,
            )

            self.assertEqual(plan.statements, ())
            self.assertIn("without narrative interpretation", plan.review_text)
            index = render_review_index(
                [plan],
                index_path=root / "index.md",
            )
            self.assertIn("| 0 | 0 | 0 | 0 |", index)
            self.assertIn("| Done? |", index)

    def test_reviewed_decisions_promote_to_canonical_entries_and_supports(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            note, experiment_root = self._record(root, results="Signal increased.")
            review = plan_conclusion_review(note, experiment_root=experiment_root)
            write_conclusion_reviews([review], index_path=root / "index.md")
            edited = review.review_path.read_text(encoding="utf-8").replace(
                "- **Disposition:** `pending`",
                "- **Disposition:** `promote`",
            ).replace(
                "- **Final claim:** _Edit only if promoting to a conclusion._",
                "- **Final claim:** Signal increased after induction.",
            ).replace(
                "- **Evidence figures:** `—`",
                "- **Evidence figures:** `F01`",
            )
            review.review_path.write_text(edited, encoding="utf-8")

            refreshed = plan_conclusion_review(note, experiment_root=experiment_root)
            promotions = plan_conclusion_promotions([refreshed])
            self.assertEqual(promotions[0].conclusion_count, 1)
            write_conclusion_promotions(promotions)

            entities = extract_record_entities(note.read_text(encoding="utf-8"), path=note)
            conclusion = next(entity for entity in entities if entity.id == "C01")
            self.assertEqual(conclusion.fields["Claim"], "Signal increased after induction.")
            self.assertEqual(conclusion.fields["Source review"], "conclusion-review:S01")
            manifest = yaml.safe_load((note.parent / "evidence" / "manifest.yaml").read_text())
            self.assertEqual(manifest["figures"][0]["supports"], ["C01"])

    def test_limitation_promotion_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            note, experiment_root = self._record(root, results="Signal increased.")
            review = plan_conclusion_review(note, experiment_root=experiment_root)
            write_conclusion_reviews([review], index_path=root / "index.md")
            edited = review.review_path.read_text(encoding="utf-8").replace(
                "- **Disposition:** `pending`",
                "- **Disposition:** `limitation`",
            ).replace(
                "- **Reviewer notes:** _Add notes here._",
                "- **Reviewer notes:** Measurement saturation may affect the result.",
            )
            review.review_path.write_text(edited, encoding="utf-8")

            refreshed = plan_conclusion_review(note, experiment_root=experiment_root)
            write_conclusion_promotions(plan_conclusion_promotions([refreshed]))
            refreshed_again = plan_conclusion_review(note, experiment_root=experiment_root)
            write_conclusion_promotions(plan_conclusion_promotions([refreshed_again]))

            text = note.read_text(encoding="utf-8")
            self.assertEqual(text.count("conclusion-review:S01"), 1)
            self.assertIn("### L01 — Reviewed Stage 8 limitation S01", text)


if __name__ == "__main__":
    unittest.main()
