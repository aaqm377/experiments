"""Generate Stage 8 review surfaces for structured scientific claims.

The generator separates migrated Results prose into reviewable source
statements, labels each statement as evidence, inference, or unknown/action,
and suggests related curated figures. It never edits Conclusions or manifest
``supports`` lists; those changes require explicit reviewer dispositions.
"""

from __future__ import annotations

import argparse
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import yaml

from .legacy_evidence import discover_canonical_notes
from .migrate_obsidian import MigrationError
from .validation import _split_frontmatter


REVIEW_BLOCK = re.compile(
    r"<!-- conclusion-review:(S[0-9]{2,}):start -->.*?"
    r"<!-- conclusion-review:\1:end -->",
    re.DOTALL,
)
REVIEW_HEADING = re.compile(
    r"^### (S[0-9]{2,}) — `\[([EIU])\]` ([^\n]+)$",
    re.MULTILINE,
)
REVIEW_DISPOSITION = re.compile(
    r"^- \*\*Disposition:\*\* `([^`]+)`$",
    re.MULTILINE,
)
DATE_FIGURE_LABEL = re.compile(
    r"(?<![A-Za-z0-9_])"
    r"\d{6}(?:_[A-Za-z0-9_]+)?\s+-\s+.*?"
    r"(?:\bCondition\b(?:\s*\([^)]*\))?|"
    r"\bSingle Exponential Decay Fit\b)",
    re.IGNORECASE | re.DOTALL,
)
DATE_FIGURE_START = re.compile(
    r"(?<![A-Za-z0-9_])\d{6}(?:_[A-Za-z0-9_]+)?\s+-\s+"
)
LAYOUT_DUMP = re.compile(
    r"\b\d{6}\s+[A-Za-z0-9_ ]+\s+-\s+Layout1\b.*$",
    re.IGNORECASE | re.DOTALL,
)
SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+(?=[A-Z*])")
WORD = re.compile(r"[A-Za-z0-9]+")

RESULTS_REPAIRS = (
    (re.compile(r"Co\s+ndition", re.IGNORECASE), "Condition"),
    (re.compile(r"Conditi\s+on", re.IGNORECASE), "Condition"),
    (re.compile(r"Conditio\s+n", re.IGNORECASE), "Condition"),
    (re.compile(r"p\s+er Condition", re.IGNORECASE), "per Condition"),
    (re.compile(r"clear-\s+bottom", re.IGNORECASE), "clear-bottom"),
    (re.compile(r"opaqu\s+e", re.IGNORECASE), "opaque"),
    (re.compile(r"Intens\s+ity", re.IGNORECASE), "Intensity"),
    (re.compile(r"OD6\s+00", re.IGNORECASE), "OD600"),
    (re.compile(r"9\s+0%"), "90%"),
    (re.compile(r"10\s+0%"), "100%"),
    (re.compile(r"1\s+35"), "135"),
)
INFERENCE_CUES = (
    " seem",
    "seems",
    " likely",
    "unlikely",
    "possible",
    "potential",
    "could",
    "might",
    "due to",
    "suggest",
    "explanation",
    "assuming",
    "attributed",
    "reported",
    "reflect",
)
UNKNOWN_CUES = (
    "need to",
    "needs improvement",
    "moving forward",
    "next experiment",
    "next run",
    "will be",
    "will use",
    "will try",
    "going to",
    "i should",
    "should make",
    "try ",
    "repeat",
    "replate",
    "remake",
    "make new",
    "see if",
    "find a way",
    "check ",
    "test out",
    "uncertain",
)
STOPWORDS = {
    "a",
    "an",
    "and",
    "as",
    "at",
    "be",
    "by",
    "condition",
    "conditions",
    "for",
    "from",
    "in",
    "is",
    "it",
    "of",
    "on",
    "per",
    "the",
    "to",
    "was",
    "with",
}


@dataclass(frozen=True)
class StatementDraft:
    """One source-grounded statement proposed for human disposition."""

    statement_id: str
    text: str
    evidence_class: str
    proposed_disposition: str
    suggested_figures: tuple[str, ...]


@dataclass(frozen=True)
class ConclusionReviewPlan:
    """One canonical experiment's Stage 8 review document."""

    canonical_note: Path
    review_path: Path
    review_text: str
    statements: tuple[StatementDraft, ...]
    evidence_count: int
    inference_count: int
    unknown_count: int
    review_complete: bool


def _portable_path(source: Path, base: Path) -> str:
    return Path(os.path.relpath(source, base)).as_posix()


def _markdown_destination(path: str) -> str:
    return f"<{path}>" if any(character.isspace() for character in path) else path


def _frontmatter(path: Path) -> tuple[dict[str, Any], str]:
    metadata, body, issues = _split_frontmatter(
        path.read_text(encoding="utf-8"),
        location=str(path),
    )
    if issues:
        raise MigrationError("; ".join(str(issue) for issue in issues))
    return metadata, body


def _yaml_mapping(path: Path) -> dict[str, Any]:
    try:
        value = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as error:
        raise MigrationError(f"Could not read {path}: {error}") from error
    if not isinstance(value, dict):
        raise MigrationError(f"{path}: expected one YAML mapping")
    return value


def clean_results_narrative(body: str) -> str:
    """Remove migrated plot labels and plate-layout dumps from Results prose."""

    if "## Results" not in body or "## Conclusions" not in body:
        return ""
    value = body.split("## Results", 1)[1].split("## Conclusions", 1)[0]
    value = value.split("### Legacy evidence inventory", 1)[0]
    value = value.split("### Processed subexperiments", 1)[0]
    value = value.split("### Curated evidence", 1)[0]
    for pattern, replacement in RESULTS_REPAIRS:
        value = pattern.sub(replacement, value)

    first_label = DATE_FIGURE_START.search(value)
    if first_label is not None:
        prefix = value[: first_label.start()]
        if len(prefix) > 300 or prefix.count("IPTG") > 3:
            value = value[first_label.start() :]
    value = DATE_FIGURE_LABEL.sub(" ", value)
    value = LAYOUT_DUMP.sub("", value)
    value = value.replace("\\", " ")
    value = re.sub(r"=+", " ", value)
    value = re.sub(r"[ \t]+", " ", value)
    value = re.sub(r"\n{3,}", "\n\n", value)
    return value.strip(" .\n")


def _statements(narrative: str) -> tuple[str, ...]:
    if not narrative:
        return ()
    output: list[str] = []
    for line in narrative.splitlines():
        value = re.sub(r"^\s*[-*]\s*", "", line).strip()
        value = re.sub(r"^\s*#{1,6}\s*", "", value).strip()
        value = value.strip("* ")
        if not value:
            continue
        for sentence in SENTENCE_BOUNDARY.split(value):
            sentence = sentence.strip(" .")
            if not sentence or sentence.endswith(":"):
                continue
            if len(sentence) < 5:
                continue
            output.append(sentence)
    return tuple(dict.fromkeys(output))


def _classify(statement: str) -> tuple[str, str]:
    normalized = " " + statement.lower()
    if "?" in statement or any(cue in normalized for cue in UNKNOWN_CUES):
        return "U", "gap-or-next-step"
    if any(cue in normalized for cue in INFERENCE_CUES):
        return "I", "interpretation"
    return "E", "candidate-conclusion"


def _tokens(value: str) -> set[str]:
    return {
        token.lower()
        for token in WORD.findall(value)
        if len(token) > 1 and token.lower() not in STOPWORDS
    }


def _suggest_figures(
    statement: str,
    figures: list[dict[str, Any]],
    *,
    evidence_class: str,
) -> tuple[str, ...]:
    if evidence_class == "U" or not figures:
        return ()
    if len(figures) == 1:
        figure_id = figures[0].get("id")
        return (figure_id,) if isinstance(figure_id, str) else ()
    statement_tokens = _tokens(statement)
    scored: list[tuple[int, str]] = []
    for figure in figures:
        figure_id = figure.get("id")
        caption = figure.get("caption")
        source = figure.get("source")
        plot_id = source.get("plot_id") if isinstance(source, dict) else ""
        run_id = source.get("run_id") if isinstance(source, dict) else ""
        if not isinstance(figure_id, str):
            continue
        figure_tokens = _tokens(f"{caption or ''} {plot_id or ''} {run_id or ''}")
        scored.append((len(statement_tokens & figure_tokens), figure_id))
    if not any(score for score, _ in scored):
        return ()
    return tuple(figure_id for score, figure_id in scored if score > 0)


def _existing_decisions(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}
    return {
        match.group(1): match.group(0)
        for match in REVIEW_BLOCK.finditer(path.read_text(encoding="utf-8"))
    }


def _markdown_section(text: str, heading: str, next_heading: str | None) -> str:
    """Return one level-two Markdown section body without its heading."""

    marker = f"## {heading}"
    if marker not in text:
        return ""
    value = text.split(marker, 1)[1]
    if next_heading is not None:
        next_marker = f"## {next_heading}"
        if next_marker in value:
            value = value.split(next_marker, 1)[0]
    return value.strip()


def _existing_manual_review(
    path: Path,
    *,
    generated_ids: set[str],
) -> tuple[str, str, tuple[StatementDraft, ...]] | None:
    """Preserve review statements added outside the Results-derived queue."""

    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    statement_review = _markdown_section(text, "Statement review", None)
    headings = tuple(REVIEW_HEADING.finditer(statement_review))
    existing_ids = {match.group(1) for match in headings}
    if not headings or existing_ids <= generated_ids:
        return None

    drafts: list[StatementDraft] = []
    for index, match in enumerate(headings):
        end = headings[index + 1].start() if index + 1 < len(headings) else None
        block = statement_review[match.end() : end]
        quoted = re.search(r"^>\s*(.+)$", block, re.MULTILINE)
        drafts.append(
            StatementDraft(
                statement_id=match.group(1),
                text=quoted.group(1).strip() if quoted else "",
                evidence_class=match.group(2),
                proposed_disposition=match.group(3).strip(),
                suggested_figures=(),
            )
        )
    cleaned_source = _markdown_section(
        text,
        "Cleaned Results source",
        "Evidence ledger",
    )
    return cleaned_source, statement_review, tuple(drafts)


def _review_is_complete(review_text: str, statement_count: int) -> bool:
    """Return whether every statement has a non-pending disposition."""

    dispositions = REVIEW_DISPOSITION.findall(review_text)
    return (
        statement_count > 0
        and len(dispositions) >= statement_count
        and all(value != "pending" for value in dispositions)
    )


def _decision_block(statement: StatementDraft) -> str:
    figures = (
        ", ".join(f"`{figure_id}`" for figure_id in statement.suggested_figures)
        if statement.suggested_figures
        else "`—`"
    )
    return "\n".join(
        [
            f"<!-- conclusion-review:{statement.statement_id}:start -->",
            "- **Disposition:** `pending`",
            "- **Final claim:** _Edit only if promoting to a conclusion._",
            f"- **Evidence figures:** {figures}",
            "- **Reviewer notes:** _Add notes here._",
            f"<!-- conclusion-review:{statement.statement_id}:end -->",
        ]
    )


def plan_conclusion_review(
    canonical_note: Path | str,
    *,
    experiment_root: Path | str,
) -> ConclusionReviewPlan:
    """Render one source-audit review while preserving manual decisions."""

    note = Path(canonical_note).resolve()
    root = Path(experiment_root).resolve()
    try:
        note.relative_to(root)
    except ValueError as error:
        raise MigrationError(
            f"{note}: canonical note is outside the experiment root"
        ) from error
    metadata, body = _frontmatter(note)
    if metadata.get("note_role") != "canonical":
        raise MigrationError(f"{note}: Stage 8 accepts canonical notes only")
    manifest_value = metadata.get("evidence_manifest")
    if not isinstance(manifest_value, str):
        raise MigrationError(f"{note}: missing evidence_manifest")
    manifest_path = (note.parent / manifest_value).resolve()
    manifest = _yaml_mapping(manifest_path)
    figures = manifest.get("figures")
    if not isinstance(figures, list):
        raise MigrationError(f"{manifest_path}: figures must be a list")

    narrative = clean_results_narrative(body)
    drafts: list[StatementDraft] = []
    for index, statement in enumerate(_statements(narrative), start=1):
        evidence_class, disposition = _classify(statement)
        drafts.append(
            StatementDraft(
                statement_id=f"S{index:02d}",
                text=statement,
                evidence_class=evidence_class,
                proposed_disposition=disposition,
                suggested_figures=_suggest_figures(
                    statement,
                    figures,
                    evidence_class=evidence_class,
                ),
            )
        )

    review_path = note.parent / "evidence" / "conclusion-review.md"
    existing = _existing_decisions(review_path)
    manual_review = _existing_manual_review(
        review_path,
        generated_ids={draft.statement_id for draft in drafts},
    )
    review_narrative = narrative
    manual_statement_review: str | None = None
    if manual_review is not None:
        review_narrative, manual_statement_review, manual_drafts = manual_review
        drafts = list(manual_drafts)
    review_directory = review_path.parent
    note_relative = _portable_path(note, review_directory)
    manifest_relative = _portable_path(manifest_path, review_directory)
    blocks = [
        f"# Conclusion review — {metadata.get('title', note.parent.name)}",
        "",
        (
            "> Stage 8 source-audit surface. `[E]` is directly reported, `[I]` "
            "is interpretation or causal explanation, and `[U]` is an unknown, "
            "plan, or next step. Labels are draft classifications, not verdicts."
        ),
        "",
        f"- **Canonical run:** `{metadata.get('canonical_run')}`",
        f"- **Experiment ID:** `{metadata.get('experiment_id')}`",
        f"- **Experiment note:** [{note.name}]({_markdown_destination(note_relative)})",
        (
            f"- **Evidence manifest:** [{manifest_path.name}]"
            f"({_markdown_destination(manifest_relative)})"
        ),
        f"- **Curated figures:** {len(figures)}",
        "",
        "## Review instructions",
        "",
        (
            "Set **Disposition** to `promote`, `interpretation`, `limitation`, "
            "`next-experiment`, `reject`, or leave it `pending`. For "
            "`promote`, replace **Final claim** with the exact conclusion "
            "wording and keep only the `FNN` figures that directly support it."
        ),
        "",
        (
            "Suggested figures are lexical candidates for review, not asserted "
            "support relationships. Use `—` when no curated figure directly "
            "supports the statement."
        ),
        "",
        "## Cleaned Results source",
        "",
        review_narrative
        or "_No narrative interpretation was recorded in Results._",
        "",
        "## Evidence ledger",
        "",
        "| Figure | Caption | Source run | Snapshot |",
        "|---|---|---|---|",
    ]
    for figure in figures:
        if not isinstance(figure, dict):
            continue
        figure_id = figure.get("id")
        snapshot = figure.get("snapshot")
        source = figure.get("source")
        source_run = source.get("run_id") if isinstance(source, dict) else "—"
        snapshot_path = (
            manifest_path.parent / snapshot
            if isinstance(snapshot, str)
            else manifest_path.parent
        )
        relative = _portable_path(snapshot_path, review_directory)
        blocks.append(
            f"| `{figure_id}` | {figure.get('caption')} | `{source_run}` | "
            f"[Open]({_markdown_destination(relative)}) |"
        )
    blocks.extend(["", "## Statement review"])
    if manual_statement_review is not None:
        blocks.extend(["", manual_statement_review])
    elif not drafts:
        blocks.extend(
            [
                "",
                (
                    "_No claim draft was generated because the source contains "
                    "figures without narrative interpretation._"
                ),
            ]
        )
    for statement in (() if manual_statement_review is not None else drafts):
        blocks.extend(
            [
                "",
                (
                    f"### {statement.statement_id} — "
                    f"`[{statement.evidence_class}]` "
                    f"{statement.proposed_disposition}"
                ),
                "",
                f"> {statement.text}",
                "",
                existing.get(
                    statement.statement_id,
                    _decision_block(statement),
                ),
            ]
        )
    evidence_count = sum(draft.evidence_class == "E" for draft in drafts)
    inference_count = sum(draft.evidence_class == "I" for draft in drafts)
    unknown_count = sum(draft.evidence_class == "U" for draft in drafts)
    review_text = "\n".join(blocks).rstrip() + "\n"
    return ConclusionReviewPlan(
        canonical_note=note,
        review_path=review_path,
        review_text=review_text,
        statements=tuple(drafts),
        evidence_count=evidence_count,
        inference_count=inference_count,
        unknown_count=unknown_count,
        review_complete=_review_is_complete(review_text, len(drafts)),
    )


def plan_conclusion_reviews(
    canonical_notes: Iterable[Path | str],
    *,
    experiment_root: Path | str,
) -> tuple[ConclusionReviewPlan, ...]:
    """Render a deterministic Stage 8 review batch."""

    return tuple(
        plan_conclusion_review(note, experiment_root=experiment_root)
        for note in canonical_notes
    )


def render_review_index(
    plans: Iterable[ConclusionReviewPlan],
    *,
    index_path: Path | str,
) -> str:
    """Render the cross-experiment Stage 8 queue."""

    batch = tuple(plans)
    index = Path(index_path).resolve()
    rows = [
        "| Experiment | Statements | Evidence | Inference | Unknown/action | Review | Done? |",
        "|---|---:|---:|---:|---:|---|---|",
    ]
    for plan in batch:
        relative = _portable_path(plan.review_path, index.parent)
        rows.append(
            f"| `{plan.canonical_note.parent.name}` | {len(plan.statements)} | "
            f"{plan.evidence_count} | {plan.inference_count} | "
            f"{plan.unknown_count} | "
            f"[Open]({_markdown_destination(relative)}) | "
            f"{'Done' if plan.review_complete else ''} |"
        )
    return (
        "\n".join(
            [
                "# Stage 8 Conclusion Review Index",
                "",
                (
                    "Source-audit queue for separating migrated Results prose "
                    "into reviewed conclusions, interpretations, limitations, "
                    "and next experiments."
                ),
                "",
                f"- Canonical records: {len(batch)}",
                f"- Draft statements: {sum(len(plan.statements) for plan in batch)}",
                f"- Directly reported (`E`): {sum(plan.evidence_count for plan in batch)}",
                f"- Interpretive (`I`): {sum(plan.inference_count for plan in batch)}",
                f"- Unknown/action (`U`): {sum(plan.unknown_count for plan in batch)}",
                "",
                *rows,
            ]
        ).rstrip()
        + "\n"
    )


def write_conclusion_reviews(
    plans: Iterable[ConclusionReviewPlan],
    *,
    index_path: Path | str,
    force: bool = False,
) -> tuple[Path, ...]:
    """Write review surfaces and a consolidated index."""

    batch = tuple(plans)
    index = Path(index_path).resolve()
    existing = [
        plan.review_path for plan in batch if plan.review_path.exists()
    ]
    if index.exists():
        existing.append(index)
    if existing and not force:
        raise MigrationError(
            "Refusing to overwrite existing conclusion reviews: "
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
        description="Generate Stage 8 structured-conclusion review surfaces.",
    )
    parser.add_argument(
        "--experiment-root",
        required=True,
        type=Path,
        help="Repository experiment_data directory.",
    )
    parser.add_argument(
        "--index",
        required=True,
        type=Path,
        help="Consolidated Stage 8 review index.",
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Write review Markdown. The default is a dry run.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Regenerate reviews while preserving decision blocks.",
    )
    args = parser.parse_args()
    if args.force and not args.write:
        parser.error("--force requires --write")
    try:
        plans = plan_conclusion_reviews(
            discover_canonical_notes(args.experiment_root),
            experiment_root=args.experiment_root,
        )
        if args.write:
            write_conclusion_reviews(
                plans,
                index_path=args.index,
                force=args.force,
            )
    except MigrationError as error:
        parser.error(str(error))
    action = "WROTE" if args.write else "DRY RUN"
    print(
        f"{action}: {len(plans)} review(s), "
        f"{sum(len(plan.statements) for plan in plans)} statement(s)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
