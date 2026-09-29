"""Stateless presentation for the Run Hub experiment-record editor."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

import marimo as mo


@dataclass(frozen=True)
class RecordEditorState:
    error: str | None
    evidence_error: str | None
    evidence_message: str | None
    plan_error: str | None
    record: Any
    plan: Any
    save_error: str | None
    save_message: str | None


@dataclass(frozen=True)
class RecordEditorControls:
    conclusion_evidence: Any
    evidence_add: Any
    evidence_caption: Any
    evidence_source: Any
    entry_add: Any
    entry_form: Any
    entry_remove: Any
    entry_section: Any
    entry_selector: Any
    narrative_editor: Any
    narrative_section: Any
    reload: Any
    save: Any
    save_confirm: Any


def _issue_lines(issues: Sequence[Any]) -> str:
    return "\n".join(f"- `{issue.code}`: {issue.message}" for issue in issues)


def _evidence_inputs(controls: RecordEditorControls) -> Any:
    """Keep long source labels bounded and stack fields on narrow panels."""
    return mo.Html(
        '<style>'
        '.record-evidence-inputs marimo-ui-element,'
        '.record-evidence-inputs marimo-dropdown {'
        'display:block;min-width:0;max-width:100%;width:100%;}'
        '.record-evidence-inputs marimo-dropdown button {'
        'min-width:0;max-width:100%;width:100%;overflow:hidden;}'
        '.record-evidence-inputs marimo-dropdown button > span {'
        'min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}'
        '</style>'
        '<div class="record-evidence-inputs" style="display:grid;'
        'grid-template-columns:repeat(auto-fit,minmax(min(100%,20rem),1fr));'
        'gap:1rem;align-items:end;min-width:0;max-width:100%;width:100%;">'
        '<div style="min-width:0;max-width:100%;">'
        f'{controls.evidence_source.text}'
        '</div>'
        '<div style="min-width:0;max-width:100%;">'
        f'{controls.evidence_caption.text}'
        '</div>'
        '</div>'
    )


def _record_overview(record: Any) -> Any:
    metadata = record.metadata
    requested = record.requested_note_path.name
    canonical = record.canonical_note_path.name
    route_note = (
        f"Selected mirror `{requested}` redirects edits to canonical `{canonical}`."
        if record.is_mirror
        else f"Editing canonical record `{canonical}`."
    )
    return mo.vstack(
        [
            mo.md(
                "### Record overview\n"
                f"- **Title:** {metadata.get('title', '—')}\n"
                f"- **Family:** `{metadata.get('family_id', '—')}`\n"
                f"- **Run:** `{record.canonical_run}`\n"
                f"- **Review status:** `{metadata.get('review_status', '—')}`\n"
                f"- **Record file:** `{record.canonical_note_path}`"
            ),
            mo.callout(route_note, kind="info"),
        ],
        gap=0.5,
    )


def _evidence_table(record: Any) -> Any:
    rows = [
        {
            "Figure": figure.id,
            "Caption": figure.caption,
            "Supports": ", ".join(figure.supports) or "—",
            "SVG": str(figure.snapshot_path),
        }
        for figure in record.figures
    ]
    if not rows:
        return mo.callout(
            "No curated evidence figures are registered yet. Use the established "
            "evidence-curation workflow to add FNN figures.",
            kind="info",
        )
    return mo.ui.table(
        rows,
        selection=None,
        pagination=True,
        page_size=8,
        show_column_summaries=False,
        show_data_types=False,
        show_download=False,
        label="Approved curated evidence",
    )


def _plan_feedback(plan: Any) -> Any:
    if plan is None:
        return mo.callout("Record changes have not been prepared yet.", kind="info")
    if not plan.changed:
        return mo.callout("No unsaved record changes.", kind="info")
    if plan.blocking_issues:
        return mo.callout(
            "Resolve these new validation issues before saving:\n"
            + _issue_lines(plan.blocking_issues),
            kind="danger",
        )
    return mo.callout(
        "The proposed change is valid. Review the generated diff, then confirm "
        "the save below.",
        kind="success",
    )


def _validation_feedback(record: Any, plan: Any) -> Any:
    issues = plan.validation_issues if plan is not None else record.validation_issues
    if not issues:
        return mo.callout("The current record has no validation warnings.", kind="success")
    inherited = record.validation_issues
    if plan is not None and plan.blocking_issues:
        return mo.md("")
    return mo.callout(
        "Existing record warnings remain visible and are not changed by this "
        "edit:\n" + _issue_lines(inherited),
        kind="warn",
    )


def render_record_editor(
    state: RecordEditorState,
    controls: RecordEditorControls,
) -> Any:
    """Render the complete Run Hub record editor from explicit state/controls."""

    if state.error:
        return mo.vstack(
            [
                mo.md("### Experiment record"),
                controls.reload,
                mo.callout(state.error, kind="danger"),
            ],
            gap=1,
        )
    if state.record is None:
        return mo.vstack(
            [
                mo.md("### Experiment record"),
                controls.reload,
                mo.callout("Select an experiment run to load its record.", kind="info"),
            ],
            gap=1,
        )

    diff = (
        mo.accordion({"Review proposed Markdown diff": mo.plain_text(state.plan.diff_text)}, lazy=False)
        if state.plan is not None and state.plan.changed
        else mo.md("")
    )
    save_feedback = (
        mo.callout(state.save_error, kind="danger")
        if state.save_error
        else mo.callout(state.save_message, kind="success")
        if state.save_message
        else mo.md("")
    )
    evidence_feedback = (
        mo.callout(state.evidence_error, kind="danger")
        if state.evidence_error
        else mo.callout(state.evidence_message, kind="success")
        if state.evidence_message
        else mo.md("")
    )
    plan_error = mo.callout(state.plan_error, kind="danger") if state.plan_error else mo.md("")
    return mo.vstack(
        [
            mo.md(
                "### Experiment record\n"
                "Edit the canonical, run-level scientific record without opening "
                "its Markdown file. Generated plate and evidence blocks remain "
                "read-only."
            ),
            controls.reload,
            _record_overview(state.record),
            mo.md("#### Narrative sections"),
            mo.hstack([controls.narrative_section, controls.narrative_editor], widths=[1, 3], align="start", wrap=True, gap=1),
            mo.md("#### Structured research entries"),
            mo.hstack([controls.entry_section, controls.entry_selector], widths="equal", align="end", wrap=True, gap=1),
            mo.hstack([controls.entry_add, controls.entry_remove], justify="start", wrap=True, gap=0.75),
            controls.conclusion_evidence,
            controls.entry_form,
            mo.md("#### Curated evidence"),
            mo.md(
                "Choose an already-downloaded SVG, a saved `v1+` plot iteration, "
                "or an exported immutable `IFNN.svg` fit from the selected run. "
                "This creates the next immutable `F0X.svg` snapshot and copies its "
                "source provenance into the record."
            ),
            _evidence_inputs(controls),
            controls.evidence_add,
            evidence_feedback,
            _evidence_table(state.record),
            mo.md("#### Validation and save"),
            plan_error,
            _validation_feedback(state.record, state.plan),
            _plan_feedback(state.plan),
            diff,
            controls.save_confirm,
            controls.save,
            save_feedback,
        ],
        gap=1,
    )
