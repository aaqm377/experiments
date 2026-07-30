from __future__ import annotations

import csv
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

import yaml
from openpyxl import Workbook

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.experiment_records.migrate_obsidian import (
    MigrationError,
    plan_migration,
    write_migrations,
)
from functions.experiment_records.mirror_notes import (
    plan_mirrors,
    write_mirrors,
)
from functions.experiment_records.plate_layouts import (
    normalized_rows,
    plan_plate_layout,
    plan_plate_layouts,
    read_plate_workbook,
    write_plate_layouts,
)
from functions.experiment_records.validation import validate_experiment_note


class ExperimentRecordPlateLayoutTests(unittest.TestCase):
    def _workbook(
        self,
        path: Path,
        blocks: list[tuple[str, dict[str, str]]],
    ) -> None:
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Use"
        for index, (title, values) in enumerate(blocks):
            start = 2 + (index * 5)
            worksheet.cell(1, start).value = title
            for column in range(1, 4):
                worksheet.cell(2, start + column - 1).value = column
            for row_index, row_label in enumerate(("A", "B"), start=3):
                worksheet.cell(row_index, start - 1).value = row_label
                for column in range(1, 4):
                    worksheet.cell(row_index, start + column - 1).value = (
                        values.get(f"{row_label}{column}")
                    )
        path.parent.mkdir(parents=True, exist_ok=True)
        workbook.save(path)
        workbook.close()

    def _source_note(
        self,
        root: Path,
        run_ids: list[str],
    ) -> tuple[Path, Path]:
        experiment_root = root / "experiment_data"
        for index, run_id in enumerate(run_ids, start=1):
            run = experiment_root / run_id
            self._workbook(
                run / "plate_setup.xlsx",
                [
                    (
                        f"Readout Plate #{index}",
                        {
                            "A1": (
                                f"condition-{index}\nreporter-{index}, kan\n"
                                "IPTG (100 µM)\nexperimental"
                            ),
                            "A2": "blank\nblank",
                        },
                    )
                ],
            )

        source_directory = root / "vault" / "AQM Experiment Breakdown Test"
        source_directory.mkdir(parents=True)
        (source_directory / "breakdown.pdf").write_bytes(b"pdf")
        metadata = {
            "type": "experiment",
            "project": "AQM",
            "experiment_date": "2026-07-15",
            "experiment_family": "plate_test",
            "replicate": 1,
            "run_ids": run_ids,
            "run_paths": [f"experiment_data/{run_id}" for run_id in run_ids],
            "source_pdf": "breakdown.pdf",
            "source_pages": "1-2",
            "review_status": "needs-review",
            "tags": ["experiment", "aqm"],
        }
        sections = {
            "Run IDs": "\n".join(f"- `{run_id}`" for run_id in run_ids),
            "Goal": "Normalize the plate layout.",
            "Reasoning": "Create a machine-readable representation.",
            "Protocols": "Internal plate protocol.",
            "Conditions and plate setup": "Legacy plate summary.",
            "Results and analysis": "The plate was processed.",
            "Evidence figures": "_No figures._",
            "Notes": "_Not recorded._",
            "Provenance": "- Original source",
        }
        blocks = ["# Plate normalization test"]
        for name, content in sections.items():
            blocks.extend([f"## {name}", content])
        source_note = source_directory / "experiment.md"
        source_note.write_text(
            "---\n"
            + yaml.safe_dump(metadata, sort_keys=False)
            + "---\n\n"
            + "\n\n".join(blocks)
            + "\n",
            encoding="utf-8",
        )
        return source_note, experiment_root

    def _canonical_and_mirror(
        self,
        root: Path,
    ) -> tuple[Path, Path, Path]:
        run_ids = [
            "260715_plate_test_r1_reader",
            "260715_plate_test_r1_shaker",
        ]
        source, experiment_root = self._source_note(root, run_ids)
        canonical_plan = plan_migration(
            source,
            experiment_root=experiment_root,
        )
        write_migrations([canonical_plan])
        mirror_batch = plan_mirrors(
            [canonical_plan.target_note],
            experiment_root=experiment_root,
        )
        write_mirrors(mirror_batch)
        return (
            canonical_plan.target_note,
            mirror_batch.mirrors[0].target_note,
            experiment_root,
        )

    def test_legacy_workbook_blocks_are_distinct_physical_plates(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            workbook = Path(tmpdir) / "plate_setup.xlsx"
            self._workbook(
                workbook,
                [
                    ("Exposure Plate", {"A1": "first"}),
                    ("Readout Plate", {"B3": "second"}),
                ],
            )

            cells = read_plate_workbook(workbook)

            self.assertEqual(len(cells), 12)
            self.assertEqual({cell.plate for cell in cells}, {1, 2})
            self.assertEqual(
                {cell.plate_name for cell in cells},
                {"Exposure Plate", "Readout Plate"},
            )
            self.assertEqual(sum(bool(cell.source_text) for cell in cells), 2)

    def test_workbook_text_is_preserved_without_semantic_guessing(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = Path(tmpdir) / "260715_plate_test_r1"
            self._workbook(
                run / "plate_setup.xlsx",
                [
                    (
                        "Readout Plate",
                        {
                            "A1": (
                                "reporter-only\nIPTG (100 µM)\nexperimental"
                            )
                        },
                    )
                ],
            )

            rows = normalized_rows(run)
            row = next(item for item in rows if item["well"] == "A1")

            self.assertEqual(row["source_text"], "reporter-only\nIPTG (100 µM)\nexperimental")
            self.assertIsNone(row["condition"])
            self.assertIsNone(row["reporter"])
            self.assertEqual(row["parameter_1"], "IPTG")
            self.assertEqual(row["parameter_1_value"], "100")
            self.assertEqual(row["parameter_1_units"], "µM")
            self.assertEqual(row["control"], "experimental")
            self.assertEqual(
                json.loads(row["unparsed_lines_json"]),
                ["reporter-only"],
            )
            self.assertEqual(row["semantic_source"], "workbook-text")

    def test_structured_metadata_is_reconciled_to_authoritative_cell_text(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run = Path(tmpdir) / "260715_plate_test_r1"
            self._workbook(
                run / "plate_setup.xlsx",
                [
                    (
                        "Readout Plate",
                        {
                            "A1": (
                                "condition\npPrefix-reporter, kan\n"
                                "IPTG (100 µM)\nexperimental"
                            )
                        },
                    )
                ],
            )
            info = {
                "layout_records": [
                    {
                        "plate": 1,
                        "well": "A1",
                        "condition": "condition",
                        "reporter": "reporter",
                        "selection": "kan",
                        "parameter_1": "IPTG",
                        "parameter_1_value": "100",
                        "parameter_1_units": "µM",
                        "replicate": 1,
                        "control": "experimental",
                        "reference": "fold",
                    }
                ]
            }
            (run / "gen_template_info.yaml").write_text(
                yaml.safe_dump(info, sort_keys=False),
                encoding="utf-8",
            )

            row = next(
                item for item in normalized_rows(run) if item["well"] == "A1"
            )

            self.assertEqual(row["reporter"], "pPrefix-reporter")
            self.assertEqual(row["selection"], "kan")
            self.assertEqual(row["replicate"], 1)
            self.assertEqual(row["reference"], "fold")
            self.assertEqual(row["semantic_source"], "reconciled")

    def test_written_csv_and_summary_pass_record_validation(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            source, experiment_root = self._source_note(
                root,
                ["260715_plate_test_r1_reader"],
            )
            migration = plan_migration(
                source,
                experiment_root=experiment_root,
            )
            write_migrations([migration])
            plan = plan_plate_layout(migration.target_note)

            written = write_plate_layouts([plan])

            self.assertEqual(written, (plan.csv_path, plan.note_path))
            rows = list(
                csv.DictReader(io.StringIO(plan.csv_path.read_text(encoding="utf-8")))
            )
            self.assertEqual(len(rows), 6)
            self.assertEqual(sum(row["occupied"] == "true" for row in rows), 2)
            note_text = plan.note_path.read_text(encoding="utf-8")
            metadata = yaml.safe_load(note_text.split("---", 2)[1])
            self.assertEqual(metadata["plate_setup"]["normalized"], "plate_layout.csv")
            self.assertIn(
                metadata["plate_setup"]["normalized_sha256"],
                note_text,
            )
            self.assertIn("### Plate 1 — Readout Plate #1", note_text)
            self.assertEqual(validate_experiment_note(plan.note_path), ())

    def test_existing_csv_refuses_batch_before_note_changes(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            source, experiment_root = self._source_note(
                root,
                ["260715_plate_test_r1_reader"],
            )
            migration = plan_migration(
                source,
                experiment_root=experiment_root,
            )
            write_migrations([migration])
            plan = plan_plate_layout(migration.target_note)
            original_note = plan.note_path.read_text(encoding="utf-8")
            plan.csv_path.write_text("existing", encoding="utf-8")

            with self.assertRaisesRegex(MigrationError, "Refusing to overwrite"):
                write_plate_layouts([plan])

            self.assertEqual(plan.note_path.read_text(encoding="utf-8"), original_note)
            self.assertEqual(plan.csv_path.read_text(encoding="utf-8"), "existing")

    def test_mirror_regeneration_preserves_local_normalized_plate_section(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            canonical, mirror, experiment_root = self._canonical_and_mirror(
                Path(tmpdir)
            )
            plans = plan_plate_layouts([canonical, mirror])
            write_plate_layouts(plans)
            existing_mirror = mirror.read_text(encoding="utf-8")
            existing_metadata = yaml.safe_load(existing_mirror.split("---", 2)[1])
            local_hash = existing_metadata["plate_setup"]["normalized_sha256"]

            batch = plan_mirrors(
                [canonical],
                experiment_root=experiment_root,
            )
            regenerated = batch.mirrors[0].note_text
            regenerated_metadata = yaml.safe_load(regenerated.split("---", 2)[1])

            self.assertEqual(
                regenerated_metadata["plate_setup"]["normalized_sha256"],
                local_hash,
            )
            self.assertIn("Readout Plate #2", regenerated)
            self.assertNotIn("Readout Plate #1", regenerated)
            write_mirrors(batch, force=True)
            self.assertEqual(validate_experiment_note(mirror), ())


if __name__ == "__main__":
    unittest.main()
