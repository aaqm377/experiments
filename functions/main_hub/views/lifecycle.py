"""Stateless Experiment Hub lifecycle presentation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import marimo as mo


@dataclass(frozen=True)
class LifecycleControls:
    open_results: Any
    process: Any


def render_experiment_lifecycle(lifecycle: Any, controls: LifecycleControls) -> Any:
    """Render a compact, actionable setup-to-review lifecycle summary."""

    state_labels = {
        "complete": "Complete",
        "current": "Ready now",
        "waiting": "Waiting",
        "blocked": "Blocked",
    }
    rows = [
        {
            "Step": step.label,
            "Status": state_labels.get(step.state, step.state.title()),
            "Details": step.detail,
        }
        for step in lifecycle.steps
    ]
    title = lifecycle.run_name or "No run selected"
    return mo.vstack(
        [
            mo.md(
                "### Experiment lifecycle\n"
                f"**Run:** `{title}`\n\n"
                f"**Next:** {lifecycle.next_action}"
            ),
            mo.ui.table(
                rows,
                selection=None,
                pagination=False,
                show_column_summaries=False,
                show_data_types=False,
                show_download=False,
                show_search=False,
                label="Setup-to-review progress",
            ),
            mo.hstack([controls.process, controls.open_results], justify="start", wrap=True, gap=0.75),
        ],
        gap=0.75,
    )
