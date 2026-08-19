"""Stateless presentation for a curator-owned family study record."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import marimo as mo


@dataclass(frozen=True)
class StudyEditorState:
    error: str | None
    study: Any | None
    create_plan: Any | None
    update_plan: Any | None
    save_error: str | None
    save_message: str | None


@dataclass(frozen=True)
class StudyEditorControls:
    create: Any
    create_confirm: Any
    editor: Any
    refresh_source: Any
    reload: Any
    save: Any
    save_confirm: Any
    section: Any


def _source_status(study: Any) -> Any:
    if study.source_is_current:
        return mo.callout(
            "The study source context matches the currently loaded family dossier.",
            kind="success",
        )
    return mo.callout(
        "The family dossier changed after this study was last refreshed. Use "
        "**Refresh source context** to update only the generated provenance "
        "block, review the diff, and save it explicitly.",
        kind="warn",
    )


def _save_feedback(state: StudyEditorState) -> Any:
    if state.save_error:
        return mo.callout(state.save_error, kind="danger")
    if state.save_message:
        return mo.callout(state.save_message, kind="success")
    return mo.md("")


def render_study_editor(
    state: StudyEditorState,
    controls: StudyEditorControls,
) -> Any:
    """Render study creation and guarded source-linked editing."""

    if state.error:
        return mo.vstack(
            [
                mo.md("### Family study record"),
                controls.reload,
                mo.callout(state.error, kind="danger"),
            ],
            gap=1,
        )
    if state.study is None:
        preview = (
            mo.accordion(
                {"Preview initial family study": mo.plain_text(state.create_plan.text)},
                lazy=False,
            )
            if state.create_plan is not None
            else mo.md("")
        )
        return mo.vstack(
            [
                mo.md(
                    "### Family study record\n"
                    "Create one curator-owned, family-scoped study record. It "
                    "starts with machine-readable templates and links back to the "
                    "selected Stage 9 dossier without changing that source ledger."
                ),
                preview,
                controls.create_confirm,
                controls.create,
                _save_feedback(state),
            ],
            gap=1,
        )

    diff = (
        mo.accordion(
            {"Review proposed study Markdown diff": mo.plain_text(state.update_plan.diff_text)},
            lazy=False,
        )
        if state.update_plan is not None and state.update_plan.changed
        else mo.md("")
    )
    plan_feedback = (
        mo.callout(
            "Review the diff and confirm the save before replacing the study record.",
            kind="success",
        )
        if state.update_plan is not None and state.update_plan.changed
        else mo.callout("No unsaved study changes.", kind="info")
    )
    return mo.vstack(
        [
            mo.md(
                "### Family study record\n"
                f"- **Family:** `{state.study.source.family_id}`\n"
                f"- **Study file:** `{state.study.path}`\n"
                f"- **Source dossier:** `{state.study.source.dossier_path.name}`"
            ),
            controls.reload,
            _source_status(state.study),
            controls.refresh_source,
            mo.md("#### Curator-owned study content"),
            mo.hstack(
                [controls.section, controls.editor],
                widths=[1, 3],
                align="start",
                wrap=True,
                gap=1,
            ),
            mo.md("#### Review and save"),
            plan_feedback,
            diff,
            controls.save_confirm,
            controls.save,
            _save_feedback(state),
        ],
        gap=1,
    )
