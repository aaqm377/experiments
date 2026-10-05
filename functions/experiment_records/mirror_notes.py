"""Generate companion-run mirrors from canonical experiment notes.

Mirrors are derived views: scientific content and curated evidence remain owned
by the canonical note, while each mirror links its own run-local plate workbook.
The command defaults to a dry run and refuses existing mirror targets.
"""

from __future__ import annotations

import argparse
import copy
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import yaml

from .migrate_obsidian import MigrationError, _portable_link
from .validation import _sha256, _split_frontmatter, validate_experiment_note


MIGRATION_STATUS = re.compile(r"^- Migration status:.*$", re.MULTILINE)
H2_HEADING = re.compile(r"^## (.+)$", re.MULTILINE)


@dataclass(frozen=True)
class MirrorPlan:
    """One generated mirror and the canonical text it is derived from."""

    canonical_note: Path
    target_note: Path
    canonical_run: str
    local_run: str
    experiment_id: str
    note_text: str


@dataclass(frozen=True)
class MirrorBatch:
    """A completely preflighted set of canonical updates and mirrors."""

    mirrors: tuple[MirrorPlan, ...]
    canonical_updates: tuple[tuple[Path, str], ...]


def _relative_path(source: Path, base: Path) -> str:
    return Path(os.path.relpath(source, base)).as_posix()


def _frontmatter(path: Path) -> tuple[dict[str, Any], str]:
    metadata, body, issues = _split_frontmatter(
        path.read_text(encoding="utf-8"),
        location=str(path),
    )
    if issues:
        raise MigrationError("; ".join(str(issue) for issue in issues))
    return metadata, body


def _render(metadata: dict[str, Any], body: str) -> str:
    return (
        "---\n"
        + yaml.safe_dump(metadata, sort_keys=False, allow_unicode=True)
        + "---\n\n"
        + body.rstrip()
        + "\n"
    )


def _section(body: str, name: str) -> str | None:
    matches = list(H2_HEADING.finditer(body))
    for index, match in enumerate(matches):
        if match.group(1).strip() != name:
            continue
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        return body[match.end() : end].strip()
    return None


def _replace_section(body: str, name: str, content: str) -> str:
    matches = list(H2_HEADING.finditer(body))
    for index, match in enumerate(matches):
        if match.group(1).strip() != name:
            continue
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        return body[: match.end()] + "\n\n" + content.strip() + "\n\n" + body[end:].lstrip()
    raise MigrationError(f"Cannot preserve missing mirror section '## {name}'")


def _rebase_source_documents(
    metadata: dict[str, Any],
    *,
    canonical_directory: Path,
    target_directory: Path,
    body: str,
) -> tuple[list[dict[str, Any]] | None, str]:
    documents = metadata.get("source_documents")
    if documents is None:
        return None, body
    if not isinstance(documents, list):
        raise MigrationError("Canonical source_documents must be a list")

    rebased: list[dict[str, Any]] = []
    updated_body = body
    for document in documents:
        if not isinstance(document, dict) or not isinstance(document.get("path"), str):
            raise MigrationError("Canonical source_documents entries must contain paths")
        source_path = (canonical_directory / document["path"]).resolve()
        if not source_path.is_file():
            raise MigrationError(f"Canonical source document does not exist: {source_path}")
        new_document = copy.deepcopy(document)
        new_document["path"] = _relative_path(source_path, target_directory)
        updated_body = updated_body.replace(document["path"], new_document["path"])
        rebased.append(new_document)
    return rebased, updated_body


def _rebase_evidence_embeds(
    metadata: dict[str, Any],
    *,
    canonical_directory: Path,
    target_directory: Path,
    body: str,
) -> tuple[str, str]:
    manifest_value = metadata.get("evidence_manifest")
    if not isinstance(manifest_value, str):
        raise MigrationError("Canonical evidence_manifest must be a relative path")
    manifest_path = (canonical_directory / manifest_value).resolve()
    if not manifest_path.is_file():
        raise MigrationError(f"Canonical evidence manifest does not exist: {manifest_path}")
    manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or not isinstance(manifest.get("figures"), list):
        raise MigrationError(f"Canonical evidence manifest is invalid: {manifest_path}")

    updated_body = body
    for figure in manifest["figures"]:
        if not isinstance(figure, dict) or not isinstance(figure.get("snapshot"), str):
            continue
        snapshot = (manifest_path.parent / figure["snapshot"]).resolve()
        old_path = _relative_path(snapshot, canonical_directory)
        new_path = _relative_path(snapshot, target_directory)
        updated_body = updated_body.replace(old_path, new_path)
    return _relative_path(manifest_path, target_directory), updated_body


def _mirror_body(
    body: str,
    *,
    canonical_note: Path,
    target_directory: Path,
    local_run: str,
) -> str:
    canonical_link = _relative_path(canonical_note, target_directory)
    title_match = re.search(r"^# .+$", body, flags=re.MULTILINE)
    if title_match is None:
        raise MigrationError(f"{canonical_note}: canonical note has no level-one heading")
    banner = "\n".join(
        [
            "> [!info] Generated companion-run mirror",
            (
                "> This file is derived from "
                f"{_portable_link('the canonical experiment note', canonical_link)}. "
                "Edit the canonical note; regenerate this mirror after changes."
            ),
            f"> Local run: `{local_run}`",
        ]
    )
    updated = (
        body[: title_match.end()]
        + "\n\n"
        + banner
        + body[title_match.end() :]
    )
    status = (
        f"- Migration status: generated Stage 3 mirror for `{local_run}`; "
        "scientific content and curated evidence are maintained by the canonical note."
    )
    updated, substitutions = MIGRATION_STATUS.subn(status, updated, count=1)
    if substitutions == 0:
        updated = updated.replace(
            "## Provenance\n",
            f"## Provenance\n\n{status}\n",
            1,
        )
    return updated


def plan_mirror(
    canonical_note: Path | str,
    local_run: str,
    *,
    experiment_root: Path | str,
) -> MirrorPlan:
    """Render one mirror plan without changing either run directory."""

    canonical_path = Path(canonical_note).resolve()
    run_root = Path(experiment_root).resolve()
    issues = validate_experiment_note(canonical_path)
    if issues:
        raise MigrationError(
            f"{canonical_path}: canonical validation failed: "
            + "; ".join(str(issue) for issue in issues)
        )
    metadata, body = _frontmatter(canonical_path)
    canonical_run = metadata.get("canonical_run")
    run_ids = metadata.get("run_ids")
    if metadata.get("note_role") != "canonical":
        raise MigrationError(f"{canonical_path}: source note is not canonical")
    if not isinstance(canonical_run, str) or canonical_path.parent.name != canonical_run:
        raise MigrationError(f"{canonical_path}: canonical_run does not match its folder")
    if not isinstance(run_ids, list) or local_run not in run_ids:
        raise MigrationError(
            f"{canonical_path}: mirror run {local_run!r} is not registered in run_ids"
        )
    if local_run == canonical_run:
        raise MigrationError(f"{canonical_path}: cannot mirror into the canonical run")

    target_directory = run_root / local_run
    if not target_directory.is_dir():
        raise MigrationError(f"Mirror run directory does not exist: {target_directory}")
    plate_setup = target_directory / "plate_setup.xlsx"
    if not plate_setup.is_file():
        raise MigrationError(f"Mirror plate setup does not exist: {plate_setup}")
    target_note = target_directory / f"{local_run}.md"
    preserved_plate_setup: dict[str, Any] | None = None
    preserved_plate_section: str | None = None
    if target_note.is_file():
        existing_metadata, existing_body = _frontmatter(target_note)
        if (
            existing_metadata.get("note_role") != "mirror"
            or existing_metadata.get("local_run") != local_run
            or existing_metadata.get("canonical_run") != canonical_run
            or existing_metadata.get("experiment_id") != metadata.get("experiment_id")
        ):
            raise MigrationError(
                f"{target_note}: existing file is not the registered mirror"
            )
        existing_issues = validate_experiment_note(target_note)
        expected_derived_drift = {
            "mirror-metadata",
            "missing-evidence-embed",
            "unregistered-svg-embed",
        }
        blocking_issues = [
            issue
            for issue in existing_issues
            if issue.code not in expected_derived_drift
        ]
        if blocking_issues:
            raise MigrationError(
                f"{target_note}: existing mirror cannot be safely regenerated: "
                + "; ".join(str(issue) for issue in blocking_issues)
            )
        existing_plate_setup = existing_metadata.get("plate_setup")
        existing_plate_section = _section(existing_body, "Plate setup")
        if isinstance(existing_plate_setup, dict) and existing_plate_section:
            preserved_plate_setup = copy.deepcopy(existing_plate_setup)
            preserved_plate_section = existing_plate_section

    mirror_metadata = copy.deepcopy(metadata)
    mirror_metadata["note_role"] = "mirror"
    mirror_metadata["local_run"] = local_run
    mirror_metadata["canonical_note"] = _relative_path(
        canonical_path,
        target_directory,
    )
    mirror_metadata["plate_setup"] = {
        "source": "plate_setup.xlsx",
        "source_sha256": _sha256(plate_setup),
    }
    if preserved_plate_setup is not None:
        mirror_metadata["plate_setup"] = preserved_plate_setup
    documents, rebased_body = _rebase_source_documents(
        mirror_metadata,
        canonical_directory=canonical_path.parent,
        target_directory=target_directory,
        body=body,
    )
    if documents is not None:
        mirror_metadata["source_documents"] = documents
    evidence_manifest, rebased_body = _rebase_evidence_embeds(
        mirror_metadata,
        canonical_directory=canonical_path.parent,
        target_directory=target_directory,
        body=rebased_body,
    )
    mirror_metadata["evidence_manifest"] = evidence_manifest
    legacy_map_value = mirror_metadata.get("legacy_evidence_map")
    if isinstance(legacy_map_value, str):
        legacy_map_path = (canonical_path.parent / legacy_map_value).resolve()
        if not legacy_map_path.is_file():
            raise MigrationError(
                f"Canonical legacy evidence map does not exist: {legacy_map_path}"
            )
        mirror_metadata["legacy_evidence_map"] = _relative_path(
            legacy_map_path,
            target_directory,
        )
    rebased_body = _mirror_body(
        rebased_body,
        canonical_note=canonical_path,
        target_directory=target_directory,
        local_run=local_run,
    )
    if preserved_plate_section is not None:
        rebased_body = _replace_section(
            rebased_body,
            "Plate setup",
            preserved_plate_section,
        )
    experiment_id = metadata.get("experiment_id")
    if not isinstance(experiment_id, str):
        raise MigrationError(f"{canonical_path}: missing experiment_id")
    return MirrorPlan(
        canonical_note=canonical_path,
        target_note=target_note,
        canonical_run=canonical_run,
        local_run=local_run,
        experiment_id=experiment_id,
        note_text=_render(mirror_metadata, rebased_body),
    )


def discover_canonical_notes(experiment_root: Path | str) -> tuple[Path, ...]:
    """Find version 1 canonical notes with at least one companion run."""

    from .run_identity import is_run_alias

    run_root = Path(experiment_root).resolve()
    canonical_notes: list[Path] = []
    for path in sorted(run_root.glob("*/*.md")):
        if path.is_symlink() or is_run_alias(path.parent) or path.stem != path.parent.name:
            continue
        metadata, _ = _frontmatter(path)
        if (
            metadata.get("schema_version") == 1
            and metadata.get("type") == "experiment"
            and metadata.get("note_role") == "canonical"
            and isinstance(metadata.get("run_ids"), list)
            and len(metadata["run_ids"]) > 1
        ):
            canonical_notes.append(path)
    return tuple(canonical_notes)


def _updated_canonical_text(
    canonical_note: Path,
    *,
    mirror_count: int,
) -> str:
    metadata, body = _frontmatter(canonical_note)
    status = (
        f"- Migration status: canonical Stage 3 record; {mirror_count} generated "
        "companion-run mirror"
        + ("" if mirror_count == 1 else "s")
        + " point back to this note. The source note remains unchanged and SVG "
        "evidence is not yet selected."
    )
    updated_body, substitutions = MIGRATION_STATUS.subn(status, body, count=1)
    if substitutions == 0:
        updated_body = body.replace(
            "## Provenance\n",
            f"## Provenance\n\n{status}\n",
            1,
        )
    return _render(metadata, updated_body)


def plan_mirrors(
    canonical_notes: Iterable[Path | str],
    *,
    experiment_root: Path | str,
) -> MirrorBatch:
    """Preflight every canonical group before any mirror is written."""

    mirrors: list[MirrorPlan] = []
    canonical_updates: list[tuple[Path, str]] = []
    for value in canonical_notes:
        canonical_note = Path(value).resolve()
        metadata, _ = _frontmatter(canonical_note)
        canonical_run = metadata.get("canonical_run")
        run_ids = metadata.get("run_ids")
        if not isinstance(canonical_run, str) or not isinstance(run_ids, list):
            raise MigrationError(f"{canonical_note}: invalid canonical relationships")
        companion_runs = [run_id for run_id in run_ids if run_id != canonical_run]
        if not companion_runs:
            continue
        group = [
            plan_mirror(
                canonical_note,
                run_id,
                experiment_root=experiment_root,
            )
            for run_id in companion_runs
        ]
        mirrors.extend(group)
        canonical_updates.append(
            (
                canonical_note,
                _updated_canonical_text(
                    canonical_note,
                    mirror_count=len(group),
                ),
            )
        )
    if not mirrors:
        raise MigrationError("No companion-run mirrors were found to generate")

    targets = [plan.target_note for plan in mirrors]
    duplicates = sorted(
        {str(target) for target in targets if targets.count(target) > 1}
    )
    if duplicates:
        raise MigrationError(
            "Duplicate mirror targets in plan: " + ", ".join(duplicates)
        )
    return MirrorBatch(
        mirrors=tuple(mirrors),
        canonical_updates=tuple(canonical_updates),
    )


def write_mirrors(
    batch: MirrorBatch,
    *,
    force: bool = False,
) -> tuple[Path, ...]:
    """Write a preflighted batch, refusing all mirror overwrites by default."""

    existing = sorted(
        plan.target_note for plan in batch.mirrors if plan.target_note.exists()
    )
    if existing and not force:
        raise MigrationError(
            "Refusing to overwrite existing mirror targets: "
            + ", ".join(str(path) for path in existing)
        )

    written: list[Path] = []
    for canonical_note, text in batch.canonical_updates:
        canonical_note.write_text(text, encoding="utf-8")
        written.append(canonical_note)
    for plan in batch.mirrors:
        plan.target_note.write_text(plan.note_text, encoding="utf-8")
        written.append(plan.target_note)
    return tuple(written)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate companion-run mirrors from canonical experiment notes."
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
        help="Update canonical statuses and write mirrors. The default is a dry run.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Replace existing mirrors (only valid with --write).",
    )
    args = parser.parse_args()
    if args.force and not args.write:
        parser.error("--force requires --write")

    try:
        batch = plan_mirrors(
            discover_canonical_notes(args.experiment_root),
            experiment_root=args.experiment_root,
        )
        if args.write:
            write_mirrors(batch, force=args.force)
    except MigrationError as error:
        parser.error(str(error))

    action = "WROTE" if args.write else "DRY RUN"
    for plan in batch.mirrors:
        print(
            f"{action}: {plan.canonical_run} -> {plan.local_run} "
            f"({plan.experiment_id})"
        )
    print(
        f"{action}: {len(batch.mirrors)} mirror(s) from "
        f"{len(batch.canonical_updates)} canonical record(s)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
