from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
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


if __name__ == "__main__":
    unittest.main()
