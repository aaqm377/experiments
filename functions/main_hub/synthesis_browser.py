"""Read-only discovery for immutable Family Synthesis snapshots."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Iterable

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SYNTHESIS_DIRECTORY = PROJECT_ROOT / "docs" / "experiments" / "syntheses"
SYNTHESIS_TYPE = "family-synthesis-snapshot"


class FamilySynthesisSnapshotError(ValueError):
    """Raised when a snapshot cannot be used by Study Hub."""


@dataclass(frozen=True)
class FamilySynthesisSnapshot:
    """One immutable, generated cross-run family synthesis."""

    scope_id: str
    version: str
    family_ids: tuple[str, ...]
    run_ids: tuple[str, ...]
    generated_at: str
    path: Path
    body: str

    @property
    def key(self) -> str:
        return f"{self.scope_id}:{self.version}"

    @property
    def table_row(self) -> dict[str, object]:
        return {
            "Scope": self.scope_id,
            "Version": self.version,
            "Families": ", ".join(self.family_ids),
            "Runs": len(self.run_ids),
            "Generated": self.generated_at,
        }


def _frontmatter(text: str, *, path: Path) -> tuple[dict[str, object], str]:
    lines = text.splitlines()
    if len(lines) < 3 or lines[0] != "---":
        raise FamilySynthesisSnapshotError(f"{path}: missing YAML frontmatter")
    try:
        closing = lines.index("---", 1)
    except ValueError as error:
        raise FamilySynthesisSnapshotError(f"{path}: unclosed YAML frontmatter") from error
    try:
        metadata = yaml.safe_load("\n".join(lines[1:closing]))
    except yaml.YAMLError as error:
        raise FamilySynthesisSnapshotError(f"{path}: invalid YAML frontmatter") from error
    if not isinstance(metadata, dict):
        raise FamilySynthesisSnapshotError(f"{path}: frontmatter must be a mapping")
    return metadata, "\n".join(lines[closing + 1 :]).lstrip("\n")


def _string_tuple(metadata: dict[str, object], name: str, *, path: Path) -> tuple[str, ...]:
    value = metadata.get(name)
    if not isinstance(value, list) or not value or not all(
        isinstance(item, str) and item.strip() for item in value
    ):
        raise FamilySynthesisSnapshotError(f"{path}: {name} must be a non-empty string list")
    return tuple(value)


def read_family_synthesis_snapshot(path: Path | str) -> FamilySynthesisSnapshot:
    """Read a versioned snapshot without generating or modifying it."""

    snapshot_path = Path(path).expanduser().resolve()
    if not snapshot_path.is_file():
        raise FamilySynthesisSnapshotError(f"Family synthesis does not exist: {snapshot_path}")
    metadata, body = _frontmatter(snapshot_path.read_text(encoding="utf-8"), path=snapshot_path)
    scope_id = metadata.get("scope_id")
    version = metadata.get("version")
    generated_at = metadata.get("generated_at")
    if metadata.get("type") != SYNTHESIS_TYPE:
        raise FamilySynthesisSnapshotError(f"{snapshot_path}: not a Family Synthesis snapshot")
    if not all(isinstance(value, str) and value.strip() for value in (scope_id, version)):
        raise FamilySynthesisSnapshotError(
            f"{snapshot_path}: scope_id and version are required"
        )
    if isinstance(generated_at, (date, datetime)):
        generated_at = generated_at.isoformat()
    if not isinstance(generated_at, str) or not generated_at.strip():
        raise FamilySynthesisSnapshotError(f"{snapshot_path}: generated_at is required")
    return FamilySynthesisSnapshot(
        scope_id=scope_id,
        version=version,
        family_ids=_string_tuple(metadata, "family_ids", path=snapshot_path),
        run_ids=_string_tuple(metadata, "included_run_ids", path=snapshot_path),
        generated_at=generated_at,
        path=snapshot_path,
        body=body,
    )


def discover_family_synthesis_snapshots(
    directory: Path | str = SYNTHESIS_DIRECTORY,
) -> tuple[FamilySynthesisSnapshot, ...]:
    """Discover valid snapshots ordered newest-first within each scope."""

    root = Path(directory).expanduser().resolve()
    if not root.is_dir():
        return ()
    snapshots = [read_family_synthesis_snapshot(path) for path in root.rglob("*.md")]
    keys = [snapshot.key for snapshot in snapshots]
    duplicates = sorted({key for key in keys if keys.count(key) > 1})
    if duplicates:
        raise FamilySynthesisSnapshotError("Duplicate synthesis snapshots: " + ", ".join(duplicates))
    return tuple(sorted(snapshots, key=lambda item: (item.scope_id.casefold(), item.version), reverse=True))


def select_family_synthesis_snapshot(
    snapshots: Iterable[FamilySynthesisSnapshot], key: str | None
) -> FamilySynthesisSnapshot | None:
    """Select a snapshot by its scope/version key."""

    return next((snapshot for snapshot in snapshots if snapshot.key == key), None)
