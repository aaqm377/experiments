#!/usr/bin/env python3
"""Mouse-drag plate selection widget used by the experiment main hub."""

from __future__ import annotations

from pathlib import Path

import anywidget
import traitlets


_ASSET_ROOT = Path(__file__).resolve().parent


class PlateLayoutWidget(anywidget.AnyWidget):
    """Spreadsheet-like plate grid with rectangular pointer selection."""

    _esm = _ASSET_ROOT / "plate_widget.js"
    _css = _ASSET_ROOT / "plate_widget.css"

    rows = traitlets.List(trait=traitlets.Unicode()).tag(sync=True)
    columns = traitlets.List(trait=traitlets.Int()).tag(sync=True)
    cells = traitlets.List(trait=traitlets.Dict()).tag(sync=True)
    selected_wells = traitlets.List(trait=traitlets.Unicode()).tag(sync=True)
    keyboard_action = traitlets.Dict(default_value={}).tag(sync=True)
    disabled = traitlets.Bool(False).tag(sync=True)
