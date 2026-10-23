"""Review-and-save widget factory for integrated experiment setup."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import marimo as mo


@dataclass(frozen=True)
class SetupReviewWidgets:
    preview: Any
    overwrite_name: Any
    confirm: Any


def build_setup_review_widgets(draft: Any) -> SetupReviewWidgets:
    """Build preview and guarded save controls for a setup draft."""
    is_edit = draft is not None and draft.mode == "edit"
    return SetupReviewWidgets(
        preview=mo.ui.run_button(
            label="Generate plate_setup.xlsx preview",
            kind="success",
            full_width=True,
            disabled=draft is None,
        ),
        confirm=mo.ui.checkbox(
            label=(
                (
                    "I reviewed the current workbook preview and understand "
                    "that saving will overwrite this run's setup files."
                )
                if is_edit
                else (
                    "I reviewed the current workbook preview and want to "
                    "create this experiment folder."
                )
            ),
            disabled=draft is None,
        ),
        overwrite_name=mo.ui.text(
            placeholder=draft.experiment_name if is_edit else "",
            label="Type the run name to authorize overwrite",
            full_width=True,
            disabled=not is_edit,
        ),
    )


def build_setup_save_button() -> Any:
    """A stable click counter, independent of draft edits and catalog refreshes."""
    return mo.ui.button(
        value=0, on_click=lambda count: count + 1,
        label="Save experiment setup", kind="success", full_width=True,
    )
