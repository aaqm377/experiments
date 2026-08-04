"""Generate source-grounded H01 review surfaces for canonical experiments.

Each proposal is an inference from the canonical note's Goal and Rationale
only. Results and Conclusions are intentionally excluded to avoid converting
known outcomes into retrospective hypotheses. The generator never edits the
canonical Hypothesis section; promotion requires explicit reviewer approval.
"""

from __future__ import annotations

import argparse
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .hypothesis_catalog import HYPOTHESIS_DRAFTS, HypothesisDraft
from .legacy_evidence import discover_canonical_notes
from .migrate_obsidian import MigrationError
from .validation import _split_frontmatter


REVIEW_START_MARKER = "<!-- hypothesis-review:H01:start -->"
REVIEW_END_MARKER = "<!-- hypothesis-review:H01:end -->"
REVIEW_BLOCK = re.compile(
    re.escape(REVIEW_START_MARKER)
    + r".*?"
    + re.escape(REVIEW_END_MARKER),
    re.DOTALL,
)
DISPOSITION = re.compile(r"^- \*\*Disposition:\*\* `([^`]+)`$", re.MULTILINE)
APPROVED_DISPOSITIONS = {"accept", "accept-revised"}


@dataclass(frozen=True)
class HypothesisReviewPlan:
    """One canonical experiment's H01 review document."""

    canonical_note: Path
    family_id: str
    review_path: Path
    review_text: str
    draft: HypothesisDraft
    review_complete: bool


def _portable_path(source: Path, base: Path) -> str:
    return Path(os.path.relpath(source, base)).as_posix()


def _markdown_destination(path: str) -> str:
    return f"<{path}>" if any(character.isspace() for character in path) else path


def _section(body: str, name: str) -> str:
    marker = f"## {name}"
    if marker not in body:
        return ""
    value = body.split(marker, 1)[1]
    if "\n## " in value:
        value = value.split("\n## ", 1)[0]
    return value.strip()


def _frontmatter(path: Path) -> tuple[dict[str, object], str]:
    metadata, body, issues = _split_frontmatter(
        path.read_text(encoding="utf-8"),
        location=str(path),
    )
    if issues:
        raise MigrationError("; ".join(str(issue) for issue in issues))
    return metadata, body


def _source_text(value: str) -> str:
    lines = [
        line.strip()
        for line in value.splitlines()
        if line.strip() and not line.strip().startswith("<!--")
    ]
    return " ".join(lines) or "_Not recorded._"


def _existing_decision(path: Path) -> str | None:
    if not path.is_file():
        return None
    match = REVIEW_BLOCK.search(path.read_text(encoding="utf-8"))
    return match.group(0) if match else None


def _decision_block(draft: HypothesisDraft) -> str:
    return "\n".join(
        [
            REVIEW_START_MARKER,
            "- **Disposition:** `pending`",
            f"- **Final title:** {draft.title}",
            f"- **Final statement:** {draft.statement}",
            f"- **Final prediction:** {draft.prediction}",
            f"- **Final weakening result:** {draft.weakening_result}",
            "- **Reviewer notes:** _Add notes here._",
            REVIEW_END_MARKER,
        ]
    )


def _review_complete(text: str) -> bool:
    match = DISPOSITION.search(text)
    return bool(match and match.group(1) in APPROVED_DISPOSITIONS)


def plan_hypothesis_review(
    canonical_note: Path | str,
    *,
    experiment_root: Path | str,
) -> HypothesisReviewPlan:
    """Render one H01 review without editing the canonical note."""

    note = Path(canonical_note).resolve()
    root = Path(experiment_root).resolve()
    try:
        note.relative_to(root)
    except ValueError as error:
        raise MigrationError(f"{note}: note is outside the experiment root") from error
    metadata, body = _frontmatter(note)
    if metadata.get("note_role") != "canonical":
        raise MigrationError(f"{note}: hypothesis review accepts canonical notes only")
    run_id = note.parent.name
    draft = HYPOTHESIS_DRAFTS.get(run_id)
    if draft is None:
        raise MigrationError(f"{note}: no source-grounded H01 draft is registered")
    family_id = metadata.get("family_id")
    if not isinstance(family_id, str):
        raise MigrationError(f"{note}: missing family_id")
    review_path = note.parent / "evidence" / "hypothesis-review.md"
    review_directory = review_path.parent
    note_relative = _portable_path(note, review_directory)
    existing = _existing_decision(review_path)
    decision = existing or _decision_block(draft)
    blocks = [
        f"# Hypothesis review — {metadata.get('title', run_id)}",
        "",
        (
            "> Pre-Stage 9 H01 review surface. The proposal is an `[I]` inference "
            "from Goal and Rationale only; Results and Conclusions were not used."
        ),
        "",
        f"- **Canonical run:** `{metadata.get('canonical_run')}`",
        f"- **Experiment ID:** `{metadata.get('experiment_id')}`",
        f"- **Family:** `{family_id}`",
        (
            f"- **Experiment note:** [{note.name}]"
            f"({_markdown_destination(note_relative)})"
        ),
        "",
        "## Review instructions",
        "",
        (
            "Set **Disposition** to `accept` when the proposal is correct, "
            "`accept-revised` after editing the Final fields, or `reject` if a "
            "replacement hypothesis is still required. Only `accept` and "
            "`accept-revised` count as approved."
        ),
        "",
        (
            "The eventual canonical H01 will use **Final title**, **Final statement**, "
            "**Final prediction**, and **Final weakening result** exactly as reviewed."
        ),
        "",
        "## Source context",
        "",
        "### Goal — family-level objective",
        "",
        _source_text(_section(body, "Goal")),
        "",
        "### Rationale — experiment-specific reason",
        "",
        _source_text(_section(body, "Rationale")),
        "",
        "## Proposed H01",
        "",
        f"### H01 — {draft.title}",
        "",
        f"- **Proposed statement:** {draft.statement}",
        f"- **Prediction:** {draft.prediction}",
        f"- **Weakening result:** {draft.weakening_result}",
        f"- **Interpretation risk:** {draft.interpretation_risk}",
        "",
        "## Reviewer decision",
        "",
        decision,
    ]
    review_text = "\n".join(blocks).rstrip() + "\n"
    return HypothesisReviewPlan(
        canonical_note=note,
        family_id=family_id,
        review_path=review_path,
        review_text=review_text,
        draft=draft,
        review_complete=_review_complete(review_text),
    )


def plan_hypothesis_reviews(
    canonical_notes: Iterable[Path | str],
    *,
    experiment_root: Path | str,
) -> tuple[HypothesisReviewPlan, ...]:
    """Render a complete deterministic H01 review batch."""

    notes = tuple(canonical_notes)
    missing = sorted(
        Path(note).resolve().parent.name
        for note in notes
        if Path(note).resolve().parent.name not in HYPOTHESIS_DRAFTS
    )
    if missing:
        raise MigrationError("Missing H01 drafts: " + ", ".join(missing))
    return tuple(
        plan_hypothesis_review(note, experiment_root=experiment_root)
        for note in notes
    )


def render_review_index(
    plans: Iterable[HypothesisReviewPlan],
    *,
    index_path: Path | str,
) -> str:
    """Render the cross-experiment H01 approval queue."""

    batch = tuple(plans)
    index = Path(index_path).resolve()
    rows = [
        "| Experiment | Family | Proposed H01 | Review | Approved? |",
        "|---|---|---|---|---|",
    ]
    for plan in batch:
        relative = _portable_path(plan.review_path, index.parent)
        rows.append(
            f"| `{plan.canonical_note.parent.name}` | `{plan.family_id}` | "
            f"{plan.draft.title} | "
            f"[Open]({_markdown_destination(relative)}) | "
            f"{'Yes' if plan.review_complete else ''} |"
        )
    approved = sum(plan.review_complete for plan in batch)
    return (
        "\n".join(
            [
                "# Hypothesis Review Index",
                "",
                (
                    "Pre-Stage 9 queue for reviewing one source-grounded H01 "
                    "proposal per canonical experiment."
                ),
                "",
                f"- Canonical records: {len(batch)}",
                f"- Approved H01 proposals: {approved}",
                f"- Remaining: {len(batch) - approved}",
                "",
                *rows,
            ]
        ).rstrip()
        + "\n"
    )


def write_hypothesis_reviews(
    plans: Iterable[HypothesisReviewPlan],
    *,
    index_path: Path | str,
    force: bool = False,
) -> tuple[Path, ...]:
    """Write review surfaces and their consolidated index."""

    batch = tuple(plans)
    index = Path(index_path).resolve()
    existing = [plan.review_path for plan in batch if plan.review_path.exists()]
    if index.exists():
        existing.append(index)
    if existing and not force:
        raise MigrationError(
            "Refusing to overwrite existing hypothesis reviews: "
            + ", ".join(str(path) for path in existing)
        )
    written: list[Path] = []
    for plan in batch:
        plan.review_path.parent.mkdir(parents=True, exist_ok=True)
        plan.review_path.write_text(plan.review_text, encoding="utf-8")
        written.append(plan.review_path)
    index.parent.mkdir(parents=True, exist_ok=True)
    index.write_text(
        render_review_index(batch, index_path=index),
        encoding="utf-8",
    )
    written.append(index)
    return tuple(written)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate source-grounded H01 review surfaces.",
    )
    parser.add_argument("--experiment-root", required=True, type=Path)
    parser.add_argument("--index", required=True, type=Path)
    parser.add_argument("--write", action="store_true")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Regenerate reviews while preserving reviewer decision blocks.",
    )
    args = parser.parse_args()
    if args.force and not args.write:
        parser.error("--force requires --write")
    try:
        plans = plan_hypothesis_reviews(
            discover_canonical_notes(args.experiment_root),
            experiment_root=args.experiment_root,
        )
        if args.write:
            write_hypothesis_reviews(
                plans,
                index_path=args.index,
                force=args.force,
            )
    except MigrationError as error:
        parser.error(str(error))
    action = "WROTE" if args.write else "DRY RUN"
    print(
        f"{action}: {len(plans)} H01 review(s), "
        f"{sum(plan.review_complete for plan in plans)} approved."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
