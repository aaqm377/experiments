from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.plotting.config_compat import normalize_plotting_config
from functions.plotting.line_graph import _wavelength_ylabel
from functions.plotting.plotting_functions import _optional_text


class PlottingConfigCompatibilityTests(unittest.TestCase):
    def test_normalizes_legacy_values_without_mutating_source(self):
        source = {
            "bar_plot": {"legend": {"loc": "bottom right"}},
        }

        normalized = normalize_plotting_config(
            source,
            plotting_type="bar_graph",
        )

        self.assertEqual(normalized["legend_handles_case"], "bar")
        self.assertEqual(
            normalized["bar_plot"]["legend"]["loc"],
            "lower right",
        )
        self.assertEqual(
            source["bar_plot"]["legend"]["loc"],
            "bottom right",
        )

    def test_optional_text_treats_missing_metadata_as_empty(self):
        self.assertEqual(_optional_text(None), "")
        self.assertEqual(_optional_text(float("nan")), "")
        self.assertEqual(_optional_text("  µM "), "µM")

    def test_wavelength_label_falls_back_to_imported_data_name(self):
        self.assertEqual(
            _wavelength_ylabel(
                {"bar_plot": {}},
                "bar_plot",
                1,
                "RFP",
            ),
            "RFP",
        )


if __name__ == "__main__":
    unittest.main()
