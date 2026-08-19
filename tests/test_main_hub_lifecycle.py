from __future__ import annotations

import unittest
from types import SimpleNamespace

from functions.main_hub.lifecycle import describe_experiment_lifecycle


class ExperimentLifecycleTests(unittest.TestCase):
    @staticmethod
    def _run(**overrides):
        values = {
            "name": "260813_test_r1",
            "has_config": True,
            "has_template": True,
            "has_plate_setup": True,
            "raw_files": ("raw.xlsx",),
            "minimum_raw_files": 1,
            "has_hub": False,
        }
        values.update(overrides)
        return SimpleNamespace(**values)

    def test_missing_setup_blocks_processing(self):
        lifecycle = describe_experiment_lifecycle(
            self._run(has_plate_setup=False), None
        )

        self.assertEqual(lifecycle.steps[0].state, "blocked")
        self.assertEqual(lifecycle.steps[2].state, "blocked")
        self.assertIn("plate setup", lifecycle.next_action)

    def test_ready_plan_is_current_after_sources_exist(self):
        plan = SimpleNamespace(ready=True, stages=("data_import", "reporting"))
        lifecycle = describe_experiment_lifecycle(self._run(), plan)

        self.assertEqual(lifecycle.steps[1].state, "complete")
        self.assertEqual(lifecycle.steps[2].state, "current")
        self.assertIn("Import → Reporting", lifecycle.next_action)

    def test_reported_run_is_ready_for_review(self):
        lifecycle = describe_experiment_lifecycle(
            self._run(has_hub=True), None
        )

        self.assertTrue(lifecycle.results_available)
        self.assertEqual(lifecycle.steps[-1].state, "complete")


if __name__ == "__main__":
    unittest.main()
