from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from functions.experiment_records.family_synthesis import (
    CURATED_END_MARKER,
    CURATED_START_MARKER,
    plan_family_syntheses,
    render_family_synthesis_index,
    write_family_syntheses,
)


class ExperimentRecordFamilySynthesisTests(unittest.TestCase):
    def _record(self, root: Path, run_id: str, date: str, *, conclusion: bool) -> Path:
        run = root / "experiment_data" / run_id
        (run / "evidence").mkdir(parents=True)
        (run / "evidence" / "F01.svg").write_text("<svg/>", encoding="utf-8")
        conclusion_text = (
            "\n## Conclusions\n\n"
            "### C01 — Supported response\n\n"
            "- **Claim:** The response increased.\n"
            "- **Evidence:** F01\n"
            "- **Confidence:** moderate\n"
            "- **Status:** accepted\n"
            if conclusion
            else "\n## Conclusions\n\n_Not recorded._\n"
        )
        note = run / f"{run_id}.md"
        note.write_text(
            "---\n"
            "schema_version: 1\n"
            "type: experiment\n"
            f"experiment_id: {run_id}\n"
            "title: Family test run\n"
            "project: AQM\n"
            "family_id: family-test\n"
            f"experiment_date: '{date}'\n"
            "replicate: 1\n"
            "note_role: canonical\n"
            f"local_run: {run_id}\n"
            f"canonical_run: {run_id}\n"
            f"run_ids: [{run_id}]\n"
            "plate_setup: {source: plate_setup.xlsx, source_sha256: '0000000000000000000000000000000000000000000000000000000000000000'}\n"
            "evidence_manifest: evidence/manifest.yaml\n"
            "review_status: needs-review\n"
            "tags: [experiment]\n"
            "---\n\n"
            "# Family test run\n\n"
            "## Hypothesis\n\n"
            "### H01 — Tested response\n\n"
            "- **Statement:** The response will increase.\n"
            "- **Prediction:** Induced wells will be higher.\n"
            "- **Weakening result:** Wells remain equal.\n"
            "- **Status:** approved\n\n"
            "## Goal\n\nMeasure the response.\n\n"
            "## Rationale\n\nCompare the new setup.\n"
            + conclusion_text
            + "\n## Limitations\n\n_Not recorded._\n",
            encoding="utf-8",
        )
        return note

    def test_renders_source_linked_dossier_and_index(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            first = self._record(root, "260101_family_test_r1", "2026-01-01", conclusion=True)
            second = self._record(root, "260102_family_test_r2", "2026-01-02", conclusion=False)
            output = root / "docs" / "experiments" / "families"
            plans = plan_family_syntheses([second, first], output_directory=output)

            self.assertEqual(len(plans), 1)
            dossier = plans[0].text
            self.assertIn("# Family Test — Family synthesis", dossier)
            self.assertLess(dossier.index("260101_family_test_r1"), dossier.index("260102_family_test_r2"))
            self.assertIn("[F01]", dossier)
            self.assertIn(CURATED_START_MARKER, dossier)
            index = render_family_synthesis_index(plans, index_path=output.parent / "index.md")
            self.assertIn("Families: 1", index)

    def test_preserves_curated_interpretation_across_regeneration(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            note = self._record(root, "260101_family_test_r1", "2026-01-01", conclusion=True)
            output = root / "docs" / "experiments" / "families"
            index = output.parent / "index.md"
            plans = plan_family_syntheses([note], output_directory=output)
            write_family_syntheses(plans, index_path=index)
            dossier = plans[0].path
            dossier.write_text(
                dossier.read_text(encoding="utf-8").replace(
                    "_Add a family-level interpretation here. Cite the supporting run, "
                    "structured entry, and FNN figure; distinguish evidence from inference._",
                    "This is curator-authored and must survive regeneration.",
                ),
                encoding="utf-8",
            )

            regenerated = plan_family_syntheses([note], output_directory=output)
            self.assertIn("This is curator-authored", regenerated[0].text)
            self.assertIn(CURATED_END_MARKER, regenerated[0].text)


if __name__ == "__main__":
    unittest.main()
