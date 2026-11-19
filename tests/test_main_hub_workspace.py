from __future__ import annotations

import unittest

from functions.main_hub.workspace import (
    HUB_TAB_LABELS,
    HubName,
    WorkspaceRoute,
    hub_from_tab_label,
    option_label_for_value,
)


class WorkspaceRouteTests(unittest.TestCase):
    def test_navigation_labels_round_trip_to_hub_names(self):
        self.assertEqual(
            [hub_from_tab_label(label) for label in HUB_TAB_LABELS.values()],
            [HubName.EXPERIMENT, HubName.RUN, HubName.STUDY, HubName.PLASMID],
        )

    def test_route_retains_context_when_switching_hubs(self):
        route = WorkspaceRoute(
            hub=HubName.RUN,
            run_id="260804_mag_test_r3",
            family_id="mag-test",
            figure_id="F02",
        )

        self.assertEqual(
            route.for_hub(HubName.STUDY),
            WorkspaceRoute(
                hub=HubName.STUDY,
                run_id="260804_mag_test_r3",
                family_id="mag-test",
                figure_id="F02",
            ),
        )

    def test_unknown_navigation_label_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown Main Hub tab label"):
            hub_from_tab_label("Results")

    def test_option_label_for_persisted_value_uses_label_or_first_option(self):
        options = {"First · ready": "first", "Second · complete": "second"}

        self.assertEqual(
            option_label_for_value(options, "second"),
            "Second · complete",
        )
        self.assertEqual(option_label_for_value(options, "missing"), "First · ready")


if __name__ == "__main__":
    unittest.main()
