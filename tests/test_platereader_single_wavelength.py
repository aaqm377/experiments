import unittest

import pandas as pd

from functions.data_import.platereader_single_wavelength import _extract_grid


class SingleWavelengthTests(unittest.TestCase):
    def grid(self):
        return pd.DataFrame([
            ["Layout", None, None, None, None],
            [None, None, 1, 2, None],
            [None, "A", "SPL1", "SPL2", "Well ID"],
            ["Results", None, None, None, None],
            [None, None, 1.0, 2.0, None],
            [None, "B", 0.3, 0.4, "OD600:600"],
            [None, "A", 0.1, 0.2, "OD600:600"],
        ])

    def extract(self, raw, **kwargs):
        return _extract_grid(raw, {"index_num": "AB", "col_num": 2, **kwargs})

    def test_reads_results_by_well_label_and_sets_endpoint_time(self):
        frame, label = self.extract(self.grid())
        self.assertEqual(label, "OD600")
        self.assertEqual(frame.loc["A1", label], 0.1)
        self.assertEqual(frame.loc["B2", label], 0.4)
        self.assertTrue(frame.time.eq(0).all())

    def test_selects_one_readout_and_rejects_ambiguity(self):
        raw = pd.concat([self.grid(), pd.DataFrame([
            [None, "A", 10, 20, "GFP:485/528"],
            [None, "B", 30, 40, "GFP:485/528"],
        ])], ignore_index=True)
        with self.assertRaisesRegex(ValueError, "exactly one wavelength"):
            self.extract(raw)
        frame, label = self.extract(raw, wavelength="GFP")
        self.assertEqual(label, "GFP")
        self.assertEqual(frame.loc["B2", label], 40)
        with self.assertRaisesRegex(ValueError, "exactly one wavelength"):
            self.extract(raw, wavelength="OD700")

    def test_missing_and_duplicate_rows_fail(self):
        with self.assertRaisesRegex(ValueError, "missing or duplicate"):
            self.extract(self.grid().iloc[:-1])
        raw = pd.concat([self.grid(), self.grid().iloc[[-1]]], ignore_index=True)
        with self.assertRaisesRegex(ValueError, "missing or duplicate"):
            self.extract(raw)

    def test_missing_values_preserved_but_reader_errors_fail(self):
        raw = self.grid()
        raw.iat[6, 2] = None
        frame, label = self.extract(raw)
        self.assertTrue(pd.isna(frame.loc["A1", label]))
        raw.iat[6, 2] = "OVRFLW"
        with self.assertRaisesRegex(ValueError, "A1"):
            self.extract(raw)


if __name__ == "__main__":
    unittest.main()
