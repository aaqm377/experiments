from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.experiment_records.validation import (
    PLATE_END_MARKER,
    PLATE_START_MARKER,
    REQUIRED_H2_SECTIONS,
    validate_experiment_note,
)


class ExperimentRecordValidationTests(unittest.TestCase):
    def _sha256(self, path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def _body(
        self,
        title: str,
        *,
        evidence_path: str = "evidence/F01.svg",
        conclusion_id: str = "C01",
        png: bool = False,
    ) -> str:
        sections = {
            "Study intent": (
                "- **Plain-language objective:** Measure the response.\n"
                "- **Primary research question:** Does the system respond?\n"
                "- **Decision this experiment should inform:** Continue development.\n"
                "- **Expected contribution:** Establish feasibility."
            ),
            "Hypothesis": "_Not recorded._",
            "Alternative hypotheses": "_Not recorded._",
            "Goal": "Measure the response.",
            "Rationale": "Resolve the expected system behavior.",
            "Sources": "_Not recorded._",
            "Success criteria": (
                "- **Primary outcome:** Response.\n"
                "- **Success threshold:** Detectable response.\n"
                "- **Failure or stop criterion:** No response.\n"
                "- **Decision after an ambiguous result:** Repeat."
            ),
            "Protocols": "Internal luminescence protocol.",
            "Protocol deviations": "_None recorded._",
            "Plate setup": (
                "[Open the source plate workbook](plate_setup.xlsx)\n\n"
                f"{PLATE_START_MARKER}\n\n"
                "| Condition | Role | n | Wells |\n"
                "|---|---|---:|---|\n"
                "| sample | experimental | 3 | A1, A2, A3 |\n\n"
                f"{PLATE_END_MARKER}"
            ),
            "Results": (
                f"### F01 — Primary response\n\n"
                + (
                    "![Primary response](legacy.png)"
                    if png
                    else f"![Primary response]({evidence_path})"
                )
            ),
            "Conclusions": (
                f"### {conclusion_id} — Response observed\n\n"
                "- **Claim:** The system responded.\n"
                "- **Evidence:** F01\n"
                "- **Confidence:** moderate"
            ),
            "Limitations": "One plate was measured.",
            "Knowledge gaps": "_Not recorded._",
            "Decisions": "_Not recorded._",
            "Next experiments": "Repeat the assay.",
            "Ideas": "_Not recorded._",
            "Notes": "_None recorded._",
            "Provenance": "Generated from the source experiment breakdown.",
        }
        blocks = [f"# {title}"]
        for section in REQUIRED_H2_SECTIONS:
            blocks.extend([f"## {section}", sections[section]])
        return "\n\n".join(blocks) + "\n"

    def _create_note(
        self,
        root: Path,
        *,
        local_run: str = "260721_mag_test_r2",
        canonical_run: str | None = None,
        run_ids: list[str] | None = None,
        note_role: str = "canonical",
        canonical_note: str | None = None,
        evidence_manifest: str = "evidence/manifest.yaml",
        evidence_path: str = "evidence/F01.svg",
        png: bool = False,
        conclusion_id: str = "C01",
    ) -> Path:
        canonical_run = canonical_run or local_run
        run_ids = run_ids or [local_run]
        run = root / local_run
        source_svg = run / "results" / "svg" / "lum_graphs" / "plot.svg"
        evidence_svg = run / "evidence" / "F01.svg"
        source_svg.parent.mkdir(parents=True)
        evidence_svg.parent.mkdir(parents=True)
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 10">'
            "<title>Primary response</title></svg>"
        )
        source_svg.write_text(svg, encoding="utf-8")
        evidence_svg.write_text(svg, encoding="utf-8")
        plate_setup = run / "plate_setup.xlsx"
        plate_setup.write_bytes(b"test plate workbook")

        if evidence_manifest == "evidence/manifest.yaml":
            manifest_path = run / evidence_manifest
            manifest = {
                "schema_version": 1,
                "experiment_id": "260721-mag-test-r2",
                "figures": [
                    {
                        "id": "F01",
                        "caption": "Primary response",
                        "snapshot": "F01.svg",
                        "sha256": self._sha256(evidence_svg),
                        "source": {
                            "run_id": canonical_run,
                            "path": "../results/svg/lum_graphs/plot.svg",
                            "sha256": self._sha256(source_svg),
                            "plot_id": "lum-mean-linear",
                        },
                        "plot": {
                            "plot_set": "lum_graphs",
                            "plot_type": "intensity",
                            "y_axis_scale": "linear",
                        },
                        "supports": ["C01"],
                    }
                ],
            }
            manifest_path.write_text(
                yaml.safe_dump(manifest, sort_keys=False),
                encoding="utf-8",
            )

        metadata = {
            "schema_version": 1,
            "type": "experiment",
            "experiment_id": "260721-mag-test-r2",
            "title": "Mag System Readout Testing — Replicate 2",
            "project": "AQM",
            "family_id": "mag-test",
            "experiment_date": "2026-07-21",
            "replicate": 2,
            "note_role": note_role,
            "local_run": local_run,
            "canonical_run": canonical_run,
            "run_ids": run_ids,
            "plate_setup": {
                "source": "plate_setup.xlsx",
                "source_sha256": self._sha256(plate_setup),
            },
            "evidence_manifest": evidence_manifest,
            "review_status": "needs-review",
            "tags": ["experiment", "aqm"],
        }
        if canonical_note is not None:
            metadata["canonical_note"] = canonical_note
        note = run / f"{local_run}.md"
        note.write_text(
            "---\n"
            + yaml.safe_dump(metadata, sort_keys=False)
            + "---\n\n"
            + self._body(
                metadata["title"],
                evidence_path=evidence_path,
                png=png,
                conclusion_id=conclusion_id,
            ),
            encoding="utf-8",
        )
        return note

    def test_json_schemas_are_valid_draft_2020_12(self):
        schema_root = (
            Path(__file__).resolve().parents[1]
            / "functions"
            / "experiment_records"
            / "schemas"
        )
        for schema_path in schema_root.glob("*.json"):
            Draft202012Validator.check_schema(
                json.loads(schema_path.read_text(encoding="utf-8"))
            )

    def test_valid_canonical_note_and_evidence_bundle(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            note = self._create_note(Path(tmpdir))

            self.assertEqual(validate_experiment_note(note), ())

    def test_valid_mirror_uses_canonical_manifest_and_svg(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            canonical_run = "260715_mag_test_r1_opaque"
            mirror_run = "260715_mag_test_r1_optoplate"
            canonical = self._create_note(
                root,
                local_run=canonical_run,
                run_ids=[canonical_run, mirror_run],
            )
            mirror = self._create_note(
                root,
                local_run=mirror_run,
                canonical_run=canonical_run,
                run_ids=[canonical_run, mirror_run],
                note_role="mirror",
                canonical_note=f"../{canonical_run}/{canonical.name}",
                evidence_manifest=f"../{canonical_run}/evidence/manifest.yaml",
                evidence_path=f"../{canonical_run}/evidence/F01.svg",
            )

            self.assertEqual(validate_experiment_note(canonical), ())
            self.assertEqual(validate_experiment_note(mirror), ())

    def test_missing_canonical_note_is_reported_for_mirror(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            canonical_run = "260715_mag_test_r1_opaque"
            mirror_run = "260715_mag_test_r1_optoplate"
            mirror = self._create_note(
                root,
                local_run=mirror_run,
                canonical_run=canonical_run,
                run_ids=[canonical_run, mirror_run],
                note_role="mirror",
                canonical_note=f"../{canonical_run}/{canonical_run}.md",
            )

            codes = {issue.code for issue in validate_experiment_note(mirror)}

            self.assertIn("missing-canonical-note", codes)

    def test_mirror_metadata_must_match_canonical_record(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            canonical_run = "260715_mag_test_r1_opaque"
            mirror_run = "260715_mag_test_r1_optoplate"
            canonical = self._create_note(
                root,
                local_run=canonical_run,
                run_ids=[canonical_run, mirror_run],
            )
            mirror = self._create_note(
                root,
                local_run=mirror_run,
                canonical_run=canonical_run,
                run_ids=[canonical_run, mirror_run],
                note_role="mirror",
                canonical_note=f"../{canonical_run}/{canonical.name}",
                evidence_manifest=f"../{canonical_run}/evidence/manifest.yaml",
                evidence_path=f"../{canonical_run}/evidence/F01.svg",
            )
            text = mirror.read_text(encoding="utf-8")
            metadata = yaml.safe_load(text.split("---", 2)[1])
            body = text.split("---", 2)[2]
            metadata["review_status"] = "reviewed"
            mirror.write_text(
                "---\n"
                + yaml.safe_dump(metadata, sort_keys=False)
                + "---"
                + body,
                encoding="utf-8",
            )

            codes = {issue.code for issue in validate_experiment_note(mirror)}

            self.assertIn("mirror-metadata", codes)

    def test_invalid_hash_png_and_missing_conclusion_are_reported(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            note = self._create_note(
                Path(tmpdir),
                png=True,
                conclusion_id="C02",
            )
            plate_setup = note.parent / "plate_setup.xlsx"
            plate_setup.write_bytes(b"changed after summary generation")

            codes = {issue.code for issue in validate_experiment_note(note)}

            self.assertIn("plate-setup-hash", codes)
            self.assertIn("png-evidence", codes)
            self.assertIn("missing-conclusion", codes)
            self.assertIn("missing-evidence-embed", codes)

    def test_schema_only_mode_skips_missing_linked_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            note = self._create_note(Path(tmpdir))
            (note.parent / "plate_setup.xlsx").unlink()
            (note.parent / "evidence" / "manifest.yaml").unlink()

            issues = validate_experiment_note(note, check_files=False)

            self.assertNotIn(
                "missing-plate-setup",
                {issue.code for issue in issues},
            )
            self.assertNotIn(
                "missing-evidence-manifest",
                {issue.code for issue in issues},
            )


if __name__ == "__main__":
    unittest.main()
