from __future__ import annotations

import unittest
from pathlib import Path

from functions.main_hub.run_hub_widget import RunHubWidget


class RunHubWidgetTests(unittest.TestCase):
    def test_widget_exposes_bidirectional_download_bridge(self):
        widget = RunHubWidget(
            report_html="<html><body>report</body></html>",
            downloads={"01_plot": {"id": "plots:01_plot"}},
        )

        self.assertIn("report", widget.report_html)
        self.assertEqual(widget.downloads["01_plot"]["id"], "plots:01_plot")
        self.assertEqual(widget.download_request, {})
        self.assertEqual(widget.download_response, {})

    def test_widget_script_preserves_iframe_for_download_responses(self):
        script = (
            Path(__file__).resolve().parents[1]
            / "functions"
            / "main_hub"
            / "run_hub_widget.js"
        ).read_text(encoding="utf-8")

        self.assertIn('model.on("change:download_response"', script)
        self.assertIn('button.textContent = "Download SVG"', script)
        self.assertIn('anchor.download = response.filename', script)
        self.assertIn("button.dataset.downloadComplete", script)
        self.assertIn("setTimeout(() => URL.revokeObjectURL(url), 1000)", script)
        self.assertNotIn('model.on("change:download_response", loadReport)', script)


if __name__ == "__main__":
    unittest.main()
