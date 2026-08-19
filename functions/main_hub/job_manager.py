#!/usr/bin/env python3
"""Persistent background queue and searchable attempt records for the main hub."""

from __future__ import annotations

import fcntl
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterable, Mapping

from functions.pipeline_stages import PIPELINE_STAGES, STAGE_LABELS

from .controller import PROJECT_ROOT, RunRecord, describe_run


JOB_ROOT = PROJECT_ROOT / ".main_hub_jobs"
JOB_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]+$")
JOB_STATUSES = (
    "queued",
    "starting",
    "running",
    "cancelling",
    "succeeded",
    "failed",
    "canceled",
)
ACTIVE_JOB_STATUSES = {"starting", "running", "cancelling"}
TERMINAL_JOB_STATUSES = {"succeeded", "failed", "canceled"}
DEFAULT_MAX_WORKERS = 2
DEFAULT_NOTIFICATION_THRESHOLD_SECONDS = 60


@dataclass(frozen=True)
class PipelineJob:
    id: str
    run_name: str
    run_path: Path
    stages: tuple[str, ...]
    status: str
    queued_at: str
    started_at: str | None
    completed_at: str | None
    pid: int | None
    returncode: int | None
    current_stage: str | None
    completed_stages: tuple[str, ...]
    progress_percent: int
    log_path: Path
    duration_seconds: float | None
    notification_requested: bool
    notification_sent: bool
    error: str | None
    cancel_requested: bool

    @classmethod
    def from_mapping(cls, value: Mapping) -> "PipelineJob":
        stages = tuple(str(stage) for stage in value.get("stages", ()))
        completed = tuple(
            str(stage) for stage in value.get("completed_stages", ())
        )
        return cls(
            id=str(value["id"]),
            run_name=str(value["run_name"]),
            run_path=Path(value["run_path"]).expanduser().resolve(),
            stages=stages,
            status=str(value.get("status", "queued")),
            queued_at=str(value["queued_at"]),
            started_at=(
                str(value["started_at"]) if value.get("started_at") else None
            ),
            completed_at=(
                str(value["completed_at"])
                if value.get("completed_at")
                else None
            ),
            pid=int(value["pid"]) if value.get("pid") else None,
            returncode=(
                int(value["returncode"])
                if value.get("returncode") is not None
                else None
            ),
            current_stage=(
                str(value["current_stage"])
                if value.get("current_stage")
                else None
            ),
            completed_stages=completed,
            progress_percent=int(value.get("progress_percent", 0)),
            log_path=Path(value["log_path"]).expanduser().resolve(),
            duration_seconds=(
                float(value["duration_seconds"])
                if value.get("duration_seconds") is not None
                else None
            ),
            notification_requested=bool(
                value.get("notification_requested", True)
            ),
            notification_sent=bool(value.get("notification_sent", False)),
            error=str(value["error"]) if value.get("error") else None,
            cancel_requested=bool(value.get("cancel_requested", False)),
        )

    def table_row(self) -> dict[str, object]:
        current = (
            STAGE_LABELS.get(self.current_stage, self.current_stage)
            if self.current_stage
            else "—"
        )
        stage_labels = " → ".join(
            STAGE_LABELS.get(stage, stage) for stage in self.stages
        )
        duration = (
            f"{self.duration_seconds:.1f} s"
            if self.duration_seconds is not None
            else "—"
        )
        return {
            "Attempt": self.id,
            "Run": self.run_name,
            "Status": self.status.capitalize(),
            "Progress": f"{self.progress_percent}%",
            "Current stage": current,
            "Plan": stage_labels,
            "Queued": self.queued_at,
            "Duration": duration,
        }


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _job_path(job_id: str, job_root: str | Path = JOB_ROOT) -> Path:
    if not JOB_ID_PATTERN.fullmatch(job_id):
        raise ValueError(f"Invalid job id: {job_id!r}")
    return Path(job_root).expanduser().resolve() / f"{job_id}.json"


def _log_path(job_id: str, job_root: str | Path = JOB_ROOT) -> Path:
    if not JOB_ID_PATTERN.fullmatch(job_id):
        raise ValueError(f"Invalid job id: {job_id!r}")
    return Path(job_root).expanduser().resolve() / f"{job_id}.log"


def _atomic_write_json(path: Path, value: Mapping) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.stem}.",
        suffix=".json",
        dir=path.parent,
        text=True,
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(value, handle, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _read_job_mapping(
    job_id: str,
    *,
    job_root: str | Path = JOB_ROOT,
) -> dict:
    path = _job_path(job_id, job_root)
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise FileNotFoundError(f"Pipeline job not found: {job_id}") from None
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid pipeline job record: {path}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"Invalid pipeline job record: {path}")
    return value


def update_pipeline_job(
    job_id: str,
    update: Mapping | Callable[[dict], Mapping | None],
    *,
    job_root: str | Path = JOB_ROOT,
) -> PipelineJob:
    root = Path(job_root).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    lock_path = root / f"{job_id}.lock"
    with lock_path.open("a+", encoding="utf-8") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        value = _read_job_mapping(job_id, job_root=root)
        if callable(update):
            replacement = update(dict(value))
            if replacement is not None:
                value = dict(replacement)
        else:
            value.update(update)
        _atomic_write_json(_job_path(job_id, root), value)
        fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
    return PipelineJob.from_mapping(value)


def get_pipeline_job(
    job_id: str,
    *,
    job_root: str | Path = JOB_ROOT,
) -> PipelineJob:
    return PipelineJob.from_mapping(
        _read_job_mapping(job_id, job_root=job_root)
    )


def list_pipeline_jobs(
    *,
    query: str = "",
    status: str | None = None,
    run_name: str | None = None,
    limit: int = 200,
    job_root: str | Path = JOB_ROOT,
) -> tuple[PipelineJob, ...]:
    root = Path(job_root).expanduser().resolve()
    if not root.is_dir():
        return ()
    normalized_query = query.strip().casefold()
    jobs = []
    for path in root.glob("*.json"):
        try:
            job = PipelineJob.from_mapping(
                json.loads(path.read_text(encoding="utf-8"))
            )
        except (OSError, ValueError, KeyError, json.JSONDecodeError):
            continue
        if status and status != "all" and job.status != status:
            continue
        if run_name and job.run_name != run_name:
            continue
        if normalized_query:
            metadata = " ".join(
                (
                    job.id,
                    job.run_name,
                    job.status,
                    " ".join(job.stages),
                    job.error or "",
                )
            ).casefold()
            log_text = ""
            try:
                log_text = job.log_path.read_text(
                    encoding="utf-8",
                    errors="replace",
                ).casefold()
            except OSError:
                pass
            if normalized_query not in metadata and normalized_query not in log_text:
                continue
        jobs.append(job)
    jobs.sort(key=lambda job: (job.queued_at, job.id), reverse=True)
    return tuple(jobs[: max(1, int(limit))])


def read_pipeline_job_log(
    job_id: str,
    *,
    max_chars: int = 100_000,
    job_root: str | Path = JOB_ROOT,
) -> str:
    job = get_pipeline_job(job_id, job_root=job_root)
    try:
        text = job.log_path.read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return "(Log has not been created yet.)"
    if len(text) <= max_chars:
        return text
    return (
        f"(Showing the last {max_chars:,} characters.)\n\n"
        + text[-max_chars:]
    )


def _scheduler_command(
    *,
    job_root: str | Path,
    max_workers: int,
    python_executable: str | Path,
) -> tuple[str, ...]:
    return (
        str(python_executable),
        "-m",
        "functions.main_hub.job_worker",
        "--scheduler",
        "--job-root",
        str(Path(job_root).expanduser().resolve()),
        "--max-workers",
        str(max(1, int(max_workers))),
    )


def start_job_scheduler(
    *,
    job_root: str | Path = JOB_ROOT,
    max_workers: int = DEFAULT_MAX_WORKERS,
    python_executable: str | Path = sys.executable,
    project_root: str | Path = PROJECT_ROOT,
) -> int:
    root = Path(job_root).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    process = subprocess.Popen(
        _scheduler_command(
            job_root=root,
            max_workers=max_workers,
            python_executable=python_executable,
        ),
        cwd=str(Path(project_root).expanduser().resolve()),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
        close_fds=True,
    )
    return process.pid


def enqueue_pipeline_job(
    run: RunRecord | str | Path,
    *,
    stages: Iterable[str],
    stdin_text: str | None = None,
    source_files: Iterable[str | Path] = (),
    copy_sources: bool = False,
    config_text: str | None = None,
    change_provenance: Mapping[str, object] | None = None,
    restore_version_id: str | None = None,
    notify_when_complete: bool = True,
    notification_threshold_seconds: int = DEFAULT_NOTIFICATION_THRESHOLD_SECONDS,
    job_root: str | Path = JOB_ROOT,
    python_executable: str | Path = sys.executable,
    project_root: str | Path = PROJECT_ROOT,
    start_scheduler: bool = True,
    max_workers: int = DEFAULT_MAX_WORKERS,
) -> PipelineJob:
    record = run if isinstance(run, RunRecord) else describe_run(run)
    selected = tuple(dict.fromkeys(str(stage) for stage in stages))
    if not selected:
        raise ValueError("Queue at least one pipeline stage.")
    unknown = set(selected) - set(PIPELINE_STAGES)
    if unknown:
        raise ValueError(f"Unknown pipeline stages: {sorted(unknown)}")
    sources = tuple(
        str(Path(source).expanduser().resolve()) for source in source_files
    )
    if copy_sources and not sources:
        raise ValueError("Cannot copy source files when none were selected.")
    if config_text is not None and "plotting" not in selected:
        raise ValueError(
            "A queued plotting configuration requires the plotting stage."
        )
    if restore_version_id is not None and config_text is not None:
        raise ValueError(
            "A job cannot restore a plot version and apply a new configuration."
        )
    if restore_version_id is not None and "reporting" not in selected:
        raise ValueError("Restoring a plot version requires the reporting stage.")

    root = Path(job_root).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().astimezone().strftime("%Y%m%d-%H%M%S")
    job_id = f"{timestamp}-{uuid.uuid4().hex[:8]}"
    log_path = _log_path(job_id, root)
    value = {
        "id": job_id,
        "run_name": record.name,
        "run_path": str(record.path),
        "stages": list(selected),
        "stdin_text": stdin_text,
        "source_files": list(sources),
        "copy_sources": bool(copy_sources),
        "prepared_sources": [],
        "config_text": config_text,
        "change_provenance": dict(change_provenance or {}),
        "restore_version_id": restore_version_id,
        "rollback_version_id": None,
        "restored_version_id": None,
        "status": "queued",
        "queued_at": _now(),
        "started_at": None,
        "completed_at": None,
        "pid": None,
        "returncode": None,
        "current_stage": None,
        "completed_stages": [],
        "progress_percent": 0,
        "stage_events": [],
        "log_path": str(log_path),
        "duration_seconds": None,
        "notification_requested": bool(notify_when_complete),
        "notification_threshold_seconds": max(
            0,
            int(notification_threshold_seconds),
        ),
        "notification_sent": False,
        "cancel_requested": False,
        "error": None,
        "python_executable": str(python_executable),
        "project_root": str(Path(project_root).expanduser().resolve()),
    }
    _atomic_write_json(_job_path(job_id, root), value)
    log_path.write_text(
        (
            f"job_id: {job_id}\n"
            f"run: {record.name}\n"
            f"queued_at: {value['queued_at']}\n"
            f"stages: {' '.join(selected)}\n\n"
            + (
                f"change_provenance: {json.dumps(value['change_provenance'], sort_keys=True)}\n\n"
                if value["change_provenance"]
                else ""
            )
        ),
        encoding="utf-8",
    )
    if start_scheduler:
        start_job_scheduler(
            job_root=root,
            max_workers=max_workers,
            python_executable=python_executable,
            project_root=project_root,
        )
    return PipelineJob.from_mapping(value)


def _process_exists(pid: int | None) -> bool:
    if not pid or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def cancel_pipeline_job(
    job_id: str,
    *,
    job_root: str | Path = JOB_ROOT,
) -> PipelineJob:
    job = get_pipeline_job(job_id, job_root=job_root)
    if job.status in TERMINAL_JOB_STATUSES:
        return job
    if job.status == "queued":
        return update_pipeline_job(
            job_id,
            {
                "status": "canceled",
                "cancel_requested": True,
                "completed_at": _now(),
                "current_stage": None,
            },
            job_root=job_root,
        )

    updated = update_pipeline_job(
        job_id,
        {
            "status": "cancelling",
            "cancel_requested": True,
        },
        job_root=job_root,
    )
    if _process_exists(updated.pid):
        try:
            os.killpg(os.getpgid(updated.pid), signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            pass
    return updated


def claim_pipeline_job(
    job_id: str,
    *,
    scheduler_pid: int,
    job_root: str | Path = JOB_ROOT,
) -> PipelineJob | None:
    claimed = False

    def _claim(value: dict) -> dict:
        nonlocal claimed
        if value.get("status") != "queued":
            return value
        claimed = True
        value["status"] = "starting"
        value["scheduler_pid"] = scheduler_pid
        return value

    job = update_pipeline_job(job_id, _claim, job_root=job_root)
    return job if claimed else None


def reconcile_pipeline_jobs(
    *,
    job_root: str | Path = JOB_ROOT,
) -> tuple[PipelineJob, ...]:
    reconciled = []
    for job in list_pipeline_jobs(job_root=job_root, limit=10_000):
        if job.status not in ACTIVE_JOB_STATUSES:
            continue
        if _process_exists(job.pid):
            continue
        terminal_status = "canceled" if job.cancel_requested else "failed"
        reconciled.append(
            update_pipeline_job(
                job.id,
                {
                    "status": terminal_status,
                    "completed_at": _now(),
                    "current_stage": None,
                    "error": (
                        job.error
                        or (
                            "Worker exited before recording completion."
                            if terminal_status == "failed"
                            else None
                        )
                    ),
                },
                job_root=job_root,
            )
        )
    return tuple(reconciled)
