from __future__ import annotations

import unittest

import pandas as pd

from functions.plotting.plot_labels import frame_x_labels, format_x_label


class PlotLabelTests(unittest.TestCase):
    def test_step_four_selection_formats_only_requested_parts(self):
        row = {
            "condition": "Strain A",
            "reporter": "NanoLuc",
            "parameter_1": "IPTG",
            "parameter_1_value": 10,
            "parameter_1_units": "uM",
            "parameter_2": "Light",
            "parameter_2_value": 20,
            "parameter_2_units": "%",
        }
        self.assertEqual(
            format_x_label(row, {"condition": True, "parameter_2": True}),
            "Strain A\nLight (20%)",
        )

    def test_legacy_plotting_label_remains_a_fallback(self):
        frame = pd.DataFrame(
            [{"unique_label": "stable identity", "plotting_label": "Existing label"}]
        )
        self.assertEqual(frame_x_labels(frame, None), ["Existing label"])


if __name__ == "__main__":
    unittest.main()
