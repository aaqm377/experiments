"""Preflight and transactional saved-run rename; no Marimo dependencies.

Current identity/reference metadata is mutable. Scientific binaries, raw-file
names, immutable fit/plot/evidence snapshots, and historical logs/backups are
not rewritten. Managed forwarding links keep historical references usable.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from contextlib import ExitStack, contextmanager
import fcntl
import hashlib
import json
import os
import re
import tempfile
import uuid

from functions.experiment_records.research_records import _run_identity
from functions.experiment_records.validation import _split_frontmatter, validate_experiment_note
from functions.experiment_records.plate_layouts import _render_note
from functions.experiment_records.run_identity import RENAME_HISTORY, identity_history, is_run_alias
from .controller import EXPERIMENT_ROOT, PROJECT_ROOT


@dataclass(frozen=True)
class MetadataChange:
    path: Path
    before: bytes
    after: bytes


@dataclass(frozen=True)
class RunRenamePlan:
    source: Path
    destination: Path
    changes: tuple[MetadataChange, ...]
    fingerprint: str
    history: dict
    dossier_sources: tuple[tuple[Path, bytes | None], ...]
    families: tuple[str, ...]


@dataclass(frozen=True)
class RunRenameResult:
    run_path: Path
    previous_name: str
    backup_path: Path
    changed_files: int


def _digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _tree_fingerprint(root: Path) -> str:
    records = []
    for path in sorted(root.rglob("*")):
        stat = path.lstat()
        if path.name.endswith(".lock"):
            continue
        if path.is_dir() and not path.is_symlink():
            records.append((str(path.relative_to(root)), "directory"))
            continue
        records.append((str(path.relative_to(root)), stat.st_size, stat.st_mtime_ns))
    return _digest(json.dumps(records).encode())


def _check_idle(source: Path, job_root: Path) -> None:
    if any(source.glob(".main_hub_*.lock")):
        raise ValueError("A run action is active; finish it before renaming.")
    for path in job_root.glob("*.json"):
        value = json.loads(path.read_text())
        if value.get("status") in {"queued", "starting", "running", "cancelling"}:
            if Path(value.get("run_path", "")).resolve() == source:
                raise ValueError("This run has a queued or active job; finish/cancel it before renaming.")


def _replace_reference(text: str, old: str, new: str, old_id: str, new_id: str) -> str:
    # Bound tokens so renaming r1 cannot accidentally alter r10.
    for before, after in ((old, new), (old_id, new_id)):
        text = re.sub(r"(?<![A-Za-z0-9_-])" + re.escape(before) + r"(?![A-Za-z0-9_-])",
                      lambda _: after, text)
    return text


def _rename_note(text: str, old: str, new: str, old_identity: tuple, new_identity: tuple) -> str:
    metadata, body, issues = _split_frontmatter(text, location="rename")
    if issues:
        raise ValueError("Cannot rename a malformed experiment record.")
    date, family, replicate, experiment_id, title = new_identity
    if metadata.get("experiment_id") == old_identity[3]:
        metadata.update(experiment_id=experiment_id, experiment_date=date,
                        family_id=family, replicate=replicate)
        if metadata.get("title") == old_identity[4]:
            metadata["title"] = title
            body = body.replace("# " + old_identity[4] + "\n", "# " + title + "\n", 1)
        metadata["tags"] = [family if tag == old_identity[1] else tag for tag in metadata.get("tags", [])]
    text = _render_note(metadata, body)
    return _replace_reference(text, old, new, old_identity[3], new_identity[3])


def plan_run_rename(
    run: str | Path, new_name: str, *,
    experiment_root: str | Path = EXPERIMENT_ROOT,
    project_root: str | Path = PROJECT_ROOT,
) -> RunRenamePlan:
    root, project = Path(experiment_root).resolve(), Path(project_root).resolve()
    supplied = Path(run).absolute()
    if supplied.is_symlink():
        raise ValueError("Select the current run, not a historical forwarding alias.")
    source = supplied.resolve()
    name = new_name.strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", name) or ".." in name:
        raise ValueError("Use YYMMDD_<family>_rN without paths or traversal characters.")
    old_identity, new_identity = _run_identity(source.name), _run_identity(name)
    if new_identity[2] < 1:
        raise ValueError("Replicate numbers must start at 1.")
    destination = root / name
    if source.parent != root or not source.is_dir():
        raise ValueError("Select an existing direct experiment run folder.")
    if name == source.name:
        raise ValueError("Enter a different run name.")
    if os.path.lexists(destination):
        raise FileExistsError(f"Run name already exists: {name}")
    if any(path.name.casefold() == name.casefold() for path in root.iterdir()):
        raise FileExistsError("A case-insensitive run-name collision exists.")
    if os.path.lexists(source / f"{name}.md"):
        raise FileExistsError("The new record filename already exists inside this run.")
    if (source / f"{source.name}.xlsx").is_file() and os.path.lexists(source / f"{name}.xlsx"):
        raise FileExistsError("The new input workbook filename already exists inside this run.")
    _check_idle(source, project / ".main_hub_jobs")
    if (source / RENAME_HISTORY).is_symlink():
        raise ValueError("The run identity journal must be a local regular file.")
    note = source / f"{source.name}.md"
    if not note.is_file() or note.is_symlink():
        raise ValueError("The run must have a current canonical experiment record.")
    issues = validate_experiment_note(note)
    if issues:
        raise ValueError("Resolve record/evidence validation issues before renaming: " + "; ".join(map(str, issues)))
    metadata, _, _ = _split_frontmatter(note.read_text(), location=str(note))
    # A companion run retains the scientific record's canonical identity.
    if metadata.get("note_role") == "canonical":
        old_identity = (metadata["experiment_date"], metadata["family_id"], metadata["replicate"],
                        metadata["experiment_id"], old_identity[4])
    else:
        old_identity = (*old_identity[:3], "__no_canonical_identity__", old_identity[4])
        new_identity = (*new_identity[:3], "__no_canonical_identity__", new_identity[4])
    families = tuple(sorted({str(metadata.get("family_id", old_identity[1])), new_identity[1]}))
    dossier_root = project / "docs/experiments/families"
    dossier_paths = [dossier_root / f"{family}.md" for family in families]
    dossier_paths.append(project / "docs/experiments/family-synthesis-index.md")
    if any(path.is_symlink() or not path.resolve().is_relative_to(project) for path in dossier_paths):
        raise ValueError("Family dossiers must be local regular documents, not forwarding links.")
    dossier_sources = tuple((path, path.read_bytes() if path.is_file() else None) for path in dossier_paths)
    texts = {}
    metadata_paths = [source / "master_config.yaml", source / "gen_template_info.yaml", note,
                      source / "plate_layout.csv", source / "subexperiment.yaml",
                      source / "results/run_manifest.json", source / "results/experiment_hub.html",
                      source / "results/.pipeline_state.json",
                      source / "results/plot_iterations/index.json"]
    metadata_paths += list((source / "evidence").glob("*.yaml"))
    # Canonical producer indexes are live metadata; immutable iteration/IF
    # sidecars and exported evidence snapshots are deliberately excluded.
    metadata_paths += list((source / "results/svg").glob("*/plot_index.json"))
    for path in metadata_paths:
        if path.is_symlink() or not path.resolve().is_relative_to(source):
            raise ValueError(f"Cannot safely rename externally linked metadata: {path}")
        if path.is_file() and not path.is_symlink():
            texts[path] = path.read_text()
    for other in root.iterdir():
        if not other.is_dir() or other.is_symlink() or other == source or is_run_alias(other) or other.name.startswith("."):
            continue
        other_note = other / f"{other.name}.md"
        if other_note.is_file() and not other_note.is_symlink():
            text = other_note.read_text()
            if source.name in text or old_identity[3] in text:
                texts[other_note] = text
    changed = {}
    for path, text in texts.items():
        if path == source / "results/plot_iterations/index.json":
            registry = json.loads(text)
            registry["run_id"] = name
            after = json.dumps(registry, indent=2) + "\n"
        else:
            after = (_rename_note(text, source.name, name, old_identity, new_identity)
                     if path.suffix == ".md" else
                     _replace_reference(text, source.name, name, old_identity[3], new_identity[3]))
        if text != after:
            changed[path] = after
    csv_path = source / "plate_layout.csv"
    if csv_path in changed:
        old_hash, new_hash = _digest(csv_path.read_bytes()), _digest(changed[csv_path].encode())
        for path, text in list(changed.items()):
            if path.suffix == ".md":
                changed[path] = text.replace(old_hash, new_hash)
    history = identity_history(source)
    aliases = list(history.get("previous_names", []))
    if source.name not in aliases:
        aliases.append(source.name)
    preserved = dict(history.get("preserved_fits", {}))
    for path in (source / "results/interactive_fits").glob("IF*.json"):
        if not re.fullmatch(r"IF[0-9]+(?:\.v[0-9]+)?\.json", path.name):
            continue  # Export sidecars share this directory, but are not fit records.
        if path.is_symlink():
            raise ValueError("Cannot rename a run with symlinked fit records.")
        from functions.experiment_records.interactive_fit_evidence import load_interactive_fit_record

        value = load_interactive_fit_record(source, path.relative_to(source)).payload
        preserved[path.relative_to(source).as_posix()] = {"run_id": value.get("run_id"), "sha256": _digest(path.read_bytes())}
    history = {"schema_version": 1, "current_run": name, "previous_names": aliases,
               "preserved_fits": preserved, "renamed_at": datetime.now().astimezone().isoformat()}
    return RunRenamePlan(source, destination,
                         tuple(MetadataChange(path, path.read_bytes(), text.encode()) for path, text in changed.items()),
                         _tree_fingerprint(source), history, dossier_sources, families)


def _dossier_updates(plan: RunRenamePlan) -> tuple[tuple[Path, bytes], ...]:
    """Refresh mutable family ledgers, never immutable Study Hub syntheses."""
    from functions.experiment_records.legacy_evidence import discover_canonical_notes
    from functions.experiment_records.family_synthesis import (
        CURATED_BLOCK, FamilySynthesisPlan, _render_family_synthesis,
        plan_family_syntheses, render_family_synthesis_index,
    )

    output = plan.dossier_sources[0][0].parent
    plans = list(plan_family_syntheses(discover_canonical_notes(plan.destination.parent), output_directory=output))
    for family in plan.families:
        if any(item.family_id == family for item in plans):
            continue
        path = output / f"{family}.md"
        existing = path.read_text() if path.is_file() else None
        if existing is not None:
            if CURATED_BLOCK.search(existing) is None:
                raise ValueError(f"Unrecognized family dossier: {path}")
            plans.append(FamilySynthesisPlan(family, (), path, existing,
                         _render_family_synthesis(family, (), destination=path, existing=existing)))
    # Retain previously emptied family dossiers in the directory index too.
    indexed_paths = {item.path for item in plans}
    for path in sorted(output.glob("*.md")):
        if path in indexed_paths:
            continue
        existing = path.read_text()
        metadata, _, issues = _split_frontmatter(existing, location=str(path))
        if (issues or metadata.get("type") != "experiment-family-synthesis"
                or CURATED_BLOCK.search(existing) is None):
            raise ValueError(f"Unrecognized family dossier: {path}")
        plans.append(FamilySynthesisPlan(metadata["family_id"], (), path, existing, existing))
    index = plan.dossier_sources[-1][0]
    return tuple((item.path, item.text.encode()) for item in plans if item.family_id in plan.families) + (
        (index, render_family_synthesis_index(sorted(plans, key=lambda item: item.family_id), index_path=index).encode()),
    )


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(prefix=".rename-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


@contextmanager
def _lock(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError("Another run/fit/plot operation is active; retry when it finishes.") from error
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def rename_run(
    plan: RunRenamePlan, *, confirmed_name: str, confirmed: bool,
    project_root: str | Path = PROJECT_ROOT,
) -> RunRenameResult:
    if not confirmed or confirmed_name.strip() != plan.source.name:
        raise ValueError("Confirm the rename and type the exact current run name.")
    source, target, project = plan.source, plan.destination, Path(project_root).resolve()
    if (source.is_symlink() or source.parent != target.parent or not source.is_dir()
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", target.name) or ".." in target.name):
        raise ValueError("Invalid rename plan; regenerate the preview.")
    _run_identity(target.name)
    with ExitStack() as stack:
        stack.enter_context(_lock(source.parent / ".run_rename.lock"))
        for lock in (source / "results/interactive_fits/.interactive_fit.lock",
                     source / "results/plot_iterations/index.json.lock"):
            if lock.parent.is_dir():
                stack.enter_context(_lock(lock))
        _check_idle(source, project / ".main_hub_jobs")
        if os.path.lexists(target) or _tree_fingerprint(source) != plan.fingerprint:
            raise ValueError("Run or destination changed after review; generate a fresh rename preview.")
        if any(not item.path.is_file() or item.path.read_bytes() != item.before for item in plan.changes):
            raise ValueError("Metadata changed after review; generate a fresh rename preview.")
        if any(path.is_symlink() or (path.read_bytes() if path.is_file() else None) != before
               for path, before in plan.dossier_sources):
            raise ValueError("Family dossiers changed after review; generate a fresh rename preview.")
        fresh = plan_run_rename(source, target.name, experiment_root=source.parent, project_root=project)
        if fresh.changes != plan.changes or fresh.dossier_sources != plan.dossier_sources:
            raise ValueError("Rename preview is no longer valid; review a fresh plan.")
        plan = fresh
        backup = source.parent / ".run_rename_backups" / uuid.uuid4().hex
        if backup.parent.is_symlink():
            raise ValueError("Rename backups must be kept in a local directory.")
        backup.mkdir(parents=True)
        originals = {item.path: item.before for item in plan.changes}
        history_path = source / RENAME_HISTORY
        originals[history_path] = history_path.read_bytes() if history_path.exists() else None
        for path, data in originals.items():
            if data is not None:
                relative = path.relative_to(source.parent)
                _atomic_write(backup / relative, data)
        for path, data in plan.dossier_sources:
            if data is not None:
                _atomic_write(backup / "project-docs" / path.relative_to(project), data)
        created_links = []
        applied = []
        moved = False
        try:
            source.rename(target)
            moved = True
            source.symlink_to(target.name, target_is_directory=True)
            created_links.append(source)
            old_note, new_note = target / f"{source.name}.md", target / f"{target.name}.md"
            old_note.rename(new_note)
            old_note.symlink_to(new_note.name)
            created_links.append(old_note)
            old_data, new_data = target / f"{source.name}.xlsx", target / f"{target.name}.xlsx"
            if old_data.is_file() and not os.path.lexists(new_data):
                new_data.symlink_to(old_data.name)
                created_links.append(new_data)
            for item in plan.changes:
                path = (target / item.path.relative_to(source) if item.path.is_relative_to(source) else item.path)
                if path == old_note:
                    path = new_note
                applied.append((path, item.before))
                _atomic_write(path, item.after)
            _atomic_write(target / RENAME_HISTORY, json.dumps(plan.history, indent=2).encode())
            issues = validate_experiment_note(new_note)
            if issues:
                raise ValueError("Renamed record failed validation: " + "; ".join(map(str, issues)))
            for item in plan.changes:
                if item.path.suffix == ".md" and not item.path.is_relative_to(source):
                    if validate_experiment_note(item.path):
                        raise ValueError(f"Related record failed validation: {item.path}")
            dossier_updates = _dossier_updates(plan)
            before_dossiers = dict(plan.dossier_sources)
            for path, after in dossier_updates:
                applied.append((path, before_dossiers[path]))
                _atomic_write(path, after)
            return RunRenameResult(target, source.name, backup, len(plan.changes) + len(dossier_updates))
        except Exception:
            for path, before in reversed(applied):
                if before is None:
                    path.unlink(missing_ok=True)
                else:
                    _atomic_write(path, before)
            if moved:
                prior_history = originals[history_path]
                if prior_history is None:
                    (target / RENAME_HISTORY).unlink(missing_ok=True)
                else:
                    _atomic_write(target / RENAME_HISTORY, prior_history)
                for path in reversed(created_links):
                    path.unlink(missing_ok=True)
                if (target / f"{target.name}.md").exists():
                    (target / f"{target.name}.md").rename(target / f"{source.name}.md")
                target.rename(source)
            raise
