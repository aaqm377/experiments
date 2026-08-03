from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.experiment_records.evidence_curation import (
    plan_evidence_curation,
    write_evidence_curations,
)
from functions.experiment_records.legacy_evidence import (
    plan_legacy_evidence_map,
    write_legacy_evidence_maps,
)
from functions.experiment_records.mapping_reviews import (
    plan_mapping_review,
    write_mapping_reviews,
)
from functions.experiment_records.migrate_obsidian import (
    MigrationError,
    plan_migration,
    write_migrations,
)
from functions.experiment_records.validation import validate_experiment_note


class ExperimentRecordEvidenceCurationTests(unittest.TestCase):
    def _record(self, root: Path) -> tuple[Path, Path, Path]:
        run_id = "260715_evidence_test_r1"
        experiment_root = root / "experiment_data"
        run = experiment_root / run_id
        run.mkdir(parents=True)
        (run / "plate_setup.xlsx").write_bytes(b"plate")
        source_dir = root / "vault"
        source_dir.mkdir()
        (source_dir / "source.pdf").write_bytes(b"pdf")
        source = source_dir / "source.md"
        metadata = {
            "type": "experiment",
            "project": "AQM",
            "experiment_date": "2026-07-15",
            "experiment_family": "evidence_test",
            "replicate": 1,
            "run_ids": [run_id],
            "run_paths": [f"experiment_data/{run_id}"],
            "source_pdf": "source.pdf",
            "source_pages": "1",
            "review_status": "needs-review",
            "tags": ["experiment"],
        }
        sections = {
            "Run IDs": f"- `{run_id}`",
            "Goal": "Curate reviewed SVG evidence.",
            "Reasoning": "Retain immutable provenance.",
            "Protocols": "Internal protocol.",
            "Conditions and plate setup": "One condition.",
            "Results and analysis": "Signal increased.",
            "Evidence figures": "![[260715 - Signal per Condition.png]]",
            "Notes": "_Not recorded._",
            "Provenance": "- Test source",
        }
        blocks = ["# Evidence curation test"]
        for name, content in sections.items():
            blocks.extend([f"## {name}", content])
        source.write_text(
            "---\n"
            + yaml.safe_dump(metadata, sort_keys=False)
            + "---\n\n"
            + "\n\n".join(blocks)
            + "\n",
            encoding="utf-8",
        )
        migration = plan_migration(source, experiment_root=experiment_root)
        write_migrations([migration])
        svg = run / "results" / "svg" / "plots with spaces" / "01_signal.svg"
        svg.parent.mkdir(parents=True)
        svg.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg"><text>Signal</text></svg>',
            encoding="utf-8",
        )
        map_plan = plan_legacy_evidence_map(
            migration.target_note,
            experiment_root=experiment_root,
        )
        write_legacy_evidence_maps([map_plan])
        review_plan = plan_mapping_review(
            migration.target_note,
            experiment_root=experiment_root,
        )
        write_mapping_reviews(
            [review_plan],
            index_path=root / "review-index.md",
            repository_root=root,
        )
        review = review_plan.review_path
        relative = svg.relative_to(run).as_posix()
        text = review.read_text(encoding="utf-8").replace(
            "- **Decision:** `pending`",
            "- **Decision:** `accepted`",
        ).replace(
            "- **Accepted candidate:** `—`",
            f"- **Accepted candidate:** `<../{relative}>`",
        )
        review.write_text(text, encoding="utf-8")
        return migration.target_note, experiment_root, svg

    def test_plan_and_write_curate_reviewed_svg(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            note, experiment_root, source_svg = self._record(Path(tmpdir))
            plan = plan_evidence_curation(
                note,
                experiment_root=experiment_root,
            )

            self.assertEqual(len(plan.figures), 1)
            self.assertEqual(plan.figures[0].figure_id, "F01")
            self.assertEqual(plan.figures[0].source_path, source_svg.resolve())
            self.assertEqual(plan.unresolved_entries, ())
            self.assertIn("### F01 — Signal per Condition", plan.note_text)

            write_evidence_curations([plan])
            manifest = yaml.safe_load(plan.manifest_path.read_text())
            figure = manifest["figures"][0]

            self.assertEqual(figure["snapshot"], "F01.svg")
            self.assertEqual(figure["supports"], [])
            self.assertEqual(figure["source"]["run_id"], note.parent.name)
            self.assertEqual(
                plan.figures[0].snapshot_path.read_bytes(),
                source_svg.read_bytes(),
            )
            self.assertEqual(validate_experiment_note(note), ())

    def test_pending_review_is_not_curated(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            note, experiment_root, _ = self._record(Path(tmpdir))
            review = note.parent / "evidence" / "mapping-review.md"
            review.write_text(
                review.read_text().replace(
                    "- **Decision:** `accepted`",
                    "- **Decision:** `pending`",
                ).replace(
                    "- **Accepted candidate:** `<../results/svg/plots with spaces/01_signal.svg>`",
                    "- **Accepted candidate:** `—`",
                ),
                encoding="utf-8",
            )

            plan = plan_evidence_curation(
                note,
                experiment_root=experiment_root,
            )

            self.assertEqual(plan.figures, ())
            self.assertEqual(plan.unresolved_entries, ("L01",))

    def test_accepted_caption_overrides_legacy_filename_caption(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            note, experiment_root, _ = self._record(Path(tmpdir))
            review = note.parent / "evidence" / "mapping-review.md"
            review.write_text(
                review.read_text().replace(
                    "- **Accepted caption:** `—`",
                    "- **Accepted caption:** `Signal per Condition (0.00h Timepoint)`",
                ),
                encoding="utf-8",
            )

            plan = plan_evidence_curation(note, experiment_root=experiment_root)

            self.assertEqual(
                plan.figures[0].caption,
                "Signal per Condition (0.00h Timepoint)",
            )
            self.assertIn(
                "### F01 — Signal per Condition (0.00h Timepoint)",
                plan.note_text,
            )

    def test_truncated_caption_requires_an_explicit_complete_caption(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            note, experiment_root, _ = self._record(Path(tmpdir))
            map_path = note.parent / "evidence" / "legacy-map.yaml"
            mapping = yaml.safe_load(map_path.read_text(encoding="utf-8"))
            mapping["entries"][0]["query"] = "Signal per Condition (0"
            map_path.write_text(
                yaml.safe_dump(mapping, sort_keys=False),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(MigrationError, "caption appears truncated"):
                plan_evidence_curation(note, experiment_root=experiment_root)

            review = note.parent / "evidence" / "mapping-review.md"
            review.write_text(
                review.read_text().replace(
                    "- **Accepted caption:** `—`",
                    "- **Accepted caption:** `Signal per Condition (0.00h Timepoint)`",
                ),
                encoding="utf-8",
            )
            plan = plan_evidence_curation(note, experiment_root=experiment_root)
            self.assertEqual(
                plan.figures[0].caption,
                "Signal per Condition (0.00h Timepoint)",
            )

    def test_populated_manifest_requires_force_but_snapshot_remains_immutable(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            note, experiment_root, source_svg = self._record(Path(tmpdir))
            plan = plan_evidence_curation(note, experiment_root=experiment_root)
            write_evidence_curations([plan])

            with self.assertRaisesRegex(
                MigrationError,
                "populated evidence manifests",
            ):
                write_evidence_curations([plan])

            source_svg.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg"><text>Changed</text></svg>',
                encoding="utf-8",
            )
            changed = plan_evidence_curation(note, experiment_root=experiment_root)
            with self.assertRaisesRegex(
                MigrationError,
                "immutable evidence snapshot",
            ):
                write_evidence_curations([changed], force=True)

    def test_conclusion_review_evidence_survives_stage7_regeneration(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            note, experiment_root, _ = self._record(Path(tmpdir))
            initial = plan_evidence_curation(note, experiment_root=experiment_root)
            write_evidence_curations([initial])
            run = note.parent
            source = run / "results" / "svg" / "02_context.svg"
            source.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg"><text>Context</text></svg>',
                encoding="utf-8",
            )
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            snapshot = run / "evidence" / "F02.svg"
            snapshot.write_bytes(source.read_bytes())
            manifest = yaml.safe_load(initial.manifest_path.read_text())
            manifest["figures"].append(
                {
                    "id": "F02",
                    "caption": "Conclusion context",
                    "snapshot": "F02.svg",
                    "sha256": digest,
                    "source": {
                        "run_id": run.name,
                        "path": "../results/svg/02_context.svg",
                        "sha256": digest,
                        "plot_id": "02_context",
                    },
                    "supports": [],
                    "selected_by": "conclusion-review:S03",
                }
            )
            initial.manifest_path.write_text(
                yaml.safe_dump(manifest, sort_keys=False),
                encoding="utf-8",
            )

            regenerated = plan_evidence_curation(
                note,
                experiment_root=experiment_root,
            )

            self.assertEqual(
                [figure.figure_id for figure in regenerated.figures],
                ["F01", "F02"],
            )
            self.assertEqual(
                regenerated.figures[1].selected_by,
                "conclusion-review:S03",
            )
            self.assertIn("### F02 — Conclusion context", regenerated.note_text)
            write_evidence_curations([regenerated], force=True)
            self.assertEqual(validate_experiment_note(note), ())

    def test_source_outside_declared_run_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            note, experiment_root, _ = self._record(Path(tmpdir))
            outside = Path(tmpdir) / "outside.svg"
            outside.write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
            review = note.parent / "evidence" / "mapping-review.md"
            review.write_text(
                review.read_text().replace(
                    "<../results/svg/plots with spaces/01_signal.svg>",
                    str(outside),
                ),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(MigrationError, "outside"):
                plan_evidence_curation(note, experiment_root=experiment_root)


if __name__ == "__main__":
    unittest.main()
