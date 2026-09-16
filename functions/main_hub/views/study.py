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
    snapshots: Sequence[Any] = ()
    selected_snapshot: Any | None = None


@dataclass(frozen=True)
class StudyHubControls:
    dossier_selector: Any
    open_dossier: Any
    open_run: Any
    reload: Any
    run_selector: Any
    feedback: Any
    family_scope_selector: Any = None
    snapshot_selector: Any = None
    open_snapshot: Any = None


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
        f"- **Family index:** `{getattr(dossier, 'family_index', '') or 'Not assigned'}`\n"
        f"- **Family:** `{dossier.family_id}`\n"
        f"- **Canonical runs:** {len(dossier.run_ids)}\n"
        f"- **Source-linked conclusions:** {dossier.conclusion_count}\n"
        f"- **Recorded observations:** {dossier.observation_count}\n"
        "- **Family interpretation:** "
        + ("Recorded" if dossier.has_curated_interpretation else "Not recorded")
    )


def _snapshot_panel(state: StudyHubState, controls: StudyHubControls) -> Any:
    rows = [snapshot.table_row for snapshot in state.snapshots]
    table = (
        mo.ui.table(rows, selection=None, pagination=True, page_size=10, show_column_summaries=False,
                    show_data_types=False, show_download=False, show_search=False, label="Available Family Syntheses")
        if rows
        else mo.callout("No versioned Family Syntheses have been generated yet.", kind="info")
    )
    selected = state.selected_snapshot
    family_scope_control = (
        controls.family_scope_selector
        if controls.family_scope_selector is not None
        else mo.md("")
    )
    snapshot_control = (
        controls.snapshot_selector
        if controls.snapshot_selector is not None
        else mo.md("")
    )
    open_control = controls.open_snapshot if controls.open_snapshot is not None else mo.md("")
    summary = mo.md("") if selected is None else mo.md(
        "#### Selected synthesis\n"
        f"- **Scope:** `{selected.scope_id}` · **Version:** `{selected.version}`\n"
        f"- **Families:** {', '.join(f'`{family}`' for family in selected.family_ids)}\n"
        f"- **Included runs:** {len(selected.run_ids)} · **Generated:** {selected.generated_at}"
    )
    content = mo.accordion({"Read selected Family Synthesis": mo.md(selected.body)}, lazy=False) if selected else mo.md("")
    return mo.accordion(
        {
            "Family Syntheses": mo.vstack(
                [
                    mo.md("Select families by chronological `FaNN` index to prepare a synthesis scope, or browse an immutable generated version."),
                    family_scope_control,
                    table,
                    mo.hstack([snapshot_control, open_control], widths=[3, 1], align="end", wrap=True, gap=1),
                    summary,
                    content,
                ],
                gap=0.75,
            )
        },
        lazy=False,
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
                "Browse Stage 9 family source ledgers and immutable Family Synthesis snapshots. "
                "This view is read-only: it does not regenerate dossiers or create studies."
            ),
            _snapshot_panel(state, controls),
            mo.hstack([controls.dossier_selector, controls.reload], widths=[3, 1], align="end", wrap=True, gap=1),
            _dossier_table(state.dossiers),
            _selected_summary(state.selected),
            mo.hstack([controls.open_dossier, controls.run_selector, controls.open_run], widths=[1, 2, 1], align="end", wrap=True, gap=1),
            controls.feedback,
            dossier_content,
        ],
        gap=1,
    )
