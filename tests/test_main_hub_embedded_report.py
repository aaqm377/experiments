from __future__ import annotations

import unittest
from pathlib import Path
from types import SimpleNamespace

from functions.main_hub.views.embedded_report import (
    prepare_embedded_report_state,
)


class MainHubEmbeddedReportTests(unittest.TestCase):
    def test_prepares_report_and_retains_virtualized_assets(self):
        def prepare_report(run, asset_url):
            self.assertEqual(run, "run")
            return f'<img src="{asset_url(Path("plot.svg"))}">'

        state = prepare_embedded_report_state(
            "run",
            ("revision",),
            prepare_report,
            image_factory=lambda path: SimpleNamespace(
                text='<img src="virtual%20plot.svg">'
            ),
        )

        self.assertEqual(state[0], ("revision",))
        self.assertEqual(state[1], '<img src="virtual%20plot.svg">')
        self.assertIsNone(state[2])
        self.assertEqual(len(state[3]), 1)

    def test_converts_virtualization_failure_to_error_state(self):
        state = prepare_embedded_report_state(
            "run",
            ("revision",),
            lambda run, asset_url: asset_url(Path("plot.svg")),
            image_factory=lambda path: SimpleNamespace(text="<span>bad</span>"),
        )

        self.assertEqual(state[1], "")
        self.assertIn("Could not virtualize report image", state[2])
        self.assertEqual(state[3], ())


if __name__ == "__main__":
    unittest.main()
