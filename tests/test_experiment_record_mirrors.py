from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.experiment_records.migrate_obsidian import (
    MigrationError,
    plan_migration,
    write_migrations,
)
from functions.experiment_records.mirror_notes import (
    discover_canonical_notes,
    plan_mirrors,
    write_mirrors,
)
from functions.experiment_records.validation import validate_experiment_note


class ExperimentRecordMirrorTests(unittest.TestCase):
    def _source_and_runs(
        self,
        root: Path,
        *,
        run_ids: list[str] | None = None,
    ) -> tuple[Path, Path]:
        run_ids = run_ids or [
            "260715_mag_test_r1_opaque",
            "260715_mag_test_r1_optoplate",
        ]
        experiment_root = root / "experiment_data"
        for run_id in run_ids:
            run = experiment_root / run_id
            run.mkdir(parents=True)
            (run / "plate_setup.xlsx").write_bytes(f"plate:{run_id}".encode())

        source_directory = root / "vault" / "AQM Experiment Breakdown Test"
        source_directory.mkdir(parents=True)
        (source_directory / "breakdown.pdf").write_bytes(b"pdf")
        metadata = {
            "type": "experiment",
            "project": "AQM",
            "experiment_date": "2026-07-15",
            "experiment_family": "mag_test",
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
            "Goal": "Compare plate systems.",
            "Reasoning": "Identify the better readout.",
            "Protocols": "Internal luminescence protocol.",
            "Conditions and plate setup": "| Condition | n |\n|---|---:|\n| test | 3 |",
            "Results and analysis": "Both plates produced signal.",
            "Evidence figures": "![[legacy.png]]",
            "Notes": "_Not recorded._",
            "Provenance": "- Original source",
        }
        blocks = ["# Mag System Readout Testing — Replicate 1"]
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

    def _canonical(self, root: Path) -> tuple[Path, Path]:
        source, experiment_root = self._source_and_runs(root)
        plan = plan_migration(source, experiment_root=experiment_root)
        write_migrations([plan])
        return plan.target_note, experiment_root

    def test_plan_rebases_run_local_and_canonical_relationships(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            canonical, experiment_root = self._canonical(Path(tmpdir))

            batch = plan_mirrors(
                [canonical],
                experiment_root=experiment_root,
            )

            self.assertEqual(len(batch.mirrors), 1)
            mirror = batch.mirrors[0]
            self.assertFalse(mirror.target_note.exists())
            metadata = yaml.safe_load(mirror.note_text.split("---", 2)[1])
            self.assertEqual(metadata["note_role"], "mirror")
            self.assertEqual(metadata["local_run"], "260715_mag_test_r1_optoplate")
            self.assertEqual(
                metadata["canonical_note"],
                "../260715_mag_test_r1_opaque/260715_mag_test_r1_opaque.md",
            )
            self.assertEqual(
                metadata["evidence_manifest"],
                "../260715_mag_test_r1_opaque/evidence/manifest.yaml",
            )
            self.assertEqual(metadata["plate_setup"]["source"], "plate_setup.xlsx")
            self.assertIn("Generated companion-run mirror", mirror.note_text)
            self.assertIn("[the canonical experiment note]", mirror.note_text)

    def test_written_canonical_and_mirror_pass_validation(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            canonical, experiment_root = self._canonical(Path(tmpdir))
            batch = plan_mirrors([canonical], experiment_root=experiment_root)

            written = write_mirrors(batch)

            mirror = batch.mirrors[0]
            self.assertEqual(written, (canonical, mirror.target_note))
            self.assertEqual(validate_experiment_note(canonical), ())
            self.assertEqual(validate_experiment_note(mirror.target_note), ())
            self.assertFalse((mirror.target_note.parent / "evidence").exists())
            mirror_metadata = yaml.safe_load(
                mirror.target_note.read_text().split("---", 2)[1]
            )
            for document in mirror_metadata["source_documents"]:
                self.assertTrue(
                    (mirror.target_note.parent / document["path"]).resolve().is_file()
                )
            self.assertIn(
                "1 generated companion-run mirror",
                canonical.read_text(encoding="utf-8"),
            )

    def test_existing_mirror_refuses_batch_before_canonical_update(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            canonical, experiment_root = self._canonical(Path(tmpdir))
            batch = plan_mirrors([canonical], experiment_root=experiment_root)
            original_canonical = canonical.read_text(encoding="utf-8")
            mirror = batch.mirrors[0].target_note
            mirror.write_text("existing", encoding="utf-8")

            with self.assertRaisesRegex(MigrationError, "Refusing to overwrite"):
                write_mirrors(batch)

            self.assertEqual(canonical.read_text(encoding="utf-8"), original_canonical)
            self.assertEqual(mirror.read_text(encoding="utf-8"), "existing")

    def test_existing_mirror_allows_canonical_evidence_gallery_drift(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            canonical, experiment_root = self._canonical(root)
            initial = plan_mirrors([canonical], experiment_root=experiment_root)
            write_mirrors(initial)
            evidence = canonical.parent / "evidence"
            source_svg = canonical.parent / "results" / "svg" / "source.svg"
            source_svg.parent.mkdir(parents=True)
            source_svg.write_text("<svg>source</svg>", encoding="utf-8")
            snapshot = evidence / "F01.svg"
            snapshot.write_text("<svg>source</svg>", encoding="utf-8")
            digest = hashlib.sha256(snapshot.read_bytes()).hexdigest()
            manifest = yaml.safe_load((evidence / "manifest.yaml").read_text())
            manifest["figures"] = [
                {
                    "id": "F01",
                    "caption": "Reviewed evidence",
                    "snapshot": "F01.svg",
                    "sha256": digest,
                    "source": {
                        "run_id": canonical.parent.name,
                        "path": "../results/svg/source.svg",
                        "sha256": digest,
                    },
                    "supports": [],
                }
            ]
            (evidence / "manifest.yaml").write_text(
                yaml.safe_dump(manifest, sort_keys=False),
                encoding="utf-8",
            )
            text = canonical.read_text(encoding="utf-8").replace(
                "\n## Conclusions\n",
                "\n### F01 — Reviewed evidence\n\n"
                "![Reviewed evidence](evidence/F01.svg)\n\n"
                "## Conclusions\n",
                1,
            )
            canonical.write_text(text, encoding="utf-8")

            refreshed = plan_mirrors([canonical], experiment_root=experiment_root)
            write_mirrors(refreshed, force=True)
            mirror = refreshed.mirrors[0].target_note

            self.assertEqual(validate_experiment_note(mirror), ())
            self.assertIn("F01.svg", mirror.read_text(encoding="utf-8"))

    def test_discovery_ignores_single_run_canonical_notes(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            source, experiment_root = self._source_and_runs(
                root,
                run_ids=["260715_mag_test_r1_opaque"],
            )
            plan = plan_migration(source, experiment_root=experiment_root)
            write_migrations([plan])

            self.assertEqual(discover_canonical_notes(experiment_root), ())

    def test_missing_mirror_plate_setup_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            canonical, experiment_root = self._canonical(root)
            mirror_plate = (
                experiment_root
                / "260715_mag_test_r1_optoplate"
                / "plate_setup.xlsx"
            )
            mirror_plate.unlink()

            with self.assertRaisesRegex(MigrationError, "plate setup does not exist"):
                plan_mirrors([canonical], experiment_root=experiment_root)


if __name__ == "__main__":
    unittest.main()
