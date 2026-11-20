"""Validation and request preparation for main-hub pipeline submissions."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Any, Sequence


@dataclass(frozen=True)
class PipelineSubmissionRequest:
    run: Any
    stages: tuple[str, ...]
    source_files: tuple[Path, ...]
    copy_sources: bool


def default_pipeline_sources(
    run: Any, drive_files: Sequence[Path], raw_files: Sequence[Path],
) -> tuple[Path | None, Path | None]:
    """Prefer matching Drive files and assign two-source roles only with OD evidence."""
    if not run.requires_two_sources:
        candidates = drive_files or raw_files
        return (candidates[0] if candidates else None, None)
    candidates = drive_files if len(drive_files) >= 2 else raw_files
    primary = next((path for path in candidates if re.search(
        r"(?:^|[^a-z0-9])od(?:600|700)(?:[^a-z0-9]|$)", path.stem.casefold())), None)
    return (primary, next((path for path in candidates if path != primary), None)) if primary else (None, None)


def prepare_pipeline_submission(
    *,
    selected_run: Any,
    pipeline_plan: Any,
    confirmed: bool,
    primary_source: str | None,
    secondary_source: str | None,
    drive_source_files: Sequence[Path],
) -> PipelineSubmissionRequest:
    """Validate source roles and prepare one enqueue-ready pipeline request."""
    if selected_run is None:
        raise ValueError("Select an experiment before processing.")
    if not confirmed:
        raise ValueError("Confirm the run and source selection first.")
    if pipeline_plan is None or not pipeline_plan.ready:
        raise ValueError(
            pipeline_plan.reason
            if pipeline_plan is not None
            else "Build a valid pipeline execution plan first."
        )

    source_files: tuple[Path, ...] = ()
    copy_sources = False
    if "data_import" in pipeline_plan.stages:
        primary_path = (
            Path(primary_source).expanduser().resolve()
            if primary_source
            else None
        )
        secondary_path = (
            Path(secondary_source).expanduser().resolve()
            if secondary_source
            else None
        )
        drive_paths = {
            Path(path).expanduser().resolve()
            for path in drive_source_files
        }
        selected_drive_sources = tuple(
            path
            for path in (primary_path, secondary_path)
            if path in drive_paths
        )
        if selected_run.requires_two_sources and secondary_path is None:
            raise ValueError(
                f"{selected_run.import_module} needs both source roles."
            )
        if selected_drive_sources and (
            primary_path not in drive_paths
            or (
                secondary_path is not None
                and secondary_path not in drive_paths
            )
        ):
            raise ValueError(
                "Use either Drive sources or existing raw-data files, not both."
            )
        source_files = tuple(
            path
            for path in (primary_path, secondary_path)
            if path is not None
        )
        copy_sources = bool(selected_drive_sources)

    return PipelineSubmissionRequest(
        run=selected_run,
        stages=tuple(pipeline_plan.stages),
        source_files=source_files,
        copy_sources=copy_sources,
    )
