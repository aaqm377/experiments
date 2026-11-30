from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import yaml

from functions.experiment_records.record_completion import record_gaps
from functions.experiment_records.record_editor import (
    CURATED_END_MARKER,
    CURATED_START_MARKER,
    RecordEditConflictError,
    RecordEditError,
    RecordEntry,
    RecordField,
    RecordUpdate,
    load_experiment_record,
    merge_conclusion_evidence,
    new_record_entry,
    plan_record_update,
    write_record_update,
)
from functions.experiment_records.manual_evidence import (
    ManualEvidenceError,
    list_downloaded_svgs,
    list_plot_iteration_svgs,
    plan_manual_svg_evidence,
    plan_plot_iteration_evidence,
    write_manual_svg_evidence,
)
from functions.experiment_records.research_records import (
    plan_research_record,
    write_research_record,
)
from functions.experiment_records.validation import validate_experiment_note_text


class ExperimentRecordEditorTests(unittest.TestCase):
    def _record(self, root: Path, name: str = "260804_mag_test_r3") -> Path:
        run = root / name
        run.mkdir()
        (run / "plate_setup.xlsx").write_bytes(b"plate setup")
        write_research_record(plan_research_record(run))
        return run / f"{name}.md"

    @staticmethod
    def _downloaded_svg(run: Path) -> Path:
        path = run / "results" / "svg" / "lum_graphs" / "01_signal_per_condition.svg"
        path.parent.mkdir(parents=True)
        path.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg"><text>Signal</text></svg>',
            encoding="utf-8",
        )
        return path

    @staticmethod
    def _saved_iteration(run: Path) -> Path:
        artifact = (
            run
            / "results"
            / "plot_iterations"
            / "lum_graphs"
            / "01_signal_per_condition"
            / "b-test-baseline"
            / "01_signal_per_condition_v1.svg"
        )
        artifact.parent.mkdir(parents=True)
        artifact.write_text(
            '<svg xmlns="http://www.w3.org/2000/svg"><text>Adjusted</text></svg>',
            encoding="utf-8",
        )
        artifact_hash = hashlib.sha256(artifact.read_bytes()).hexdigest()
        sidecar = artifact.with_suffix(".json")
        sidecar.write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "run_id": run.name,
                    "output_stem": "lum_graphs",
                    "plot_key": "01_signal_per_condition",
                    "baseline_id": "b-test-baseline",
                    "iteration": "v1",
                    "source": {
                        "transform_fingerprint": "transformed-data-hash",
                        "master_config_sha256": "config-hash",
                        "plot_index_sha256": "plot-index-hash",
                    },
                    "overrides": {"ylim": "auto", "included_conditions": ["condition-a"]},
                    "artifact_sha256": artifact_hash,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        return artifact

    @staticmethod
    def _observation() -> RecordEntry:
        return RecordEntry(
            id="O01",
            section="Results",
            title="Initial light response",
            fields=(
                RecordField("Observation", "Signal increased after illumination."),
                RecordField("Source", "F01"),
                RecordField("Context", "Initial readout"),
                RecordField("Status", "recorded"),
            ),
        )

    def test_loads_canonical_record_and_lists_visible_templates(self):
        with tempfile.TemporaryDirectory() as temporary:
            note = self._record(Path(temporary))

            record = load_experiment_record(note)

            self.assertFalse(record.is_mirror)
            self.assertEqual(record.canonical_run, "260804_mag_test_r3")
            self.assertEqual(record.entries_for("Results")[0].id, "O01")
            self.assertEqual(record.entries_for("Results")[0].status, "template")
            self.assertEqual(record.figures, ())
            self.assertFalse(record.section("Plate setup").editable)

    def test_completion_counts_required_and_started_entries_only(self):
        with tempfile.TemporaryDirectory() as temporary:
            note = self._record(Path(temporary))
            contents = note.read_text(encoding="utf-8")
            contents = contents.replace("## Goal\n\n_Not recorded._",
                                        "## Goal\n\n**Objective (original wording):**\n\nreader. Compare the conditions.")
            contents = contents.replace("- **Primary outcome:** _Not recorded._",
                                        "- **Primary outcome:** Measure the difference between the conditions.")
            contents = contents.replace("### C01 — _Short claim_",
                                        "### C01 — Qualitative comparison")
            contents = contents.replace("- **Confidence:** _Not recorded._", "- **Confidence:** reviewed")
            contents = contents.replace("- **Claim:** _Not recorded._", "- **Claim:** Results remain inconclusive.")
            note.write_text(contents, encoding="utf-8")
            gaps = {gap.section: gap for gap in record_gaps(load_experiment_record(note))}
            self.assertEqual(gaps["Goal"].fields, ("Objective",))
            self.assertNotIn("Primary outcome", gaps["Success criteria"].fields)
            self.assertEqual(gaps["Conclusions"].entry_id, "C01")
            self.assertEqual(gaps["Conclusions"].fields, ("Evidence", "Confidence", "Status"))
            self.assertEqual(gaps["Results"].entry_id, "O01")
            self.assertNotIn("Alternative hypotheses", gaps)
            self.assertNotIn("Sources", gaps)
            self.assertNotIn("Rationale", gaps)

    def test_saving_first_observation_preserves_legacy_results_and_generated_gallery(self):
        with tempfile.TemporaryDirectory() as temporary:
            note = self._record(Path(temporary))
            original = note.read_text(encoding="utf-8")
            start = original.index("## Results\n")
            curated = original.index("### Curated evidence", start)
            prefix = "Legacy results and [analysis notes](notes.md)."
            note.write_text(original[:start] + f"## Results\n\n{prefix}\n\n" + original[curated:], encoding="utf-8")
            record = load_experiment_record(note)
            self.assertFalse(record.entries_for("Results"))

            observation = new_record_entry("Results")
            plan = plan_record_update(record, RecordUpdate(entries_by_section={"Results": (observation,)}))
            self.assertTrue(plan.valid)
            self.assertIn(prefix + "\n\n### O01", plan.text)
            self.assertIn(original[curated:original.index("## Conclusions", curated)].strip(), plan.text)
            write_record_update(plan)
            self.assertIn(prefix, load_experiment_record(note).section("Results").content)

    def test_mirror_resolves_to_its_canonical_edit_target(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            canonical = self._record(root)
            mirror_run = root / "260805_mag_test_r4"
            mirror_run.mkdir()
            (mirror_run / "plate_setup.xlsx").write_bytes(b"plate setup")
            text = canonical.read_text(encoding="utf-8")
            lines = text.splitlines()
            closing = lines.index("---", 1)
            metadata = yaml.safe_load("\n".join(lines[1:closing]))
            metadata.update(
                {
                    "note_role": "mirror",
                    "local_run": mirror_run.name,
                    "canonical_run": canonical.parent.name,
                    "run_ids": [canonical.parent.name, mirror_run.name],
                    "canonical_note": f"../{canonical.parent.name}/{canonical.name}",
                    "evidence_manifest": f"../{canonical.parent.name}/evidence/manifest.yaml",
                }
            )
            mirror = mirror_run / f"{mirror_run.name}.md"
            mirror.write_text(
                "---\n"
                + yaml.safe_dump(metadata, sort_keys=False)
                + "---\n\n"
                + "\n".join(lines[closing + 1 :]).lstrip("\n"),
                encoding="utf-8",
            )

            record = load_experiment_record(mirror)

            self.assertTrue(record.is_mirror)
            self.assertEqual(record.requested_note_path, mirror.resolve())
            self.assertEqual(record.canonical_note_path, canonical.resolve())

    def test_plans_narrative_edit_without_writing_then_saves_atomically(self):
        with tempfile.TemporaryDirectory() as temporary:
            note = self._record(Path(temporary))
            record = load_experiment_record(note)

            plan = plan_record_update(
                record,
                RecordUpdate(text_by_section={"Goal": "Measure the Mag response."}),
            )

            self.assertTrue(plan.changed)
            self.assertTrue(plan.valid)
            self.assertIn("Measure the Mag response.", plan.diff_text)
            self.assertNotIn("Measure the Mag response.", note.read_text(encoding="utf-8"))
            self.assertEqual(write_record_update(plan), note.resolve())
            self.assertIn("Measure the Mag response.", note.read_text(encoding="utf-8"))

    def test_structured_results_edit_preserves_generated_evidence_gallery(self):
        with tempfile.TemporaryDirectory() as temporary:
            note = self._record(Path(temporary))
            record = load_experiment_record(note)
            before = record.section("Results").content

            plan = plan_record_update(
                record,
                RecordUpdate(entries_by_section={"Results": (self._observation(),)}),
            )

            self.assertTrue(plan.valid)
            self.assertIn(CURATED_START_MARKER, plan.text)
            self.assertIn(CURATED_END_MARKER, plan.text)
            self.assertIn("### Curated evidence", plan.text)
            self.assertIn(CURATED_START_MARKER, before)
            write_record_update(plan)
            saved = note.read_text(encoding="utf-8")
            self.assertIn("### O01 — Initial light response", saved)
            self.assertIn(CURATED_START_MARKER, saved)

    def test_results_editor_ignores_curated_figure_headings(self):
        with tempfile.TemporaryDirectory() as temporary:
            note = self._record(Path(temporary))
            note.write_text(
                note.read_text(encoding="utf-8").replace(
                    CURATED_START_MARKER,
                    CURATED_START_MARKER
                    + "\n\n### F01 — Generated evidence figure\n\n![Figure](evidence/F01.svg)",
                    1,
                ),
                encoding="utf-8",
            )

            record = load_experiment_record(note)
            result_ids = [entry.id for entry in record.entries_for("Results")]
            plan = plan_record_update(
                record,
                RecordUpdate(entries_by_section={"Results": (self._observation(),)}),
            )

            self.assertNotIn("F01", result_ids)
            self.assertTrue(plan.valid)
            self.assertIn("### F01 — Generated evidence figure", plan.text)

    def test_rejects_generated_section_edits_and_invalid_entries(self):
        with tempfile.TemporaryDirectory() as temporary:
            record = load_experiment_record(self._record(Path(temporary)))

            with self.assertRaisesRegex(RecordEditError, "not an editable narrative"):
                plan_record_update(
                    record,
                    RecordUpdate(text_by_section={"Plate setup": "Manual change"}),
                )
            with self.assertRaisesRegex(RecordEditError, "missing required fields"):
                plan_record_update(
                    record,
                    RecordUpdate(
                        entries_by_section={
                            "Conclusions": (
                                RecordEntry(
                                    id="C01",
                                    section="Conclusions",
                                    title="Incomplete claim",
                                    fields=(RecordField("Claim", "A claim"),),
                                ),
                            )
                        }
                    ),
                )

    def test_rejects_save_when_source_changed_after_preflight(self):
        with tempfile.TemporaryDirectory() as temporary:
            note = self._record(Path(temporary))
            plan = plan_record_update(
                load_experiment_record(note),
                RecordUpdate(text_by_section={"Rationale": "Initial rationale."}),
            )
            note.write_text(note.read_text(encoding="utf-8") + "\nExternal edit.\n", encoding="utf-8")

            with self.assertRaisesRegex(RecordEditConflictError, "changed after it was loaded"):
                write_record_update(plan)

    def test_inherited_validation_warning_does_not_block_unrelated_edit(self):
        with tempfile.TemporaryDirectory() as temporary:
            note = self._record(Path(temporary))
            note.write_text(
                note.read_text(encoding="utf-8") + "\n![Legacy SVG](missing.svg)\n",
                encoding="utf-8",
            )
            record = load_experiment_record(note)

            plan = plan_record_update(
                record,
                RecordUpdate(text_by_section={"Goal": "A revised goal."}),
            )

            self.assertTrue(record.validation_issues)
            self.assertTrue(plan.validation_issues)
            self.assertEqual(plan.blocking_issues, ())
            self.assertTrue(plan.valid)

    def test_text_validation_uses_candidate_text_without_writing(self):
        with tempfile.TemporaryDirectory() as temporary:
            note = self._record(Path(temporary))
            text = note.read_text(encoding="utf-8").replace(
                "note_role: canonical", "note_role: invalid"
            )

            issues = validate_experiment_note_text(
                text,
                note_path=note,
                check_files=False,
            )

            self.assertTrue(any(issue.code == "schema" for issue in issues))
            self.assertIn("note_role: canonical", note.read_text(encoding="utf-8"))

    def test_new_entry_uses_the_next_section_identifier_and_template_fields(self):
        entry = new_record_entry("Conclusions", ("C01", "C03", "O02"))

        self.assertEqual(entry.id, "C04")
        self.assertEqual(entry.section, "Conclusions")
        self.assertEqual(
            [field.name for field in entry.fields],
            ["Claim", "Evidence", "Confidence", "Status"],
        )
        self.assertEqual(entry.status, "template")

    def test_downloaded_svg_becomes_immutable_fnn_evidence_and_gallery_embed(self):
        with tempfile.TemporaryDirectory() as temporary:
            note = self._record(Path(temporary))
            source = self._downloaded_svg(note.parent)
            record = load_experiment_record(note)

            downloads = list_downloaded_svgs(note.parent)
            self.assertEqual(downloads[0].relative_path, source.relative_to(note.parent))
            plan = plan_manual_svg_evidence(
                record,
                source_run_path=note.parent,
                source_relative_path=downloads[0].relative_path,
                caption="Signal per Condition",
            )

            self.assertEqual(plan.figure_id, "F01")
            self.assertIn("### F01 — Signal per Condition", plan.note_text)
            snapshot = write_manual_svg_evidence(plan)
            manifest = yaml.safe_load((note.parent / "evidence" / "manifest.yaml").read_text())

            self.assertEqual(snapshot, (note.parent / "evidence" / "F01.svg").resolve())
            self.assertEqual(snapshot.read_bytes(), source.read_bytes())
            self.assertEqual(manifest["figures"][0]["source"]["plot_id"], source.stem)
            self.assertEqual(load_experiment_record(note).figures[0].id, "F01")
            with self.assertRaisesRegex(ManualEvidenceError, "already curated"):
                plan_manual_svg_evidence(
                    load_experiment_record(note),
                    source_run_path=note.parent,
                    source_relative_path=downloads[0].relative_path,
                    caption="Signal per Condition",
                )

    def test_saved_plot_iteration_becomes_fnn_with_exact_provenance(self):
        with tempfile.TemporaryDirectory() as temporary:
            note = self._record(Path(temporary))
            artifact = self._saved_iteration(note.parent)
            record = load_experiment_record(note)

            iterations = list_plot_iteration_svgs(note.parent)
            self.assertEqual(len(iterations), 1)
            plan = plan_plot_iteration_evidence(
                record,
                source_run_path=note.parent,
                source=iterations[0],
                caption="Adjusted signal per condition",
            )
            snapshot = write_manual_svg_evidence(plan)
            manifest = yaml.safe_load((note.parent / "evidence" / "manifest.yaml").read_text())
            source = manifest["figures"][0]["source"]

            self.assertEqual(snapshot.read_bytes(), artifact.read_bytes())
            self.assertEqual(source["kind"], "plot_iteration")
            self.assertEqual(source["plot_key"], "01_signal_per_condition")
            self.assertEqual(source["baseline_id"], "b-test-baseline")
            self.assertEqual(source["iteration"], "v1")
            self.assertEqual(source["source_data_fingerprint"], "transformed-data-hash")
            self.assertEqual(source["overrides"], {"ylim": "auto", "included_conditions": ["condition-a"]})
            self.assertFalse(
                validate_experiment_note_text(
                    note.read_text(encoding="utf-8"),
                    note_path=note,
                    check_files=False,
                )
            )
            rendered_note = note.read_text(encoding="utf-8")
            self.assertIn("baseline `b-test-baseline` / `v1`", rendered_note)
            self.assertIn("Source data fingerprint: `transformed-data-hash`", rendered_note)

    def test_saved_iteration_sidecar_must_remain_exact_until_evidence_is_written(self):
        with tempfile.TemporaryDirectory() as temporary:
            note = self._record(Path(temporary))
            self._saved_iteration(note.parent)
            source = list_plot_iteration_svgs(note.parent)[0]
            plan = plan_plot_iteration_evidence(
                load_experiment_record(note),
                source_run_path=note.parent,
                source=source,
                caption="Adjusted signal per condition",
            )
            sidecar = note.parent / source.sidecar_relative_path
            sidecar.write_text(sidecar.read_text(encoding="utf-8") + "\n", encoding="utf-8")

            with self.assertRaisesRegex(ManualEvidenceError, "sidecar changed"):
                write_manual_svg_evidence(plan)

    def test_conclusion_evidence_references_sync_manifest_supports(self):
        with tempfile.TemporaryDirectory() as temporary:
            note = self._record(Path(temporary))
            source = self._downloaded_svg(note.parent)
            evidence_plan = plan_manual_svg_evidence(
                load_experiment_record(note),
                source_run_path=note.parent,
                source_relative_path=source.relative_to(note.parent),
                caption="Signal per Condition",
            )
            write_manual_svg_evidence(evidence_plan)
            record = load_experiment_record(note)
            conclusion = RecordEntry(
                id="C01",
                section="Conclusions",
                title="Signal supports the response",
                fields=(
                    RecordField("Claim", "The response increased."),
                    RecordField("Evidence", "F01"),
                    RecordField("Confidence", "Moderate"),
                    RecordField("Status", "recorded"),
                ),
            )

            plan = plan_record_update(
                record,
                RecordUpdate(entries_by_section={"Conclusions": (conclusion,)}),
            )

            self.assertIsNotNone(plan.manifest_text)
            self.assertIn("- C01", plan.manifest_text or "")
            write_record_update(plan)
            manifest = yaml.safe_load((note.parent / "evidence" / "manifest.yaml").read_text())
            self.assertEqual(manifest["figures"][0]["supports"], ["C01"])

    def test_conclusion_evidence_rejects_unknown_figure_id(self):
        with tempfile.TemporaryDirectory() as temporary:
            record = load_experiment_record(self._record(Path(temporary)))
            conclusion = RecordEntry(
                id="C01",
                section="Conclusions",
                title="Unverified claim",
                fields=(
                    RecordField("Claim", "The response increased."),
                    RecordField("Evidence", "F99"),
                    RecordField("Confidence", "Low"),
                    RecordField("Status", "template"),
                ),
            )

            with self.assertRaisesRegex(RecordEditError, "not in the curated manifest"):
                plan_record_update(
                    record,
                    RecordUpdate(entries_by_section={"Conclusions": (conclusion,)}),
                )

    def test_conclusion_figure_selection_retains_nonfigure_evidence_context(self):
        self.assertEqual(
            merge_conclusion_evidence(
                "O02; F01; fivefold response at 0.00 h",
                ("F02",),
            ),
            "F02; O02; fivefold response at 0.00 h",
        )


if __name__ == "__main__":
    unittest.main()
