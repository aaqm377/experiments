"""Audit and safely re-plot documented legacy runs that lack SVG output.

The authoritative run folder is never used as the execution workspace. Each
run is copied into a temporary directory, processed there with its unchanged
configuration and setup files, and only newly generated SVG output plus a
provenance record are copied back after a successful run.
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

import yaml

from .migrate_obsidian import MigrationError
from .validation import _sha256, _split_frontmatter


STAGES = ("data_import", "df_transform", "plotting")
STEP_MODULES = {
    "data_import": "functions.data_import",
    "df_transform": "functions.df_transform",
    "plotting": "functions.plotting",
}


@dataclass(frozen=True)
class LegacyReplotAudit:
    """Read-only compatibility result for one documented no-SVG run."""

    run_directory: Path
    run_id: str
    config_sha256: str | None
    plate_setup_sha256: str | None
    raw_files: tuple[tuple[str, str], ...]
    data_file: str | None
    step_files: tuple[tuple[str, str], ...]
    step_functions: tuple[tuple[str, str], ...]
    configured_axis_scale: str | None
    output_stem: str | None
    prior_pdfs: tuple[str, ...]
    issues: tuple[str, ...]

    @property
    def ready(self) -> bool:
        return not self.issues


@dataclass(frozen=True)
class LegacyReplotResult:
    """One successful temporary re-plot copied into the source run."""

    run_id: str
    svg_count: int
    svg_directories: tuple[str, ...]
    audit_path: Path
    log_path: Path


@dataclass(frozen=True)
class LegacyReplotProbe:
    """Temporary execution result that leaves the source run unchanged."""

    run_id: str
    success: bool
    svg_count: int
    svg_directories: tuple[str, ...]
    error: str | None


def _yaml_mapping(path: Path) -> dict[str, Any]:
    try:
        value = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as error:
        raise MigrationError(f"Could not read {path}: {error}") from error
    if not isinstance(value, dict):
        raise MigrationError(f"{path}: expected one YAML mapping")
    return value


def _axis_scale(config: dict[str, Any]) -> str | None:
    plotting = config.get("plotting")
    params = plotting.get("params") if isinstance(plotting, dict) else None
    bar_plot = params.get("bar_plot") if isinstance(params, dict) else None
    value = bar_plot.get("yaxis") if isinstance(bar_plot, dict) else None
    if not isinstance(value, str):
        return None
    normalized = value.casefold().strip()
    return normalized if normalized in {"linear", "log"} else None


def _step_value(
    config: dict[str, Any],
    step: str,
    key: str,
) -> str | None:
    section = config.get(step)
    if key == "file":
        value = section.get("file") if isinstance(section, dict) else None
    else:
        params = section.get("params") if isinstance(section, dict) else None
        value = params.get("module_type") if isinstance(params, dict) else None
    return value if isinstance(value, str) and value else None


def _module_issue(step: str, file_name: str | None, function_name: str | None) -> str | None:
    if file_name is None:
        return f"{step}: missing file"
    if function_name is None:
        return f"{step}: missing params.module_type"
    module_name = f"{STEP_MODULES[step]}.{file_name}"
    try:
        module = importlib.import_module(module_name)
    except Exception as error:
        return f"{step}: cannot import {module_name}: {type(error).__name__}: {error}"
    if not callable(getattr(module, function_name, None)):
        return f"{step}: {module_name}.{function_name} is not callable"
    return None


def audit_legacy_run(run_directory: Path | str) -> LegacyReplotAudit:
    """Inspect one legacy run without changing it."""

    run = Path(run_directory).resolve()
    run_id = run.name
    issues: list[str] = []
    note = run / f"{run_id}.md"
    if not note.is_file():
        issues.append(f"missing run-local note: {note.name}")
    else:
        metadata, _, note_issues = _split_frontmatter(
            note.read_text(encoding="utf-8"),
            location=str(note),
        )
        issues.extend(str(issue) for issue in note_issues)
        if metadata and metadata.get("local_run") != run_id:
            issues.append("run-local note local_run does not match its folder")

    existing_svgs = tuple((run / "results" / "svg").rglob("*.svg"))
    if existing_svgs:
        issues.append(f"run already contains {len(existing_svgs)} SVG file(s)")

    config_path = run / "master_config.yaml"
    plate_path = run / "plate_setup.xlsx"
    template_path = run / "template.xlsx"
    config: dict[str, Any] = {}
    if not config_path.is_file():
        issues.append("missing master_config.yaml")
    else:
        try:
            config = _yaml_mapping(config_path)
        except MigrationError as error:
            issues.append(str(error))
    if not plate_path.is_file():
        issues.append("missing plate_setup.xlsx")
    if not template_path.is_file():
        issues.append("missing template.xlsx")

    data_file_value = config.get("data_file")
    data_file = data_file_value if isinstance(data_file_value, str) else None
    if data_file is None:
        issues.append("master_config.yaml: missing data_file")
    elif not (run / "raw_data" / data_file).is_file():
        issues.append(f"configured raw data file does not exist: raw_data/{data_file}")

    raw_paths = (
        sorted((run / "raw_data").glob("*.xlsx"))
        if (run / "raw_data").is_dir()
        else []
    )
    if not raw_paths:
        issues.append("raw_data contains no XLSX files")

    step_files = tuple(
        (step, _step_value(config, step, "file") or "")
        for step in STAGES
    )
    step_functions = tuple(
        (step, _step_value(config, step, "module_type") or "")
        for step in STAGES
    )
    file_lookup = dict(step_files)
    function_lookup = dict(step_functions)
    for step in STAGES:
        issue = _module_issue(
            step,
            file_lookup[step] or None,
            function_lookup[step] or None,
        )
        if issue:
            issues.append(issue)

    plotting = config.get("plotting")
    params = plotting.get("params") if isinstance(plotting, dict) else None
    output_value = params.get("output_stem") if isinstance(params, dict) else None
    output_stem = output_value if isinstance(output_value, str) else None
    return LegacyReplotAudit(
        run_directory=run,
        run_id=run_id,
        config_sha256=_sha256(config_path) if config_path.is_file() else None,
        plate_setup_sha256=_sha256(plate_path) if plate_path.is_file() else None,
        raw_files=tuple(
            (path.name, _sha256(path))
            for path in raw_paths
        ),
        data_file=data_file,
        step_files=step_files,
        step_functions=step_functions,
        configured_axis_scale=_axis_scale(config),
        output_stem=output_stem,
        prior_pdfs=tuple(
            path.name for path in sorted((run / "results").glob("*.pdf"))
        ),
        issues=tuple(issues),
    )


def discover_documented_no_svg_runs(
    experiment_root: Path | str,
) -> tuple[Path, ...]:
    """Return run directories with a versioned local note and no SVG output."""

    from .run_identity import is_run_alias

    root = Path(experiment_root).resolve()
    runs: list[Path] = []
    for note in sorted(root.glob("*/*.md")):
        run = note.parent
        if note.is_symlink() or is_run_alias(run) or note.name != f"{run.name}.md":
            continue
        if not tuple((run / "results" / "svg").rglob("*.svg")):
            runs.append(run)
    return tuple(runs)


def audit_legacy_runs(
    run_directories: Iterable[Path | str],
) -> tuple[LegacyReplotAudit, ...]:
    """Audit a stable run sequence."""

    return tuple(audit_legacy_run(path) for path in run_directories)


def _copy_execution_inputs(source: Path, target: Path) -> None:
    target.mkdir(parents=True)
    for name in (
        "master_config.yaml",
        "plate_setup.xlsx",
        "template.xlsx",
        "gen_template_info.yaml",
    ):
        path = source / name
        if path.is_file():
            shutil.copy2(path, target / name)
    shutil.copytree(source / "raw_data", target / "raw_data")


def _provenance(
    audit: LegacyReplotAudit,
    *,
    svg_paths: tuple[Path, ...],
    repository_root: Path,
) -> dict[str, Any]:
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repository_root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        commit = None
    return {
        "schema_version": 1,
        "run_id": audit.run_id,
        "completed_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "execution": {
            "workspace": "temporary-copy",
            "stages": list(STAGES),
            "repository_commit": commit,
            "master_config_changed": False,
            "plate_setup_changed": False,
            "prior_results_overwritten": False,
        },
        "inputs": {
            "master_config_sha256": audit.config_sha256,
            "plate_setup_sha256": audit.plate_setup_sha256,
            "raw_files": [
                {"path": f"raw_data/{name}", "sha256": digest}
                for name, digest in audit.raw_files
            ],
        },
        "configuration": {
            "data_file": audit.data_file,
            "steps": {
                step: {
                    "file": dict(audit.step_files)[step],
                    "module_type": dict(audit.step_functions)[step],
                }
                for step in STAGES
            },
            "configured_axis_scale": audit.configured_axis_scale,
            "output_stem": audit.output_stem,
        },
        "preserved_prior_pdfs": list(audit.prior_pdfs),
        "svg": {
            "count": len(svg_paths),
            "directories": sorted(
                {
                    path.parent.relative_to(
                        audit.run_directory / "results" / "svg"
                    ).as_posix()
                    for path in svg_paths
                }
            ),
        },
    }


def _execute_temporary_pipeline(
    audit: LegacyReplotAudit,
    *,
    repository_root: Path,
    target_svg_root: Path | None,
) -> tuple[str, int, tuple[str, ...]]:
    if not audit.ready:
        raise MigrationError(
            f"{audit.run_id}: audit is not ready: " + "; ".join(audit.issues)
        )
    if target_svg_root is not None and tuple(target_svg_root.rglob("*.svg")):
        raise MigrationError(f"{audit.run_id}: refusing existing SVG output")

    with tempfile.TemporaryDirectory(prefix=f"stage6-{audit.run_id}-") as tmpdir:
        temporary_root = Path(tmpdir)
        temporary_run = temporary_root / audit.run_id
        _copy_execution_inputs(audit.run_directory, temporary_run)
        environment = os.environ.copy()
        environment["MPLCONFIGDIR"] = str(temporary_root / "mplconfig")
        command = [
            sys.executable,
            str(repository_root / "master_main.py"),
            "--folder",
            str(temporary_run),
            "--stages",
            *STAGES,
        ]
        completed = subprocess.run(
            command,
            cwd=repository_root,
            env=environment,
            capture_output=True,
            text=True,
        )
        log_text = (
            f"$ {' '.join(command)}\n\n"
            f"STDOUT\n{completed.stdout}\n\n"
            f"STDERR\n{completed.stderr}"
        )
        if completed.returncode != 0:
            raise MigrationError(
                f"{audit.run_id}: temporary pipeline failed with exit "
                f"{completed.returncode}\n{completed.stderr[-2000:]}"
            )
        temporary_svg_root = temporary_run / "results" / "svg"
        temporary_svgs = tuple(sorted(temporary_svg_root.rglob("*.svg")))
        if not temporary_svgs:
            raise MigrationError(
                f"{audit.run_id}: plotting completed without generating SVG files"
            )
        directories = tuple(
            sorted(
                {
                    path.parent.relative_to(temporary_svg_root).as_posix()
                    for path in temporary_svgs
                }
            )
        )
        if target_svg_root is not None:
            target_svg_root.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(temporary_svg_root, target_svg_root)
            actual_svgs = tuple(sorted(target_svg_root.rglob("*.svg")))
            expected_hashes = [_sha256(path) for path in temporary_svgs]
            actual_hashes = [_sha256(path) for path in actual_svgs]
            if expected_hashes != actual_hashes:
                raise MigrationError(
                    f"{audit.run_id}: copied SVG hashes differ from temporary outputs"
                )
        return log_text, len(temporary_svgs), directories


def probe_legacy_replot(
    audit: LegacyReplotAudit,
    *,
    repository_root: Path | str,
) -> LegacyReplotProbe:
    """Execute one run in a temporary copy without copying any output back."""

    try:
        _, svg_count, directories = _execute_temporary_pipeline(
            audit,
            repository_root=Path(repository_root).resolve(),
            target_svg_root=None,
        )
    except MigrationError as error:
        return LegacyReplotProbe(
            run_id=audit.run_id,
            success=False,
            svg_count=0,
            svg_directories=(),
            error=str(error),
        )
    return LegacyReplotProbe(
        run_id=audit.run_id,
        success=True,
        svg_count=svg_count,
        svg_directories=directories,
        error=None,
    )


def run_legacy_replot(
    audit: LegacyReplotAudit,
    *,
    repository_root: Path | str,
) -> LegacyReplotResult:
    """Execute one ready audit in a temporary copy and copy back only SVGs."""

    repository = Path(repository_root).resolve()
    target_svg_root = audit.run_directory / "results" / "svg"
    log_text, _, _ = _execute_temporary_pipeline(
        audit,
        repository_root=repository,
        target_svg_root=target_svg_root,
    )
    actual_svgs = tuple(sorted(target_svg_root.rglob("*.svg")))

    results = audit.run_directory / "results"
    log_path = results / "stage6_replot.log"
    log_path.write_text(log_text, encoding="utf-8")
    audit_path = results / "stage6_replot.yaml"
    provenance = _provenance(
        audit,
        svg_paths=actual_svgs,
        repository_root=repository,
    )
    audit_path.write_text(
        yaml.safe_dump(provenance, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    return LegacyReplotResult(
        run_id=audit.run_id,
        svg_count=len(actual_svgs),
        svg_directories=tuple(provenance["svg"]["directories"]),
        audit_path=audit_path,
        log_path=log_path,
    )


def run_legacy_replots(
    audits: Iterable[LegacyReplotAudit],
    *,
    repository_root: Path | str,
) -> tuple[LegacyReplotResult, ...]:
    """Run a fully preflighted audit batch in stable order."""

    batch = tuple(audits)
    blocked = [audit for audit in batch if not audit.ready]
    if blocked:
        raise MigrationError(
            "Blocked legacy runs: "
            + ", ".join(
                f"{audit.run_id} ({'; '.join(audit.issues)})"
                for audit in blocked
            )
        )
    return tuple(
        run_legacy_replot(audit, repository_root=repository_root)
        for audit in batch
    )


def _audit_json(audit: LegacyReplotAudit) -> str:
    return json.dumps(
        {
            "run_id": audit.run_id,
            "ready": audit.ready,
            "config_sha256": audit.config_sha256,
            "plate_setup_sha256": audit.plate_setup_sha256,
            "raw_files": len(audit.raw_files),
            "data_file": audit.data_file,
            "steps": dict(audit.step_files),
            "configured_axis_scale": audit.configured_axis_scale,
            "output_stem": audit.output_stem,
            "prior_pdfs": list(audit.prior_pdfs),
            "issues": list(audit.issues),
        },
        sort_keys=True,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Audit documented no-SVG legacy runs and safely re-plot them in "
            "temporary workspaces."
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
        help="Execute ready runs and copy back only SVGs and provenance.",
    )
    parser.add_argument(
        "--probe",
        action="store_true",
        help="Execute every run in a temporary copy without copying output back.",
    )
    parser.add_argument(
        "--run",
        action="append",
        default=[],
        help=(
            "Restrict the audit/probe/write to one run ID. Repeat for multiple "
            "runs."
        ),
    )
    args = parser.parse_args()
    if args.write and args.probe:
        parser.error("--write and --probe are mutually exclusive")
    repository_root = Path(__file__).resolve().parents[2]
    discovered = discover_documented_no_svg_runs(args.experiment_root)
    if args.run:
        requested = set(args.run)
        discovered = tuple(path for path in discovered if path.name in requested)
        missing = sorted(requested - {path.name for path in discovered})
        if missing:
            parser.error(
                "Requested run(s) are not documented no-SVG targets: "
                + ", ".join(missing)
            )
    audits = audit_legacy_runs(discovered)
    for audit in audits:
        print(_audit_json(audit), flush=True)
    if args.probe:
        probes: list[LegacyReplotProbe] = []
        for audit in audits:
            probe = probe_legacy_replot(
                audit,
                repository_root=repository_root,
            )
            probes.append(probe)
            if probe.success:
                print(
                    f"PROBE OK: {probe.run_id}: {probe.svg_count} SVG(s)",
                    flush=True,
                )
            else:
                print(
                    f"PROBE FAILED: {probe.run_id}: {probe.error}",
                    flush=True,
                )
        failures = sum(not probe.success for probe in probes)
        print(
            f"PROBE: {len(probes)} run(s); "
            f"{len(probes) - failures} compatible, {failures} failed."
        )
        return 1 if failures else 0
    if not args.write:
        ready = sum(audit.ready for audit in audits)
        print(
            f"DRY RUN: {len(audits)} documented no-SVG run(s); "
            f"{ready} ready, {len(audits) - ready} blocked."
        )
        return 0 if ready == len(audits) else 1
    try:
        results = run_legacy_replots(
            audits,
            repository_root=repository_root,
        )
    except MigrationError as error:
        parser.error(str(error))
    for result in results:
        print(
            f"WROTE: {result.run_id}: {result.svg_count} SVG(s) in "
            f"{', '.join(result.svg_directories)}",
            flush=True,
        )
    print(f"WROTE: {len(results)} legacy run(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
