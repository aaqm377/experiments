from __future__ import annotations

import sys
import unittest
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.append(str(Path(__file__).resolve().parents[1]))

from functions.plotting.light_overlay import apply_light_overlay, resolve_light_intervals


class LightOverlayTests(unittest.TestCase):
    def test_duty_cycle_converts_minutes_to_hour_intervals(self):
        overlay = {
            "enabled": True,
            "schedule": {
                "type": "duty_cycle",
                "unit": "minutes",
                "start": -10,
                "end": 240,
                "phases": [
                    {"state": "light", "duration": 10},
                    {"state": "dark", "duration": 50},
                ],
            },
        }

        self.assertEqual(
            resolve_light_intervals(overlay),
            [
                (-1 / 6, 0.0),
                (5 / 6, 1.0),
                (11 / 6, 2.0),
                (17 / 6, 3.0),
                (23 / 6, 4.0),
            ],
        )

    def test_explicit_intervals_and_timeline_rendering_clip_to_axis_range(self):
        overlay = {
            "enabled": True,
            "style": "timeline",
            "position": "top",
            "height": 0.05,
            "color": "blue",
            "alpha": 0.4,
            "schedule": {
                "type": "intervals",
                "unit": "minutes",
                "intervals": [[-10, 0], [50, 60], [110, 120]],
            },
        }
        fig, ax = plt.subplots()
        try:
            ax.set_xlim(0, 2)
            visible = apply_light_overlay(ax, {"light_overlay": overlay})

            self.assertEqual(visible, [(5 / 6, 1.0), (11 / 6, 2.0)])
            self.assertEqual(len(ax.patches), 2)
            self.assertEqual(
                [(patch.get_xy()[:, 0].min(), patch.get_xy()[:, 0].max()) for patch in ax.patches],
                visible,
            )
        finally:
            plt.close(fig)

    def test_disabled_overlay_is_a_no_op(self):
        fig, ax = plt.subplots()
        try:
            self.assertEqual(apply_light_overlay(ax, {"light_overlay": {"enabled": False}}), [])
            self.assertEqual(len(ax.patches), 0)
        finally:
            plt.close(fig)

    def test_invalid_schedule_type_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "duty_cycle.*intervals"):
            resolve_light_intervals(
                {
                    "enabled": True,
                    "schedule": {"type": "unknown", "unit": "hours"},
                }
            )


if __name__ == "__main__":
    unittest.main()
