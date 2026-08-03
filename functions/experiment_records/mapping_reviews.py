"""Render human-facing Markdown reviews for Stage 5 evidence mappings."""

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
from .validation import _split_frontmatter, validate_experiment_note


REVIEW_BLOCK = re.compile(
    r"<!-- mapping-review:(L[0-9]{2,}):start -->.*?"
    r"<!-- mapping-review:\1:end -->",
    re.DOTALL,
)


@dataclass(frozen=True)
class MappingReviewPlan:
    """One rendered canonical mapping review."""

    canonical_note: Path
    review_path: Path
    review_text: str
    total: int
    matched: int
    ambiguous: int
    unmatched: int
    needs_regeneration: int

    @property
    def requires_review(self) -> bool:
        return any(
            (
                self.ambiguous,
                self.unmatched,
                self.needs_regeneration,
            )
        )


def _frontmatter(path: Path) -> tuple[dict[str, Any], str]:
    metadata, body, issues = _split_frontmatter(
        path.read_text(encoding="utf-8"),
        location=str(path),
    )
    if issues:
        raise MigrationError("; ".join(str(issue) for issue in issues))
    return metadata, body


def _mapping(path: Path) -> dict[str, Any]:
    try:
        value = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as error:
        raise MigrationError(f"Could not read {path}: {error}") from error
    if not isinstance(value, dict):
        raise MigrationError(f"{path}: expected one YAML mapping")
    return value


def _portable_path(source: Path, base: Path) -> str:
    return Path(os.path.relpath(source, base)).as_posix()


def _markdown_destination(path: str) -> str:
    return f"<{path}>" if any(character.isspace() for character in path) else path


def _results_context(body: str) -> str:
    if "## Results" not in body:
        return "_No Results context was found._"
    content = body.split("## Results", 1)[1]
    content = content.split("### Legacy evidence inventory", 1)[0].strip()
    if not content:
        return "_No Results context was recorded._"
    return content


def _source_links(
    metadata: dict[str, Any],
    *,
    note_directory: Path,
    review_directory: Path,
) -> list[str]:
    links: list[str] = []
    documents = metadata.get("source_documents")
    if not isinstance(documents, list):
        return links
    for document in documents:
        if not isinstance(document, dict) or not isinstance(document.get("path"), str):
            continue
        source = (note_directory / document["path"]).resolve()
        relative = _portable_path(source, review_directory)
        pages = document.get("pages")
        suffix = f"#page={str(pages).split('-', 1)[0]}" if pages else ""
        label = source.name + (f", pages {pages}" if pages else "")
        links.append(
            f"- [{label}]({_markdown_destination(relative + suffix)})"
        )
    return links


def _decision_block(entry_id: str) -> str:
    return "\n".join(
        [
            f"<!-- mapping-review:{entry_id}:start -->",
            "- **Decision:** `pending`",
            "- **Accepted candidate:** `—`",
            "- **Accepted caption:** `—`",
            "- **Reviewer notes:** _Add notes here._",
            f"<!-- mapping-review:{entry_id}:end -->",
        ]
    )


def _existing_decisions(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}
    return {
        match.group(1): match.group(0)
        for match in REVIEW_BLOCK.finditer(path.read_text(encoding="utf-8"))
    }


def plan_mapping_review(
    canonical_note: Path | str,
    *,
    experiment_root: Path | str,
) -> MappingReviewPlan:
    """Render one review and preserve any existing manual decision blocks."""

    note = Path(canonical_note).resolve()
    root = Path(experiment_root).resolve()
    issues = validate_experiment_note(note)
    if issues:
        raise MigrationError(
            f"{note}: validation failed: "
            + "; ".join(str(issue) for issue in issues)
        )
    metadata, body = _frontmatter(note)
    map_value = metadata.get("legacy_evidence_map")
    if not isinstance(map_value, str):
        raise MigrationError(f"{note}: missing legacy_evidence_map")
    map_path = (note.parent / map_value).resolve()
    mapping = _mapping(map_path)
    entries = mapping.get("entries")
    summary = mapping.get("summary")
    if not isinstance(entries, list) or not isinstance(summary, dict):
        raise MigrationError(f"{map_path}: invalid mapping structure")

    review_path = note.parent / "evidence" / "mapping-review.md"
    decisions = _existing_decisions(review_path)
    review_directory = review_path.parent
    map_relative = _portable_path(map_path, review_directory)
    note_relative = _portable_path(note, review_directory)
    blocks = [
        f"# Evidence mapping review — {metadata.get('title', note.parent.name)}",
        "",
        (
            "> This is a human review surface for the non-curatorial Stage 5 "
            "candidate map. Accepting a candidate here does not add it to the "
            "curated evidence manifest."
        ),
        "",
        f"- **Canonical run:** `{metadata.get('canonical_run')}`",
        f"- **Experiment ID:** `{metadata.get('experiment_id')}`",
        f"- **Candidate map:** [{map_path.name}]({_markdown_destination(map_relative)})",
        f"- **Experiment note:** [{note.name}]({_markdown_destination(note_relative)})",
        (
            "- **Summary:** "
            f"{summary.get('matched', 0)} matched · "
            f"{summary.get('ambiguous', 0)} ambiguous · "
            f"{summary.get('unmatched', 0)} unmatched · "
            f"{summary.get('needs_regeneration', 0)} need regeneration"
        ),
        "",
        "## Narrative sources",
        "",
        *(
            _source_links(
                metadata,
                note_directory=note.parent,
                review_directory=review_directory,
            )
            or ["_No source documents were registered._"]
        ),
        "",
        "## Results context",
        "",
        _results_context(body),
        "",
        "## Mapping decisions",
    ]

    for entry in entries:
        if not isinstance(entry, dict):
            continue
        entry_id = str(entry.get("id"))
        blocks.extend(
            [
                "",
                f"### {entry_id} — {entry.get('legacy_png')}",
                "",
                f"- **Status:** `{entry.get('status')}`",
                f"- **Confidence:** `{entry.get('confidence')}`",
                f"- **Target run:** `{entry.get('target_run')}`",
                f"- **Target basis:** `{entry.get('target_run_basis')}`",
                (
                    "- **Configured axis:** "
                    f"`{entry.get('configured_axis_scale') or 'not recorded'}`"
                ),
                f"- **Normalized query:** `{entry.get('query')}`",
                "",
                "#### Candidate SVGs",
                "",
            ]
        )
        candidates = entry.get("candidates")
        if not isinstance(candidates, list) or not candidates:
            blocks.append(
                "_No SVG candidate exists. Re-plot the target run before review._"
            )
        else:
            for index, candidate in enumerate(candidates, start=1):
                if not isinstance(candidate, dict):
                    continue
                candidate_value = candidate.get("path")
                candidate_path = (
                    root / candidate_value
                    if isinstance(candidate_value, str)
                    else None
                )
                if candidate_path is None:
                    continue
                relative = _portable_path(candidate_path, review_directory)
                destination = _markdown_destination(relative)
                blocks.extend(
                    [
                        "",
                        (
                            f"##### Candidate {index} — score "
                            f"`{candidate.get('score')}`"
                        ),
                        "",
                        (
                            f"- **Path:** [{candidate_path.name}]({destination})"
                        ),
                        f"- **Run:** `{candidate.get('run_id')}`",
                        (
                            "- **Detected axis:** "
                            f"`{candidate.get('axis_scale') or 'unmarked'}`"
                        ),
                        f"- **SHA-256:** `{candidate.get('sha256')}`",
                        "",
                        (
                            f"![{entry_id} candidate {index}]({destination})"
                        ),
                    ]
                )
        blocks.extend(
            [
                "",
                "#### Reviewer decision",
                "",
                decisions.get(entry_id, _decision_block(entry_id)),
            ]
        )

    return MappingReviewPlan(
        canonical_note=note,
        review_path=review_path,
        review_text="\n".join(blocks).rstrip() + "\n",
        total=int(summary.get("total", len(entries))),
        matched=int(summary.get("matched", 0)),
        ambiguous=int(summary.get("ambiguous", 0)),
        unmatched=int(summary.get("unmatched", 0)),
        needs_regeneration=int(summary.get("needs_regeneration", 0)),
    )


def plan_mapping_reviews(
    canonical_notes: Iterable[Path | str],
    *,
    experiment_root: Path | str,
) -> tuple[MappingReviewPlan, ...]:
    """Render a stable batch of mapping reviews."""

    return tuple(
        plan_mapping_review(note, experiment_root=experiment_root)
        for note in canonical_notes
    )


def render_review_index(
    plans: Iterable[MappingReviewPlan],
    *,
    index_path: Path | str,
    repository_root: Path | str,
) -> str:
    """Render one cross-run index, with required reviews first."""

    batch = tuple(plans)
    index = Path(index_path).resolve()
    repository = Path(repository_root).resolve()
    required = [plan for plan in batch if plan.requires_review]
    confirmation = [plan for plan in batch if not plan.requires_review]

    def rows(values: list[MappingReviewPlan]) -> list[str]:
        output = [
            "| Experiment | Matched | Ambiguous | Unmatched | Regenerate | Review |",
            "|---|---:|---:|---:|---:|---|",
        ]
        for plan in values:
            path = _portable_path(plan.review_path, index.parent)
            label = plan.canonical_note.parent.name
            output.append(
                f"| `{label}` | {plan.matched} | {plan.ambiguous} | "
                f"{plan.unmatched} | {plan.needs_regeneration} | "
                f"[Open mapping review]({_markdown_destination(path)}) |"
            )
        return output

    return (
        "\n".join(
            [
                "# Evidence Mapping Review Index",
                "",
                (
                    "Generated after Stage 6 from the run-local Stage 5 maps. "
                    "Documents under **Required review** contain at least one "
                    "ambiguous, unmatched, or ungenerated legacy reference."
                ),
                "",
                f"- Canonical records: {len(batch)}",
                f"- Required-review documents: {len(required)}",
                f"- Confirmation-only documents: {len(confirmation)}",
                "",
                "## Required review",
                "",
                *(rows(required) if required else ["_None._"]),
                "",
                "## Matched mappings to confirm before Stage 7",
                "",
                *(rows(confirmation) if confirmation else ["_None._"]),
                "",
                (
                    f"_Repository root at generation: "
                    f"`{repository.name}`._"
                ),
            ]
        ).rstrip()
        + "\n"
    )


def write_mapping_reviews(
    plans: Iterable[MappingReviewPlan],
    *,
    index_path: Path | str,
    repository_root: Path | str,
    force: bool = False,
) -> tuple[Path, ...]:
    """Write reviews and a consolidated index."""

    batch = tuple(plans)
    index = Path(index_path).resolve()
    existing = [
        plan.review_path
        for plan in batch
        if plan.review_path.exists()
    ]
    if index.exists():
        existing.append(index)
    if existing and not force:
        raise MigrationError(
            "Refusing to overwrite existing mapping reviews: "
            + ", ".join(str(path) for path in existing)
        )
    written: list[Path] = []
    for plan in batch:
        plan.review_path.parent.mkdir(parents=True, exist_ok=True)
        plan.review_path.write_text(plan.review_text, encoding="utf-8")
        written.append(plan.review_path)
    index.parent.mkdir(parents=True, exist_ok=True)
    index.write_text(
        render_review_index(
            batch,
            index_path=index,
            repository_root=repository_root,
        ),
        encoding="utf-8",
    )
    written.append(index)
    return tuple(written)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate human-facing reviews for legacy evidence maps.",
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
        help="Consolidated Markdown index path.",
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Write review Markdown. The default is a dry run.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Replace reviews while preserving decision blocks.",
    )
    args = parser.parse_args()
    if args.force and not args.write:
        parser.error("--force requires --write")
    root = args.experiment_root.resolve()
    repository = Path(__file__).resolve().parents[2]
    try:
        plans = plan_mapping_reviews(
            discover_canonical_notes(root),
            experiment_root=root,
        )
        if args.write:
            write_mapping_reviews(
                plans,
                index_path=args.index,
                repository_root=repository,
                force=args.force,
            )
    except MigrationError as error:
        parser.error(str(error))
    action = "WROTE" if args.write else "DRY RUN"
    required = sum(plan.requires_review for plan in plans)
    print(
        f"{action}: {len(plans)} mapping review(s); "
        f"{required} require review and {len(plans) - required} need confirmation."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
