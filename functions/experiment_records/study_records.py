"""Create and safely edit one curator-owned study record per family dossier.

Family dossiers remain Stage 9 source ledgers.  A study record is a separate,
family-scoped Markdown document that can synthesize those sources without ever
rewriting the dossier or run-level records.
"""

from __future__ import annotations

import difflib
import hashlib
import os
import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[2]
STUDY_DIRECTORY = PROJECT_ROOT / "docs" / "experiments" / "studies"
STUDY_TYPE = "family-study"
SOURCE_START = "<!-- study:source-context:start -->"
SOURCE_END = "<!-- study:source-context:end -->"
SOURCE_SECTION = "Source context"
EDITABLE_SECTIONS = (
    "Study question",
    "Synthesized claims",
    "Open questions",
    "Decisions",
    "Next experiments",
    "Notes",
)
H2_HEADING = re.compile(r"^## (?P<name>.+)$", re.MULTILINE)


class StudyRecordError(ValueError):
    """Raised when a family study cannot be loaded, planned, or saved."""


class StudyRecordConflictError(StudyRecordError):
    """Raised when an externally edited study changed after it was loaded."""


@dataclass(frozen=True)
class StudySource:
    """The immutable Stage 9 source context consumed by one family study."""

    family_id: str
    title: str
    dossier_path: Path
    run_ids: tuple[str, ...]
    dossier_sha256: str


@dataclass(frozen=True)
class StudySection:
    """One visible level-two section in a family study."""

    name: str
    content: str
    editable: bool


@dataclass(frozen=True)
class FamilyStudy:
    """A loaded curator-owned study and its current Stage 9 source."""

    path: Path
    text: str
    source_sha256: str
    metadata: Mapping[str, object]
    sections: tuple[StudySection, ...]
    source: StudySource

    @property
    def source_is_current(self) -> bool:
        return self.metadata.get("source_dossier_sha256") == self.source.dossier_sha256

    def section(self, name: str) -> StudySection:
        for section in self.sections:
            if section.name == name:
                return section
        raise StudyRecordError(f"Study has no section named {name!r}")


@dataclass(frozen=True)
class StudyCreatePlan:
    """A fully rendered initial study record that has not been written."""

    path: Path
    source: StudySource
    text: str


@dataclass(frozen=True)
class StudyUpdate:
    """Curator-owned section edits plus an optional source-context refresh."""

    text_by_section: Mapping[str, str] = field(default_factory=dict)
    refresh_source: bool = False


@dataclass(frozen=True)
class StudyUpdatePlan:
    """A preflighted, conflict-safe prospective study update."""

    study: FamilyStudy
    text: str
    diff_text: str

    @property
    def changed(self) -> bool:
        return self.text != self.study.text


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _frontmatter(text: str, *, path: Path) -> tuple[dict[str, object], str]:
    lines = text.splitlines()
    if len(lines) < 3 or lines[0] != "---":
        raise StudyRecordError(f"{path}: missing YAML frontmatter")
    try:
        closing = lines.index("---", 1)
    except ValueError as error:
        raise StudyRecordError(f"{path}: unclosed YAML frontmatter") from error
    try:
        metadata = yaml.safe_load("\n".join(lines[1:closing]))
    except yaml.YAMLError as error:
        raise StudyRecordError(f"{path}: invalid YAML frontmatter") from error
    if not isinstance(metadata, dict):
        raise StudyRecordError(f"{path}: frontmatter must be a mapping")
    return metadata, "\n".join(lines[closing + 1 :]).lstrip("\n")


def _section_ranges(body: str) -> tuple[tuple[str, int, int], ...]:
    headings = list(H2_HEADING.finditer(body))
    names: set[str] = set()
    ranges: list[tuple[str, int, int]] = []
    for index, heading in enumerate(headings):
        name = heading.group("name").strip()
        if name in names:
            raise StudyRecordError(f"Study contains duplicate section {name!r}")
        names.add(name)
        end = headings[index + 1].start() if index + 1 < len(headings) else len(body)
        ranges.append((name, heading.end(), end))
    return tuple(ranges)


def _replace_section(body: str, *, name: str, content: str) -> str:
    for section_name, start, end in _section_ranges(body):
        if section_name == name:
            replacement = "\n\n" + content.strip() + "\n\n" if content.strip() else "\n\n"
            return body[:start] + replacement + body[end:]
    raise StudyRecordError(f"Study has no section named {name!r}")


def _replace_frontmatter(text: str, metadata: Mapping[str, object], body: str) -> str:
    rendered = yaml.safe_dump(dict(metadata), sort_keys=False, allow_unicode=True).strip()
    return f"---\n{rendered}\n---\n\n{body.rstrip()}\n"


def _relative_path(source: Path, destination: Path) -> str:
    return Path(os.path.relpath(source, destination.parent)).as_posix()


def source_from_dossier(
    *,
    family_id: str,
    title: str,
    dossier_path: Path | str,
    run_ids: tuple[str, ...] | list[str],
) -> StudySource:
    """Create a source descriptor from a Stage 5 validated dossier."""

    path = Path(dossier_path).expanduser().resolve()
    if not path.is_file():
        raise StudyRecordError(f"Family dossier does not exist: {path}")
    if not family_id.strip() or not title.strip():
        raise StudyRecordError("Family source needs a non-empty ID and title")
    return StudySource(
        family_id=family_id,
        title=title,
        dossier_path=path,
        run_ids=tuple(run_ids),
        dossier_sha256=_sha256(path.read_text(encoding="utf-8")),
    )


def study_path_for(source: StudySource, directory: Path | str = STUDY_DIRECTORY) -> Path:
    return Path(directory).expanduser().resolve() / f"{source.family_id}.md"


def _source_context(source: StudySource, destination: Path) -> str:
    relative = _relative_path(source.dossier_path, destination)
    runs = ", ".join(f"`{run_id}`" for run_id in source.run_ids) or "_None recorded._"
    return "\n".join(
        [
            SOURCE_START,
            "",
            f"- **Family dossier:** [{source.title}]({relative})",
            f"- **Family ID:** `{source.family_id}`",
            f"- **Canonical source runs:** {runs}",
            f"- **Dossier content hash:** `{source.dossier_sha256}`",
            "",
            "This generated context identifies the source ledger only. Curated "
            "interpretation and study claims belong in the sections below.",
            "",
            SOURCE_END,
        ]
    )


def _new_study_text(source: StudySource, path: Path) -> str:
    metadata = {
        "type": STUDY_TYPE,
        "study_id": source.family_id,
        "family_id": source.family_id,
        "source_dossier": _relative_path(source.dossier_path, path),
        "source_dossier_sha256": source.dossier_sha256,
        "source_run_ids": list(source.run_ids),
        "study_status": "draft",
    }
    sections = {
        SOURCE_SECTION: _source_context(source, path),
        "Study question": "_State the family-level question this study addresses._",
        "Synthesized claims": "\n".join(
            [
                "### SC01 — Template synthesized claim",
                "",
                "- **Statement:** _What does the family-level evidence support?_",
                "- **Evidence:** _Cite source runs, entries, and FNN figures from the dossier._",
                "- **Interpretation:** _Separate the inference from the recorded evidence._",
                "- **Confidence:** _Not assessed._",
                "- **Status:** template",
            ]
        ),
        "Open questions": "\n".join(
            [
                "### G01 — Template open question",
                "",
                "- **Unknown:** _What remains unresolved across this family?_",
                "- **Why it matters:** _Not recorded._",
                "- **Resolution path:** _Not recorded._",
                "- **Status:** template",
            ]
        ),
        "Decisions": "\n".join(
            [
                "### D01 — Template study decision",
                "",
                "- **Decision:** _Not recorded._",
                "- **Rationale:** _Not recorded._",
                "- **Status:** template",
            ]
        ),
        "Next experiments": "\n".join(
            [
                "### X01 — Template next experiment",
                "",
                "- **Question:** _Not recorded._",
                "- **Objective:** _Not recorded._",
                "- **Design:** _Not recorded._",
                "- **Expected outcome:** _Not recorded._",
                "- **Status:** template",
            ]
        ),
        "Notes": "_Add curator notes, boundaries, or source-reading context here._",
    }
    body = "\n\n".join(
        [
            f"# {source.title} — Family study",
            *(f"## {name}\n\n{content}" for name, content in sections.items()),
        ]
    )
    return _replace_frontmatter("---\n---\n", metadata, body)


def plan_study_create(
    source: StudySource,
    *,
    directory: Path | str = STUDY_DIRECTORY,
) -> StudyCreatePlan:
    """Prepare a new family study without modifying the filesystem."""

    path = study_path_for(source, directory)
    if path.exists():
        raise StudyRecordError(f"Family study already exists: {path}")
    return StudyCreatePlan(path=path, source=source, text=_new_study_text(source, path))


def write_study_create(plan: StudyCreatePlan) -> Path:
    """Atomically write an initial study while refusing to overwrite one."""

    if plan.path.exists():
        raise StudyRecordConflictError(f"Family study already exists: {plan.path}")
    plan.path.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write(plan.path, plan.text)
    return plan.path


def load_family_study(
    source: StudySource,
    *,
    directory: Path | str = STUDY_DIRECTORY,
) -> FamilyStudy | None:
    """Load a study for a selected family, returning ``None`` before creation."""

    path = study_path_for(source, directory)
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    metadata, body = _frontmatter(text, path=path)
    if metadata.get("type") != STUDY_TYPE or metadata.get("family_id") != source.family_id:
        raise StudyRecordError(f"{path}: not a {source.family_id!r} family study")
    names = {name for name, _, _ in _section_ranges(body)}
    missing = [name for name in (SOURCE_SECTION, *EDITABLE_SECTIONS) if name not in names]
    if missing:
        raise StudyRecordError(f"{path}: missing required sections: {', '.join(missing)}")
    sections = tuple(
        StudySection(name, body[start:end].strip(), name in EDITABLE_SECTIONS)
        for name, start, end in _section_ranges(body)
    )
    source_context = next(section.content for section in sections if section.name == SOURCE_SECTION)
    if SOURCE_START not in source_context or SOURCE_END not in source_context:
        raise StudyRecordError(f"{path}: source context markers are missing")
    return FamilyStudy(
        path=path,
        text=text,
        source_sha256=_sha256(text),
        metadata=metadata,
        sections=sections,
        source=source,
    )


def plan_study_update(study: FamilyStudy, update: StudyUpdate) -> StudyUpdatePlan:
    """Render a prospective curator edit without writing the study file."""

    metadata, body = _frontmatter(study.text, path=study.path)
    for name, content in update.text_by_section.items():
        if name not in EDITABLE_SECTIONS:
            raise StudyRecordError(f"{name!r} is not an editable study section")
        if not isinstance(content, str) or "\x00" in content:
            raise StudyRecordError(f"{name!r} must be normal Markdown text")
        body = _replace_section(body, name=name, content=content)
    if update.refresh_source:
        body = _replace_section(
            body,
            name=SOURCE_SECTION,
            content=_source_context(study.source, study.path),
        )
        metadata["source_dossier"] = _relative_path(study.source.dossier_path, study.path)
        metadata["source_dossier_sha256"] = study.source.dossier_sha256
        metadata["source_run_ids"] = list(study.source.run_ids)
    candidate = _replace_frontmatter(study.text, metadata, body)
    diff = "".join(
        difflib.unified_diff(
            study.text.splitlines(keepends=True),
            candidate.splitlines(keepends=True),
            fromfile=str(study.path),
            tofile=str(study.path),
        )
    )
    return StudyUpdatePlan(study=study, text=candidate, diff_text=diff)


def write_study_update(plan: StudyUpdatePlan) -> Path | None:
    """Atomically save a planned study after checking for external edits."""

    if not plan.changed:
        return None
    current = plan.study.path.read_text(encoding="utf-8")
    if _sha256(current) != plan.study.source_sha256:
        raise StudyRecordConflictError(
            f"{plan.study.path} changed after it was loaded; reload before saving."
        )
    _atomic_write(plan.study.path, plan.text)
    return plan.study.path


def _atomic_write(path: Path, text: str) -> None:
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.stem}.", suffix=".md", dir=path.parent, text=True
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
