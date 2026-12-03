#!/usr/bin/env python3
"""Dependency and persisted-state helpers for selective pipeline execution."""

from __future__ import annotations

import hashlib
import json
import os
import pickle
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable, Mapping


PIPELINE_STAGES = (
    "data_import",
    "df_transform",
    "data_analysis",
    "plotting",
    "reporting",
)
STAGE_LABELS = {
    "data_import": "Import",
    "df_transform": "Transform",
    "data_analysis": "Analysis",
    "plotting": "Plotting",
    "reporting": "Reporting",
}
RERUN_DOWNSTREAM = {
    "data_import": ("df_transform", "data_analysis", "plotting", "reporting"),
    "df_transform": ("data_analysis", "plotting", "reporting"),
    "data_analysis": ("reporting",),
    "plotting": ("reporting",),
    "reporting": (),
}
EXECUTION_DEPENDENCIES = {
    "data_import": (),
    "df_transform": ("data_import",),
    "data_analysis": ("df_transform",),
    "plotting": ("df_transform",),
    # Reporting is artifact-driven and remains directly runnable.
    "reporting": (),
}
STATE_VERSION = 1
STATE_NAME = ".pipeline_state.json"
CACHE_FOLDER_NAME = ".pipeline_cache"
IMPORT_CACHE_NAME = "import_state.pkl"
TRANSFORM_CACHE_NAME = "transform_state.pkl"


@dataclass(frozen=True)
class PipelineStageStatus:
    name: str
    label: str
    configured: bool
    completed: bool
    stale: bool
    ready: bool
    reason: str
    completed_at: str | None

    @property
    def state(self) -> str:
        if not self.configured:
            return "Disabled"
        if not self.ready and not self.completed:
            return "Blocked"
        if not self.completed:
            return "Not run"
        if self.stale:
            return "Needs rerun"
        return "Current"

    def table_row(self) -> dict[str, str]:
        return {
            "Stage": self.label,
            "State": self.state,
            "Ready": "Yes" if self.ready else "No",
            "Reason": self.reason,
            "Last successful run": self.completed_at or "—",
        }


def state_path(experiment_path: str | Path) -> Path:
    return Path(experiment_path).expanduser().resolve() / "results" / STATE_NAME


def cache_path(experiment_path: str | Path, stage: str) -> Path:
    root = (
        Path(experiment_path).expanduser().resolve()
        / "results"
        / CACHE_FOLDER_NAME
    )
    if stage == "data_import":
        return root / IMPORT_CACHE_NAME
    if stage == "df_transform":
        return root / TRANSFORM_CACHE_NAME
    raise ValueError(f"Stage {stage!r} has no persisted runtime cache.")


def load_pipeline_state(experiment_path: str | Path) -> dict:
    path = state_path(experiment_path)
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"version": STATE_VERSION, "stages": {}}
    if not isinstance(loaded, dict) or not isinstance(loaded.get("stages"), dict):
        return {"version": STATE_VERSION, "stages": {}}
    return loaded


def save_pipeline_state(experiment_path: str | Path, state: Mapping) -> Path:
    path = state_path(experiment_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=".pipeline_state.",
        suffix=".json",
        dir=path.parent,
        text=True,
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(state, handle, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return path.resolve()


def save_stage_cache(
    experiment_path: str | Path,
    stage: str,
    payload: object,
) -> Path:
    path = cache_path(experiment_path, stage)
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{stage}.",
        suffix=".pkl",
        dir=path.parent,
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            pickle.dump(payload, handle, protocol=pickle.HIGHEST_PROTOCOL)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return path.resolve()


def load_stage_cache(experiment_path: str | Path, stage: str) -> object:
    path = cache_path(experiment_path, stage)
    if not path.is_file():
        raise FileNotFoundError(
            f"{STAGE_LABELS[stage]} requires its upstream cache: {path}"
        )
    with path.open("rb") as handle:
        return pickle.load(handle)


def configured_stage(config: Mapping, stage: str) -> bool:
    if stage == "data_analysis":
        section = config.get(stage, {})
        return isinstance(section, dict) and bool(section.get("enabled", False))
    if stage == "reporting":
        section = config.get(stage, {})
        return not isinstance(section, dict) or bool(section.get("enabled", True))
    return isinstance(config.get(stage), dict)


def normalize_stages(
    stages: Iterable[str] | None,
    config: Mapping,
) -> tuple[str, ...]:
    if stages is None:
        return tuple(
            stage for stage in PIPELINE_STAGES if configured_stage(config, stage)
        )
    requested = tuple(dict.fromkeys(str(stage) for stage in stages))
    unknown = set(requested) - set(PIPELINE_STAGES)
    if unknown:
        raise ValueError(f"Unknown pipeline stages: {sorted(unknown)}")
    requested_set = set(requested)
    return tuple(stage for stage in PIPELINE_STAGES if stage in requested_set)


def planned_stages(
    stage: str,
    *,
    include_downstream: bool,
    config: Mapping,
) -> tuple[str, ...]:
    if stage not in PIPELINE_STAGES:
        raise ValueError(f"Unknown pipeline stage: {stage}")
    requested = {stage}
    if include_downstream:
        requested.update(RERUN_DOWNSTREAM[stage])
    return tuple(
        candidate
        for candidate in PIPELINE_STAGES
        if candidate in requested
        and (candidate == stage or configured_stage(config, candidate))
    )


def _json_fingerprint(payload: object) -> str:
    encoded = json.dumps(
        payload,
        sort_keys=True,
        default=str,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _file_signatures(paths: Iterable[Path], root: Path) -> list[dict[str, object]]:
    signatures = []
    for path in sorted(paths, key=lambda item: str(item).casefold()):
        if not path.is_file():
            continue
        stat = path.stat()
        try:
            label = str(path.relative_to(root))
        except ValueError:
            label = str(path)
        signatures.append(
            {
                "path": label,
                "size": stat.st_size,
                "modified_ns": stat.st_mtime_ns,
            }
        )
    return signatures


def stage_input_fingerprint(
    experiment_path: str | Path,
    config: Mapping,
    stage: str,
    state: Mapping,
) -> str:
    run_path = Path(experiment_path).expanduser().resolve()
    stages = state.get("stages", {}) if isinstance(state, Mapping) else {}

    def completion(name: str) -> str | None:
        entry = stages.get(name, {}) if isinstance(stages, Mapping) else {}
        return (
            str(entry.get("completion_signature"))
            if isinstance(entry, Mapping) and entry.get("completion_signature")
            else None
        )

    if stage == "data_import":
        raw_files = (
            tuple((run_path / "raw_data").glob("*.xlsx"))
            if (run_path / "raw_data").is_dir()
            else ()
        )
        payload = {
            "plate_mapping_revision": 1,
            "data_file": config.get("data_file"),
            "config": config.get("data_import"),
            "inputs": _file_signatures(
                (
                    *raw_files,
                    run_path / "template.xlsx",
                    run_path / "plate_setup.xlsx",
                    run_path / "gen_template_info.yaml",
                ),
                run_path,
            ),
        }
    elif stage == "df_transform":
        payload = {
            "config": config.get("df_transform"),
            "data_import": completion("data_import"),
        }
    elif stage == "data_analysis":
        payload = {
            "config": config.get("data_analysis"),
            "df_transform": completion("df_transform"),
        }
    elif stage == "plotting":
        payload = {
            "config": config.get("plotting"),
            "transform_plotting_params": config.get("df_transform"),
            "df_transform": completion("df_transform"),
        }
    elif stage == "reporting":
        payload = {
            "config": config.get("reporting"),
            "df_transform": completion("df_transform"),
            "data_analysis": completion("data_analysis"),
            "plotting": completion("plotting"),
        }
    else:
        raise ValueError(f"Unknown pipeline stage: {stage}")
    return _json_fingerprint(payload)


def record_stage_success(
    experiment_path: str | Path,
    config: Mapping,
    state: dict,
    stage: str,
    *,
    artifacts: Iterable[str | Path] = (),
) -> dict:
    run_path = Path(experiment_path).expanduser().resolve()
    input_fingerprint = stage_input_fingerprint(run_path, config, stage, state)
    completed_at = datetime.now().astimezone().isoformat(timespec="seconds")
    completion_signature = _json_fingerprint(
        {
            "stage": stage,
            "input": input_fingerprint,
            "completed_at": completed_at,
            "nonce": datetime.now().timestamp(),
        }
    )
    relative_artifacts = []
    for artifact in artifacts:
        path = Path(artifact).expanduser().resolve()
        try:
            relative_artifacts.append(str(path.relative_to(run_path)))
        except ValueError:
            relative_artifacts.append(str(path))
    state.setdefault("stages", {})[stage] = {
        "completed_at": completed_at,
        "input_fingerprint": input_fingerprint,
        "completion_signature": completion_signature,
        "artifacts": sorted(set(relative_artifacts)),
    }
    state["version"] = STATE_VERSION
    state["updated_at"] = completed_at
    save_pipeline_state(run_path, state)
    return state


def _entry_artifacts_exist(run_path: Path, entry: Mapping) -> bool:
    artifacts = entry.get("artifacts", [])
    if not isinstance(artifacts, list) or not artifacts:
        return False
    return all(
        (
            Path(value).expanduser()
            if Path(value).is_absolute()
            else run_path / str(value)
        ).is_file()
        for value in artifacts
    )


def inspect_pipeline_stages(
    experiment_path: str | Path,
    config: Mapping,
    *,
    minimum_raw_files: int = 1,
    pending_raw_file_count: int = 0,
) -> tuple[PipelineStageStatus, ...]:
    run_path = Path(experiment_path).expanduser().resolve()
    state = load_pipeline_state(run_path)
    state_stages = state.get("stages", {})
    raw_count = len(
        [
            path
            for path in (run_path / "raw_data").glob("*.xlsx")
            if path.is_file() and not path.name.startswith(("~$", "."))
        ]
    )
    # The main hub copies selected Drive workbooks into raw_data immediately
    # before it starts Import. Count those queued files for preflight only;
    # master_main.py still validates the copied workbooks at execution time.
    available_raw_count = max(raw_count, max(0, int(pending_raw_file_count)))
    prerequisite_ok = {
        "data_import": (
            (run_path / "master_config.yaml").is_file()
            and (run_path / "template.xlsx").is_file()
            and available_raw_count >= minimum_raw_files
        ),
        "df_transform": cache_path(run_path, "data_import").is_file(),
        "data_analysis": cache_path(run_path, "df_transform").is_file(),
        "plotting": cache_path(run_path, "df_transform").is_file(),
        "reporting": (run_path / "master_config.yaml").is_file(),
    }
    missing_reasons = {
        "data_import": (
            f"Needs configuration, template, and {minimum_raw_files} raw workbook(s)."
        ),
        "df_transform": "Run Import successfully to create its reusable cache.",
        "data_analysis": "Run Transform successfully to create its reusable cache.",
        "plotting": "Run Transform successfully to create its reusable cache.",
        "reporting": "Needs master_config.yaml.",
    }

    direct_stale: dict[str, bool] = {}
    completed: dict[str, bool] = {}
    artifact_ok: dict[str, bool] = {}
    for stage in PIPELINE_STAGES:
        entry = (
            state_stages.get(stage, {})
            if isinstance(state_stages, Mapping)
            else {}
        )
        completed[stage] = isinstance(entry, Mapping) and bool(
            entry.get("completion_signature")
        )
        artifact_ok[stage] = completed[stage] and _entry_artifacts_exist(
            run_path,
            entry,
        )
        current_fingerprint = stage_input_fingerprint(
            run_path,
            config,
            stage,
            state,
        )
        direct_stale[stage] = (
            configured_stage(config, stage)
            and (
                not completed[stage]
                or not artifact_ok[stage]
                or entry.get("input_fingerprint") != current_fingerprint
            )
        )

    stale = dict(direct_stale)
    for stage in PIPELINE_STAGES:
        for upstream, downstream in RERUN_DOWNSTREAM.items():
            if (
                stage in downstream
                and configured_stage(config, upstream)
                and stale.get(upstream, False)
            ):
                stale[stage] = True

    statuses = []
    for stage in PIPELINE_STAGES:
        configured = configured_stage(config, stage)
        dependencies_current = all(
            not stale[dependency]
            for dependency in EXECUTION_DEPENDENCIES[stage]
            if configured_stage(config, dependency)
        )
        ready = prerequisite_ok[stage] and dependencies_current and configured
        if not configured:
            reason = "Disabled in master_config.yaml."
        elif not prerequisite_ok[stage]:
            reason = missing_reasons[stage]
        elif not dependencies_current:
            reason = "Required upstream stage is missing or needs rerun."
        elif not completed[stage]:
            reason = "Ready for its first selective run."
        elif stale[stage]:
            reason = "Inputs or configuration changed since the last successful run."
        else:
            reason = "Cached inputs and configuration are current."
        entry = (
            state_stages.get(stage, {})
            if isinstance(state_stages, Mapping)
            else {}
        )
        statuses.append(
            PipelineStageStatus(
                name=stage,
                label=STAGE_LABELS[stage],
                configured=configured,
                completed=completed[stage],
                stale=stale[stage],
                ready=ready,
                reason=reason,
                completed_at=(
                    str(entry.get("completed_at"))
                    if isinstance(entry, Mapping) and entry.get("completed_at")
                    else None
                ),
            )
        )
    return tuple(statuses)


def recommended_stages(
    statuses: Iterable[PipelineStageStatus],
    config: Mapping,
) -> tuple[str, ...]:
    status_by_name = {status.name: status for status in statuses}
    required = set()
    for stage in PIPELINE_STAGES:
        status = status_by_name[stage]
        if status.configured and status.stale:
            required.add(stage)
            required.update(
                downstream
                for downstream in RERUN_DOWNSTREAM[stage]
                if configured_stage(config, downstream)
            )
    return tuple(stage for stage in PIPELINE_STAGES if stage in required)


def validate_execution_plan(
    stages: Iterable[str],
    statuses: Iterable[PipelineStageStatus],
) -> None:
    requested = tuple(stages)
    requested_set = set(requested)
    status_by_name = {status.name: status for status in statuses}
    for stage in requested:
        status = status_by_name[stage]
        if not status.configured:
            raise ValueError(f"{status.label} is disabled in master_config.yaml.")
        dependencies_satisfied = all(
            dependency in requested_set
            or (
                status_by_name[dependency].completed
                and not status_by_name[dependency].stale
            )
            for dependency in EXECUTION_DEPENDENCIES[stage]
        )
        if not dependencies_satisfied:
            raise ValueError(
                f"{status.label} requires a current upstream cache or the "
                "upstream stage in the same execution plan."
            )
        if stage == "data_import" and not status.ready:
            raise ValueError(status.reason)
