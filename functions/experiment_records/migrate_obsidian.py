"""Migrate legacy Obsidian experiment breakdowns into canonical run notes.

The migration is intentionally conservative: it copies one canonical note into
the first referenced run, creates an empty evidence manifest, and leaves every
source note and image untouched. Companion-run mirrors and SVG selection are
separate stages.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import os
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Iterable

import yaml

from .research_records import RESEARCH_SECTION_ORDER, default_section_content
from .validation import PLATE_END_MARKER, PLATE_START_MARKER


SOURCE_SECTIONS = (
    "Run IDs",
    "Goal",
    "Reasoning",
    "Protocols",
    "Conditions and plate setup",
    "Results and analysis",
    "Evidence figures",
    "Notes",
    "Provenance",
)
WIKI_PNG_EMBED = re.compile(r"!\[\[([^\]]+\.png)\]\]", re.IGNORECASE)
MARKDOWN_PNG_EMBED = re.compile(
    r"!\[[^\]]*\]\((?:<)?([^)>\n]+\.png)(?:>)?\)",
    re.IGNORECASE,
)
H1 = re.compile(r"^# (.+)$", re.MULTILINE)
H2 = re.compile(r"^## (.+)$", re.MULTILINE)
IDENTIFIER_PART = re.compile(r"[^a-z0-9]+")


class _NoTimestampSafeLoader(yaml.SafeLoader):
    """Keep ISO dates as strings during source-note parsing."""


_NoTimestampSafeLoader.yaml_implicit_resolvers = copy.deepcopy(
    yaml.SafeLoader.yaml_implicit_resolvers
)
for _resolver_key, _resolvers in _NoTimestampSafeLoader.yaml_implicit_resolvers.items():
    _NoTimestampSafeLoader.yaml_implicit_resolvers[_resolver_key] = [
        resolver
        for resolver in _resolvers
        if resolver[0] != "tag:yaml.org,2002:timestamp"
    ]


class MigrationError(ValueError):
    """Raised when source records cannot be migrated without guessing."""


@dataclass(frozen=True)
class MigrationPlan:
    """All rendered artifacts for one source record."""

    source_note: Path
    target_note: Path
    manifest_path: Path
    experiment_id: str
    canonical_run: str
    related_runs: tuple[str, ...]
    legacy_pngs: tuple[str, ...]
    note_text: str
    manifest_text: str


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _frontmatter_and_body(path: Path) -> tuple[dict[str, Any], str]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        raise MigrationError(f"{path}: missing YAML frontmatter")
    try:
        closing_index = lines.index("---", 1)
    except ValueError as error:
        raise MigrationError(f"{path}: unclosed YAML frontmatter") from error
    try:
        metadata = yaml.load(
            "\n".join(lines[1:closing_index]),
            Loader=_NoTimestampSafeLoader,
        )
    except yaml.YAMLError as error:
        raise MigrationError(f"{path}: invalid YAML frontmatter: {error}") from error
    if not isinstance(metadata, dict):
        raise MigrationError(f"{path}: YAML frontmatter must be a mapping")
    return metadata, "\n".join(lines[closing_index + 1 :]).lstrip("\n")


def _source_sections(path: Path, body: str) -> tuple[str, dict[str, str]]:
    titles = H1.findall(body)
    if len(titles) != 1:
        raise MigrationError(f"{path}: expected exactly one level-one heading")

    matches = list(H2.finditer(body))
    sections: dict[str, str] = {}
    for index, match in enumerate(matches):
        name = match.group(1).strip()
        if name in sections:
            raise MigrationError(f"{path}: duplicate section '## {name}'")
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        sections[name] = body[match.end() : end].strip()

    missing = [name for name in SOURCE_SECTIONS if name not in sections]
    if missing:
        raise MigrationError(
            f"{path}: missing source sections: {', '.join(missing)}"
        )
    return titles[0].strip(), sections


def _required_string(metadata: dict[str, Any], field: str, path: Path) -> str:
    value = metadata.get(field)
    if not isinstance(value, str) or not value.strip():
        raise MigrationError(f"{path}: frontmatter.{field} must be a non-empty string")
    return value.strip()


def _identifier(value: str) -> str:
    normalized = IDENTIFIER_PART.sub("-", value.casefold()).strip("-")
    if not normalized:
        raise MigrationError(f"Cannot derive an identifier from {value!r}")
    return normalized


def _experiment_identity(
    metadata: dict[str, Any],
    *,
    source_note: Path,
) -> tuple[str, str, str, int | None]:
    date_text = _required_string(metadata, "experiment_date", source_note)
    try:
        experiment_date = date.fromisoformat(date_text)
    except ValueError as error:
        raise MigrationError(
            f"{source_note}: invalid experiment_date {date_text!r}"
        ) from error
    family = _required_string(metadata, "experiment_family", source_note)
    family_id = _identifier(family)
    replicate = metadata.get("replicate")
    if replicate is not None and (
        not isinstance(replicate, int)
        or isinstance(replicate, bool)
        or replicate < 1
    ):
        raise MigrationError(
            f"{source_note}: frontmatter.replicate must be a positive integer or null"
        )
    experiment_id = f"{experiment_date:%y%m%d}-{family_id}"
    if replicate is not None:
        experiment_id += f"-r{replicate}"
    return experiment_id, family_id, date_text, replicate


def _run_directories(
    metadata: dict[str, Any],
    *,
    source_note: Path,
    experiment_root: Path,
) -> tuple[tuple[str, ...], tuple[Path, ...]]:
    values = metadata.get("run_paths")
    if not isinstance(values, list) or not values:
        raise MigrationError(
            f"{source_note}: frontmatter.run_paths must be a non-empty list"
        )

    run_ids: list[str] = []
    run_directories: list[Path] = []
    for value in values:
        if not isinstance(value, str) or not value.strip():
            raise MigrationError(
                f"{source_note}: every frontmatter.run_paths entry must be a string"
            )
        source_path = Path(value)
        if source_path.is_absolute() or ".." in source_path.parts:
            raise MigrationError(f"{source_note}: unsafe run path {value!r}")
        run_id = source_path.name
        expected = experiment_root / run_id
        if not expected.is_dir():
            raise MigrationError(
                f"{source_note}: referenced run directory does not exist: {expected}"
            )
        if run_id in run_ids:
            raise MigrationError(f"{source_note}: duplicate run path for {run_id}")
        run_ids.append(run_id)
        run_directories.append(expected)
    return tuple(run_ids), tuple(run_directories)


def _legacy_pngs(evidence_section: str) -> tuple[str, ...]:
    names = WIKI_PNG_EMBED.findall(evidence_section)
    names.extend(MARKDOWN_PNG_EMBED.findall(evidence_section))
    return tuple(dict.fromkeys(name.strip() for name in names))


def _relative_path(source: Path, base: Path) -> str:
    return Path(os.path.relpath(source, base)).as_posix()


def _portable_link(label: str, path: str) -> str:
    destination = f"<{path}>" if any(character.isspace() for character in path) else path
    return f"[{label}]({destination})"


def _placeholder(message: str = "Not recorded in the source breakdown.") -> str:
    return f"_{message}_"


def _render_note(
    *,
    source_note: Path,
    source_pdf: Path,
    source_pages: str | None,
    title: str,
    sections: dict[str, str],
    metadata: dict[str, Any],
    experiment_id: str,
    family_id: str,
    experiment_date: str,
    replicate: int | None,
    target_note: Path,
    canonical_run: str,
    run_ids: tuple[str, ...],
    plate_hash: str,
    legacy_pngs: tuple[str, ...],
) -> str:
    source_note_relative = _relative_path(source_note, target_note.parent)
    source_pdf_relative = _relative_path(source_pdf, target_note.parent)
    source_documents: list[dict[str, str]] = [
        {"path": source_note_relative, "kind": "markdown"},
        {"path": source_pdf_relative, "kind": "pdf"},
    ]
    if source_pages:
        source_documents[1]["pages"] = source_pages

    tags = metadata.get("tags")
    if not isinstance(tags, list) or not tags:
        tags = ["experiment", _identifier(_required_string(metadata, "project", source_note))]
    normalized_tags = list(
        dict.fromkeys(_identifier(str(tag)) for tag in tags if str(tag).strip())
    )
    frontmatter: dict[str, Any] = {
        "schema_version": 1,
        "type": "experiment",
        "experiment_id": experiment_id,
        "title": title,
        "project": _required_string(metadata, "project", source_note),
        "family_id": family_id,
        "experiment_date": experiment_date,
        "replicate": replicate,
        "note_role": "canonical",
        "local_run": canonical_run,
        "canonical_run": canonical_run,
        "run_ids": list(run_ids),
        "plate_setup": {
            "source": "plate_setup.xlsx",
            "source_sha256": plate_hash,
        },
        "evidence_manifest": "evidence/manifest.yaml",
        "review_status": "needs-review",
        "source_documents": source_documents,
        "tags": normalized_tags,
    }

    inventory = [
        "### Legacy evidence inventory",
        "",
        (
            "The source note selected the following PNG exports. They are retained "
            "as migration references only; Stage 5 will map them to curated SVG evidence."
        ),
    ]
    if legacy_pngs:
        inventory.extend(["", *[f"- `{name}`" for name in legacy_pngs]])
    else:
        inventory.extend(["", "_No PNG evidence embeds were found in the source note._"])

    plate_content = (
        "[Open the source plate workbook](plate_setup.xlsx)\n\n"
        f"{PLATE_START_MARKER}\n\n"
        f"{sections['Conditions and plate setup']}\n\n"
        f"{PLATE_END_MARKER}"
    )
    results = sections["Results and analysis"].strip() or _placeholder()
    results = results + "\n\n" + "\n".join(inventory)

    original_run_ids = metadata.get("run_ids")
    original_run_lines = (
        [f"  - `{value}`" for value in original_run_ids]
        if isinstance(original_run_ids, list) and original_run_ids
        else ["  - _Not recorded._"]
    )
    run_lines = [f"  - `experiment_data/{run_id}`" for run_id in run_ids]
    provenance = "\n".join(
        [
            f"- Original Obsidian note: {_portable_link(source_note.name, source_note_relative)}",
            f"- Narrative source PDF: {_portable_link(source_pdf.name, source_pdf_relative)}"
            + (f", pages {source_pages}" if source_pages else ""),
            "- Original reported run IDs:",
            *original_run_lines,
            "- Resolved pipeline run directories:",
            *run_lines,
            (
                "- Migration status: canonical Stage 2 copy; source note remains "
                "unchanged, SVG evidence is not yet selected, and companion-run "
                "mirrors are not yet generated."
            ),
            "",
            "### Legacy provenance",
            "",
            sections["Provenance"].strip() or _placeholder(),
        ]
    )

    content = {
        "Study intent": default_section_content("Study intent"),
        "Hypothesis": _placeholder(),
        "Alternative hypotheses": default_section_content(
            "Alternative hypotheses"
        ),
        "Goal": sections["Goal"].strip() or _placeholder(),
        "Rationale": sections["Reasoning"].strip() or _placeholder(),
        "Sources": default_section_content("Sources"),
        "Success criteria": default_section_content("Success criteria"),
        "Protocols": sections["Protocols"].strip() or _placeholder(),
        "Protocol deviations": _placeholder(),
        "Plate setup": plate_content,
        "Results": results,
        "Conclusions": _placeholder(
            "The migrated source analysis has not yet been separated into structured claims; see Results."
        ),
        "Limitations": _placeholder(),
        "Knowledge gaps": default_section_content("Knowledge gaps"),
        "Decisions": default_section_content("Decisions"),
        "Next experiments": _placeholder(),
        "Ideas": default_section_content("Ideas"),
        "Notes": sections["Notes"].strip() or _placeholder(),
        "Provenance": provenance,
    }
    blocks = [f"# {title}"]
    for section_name in RESEARCH_SECTION_ORDER:
        blocks.extend([f"## {section_name}", content[section_name]])
    return (
        "---\n"
        + yaml.safe_dump(frontmatter, sort_keys=False, allow_unicode=True)
        + "---\n\n"
        + "\n\n".join(blocks)
        + "\n"
    )


def plan_migration(
    source_note: Path | str,
    *,
    experiment_root: Path | str,
) -> MigrationPlan:
    """Render one migration plan without writing any files."""

    source_path = Path(source_note).resolve()
    run_root = Path(experiment_root).resolve()
    metadata, body = _frontmatter_and_body(source_path)
    title, sections = _source_sections(source_path, body)
    experiment_id, family_id, experiment_date, replicate = _experiment_identity(
        metadata,
        source_note=source_path,
    )
    run_ids, run_directories = _run_directories(
        metadata,
        source_note=source_path,
        experiment_root=run_root,
    )
    canonical_run = run_ids[0]
    canonical_directory = run_directories[0]
    target_note = canonical_directory / f"{canonical_run}.md"
    manifest_path = canonical_directory / "evidence" / "manifest.yaml"
    plate_setup = canonical_directory / "plate_setup.xlsx"
    if not plate_setup.is_file():
        raise MigrationError(
            f"{source_path}: canonical plate setup does not exist: {plate_setup}"
        )

    source_pdf_name = _required_string(metadata, "source_pdf", source_path)
    source_pdf = source_path.parent / source_pdf_name
    if not source_pdf.is_file():
        raise MigrationError(
            f"{source_path}: source PDF does not exist: {source_pdf}"
        )
    source_pages_value = metadata.get("source_pages")
    source_pages = str(source_pages_value) if source_pages_value is not None else None
    pngs = _legacy_pngs(sections["Evidence figures"])
    note_text = _render_note(
        source_note=source_path,
        source_pdf=source_pdf,
        source_pages=source_pages,
        title=title,
        sections=sections,
        metadata=metadata,
        experiment_id=experiment_id,
        family_id=family_id,
        experiment_date=experiment_date,
        replicate=replicate,
        target_note=target_note,
        canonical_run=canonical_run,
        run_ids=run_ids,
        plate_hash=_sha256(plate_setup),
        legacy_pngs=pngs,
    )
    manifest_text = yaml.safe_dump(
        {
            "schema_version": 1,
            "experiment_id": experiment_id,
            "figures": [],
        },
        sort_keys=False,
    )
    return MigrationPlan(
        source_note=source_path,
        target_note=target_note,
        manifest_path=manifest_path,
        experiment_id=experiment_id,
        canonical_run=canonical_run,
        related_runs=run_ids,
        legacy_pngs=pngs,
        note_text=note_text,
        manifest_text=manifest_text,
    )


def discover_source_notes(vault: Path | str) -> tuple[Path, ...]:
    """Return the stable source-note set from experiment breakdown folders."""

    vault_path = Path(vault).resolve()
    return tuple(sorted(vault_path.glob("AQM Experiment Breakdown*/*.md")))


def plan_migrations(
    source_notes: Iterable[Path | str],
    *,
    experiment_root: Path | str,
) -> tuple[MigrationPlan, ...]:
    """Preflight and render every source before any files are written."""

    plans = tuple(
        plan_migration(path, experiment_root=experiment_root)
        for path in source_notes
    )
    if not plans:
        raise MigrationError("No source experiment notes were found")

    for attribute, label in (
        ("experiment_id", "experiment IDs"),
        ("target_note", "target notes"),
        ("manifest_path", "manifest paths"),
    ):
        values = [getattr(plan, attribute) for plan in plans]
        duplicates = sorted(
            {str(value) for value in values if values.count(value) > 1}
        )
        if duplicates:
            raise MigrationError(
                f"Duplicate {label} in migration plan: {', '.join(duplicates)}"
            )
    return plans


def write_migrations(
    plans: Iterable[MigrationPlan],
    *,
    force: bool = False,
) -> tuple[Path, ...]:
    """Write preflighted plans, refusing all existing targets by default."""

    plan_list = tuple(plans)
    existing = sorted(
        {
            path
            for plan in plan_list
            for path in (plan.target_note, plan.manifest_path)
            if path.exists()
        }
    )
    if existing and not force:
        raise MigrationError(
            "Refusing to overwrite existing migration targets: "
            + ", ".join(str(path) for path in existing)
        )

    written: list[Path] = []
    for plan in plan_list:
        plan.manifest_path.parent.mkdir(parents=True, exist_ok=True)
        plan.manifest_path.write_text(plan.manifest_text, encoding="utf-8")
        plan.target_note.write_text(plan.note_text, encoding="utf-8")
        written.extend([plan.target_note, plan.manifest_path])
    return tuple(written)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Copy legacy Obsidian experiment breakdowns into canonical run folders."
        )
    )
    parser.add_argument(
        "--vault",
        required=True,
        type=Path,
        help="Obsidian vault containing 'AQM Experiment Breakdown*' folders.",
    )
    parser.add_argument(
        "--experiment-root",
        required=True,
        type=Path,
        help="Repository experiment_data directory.",
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Write notes and empty manifests. The default is a dry run.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Replace existing migration targets (only valid with --write).",
    )
    args = parser.parse_args()
    if args.force and not args.write:
        parser.error("--force requires --write")

    try:
        plans = plan_migrations(
            discover_source_notes(args.vault),
            experiment_root=args.experiment_root,
        )
        if args.write:
            write_migrations(plans, force=args.force)
    except MigrationError as error:
        parser.error(str(error))

    action = "WROTE" if args.write else "DRY RUN"
    for plan in plans:
        print(
            f"{action}: {plan.source_note.name} -> {plan.target_note} "
            f"({len(plan.related_runs)} run(s), {len(plan.legacy_pngs)} legacy PNG(s))"
        )
    print(
        f"{action}: {len(plans)} canonical note(s), "
        f"{sum(len(plan.related_runs) for plan in plans)} related run(s), "
        f"{sum(len(plan.legacy_pngs) for plan in plans)} legacy PNG reference(s)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
