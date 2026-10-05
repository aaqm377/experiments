"""Create and extend durable, Obsidian-friendly experiment research records.

The run-local ``<run_id>.md`` file is the editable scientific record.  This
module creates it for new runs and can add newly required sections to existing
records without replacing any authored section content.
"""

from __future__ import annotations

import argparse
import hashlib
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

import yaml


PLATE_START_MARKER = "<!-- generated:plate-setup:start -->"
PLATE_END_MARKER = "<!-- generated:plate-setup:end -->"
CURATED_START_MARKER = "<!-- generated:curated-evidence:start -->"
CURATED_END_MARKER = "<!-- generated:curated-evidence:end -->"
RESEARCH_RECORD_FORMAT_VERSION = 3
RESEARCH_SECTION_ORDER = (
    "Study intent",
    "Hypothesis",
    "Alternative hypotheses",
    "Goal",
    "Rationale",
    "Sources",
    "Success criteria",
    "Protocols",
    "Protocol deviations",
    "Plate setup",
    "Results",
    "Conclusions",
    "Limitations",
    "Knowledge gaps",
    "Decisions",
    "Next experiments",
    "Ideas",
    "Notes",
    "Provenance",
)
SECTION_INSERTIONS = (
    ("Hypothesis", "Study intent"),
    ("Goal", "Alternative hypotheses"),
    ("Protocols", "Sources"),
    ("Protocols", "Success criteria"),
    ("Next experiments", "Knowledge gaps"),
    ("Next experiments", "Decisions"),
    ("Notes", "Ideas"),
)
ENTITY_PREFIXES = {
    "Hypothesis": "H",
    "Alternative hypotheses": "H",
    "Sources": "S",
    "Results": "O",
    "Conclusions": "C",
    "Knowledge gaps": "G",
    "Decisions": "D",
    "Next experiments": "X",
    "Ideas": "I",
}
ENTITY_HEADING = re.compile(
    r"^### (?P<id>[A-Z][0-9]{2,})\s+—\s+(?P<title>.+)$",
    re.MULTILINE,
)
FIELD_LINE = re.compile(r"^- \*\*(?P<name>[^*]+):\*\*\s*(?P<value>.*)$")
H1_HEADING = re.compile(r"^# .+$", re.MULTILINE)
H2_HEADING = re.compile(r"^## (?P<name>.+)$", re.MULTILINE)
RUN_ID = re.compile(
    r"^(?P<date>[0-9]{6})_(?P<family>.+?)_r(?P<replicate>[0-9]+)"
    r"(?:_(?P<suffix>.+))?$"
)


class ResearchRecordError(ValueError):
    """Raised when a record cannot be created without inventing identity."""


@dataclass(frozen=True)
class RecordEntity:
    """One typed, stable Markdown entry extracted from a research record."""

    id: str
    section: str
    title: str
    fields: dict[str, str]
    body: str


@dataclass(frozen=True)
class ResearchRecordPlan:
    """A non-destructive record creation or section-extension plan."""

    run_path: Path
    note_path: Path
    manifest_path: Path | None
    note_text: str
    manifest_text: str | None
    action: str
    added_sections: tuple[str, ...]


ENTITY_TEMPLATES = {
    "Hypothesis": (
        "H01",
        "_Short hypothesis name_",
        ("Statement", "Prediction", "Weakening result"),
    ),
    "Alternative hypotheses": (
        "H02",
        "_Short alternative name_",
        ("Statement", "Prediction", "Weakening result"),
    ),
    "Sources": (
        "S01",
        "_Short citation_",
        ("Type", "Reference", "Supports", "Limits"),
    ),
    "Results": (
        "O01",
        "_Short observation name_",
        ("Observation", "Source", "Context"),
    ),
    "Conclusions": (
        "C01",
        "_Short claim_",
        ("Claim", "Evidence", "Confidence"),
    ),
    "Knowledge gaps": (
        "G01",
        "_Short knowledge gap_",
        ("Unknown", "Blocked decision", "Resolution method", "Priority"),
    ),
    "Decisions": (
        "D01",
        "_Short decision_",
        ("Decision", "Basis", "Date"),
    ),
    "Next experiments": (
        "X01",
        "_Short experiment_",
        ("Question", "Comparison", "Measurement", "Decision criterion"),
    ),
    "Ideas": (
        "I01",
        "_Short idea_",
        ("Idea", "Rationale", "Connection"),
    ),
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _identifier(value: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")
    if not normalized:
        raise ResearchRecordError(f"Cannot derive an identifier from {value!r}")
    return normalized


def _display_name(value: str) -> str:
    words = re.split(r"[_-]+", value)
    return " ".join(word if any(char.isupper() for char in word) else word.title() for word in words)


def _run_identity(run_id: str) -> tuple[str, str, int, str, str]:
    match = RUN_ID.fullmatch(run_id)
    if match is None:
        raise ResearchRecordError(
            f"Run folder {run_id!r} must follow YYMMDD_<family>_rN."
        )
    date_text = match.group("date")
    try:
        experiment_date = datetime.strptime(date_text, "%y%m%d").date().isoformat()
    except ValueError as error:
        raise ResearchRecordError(
            f"Run folder {run_id!r} begins with an invalid date."
        ) from error
    family = match.group("family")
    replicate = int(match.group("replicate"))
    family_id = _identifier(family)
    experiment_id = f"{date_text}-{family_id}-r{replicate}"
    title = f"{date_text} {_display_name(family)} — Replicate {replicate}"
    return experiment_date, family_id, replicate, experiment_id, title


def _record_metadata(run_path: Path) -> dict[str, Any]:
    info_path = run_path / "gen_template_info.yaml"
    if not info_path.is_file():
        return {}
    try:
        loaded = yaml.safe_load(info_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError):
        return {}
    if not isinstance(loaded, dict):
        return {}
    metadata = loaded.get("metadata")
    return metadata if isinstance(metadata, dict) else {}


def _entity_template(section: str) -> str:
    """Render one visible copy-and-edit entry ignored by entity extraction."""

    entity_id, title, fields = ENTITY_TEMPLATES[section]
    return "\n".join(
        [
            (
                "<!-- Copy this complete entry, advance the ID, replace every "
                "placeholder, and change Status from template. -->"
            ),
            "",
            f"### {entity_id} — {title}",
            "",
            *(f"- **{field}:** _Not recorded._" for field in fields),
            "- **Status:** template",
        ]
    )


def _results_template() -> str:
    """Seed observations plus an empty curation-owned evidence gallery."""

    return "\n".join(
        [
            _entity_template("Results"),
            "",
            "### Curated evidence",
            "",
            CURATED_START_MARKER,
            "",
            (
                "<!-- Add reviewed FNN figures through evidence curation so "
                "the SVG snapshot and manifest stay synchronized. -->"
            ),
            "",
            CURATED_END_MARKER,
        ]
    )


def default_section_content(name: str) -> str:
    """Return the visible placeholder and edit guidance for one section."""

    content = {
        "Study intent": "\n".join(
            [
                "- **Plain-language objective:** _Not recorded._",
                "- **Primary research question:** _Not recorded._",
                "- **Decision this experiment should inform:** _Not recorded._",
                "- **Expected contribution:** _Not recorded._",
            ]
        ),
        "Hypothesis": _entity_template("Hypothesis"),
        "Alternative hypotheses": _entity_template("Alternative hypotheses"),
        "Goal": "_Not recorded._",
        "Rationale": "_Not recorded._",
        "Sources": _entity_template("Sources"),
        "Success criteria": "\n".join(
            [
                "- **Primary outcome:** _Not recorded._",
                "- **Success threshold:** _Not recorded._",
                "- **Failure or stop criterion:** _Not recorded._",
                "- **Decision after an ambiguous result:** _Not recorded._",
            ]
        ),
        "Protocols": "_Not recorded._",
        "Protocol deviations": "_None recorded._",
        "Plate setup": "\n".join(
            [
                "[Open the source plate workbook](plate_setup.xlsx)",
                "",
                PLATE_START_MARKER,
                "",
                "_Plate summary has not been generated._",
                "",
                PLATE_END_MARKER,
            ]
        ),
        "Results": _results_template(),
        "Conclusions": _entity_template("Conclusions"),
        "Limitations": "_Not recorded._",
        "Knowledge gaps": _entity_template("Knowledge gaps"),
        "Decisions": _entity_template("Decisions"),
        "Next experiments": _entity_template("Next experiments"),
        "Ideas": _entity_template("Ideas"),
        "Notes": "_None recorded._",
        "Provenance": (
            "- Record created with the run-local research-record template.\n"
            f"- Record format version: {RESEARCH_RECORD_FORMAT_VERSION}"
        ),
    }
    return content[name]


def _render_new_note(run_path: Path) -> tuple[str, str]:
    run_id = run_path.name
    experiment_date, family_id, replicate, experiment_id, default_title = (
        _run_identity(run_id)
    )
    plate_setup = run_path / "plate_setup.xlsx"
    if not plate_setup.is_file():
        raise ResearchRecordError(
            f"Cannot create {run_id}.md without {plate_setup}."
        )
    supplied = _record_metadata(run_path)
    title = str(supplied.get("title") or default_title).strip()
    project = str(supplied.get("project") or "AQM").strip()
    tags = ["experiment", _identifier(project), family_id]
    frontmatter = {
        "schema_version": 1,
        "type": "experiment",
        "experiment_id": experiment_id,
        "title": title,
        "project": project,
        "family_id": family_id,
        "experiment_date": experiment_date,
        "replicate": replicate,
        "note_role": "canonical",
        "local_run": run_id,
        "canonical_run": run_id,
        "run_ids": [run_id],
        "plate_setup": {
            "source": "plate_setup.xlsx",
            "source_sha256": _sha256(plate_setup),
        },
        "evidence_manifest": "evidence/manifest.yaml",
        "review_status": "needs-review",
        "tags": list(dict.fromkeys(tags)),
    }
    blocks = [f"# {title}"]
    for section in RESEARCH_SECTION_ORDER:
        blocks.extend([f"## {section}", default_section_content(section)])
    note_text = (
        "---\n"
        + yaml.safe_dump(frontmatter, sort_keys=False, allow_unicode=True)
        + "---\n\n"
        + "\n\n".join(blocks)
        + "\n"
    )
    manifest_text = yaml.safe_dump(
        {
            "schema_version": 1,
            "experiment_id": experiment_id,
            "figures": [],
        },
        sort_keys=False,
    )
    return note_text, manifest_text


def _split_frontmatter(text: str, path: Path) -> tuple[str, str]:
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        raise ResearchRecordError(f"{path}: missing YAML frontmatter")
    try:
        closing = lines.index("---", 1)
    except ValueError as error:
        raise ResearchRecordError(f"{path}: unclosed YAML frontmatter") from error
    return "\n".join(lines[: closing + 1]), "\n".join(lines[closing + 1 :]).lstrip()


def _insert_section(body: str, *, before: str, name: str) -> str:
    anchor = re.search(rf"^## {re.escape(before)}\s*$", body, re.MULTILINE)
    if anchor is None:
        raise ResearchRecordError(
            f"Cannot add '## {name}' because anchor '## {before}' is missing."
        )
    block = f"## {name}\n\n{default_section_content(name)}\n\n"
    return body[: anchor.start()] + block + body[anchor.start() :]


def extend_record_text(text: str, *, path: Path | str = Path("<record>")) -> tuple[str, tuple[str, ...]]:
    """Add missing research sections while preserving every existing section."""

    record_path = Path(path)
    frontmatter, body = _split_frontmatter(text, record_path)
    if H1_HEADING.search(body) is None:
        raise ResearchRecordError(f"{record_path}: missing level-one title")
    existing = set(match.group("name").strip() for match in H2_HEADING.finditer(body))
    added: list[str] = []
    for before, name in SECTION_INSERTIONS:
        if name in existing:
            continue
        body = _insert_section(body, before=before, name=name)
        existing.add(name)
        added.append(name)
    missing = [name for name in RESEARCH_SECTION_ORDER if name not in existing]
    if missing:
        raise ResearchRecordError(
            f"{record_path}: cannot extend record; missing base sections: "
            + ", ".join(missing)
        )
    return frontmatter + "\n\n" + body.rstrip() + "\n", tuple(added)


def plan_research_record(run_path: Path | str) -> ResearchRecordPlan:
    """Plan a new record or a purely additive extension of an existing one."""

    run = Path(run_path).resolve()
    if not run.is_dir():
        raise ResearchRecordError(f"Run directory does not exist: {run}")
    note = run / f"{run.name}.md"
    if note.is_file():
        current = note.read_text(encoding="utf-8")
        updated, added = extend_record_text(current, path=note)
        return ResearchRecordPlan(
            run_path=run,
            note_path=note,
            manifest_path=None,
            note_text=updated,
            manifest_text=None,
            action="update" if added else "unchanged",
            added_sections=added,
        )

    note_text, manifest_text = _render_new_note(run)
    manifest = run / "evidence" / "manifest.yaml"
    if manifest.exists():
        raise ResearchRecordError(
            f"{manifest} exists without its owning experiment note."
        )
    return ResearchRecordPlan(
        run_path=run,
        note_path=note,
        manifest_path=manifest,
        note_text=note_text,
        manifest_text=manifest_text,
        action="create",
        added_sections=RESEARCH_SECTION_ORDER,
    )


def write_research_record(plan: ResearchRecordPlan) -> tuple[Path, ...]:
    """Apply one preflighted additive plan."""

    if plan.action == "unchanged":
        return ()
    if plan.action == "create":
        if plan.note_path.exists() or (
            plan.manifest_path is not None and plan.manifest_path.exists()
        ):
            raise ResearchRecordError("Record targets changed after preflight.")
        assert plan.manifest_path is not None
        assert plan.manifest_text is not None
        plan.manifest_path.parent.mkdir(parents=True, exist_ok=True)
        plan.manifest_path.write_text(plan.manifest_text, encoding="utf-8")
    plan.note_path.write_text(plan.note_text, encoding="utf-8")
    paths = [plan.note_path]
    if plan.action == "create" and plan.manifest_path is not None:
        paths.append(plan.manifest_path)
    return tuple(paths)


def ensure_research_record(run_path: Path | str) -> ResearchRecordPlan:
    """Create or safely extend one run-local research record."""

    plan = plan_research_record(run_path)
    write_research_record(plan)
    return plan


def extract_record_entities(
    text: str,
    *,
    path: Path | str = Path("<record>"),
) -> tuple[RecordEntity, ...]:
    """Extract typed HNN/SNN/ONN/CNN/GNN/DNN/XNN/INN entries."""

    _, body = _split_frontmatter(text, Path(path))
    h2_matches = list(H2_HEADING.finditer(body))
    entities: list[RecordEntity] = []
    seen: set[str] = set()
    for section_index, section_match in enumerate(h2_matches):
        section = section_match.group("name").strip()
        prefix = ENTITY_PREFIXES.get(section)
        if prefix is None:
            continue
        section_end = (
            h2_matches[section_index + 1].start()
            if section_index + 1 < len(h2_matches)
            else len(body)
        )
        section_body = body[section_match.end() : section_end]
        matches = list(ENTITY_HEADING.finditer(section_body))
        for index, match in enumerate(matches):
            entity_id = match.group("id")
            if not entity_id.startswith(prefix):
                continue
            if entity_id in seen:
                raise ResearchRecordError(
                    f"{path}: duplicate structured entry {entity_id}"
                )
            seen.add(entity_id)
            end = matches[index + 1].start() if index + 1 < len(matches) else len(section_body)
            entry_body = section_body[match.end() : end].strip()
            fields = {}
            for line in entry_body.splitlines():
                field = FIELD_LINE.match(line.strip())
                if field:
                    fields[field.group("name").strip()] = field.group("value").strip()
            if fields.get("Status", "").casefold() == "template":
                continue
            entities.append(
                RecordEntity(
                    id=entity_id,
                    section=section,
                    title=match.group("title").strip(),
                    fields=fields,
                    body=entry_body,
                )
            )
    return tuple(entities)


def discover_record_runs(experiment_root: Path | str) -> tuple[Path, ...]:
    """Find direct run folders that either own a note or a plate workbook."""

    from .run_identity import is_run_alias

    root = Path(experiment_root).resolve()
    return tuple(
        path
        for path in sorted(root.iterdir())
        if path.is_dir()
        and not is_run_alias(path)
        and (
            (path / f"{path.name}.md").is_file()
            or (path / "plate_setup.xlsx").is_file()
        )
    )


def plan_research_records(
    runs: Iterable[Path | str],
) -> tuple[ResearchRecordPlan, ...]:
    """Preflight all record changes before writing any of them."""

    return tuple(plan_research_record(run) for run in runs)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Create missing experiment research records and add newly required "
            "sections without replacing authored Markdown."
        )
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
        help="Apply the preflighted additive changes. The default is a dry run.",
    )
    args = parser.parse_args()
    try:
        plans = plan_research_records(
            discover_record_runs(args.experiment_root)
        )
        if args.write:
            for plan in plans:
                write_research_record(plan)
    except ResearchRecordError as error:
        parser.error(str(error))
    action = "WROTE" if args.write else "DRY RUN"
    for plan in plans:
        if plan.action == "unchanged":
            continue
        detail = (
            f"{len(plan.added_sections)} section(s)"
            if plan.action == "update"
            else "new record and evidence manifest"
        )
        print(f"{action}: {plan.note_path} ({detail})")
    counts = {
        action_name: sum(plan.action == action_name for plan in plans)
        for action_name in ("create", "update", "unchanged")
    }
    print(
        f"{action}: {len(plans)} run(s); {counts['create']} create, "
        f"{counts['update']} update, {counts['unchanged']} unchanged."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
