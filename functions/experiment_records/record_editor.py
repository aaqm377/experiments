"""Read, plan, validate, and safely save canonical experiment-record edits.

This is the non-Marimo service used by the Run Hub's future record editor.
It deliberately edits only user-owned narrative and structured research
entries. Plate summaries and curated-evidence galleries remain owned by their
respective generators.
"""

from __future__ import annotations

import difflib
import hashlib
import os
import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

import yaml

from .research_records import (
    CURATED_END_MARKER,
    CURATED_START_MARKER,
    ENTITY_PREFIXES,
    ENTITY_TEMPLATES,
    PLATE_END_MARKER,
    PLATE_START_MARKER,
    RESEARCH_SECTION_ORDER,
)
from .validation import ValidationIssue, validate_experiment_note_text


H2_HEADING = re.compile(r"^## (?P<name>.+)$", re.MULTILINE)
ENTITY_HEADING = re.compile(
    r"^### (?P<id>[A-Z][0-9]{2,})\s+—\s+(?P<title>.+)$",
    re.MULTILINE,
)
FIELD_LINE = re.compile(r"^- \*\*(?P<name>[^*]+):\*\*\s*(?P<value>.*)$")
ENTRY_ID = re.compile(r"^[A-Z][0-9]{2,}$")
FIGURE_REFERENCE = re.compile(r"\bF[0-9]{2,}\b")
CURATED_EVIDENCE_HEADING = re.compile(r"^### Curated evidence\s*$", re.MULTILINE)

# These sections are author-owned prose. Structured entry sections are edited
# through ``entries_by_section`` instead, and generated sections are excluded.
EDITABLE_TEXT_SECTIONS = frozenset(
    {
        "Study intent",
        "Goal",
        "Rationale",
        "Success criteria",
        "Protocols",
        "Protocol deviations",
        "Limitations",
        "Notes",
    }
)
EDITABLE_ENTRY_SECTIONS = frozenset(ENTITY_PREFIXES)
PROTECTED_SECTIONS = frozenset({"Plate setup", "Provenance"})


class RecordEditError(ValueError):
    """Raised when an edit cannot preserve the record contract."""


class RecordEditConflictError(RecordEditError):
    """Raised when Obsidian or another process changed a note before saving."""


@dataclass(frozen=True)
class RecordField:
    """One labeled field in a structured Markdown entry."""

    name: str
    value: str


@dataclass(frozen=True)
class RecordEntry:
    """A structured H/S/O/C/G/D/X/I entry, including visible templates."""

    id: str
    section: str
    title: str
    fields: tuple[RecordField, ...]
    notes: str = ""

    @property
    def status(self) -> str | None:
        for field in self.fields:
            if field.name == "Status":
                return field.value
        return None


@dataclass(frozen=True)
class RecordSection:
    """One visible level-two Markdown section in its original order."""

    name: str
    content: str
    editable: bool


@dataclass(frozen=True)
class EvidenceFigure:
    """One approved figure available to cite from the evidence manifest."""

    id: str
    caption: str
    snapshot_path: Path
    supports: tuple[str, ...]


@dataclass(frozen=True)
class ExperimentRecord:
    """A selected run record resolved to its canonical editable document."""

    requested_note_path: Path
    canonical_note_path: Path
    source_sha256: str
    metadata: Mapping[str, Any]
    sections: tuple[RecordSection, ...]
    entries: tuple[RecordEntry, ...]
    figures: tuple[EvidenceFigure, ...]
    validation_issues: tuple[ValidationIssue, ...]
    text: str

    @property
    def is_mirror(self) -> bool:
        return self.requested_note_path != self.canonical_note_path

    @property
    def canonical_run(self) -> str:
        return str(self.metadata["canonical_run"])

    def section(self, name: str) -> RecordSection:
        for section in self.sections:
            if section.name == name:
                return section
        raise KeyError(f"Record has no section named {name!r}")

    def entries_for(self, section: str) -> tuple[RecordEntry, ...]:
        return tuple(entry for entry in self.entries if entry.section == section)


@dataclass(frozen=True)
class RecordUpdate:
    """User-owned replacements prepared by a record-editing UI.

    ``text_by_section`` replaces only author-owned prose. Every supplied entry
    section replaces its visible entries while preserving the generated curated
    evidence block in ``Results``.
    """

    text_by_section: Mapping[str, str] = field(default_factory=dict)
    entries_by_section: Mapping[str, tuple[RecordEntry, ...]] = field(
        default_factory=dict
    )


@dataclass(frozen=True)
class RecordUpdatePlan:
    """A preflighted update that has not yet modified the canonical note."""

    record: ExperimentRecord
    text: str
    diff_text: str
    validation_issues: tuple[ValidationIssue, ...]
    blocking_issues: tuple[ValidationIssue, ...]
    manifest_path: Path | None = None
    manifest_sha256: str | None = None
    manifest_text: str | None = None

    @property
    def changed(self) -> bool:
        return self.text != self.record.text

    @property
    def valid(self) -> bool:
        """Whether this edit introduces no new record-contract violation."""

        return not self.blocking_issues


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _read_frontmatter(text: str, *, path: Path) -> tuple[dict[str, Any], str]:
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        raise RecordEditError(f"{path}: missing YAML frontmatter")
    try:
        closing = lines.index("---", 1)
    except ValueError as error:
        raise RecordEditError(f"{path}: unclosed YAML frontmatter") from error
    try:
        metadata = yaml.safe_load("\n".join(lines[1:closing]))
    except yaml.YAMLError as error:
        raise RecordEditError(f"{path}: invalid YAML frontmatter") from error
    if not isinstance(metadata, dict):
        raise RecordEditError(f"{path}: frontmatter must be a mapping")
    return metadata, "\n".join(lines[closing + 1 :]).lstrip("\n")


def _note_path(value: Path | str) -> Path:
    path = Path(value).expanduser().resolve()
    return path / f"{path.name}.md" if path.is_dir() else path


def _canonical_note_path(note_path: Path, metadata: Mapping[str, Any]) -> Path:
    role = metadata.get("note_role")
    if role == "canonical":
        return note_path
    if role != "mirror":
        raise RecordEditError(f"{note_path}: note_role must be canonical or mirror")
    value = metadata.get("canonical_note")
    if not isinstance(value, str) or not value:
        raise RecordEditError(f"{note_path}: mirror record has no canonical_note")
    canonical = (note_path.parent / value).resolve()
    if not canonical.is_file():
        raise RecordEditError(f"{note_path}: canonical record does not exist: {canonical}")
    canonical_metadata, _ = _read_frontmatter(
        canonical.read_text(encoding="utf-8"), path=canonical
    )
    if canonical_metadata.get("note_role") != "canonical":
        raise RecordEditError(f"{note_path}: canonical_note does not point to a canonical record")
    return canonical


def _section_ranges(body: str) -> tuple[tuple[str, int, int], ...]:
    headings = list(H2_HEADING.finditer(body))
    if not headings:
        raise RecordEditError("Record body has no level-two sections")
    sections: list[tuple[str, int, int]] = []
    seen: set[str] = set()
    for index, heading in enumerate(headings):
        name = heading.group("name").strip()
        if name in seen:
            raise RecordEditError(f"Record contains duplicate section {name!r}")
        seen.add(name)
        end = headings[index + 1].start() if index + 1 < len(headings) else len(body)
        sections.append((name, heading.end(), end))
    return tuple(sections)


def _section_content(body: str, name: str) -> str:
    for section_name, start, end in _section_ranges(body):
        if section_name == name:
            return body[start:end].strip()
    raise RecordEditError(f"Record has no section named {name!r}")


def _parse_entries(section: str, content: str) -> tuple[RecordEntry, ...]:
    # Curated FNN figure headings live under Results, but they are generated
    # evidence-gallery artifacts rather than OXX observations. Do not expose
    # them in the structured-entry editor or attempt to validate them as
    # Results entries during an otherwise unrelated Results save.
    if section == "Results":
        curated_heading = CURATED_EVIDENCE_HEADING.search(content)
        if curated_heading is not None:
            content = content[:curated_heading.start()]
    matches = list(ENTITY_HEADING.finditer(content))
    entries: list[RecordEntry] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(content)
        entry_body = content[match.end() : end].strip()
        fields: list[RecordField] = []
        notes: list[str] = []
        for line in entry_body.splitlines():
            field_match = FIELD_LINE.match(line.strip())
            if field_match:
                fields.append(
                    RecordField(
                        field_match.group("name").strip(),
                        field_match.group("value").strip(),
                    )
                )
            else:
                notes.append(line)
        entries.append(
            RecordEntry(
                id=match.group("id"),
                section=section,
                title=match.group("title").strip(),
                fields=tuple(fields),
                notes="\n".join(notes).strip(),
            )
        )
    return tuple(entries)


def _read_figures(metadata: Mapping[str, Any], *, note_path: Path) -> tuple[EvidenceFigure, ...]:
    manifest_value = metadata.get("evidence_manifest")
    if not isinstance(manifest_value, str) or not manifest_value:
        raise RecordEditError(f"{note_path}: missing evidence_manifest")
    manifest_path = (note_path.parent / manifest_value).resolve()
    if not manifest_path.is_file():
        raise RecordEditError(f"{note_path}: evidence manifest does not exist: {manifest_path}")
    try:
        manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise RecordEditError(f"{manifest_path}: invalid evidence manifest") from error
    figures = manifest.get("figures") if isinstance(manifest, dict) else None
    if not isinstance(figures, list):
        raise RecordEditError(f"{manifest_path}: figures must be a list")
    parsed: list[EvidenceFigure] = []
    for figure in figures:
        if not isinstance(figure, dict):
            raise RecordEditError(f"{manifest_path}: figure must be a mapping")
        figure_id = figure.get("id")
        caption = figure.get("caption")
        snapshot = figure.get("snapshot")
        supports = figure.get("supports", [])
        if not isinstance(figure_id, str) or not isinstance(caption, str) or not isinstance(snapshot, str):
            raise RecordEditError(f"{manifest_path}: figure is missing id, caption, or snapshot")
        if not isinstance(supports, list) or not all(isinstance(value, str) for value in supports):
            raise RecordEditError(f"{manifest_path}: {figure_id} has invalid supports")
        parsed.append(
            EvidenceFigure(
                id=figure_id,
                caption=caption,
                snapshot_path=(manifest_path.parent / snapshot).resolve(),
                supports=tuple(supports),
            )
        )
    return tuple(parsed)


def load_experiment_record(note_or_run: Path | str) -> ExperimentRecord:
    """Load a selected record and resolve a mirror to its canonical owner."""

    requested = _note_path(note_or_run)
    if not requested.is_file():
        raise RecordEditError(f"Experiment record does not exist: {requested}")
    requested_metadata, _ = _read_frontmatter(
        requested.read_text(encoding="utf-8"), path=requested
    )
    canonical = _canonical_note_path(requested, requested_metadata)
    text = canonical.read_text(encoding="utf-8")
    metadata, body = _read_frontmatter(text, path=canonical)
    if metadata.get("note_role") != "canonical":
        raise RecordEditError(f"{canonical}: editable record must be canonical")
    issues = validate_experiment_note_text(
        text,
        note_path=canonical,
        check_files=False,
    )
    section_ranges = _section_ranges(body)
    missing = [
        name
        for name in RESEARCH_SECTION_ORDER
        if name not in {section_name for section_name, _, _ in section_ranges}
    ]
    if missing:
        raise RecordEditError(
            f"{canonical}: missing required sections: {', '.join(missing)}"
        )
    sections = tuple(
        RecordSection(
            name=name,
            content=body[start:end].strip(),
            editable=name in EDITABLE_TEXT_SECTIONS or name in EDITABLE_ENTRY_SECTIONS,
        )
        for name, start, end in section_ranges
    )
    entries = tuple(
        entry
        for section in sections
        if section.name in EDITABLE_ENTRY_SECTIONS
        for entry in _parse_entries(section.name, section.content)
    )
    return ExperimentRecord(
        requested_note_path=requested,
        canonical_note_path=canonical,
        source_sha256=_sha256_text(text),
        metadata=metadata,
        sections=sections,
        entries=entries,
        figures=_read_figures(metadata, note_path=canonical),
        validation_issues=issues,
        text=text,
    )


def _validate_entry(entry: RecordEntry, *, expected_section: str, seen_ids: set[str]) -> None:
    if entry.section != expected_section:
        raise RecordEditError(
            f"{entry.id}: section must be {expected_section!r}, not {entry.section!r}"
        )
    if not ENTRY_ID.fullmatch(entry.id):
        raise RecordEditError(f"{entry.id!r}: structured IDs must use one letter and at least two digits")
    required_prefix = ENTITY_PREFIXES[expected_section]
    if not entry.id.startswith(required_prefix):
        raise RecordEditError(
            f"{entry.id}: {expected_section} entries must start with {required_prefix}"
        )
    if entry.id in seen_ids:
        raise RecordEditError(f"Duplicate structured entry ID: {entry.id}")
    seen_ids.add(entry.id)
    if not entry.title.strip() or "\n" in entry.title:
        raise RecordEditError(f"{entry.id}: title must be one non-empty line")
    if not entry.fields:
        raise RecordEditError(f"{entry.id}: at least one field is required")
    names = [field.name.strip() for field in entry.fields]
    if len(names) != len(set(names)) or any(not name or "*" in name for name in names):
        raise RecordEditError(f"{entry.id}: field names must be non-empty and unique")
    if any("\n" in field.value for field in entry.fields):
        raise RecordEditError(f"{entry.id}: field values must be single-line")
    expected_fields = set(ENTITY_TEMPLATES[expected_section][2]) | {"Status"}
    missing = sorted(expected_fields - set(names))
    if missing:
        raise RecordEditError(
            f"{entry.id}: missing required fields: {', '.join(missing)}"
        )


def new_record_entry(section: str, existing_ids: tuple[str, ...] = ()) -> RecordEntry:
    """Create the next visible template entry for one structured section."""

    if section not in EDITABLE_ENTRY_SECTIONS:
        raise RecordEditError(f"{section!r} is not a structured-entry section")
    prefix = ENTITY_PREFIXES[section]
    numbers = [
        int(entry_id[len(prefix) :])
        for entry_id in existing_ids
        if entry_id.startswith(prefix) and entry_id[len(prefix) :].isdigit()
    ]
    _, title, fields = ENTITY_TEMPLATES[section]
    next_id = f"{prefix}{max(numbers, default=0) + 1:02d}"
    return RecordEntry(
        id=next_id,
        section=section,
        title=title,
        fields=tuple(
            [*(RecordField(field, "_Not recorded._") for field in fields), RecordField("Status", "template")]
        ),
    )


def merge_conclusion_evidence(
    evidence_text: str,
    figure_ids: tuple[str, ...] | list[str],
) -> str:
    """Replace only FNN references while retaining other evidence context."""

    remaining = FIGURE_REFERENCE.sub("", evidence_text)
    remaining = re.sub(r"\s*;\s*;\s*", "; ", remaining)
    remaining = re.sub(r"\s*,\s*,\s*", ", ", remaining).strip(" ;,")
    figures = ", ".join(dict.fromkeys(figure_ids))
    return "; ".join(part for part in (figures, remaining) if part)


def _render_entries(entries: tuple[RecordEntry, ...], *, section: str, seen_ids: set[str] | None) -> str:
    blocks: list[str] = []
    for entry in entries:
        if seen_ids is not None:
            _validate_entry(entry, expected_section=section, seen_ids=seen_ids)
        lines = [f"### {entry.id} — {entry.title.strip()}", ""]
        lines.extend(
            f"- **{field.name.strip()}:** {field.value.strip()}" for field in entry.fields
        )
        if entry.notes.strip():
            lines.extend(["", entry.notes.strip()])
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def _curated_evidence_block(content: str) -> str:
    has_start = CURATED_START_MARKER in content
    has_end = CURATED_END_MARKER in content
    if has_start != has_end or content.count(CURATED_START_MARKER) != 1 or content.count(CURATED_END_MARKER) != 1:
        raise RecordEditError("Results has invalid curated-evidence markers")
    heading = CURATED_EVIDENCE_HEADING.search(content)
    if heading is None:
        raise RecordEditError("Results has no Curated evidence heading")
    block = content[heading.start() :].strip()
    if CURATED_START_MARKER not in block or CURATED_END_MARKER not in block:
        raise RecordEditError("Curated evidence heading does not contain its generated block")
    return block


def _replace_section(body: str, *, name: str, content: str) -> str:
    for section_name, start, end in _section_ranges(body):
        if section_name == name:
            rendered = content.strip()
            replacement = "\n\n" + rendered + "\n\n" if rendered else "\n\n"
            return body[:start] + replacement + body[end:]
    raise RecordEditError(f"Record has no section named {name!r}")


def _replace_body(text: str, body: str) -> str:
    lines = text.splitlines()
    closing = lines.index("---", 1)
    return "\n".join(lines[: closing + 1]) + "\n\n" + body.rstrip() + "\n"


def _evidence_manifest_update(
    record: ExperimentRecord,
    conclusions: tuple[RecordEntry, ...],
) -> tuple[Path, str, str]:
    """Synchronize manifest ``supports`` values from Conclusion Evidence fields."""

    value = record.metadata.get("evidence_manifest")
    if not isinstance(value, str) or not value:
        raise RecordEditError("Canonical record has no evidence_manifest path")
    manifest_path = (record.canonical_note_path.parent / value).resolve()
    if not manifest_path.is_file():
        raise RecordEditError(f"Evidence manifest does not exist: {manifest_path}")
    original = manifest_path.read_text(encoding="utf-8")
    try:
        manifest = yaml.safe_load(original)
    except yaml.YAMLError as error:
        raise RecordEditError(f"{manifest_path}: invalid evidence manifest") from error
    figures = manifest.get("figures") if isinstance(manifest, dict) else None
    if not isinstance(figures, list):
        raise RecordEditError(f"{manifest_path}: figures must be a list")
    figure_ids = {
        str(figure.get("id"))
        for figure in figures
        if isinstance(figure, dict) and isinstance(figure.get("id"), str)
    }
    supports_by_conclusion: dict[str, set[str]] = {}
    for conclusion in conclusions:
        evidence_value = next(
            (field.value for field in conclusion.fields if field.name == "Evidence"),
            "",
        )
        figure_references = set(FIGURE_REFERENCE.findall(evidence_value))
        missing = sorted(figure_references - figure_ids)
        if missing:
            raise RecordEditError(
                f"{conclusion.id}: Evidence references figures not in the curated manifest: "
                + ", ".join(missing)
            )
        supports_by_conclusion[conclusion.id] = figure_references
    for figure in figures:
        if not isinstance(figure, dict):
            raise RecordEditError(f"{manifest_path}: figure must be a mapping")
        figure_id = figure.get("id")
        if not isinstance(figure_id, str):
            raise RecordEditError(f"{manifest_path}: figure is missing its id")
        figure["supports"] = [
            conclusion.id
            for conclusion in conclusions
            if figure_id in supports_by_conclusion[conclusion.id]
        ]
    return (
        manifest_path,
        _sha256_text(original),
        yaml.safe_dump(manifest, sort_keys=False, allow_unicode=True),
    )


def render_record_update(
    record: ExperimentRecord, update: RecordUpdate, *, validate_entries: bool = True,
) -> str:
    """Compose the candidate Markdown without writing the note or manifest."""

    _, body = _read_frontmatter(record.text, path=record.canonical_note_path)
    for section, content in update.text_by_section.items():
        if section in PROTECTED_SECTIONS or section not in EDITABLE_TEXT_SECTIONS:
            raise RecordEditError(f"{section!r} is not an editable narrative section")
        if not isinstance(content, str):
            raise RecordEditError(f"{section!r} content must be text")
        body = _replace_section(body, name=section, content=content)

    seen_ids = {
        entry.id
        for entry in record.entries
        if entry.section not in update.entries_by_section
    } if validate_entries else None
    for section, entries in update.entries_by_section.items():
        if section not in EDITABLE_ENTRY_SECTIONS:
            raise RecordEditError(f"{section!r} is not an editable structured-entry section")
        if not isinstance(entries, tuple):
            raise RecordEditError(f"{section!r} entries must be a tuple")
        original = _section_content(body, section)
        rendered = _render_entries(entries, section=section, seen_ids=seen_ids)
        # Historical notes can have freeform observations before the first entry.
        # Retain that material when the editor renders the structured portion.
        boundary = ENTITY_HEADING.search(original)
        prefix = original[:boundary.start()].strip() if boundary else original
        if section == "Results":
            gallery = CURATED_EVIDENCE_HEADING.search(prefix)
            if gallery is not None:
                prefix = prefix[:gallery.start()].strip()
        if rendered and prefix == "_Not recorded._":
            prefix = ""
        rendered = "\n\n".join(part for part in (prefix, rendered) if part)
        if section == "Results":
            curated = _curated_evidence_block(original)
            rendered = "\n\n".join(part for part in (rendered, curated) if part)
        body = _replace_section(body, name=section, content=rendered)

    return _replace_body(record.text, body)


def plan_record_update(record: ExperimentRecord, update: RecordUpdate) -> RecordUpdatePlan:
    """Render and validate a prospective canonical-record update in memory."""

    candidate = render_record_update(record, update)
    manifest_path = None
    manifest_sha256 = None
    manifest_text = None
    if "Conclusions" in update.entries_by_section:
        manifest_path, manifest_sha256, manifest_text = _evidence_manifest_update(
            record,
            update.entries_by_section["Conclusions"],
        )
    issues = validate_experiment_note_text(
        candidate,
        note_path=record.canonical_note_path,
        check_files=False,
    )
    blocking = tuple(sorted(set(issues) - set(record.validation_issues)))
    diff = "".join(
        difflib.unified_diff(
            record.text.splitlines(keepends=True),
            candidate.splitlines(keepends=True),
            fromfile=str(record.canonical_note_path),
            tofile=str(record.canonical_note_path),
        )
    )
    return RecordUpdatePlan(
        record=record,
        text=candidate,
        diff_text=diff,
        validation_issues=issues,
        blocking_issues=blocking,
        manifest_path=manifest_path,
        manifest_sha256=manifest_sha256,
        manifest_text=manifest_text,
    )


def write_record_update(plan: RecordUpdatePlan) -> Path | None:
    """Atomically save one valid plan if its source text is still current."""

    if not plan.changed:
        return None
    if not plan.valid:
        rendered = "; ".join(str(issue) for issue in plan.blocking_issues)
        raise RecordEditError(f"Cannot save invalid record update: {rendered}")
    path = plan.record.canonical_note_path
    current = path.read_text(encoding="utf-8")
    if _sha256_text(current) != plan.record.source_sha256:
        raise RecordEditConflictError(
            f"{path} changed after it was loaded; reload before saving."
        )
    if plan.manifest_path is not None:
        if plan.manifest_sha256 is None or plan.manifest_text is None:
            raise RecordEditError("Conclusion evidence update is missing manifest content")
        manifest_current = plan.manifest_path.read_text(encoding="utf-8")
        if _sha256_text(manifest_current) != plan.manifest_sha256:
            raise RecordEditConflictError(
                f"{plan.manifest_path} changed after it was loaded; reload before saving."
            )
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.stem}.",
        suffix=".md",
        dir=path.parent,
        text=True,
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(plan.text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    if plan.manifest_path is not None and plan.manifest_text is not None:
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{plan.manifest_path.stem}.",
            suffix=".yaml",
            dir=plan.manifest_path.parent,
            text=True,
        )
        temporary = Path(temporary_name)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                handle.write(plan.manifest_text)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, plan.manifest_path)
        finally:
            temporary.unlink(missing_ok=True)
    return path
