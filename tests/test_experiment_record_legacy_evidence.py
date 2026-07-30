from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.experiment_records.legacy_evidence import (
    plan_legacy_evidence_map,
    write_legacy_evidence_maps,
)
from functions.experiment_records.migrate_obsidian import (
    plan_migration,
    write_migrations,
)
from functions.experiment_records.mirror_notes import (
    plan_mirrors,
    write_mirrors,
)
from functions.experiment_records.mapping_reviews import (
    plan_mapping_review,
    render_review_index,
    write_mapping_reviews,
)
from functions.experiment_records.validation import validate_experiment_note


class ExperimentRecordLegacyEvidenceTests(unittest.TestCase):
    def _source_and_runs(
        self,
        root: Path,
        *,
        run_ids: list[str],
        legacy_pngs: list[str],
        results: str = "Pipeline results were reviewed.",
    ) -> tuple[Path, Path]:
        experiment_root = root / "experiment_data"
        for run_id in run_ids:
            run = experiment_root / run_id
            run.mkdir(parents=True)
            (run / "plate_setup.xlsx").write_bytes(f"plate:{run_id}".encode())

        source_directory = root / "vault" / "Experiment Breakdown"
        source_directory.mkdir(parents=True)
        (source_directory / "breakdown.pdf").write_bytes(b"pdf")
        metadata = {
            "type": "experiment",
            "project": "AQM",
            "experiment_date": "2026-07-15",
            "experiment_family": "evidence_test",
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
            "Goal": "Map legacy figures.",
            "Reasoning": "Make plot provenance machine-readable.",
            "Protocols": "Internal luminescence protocol.",
            "Conditions and plate setup": "One test condition.",
            "Results and analysis": results,
            "Evidence figures": "\n".join(f"![[{name}]]" for name in legacy_pngs),
            "Notes": "_Not recorded._",
            "Provenance": "- Original source",
        }
        blocks = ["# Evidence mapping test"]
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

    def _canonical(
        self,
        root: Path,
        *,
        run_ids: list[str],
        legacy_pngs: list[str],
        results: str = "Pipeline results were reviewed.",
    ) -> tuple[Path, Path]:
        source, experiment_root = self._source_and_runs(
            root,
            run_ids=run_ids,
            legacy_pngs=legacy_pngs,
            results=results,
        )
        migration = plan_migration(source, experiment_root=experiment_root)
        write_migrations([migration])
        if len(run_ids) > 1:
            write_mirrors(
                plan_mirrors([migration.target_note], experiment_root=experiment_root)
            )
        return migration.target_note, experiment_root

    def test_configured_axis_selects_one_svg_variant(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run_id = "260715_evidence_test_r1"
            canonical, experiment_root = self._canonical(
                Path(tmpdir),
                run_ids=[run_id],
                legacy_pngs=[
                    "260715 - NanoBiT Mean Intensity per Condition.png"
                ],
            )
            run = experiment_root / run_id
            svg_root = run / "results" / "svg" / "lum_graphs"
            svg_root.mkdir(parents=True)
            linear = svg_root / "01_nanobit_mean_intensity_per_condition_linear_y.svg"
            logarithmic = svg_root / "02_nanobit_mean_intensity_per_condition_log_y.svg"
            linear.write_text("<svg>linear</svg>", encoding="utf-8")
            logarithmic.write_text("<svg>log</svg>", encoding="utf-8")
            (run / "master_config.yaml").write_text(
                yaml.safe_dump(
                    {
                        "plotting": {
                            "params": {
                                "bar_plot": {"yaxis": "linear"}
                            }
                        }
                    },
                    sort_keys=False,
                ),
                encoding="utf-8",
            )

            plan = plan_legacy_evidence_map(
                canonical,
                experiment_root=experiment_root,
            )
            mapping = yaml.safe_load(plan.map_text)
            entry = mapping["entries"][0]

            self.assertEqual(entry["status"], "matched")
            self.assertEqual(entry["configured_axis_scale"], "linear")
            self.assertEqual(len(entry["candidates"]), 1)
            self.assertTrue(entry["candidates"][0]["path"].endswith("linear_y.svg"))

    def test_missing_svg_is_recorded_for_regeneration_without_curating_manifest(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run_id = "250701_evidence_test_r1"
            canonical, experiment_root = self._canonical(
                Path(tmpdir),
                run_ids=[run_id],
                legacy_pngs=["250701 - RFP-OD600 per Condition.png"],
            )

            plan = plan_legacy_evidence_map(
                canonical,
                experiment_root=experiment_root,
            )
            write_legacy_evidence_maps([plan])
            mapping = yaml.safe_load(plan.map_path.read_text(encoding="utf-8"))
            manifest = yaml.safe_load(
                (canonical.parent / "evidence" / "manifest.yaml").read_text(
                    encoding="utf-8"
                )
            )
            metadata = yaml.safe_load(
                canonical.read_text(encoding="utf-8").split("---", 2)[1]
            )

            self.assertEqual(
                mapping["entries"][0]["status"],
                "needs-regeneration",
            )
            self.assertTrue(mapping["entries"][0]["requires_regeneration"])
            self.assertEqual(mapping["entries"][0]["candidates"], [])
            self.assertEqual(manifest["figures"], [])
            self.assertEqual(
                metadata["legacy_evidence_map"],
                "evidence/legacy-map.yaml",
            )
            self.assertEqual(validate_experiment_note(canonical), ())

    def test_multi_run_qualifiers_route_to_the_correct_run(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            opaque = "260715_evidence_test_r1_opaque"
            optoplate = "260715_evidence_test_r1_optoplate"
            canonical, experiment_root = self._canonical(
                Path(tmpdir),
                run_ids=[opaque, optoplate],
                legacy_pngs=[
                    "260715 - Luminescence per Condition (Black clear-bottom 96w plate).png",
                    "260715 - Luminescence per Condition (White opaque 96w plate).png",
                ],
            )

            plan = plan_legacy_evidence_map(
                canonical,
                experiment_root=experiment_root,
            )
            mapping = yaml.safe_load(plan.map_text)

            self.assertEqual(mapping["entries"][0]["target_run"], optoplate)
            self.assertEqual(mapping["entries"][1]["target_run"], opaque)
            self.assertTrue(
                all(
                    entry["target_run_basis"] == "filename-qualifier"
                    for entry in mapping["entries"]
                )
            )

    def test_gain_qualifier_ignores_digits_in_run_date(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            gain_90 = "251002_evidence_test_r1_90"
            gain_100 = "251002_evidence_test_r1_100"
            gain_100_585615 = "251002_evidence_test_r1_100_585615"
            canonical, experiment_root = self._canonical(
                Path(tmpdir),
                run_ids=[gain_90, gain_100, gain_100_585615],
                legacy_pngs=[
                    "251002 - RFP-OD700 per Condition (Gain- 100%, Excitation-Emission 584-610).png",
                    "251002 - RFP-OD700 per Condition (Gain- 100%, Excitation-Emission 585-615).png",
                ],
            )

            mapping = yaml.safe_load(
                plan_legacy_evidence_map(
                    canonical,
                    experiment_root=experiment_root,
                ).map_text
            )

            self.assertEqual(mapping["entries"][0]["target_run"], gain_100)
            self.assertEqual(
                mapping["entries"][1]["target_run"],
                gain_100_585615,
            )

    def test_snapshot_time_and_gain_route_split_acquisitions(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            od = "260515_nluc_test_r1_od600_0h"
            lum_0h = "260515_nluc_test_r1_lum_0h_135gain"
            lum_1h_135 = "260515_nluc_test_r1_lum_1h_135gain"
            lum_1h_200 = "260515_nluc_test_r1_lum_1h_200gain"
            canonical, experiment_root = self._canonical(
                Path(tmpdir),
                run_ids=[od, lum_0h, lum_1h_135, lum_1h_200],
                legacy_pngs=[
                    "260515 - OD600 per Condition (0h; 135 Gain).png",
                    (
                        "260515 - Luminescence-OD600 per Condition "
                        "(0h; 135 Gain).png"
                    ),
                    (
                        "260515 - Luminescence per Condition "
                        "(1h; 135 Gain).png"
                    ),
                    (
                        "260515 - Luminescence per Condition "
                        "(1h; 200 Gain).png"
                    ),
                ],
            )

            mapping = yaml.safe_load(
                plan_legacy_evidence_map(
                    canonical,
                    experiment_root=experiment_root,
                ).map_text
            )

            self.assertEqual(
                [entry["target_run"] for entry in mapping["entries"]],
                [od, lum_0h, lum_1h_135, lum_1h_200],
            )
            self.assertTrue(
                all(
                    entry["target_run_basis"] == "filename-qualifier"
                    for entry in mapping["entries"]
                )
            )

    def test_changed_candidate_hash_is_reported(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            run_id = "260715_evidence_test_r1"
            canonical, experiment_root = self._canonical(
                Path(tmpdir),
                run_ids=[run_id],
                legacy_pngs=["260715 - RFP-OD700 per Condition.png"],
            )
            svg = (
                experiment_root
                / run_id
                / "results"
                / "svg"
                / "bar_plot"
                / "01_rfp_od700_per_condition.svg"
            )
            svg.parent.mkdir(parents=True)
            svg.write_text("<svg>first</svg>", encoding="utf-8")
            plan = plan_legacy_evidence_map(
                canonical,
                experiment_root=experiment_root,
            )
            write_legacy_evidence_maps([plan])
            svg.write_text("<svg>changed</svg>", encoding="utf-8")

            codes = {issue.code for issue in validate_experiment_note(canonical)}

            self.assertIn("legacy-map-source-hash", codes)

    def test_mapping_review_embeds_candidates_and_preserves_decisions(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            run_id = "260715_evidence_test_r1"
            canonical, experiment_root = self._canonical(
                root,
                run_ids=[run_id],
                legacy_pngs=["260715 - RFP-OD700 per Condition.png"],
            )
            svg = (
                experiment_root
                / run_id
                / "results"
                / "svg"
                / "bar_plot"
                / "01_rfp_od700_per_condition.svg"
            )
            svg.parent.mkdir(parents=True)
            svg.write_text("<svg>test</svg>", encoding="utf-8")
            map_plan = plan_legacy_evidence_map(
                canonical,
                experiment_root=experiment_root,
            )
            write_legacy_evidence_maps([map_plan])
            review = plan_mapping_review(
                canonical,
                experiment_root=experiment_root,
            )
            index = root / "docs" / "experiments" / "review-index.md"
            write_mapping_reviews(
                [review],
                index_path=index,
                repository_root=root,
            )
            edited = review.review_path.read_text(encoding="utf-8").replace(
                "- **Decision:** `pending`",
                "- **Decision:** `accepted`",
            )
            review.review_path.write_text(edited, encoding="utf-8")

            regenerated = plan_mapping_review(
                canonical,
                experiment_root=experiment_root,
            )

            self.assertIn("![L01 candidate 1]", review.review_text)
            self.assertIn("01_rfp_od700_per_condition.svg", review.review_text)
            self.assertIn(
                "- **Decision:** `accepted`",
                regenerated.review_text,
            )
            self.assertIn("Confirmation-only", index.read_text())

    def test_review_index_separates_required_review(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            run_id = "250701_evidence_test_r1"
            canonical, experiment_root = self._canonical(
                root,
                run_ids=[run_id],
                legacy_pngs=["250701 - RFP-OD600 per Condition.png"],
            )
            write_legacy_evidence_maps(
                [
                    plan_legacy_evidence_map(
                        canonical,
                        experiment_root=experiment_root,
                    )
                ]
            )
            review = plan_mapping_review(
                canonical,
                experiment_root=experiment_root,
            )
            index_path = root / "docs" / "experiments" / "review-index.md"

            text = render_review_index(
                [review],
                index_path=index_path,
                repository_root=root,
            )

            self.assertTrue(review.requires_review)
            self.assertIn("Required-review documents: 1", text)
            self.assertIn(run_id, text)


if __name__ == "__main__":
    unittest.main()
