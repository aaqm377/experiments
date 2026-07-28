from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.df_transform.data_transform import df_transform_mix_data


def _source_rows(readout: str, values: tuple[float, float]):
    rows = []
    for idx, (position, reference, value) in enumerate(
        [("A1", "ref", values[0]), ("A2", "sample", values[1])],
        start=1,
    ):
        rows.append(
            {
                "position": position,
                "time": 0.0,
                "condition": "strain",
                "reporter": "nluc",
                "selection": "none",
                "parameter_1": "dose",
                "parameter_1_value": idx,
                "parameter_1_units": "uM",
                "parameter_2": "none",
                "parameter_2_value": 0,
                "parameter_2_units": "",
                "replicate": idx,
                "control": "experimental",
                "reference": reference,
                readout: value,
            }
        )
    return pd.DataFrame(rows)


class TransformMixExportTests(unittest.TestCase):
    def test_mixed_transform_writes_single_source_annotated_workbook(self):
        config = {
            "plotting_label": {
                "condition": False,
                "reporter": False,
                "condition_reporter": True,
                "parameter_1": True,
                "parameter_2": False,
            }
        }
        import_bundle = {
            "snap": {
                "df": _source_rows("OD600", (1.0, 2.0)),
                "wavelength_list": ["OD600"],
            },
            "time": {
                "df": _source_rows("Luminescence", (100.0, 150.0)),
                "wavelength_list": ["Luminescence"],
            },
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            for source_kind in ("snap", "time"):
                stale_folder = Path(tmpdir) / source_kind
                stale_folder.mkdir()
                (stale_folder / "final_data.xlsx").write_text("stale")

            grouped_bundle, df_bundle, _, wavelength_bundle = df_transform_mix_data(
                tmpdir,
                import_bundle,
                config,
            )

            workbook_path = Path(tmpdir) / "final_data.xlsx"
            self.assertTrue(workbook_path.exists())
            self.assertFalse((Path(tmpdir) / "snap" / "final_data.xlsx").exists())
            self.assertFalse((Path(tmpdir) / "time" / "final_data.xlsx").exists())

            workbook = pd.ExcelFile(workbook_path)
            self.assertEqual(
                set(workbook.sheet_names),
                {
                    "snap_grouped_df",
                    "snap_final_combined_df",
                    "time_grouped_df",
                    "time_final_combined_df",
                },
            )

            snap_grouped = pd.read_excel(workbook_path, sheet_name="snap_grouped_df")
            snap_final = pd.read_excel(workbook_path, sheet_name="snap_final_combined_df")
            time_grouped = pd.read_excel(workbook_path, sheet_name="time_grouped_df")
            time_final = pd.read_excel(workbook_path, sheet_name="time_final_combined_df")

            self.assertIn("mean_OD600", snap_grouped.columns)
            self.assertIn("OD600", snap_final.columns)
            self.assertIn("OD600", df_bundle["snap"].columns)
            self.assertIn("mean_OD600", grouped_bundle["snap"].columns)

            self.assertIn("mean_Luminescence", time_grouped.columns)
            self.assertIn("Luminescence", time_final.columns)
            self.assertIn("Luminescence", df_bundle["time"].columns)
            self.assertIn("mean_Luminescence", grouped_bundle["time"].columns)

            self.assertEqual(wavelength_bundle["snap"], ["OD600"])
            self.assertEqual(wavelength_bundle["time"], ["Luminescence"])


if __name__ == "__main__":
    unittest.main()
