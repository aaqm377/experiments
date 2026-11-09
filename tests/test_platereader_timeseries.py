"""Reader import rejects ambiguous data and maps acquired plates to templates."""
import datetime as dt
import tempfile
import unittest
from pathlib import Path

import pandas as pd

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
    def _workbooks(self, root, sheets):
        run = Path(root)
        (run / "raw_data").mkdir()
        with pd.ExcelWriter(run / "template.xlsx", engine="openpyxl") as writer:
            for plate in (1, 2):
                pd.DataFrame({"position": ["B1"], "condition": [f"plate-{plate}"]}).to_excel(writer, sheet_name=f"Sheet{plate}", index=False)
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
