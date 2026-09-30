from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

import pandas as pd

from functions.main_hub.interactive_curve_fit import (
    calculate_curve_fit,
    load_curve_fit_catalog,
    load_curve_fit_series,
    snap_curve_fit_time_selection,
)
from functions.main_hub.interactive_fit_records import (
    InteractiveFitRecordError,
    save_interactive_fit_record,
)
from functions.experiment_records.interactive_fit_evidence import list_interactive_fit_records
from functions.main_hub.interactive_fit_reload import interactive_fit_defaults, interactive_fit_reload_notice, restored_fit_computation


class InteractiveFitRecordTests(unittest.TestCase):
    def _write_time_series(self, run: Path) -> None:
        results = run / "results"
        results.mkdir(parents=True)
        grouped = pd.DataFrame(
            {
                "time": [0.0, 1.0, 2.0],
                "unique_label": ["control\nreporter"] * 3,
                "mean_signal": [2.0, 4.0, 6.0],
                "std_signal": [0.1, 0.2, 0.3],
            }
        )
        final = pd.DataFrame(
            {
                "time": [0.0, 1.0, 2.0],
                "unique_label": ["control\nreporter"] * 3,
                "signal": [2.0, 4.0, 6.0],
            }
        )
        with pd.ExcelWriter(results / "final_data.xlsx") as writer:
            grouped.to_excel(writer, sheet_name="grouped_df", index=False)
            final.to_excel(writer, sheet_name="final_combined_df", index=False)
        (run / "master_config.yaml").write_text("plotting: {}\n", encoding="utf-8")

    def _calculation(self, run: Path):
        catalog = load_curve_fit_catalog(run)
        output_id = "time:mean_signal"
        series = load_curve_fit_series(
            catalog,
            condition_id="control\nreporter",
            output_id=output_id,
        )
        selection = snap_curve_fit_time_selection(series, (1.0, 2.0))
        computation = calculate_curve_fit(
            series,
            selection,
            fit_family="linear",
            rationale="The post-transition interval is the relevant linear response.",
        )
        self.assertTrue(computation.succeeded)
        return catalog, selection, computation

    def test_save_creates_self_describing_immutable_if_records(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            run = Path(temp_dir) / "260821_interactive_fit_r1"
            self._write_time_series(run)
            workbook = run / "results" / "final_data.xlsx"
            config = run / "master_config.yaml"
            workbook_before = workbook.read_bytes()
            config_before = config.read_bytes()
            catalog, selection, computation = self._calculation(run)

            first = save_interactive_fit_record(catalog, computation, selection)
            first_text = first.path.read_text(encoding="utf-8")
            second = save_interactive_fit_record(catalog, computation, selection)

            self.assertEqual(first.id, "IF01")
            self.assertEqual(second.id, "IF02")
            self.assertEqual(
                first.path,
                (run / "results" / "interactive_fits" / "IF01.json").resolve(),
            )
            self.assertEqual(first_text, first.path.read_text(encoding="utf-8"))
            self.assertEqual(workbook.read_bytes(), workbook_before)
            self.assertEqual(config.read_bytes(), config_before)

            payload = json.loads(first_text)
            self.assertEqual(payload["id"], "IF01")
            self.assertEqual(payload["run_id"], run.name)
            self.assertEqual(payload["source"]["condition_id"], "control\nreporter")
            self.assertEqual(payload["source"]["aggregate_column"], "mean_signal")
            self.assertEqual(payload["selection"]["timepoints"], [1.0, 2.0])
            self.assertEqual(payload["selection"]["aggregate_values"], [4.0, 6.0])
            self.assertEqual(payload["model"]["id"], "linear")
            self.assertIn("m", payload["model"]["parameters"])
            self.assertEqual(payload["diagnostics"]["n_points"], 2)
            self.assertEqual(
                payload["rationale"],
                "The post-transition interval is the relevant linear response.",
            )
            self.assertTrue(payload["data_fingerprint"])
            self.assertEqual(
                payload["source"]["workbook_sha256"],
                hashlib.sha256(workbook_before).hexdigest(),
            )
            self.assertEqual(
                payload["provenance"]["master_config"]["sha256"],
                hashlib.sha256(config_before).hexdigest(),
            )
            self.assertEqual(payload["chart_settings"]["renderer"], "plotly")
            self.assertIn("git_commit", payload["provenance"]["code"])

    def test_save_rejects_a_calculation_when_the_selection_changed(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            run = Path(temp_dir) / "260821_interactive_fit_changed_r1"
            self._write_time_series(run)
            catalog, selection, computation = self._calculation(run)
            changed_selection = type(selection)(
                requested_range=(0.0, 2.0),
                timepoints=(0.0, 1.0, 2.0),
            )

            with self.assertRaisesRegex(InteractiveFitRecordError, "changed after calculation"):
                save_interactive_fit_record(catalog, computation, changed_selection)

            self.assertFalse((run / "results" / "interactive_fits").exists())

    def test_update_preserves_id_original_and_revision_lineage(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / "260930_fit_revision_r1"
            self._write_time_series(run)
            catalog, selection, computation = self._calculation(run)
            first = save_interactive_fit_record(catalog, computation, selection)
            original = first.path.read_bytes()
            record = list_interactive_fit_records(run)[0]
            second = save_interactive_fit_record(catalog, replace(computation, rationale="Revised rationale"), selection, update_record=record)
            self.assertEqual(second.id, first.id)
            self.assertEqual(second.path.name, "IF01.v2.json")
            self.assertEqual(first.path.read_bytes(), original)
            self.assertEqual(second.payload["revises"]["sha256"], record.record_sha256)
            self.assertEqual(list_interactive_fit_records(run)[0].revision, 2)
            self.assertEqual([item.revision for item in list_interactive_fit_records(run, include_history=True)], [1, 2])
            next_fit = save_interactive_fit_record(catalog, computation, selection)
            self.assertEqual(next_fit.id, "IF02")
            with self.assertRaisesRegex(InteractiveFitRecordError, "newer revision"):
                save_interactive_fit_record(catalog, computation, selection, update_record=record)

    def test_concurrent_updates_only_save_one_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / "260930_fit_conflict_r1"
            self._write_time_series(run)
            catalog, selection, computation = self._calculation(run)
            save_interactive_fit_record(catalog, computation, selection)
            record = list_interactive_fit_records(run)[0]
            def update(_):
                try:
                    return save_interactive_fit_record(catalog, computation, selection, update_record=record)
                except InteractiveFitRecordError:
                    return None
            with ThreadPoolExecutor(max_workers=3) as pool:
                results = list(pool.map(update, range(3)))
            self.assertEqual(sum(item is not None for item in results), 1)
            self.assertEqual(len(list_interactive_fit_records(run, include_history=True)), 2)

    def test_reload_restores_exact_result_and_invalidates_changed_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / "260930_fit_reload_r1"
            self._write_time_series(run)
            catalog, selection, computation = self._calculation(run)
            save_interactive_fit_record(catalog, computation, selection)
            record = list_interactive_fit_records(run)[0]
            defaults = interactive_fit_defaults(record)
            self.assertEqual(defaults["range"], (1.0, 2.0))
            self.assertEqual(defaults["fit_family"], "linear")
            self.assertEqual(defaults["rationale"], computation.rationale)
            series = load_curve_fit_series(catalog, condition_id=computation.condition_id, output_id=computation.output_id)
            restored = restored_fit_computation(record, catalog, series, selection, fit_family="linear", rationale=computation.rationale)
            self.assertEqual(restored.curve_timepoints, computation.curve_timepoints)
            self.assertEqual(restored.curve_values, computation.curve_values)
            self.assertEqual(restored.fit_result["m"], computation.fit_result["m"])
            for family, rationale, requested in (("logarithmic", computation.rationale, selection),
                                                  ("linear", "Changed note", selection),
                                                  ("linear", computation.rationale, snap_curve_fit_time_selection(series, None))):
                self.assertIsNone(restored_fit_computation(record, catalog, series, requested, fit_family=family, rationale=rationale))

    def test_changed_data_requires_recalculation_and_cannot_save_stale_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / "260930_fit_stale_r1"
            self._write_time_series(run)
            catalog, selection, computation = self._calculation(run)
            saved = save_interactive_fit_record(catalog, computation, selection)
            record = list_interactive_fit_records(run)[0]
            workbook = run / "results" / "final_data.xlsx"
            frames = pd.read_excel(workbook, sheet_name=None)
            frames["grouped_df"].loc[2, "mean_signal"] = 9
            with pd.ExcelWriter(workbook) as writer:
                for name, frame in frames.items():
                    frame.to_excel(writer, sheet_name=name, index=False)
            series = load_curve_fit_series(catalog, condition_id=computation.condition_id, output_id=computation.output_id)
            self.assertIn("workbook has changed", interactive_fit_reload_notice(record, catalog))
            self.assertIsNone(restored_fit_computation(record, catalog, series, selection, fit_family="linear", rationale=computation.rationale))
            with self.assertRaisesRegex(InteractiveFitRecordError, "Finalized data changed"):
                save_interactive_fit_record(catalog, computation, selection, update_record=record)
            fresh = calculate_curve_fit(series, selection, fit_family="linear")
            updated = save_interactive_fit_record(catalog, fresh, selection, update_record=record)
            self.assertEqual(updated.id, saved.id)
            self.assertEqual(updated.payload["selection"]["aggregate_values"], [4, 9])

    def test_tampered_record_and_cross_run_update_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / "260930_fit_integrity_r1"
            self._write_time_series(run)
            catalog, selection, computation = self._calculation(run)
            saved = save_interactive_fit_record(catalog, computation, selection)
            record = list_interactive_fit_records(run)[0]
            saved.path.write_text(saved.path.read_text() + "\n")
            with self.assertRaisesRegex(InteractiveFitRecordError, "changed after"):
                save_interactive_fit_record(catalog, computation, selection, update_record=record)
            other = Path(tmp) / "260930_fit_other_r1"
            self._write_time_series(other)
            other_catalog, other_selection, other_computation = self._calculation(other)
            with self.assertRaises(InteractiveFitRecordError):
                save_interactive_fit_record(other_catalog, other_computation, other_selection, update_record=record)


if __name__ == "__main__":
    unittest.main()
