from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.experiment_records.migrate_obsidian import (
    MigrationError,
    plan_migration,
    plan_migrations,
    write_migrations,
)
from functions.experiment_records.validation import validate_experiment_note


class ExperimentRecordMigrationTests(unittest.TestCase):
    def _source_note(
        self,
        root: Path,
        run_ids: list[str],
        *,
        experiment_date: str = "2026-07-21",
        replicate: int = 2,
    ) -> Path:
        source_dir = root / "vault" / "AQM Experiment Breakdown Test"
        source_dir.mkdir(parents=True, exist_ok=True)
        source_pdf = source_dir / "breakdown.pdf"
        source_pdf.write_bytes(b"source pdf")
        metadata = {
            "type": "experiment",
            "project": "AQM",
            "experiment_date": experiment_date,
            "experiment_family": "mag_test",
            "replicate": replicate,
            "run_ids": [f"reported-{run_id}" for run_id in run_ids],
            "run_paths": [f"experiment_data/{run_id}" for run_id in run_ids],
            "source_pdf": source_pdf.name,
            "source_pages": "2-4",
            "review_status": "needs-review",
            "tags": ["experiment", "aqm"],
        }
        sections = {
            "Run IDs": "\n".join(f"- `{run_id}`" for run_id in run_ids),
            "Goal": "Measure the magnetic readout.",
            "Reasoning": "Determine whether the design has useful dynamic range.",
            "Protocols": "Internal luminescence protocol.",
            "Conditions and plate setup": (
                "| Condition | n | Wells |\n"
                "|---|---:|---|\n"
                "| sample | 3 | A1, A2, A3 |"
            ),
            "Results and analysis": "The sample produced a response.",
            "Evidence figures": (
                "### Primary response\n\n"
                "![[primary response.png]]\n\n"
                "![Secondary](<secondary response.png>)"
            ),
            "Notes": "One well was excluded.",
            "Provenance": "- Legacy provenance entry",
        }
        body = ["# Mag System Readout Testing — Replicate 2"]
        for name, content in sections.items():
            body.extend([f"## {name}", content])
        source_note = source_dir / "experiment.md"
        source_note.write_text(
            "---\n"
            + yaml.safe_dump(metadata, sort_keys=False)
            + "---\n\n"
            + "\n\n".join(body)
            + "\n",
            encoding="utf-8",
        )
        return source_note

    def _runs(self, root: Path, run_ids: list[str]) -> Path:
        experiment_root = root / "experiment_data"
        for run_id in run_ids:
            run = experiment_root / run_id
            run.mkdir(parents=True)
            (run / "plate_setup.xlsx").write_bytes(f"plate {run_id}".encode())
        return experiment_root

    def test_plan_converts_source_to_canonical_schema_without_writing(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            run_ids = ["260721_mag_test_r2", "260721_mag_test_r2_reader"]
            experiment_root = self._runs(root, run_ids)
            source = self._source_note(root, run_ids)

            plan = plan_migration(source, experiment_root=experiment_root)

            self.assertEqual(plan.experiment_id, "260721-mag-test-r2")
            self.assertEqual(plan.canonical_run, run_ids[0])
            self.assertEqual(plan.related_runs, tuple(run_ids))
            self.assertEqual(
                plan.legacy_pngs,
                ("primary response.png", "secondary response.png"),
            )
            self.assertFalse(plan.target_note.exists())
            self.assertFalse(plan.manifest_path.exists())
            self.assertIn("## Rationale\n\nDetermine whether", plan.note_text)
            self.assertIn("## Protocol deviations", plan.note_text)
            self.assertIn("- `primary response.png`", plan.note_text)
            self.assertNotIn("![[primary response.png]]", plan.note_text)
            self.assertNotIn("![Secondary]", plan.note_text)

    def test_written_note_and_empty_manifest_pass_validation(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            run_ids = ["260721_mag_test_r2", "260721_mag_test_r2_reader"]
            experiment_root = self._runs(root, run_ids)
            source = self._source_note(root, run_ids)
            plan = plan_migration(source, experiment_root=experiment_root)

            written = write_migrations([plan])

            self.assertEqual(written, (plan.target_note, plan.manifest_path))
            manifest = yaml.safe_load(plan.manifest_path.read_text())
            self.assertEqual(
                manifest,
                {
                    "schema_version": 1,
                    "experiment_id": "260721-mag-test-r2",
                    "figures": [],
                },
            )
            self.assertEqual(validate_experiment_note(plan.target_note), ())
            self.assertTrue(source.is_file())

    def test_existing_target_refuses_entire_batch_before_writing(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            first_runs = ["260721_mag_test_r2"]
            second_runs = ["260722_mag_test_r3"]
            experiment_root = self._runs(root, first_runs + second_runs)
            first = plan_migration(
                self._source_note(root / "first", first_runs),
                experiment_root=experiment_root,
            )
            second = plan_migration(
                self._source_note(
                    root / "second",
                    second_runs,
                    experiment_date="2026-07-22",
                    replicate=3,
                ),
                experiment_root=experiment_root,
            )
            second.target_note.write_text("existing", encoding="utf-8")

            with self.assertRaisesRegex(MigrationError, "Refusing to overwrite"):
                write_migrations([first, second])

            self.assertFalse(first.target_note.exists())
            self.assertFalse(first.manifest_path.exists())
            self.assertEqual(second.target_note.read_text(), "existing")

    def test_duplicate_experiment_identity_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            run_ids = ["260721_mag_test_r2", "260721_mag_test_r2_reader"]
            experiment_root = self._runs(root, run_ids)
            first = self._source_note(root / "first", [run_ids[0]])
            second = self._source_note(root / "second", [run_ids[1]])

            with self.assertRaisesRegex(MigrationError, "Duplicate experiment IDs"):
                plan_migrations([first, second], experiment_root=experiment_root)

    def test_missing_plate_setup_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            run_id = "260721_mag_test_r2"
            experiment_root = root / "experiment_data"
            (experiment_root / run_id).mkdir(parents=True)
            source = self._source_note(root, [run_id])

            with self.assertRaisesRegex(MigrationError, "plate setup does not exist"):
                plan_migration(source, experiment_root=experiment_root)


if __name__ == "__main__":
    unittest.main()
