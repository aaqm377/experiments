"""Shared presentation helpers for main-hub views."""

from __future__ import annotations

from typing import Any

import marimo as mo


def render_command_feedback(
    result: Any,
    error: str | None,
    label: str,
) -> Any:
    """Render the outcome of a completed command without performing the command."""
    if error:
        return mo.callout(error, kind="danger")
    if result is None:
        return mo.md("")
    summary = (
        f"**{label} {'completed' if result.succeeded else 'failed'}**  \n"
        f"Exit code: `{result.returncode}` · "
        f"Duration: `{result.duration_seconds:.1f} s`"
    )
    return mo.vstack(
        [
            mo.callout(
                summary,
                kind="success" if result.succeeded else "danger",
            ),
            mo.accordion(
                {"Console log": mo.plain_text(result.output or "(No output)")},
                lazy=True,
            ),
        ],
        gap=0.75,
    )

