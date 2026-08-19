"""Generate Stage 8 review surfaces for structured scientific claims.

The generator separates migrated Results prose into reviewable source
statements, labels each statement as evidence, inference, or unknown/action,
and suggests related curated figures. Canonical records and manifest ``supports``
lists change only through the explicit, approval-gated promotion path.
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
from .research_records import extract_record_entities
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
REVIEW_FIELD = re.compile(
    r"^- \*\*(?P<name>[^*]+):\*\*\s*(?P<value>.*)$",
    re.MULTILINE,
)
REVIEW_QUOTE = re.compile(r"^>\s*(?P<value>.+)$", re.MULTILINE)
REVIEW_SOURCE_MARKER = "conclusion-review:"
SOURCE_REVIEW_FIELD = re.compile(
    r"^- \*\*Source review:\*\*\s*(?P<value>[^\n]+)$",
    re.MULTILINE,
)
SECTION_BODY = re.compile(
    r"(?ms)^## (?P<name>[^\n]+)\s*$\n(?P<body>.*?)(?=^## |\Z)"
)
FIGURE_ID = re.compile(r"\b(F[0-9]{2,})\b")
PROMOTABLE_DISPOSITIONS = {
    "promote",
    "interpretation",
    "limitation",
    "next-experiment",
    "next-experiments",
}
REJECTED_DISPOSITIONS = {"reject", "rejected"}
MIGRATED_CONCLUSIONS_PLACEHOLDER = (
    "_The migrated source analysis has not yet been separated into structured "
    "claims; see Results._"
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


@dataclass(frozen=True)
class ReviewedStatement:
    """One human-dispositioned Stage 8 statement ready for canonical promotion."""

    statement_id: str
    source_text: str
    disposition: str
    final_claim: str
    reviewer_notes: str
    figures: tuple[str, ...]


@dataclass(frozen=True)
class ConclusionPromotionPlan:
    """One preflighted canonical record and evidence-manifest update."""

    canonical_note: Path
    manifest_path: Path
    source_note_text: str
    source_manifest_text: str
    note_text: str
    manifest_text: str
    conclusion_count: int
    interpretation_count: int
    limitation_count: int
    next_experiment_count: int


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


def _clean_review_value(value: str) -> str:
    """Remove review-template formatting without changing the reviewed wording."""

    return value.strip().strip("_").strip()


def _is_placeholder(value: str) -> bool:
    cleaned = _clean_review_value(value)
    return not cleaned or cleaned in {"Add notes here.", "Edit only if promoting to a conclusion."}


def _reviewed_statements(review_text: str, *, path: Path) -> tuple[ReviewedStatement, ...]:
    """Parse bounded reviewer decisions, retaining their source statement text."""

    output: list[ReviewedStatement] = []
    for block_match in REVIEW_BLOCK.finditer(review_text):
        statement_id = block_match.group(1)
        prior = review_text[: block_match.start()]
        headings = list(REVIEW_HEADING.finditer(prior))
        if not headings or headings[-1].group(1) != statement_id:
            raise MigrationError(f"{path}: could not locate source text for {statement_id}")
        heading = headings[-1]
        source_region = review_text[heading.end() : block_match.start()]
        quote = REVIEW_QUOTE.search(source_region)
        fields = {
            field.group("name").strip(): _clean_review_value(field.group("value"))
            for field in REVIEW_FIELD.finditer(block_match.group(0))
        }
        disposition = fields.get("Disposition", "").strip("`").strip()
        if not disposition or disposition == "pending":
            raise MigrationError(f"{path}: {statement_id} is still pending")
        if disposition not in PROMOTABLE_DISPOSITIONS | REJECTED_DISPOSITIONS:
            raise MigrationError(
                f"{path}: {statement_id} has unsupported disposition {disposition!r}"
            )
        evidence = fields.get("Evidence figures", "")
        output.append(
            ReviewedStatement(
                statement_id=statement_id,
                source_text=_clean_review_value(quote.group("value")) if quote else "",
                disposition=("next-experiment" if disposition == "next-experiments" else disposition),
                final_claim=fields.get("Final claim", ""),
                reviewer_notes=fields.get("Reviewer notes", ""),
                figures=tuple(dict.fromkeys(FIGURE_ID.findall(evidence))),
            )
        )
    return tuple(output)


def _promotion_text(statement: ReviewedStatement) -> str:
    """Choose reviewer-authored wording, falling back to the reviewed source text."""

    for value in (statement.final_claim, statement.reviewer_notes, statement.source_text):
        if not _is_placeholder(value):
            return _clean_review_value(value)
    raise MigrationError(
        f"{statement.statement_id}: no reviewed wording is available for promotion"
    )


def _conclusion_claim(statement: ReviewedStatement) -> tuple[str, str]:
    """Return a claim and its wording provenance for an approved promotion."""

    if not _is_placeholder(statement.final_claim):
        return _clean_review_value(statement.final_claim), "reviewer final claim"
    if not _is_placeholder(statement.reviewer_notes):
        return _clean_review_value(statement.reviewer_notes), "reviewer notes"
    if statement.source_text:
        return statement.source_text, "approved source statement"
    raise MigrationError(
        f"{statement.statement_id}: promoted decision has no claim wording"
    )


def _section_body(text: str, name: str, *, path: Path) -> tuple[int, int, str]:
    for match in SECTION_BODY.finditer(text):
        if match.group("name").strip() == name:
            return match.start("body"), match.end("body"), match.group("body").strip()
    raise MigrationError(f"{path}: missing ## {name} section")


def _replace_section_body(text: str, name: str, body: str, *, path: Path) -> str:
    start, end, _ = _section_body(text, name, path=path)
    return text[:start] + body.rstrip() + "\n\n" + text[end:]


def _append_section_entries(
    text: str,
    name: str,
    entries: list[str],
    *,
    placeholders: set[str],
    path: Path,
) -> str:
    if not entries:
        return text
    _, _, current = _section_body(text, name, path=path)
    base = "" if current in placeholders else current.rstrip()
    updated = "\n\n".join(part for part in (base, *entries) if part)
    return _replace_section_body(text, name, updated, path=path)


def _remove_placeholder_when_populated(
    text: str,
    name: str,
    *,
    placeholder: str,
    generated_heading: str,
    path: Path,
) -> str:
    """Drop only a legacy empty marker once reviewed entries own the section."""

    _, _, current = _section_body(text, name, path=path)
    if placeholder not in current or generated_heading not in current:
        return text
    cleaned = current.replace(placeholder, "").strip()
    return _replace_section_body(text, name, cleaned, path=path)


def _deduplicate_review_limitations(text: str, *, path: Path) -> str:
    """Remove only repeated generated limitation blocks with the same review key."""

    _, _, body = _section_body(text, "Limitations", path=path)
    headings = list(re.finditer(r"^### L[0-9]{2,}\b.*$", body, re.MULTILINE))
    if not headings:
        return text
    prefix = body[: headings[0].start()].strip()
    kept: list[str] = []
    seen: set[str] = set()
    for index, heading in enumerate(headings):
        end = headings[index + 1].start() if index + 1 < len(headings) else len(body)
        block = body[heading.start() : end].strip()
        marker = SOURCE_REVIEW_FIELD.search(block)
        source = marker.group("value").strip() if marker else ""
        if source and source in seen:
            continue
        if source:
            seen.add(source)
        kept.append(block)
    updated = "\n\n".join(part for part in (prefix, *kept) if part)
    return _replace_section_body(text, "Limitations", updated, path=path)


def _next_identifier(existing: tuple[object, ...], prefix: str) -> int:
    numbers = [
        int(entity.id[len(prefix) :])
        for entity in existing
        if getattr(entity, "id", "").startswith(prefix)
        and getattr(entity, "id", "")[len(prefix) :].isdigit()
    ]
    return max(numbers, default=0) + 1


def _numbered_limitations(body: str) -> int:
    numbers = [int(value) for value in re.findall(r"^### L([0-9]{2,})\b", body, re.MULTILINE)]
    return max(numbers, default=0) + 1


def _source_key(statement: ReviewedStatement) -> str:
    return f"{REVIEW_SOURCE_MARKER}{statement.statement_id}"


def _render_conclusion(statement: ReviewedStatement, identifier: str) -> str:
    claim, wording_source = _conclusion_claim(statement)
    return "\n".join(
        [
            f"### {identifier} — Reviewed Stage 8 conclusion {statement.statement_id}",
            "",
            f"- **Claim:** {claim}",
            f"- **Evidence:** {', '.join(statement.figures) if statement.figures else '—'}",
            "- **Confidence:** reviewed",
            "- **Status:** accepted",
            f"- **Claim wording:** {wording_source}",
            f"- **Source review:** {_source_key(statement)}",
        ]
    )


def _render_interpretation(statement: ReviewedStatement, identifier: str) -> str:
    return "\n".join(
        [
            f"### {identifier} — Reviewed Stage 8 interpretation {statement.statement_id}",
            "",
            f"- **Idea:** {_promotion_text(statement)}",
            f"- **Rationale:** {statement.source_text or '_Not recorded._'}",
            f"- **Connection:** Evidence figures: {', '.join(statement.figures) if statement.figures else '—'}.",
            "- **Status:** reviewed-interpretation",
            f"- **Source review:** {_source_key(statement)}",
        ]
    )


def _render_next_experiment(statement: ReviewedStatement, identifier: str) -> str:
    return "\n".join(
        [
            f"### {identifier} — Reviewed Stage 8 next experiment {statement.statement_id}",
            "",
            f"- **Question:** {_promotion_text(statement)}",
            "- **Comparison:** _Not recorded._",
            "- **Measurement:** _Not recorded._",
            "- **Decision criterion:** _Not recorded._",
            "- **Status:** proposed",
            f"- **Source review:** {_source_key(statement)}",
        ]
    )


def _render_limitation(statement: ReviewedStatement, identifier: str) -> str:
    return "\n".join(
        [
            f"### {identifier} — Reviewed Stage 8 limitation {statement.statement_id}",
            "",
            f"- **Limitation:** {_promotion_text(statement)}",
            f"- **Source statement:** {statement.source_text or '_Not recorded._'}",
            f"- **Evidence figures:** {', '.join(statement.figures) if statement.figures else '—'}",
            "- **Status:** reviewed",
            f"- **Source review:** {_source_key(statement)}",
        ]
    )


def _manifest_with_supports(
    manifest: dict[str, Any],
    supports: dict[str, tuple[str, ...]],
    *,
    path: Path,
) -> dict[str, Any]:
    """Add only reviewed Cnn relationships to the cited curated figures."""

    figures = manifest.get("figures")
    if not isinstance(figures, list):
        raise MigrationError(f"{path}: figures must be a list")
    by_id = {
        figure.get("id"): figure
        for figure in figures
        if isinstance(figure, dict) and isinstance(figure.get("id"), str)
    }
    for conclusion_id, figure_ids in supports.items():
        for figure_id in figure_ids:
            figure = by_id.get(figure_id)
            if figure is None:
                raise MigrationError(
                    f"{path}: {conclusion_id} cites unknown curated figure {figure_id}"
                )
            existing = figure.get("supports", [])
            if not isinstance(existing, list) or not all(isinstance(item, str) for item in existing):
                raise MigrationError(f"{path}: {figure_id}.supports must be a list of strings")
            if conclusion_id not in existing:
                figure["supports"] = [*existing, conclusion_id]
    return manifest


def plan_conclusion_promotions(
    plans: Iterable[ConclusionReviewPlan],
) -> tuple[ConclusionPromotionPlan, ...]:
    """Preflight all reviewed Stage 8 decisions without overwriting record content."""

    promotions: list[ConclusionPromotionPlan] = []
    for plan in plans:
        if not plan.review_path.is_file():
            continue
        review_text = plan.review_path.read_text(encoding="utf-8")
        statements = _reviewed_statements(review_text, path=plan.review_path)
        if not statements:
            continue
        note = plan.canonical_note
        note_text = note.read_text(encoding="utf-8")
        metadata, _, issues = _split_frontmatter(note_text, location=str(note))
        if issues:
            raise MigrationError("; ".join(str(issue) for issue in issues))
        manifest_value = metadata.get("evidence_manifest")
        if not isinstance(manifest_value, str):
            raise MigrationError(f"{note}: missing evidence_manifest")
        manifest_path = (note.parent / manifest_value).resolve()
        manifest_text = manifest_path.read_text(encoding="utf-8")
        manifest = _yaml_mapping(manifest_path)
        entities = extract_record_entities(note_text, path=note)
        seen_sources = {
            entity.fields.get("Source review", "").strip()
            for entity in entities
            if entity.fields.get("Source review", "").strip()
        }
        seen_sources.update(
            match.group("value").strip()
            for match in SOURCE_REVIEW_FIELD.finditer(note_text)
        )
        current = note_text
        next_c = _next_identifier(entities, "C")
        next_i = _next_identifier(entities, "I")
        next_x = _next_identifier(entities, "X")
        _, _, limitation_body = _section_body(current, "Limitations", path=note)
        next_l = _numbered_limitations(limitation_body)
        conclusions: list[str] = []
        interpretations: list[str] = []
        limitations: list[str] = []
        next_experiments: list[str] = []
        supports: dict[str, tuple[str, ...]] = {}
        for statement in statements:
            if statement.disposition in REJECTED_DISPOSITIONS:
                continue
            source_key = _source_key(statement)
            if source_key in seen_sources:
                continue
            if statement.disposition == "promote":
                identifier = f"C{next_c:02d}"
                next_c += 1
                conclusions.append(_render_conclusion(statement, identifier))
                supports[identifier] = statement.figures
            elif statement.disposition == "interpretation":
                identifier = f"I{next_i:02d}"
                next_i += 1
                interpretations.append(_render_interpretation(statement, identifier))
            elif statement.disposition == "limitation":
                identifier = f"L{next_l:02d}"
                next_l += 1
                limitations.append(_render_limitation(statement, identifier))
            elif statement.disposition == "next-experiment":
                identifier = f"X{next_x:02d}"
                next_x += 1
                next_experiments.append(_render_next_experiment(statement, identifier))
            else:  # Guarded by _reviewed_statements.
                raise AssertionError(statement.disposition)
        current = _append_section_entries(
            current,
            "Conclusions",
            conclusions,
            placeholders={MIGRATED_CONCLUSIONS_PLACEHOLDER, "_Not recorded._"},
            path=note,
        )
        current = _append_section_entries(
            current,
            "Ideas",
            interpretations,
            placeholders={"_Not recorded._"},
            path=note,
        )
        current = _append_section_entries(
            current,
            "Next experiments",
            next_experiments,
            placeholders={"_Not recorded._"},
            path=note,
        )
        current = _append_section_entries(
            current,
            "Limitations",
            limitations,
            placeholders={
                "_Not recorded._",
                "_None recorded._",
                "_Not recorded in the source breakdown._",
            },
            path=note,
        )
        current = _remove_placeholder_when_populated(
            current,
            "Limitations",
            placeholder="_Not recorded in the source breakdown._",
            generated_heading="### L",
            path=note,
        )
        current = _deduplicate_review_limitations(current, path=note)
        if supports:
            manifest = _manifest_with_supports(manifest, supports, path=manifest_path)
            updated_manifest = yaml.safe_dump(manifest, sort_keys=False, allow_unicode=True)
        else:
            updated_manifest = manifest_text
        promotions.append(
            ConclusionPromotionPlan(
                canonical_note=note,
                manifest_path=manifest_path,
                source_note_text=note_text,
                source_manifest_text=manifest_text,
                note_text=current,
                manifest_text=updated_manifest,
                conclusion_count=len(conclusions),
                interpretation_count=len(interpretations),
                limitation_count=len(limitations),
                next_experiment_count=len(next_experiments),
            )
        )
    return tuple(promotions)


def write_conclusion_promotions(
    promotions: Iterable[ConclusionPromotionPlan],
) -> tuple[Path, ...]:
    """Apply a fully preflighted Stage 8 promotion batch with source guards."""

    batch = tuple(promotions)
    for promotion in batch:
        if promotion.canonical_note.read_text(encoding="utf-8") != promotion.source_note_text:
            raise MigrationError(f"{promotion.canonical_note}: canonical note changed after preflight")
        if promotion.manifest_path.read_text(encoding="utf-8") != promotion.source_manifest_text:
            raise MigrationError(f"{promotion.manifest_path}: evidence manifest changed after preflight")
    written: list[Path] = []
    for promotion in batch:
        if promotion.note_text != promotion.source_note_text:
            promotion.canonical_note.write_text(promotion.note_text, encoding="utf-8")
            written.append(promotion.canonical_note)
        if promotion.manifest_text != promotion.source_manifest_text:
            promotion.manifest_path.write_text(promotion.manifest_text, encoding="utf-8")
            written.append(promotion.manifest_path)
    return tuple(written)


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
    parser.add_argument(
        "--promote-reviewed",
        action="store_true",
        help=(
            "Promote reviewed Stage 8 decisions into canonical records without "
            "rewriting review surfaces. Requires --write."
        ),
    )
    args = parser.parse_args()
    if args.force and not args.write:
        parser.error("--force requires --write")
    if args.promote_reviewed and not args.write:
        parser.error("--promote-reviewed requires --write")
    try:
        plans = plan_conclusion_reviews(
            discover_canonical_notes(args.experiment_root),
            experiment_root=args.experiment_root,
        )
        if args.write and args.promote_reviewed:
            promotions = plan_conclusion_promotions(plans)
            write_conclusion_promotions(promotions)
        elif args.write:
            write_conclusion_reviews(
                plans,
                index_path=args.index,
                force=args.force,
            )
    except MigrationError as error:
        parser.error(str(error))
    action = "WROTE" if args.write else "DRY RUN"
    if args.promote_reviewed:
        print(
            f"{action}: {len(promotions)} promoted record(s), "
            f"{sum(plan.conclusion_count for plan in promotions)} conclusion(s), "
            f"{sum(plan.interpretation_count for plan in promotions)} interpretation(s), "
            f"{sum(plan.limitation_count for plan in promotions)} limitation(s), and "
            f"{sum(plan.next_experiment_count for plan in promotions)} next experiment(s)."
        )
    else:
        print(
            f"{action}: {len(plans)} review(s), "
            f"{sum(len(plan.statements) for plan in plans)} statement(s)."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
