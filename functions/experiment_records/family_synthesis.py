"""Create source-linked, editable Stage 9 family-synthesis Markdown files.

The generator groups canonical run-local research records by ``family_id`` and
renders an auditable dossier for each family.  It deliberately aggregates only
existing record fields: it does not infer a new cross-run scientific claim.
Scientists can add such interpretation in the bounded curated block, which is
preserved across regeneration.
"""

from __future__ import annotations

import argparse
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .legacy_evidence import discover_canonical_notes
from .migrate_obsidian import MigrationError
from .research_records import RecordEntity, extract_record_entities
from .validation import _split_frontmatter


CURATED_START_MARKER = "<!-- family-synthesis:curated-interpretation:start -->"
CURATED_END_MARKER = "<!-- family-synthesis:curated-interpretation:end -->"
CURATED_BLOCK = re.compile(
    re.escape(CURATED_START_MARKER) + r".*?" + re.escape(CURATED_END_MARKER),
    re.DOTALL,
)
FIGURE_ID = re.compile(r"\b(F[0-9]{2,})\b")
H2_SECTION = re.compile(r"^## (?P<name>.+)$", re.MULTILINE)
PLACEHOLDER_VALUES = {
    "",
    "_Not recorded._",
    "_Not recorded in the source breakdown._",
    "_None recorded._",
}


@dataclass(frozen=True)
class FamilyRecord:
    """The canonical fields consumed from one experiment research record."""

    note_path: Path
    run_id: str
    family_id: str
    title: str
    experiment_date: str
    goal: str
    rationale: str
    entities: tuple[RecordEntity, ...]
    limitations: str


@dataclass(frozen=True)
class FamilySynthesisPlan:
    """One fully rendered family dossier, ready for an atomic write."""

    family_id: str
    records: tuple[FamilyRecord, ...]
    path: Path
    source_text: str | None
    text: str


def _portable_path(source: Path, base: Path) -> str:
    return Path(os.path.relpath(source, base)).as_posix()


def _markdown_destination(path: str) -> str:
    return f"<{path}>" if any(character.isspace() for character in path) else path


def _section(body: str, name: str) -> str:
    matches = list(H2_SECTION.finditer(body))
    for index, match in enumerate(matches):
        if match.group("name").strip() != name:
            continue
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        return body[match.end() : end].strip()
    return ""


def _source_text(value: str) -> str:
    """Compress a record field into readable, non-empty Markdown prose."""

    lines = [
        line.strip()
        for line in value.splitlines()
        if line.strip() and not line.strip().startswith("<!--")
    ]
    rendered = " ".join(lines)
    return rendered if rendered not in PLACEHOLDER_VALUES else "_Not recorded._"


def _markdown_content(value: str) -> str:
    """Keep authored Markdown structure while removing generator comments."""

    return "\n".join(
        line for line in value.splitlines() if not line.strip().startswith("<!--")
    ).strip()


def _family_title(family_id: str) -> str:
    """Render a stable human label without guessing a scientific name."""

    return " ".join(
        token.upper() if token in {"aqm", "cre", "mic", "nbit", "nluc"} else token
        for token in family_id.replace("-", " ").split()
    ).title().replace("Aqm", "AQM").replace("Nbit", "NanoBiT").replace("Nluc", "NanoLuc")


def _curated_block(existing: str | None) -> str:
    if existing:
        match = CURATED_BLOCK.search(existing)
        if match:
            return match.group(0)
    return "\n".join(
        [
            CURATED_START_MARKER,
            "",
            (
                "_Add a family-level interpretation here. Cite the supporting run, "
                "structured entry, and FNN figure; distinguish evidence from inference._"
            ),
            "",
            CURATED_END_MARKER,
        ]
    )


def _figure_links(value: str, record: FamilyRecord, destination: Path) -> str:
    """Link only existing FNN snapshots in source-provided evidence fields."""

    def replace(match: re.Match[str]) -> str:
        figure_id = match.group(1)
        source = record.note_path.parent / "evidence" / f"{figure_id}.svg"
        if not source.is_file():
            return figure_id
        relative = _portable_path(source, destination.parent)
        return f"[{figure_id}]({_markdown_destination(relative)})"

    return FIGURE_ID.sub(replace, value)


def _record_link(record: FamilyRecord, destination: Path) -> str:
    relative = _portable_path(record.note_path, destination.parent)
    return f"[{record.run_id}]({_markdown_destination(relative)})"


def _entity_field(entity: RecordEntity, *names: str) -> str:
    return _entity_field_item(entity, *names)[1]


def _entity_field_item(entity: RecordEntity, *names: str) -> tuple[str, str]:
    """Return the first recorded field, retaining its canonical label."""

    for name in names:
        value = entity.fields.get(name, "").strip()
        if value and value not in PLACEHOLDER_VALUES:
            return name, value
    return names[0], "_Not recorded._"


def _render_entities(
    records: Iterable[FamilyRecord],
    *,
    section: str,
    heading: str,
    primary_fields: tuple[str, ...],
    destination: Path,
) -> list[str]:
    entries = [
        (record, entity)
        for record in records
        for entity in record.entities
        if entity.section == section
    ]
    lines = [f"## {heading}", ""]
    if not entries:
        return [*lines, "_None recorded across this family._", ""]
    for record, entity in entries:
        primary_label, primary_value = _entity_field_item(entity, *primary_fields)
        lines.extend(
            [
                f"### {entity.id} — {entity.title} ({_record_link(record, destination)})",
                "",
                f"- **Status:** {_entity_field(entity, 'Status')}",
                f"- **{primary_label}:** {_figure_links(primary_value, record, destination)}",
            ]
        )
        for label, value in entity.fields.items():
            if label in {"Status", *primary_fields} or value in PLACEHOLDER_VALUES:
                continue
            lines.append(
                f"- **{label}:** {_figure_links(value, record, destination)}"
            )
        lines.append("")
    return lines


def read_family_record(note_path: Path | str) -> FamilyRecord:
    """Read the canonical, structured content needed for a family dossier."""

    note = Path(note_path).resolve()
    metadata, body, issues = _split_frontmatter(
        note.read_text(encoding="utf-8"), location=str(note)
    )
    if issues:
        raise MigrationError("; ".join(str(issue) for issue in issues))
    if metadata.get("note_role") != "canonical":
        raise MigrationError(f"{note}: family synthesis accepts canonical notes only")
    values = {
        name: metadata.get(name)
        for name in ("family_id", "title", "experiment_date", "canonical_run")
    }
    if not all(isinstance(value, str) and value for value in values.values()):
        raise MigrationError(f"{note}: missing canonical family identity metadata")
    return FamilyRecord(
        note_path=note,
        run_id=values["canonical_run"],
        family_id=values["family_id"],
        title=values["title"],
        experiment_date=values["experiment_date"],
        goal=_source_text(_section(body, "Goal")),
        rationale=_source_text(_section(body, "Rationale")),
        entities=extract_record_entities(note.read_text(encoding="utf-8"), path=note),
        limitations=_markdown_content(_section(body, "Limitations")),
    )


def _render_family_synthesis(
    family_id: str,
    records: tuple[FamilyRecord, ...],
    *,
    destination: Path,
    existing: str | None,
) -> str:
    """Render a dossier from source records without adding cross-run claims."""

    title = _family_title(family_id)
    lines = [
        "---",
        "type: experiment-family-synthesis",
        f"family_id: {family_id}",
        "record_role: generated-source-ledger",
        "---",
        "",
        f"# {title} — Family synthesis",
        "",
        (
            "> Stage 9 generated source ledger. It assembles existing run-level "
            "records and makes no new cross-run scientific claim. Use the preserved "
            "curated interpretation block for reviewed family-level reasoning."
        ),
        "",
        "## Scope",
        "",
        f"- **Family ID:** `{family_id}`",
        f"- **Canonical records:** {len(records)}",
        "- **Source rule:** Every statement below is copied from a linked canonical record.",
        "",
        "## Run progression",
        "",
    ]
    for record in records:
        h01 = next((entity for entity in record.entities if entity.id == "H01"), None)
        lines.extend(
            [
                f"### {record.experiment_date} — {_record_link(record, destination)}",
                "",
                f"- **Record title:** {record.title}",
                f"- **Goal:** {record.goal}",
                f"- **Rationale:** {record.rationale}",
            ]
        )
        if h01 is None:
            lines.append("- **H01:** _Not recorded._")
        else:
            lines.extend(
                [
                    f"- **H01 — {h01.title}:** {_entity_field(h01, 'Statement')}",
                    f"- **Prediction:** {_entity_field(h01, 'Prediction')}",
                    f"- **Weakening result:** {_entity_field(h01, 'Weakening result')}",
                ]
            )
        lines.append("")

    lines.extend(
        _render_entities(
            records,
            section="Conclusions",
            heading="Source-linked conclusions",
            primary_fields=("Claim",),
            destination=destination,
        )
    )
    lines.extend(
        _render_entities(
            records,
            section="Results",
            heading="Recorded observations",
            primary_fields=("Observation",),
            destination=destination,
        )
    )
    lines.extend(
        _render_entities(
            records,
            section="Next experiments",
            heading="Proposed next experiments",
            primary_fields=("Question", "Objective"),
            destination=destination,
        )
    )
    lines.extend(
        _render_entities(
            records,
            section="Knowledge gaps",
            heading="Recorded knowledge gaps",
            primary_fields=("Unknown",),
            destination=destination,
        )
    )
    lines.extend(
        _render_entities(
            records,
            section="Decisions",
            heading="Recorded decisions",
            primary_fields=("Decision",),
            destination=destination,
        )
    )
    lines.extend(
        _render_entities(
            records,
            section="Ideas",
            heading="Recorded ideas",
            primary_fields=("Idea",),
            destination=destination,
        )
    )

    limitations = [
        record
        for record in records
        if _source_text(record.limitations) not in PLACEHOLDER_VALUES
    ]
    lines.extend(["## Run-level limitations", ""])
    if limitations:
        for record in limitations:
            lines.extend(
                [
                    f"### {_record_link(record, destination)}",
                    "",
                    _figure_links(record.limitations, record, destination),
                    "",
                ]
            )
    else:
        lines.extend(["_None recorded across this family._", ""])

    lines.extend(["## Curated family interpretation", "", _curated_block(existing), ""])
    return "\n".join(lines).rstrip() + "\n"


def plan_family_syntheses(
    canonical_notes: Iterable[Path | str],
    *,
    output_directory: Path | str,
    force: bool = False,
) -> tuple[FamilySynthesisPlan, ...]:
    """Preflight one Stage 9 dossier per family before modifying any file."""

    grouped: dict[str, list[FamilyRecord]] = {}
    for note in canonical_notes:
        record = read_family_record(note)
        grouped.setdefault(record.family_id, []).append(record)
    output = Path(output_directory).resolve()
    plans: list[FamilySynthesisPlan] = []
    for family_id, family_records in sorted(grouped.items()):
        records = tuple(sorted(family_records, key=lambda record: (record.experiment_date, record.run_id)))
        path = output / f"{family_id}.md"
        existing = path.read_text(encoding="utf-8") if path.is_file() else None
        if existing is not None and CURATED_BLOCK.search(existing) is None and not force:
            raise MigrationError(
                f"{path}: refusing to replace an unrecognized family synthesis; use --force after review"
            )
        plans.append(
            FamilySynthesisPlan(
                family_id=family_id,
                records=records,
                path=path,
                source_text=existing,
                text=_render_family_synthesis(
                    family_id, records, destination=path, existing=existing
                ),
            )
        )
    return tuple(plans)


def render_family_synthesis_index(
    plans: Iterable[FamilySynthesisPlan],
    *,
    index_path: Path | str,
) -> str:
    """Render the Stage 9 directory without making a family-level claim."""

    batch = tuple(plans)
    index = Path(index_path).resolve()
    rows = ["| Family | Canonical runs | Dossier |", "|---|---:|---|"]
    for plan in batch:
        relative = _portable_path(plan.path, index.parent)
        rows.append(
            f"| `{plan.family_id}` | {len(plan.records)} | "
            f"[Open]({_markdown_destination(relative)}) |"
        )
    total_records = sum(len(plan.records) for plan in batch)
    return "\n".join(
        [
            "# Experimental Family Syntheses",
            "",
            (
                "Stage 9 source-ledgers assembled from canonical experiment records. "
                "They preserve a bounded area for reviewed family-level interpretation."
            ),
            "",
            f"- Families: {len(batch)}",
            f"- Canonical records: {total_records}",
            "",
            *rows,
            "",
        ]
    )


def write_family_syntheses(
    plans: Iterable[FamilySynthesisPlan],
    *,
    index_path: Path | str,
) -> tuple[Path, ...]:
    """Write a preflighted dossier batch and its index."""

    batch = tuple(plans)
    written: list[Path] = []
    for plan in batch:
        current = plan.path.read_text(encoding="utf-8") if plan.path.is_file() else None
        if current != plan.source_text:
            raise MigrationError(f"{plan.path}: family synthesis changed after preflight")
        plan.path.parent.mkdir(parents=True, exist_ok=True)
        plan.path.write_text(plan.text, encoding="utf-8")
        written.append(plan.path)
    index = Path(index_path).resolve()
    index.parent.mkdir(parents=True, exist_ok=True)
    index.write_text(render_family_synthesis_index(batch, index_path=index), encoding="utf-8")
    written.append(index)
    return tuple(written)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate Stage 9 source-linked experimental family syntheses."
    )
    parser.add_argument("--experiment-root", required=True, type=Path)
    parser.add_argument("--output-directory", required=True, type=Path)
    parser.add_argument("--index", required=True, type=Path)
    parser.add_argument("--write", action="store_true")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Replace an existing synthesis that lacks the recognized curated block.",
    )
    args = parser.parse_args()
    if args.force and not args.write:
        parser.error("--force requires --write")
    try:
        plans = plan_family_syntheses(
            discover_canonical_notes(args.experiment_root),
            output_directory=args.output_directory,
            force=args.force,
        )
        if args.write:
            write_family_syntheses(plans, index_path=args.index)
    except MigrationError as error:
        parser.error(str(error))
    action = "WROTE" if args.write else "DRY RUN"
    print(
        f"{action}: {len(plans)} family synthesis dossier(s), "
        f"{sum(len(plan.records) for plan in plans)} canonical record(s)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
