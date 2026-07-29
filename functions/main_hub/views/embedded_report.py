"""Prepare run-report HTML for embedding in the Marimo main hub."""

from __future__ import annotations

import html
import re
from pathlib import Path
from typing import Any, Callable

import marimo as mo


EmbeddedReportState = tuple[object, str, str | None, tuple[Any, ...]]


def prepare_embedded_report_state(
    run: Any,
    revision: object,
    prepare_report: Callable[[Any, Callable[[Path], str]], str],
    *,
    image_factory: Callable[..., Any] = mo.image,
) -> EmbeddedReportState:
    """Virtualize report images and return the notebook's cached state tuple."""
    assets: list[Any] = []

    def asset_url(path: Path) -> str:
        image = image_factory(path)
        assets.append(image)
        match = re.search(r"\bsrc=(['\"])(.*?)\1", image.text)
        if match is None:
            raise ValueError(f"Could not virtualize report image: {path}")
        return html.unescape(match.group(2))

    try:
        report_html = prepare_report(run, asset_url)
    except Exception as exc:
        return revision, "", str(exc), ()
    return revision, report_html, None, tuple(assets)
