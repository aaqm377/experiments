"""Saved-run rename controls; planning and filesystem work live in run_rename."""

from dataclasses import dataclass
from typing import Any

import marimo as mo


@dataclass(frozen=True)
class RenameWidgets:
    name: Any
    original: Any
    confirm: Any


def build_rename_widgets(draft: Any) -> RenameWidgets:
    name = draft.experiment_name if draft is not None and draft.mode == "edit" else ""
    return RenameWidgets(
        mo.ui.text(value=name, label="New run name", full_width=True),
        mo.ui.text(label="Type the current run name to confirm", full_width=True),
        mo.ui.checkbox(label="I have saved my layout/YAML edits and want to rename the saved run."),
    )


def render_rename_panel(draft: Any, widgets: RenameWidgets, button: Any,
                        plan: Any, error: str | None, feedback: str | None) -> Any:
    if draft is None or draft.mode != "edit":
        return mo.md("")
    notices = []
    if error:
        notices.append(mo.callout(error, kind="warn"))
    if feedback:
        notices.append(mo.callout(feedback, kind="warn" if feedback.startswith("Rename not completed:") else "success"))
    if plan is not None:
        notices.append(mo.md(
            f"Rename `{plan.source.name}` → `{plan.destination.name}`. "
            f"Update {len(plan.changes)} current metadata/reference files and affected family dossiers. "
            "Raw data and historical fit/plot snapshots stay unchanged; old paths keep forwarding links."
        ))
    return mo.vstack([
        mo.md("### Rename saved run"),
        mo.md("Save layout and YAML edits first. This action renames the saved run and reloads it in this editor. "
              "Use `YYMMDD_<family>_rN`; changing the family or replicate updates the record identity too."),
        widgets.name, widgets.original, widgets.confirm, *notices, button,
    ])
