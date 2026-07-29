from __future__ import annotations

import unittest

from functions.main_hub.views.setup_fields import build_well_editor_widgets


class MainHubSetupFieldTests(unittest.TestCase):
    def test_widgets_use_current_values_and_normalize_replicate(self):
        widgets = build_well_editor_widgets(
            {
                "condition": "selected",
                "selection": "custom-selection",
                "replicate": "invalid",
            },
            available=True,
            control_options=("", "negative"),
            reference_options=("", "fold"),
            selection_options=("", "kan"),
        )

        self.assertEqual(widgets.field_inputs["condition"].value, "selected")
        self.assertEqual(
            widgets.field_inputs["selection"].value,
            "custom-selection",
        )
        self.assertEqual(widgets.field_inputs["replicate"].value, 1)
        self.assertEqual(widgets.well_preset.value, "custom")
        self.assertIn("data-disabled='false'", widgets.apply_values.text)

    def test_widgets_disable_controls_without_a_draft(self):
        widgets = build_well_editor_widgets(
            {},
            available=False,
            control_options=("",),
            reference_options=("",),
            selection_options=("",),
        )

        self.assertIn("data-disabled='true'", widgets.apply_values.text)
        self.assertIn("data-disabled='true'", widgets.clear_values.text)
        self.assertIn(
            "data-disabled='true'",
            widgets.field_inputs["condition"].text,
        )


if __name__ == "__main__":
    unittest.main()
