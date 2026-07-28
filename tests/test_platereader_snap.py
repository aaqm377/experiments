from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.data_import.platereader_snap import _format_plate_column_label


class PlateReaderSnapTests(unittest.TestCase):
    def test_plate_column_labels_drop_excel_float_artifacts(self):
        self.assertEqual(_format_plate_column_label(1), "1")
        self.assertEqual(_format_plate_column_label(1.0), "1")
        self.assertEqual(_format_plate_column_label("1.0"), "1")
        self.assertEqual(_format_plate_column_label("A"), "A")
        self.assertEqual(_format_plate_column_label(np.nan), "")


if __name__ == "__main__":
    unittest.main()
