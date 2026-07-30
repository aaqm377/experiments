from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.data_import.template_compat import read_template_metadata
from functions.df_transform.data_transform import (
    _canonicalize_parameter_metadata,
)


class TemplateCompatibilityTests(unittest.TestCase):
    def test_legacy_display_headers_are_read_as_canonical_keys(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "template.xlsx"
            pd.DataFrame(
                {
                    "Position": ["A1"],
                    "Condition": ["sample"],
                    "Inducer 1": ["IPTG"],
                    "Inducer 1 Concentration": [100],
                }
            ).to_excel(path, index=False)

            template = read_template_metadata(path)

            self.assertEqual(template.index.name, "position")
            self.assertEqual(template.loc["A1", "condition"], "sample")
            self.assertEqual(template.loc["A1", "inducer_1"], "IPTG")
            self.assertEqual(
                template.loc["A1", "inducer_1_concentration"],
                100,
            )

    def test_missing_legacy_metadata_columns_are_added_without_inference(self):
        source = pd.DataFrame(
            {
                "condition": ["sample"],
                "inducer_1": ["IPTG"],
                "inducer_1_concentration": [100],
            }
        )

        canonical = _canonicalize_parameter_metadata(source)

        self.assertEqual(canonical.loc[0, "parameter_1"], "IPTG")
        self.assertEqual(canonical.loc[0, "parameter_1_value"], 100)
        self.assertTrue(pd.isna(canonical.loc[0, "reporter"]))
        self.assertTrue(pd.isna(canonical.loc[0, "parameter_1_units"]))


if __name__ == "__main__":
    unittest.main()
