from __future__ import annotations

import unittest

import marimo as mo

from functions.main_hub.lifecycle import describe_experiment_lifecycle
from functions.main_hub.views.lifecycle import LifecycleControls, render_experiment_lifecycle


class ExperimentLifecycleViewTests(unittest.TestCase):
    def test_renders_next_action_and_navigation_controls(self):
        lifecycle = describe_experiment_lifecycle(None, None)
        panel = render_experiment_lifecycle(
            lifecycle,
            LifecycleControls(open_results=mo.md("RESULTS"), process=mo.md("PROCESS")),
        )

        self.assertIn("Create or select an experiment run.", panel.text)
        self.assertIn("PROCESS", panel.text)
        self.assertIn("RESULTS", panel.text)


if __name__ == "__main__":
    unittest.main()
