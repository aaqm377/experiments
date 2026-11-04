"""Stateless Experiment Hub lifecycle presentation."""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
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
    cards = "".join('<div style="flex:1 1 9rem;min-width:0;border:1px solid #d1d5db;'
        'border-radius:.35rem;padding:.4rem .6rem;overflow-wrap:anywhere;">'
        f'<strong>{escape(step.label)}</strong><br>{escape(state_labels.get(step.state, step.state.title()))}</div>'
        for step in lifecycle.steps)
    details = mo.vstack([mo.md(f"**{step.label}** · {step.detail}") for step in lifecycle.steps], gap=0.3)
    title = lifecycle.run_name or "No run selected"
    return mo.vstack(
        [
            mo.md(
                "### Experiment lifecycle\n"
                f"**Run:** `{title}`\n\n"
                f"**Next:** {lifecycle.next_action}"
            ),
            mo.Html(f'<div aria-label="Setup-to-review progress" style="display:flex;flex-wrap:wrap;gap:.5rem">{cards}</div>'),
            mo.accordion({"Lifecycle details": details}, lazy=False),
            mo.hstack([controls.process, controls.open_results], justify="start", wrap=True, gap=0.75),
        ],
        gap=0.75,
    )
