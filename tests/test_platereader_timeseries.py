"""Reader import rejects ambiguous data and maps acquired plates to templates."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

from functions.data_import.plate_mapping import write_plate_map
from functions.data_import.platereader_snap import extract_2_wavelengths_snap_data
from functions.data_import.platereader_single_wavelength import extract_single_wavelength_snap_data
from functions.data_import.platereader_timeseries import extract_2_wavelengths_timeseries_data


def _reader_sheet(plate, *, placeholder=False, invalid_time=False, measured=True):
    missing = placeholder or invalid_time
    rows = [
        ["Plate Number", f"Plate {plate}"],
        ["Date", "???" if placeholder else dt.date(2026, 11, 9)],
        ["Time", "???" if missing else dt.datetime(2026, 11, 9, 10 + plate, 0)],
        ["Reading Type", "???" if placeholder else "Reader"],
        ["Read", "OD600"], ["Read", "Luminescence"], ["Layout"],
    ]
    for name, base in (("OD600:600", plate * 10), ("Luminescence:Lum", plate * 100)):
        rows += [[name], [], [None, "Time", f"T° {name}", "B1"],
                 [None, dt.datetime(2026, 11, 9, 0, 0), 37 if measured else None, base if measured else None],
                 [None, dt.datetime(2026, 11, 9, 0, 3), 37 if measured else None, base + 1 if measured else None]]
    rows += [["Results"], [], [None, None, 1], [None, "A"]]
    return pd.DataFrame(rows)


class PlateReaderTimeSeriesTests(unittest.TestCase):
    def _workbooks(self, root, sheets, *, roles=None):
        run = Path(root)
        (run / "raw_data").mkdir()
        with pd.ExcelWriter(run / "template.xlsx", engine="openpyxl") as writer:
            for plate in range(1, len(roles or (1, 2)) + 1):
                pd.DataFrame({"position": ["B1"], "condition": [f"plate-{plate}"]}).to_excel(writer, sheet_name=f"Sheet{plate}", index=False)
            if roles is not None:
                write_plate_map(writer.book, roles)
        raw = run / "raw_data" / "reader.xlsx"
        with pd.ExcelWriter(raw, engine="openpyxl") as writer:
            for name, frame in sheets:
                frame.to_excel(writer, sheet_name=name, header=False, index=False)
        return raw

    def test_skips_blank_placeholder_and_maps_each_acquisition_by_plate_number(self):
        with tempfile.TemporaryDirectory() as root:
            raw = self._workbooks(root, [("placeholder", _reader_sheet(1, placeholder=True, measured=False)),
                ("plate one", _reader_sheet(1)), ("plate two", _reader_sheet(2))])
            data, wavelengths = extract_2_wavelengths_timeseries_data(str(raw), {})
            self.assertEqual(wavelengths, ["OD600", "Luminescence"])
            od = data.dropna(subset=["OD600"])
            self.assertEqual(od.groupby("condition")["OD600"].apply(list).to_dict(),
                             {"plate-1": [10, 11], "plate-2": [20, 21]})
            self.assertEqual(od.groupby("condition")["time"].min().to_dict(), {"plate-1": 0.0, "plate-2": 1.0})

    def test_invalid_time_with_readings_stops_and_names_sheet(self):
        with tempfile.TemporaryDirectory() as root:
            raw = self._workbooks(root, [("bad acquisition", _reader_sheet(1, placeholder=True, measured=True))])
            with self.assertRaisesRegex(ValueError, "bad acquisition.*invalid acquisition Time"):
                extract_2_wavelengths_timeseries_data(str(raw), {})

    def test_snapshot_data_prevents_skipping_a_placeholder_sheet(self):
        with tempfile.TemporaryDirectory() as root:
            sheet = _reader_sheet(1, placeholder=True, measured=False)
            sheet.iloc[-1, 2] = 42
            raw = self._workbooks(root, [("snapshot data", sheet)])
            with self.assertRaisesRegex(ValueError, "snapshot data.*invalid acquisition Time"):
                extract_2_wavelengths_timeseries_data(str(raw), {})

    def test_unmatched_plate_number_stops_instead_of_using_wrong_template(self):
        with tempfile.TemporaryDirectory() as root:
            raw = self._workbooks(root, [("plate three", _reader_sheet(3))])
            with self.assertRaisesRegex(ValueError, "plate three.*cannot be matched"):
                extract_2_wavelengths_timeseries_data(str(raw), {})

    def test_all_placeholder_workbook_fails_without_fabricating_data(self):
        with tempfile.TemporaryDirectory() as root:
            raw = self._workbooks(root, [("placeholder", _reader_sheet(1, placeholder=True, measured=False))])
            with self.assertRaisesRegex(ValueError, "No acquired time-series"):
                extract_2_wavelengths_timeseries_data(str(raw), {})


    def test_maps_stacked_acquisitions_to_readouts_only(self):
        stacked = pd.concat([_reader_sheet(2), _reader_sheet(1)], ignore_index=True)
        roles = ("Exposure", "Readout", "Exposure", "Readout")
        with tempfile.TemporaryDirectory() as root:
            raw = self._workbooks(root, [("Export", stacked)], roles=roles)
            data, _ = extract_2_wavelengths_timeseries_data(raw, {})
            od = data.dropna(subset=["OD600"])
            self.assertEqual(od.groupby(["readout_plate", "condition"])["OD600"].apply(list).to_dict(),
                             {(1, "plate-2"): [10, 11], (2, "plate-4"): [20, 21]})

    def test_legacy_mixed_roles_resolve_without_workbook_map(self):
        with tempfile.TemporaryDirectory() as root:
            raw = self._workbooks(root, [("Export", _reader_sheet(1))])
            (Path(root) / "gen_template_info.yaml").write_text(
                "metadata:\n  plate_types: {1: Exposure, 2: Readout}\n", encoding="utf-8"
            )
            data, _ = extract_2_wavelengths_timeseries_data(raw, {})
            self.assertEqual(data["condition"].unique().tolist(), ["plate-2"])

    def test_legacy_setup_sheet_roles_resolve_without_layout_yaml(self):
        with tempfile.TemporaryDirectory() as root:
            raw = self._workbooks(root, [("Export", _reader_sheet(1))])
            with pd.ExcelWriter(Path(root) / "plate_setup.xlsx", engine="openpyxl") as writer:
                for layout in ("Exposure #1", "Readout #1"):
                    pd.DataFrame().to_excel(writer, sheet_name=layout)
            data, _ = extract_2_wavelengths_timeseries_data(raw, {})
            self.assertEqual(data["condition"].unique().tolist(), ["plate-2"])

    def test_single_exposure_layout_is_readout_for_old_and_new_templates(self):
        for legacy in (False, True):
            with self.subTest(legacy=legacy), tempfile.TemporaryDirectory() as root:
                raw = self._workbooks(root, [("first export", _reader_sheet(1).iloc[1:]),
                                             ("second export", _reader_sheet(1))], roles=("Exposure",))
                if legacy:
                    template = Path(root) / "template.xlsx"
                    with template.open("rb") as handle:
                        workbook = load_workbook(handle)
                    del workbook["Plate map"]
                    workbook.save(template)
                    workbook.close()
                    (Path(root) / "gen_template_info.yaml").write_text(
                        "metadata:\n  plate_types: {1: Exposure}\n", encoding="utf-8",
                    )
                data, _ = extract_2_wavelengths_timeseries_data(raw, {})
                od = data.dropna(subset=["OD600"])
                self.assertEqual(od["readout_plate"].unique().tolist(), [1])
                self.assertEqual(od["condition"].unique().tolist(), ["plate-1"])
                self.assertEqual(len(od), 4)

    def test_exposure_only_and_unknown_reader_plate_fail(self):
        with tempfile.TemporaryDirectory() as root:
            raw = self._workbooks(root, [("Export", _reader_sheet(1))], roles=("Exposure", "Exposure"))
            with self.assertRaisesRegex(ValueError, "no Readout layout"):
                extract_2_wavelengths_timeseries_data(raw, {})
        with tempfile.TemporaryDirectory() as root:
            raw = self._workbooks(root, [("Export", _reader_sheet(2))], roles=("Exposure", "Readout"))
            with self.assertRaisesRegex(ValueError, "cannot be matched to a Readout layout"):
                extract_2_wavelengths_timeseries_data(raw, {})

    def test_snapshot_importers_share_readout_mapping(self):
        def endpoint(value):
            return pd.DataFrame([
                ["Time", dt.datetime(2026, 11, 9, 10)],
                ["Read", "OD600"],
                ["Results"],
                [None, None, 1, None],
                [None, "B", value, "OD600:600"],
            ])

        config = {"row_num": 1, "col_num": 1, "index_num": "B", "readout_sheet_map": {"custom": 1}}
        with tempfile.TemporaryDirectory() as root:
            raw = self._workbooks(root, [("Plate 2 - Sheet1", endpoint(20)), ("custom", endpoint(10))],
                                  roles=("Exposure", "Readout", "Exposure", "Readout"))
            for extract in (extract_2_wavelengths_snap_data, extract_single_wavelength_snap_data):
                with self.subTest(extract=extract.__name__):
                    data, wavelengths = extract(raw, config)
                    self.assertEqual(wavelengths, ["OD600"])
                    self.assertEqual(data.reset_index().set_index(["readout_plate", "condition"])["OD600"].to_dict(),
                                     {(1, "plate-2"): 10, (2, "plate-4"): 20})
                    with self.assertRaisesRegex(ValueError, "cannot be matched to a Readout layout"):
                        extract(raw, {**config, "readout_sheet_map": {}})
