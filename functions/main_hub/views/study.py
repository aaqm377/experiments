"""Stateless Study Hub family-dossier presentation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

import marimo as mo


@dataclass(frozen=True)
class StudyHubState:
    error: str | None
    dossiers: Sequence[Any]
    selected: Any | None


@dataclass(frozen=True)
class StudyHubControls:
    dossier_selector: Any
    open_dossier: Any
    open_run: Any
    reload: Any
    run_selector: Any
    feedback: Any


def _dossier_table(dossiers: Sequence[Any]) -> Any:
    if not dossiers:
        return mo.callout(
            "No Stage 9 family dossiers are available yet. Generate the family "
            "source ledgers before browsing them here.",
            kind="info",
        )
    return mo.ui.table(
        [dossier.table_row for dossier in dossiers],
        selection=None,
        pagination=True,
        page_size=15,
        show_column_summaries=False,
        show_data_types=False,
        show_download=False,
        show_search=False,
        label="Available family dossiers",
    )


def _selected_summary(dossier: Any | None) -> Any:
    if dossier is None:
        return mo.callout("Select a family dossier to inspect it.", kind="info")
    return mo.md(
        "#### Selected family\n"
        f"- **Family:** `{dossier.family_id}`\n"
        f"- **Canonical runs:** {len(dossier.run_ids)}\n"
        f"- **Source-linked conclusions:** {dossier.conclusion_count}\n"
        f"- **Recorded observations:** {dossier.observation_count}\n"
        "- **Family interpretation:** "
        + ("Recorded" if dossier.has_curated_interpretation else "Not recorded")
    )


def render_study_hub(state: StudyHubState, controls: StudyHubControls) -> Any:
    """Render read-only family browsing and explicit run/dossier handoffs."""

    if state.error:
        return mo.vstack(
            [
                mo.md("## Study Hub"),
                controls.reload,
                mo.callout(state.error, kind="danger"),
            ],
            gap=1,
        )
    dossier_content = (
        mo.accordion(
            {"Read selected source ledger": mo.md(state.selected.body)},
            lazy=False,
        )
        if state.selected is not None
        else mo.md("")
    )
    return mo.vstack(
        [
            mo.md(
                "## Study Hub\n"
                "Browse the existing Stage 9 family source ledgers. This view is "
                "read-only: it does not regenerate dossiers or create studies."
            ),
            mo.hstack([controls.dossier_selector, controls.reload], widths=[3, 1], align="end", wrap=True, gap=1),
            _dossier_table(state.dossiers),
            _selected_summary(state.selected),
            mo.hstack([controls.open_dossier, controls.run_selector, controls.open_run], widths=[1, 2, 1], align="end", wrap=True, gap=1),
            controls.feedback,
            dossier_content,
        ],
        gap=1,
    )
