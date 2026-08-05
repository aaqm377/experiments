#!/usr/bin/env python3
"""State-preserving embedded Run Hub with per-card SVG downloads."""

from __future__ import annotations

from pathlib import Path

import anywidget
import traitlets


_ASSET_ROOT = Path(__file__).resolve().parent


class RunHubWidget(anywidget.AnyWidget):
    """Render the report iframe and bridge card download clicks to Python."""

    _esm = _ASSET_ROOT / "run_hub_widget.js"

    report_html = traitlets.Unicode("").tag(sync=True)
    downloads = traitlets.Dict(default_value={}).tag(sync=True)
    download_request = traitlets.Dict(default_value={}).tag(sync=True)
    download_response = traitlets.Dict(default_value={}).tag(sync=True)
    height = traitlets.Int(1200).tag(sync=True)
