from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.experiment_records.research_records import (
    CURATED_END_MARKER,
    CURATED_START_MARKER,
    ENTITY_TEMPLATES,
    RESEARCH_SECTION_ORDER,
    ResearchRecordError,
    default_section_content,
    ensure_research_record,
    extend_record_text,
    extract_record_entities,
    plan_research_record,
)
from functions.experiment_records.validation import validate_experiment_note


class ExperimentResearchRecordTests(unittest.TestCase):
    def _run(self, root: Path, name: str = "260729_record_test_r1") -> Path:
        run = root / name
        run.mkdir(parents=True)
        (run / "plate_setup.xlsx").write_bytes(b"plate workbook")
        return run

    def test_new_record_is_valid_and_has_editable_research_sections(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._run(Path(tmpdir))

            plan = plan_research_record(run)

            self.assertEqual(plan.action, "create")
            self.assertFalse(plan.note_path.exists())
            self.assertEqual(plan.added_sections, RESEARCH_SECTION_ORDER)
            for section in RESEARCH_SECTION_ORDER:
                self.assertIn(f"## {section}", plan.note_text)
            for section, (entity_id, _, fields) in ENTITY_TEMPLATES.items():
                section_text = default_section_content(section)
                self.assertIn(f"### {entity_id} —", section_text)
                for field in (*fields, "Status"):
                    self.assertIn(f"- **{field}:**", section_text)
                self.assertIn("- **Status:** template", section_text)
            results = default_section_content("Results")
            self.assertIn("### Curated evidence", results)
            self.assertIn(CURATED_START_MARKER, results)
            self.assertIn(CURATED_END_MARKER, results)
            self.assertNotIn("### F01", results)
            self.assertEqual(extract_record_entities(plan.note_text), ())
            self.assertIn("- Record format version: 3", plan.note_text)

            written = ensure_research_record(run)
            self.assertEqual(written.action, "create")
            self.assertTrue((run / f"{run.name}.md").is_file())
            self.assertTrue((run / "evidence" / "manifest.yaml").is_file())
            self.assertEqual(
                validate_experiment_note(run / f"{run.name}.md"),
                (),
            )

    def test_extension_is_additive_and_idempotent(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._run(Path(tmpdir))
            created = ensure_research_record(run)
            authored = created.note_path.read_text(encoding="utf-8").replace(
                "## Goal\n\n_Not recorded._",
                "## Goal\n\nThis user-authored sentence must survive.",
                1,
            )
            for section in (
                "Study intent",
                "Alternative hypotheses",
                "Sources",
                "Success criteria",
                "Knowledge gaps",
                "Decisions",
                "Ideas",
            ):
                start = authored.index(f"## {section}")
                next_section = authored.find("\n## ", start + 3)
                authored = authored[:start] + (
                    authored[next_section + 1 :]
                    if next_section >= 0
                    else ""
                )

            updated, added = extend_record_text(authored, path=created.note_path)

            self.assertEqual(len(added), 7)
            self.assertIn("This user-authored sentence must survive.", updated)
            second, second_added = extend_record_text(
                updated,
                path=created.note_path,
            )
            self.assertEqual(second, updated)
            self.assertEqual(second_added, ())

    def test_structured_entries_are_machine_readable(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._run(Path(tmpdir))
            plan = plan_research_record(run)
            text = plan.note_text.replace(
                default_section_content("Conclusions"),
                "\n".join(
                    [
                        "### C01 — Signal increased",
                        "",
                        "- **Claim:** Signal increased relative to control.",
                        "- **Evidence:** F01, O01",
                        "- **Confidence:** moderate",
                        "- **Status:** draft",
                    ]
                ),
            )

            entities = extract_record_entities(text)

            self.assertEqual(len(entities), 1)
            self.assertEqual(entities[0].id, "C01")
            self.assertEqual(entities[0].section, "Conclusions")
            self.assertEqual(entities[0].fields["Evidence"], "F01, O01")

    def test_duplicate_structured_identifiers_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = self._run(Path(tmpdir))
            text = plan_research_record(run).note_text.replace(
                default_section_content("Hypothesis"),
                "### H01 — First\n\n- **Statement:** first",
                1,
            ).replace(
                default_section_content("Alternative hypotheses"),
                "### H01 — Duplicate\n\n- **Statement:** duplicate",
                1,
            )

            with self.assertRaisesRegex(
                ResearchRecordError,
                "duplicate structured entry H01",
            ):
                extract_record_entities(text)


if __name__ == "__main__":
    unittest.main()
