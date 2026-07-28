#!/usr/bin/env python3
"""Scheduler and worker entry points for persistent main-hub pipeline jobs."""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from .controller import build_pipeline_stdin, copy_source_files, run_pipeline
from .job_manager import (
    ACTIVE_JOB_STATUSES,
    JOB_ROOT,
    TERMINAL_JOB_STATUSES,
    claim_pipeline_job,
    get_pipeline_job,
    list_pipeline_jobs,
    reconcile_pipeline_jobs,
    update_pipeline_job,
)
from .plot_workspace import (
    remove_recorded_plot_artifacts,
    restore_plot_version,
    snapshot_plot_version,
    validate_queued_plot_config,
    write_config_atomic,
)


EVENT_PREFIX = "MAIN_HUB_EVENT "


class JobCanceled(Exception):
    """Raised inside a worker after a cancellation signal."""


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _parse_event(line: str) -> dict | None:
    if not line.startswith(EVENT_PREFIX):
        return None
    try:
        value = json.loads(line[len(EVENT_PREFIX) :])
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def _append_log(path: Path, line: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(line)
        if not line.endswith("\n"):
            handle.write("\n")
        handle.flush()


def _update_progress(job_id: str, event: dict, job_root: Path) -> None:
    def _apply(value: dict) -> dict:
        events = value.setdefault("stage_events", [])
        events.append(event)
        event_name = event.get("event")
        stage = event.get("stage")
        if event_name == "stage_started" and stage:
            value["current_stage"] = stage
        elif event_name == "stage_completed" and stage:
            completed = value.setdefault("completed_stages", [])
            if stage not in completed:
                completed.append(stage)
            value["current_stage"] = None
        total = max(1, len(value.get("stages", [])))
        value["progress_percent"] = round(
            100 * len(value.get("completed_stages", [])) / total
        )
        return value

    update_pipeline_job(job_id, _apply, job_root=job_root)


def _send_completion_notification(job, status: str) -> bool:
    if not job.notification_requested:
        return False
    threshold = 60
    try:
        raw = json.loads(
            (job.log_path.parent / f"{job.id}.json").read_text(encoding="utf-8")
        )
        threshold = int(raw.get("notification_threshold_seconds", 60))
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        pass
    if (job.duration_seconds or 0) < threshold:
        return False
    if sys.platform != "darwin":
        return False
    title = "Experiment pipeline finished"
    message = f"{job.run_name}: {status}"
    script = (
        f"display notification {json.dumps(message)} "
        f"with title {json.dumps(title)}"
    )
    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def execute_job(job_id: str, job_root: Path) -> int:
    job = get_pipeline_job(job_id, job_root=job_root)
    if job.status in TERMINAL_JOB_STATUSES or job.cancel_requested:
        return 0
    started_clock = time.perf_counter()
    worker_pid = os.getpid()
    update_pipeline_job(
        job_id,
        {
            "status": "running",
            "pid": worker_pid,
            "started_at": _now(),
            "error": None,
        },
        job_root=job_root,
    )

    def _cancel(_signum, _frame):
        raise JobCanceled()

    signal.signal(signal.SIGTERM, _cancel)
    signal.signal(signal.SIGINT, _cancel)
    latest = get_pipeline_job(job_id, job_root=job_root)
    raw = json.loads(
        (job_root / f"{job_id}.json").read_text(encoding="utf-8")
    )
    _append_log(
        latest.log_path,
        f"started_at: {_now()}\nworker_pid: {worker_pid}\n\n",
    )

    def _on_output(line: str) -> None:
        _append_log(latest.log_path, line)
        event = _parse_event(line)
        if event is not None:
            _update_progress(job_id, event, job_root)

    rollback_version_id = None

    def _restore_rollback() -> None:
        if rollback_version_id is None:
            return
        restored = restore_plot_version(
            latest.run_path,
            rollback_version_id,
            experiment_root=latest.run_path.parent,
        )
        _append_log(
            latest.log_path,
            f"rolled_back_to: {restored.id}\n",
        )

    try:
        stdin_text = raw.get("stdin_text")
        source_files = tuple(
            Path(source).expanduser().resolve()
            for source in raw.get("source_files", ())
        )
        if "data_import" in latest.stages and source_files:
            prepared_sources = (
                copy_source_files(
                    latest.run_path,
                    source_files,
                    overwrite=True,
                )
                if raw.get("copy_sources")
                else source_files
            )
            stdin_text = build_pipeline_stdin(
                latest.run_path,
                prepared_sources[0],
                prepared_sources[1] if len(prepared_sources) > 1 else None,
            )
            update_pipeline_job(
                job_id,
                {
                    "prepared_sources": [
                        str(source) for source in prepared_sources
                    ],
                    "stdin_text": stdin_text,
                },
                job_root=job_root,
            )
            _append_log(
                latest.log_path,
                "prepared_sources: "
                + ", ".join(str(source) for source in prepared_sources)
                + "\n\n",
            )

        config_text = raw.get("config_text")
        restore_version_id = raw.get("restore_version_id")
        if config_text is not None or restore_version_id is not None:
            rollback_version_id = f"before-{job_id}"
            snapshot = snapshot_plot_version(
                latest.run_path,
                rollback_version_id,
                reason=(
                    f"Before restoring {restore_version_id}"
                    if restore_version_id
                    else "Before interactive plotting rerun"
                ),
                job_id=job_id,
                experiment_root=latest.run_path.parent,
            )
            update_pipeline_job(
                job_id,
                {"rollback_version_id": snapshot.id},
                job_root=job_root,
            )
            _append_log(
                latest.log_path,
                f"plot_snapshot: {snapshot.id}\n",
            )
            if restore_version_id is not None:
                restored = restore_plot_version(
                    latest.run_path,
                    str(restore_version_id),
                    experiment_root=latest.run_path.parent,
                )
                update_pipeline_job(
                    job_id,
                    {"restored_version_id": restored.id},
                    job_root=job_root,
                )
                _append_log(
                    latest.log_path,
                    f"restored_plot_version: {restored.id}\n\n",
                )
            else:
                validate_queued_plot_config(latest.run_path, str(config_text))
                removed_artifacts = remove_recorded_plot_artifacts(
                    latest.run_path
                )
                if removed_artifacts:
                    _append_log(
                        latest.log_path,
                        (
                            "removed_previous_plot_artifacts: "
                            f"{len(removed_artifacts)}\n"
                        ),
                    )
                config_path = write_config_atomic(
                    latest.run_path,
                    str(config_text),
                )
                _append_log(
                    latest.log_path,
                    f"applied_plot_config: {config_path}\n\n",
                )

        result = run_pipeline(
            latest.run_path,
            stages=latest.stages,
            stdin_text=stdin_text,
            on_output=_on_output,
            python_executable=raw.get("python_executable", sys.executable),
            project_root=raw.get("project_root", Path.cwd()),
        )
        duration = round(time.perf_counter() - started_clock, 3)
        current = get_pipeline_job(job_id, job_root=job_root)
        status = (
            "canceled"
            if current.cancel_requested
            else ("succeeded" if result.succeeded else "failed")
        )
        if status != "succeeded":
            _restore_rollback()
        update = {
            "status": status,
            "completed_at": _now(),
            "duration_seconds": duration,
            "returncode": result.returncode,
            "current_stage": None,
            "progress_percent": 100 if result.succeeded else current.progress_percent,
            "error": (
                None
                if result.succeeded
                else f"Pipeline exited with code {result.returncode}."
            ),
        }
        finished = update_pipeline_job(
            job_id,
            update,
            job_root=job_root,
        )
        sent = _send_completion_notification(finished, status)
        if sent:
            update_pipeline_job(
                job_id,
                {"notification_sent": True},
                job_root=job_root,
            )
        _append_log(
            latest.log_path,
            (
                f"\ncompleted_at: {update['completed_at']}\n"
                f"status: {status}\n"
                f"returncode: {result.returncode}\n"
                f"duration_seconds: {duration}\n"
            ),
        )
        return result.returncode
    except JobCanceled:
        duration = round(time.perf_counter() - started_clock, 3)
        try:
            _restore_rollback()
        except BaseException as rollback_exc:
            _append_log(
                latest.log_path,
                (
                    "rollback_error: "
                    f"{type(rollback_exc).__name__}: {rollback_exc}\n"
                ),
            )
        finished = update_pipeline_job(
            job_id,
            {
                "status": "canceled",
                "cancel_requested": True,
                "completed_at": _now(),
                "duration_seconds": duration,
                "current_stage": None,
                "error": None,
            },
            job_root=job_root,
        )
        sent = _send_completion_notification(finished, "canceled")
        if sent:
            update_pipeline_job(
                job_id,
                {"notification_sent": True},
                job_root=job_root,
            )
        _append_log(
            latest.log_path,
            f"\nstatus: canceled\nduration_seconds: {duration}\n",
        )
        return 130
    except BaseException as exc:
        duration = round(time.perf_counter() - started_clock, 3)
        rollback_error = None
        try:
            _restore_rollback()
        except BaseException as rollback_exc:
            rollback_error = (
                f"{type(rollback_exc).__name__}: {rollback_exc}"
            )
            _append_log(
                latest.log_path,
                f"rollback_error: {rollback_error}\n",
            )
        finished = update_pipeline_job(
            job_id,
            {
                "status": "failed",
                "completed_at": _now(),
                "duration_seconds": duration,
                "current_stage": None,
                "error": (
                    f"{type(exc).__name__}: {exc}"
                    + (
                        f"; rollback failed: {rollback_error}"
                        if rollback_error
                        else ""
                    )
                ),
            },
            job_root=job_root,
        )
        sent = _send_completion_notification(finished, "failed")
        if sent:
            update_pipeline_job(
                job_id,
                {"notification_sent": True},
                job_root=job_root,
            )
        _append_log(
            latest.log_path,
            f"\nstatus: failed\nerror: {type(exc).__name__}: {exc}\n",
        )
        return 1


def _worker_command(job_id: str, job_root: Path, python: str) -> tuple[str, ...]:
    return (
        python,
        "-m",
        "functions.main_hub.job_worker",
        "--execute",
        job_id,
        "--job-root",
        str(job_root),
    )


def run_scheduler(job_root: Path, max_workers: int) -> int:
    job_root.mkdir(parents=True, exist_ok=True)
    scheduler_lock_path = job_root / ".scheduler.lock"
    with scheduler_lock_path.open("a+", encoding="utf-8") as scheduler_lock:
        try:
            fcntl.flock(
                scheduler_lock.fileno(),
                fcntl.LOCK_EX | fcntl.LOCK_NB,
            )
        except BlockingIOError:
            return 0
        idle_cycles = 0
        while True:
            reconcile_pipeline_jobs(job_root=job_root)
            jobs = list_pipeline_jobs(job_root=job_root, limit=10_000)
            active = [
                job for job in jobs if job.status in ACTIVE_JOB_STATUSES
            ]
            active_runs = {job.run_path for job in active}
            queued = [
                job
                for job in reversed(jobs)
                if job.status == "queued" and job.run_path not in active_runs
            ]
            capacity = max(0, max_workers - len(active))
            launched = 0
            for job in queued:
                if launched >= capacity:
                    break
                if job.run_path in active_runs:
                    continue
                claimed = claim_pipeline_job(
                    job.id,
                    scheduler_pid=os.getpid(),
                    job_root=job_root,
                )
                if claimed is None:
                    continue
                raw = json.loads(
                    (job_root / f"{job.id}.json").read_text(encoding="utf-8")
                )
                try:
                    process = subprocess.Popen(
                        _worker_command(
                            job.id,
                            job_root,
                            raw.get("python_executable", sys.executable),
                        ),
                        cwd=raw.get("project_root", str(Path.cwd())),
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        start_new_session=True,
                        close_fds=True,
                    )
                except OSError as exc:
                    update_pipeline_job(
                        job.id,
                        {
                            "status": "failed",
                            "completed_at": _now(),
                            "error": f"Could not launch worker: {exc}",
                        },
                        job_root=job_root,
                    )
                    continue
                update_pipeline_job(
                    job.id,
                    {"pid": process.pid},
                    job_root=job_root,
                )
                active_runs.add(job.run_path)
                launched += 1

            jobs = list_pipeline_jobs(job_root=job_root, limit=10_000)
            has_work = any(
                job.status == "queued" or job.status in ACTIVE_JOB_STATUSES
                for job in jobs
            )
            if has_work or launched:
                idle_cycles = 0
            else:
                idle_cycles += 1
                if idle_cycles >= 4:
                    return 0
            time.sleep(0.5)


def main() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--scheduler", action="store_true")
    mode.add_argument("--execute")
    parser.add_argument("--job-root", default=str(JOB_ROOT))
    parser.add_argument("--max-workers", type=int, default=2)
    args = parser.parse_args()
    root = Path(args.job_root).expanduser().resolve()
    if args.scheduler:
        return run_scheduler(root, max(1, args.max_workers))
    return execute_job(args.execute, root)


if __name__ == "__main__":
    raise SystemExit(main())
