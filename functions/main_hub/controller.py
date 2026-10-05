#!/usr/bin/env python3
"""Testable filesystem and process controls for the local experiment main hub."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import webbrowser
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterable, Iterator, Sequence

import yaml
from functions.experiment_records.run_identity import is_run_alias

from functions.pipeline_stages import (
    PIPELINE_STAGES,
    PipelineStageStatus,
    inspect_pipeline_stages,
    planned_stages,
    recommended_stages,
    validate_execution_plan,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
EXPERIMENT_ROOT = PROJECT_ROOT / "experiment_data"
SOURCE_ROOT = Path(
    "/Users/andres/Library/CloudStorage/GoogleDrive-aaqm@bu.edu/"
    "My Drive/Dunlop Lab - aaqm/Data"
)
DEFAULT_GUI_ENV = "gui"
TWO_SOURCE_IMPORT_MODULES = {
    "extract_mix_data",
    "extract_wavelength_2_source_snap_data",
    "extract_wavelength_2_source_timeseries_data",
}


@dataclass(frozen=True)
class RunRecord:
    """A compact description of one experiment folder."""

    name: str
    path: Path
    run_date: str | None
    modified_at: str
    status: str
    import_file: str | None
    import_module: str | None
    raw_files: tuple[Path, ...]
    has_config: bool
    has_template: bool
    has_plate_setup: bool
    has_results: bool
    has_hub: bool
    hub_path: Path
    manifest_path: Path

    @property
    def requires_two_sources(self) -> bool:
        return self.import_module in TWO_SOURCE_IMPORT_MODULES

    @property
    def minimum_raw_files(self) -> int:
        return 2 if self.requires_two_sources else 1

    def table_row(self) -> dict[str, object]:
        return {
            "Run": self.name,
            "Date": self.run_date or "—",
            "Status": self.status,
            "Import": ".".join(
                part for part in (self.import_file, self.import_module) if part
            )
            or "Not configured",
            "Raw files": len(self.raw_files),
            "Plate setup": "Yes" if self.has_plate_setup else "No",
            "Hub": "Yes" if self.has_hub else "No",
            "Modified": self.modified_at,
        }


@dataclass(frozen=True)
class CommandResult:
    """Captured output and timing for a completed command."""

    command: tuple[str, ...]
    returncode: int
    output: str
    started_at: str
    completed_at: str
    duration_seconds: float

    @property
    def succeeded(self) -> bool:
        return self.returncode == 0


@dataclass(frozen=True)
class LaunchResult:
    """Information about a detached process launched from the hub."""

    command: tuple[str, ...]
    pid: int
    seed_path: Path
    log_path: Path


@dataclass(frozen=True)
class SelectivePipelinePlan:
    """A validated stage plan and the readiness evidence behind it."""

    stages: tuple[str, ...]
    statuses: tuple[PipelineStageStatus, ...]
    ready: bool
    reason: str


def _visible_xlsx_files(folder: Path) -> tuple[Path, ...]:
    if not folder.is_dir():
        return ()
    return tuple(
        sorted(
            (
                path.resolve()
                for path in folder.glob("*.xlsx")
                if not path.name.startswith(("~$", "."))
            ),
            key=lambda path: path.name.casefold(),
        )
    )


def _load_run_config(path: Path) -> dict:
    config_path = path / "master_config.yaml"
    if not config_path.exists():
        return {}
    try:
        with config_path.open("r", encoding="utf-8") as handle:
            config = yaml.safe_load(handle)
    except (OSError, yaml.YAMLError):
        return {}
    return config if isinstance(config, dict) else {}


def _run_date(name: str) -> str | None:
    match = re.match(r"^(?P<date>\d{6})(?:_|$)", name)
    return match.group("date") if match else None


def _manifest_status(path: Path) -> str | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    status = data.get("status")
    return str(status).strip().capitalize() if status else None


def describe_run(path: str | Path) -> RunRecord:
    """Describe a run folder without mutating it."""
    run_path = Path(path).expanduser().resolve()
    config = _load_run_config(run_path)
    data_import = config.get("data_import", {})
    if not isinstance(data_import, dict):
        data_import = {}
    import_params = data_import.get("params", {})
    if not isinstance(import_params, dict):
        import_params = {}

    raw_files = _visible_xlsx_files(run_path / "raw_data")
    results_path = run_path / "results"
    hub_path = results_path / "experiment_hub.html"
    manifest_path = results_path / "run_manifest.json"
    has_config = (run_path / "master_config.yaml").exists()
    has_template = (run_path / "template.xlsx").exists()
    has_plate_setup = (run_path / "plate_setup.xlsx").exists()
    has_results = results_path.is_dir() and any(results_path.iterdir())
    import_module = (
        str(import_params.get("module_type"))
        if import_params.get("module_type")
        else None
    )
    required_raw_count = 2 if import_module in TWO_SOURCE_IMPORT_MODULES else 1

    if hub_path.exists():
        status = _manifest_status(manifest_path) or "Hub available"
    elif has_results:
        status = "Results available"
    elif has_config and has_template and len(raw_files) >= required_raw_count:
        status = "Ready to process"
    elif has_config and has_template:
        status = "Needs raw data"
    else:
        status = "Setup incomplete"

    modified = datetime.fromtimestamp(run_path.stat().st_mtime).astimezone()
    return RunRecord(
        name=run_path.name,
        path=run_path,
        run_date=_run_date(run_path.name),
        modified_at=modified.isoformat(timespec="minutes"),
        status=status,
        import_file=(
            str(data_import.get("file")) if data_import.get("file") else None
        ),
        import_module=import_module,
        raw_files=raw_files,
        has_config=has_config,
        has_template=has_template,
        has_plate_setup=has_plate_setup,
        has_results=has_results,
        has_hub=hub_path.exists(),
        hub_path=hub_path,
        manifest_path=manifest_path,
    )


def discover_runs(experiment_root: str | Path = EXPERIMENT_ROOT) -> list[RunRecord]:
    """Return experiment runs newest-first."""
    root = Path(experiment_root).expanduser().resolve()
    if not root.is_dir():
        return []
    records = [
        describe_run(path)
        for path in root.iterdir()
        if path.is_dir() and not path.name.startswith(".") and not is_run_alias(path)
    ]
    return sorted(
        records,
        key=lambda record: (
            record.run_date or "",
            record.modified_at,
            record.name.casefold(),
        ),
        reverse=True,
    )


def matching_source_files(
    run: RunRecord | str | Path,
    source_root: str | Path = SOURCE_ROOT,
) -> tuple[Path, ...]:
    """Find date-matched source workbooks in the configured Drive folder."""
    record = run if isinstance(run, RunRecord) else describe_run(run)
    if not record.run_date:
        return ()
    root = Path(source_root).expanduser()
    if not root.is_dir():
        return ()
    return tuple(
        sorted(
            (
                path.resolve()
                for path in root.glob(f"{record.run_date}*.xlsx")
                if not path.name.startswith(("~$", "."))
            ),
            key=lambda path: path.name.casefold(),
        )
    )


def _is_within(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return True


def copy_source_files(
    run: RunRecord | str | Path,
    source_files: Iterable[str | Path],
    *,
    experiment_root: str | Path = EXPERIMENT_ROOT,
    overwrite: bool = True,
) -> tuple[Path, ...]:
    """Copy selected source files into ``raw_data`` without obscuring their names.

    Two-source importers assign scientific roles to the selected workbooks.
    Retaining their original filenames makes those roles auditable in both the
    Main Hub job log and the import configuration.
    """
    record = run if isinstance(run, RunRecord) else describe_run(run)
    root = Path(experiment_root).expanduser().resolve()
    if not _is_within(record.path, root):
        raise ValueError(f"Run folder is outside the experiment root: {record.path}")

    sources = tuple(Path(source).expanduser().resolve() for source in source_files)
    if not sources:
        return ()
    for source in sources:
        if not source.is_file() or source.suffix.casefold() != ".xlsx":
            raise FileNotFoundError(f"Source workbook not found: {source}")

    raw_folder = record.path / "raw_data"
    raw_folder.mkdir(parents=True, exist_ok=True)
    destinations = [raw_folder / source.name for source in sources]
    if len(set(destinations)) != len(destinations):
        raise ValueError("Selected source files resolve to duplicate destinations.")

    copied: list[Path] = []
    for source, destination in zip(sources, destinations):
        if destination.exists() and not overwrite:
            raise FileExistsError(f"Raw-data destination already exists: {destination}")
        shutil.copy2(source, destination)
        copied.append(destination.resolve())
    return tuple(copied)


def build_pipeline_command(
    run: RunRecord | str | Path,
    *,
    stages: Iterable[str] | None = None,
    python_executable: str | Path = sys.executable,
    project_root: str | Path = PROJECT_ROOT,
) -> tuple[str, ...]:
    record = run if isinstance(run, RunRecord) else describe_run(run)
    command = [
        str(python_executable),
        str(Path(project_root).resolve() / "master_main.py"),
        "--folder",
        str(record.path),
    ]
    selected = tuple(stages or ())
    if selected:
        unknown = set(selected) - set(PIPELINE_STAGES)
        if unknown:
            raise ValueError(f"Unknown pipeline stages: {sorted(unknown)}")
        command.extend(("--stages", *selected))
    return tuple(command)


def inspect_run_pipeline(
    run: RunRecord | str | Path,
    *,
    pending_raw_file_count: int = 0,
) -> tuple[PipelineStageStatus, ...]:
    record = run if isinstance(run, RunRecord) else describe_run(run)
    config = _load_run_config(record.path)
    return inspect_pipeline_stages(
        record.path,
        config,
        minimum_raw_files=record.minimum_raw_files,
        pending_raw_file_count=pending_raw_file_count,
    )


def build_selective_pipeline_plan(
    run: RunRecord | str | Path,
    *,
    stage: str | None = None,
    include_downstream: bool = True,
    use_recommendation: bool = False,
    pending_import_file_count: int = 0,
) -> SelectivePipelinePlan:
    record = run if isinstance(run, RunRecord) else describe_run(run)
    config = _load_run_config(record.path)
    statuses = inspect_run_pipeline(
        record,
        pending_raw_file_count=pending_import_file_count,
    )
    try:
        if use_recommendation:
            stages = recommended_stages(statuses, config)
        else:
            if stage is None:
                raise ValueError("Choose a pipeline stage.")
            stages = planned_stages(
                stage,
                include_downstream=include_downstream,
                config=config,
            )
        if not stages:
            raise ValueError("No enabled stages need to run.")
        validate_execution_plan(stages, statuses)
    except (FileNotFoundError, ValueError) as exc:
        return SelectivePipelinePlan(
            stages=locals().get("stages", ()),
            statuses=statuses,
            ready=False,
            reason=str(exc),
        )
    return SelectivePipelinePlan(
        stages=stages,
        statuses=statuses,
        ready=True,
        reason="All required upstream artifacts are available.",
    )


def build_report_command(
    run: RunRecord | str | Path,
    *,
    python_executable: str | Path = sys.executable,
) -> tuple[str, ...]:
    record = run if isinstance(run, RunRecord) else describe_run(run)
    return (
        str(python_executable),
        "-m",
        "functions.reporting.html_report",
        str(record.path),
    )


def build_pipeline_stdin(
    run: RunRecord | str | Path,
    primary_file: str | Path | None,
    secondary_file: str | Path | None = None,
) -> str | None:
    """Build terminal prompt answers for importers that select two raw files."""
    record = run if isinstance(run, RunRecord) else describe_run(run)
    if not record.requires_two_sources:
        return None
    if primary_file is None or secondary_file is None:
        raise ValueError(
            f"{record.import_module} requires primary and secondary raw files."
        )

    primary = Path(primary_file).expanduser().resolve()
    secondary = Path(secondary_file).expanduser().resolve()
    if primary == secondary:
        raise ValueError("Primary and secondary raw files must be different.")

    candidates = list(_visible_xlsx_files(record.path / "raw_data"))
    if primary not in candidates:
        raise ValueError(f"Primary raw file is not in this run: {primary}")
    primary_index = candidates.index(primary) + 1

    remaining = [candidate for candidate in candidates if candidate != primary]
    if secondary not in remaining:
        raise ValueError(f"Secondary raw file is not in this run: {secondary}")
    secondary_index = remaining.index(secondary) + 1
    return f"{primary_index}\n{secondary_index}\n"


def run_command(
    command: Sequence[str | Path],
    *,
    cwd: str | Path = PROJECT_ROOT,
    stdin_text: str | None = None,
    on_output: Callable[[str], None] | None = None,
    environment: dict[str, str] | None = None,
) -> CommandResult:
    """Execute an argument-vector command and capture merged stdout/stderr."""
    normalized = tuple(str(part) for part in command)
    started = datetime.now().astimezone()
    started_clock = time.perf_counter()
    env = os.environ.copy()
    if environment:
        env.update(environment)

    process = subprocess.Popen(
        normalized,
        cwd=str(Path(cwd).resolve()),
        env=env,
        stdin=subprocess.PIPE if stdin_text is not None else subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    if stdin_text is not None and process.stdin is not None:
        process.stdin.write(stdin_text)
        process.stdin.close()

    output_lines: list[str] = []
    assert process.stdout is not None
    for line in process.stdout:
        output_lines.append(line)
        if on_output:
            on_output(line.rstrip("\n"))
    process.stdout.close()
    returncode = process.wait()
    completed = datetime.now().astimezone()
    return CommandResult(
        command=normalized,
        returncode=returncode,
        output="".join(output_lines),
        started_at=started.isoformat(timespec="seconds"),
        completed_at=completed.isoformat(timespec="seconds"),
        duration_seconds=round(time.perf_counter() - started_clock, 3),
    )


@contextmanager
def _run_lock(run_path: Path, action: str) -> Iterator[None]:
    lock_path = run_path / f".main_hub_{action}.lock"
    try:
        descriptor = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as exc:
        raise RuntimeError(
            f"Another {action.replace('_', ' ')} action is already active for "
            f"{run_path.name}."
        ) from exc
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(f"pid={os.getpid()}\n")
            handle.write(
                f"started={datetime.now().astimezone().isoformat(timespec='seconds')}\n"
            )
        yield
    finally:
        lock_path.unlink(missing_ok=True)


def _write_command_log(run_path: Path, name: str, result: CommandResult) -> Path:
    results_path = run_path / "results"
    results_path.mkdir(parents=True, exist_ok=True)
    log_path = results_path / name
    header = (
        f"command: {' '.join(result.command)}\n"
        f"started: {result.started_at}\n"
        f"completed: {result.completed_at}\n"
        f"duration_seconds: {result.duration_seconds}\n"
        f"returncode: {result.returncode}\n\n"
    )
    log_path.write_text(header + result.output, encoding="utf-8")
    return log_path


def run_pipeline(
    run: RunRecord | str | Path,
    *,
    stages: Iterable[str] | None = None,
    stdin_text: str | None = None,
    on_output: Callable[[str], None] | None = None,
    python_executable: str | Path = sys.executable,
    project_root: str | Path = PROJECT_ROOT,
) -> CommandResult:
    """Run ``master_main.py`` for one explicitly selected experiment."""
    record = run if isinstance(run, RunRecord) else describe_run(run)
    selected_stages = tuple(stages or PIPELINE_STAGES)
    if not record.has_config:
        raise FileNotFoundError(f"Missing master_config.yaml in {record.path}")
    if stages is not None:
        statuses = inspect_run_pipeline(record)
        validate_execution_plan(selected_stages, statuses)
    if "data_import" in selected_stages:
        if not record.has_template:
            raise FileNotFoundError(f"Missing template.xlsx in {record.path}")
        if (
            len(_visible_xlsx_files(record.path / "raw_data"))
            < record.minimum_raw_files
        ):
            raise FileNotFoundError(
                f"{record.name} needs at least "
                f"{record.minimum_raw_files} raw workbook(s)."
            )

    with _run_lock(record.path, "pipeline"):
        result = run_command(
            build_pipeline_command(
                record,
                stages=stages,
                python_executable=python_executable,
                project_root=project_root,
            ),
            cwd=project_root,
            stdin_text=stdin_text,
            on_output=on_output,
        )
        _write_command_log(record.path, "main_hub_pipeline.log", result)
    return result


def regenerate_report(
    run: RunRecord | str | Path,
    *,
    on_output: Callable[[str], None] | None = None,
    python_executable: str | Path = sys.executable,
    project_root: str | Path = PROJECT_ROOT,
) -> CommandResult:
    """Regenerate only the artifact-driven run-local report."""
    record = run if isinstance(run, RunRecord) else describe_run(run)
    with _run_lock(record.path, "report"):
        result = run_command(
            build_report_command(record, python_executable=python_executable),
            cwd=project_root,
            on_output=on_output,
        )
        _write_command_log(record.path, "main_hub_report.log", result)
    return result


def validate_experiment_name(value: str) -> str:
    """Validate a folder-like experiment name for the template seed."""
    name = value.strip()
    if not name:
        raise ValueError("Enter an experiment name.")
    if name in {".", ".."} or "/" in name or "\\" in name or name.startswith("."):
        raise ValueError("Experiment name must be one folder name without slashes.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", name):
        raise ValueError(
            "Experiment name may contain letters, numbers, underscores, periods, "
            "and hyphens."
        )
    return name


def write_template_seed(
    experiment_name: str,
    *,
    plate_format: int = 96,
    seed_root: str | Path | None = None,
) -> Path:
    """Write the minimal ``gen_template.py --load-info`` seed."""
    name = validate_experiment_name(experiment_name)
    if plate_format not in {6, 12, 24, 48, 96}:
        raise ValueError(f"Unsupported plate format: {plate_format}")
    root = (
        Path(seed_root).expanduser()
        if seed_root is not None
        else Path(tempfile.gettempdir()) / "dunlop-main-hub-seeds"
    )
    root.mkdir(parents=True, exist_ok=True)
    seed_path = root / f"gen_template_info_{name}.yaml"
    seed = {
        "metadata": {
            "experiment_name": name,
            "plate_format": plate_format,
            "num_plates": 1,
            "plate_types": {1: "Exposure"},
        },
        "layout_columns": [],
        "layout_records": [],
    }
    seed_path.write_text(
        yaml.safe_dump(seed, sort_keys=False),
        encoding="utf-8",
    )
    return seed_path


def build_template_command(
    seed_path: str | Path,
    *,
    project_root: str | Path = PROJECT_ROOT,
    gui_environment: str = DEFAULT_GUI_ENV,
    pixi_executable: str | Path | None = None,
) -> tuple[str, ...]:
    """Build the detached locked Pixi GUI command used by the main hub."""
    default_pixi = Path.home() / ".pixi" / "bin" / "pixi"
    pixi = str(
        pixi_executable
        or shutil.which("pixi")
        or (default_pixi if default_pixi.is_file() else "pixi")
    )
    return (
        pixi,
        "run",
        "--locked",
        "-e",
        gui_environment,
        "genplate",
        "--",
        "--load-info",
        str(Path(seed_path).resolve()),
    )


def launch_template_designer(
    experiment_name: str,
    *,
    plate_format: int = 96,
    project_root: str | Path = PROJECT_ROOT,
    gui_environment: str = DEFAULT_GUI_ENV,
) -> LaunchResult:
    """Launch ``gen_template.py`` in the locked Pixi GUI environment."""
    seed_path = write_template_seed(experiment_name, plate_format=plate_format)
    command = build_template_command(
        seed_path,
        project_root=project_root,
        gui_environment=gui_environment,
    )
    log_path = seed_path.with_suffix(".log")
    log_handle = log_path.open("a", encoding="utf-8")
    try:
        process = subprocess.Popen(
            command,
            cwd=str(Path(project_root).resolve()),
            stdin=subprocess.DEVNULL,
            stdout=log_handle,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    finally:
        log_handle.close()
    return LaunchResult(
        command=command,
        pid=process.pid,
        seed_path=seed_path,
        log_path=log_path,
    )


def open_local_path(path: str | Path) -> bool:
    """Open a local file or folder with the operating system."""
    target = Path(path).expanduser().resolve()
    if not target.exists():
        raise FileNotFoundError(f"Path not found: {target}")
    if sys.platform == "darwin":
        subprocess.Popen(
            ("open", str(target)),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        return True
    return bool(webbrowser.open_new_tab(target.as_uri()))
