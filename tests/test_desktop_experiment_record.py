"""Native record requests exercise the same canonical files as Marimo."""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import yaml

from desktop.record_engine import RecordSession
from functions.experiment_records.record_editor import RecordEditError
from functions.experiment_records.research_records import (
    CURATED_START_MARKER,
    plan_research_record,
    write_research_record,
)


class DesktopExperimentRecordTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        workspace = Path(temp.name).resolve()
        self.run = workspace / "experiment_data" / "261120_record_smoke_r1"
        self.run.mkdir(parents=True)
        (self.run / "plate_setup.xlsx").write_bytes(b"plate setup")
        write_research_record(plan_research_record(self.run))
        self.note = self.run / f"{self.run.name}.md"
        self.manifest = self.run / "evidence" / "manifest.yaml"
        self.session = RecordSession(workspace)

    def record(self, action, document=None, **values):
        if document is not None:
            values["revision"] = document["revision"]
        return self.session.handle(self.run, {"action": action, **values})

    def test_review_rejects_unconfirmed_and_stale_manifest_saves(self):
        original = self.note.read_text()
        document = self.record("load")["document"]
        changes = {"texts": {"Goal": "Native record smoke test."}}
        review = self.record("review", document, changes=changes)["review"]
        self.assertIn("+Native record smoke test.", review["diff"])
        self.assertEqual(self.note.read_text(), original)
        with self.assertRaisesRegex(RecordEditError, "Review and confirm"):
            self.record("save", document, token=review["token"], confirmed=False)
        self.manifest.write_text(self.manifest.read_text() + "\n# Updated outside the app\n")
        with self.assertRaisesRegex(RecordEditError, "changed on disk"):
            self.record("save", document, token=review["token"], confirmed=True)
        self.assertEqual(self.note.read_text(), original)
        document = self.record("load")["document"]
        review = self.record("review", document, changes=changes)["review"]
        saved = self.record("save", document, token=review["token"], confirmed=True)["document"]
        self.assertNotEqual(saved["revision"], document["revision"])
        self.assertIn("Native record smoke test.", self.note.read_text())
        with self.assertRaisesRegex(RecordEditError, "Review and confirm"):
            self.record("save", saved, token=review["token"], confirmed=True)

    def test_curate_then_link_evidence_without_turning_figures_into_observations(self):
        svg = self.run / "results" / "svg" / "01_fixture.svg"
        svg.parent.mkdir(parents=True)
        svg.write_text('<svg xmlns="http://www.w3.org/2000/svg"><text>Fixture</text></svg>')
        document = self.record("load")["document"]
        curated = self.record("curate", document, source=document["sources"][0]["id"], caption="Fixture figure")
        document = curated["document"]
        figure = document["figures"][0]
        self.assertEqual(figure["id"], "F01")
        self.assertEqual(Path(figure["path"]).read_bytes(), svg.read_bytes())

        results = next(section["entries"] for section in document["sections"] if section["name"] == "Results")
        self.assertEqual([entry["id"] for entry in results], ["O01"])
        added = self.record("new_entry", document, section="Results", existingIDs=["O01"])["entry"]
        self.assertEqual("O02", added["id"])
        result = deepcopy(results[0])
        result["title"] = "Fixture observation"
        next(field for field in result["fields"] if field["name"] == "Source")["value"] = "F01"
        conclusion = next(section["entries"][0] for section in document["sections"] if section["name"] == "Conclusions")
        conclusion["evidence"] = {"details": "Qualitative comparison", "figureIDs": ["F01"]}
        changes = {"entries": {"Results": [result, added], "Conclusions": [conclusion]}}
        review = self.record("review", document, changes=changes)["review"]
        self.assertTrue(review["token"])
        self.assertIn("+### O01 — Fixture observation", review["diff"])
        saved = self.record("save", document, token=review["token"], confirmed=True)["document"]
        self.assertEqual(saved["figures"][0]["supports"], ("C01",))
        self.assertEqual(yaml.safe_load(self.manifest.read_text())["figures"][0]["supports"], ["C01"])
        self.assertIn("F01; Qualitative comparison", self.note.read_text())
        self.assertEqual(self.note.read_text().count(CURATED_START_MARKER), 1)

    def test_invalid_updates_do_not_produce_save_tokens(self):
        document = self.record("load")["document"]
        result = next(section["entries"][0] for section in document["sections"] if section["name"] == "Results")
        result["id"] = "F01"
        with self.assertRaisesRegex(RecordEditError, "Results entries must start with O"):
            self.record("review", document, changes={"entries": {"Results": [result]}})
        with self.assertRaisesRegex(RecordEditError, "not an editable narrative"):
            self.record("review", document, changes={"texts": {"Plate setup": "fixture"}})
