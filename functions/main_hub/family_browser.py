"""Read-only discovery and parsing for Study Hub family dossiers.

Stage 5 deliberately consumes existing Stage 9 ledgers.  It does not regenerate
them, change their curated interpretation blocks, or create study records.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Iterable

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[2]
FAMILY_DIRECTORY = PROJECT_ROOT / "docs" / "experiments" / "families"
H2_HEADING = re.compile(r"^## (?P<name>.+)$", re.MULTILINE)
RUN_LINK = re.compile(
    r"^### (?P<date>\d{4}-\d{2}-\d{2}) — \[(?P<run>[^\]]+)\]",
    re.MULTILINE,
)
ENTITY_HEADING = re.compile(r"^### [A-Z][0-9]{2,}\s+—\s+", re.MULTILINE)
CURATED_START = "<!-- family-synthesis:curated-interpretation:start -->"
CURATED_END = "<!-- family-synthesis:curated-interpretation:end -->"
PLACEHOLDER_INTERPRETATION = "_Add a family-level interpretation here."


class FamilyDossierError(ValueError):
    """Raised when a dossier cannot be treated as a Stage 9 source ledger."""


@dataclass(frozen=True)
class FamilyDossier:
    """One discovered, read-only Stage 9 family dossier."""

    family_id: str
    title: str
    path: Path
    body: str
    run_ids: tuple[str, ...]
    conclusion_count: int
    observation_count: int
    has_curated_interpretation: bool
    family_index: str = ""
    created_on: str = ""

    @property
    def table_row(self) -> dict[str, object]:
        return {
            "Index": self.family_index,
            "Family": self.family_id,
            "Created": self.created_on or "Not recorded",
            "Runs": len(self.run_ids),
            "Conclusions": self.conclusion_count,
            "Observations": self.observation_count,
            "Family interpretation": "Recorded" if self.has_curated_interpretation else "Not recorded",
        }


def _frontmatter(text: str, *, path: Path) -> tuple[dict[str, object], str]:
    lines = text.splitlines()
    if len(lines) < 3 or lines[0] != "---":
        raise FamilyDossierError(f"{path}: missing YAML frontmatter")
    try:
        closing = lines.index("---", 1)
    except ValueError as error:
        raise FamilyDossierError(f"{path}: unclosed YAML frontmatter") from error
    try:
        value = yaml.safe_load("\n".join(lines[1:closing]))
    except yaml.YAMLError as error:
        raise FamilyDossierError(f"{path}: invalid YAML frontmatter") from error
    if not isinstance(value, dict):
        raise FamilyDossierError(f"{path}: frontmatter must be a mapping")
    return value, "\n".join(lines[closing + 1 :]).lstrip("\n")


def _section(body: str, name: str) -> str:
    headings = list(H2_HEADING.finditer(body))
    for index, heading in enumerate(headings):
        if heading.group("name").strip() != name:
            continue
        end = headings[index + 1].start() if index + 1 < len(headings) else len(body)
        return body[heading.end() : end].strip()
    return ""


def _interpretation_is_recorded(body: str) -> bool:
    start = body.find(CURATED_START)
    end = body.find(CURATED_END)
    if start < 0 or end < start:
        return False
    content = body[start + len(CURATED_START) : end].strip()
    return bool(content) and not content.startswith(PLACEHOLDER_INTERPRETATION)


def read_family_dossier(path: Path | str) -> FamilyDossier:
    """Read one existing Stage 9 dossier without mutating its Markdown."""

    dossier_path = Path(path).expanduser().resolve()
    if not dossier_path.is_file():
        raise FamilyDossierError(f"Family dossier does not exist: {dossier_path}")
    metadata, body = _frontmatter(dossier_path.read_text(encoding="utf-8"), path=dossier_path)
    family_id = metadata.get("family_id")
    if metadata.get("type") != "experiment-family-synthesis" or not isinstance(family_id, str) or not family_id:
        raise FamilyDossierError(f"{dossier_path}: not a Stage 9 family synthesis dossier")
    title_match = re.search(r"^# (?P<title>.+?)\s+—\s+Family synthesis\s*$", body, re.MULTILINE)
    if title_match is None:
        raise FamilyDossierError(f"{dossier_path}: missing family synthesis title")
    progression = _section(body, "Run progression")
    conclusions = _section(body, "Source-linked conclusions")
    observations = _section(body, "Recorded observations")
    return FamilyDossier(
        family_id=family_id,
        title=title_match.group("title"),
        path=dossier_path,
        body=body,
        run_ids=tuple(match.group("run") for match in RUN_LINK.finditer(progression)),
        conclusion_count=len(ENTITY_HEADING.findall(conclusions)),
        observation_count=len(ENTITY_HEADING.findall(observations)),
        has_curated_interpretation=_interpretation_is_recorded(body),
    )


def discover_family_dossiers(
    directory: Path | str = FAMILY_DIRECTORY,
) -> tuple[FamilyDossier, ...]:
    """Discover valid Stage 9 dossiers in deterministic family order."""

    root = Path(directory).expanduser().resolve()
    if not root.is_dir():
        return ()
    dossiers = [
        read_family_dossier(path)
        for path in sorted(root.glob("*.md"), key=lambda item: item.name.casefold())
    ]
    family_ids = [dossier.family_id for dossier in dossiers]
    duplicates = sorted({family for family in family_ids if family_ids.count(family) > 1})
    if duplicates:
        raise FamilyDossierError("Duplicate family dossiers: " + ", ".join(duplicates))
    chronological = sorted(
        dossiers,
        key=lambda dossier: (
            next((match.group("date") for match in RUN_LINK.finditer(_section(dossier.body, "Run progression"))), "9999-99-99"),
            dossier.family_id.casefold(),
        ),
    )
    return tuple(
        replace(
            dossier,
            family_index=f"Fa{position:02d}",
            created_on=next(
                (match.group("date") for match in RUN_LINK.finditer(_section(dossier.body, "Run progression"))),
                "",
            ),
        )
        for position, dossier in enumerate(chronological, start=1)
    )


def select_family_dossier(
    dossiers: Iterable[FamilyDossier],
    family_id: str | None,
) -> FamilyDossier | None:
    """Select one dossier by its stable family ID."""

    return next((dossier for dossier in dossiers if dossier.family_id == family_id), None)
