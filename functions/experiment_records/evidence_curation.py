"""Curate accepted mapping reviews into immutable SVG evidence snapshots.

Stage 7 consumes the human decisions in ``evidence/mapping-review.md``. It
copies only accepted SVGs, records their provenance in ``manifest.yaml``, and
adds a generated evidence gallery to the canonical experiment note. Pending or
rejected mappings are never curated.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable
from xml.etree import ElementTree

import yaml

from .legacy_evidence import discover_canonical_notes
from .migrate_obsidian import MigrationError
from .validation import _split_frontmatter


CURATED_START_MARKER = "<!-- generated:curated-evidence:start -->"
CURATED_END_MARKER = "<!-- generated:curated-evidence:end -->"
DECISION_BLOCK = re.compile(
    r"<!-- mapping-review:(L[0-9]{2,}):start -->\n(.*?)\n"
    r"<!-- mapping-review:\1:end -->",
    re.DOTALL,
)
DECISION_VALUE = re.compile(r"^- \*\*Decision:\*\* `([^`]+)`$", re.MULTILINE)
ACCEPTED_VALUE = re.compile(
    r"^- \*\*Accepted candidate:\*\* (.+)$",
    re.MULTILINE,
)
CAPTION_VALUE = re.compile(
    r"^- \*\*Accepted caption:\*\* (.+)$",
    re.MULTILINE,
)
RUN_VALUE = re.compile(r"^- \*\*Run:\*\* `([^`]+)`$", re.MULTILINE)


@dataclass(frozen=True)
class CuratedFigure:
    """One reviewed source SVG and its immutable snapshot."""

    entry_id: str
    figure_id: str
    caption: str
    source_run: str
    source_path: Path
    source_sha256: str
    snapshot_path: Path
    supports: tuple[str, ...] = ()
    selected_by: str = "mapping-review"


@dataclass(frozen=True)
class EvidenceCurationPlan:
    """One canonical record's complete Stage 7 write plan."""

    canonical_note: Path
    manifest_path: Path
    manifest_text: str
    note_text: str
    figures: tuple[CuratedFigure, ...]
    unresolved_entries: tuple[str, ...]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_yaml_mapping(path: Path) -> dict[str, Any]:
    try:
        value = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as error:
        raise MigrationError(f"Could not read {path}: {error}") from error
    if not isinstance(value, dict):
        raise MigrationError(f"{path}: expected one YAML mapping")
    return value


def _review_value(value: str) -> str:
    normalized = value.strip()
    if normalized.startswith("`") and normalized.endswith("`"):
        normalized = normalized[1:-1]
    if normalized.startswith("<") and normalized.endswith(">"):
        normalized = normalized[1:-1]
    return normalized


def _review_decisions(
    path: Path,
) -> dict[str, tuple[str, str, str | None, str | None]]:
    if not path.is_file():
        raise MigrationError(f"Mapping review does not exist: {path}")
    decisions: dict[str, tuple[str, str, str | None, str | None]] = {}
    for match in DECISION_BLOCK.finditer(path.read_text(encoding="utf-8")):
        entry_id, block = match.groups()
        decision_match = DECISION_VALUE.search(block)
        accepted_match = ACCEPTED_VALUE.search(block)
        caption_match = CAPTION_VALUE.search(block)
        run_match = RUN_VALUE.search(block)
        if decision_match is None or accepted_match is None:
            raise MigrationError(f"{path}: malformed decision block {entry_id}")
        accepted = _review_value(accepted_match.group(1))
        accepted_caption = (
            _review_value(caption_match.group(1)) if caption_match else None
        )
        if accepted_caption == "—":
            accepted_caption = None
        decisions[entry_id] = (
            decision_match.group(1),
            accepted,
            run_match.group(1) if run_match else None,
            accepted_caption,
        )
    return decisions


def _portable_path(source: Path, base: Path) -> str:
    return Path(os.path.relpath(source, base)).as_posix()


def _caption(entry: dict[str, Any]) -> str:
    query = entry.get("query")
    if isinstance(query, str) and query.strip():
        return query.strip()
    legacy = entry.get("legacy_png")
    if isinstance(legacy, str) and legacy.strip():
        return Path(legacy).stem
    return str(entry.get("id") or "Reviewed evidence")


def _validated_caption(
    entry: dict[str, Any],
    override: str | None,
    *,
    review_path: Path,
    entry_id: str,
) -> str:
    caption = (override or _caption(entry)).strip()
    delimiter_pairs = (("(", ")"), ("[", "]"), ("{", "}"))
    if not caption or any(
        caption.count(opening) != caption.count(closing)
        for opening, closing in delimiter_pairs
    ):
        raise MigrationError(
            f"{review_path}: {entry_id} caption appears truncated; "
            "set a complete Accepted caption in its reviewer decision"
        )
    return caption


def _gallery(figures: Iterable[CuratedFigure], *, note_directory: Path) -> str:
    blocks = [CURATED_START_MARKER]
    for figure in figures:
        relative = _portable_path(figure.snapshot_path, note_directory)
        destination = f"<{relative}>" if any(c.isspace() for c in relative) else relative
        blocks.extend(
            [
                "",
                f"### {figure.figure_id} — {figure.caption}",
                "",
                f"![{figure.caption}]({destination})",
            ]
        )
    blocks.extend(["", CURATED_END_MARKER])
    return "\n".join(blocks)


def _updated_note(
    path: Path,
    figures: tuple[CuratedFigure, ...],
) -> str:
    original = path.read_text(encoding="utf-8")
    if not figures:
        return original
    _, _, issues = _split_frontmatter(original, location=str(path))
    if issues:
        raise MigrationError("; ".join(str(issue) for issue in issues))
    gallery = _gallery(figures, note_directory=path.parent)
    if CURATED_START_MARKER in original or CURATED_END_MARKER in original:
        if original.count(CURATED_START_MARKER) != 1 or original.count(
            CURATED_END_MARKER
        ) != 1:
            raise MigrationError(f"{path}: invalid curated-evidence markers")
        start = original.index(CURATED_START_MARKER)
        end = original.index(CURATED_END_MARKER) + len(CURATED_END_MARKER)
        return original[:start] + gallery + original[end:]
    conclusion = "\n## Conclusions\n"
    if conclusion not in original:
        raise MigrationError(f"{path}: missing Conclusions section")
    return original.replace(
        conclusion,
        "\n\n### Curated evidence\n\n" + gallery + conclusion,
        1,
    )


def _manifest(
    *,
    experiment_id: str,
    figures: tuple[CuratedFigure, ...],
    manifest_directory: Path,
) -> str:
    value = {
        "schema_version": 1,
        "experiment_id": experiment_id,
        "figures": [
            {
                "id": figure.figure_id,
                "caption": figure.caption,
                "snapshot": figure.snapshot_path.name,
                "sha256": figure.source_sha256,
                "source": {
                    "run_id": figure.source_run,
                    "path": _portable_path(
                        figure.source_path,
                        manifest_directory,
                    ),
                    "sha256": figure.source_sha256,
                    "plot_id": figure.source_path.stem,
                },
                "supports": list(figure.supports),
                "selected_by": figure.selected_by,
            }
            for figure in figures
        ],
    }
    return yaml.safe_dump(value, sort_keys=False, allow_unicode=True)


def _supplemental_figures(
    manifest_path: Path,
    *,
    experiment_root: Path,
    run_ids: list[str],
    reserved_ids: set[str],
) -> tuple[CuratedFigure, ...]:
    """Preserve validated evidence selected outside legacy mapping review."""

    if not manifest_path.is_file():
        return ()
    current = _load_yaml_mapping(manifest_path)
    entries = current.get("figures")
    if not isinstance(entries, list):
        raise MigrationError(f"{manifest_path}: figures must be a list")
    preserved: list[CuratedFigure] = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise MigrationError(f"{manifest_path}: every figure must be a mapping")
        selected_by = entry.get("selected_by")
        if selected_by == "mapping-review":
            continue
        if not isinstance(selected_by, str) or not selected_by.strip():
            raise MigrationError(
                f"{manifest_path}: supplemental evidence requires selected_by"
            )
        figure_id = entry.get("id")
        caption = entry.get("caption")
        snapshot_value = entry.get("snapshot")
        expected_hash = entry.get("sha256")
        source = entry.get("source")
        supports = entry.get("supports")
        if (
            not isinstance(figure_id, str)
            or not isinstance(caption, str)
            or not isinstance(snapshot_value, str)
            or not isinstance(expected_hash, str)
            or not isinstance(source, dict)
            or not isinstance(supports, list)
            or not all(isinstance(value, str) for value in supports)
        ):
            raise MigrationError(
                f"{manifest_path}: malformed supplemental figure {figure_id!r}"
            )
        if figure_id in reserved_ids:
            raise MigrationError(
                f"{manifest_path}: supplemental figure duplicates {figure_id}"
            )
        source_run = source.get("run_id")
        source_value = source.get("path")
        source_hash = source.get("sha256")
        if (
            not isinstance(source_run, str)
            or source_run not in run_ids
            or not isinstance(source_value, str)
            or source_hash != expected_hash
        ):
            raise MigrationError(
                f"{manifest_path}: invalid supplemental source for {figure_id}"
            )
        source_path = (manifest_path.parent / source_value).resolve()
        run_directory = (experiment_root / source_run).resolve()
        try:
            source_path.relative_to(run_directory)
        except ValueError as error:
            raise MigrationError(
                f"{manifest_path}: {figure_id} source is outside {source_run}"
            ) from error
        snapshot_path = (manifest_path.parent / snapshot_value).resolve()
        try:
            snapshot_path.relative_to(manifest_path.parent)
        except ValueError as error:
            raise MigrationError(
                f"{manifest_path}: {figure_id} snapshot is outside evidence/"
            ) from error
        for path, label in (
            (source_path, "source"),
            (snapshot_path, "snapshot"),
        ):
            if not path.is_file() or path.suffix.lower() != ".svg":
                raise MigrationError(
                    f"{manifest_path}: {figure_id} {label} SVG does not exist: {path}"
                )
            if _sha256(path) != expected_hash:
                raise MigrationError(
                    f"{manifest_path}: {figure_id} {label} hash does not match"
                )
            try:
                ElementTree.parse(path)
            except ElementTree.ParseError as error:
                raise MigrationError(
                    f"{manifest_path}: {figure_id} {label} is invalid SVG: {error}"
                ) from error
        preserved.append(
            CuratedFigure(
                entry_id=f"supplemental:{figure_id}",
                figure_id=figure_id,
                caption=caption,
                source_run=source_run,
                source_path=source_path,
                source_sha256=expected_hash,
                snapshot_path=snapshot_path,
                supports=tuple(supports),
                selected_by=selected_by,
            )
        )
        reserved_ids.add(figure_id)
    return tuple(preserved)


def plan_evidence_curation(
    canonical_note: Path | str,
    *,
    experiment_root: Path | str,
) -> EvidenceCurationPlan:
    """Preflight one canonical note and render its Stage 7 artifacts."""

    note = Path(canonical_note).resolve()
    root = Path(experiment_root).resolve()
    metadata, _, issues = _split_frontmatter(
        note.read_text(encoding="utf-8"),
        location=str(note),
    )
    if issues:
        raise MigrationError("; ".join(str(issue) for issue in issues))
    if metadata.get("note_role") != "canonical":
        raise MigrationError(f"{note}: Stage 7 accepts canonical notes only")
    experiment_id = metadata.get("experiment_id")
    run_ids = metadata.get("run_ids")
    map_value = metadata.get("legacy_evidence_map")
    manifest_value = metadata.get("evidence_manifest")
    if not isinstance(experiment_id, str):
        raise MigrationError(f"{note}: missing experiment_id")
    if not isinstance(run_ids, list) or not all(
        isinstance(run_id, str) for run_id in run_ids
    ):
        raise MigrationError(f"{note}: invalid run_ids")
    if not isinstance(map_value, str) or not isinstance(manifest_value, str):
        raise MigrationError(f"{note}: missing evidence paths")

    map_path = (note.parent / map_value).resolve()
    manifest_path = (note.parent / manifest_value).resolve()
    review_path = note.parent / "evidence" / "mapping-review.md"
    mapping = _load_yaml_mapping(map_path)
    if not isinstance(mapping.get("entries"), list):
        raise MigrationError(f"{map_path}: expected an entries list")
    decisions = _review_decisions(review_path)
    entries = mapping["entries"]
    entry_ids = {
        str(entry.get("id"))
        for entry in entries
        if isinstance(entry, dict)
    }
    if set(decisions) != entry_ids:
        raise MigrationError(
            f"{review_path}: decision IDs do not exactly match the candidate map"
        )

    figures: list[CuratedFigure] = []
    unresolved: list[str] = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise MigrationError(f"{map_path}: every entry must be a mapping")
        entry_id = str(entry.get("id"))
        decision, accepted_value, run_override, caption_override = decisions[entry_id]
        if decision in {"pending", "rejected"}:
            unresolved.append(entry_id)
            continue
        if decision != "accepted":
            raise MigrationError(
                f"{review_path}: unsupported decision '{decision}' for {entry_id}"
            )
        if accepted_value == "—":
            raise MigrationError(
                f"{review_path}: accepted decision {entry_id} has no SVG"
            )
        source_run = run_override or entry.get("target_run")
        if not isinstance(source_run, str) or source_run not in run_ids:
            raise MigrationError(
                f"{review_path}: {entry_id} source run is not registered"
            )
        source_path = (review_path.parent / accepted_value).resolve()
        run_directory = (root / source_run).resolve()
        try:
            source_path.relative_to(run_directory)
        except ValueError as error:
            raise MigrationError(
                f"{review_path}: {entry_id} source is outside {source_run}"
            ) from error
        if not source_path.is_file() or source_path.suffix.lower() != ".svg":
            raise MigrationError(
                f"{review_path}: {entry_id} source SVG does not exist: {source_path}"
            )
        try:
            ElementTree.parse(source_path)
        except ElementTree.ParseError as error:
            raise MigrationError(
                f"{review_path}: {entry_id} source is invalid SVG: {error}"
            ) from error
        figure_id = f"F{int(entry_id[1:]):02d}"
        figures.append(
            CuratedFigure(
                entry_id=entry_id,
                figure_id=figure_id,
                caption=_validated_caption(
                    entry,
                    caption_override,
                    review_path=review_path,
                    entry_id=entry_id,
                ),
                source_run=source_run,
                source_path=source_path,
                source_sha256=_sha256(source_path),
                snapshot_path=manifest_path.parent / f"{figure_id}.svg",
            )
        )

    figure_batch = tuple(figures) + _supplemental_figures(
        manifest_path,
        experiment_root=root,
        run_ids=run_ids,
        reserved_ids={figure.figure_id for figure in figures},
    )
    return EvidenceCurationPlan(
        canonical_note=note,
        manifest_path=manifest_path,
        manifest_text=_manifest(
            experiment_id=experiment_id,
            figures=figure_batch,
            manifest_directory=manifest_path.parent,
        ),
        note_text=_updated_note(note, figure_batch),
        figures=figure_batch,
        unresolved_entries=tuple(unresolved),
    )


def plan_evidence_curations(
    canonical_notes: Iterable[Path | str],
    *,
    experiment_root: Path | str,
) -> tuple[EvidenceCurationPlan, ...]:
    """Preflight a complete deterministic Stage 7 batch."""

    return tuple(
        plan_evidence_curation(note, experiment_root=experiment_root)
        for note in canonical_notes
    )


def write_evidence_curations(
    plans: Iterable[EvidenceCurationPlan],
    *,
    force: bool = False,
) -> tuple[Path, ...]:
    """Write a preflighted batch without overwriting immutable snapshots."""

    batch = tuple(plans)
    conflicts: list[Path] = []
    for plan in batch:
        if plan.manifest_path.is_file():
            current = _load_yaml_mapping(plan.manifest_path)
            if current.get("figures") and not force:
                conflicts.append(plan.manifest_path)
        for figure in plan.figures:
            if (
                figure.snapshot_path.is_file()
                and _sha256(figure.snapshot_path) != figure.source_sha256
            ):
                raise MigrationError(
                    "Refusing to replace immutable evidence snapshot: "
                    f"{figure.snapshot_path}"
                )
    if conflicts:
        raise MigrationError(
            "Refusing to replace populated evidence manifests: "
            + ", ".join(str(path) for path in conflicts)
        )

    written: list[Path] = []
    for plan in batch:
        if not plan.figures:
            continue
        plan.manifest_path.parent.mkdir(parents=True, exist_ok=True)
        for figure in plan.figures:
            if not figure.snapshot_path.exists():
                shutil.copyfile(figure.source_path, figure.snapshot_path)
                written.append(figure.snapshot_path)
        plan.manifest_path.write_text(plan.manifest_text, encoding="utf-8")
        plan.canonical_note.write_text(plan.note_text, encoding="utf-8")
        written.extend((plan.manifest_path, plan.canonical_note))
    return tuple(written)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Curate accepted mapping reviews into immutable SVG evidence.",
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
        help="Write snapshots, manifests, and canonical galleries.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Regenerate populated manifests; immutable snapshots still cannot change.",
    )
    parser.add_argument(
        "--require-complete",
        action="store_true",
        help="Fail if any mapping decision remains pending or rejected.",
    )
    args = parser.parse_args()
    if args.force and not args.write:
        parser.error("--force requires --write")

    try:
        plans = plan_evidence_curations(
            discover_canonical_notes(args.experiment_root),
            experiment_root=args.experiment_root,
        )
        unresolved = sum(len(plan.unresolved_entries) for plan in plans)
        if args.require_complete and unresolved:
            raise MigrationError(
                f"{unresolved} mapping decision(s) remain unresolved"
            )
        if args.write:
            write_evidence_curations(plans, force=args.force)
    except MigrationError as error:
        parser.error(str(error))

    action = "WROTE" if args.write else "DRY RUN"
    figure_count = sum(len(plan.figures) for plan in plans)
    unresolved_count = sum(len(plan.unresolved_entries) for plan in plans)
    print(
        f"{action}: {figure_count} accepted figure(s) across "
        f"{sum(bool(plan.figures) for plan in plans)} canonical record(s); "
        f"{unresolved_count} unresolved decision(s)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
