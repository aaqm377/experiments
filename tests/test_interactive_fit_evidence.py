from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

import yaml

from functions.experiment_records.interactive_fit_evidence import (
    export_interactive_fit,
    fit_legend_annotation,
    list_interactive_fit_exports,
    list_interactive_fit_records,
    list_interactive_fit_svgs,
)
from functions.experiment_records.manual_evidence import (
    plan_interactive_fit_evidence,
    write_manual_svg_evidence,
)
from functions.experiment_records.record_editor import load_experiment_record
from functions.experiment_records.research_records import (
    plan_research_record,
    write_research_record,
)


class InteractiveFitEvidenceTests(unittest.TestCase):
    def _run_with_fit(self, root: Path) -> tuple[Path, Path]:
        run = root / "260821_interactive_fit_evidence_r1"
        run.mkdir()
        (run / "plate_setup.xlsx").write_bytes(b"plate setup")
        write_research_record(plan_research_record(run))
        fit_path = run / "results" / "interactive_fits" / "IF01.json"
        fit_path.parent.mkdir(parents=True)
        payload = {
            "schema_version": 1,
            "id": "IF01",
            "created_at": "2026-08-21T20:00:00+00:00",
            "run_id": run.name,
            "kind": "interactive_curve_fit",
            "source": {
                "condition_id": "condition A\n20 uM inducer",
                "aggregate_column": "mean_signal",
                "replicate_column": "signal",
                "std_column": "std_signal",
                "workbook": "results/final_data.xlsx",
            },
            "selection": {
                "requested_range": [1.0, 2.0],
                "timepoints": [1.0, 1.5, 2.0],
                "aggregate_values": [2.0, 3.0, 4.0],
                "standard_deviations": [0.2, 0.25, 0.3],
            },
            "data_fingerprint": "saved-data-fingerprint",
            "model": {
                "id": "linear",
                "equation": "y = m * x + b",
                "parameters": {
                    "m": {"estimate": 2.0, "standard_error": 0.1},
                    "b": {"estimate": 0.0, "standard_error": 0.2},
                },
            },
            "diagnostics": {"rmse": 0.1, "MASE": 0.05, "r_squared": 0.98, "n_points": 3},
            "curve": {
                "timepoints": [1.0, 1.5, 2.0],
                "values": [2.0, 3.0, 4.0],
            },
            "chart_settings": {
                "title": "Saved fit — condition A",
                "x_axis": "Elapsed time (h)",
                "y_axis": "mean_signal",
                "height": 500,
            },
            "rationale": "Evidence-export test only.",
            "provenance": {},
        }
        fit_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        return run, fit_path

    def test_legend_annotation_includes_equation_diagnostics_and_parameters(self):
        with tempfile.TemporaryDirectory() as temporary:
            run, _ = self._run_with_fit(Path(temporary))
            payload = list_interactive_fit_records(run)[0].payload

            annotation = fit_legend_annotation(payload)

            self.assertIn("y = m * x + b", annotation)
            self.assertIn("R² = 0.98", annotation)
            self.assertIn("MASE", annotation)
            self.assertIn("m = 2 ± 0.1", annotation)
            self.assertIn("b = 0 ± 0.2", annotation)

    def test_exports_saved_record_as_verified_svg_and_png_without_mutating_it(self):
        with tempfile.TemporaryDirectory() as temporary:
            run, fit_path = self._run_with_fit(Path(temporary))
            original = fit_path.read_bytes()
            records = list_interactive_fit_records(run)

            svg = export_interactive_fit(run, records[0], output_format="svg")
            png = export_interactive_fit(run, records[0], output_format="png")

            self.assertEqual(svg.relative_path.name, "IF01.svg")
            self.assertEqual(png.relative_path.name, "IF01.png")
            self.assertEqual(fit_path.read_bytes(), original)
            self.assertTrue((run / svg.relative_path).is_file())
            self.assertTrue((run / png.relative_path).is_file())
            root = ElementTree.parse(run / svg.relative_path).getroot()
            self.assertTrue(root.findall('.//{http://www.w3.org/2000/svg}text'))
            self.assertEqual(len(list_interactive_fit_exports(run)), 2)
            verified_svg = list_interactive_fit_svgs(run)
            self.assertEqual(len(verified_svg), 1)
            self.assertEqual(verified_svg[0].fit_id, "IF01")
            self.assertEqual(verified_svg[0].data_fingerprint, "saved-data-fingerprint")

            repeated = export_interactive_fit(run, records[0], output_format="svg")
            self.assertEqual(repeated.artifact_sha256, svg.artifact_sha256)

    def test_verified_svg_promotes_to_fnn_with_fit_provenance(self):
        with tempfile.TemporaryDirectory() as temporary:
            run, _ = self._run_with_fit(Path(temporary))
            record = list_interactive_fit_records(run)[0]
            export_interactive_fit(run, record, output_format="svg")
            source = list_interactive_fit_svgs(run)[0]

            plan = plan_interactive_fit_evidence(
                load_experiment_record(run),
                source_run_path=run,
                source=source,
                caption="Interactive linear fit for condition A",
            )
            snapshot = write_manual_svg_evidence(plan)
            manifest = yaml.safe_load((run / "evidence" / "manifest.yaml").read_text())
            source_metadata = manifest["figures"][0]["source"]

            self.assertEqual(snapshot.name, "F01.svg")
            self.assertEqual(source_metadata["kind"], "interactive_fit")
            self.assertEqual(source_metadata["fit_id"], "IF01")
            self.assertEqual(source_metadata["model_id"], "linear")
            self.assertEqual(source_metadata["data_fingerprint"], "saved-data-fingerprint")
            note = (run / f"{run.name}.md").read_text(encoding="utf-8")
            self.assertIn("Interactive-fit source: `IF01`", note)

    def test_export_is_not_evidence_eligible_if_its_fit_record_changes(self):
        with tempfile.TemporaryDirectory() as temporary:
            run, fit_path = self._run_with_fit(Path(temporary))
            record = list_interactive_fit_records(run)[0]
            export_interactive_fit(run, record, output_format="svg")

            fit_path.write_text(
                fit_path.read_text(encoding="utf-8") + "\n",
                encoding="utf-8",
            )

            self.assertEqual(list_interactive_fit_exports(run), ())
            self.assertEqual(list_interactive_fit_svgs(run), ())


    def test_revision_exports_preserve_original_evidence_and_exact_sources(self):
        with tempfile.TemporaryDirectory() as temporary:
            run, original = self._run_with_fit(Path(temporary))
            record = list_interactive_fit_records(run)[0]
            first_export = export_interactive_fit(run, record, output_format="svg")
            source = list_interactive_fit_svgs(run)[0]
            snapshot = write_manual_svg_evidence(plan_interactive_fit_evidence(
                load_experiment_record(run), source_run_path=run, source=source, caption="Original fit"))
            evidence_before = snapshot.read_bytes()
            fit_before = original.read_bytes()
            revised = dict(record.payload)
            revised.update(revision=2, rationale="Updated fit")
            revision_path = original.with_name("IF01.v2.json")
            revision_path.write_text(json.dumps(revised))
            latest = list_interactive_fit_records(run)[0]
            second_export = export_interactive_fit(run, latest, output_format="svg")
            self.assertEqual(second_export.relative_path.name, "IF01.v2.svg")
            self.assertEqual(export_interactive_fit(run, latest, output_format="svg"), second_export)
            self.assertEqual(export_interactive_fit(run, record, output_format="svg"), first_export)
            self.assertEqual(len(list_interactive_fit_svgs(run)), 2)
            self.assertEqual(original.read_bytes(), fit_before)
            self.assertEqual(snapshot.read_bytes(), evidence_before)
            original_svg = next(item for item in list_interactive_fit_svgs(run) if item.relative_path.name == "IF01.svg")
            self.assertEqual(original_svg.record_sha256, record.record_sha256)
            self.assertEqual(original_svg.record_relative_path, record.relative_path)

    def test_bad_revision_filenames_and_payload_versions_are_not_listed(self):
        with tempfile.TemporaryDirectory() as temporary:
            run, original = self._run_with_fit(Path(temporary))
            payload = json.loads(original.read_text())
            for name, revision in (("IF01.v0.json", 0), ("IF01.v1.json", 1),
                                   ("IF01.v2.json", 3), ("IF02.v2.json", 2),
                                   ("IF01.v3.json", True)):
                original.with_name(name).write_text(json.dumps({**payload, "revision": revision}))
            self.assertEqual([item.relative_path.name for item in list_interactive_fit_records(run, include_history=True)], ["IF01.json"])

    def test_historical_preview_uses_only_saved_observations_and_curve(self):
        from functions.main_hub.views.interactive_curve_fit import build_saved_fit_figure
        with tempfile.TemporaryDirectory() as temporary:
            run, _ = self._run_with_fit(Path(temporary))
            record = list_interactive_fit_records(run)[0]
            figure = build_saved_fit_figure(record)
            self.assertEqual(tuple(figure.data[0].x), tuple(record.payload["selection"]["timepoints"]))
            self.assertEqual(tuple(figure.data[0].y), tuple(record.payload["selection"]["aggregate_values"]))
            self.assertEqual(tuple(figure.data[1].y), tuple(record.payload["curve"]["values"]))
            self.assertIn("historical snapshot", figure.layout.title.text)
            self.assertFalse((run / "results" / "final_data.xlsx").exists())


if __name__ == "__main__":
    unittest.main()
