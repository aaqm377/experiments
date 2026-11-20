"""Setup-session lifecycle operations for the main hub."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .integrated_setup import (
    SetupDraft,
    create_setup_draft,
    load_existing_master_config,
    load_existing_setup_draft,
    remove_setup_plate,
    resize_setup_plates,
)
from .condition_planning import condition_plan_editor_rows, load_condition_plan_from_note
from .controller import EXPERIMENT_ROOT


@dataclass(frozen=True)
class SetupInitializationResult:
    draft: SetupDraft
    config_text: str
    condition_plan_rows: tuple[dict[str, str], ...]
    message: str


@dataclass(frozen=True)
class PlateResizeResult:
    draft: SetupDraft
    selected_plate: int
    message: str


@dataclass(frozen=True)
class SetupSaveSpec:
    master_config_text: str | None
    overwrite_existing: bool


def initialize_setup(
    *,
    mode: str,
    edit_source: str | None,
    proposal: Any,
    plate_format: int,
    plate_count: int,
    default_plate_type: str,
    experiment_root: Path | str = EXPERIMENT_ROOT,
) -> SetupInitializationResult:
    """Load an edit draft or create a new/clone draft."""
    if mode == "edit":
        if not edit_source:
            raise ValueError("Choose a current run to edit.")
        edit_path = Path(edit_source)
        draft = load_existing_setup_draft(edit_path, experiment_root=experiment_root)
        config_text = load_existing_master_config(edit_path, experiment_root=experiment_root)
    else:
        if proposal is None:
            raise ValueError(
                "Resolve the setup details before creating a draft."
            )
        draft = create_setup_draft(
            proposal,
            plate_format=int(plate_format),
            num_plates=int(plate_count),
            default_plate_type=default_plate_type,
        )
        config_text = ""
    source_path = draft.source_path
    note_path = source_path / f"{source_path.name}.md" if source_path else None
    persisted_plan = (
        load_condition_plan_from_note(note_path)
        if note_path is not None and note_path.is_file()
        else ()
    )
    return SetupInitializationResult(
        draft=draft,
        config_text=config_text,
        condition_plan_rows=tuple(condition_plan_editor_rows(persisted_plan)),
        message=(
            f"Loaded {draft.experiment_name} for "
            f"{'in-place editing' if draft.mode == 'edit' else 'setup'}."
        ),
    )


def add_setup_plate(
    draft: SetupDraft | None,
    *,
    plate_type: str,
) -> PlateResizeResult:
    """Append one blank plate and select it."""
    if draft is None:
        raise ValueError("Create or load a setup draft first.")
    updated = resize_setup_plates(
        draft,
        draft.num_plates + 1,
        default_plate_type=plate_type,
    )
    return PlateResizeResult(
        draft=updated,
        selected_plate=updated.num_plates,
        message=(
            f"Added blank Plate {updated.num_plates} "
            f"({updated.plate_types[-1]})."
        ),
    )


def remove_selected_setup_plate(
    draft: SetupDraft | None,
    *,
    plate: int,
) -> PlateResizeResult:
    """Remove one selected plate and choose the nearest retained plate."""
    if draft is None:
        raise ValueError("Create or load a setup draft first.")
    if draft.num_plates <= 1:
        raise ValueError("A layout must contain at least one plate.")
    removed = int(plate)
    updated = remove_setup_plate(draft, removed)
    return PlateResizeResult(
        draft=updated,
        selected_plate=min(removed, updated.num_plates),
        message=f"Removed Plate {removed}; later plates were renumbered.",
    )


def prepare_setup_save(
    *,
    draft: SetupDraft | None,
    workbook_preview: Any,
    confirmed: bool,
    overwrite_name: str,
    edit_config_draft: Any,
    edit_config_text: str,
    new_config_draft: Any = None,
    new_config_text: str = "",
) -> SetupSaveSpec:
    """Validate the reviewed preview and return save parameters."""
    if draft is None:
        raise ValueError("Create a setup draft first.")
    if workbook_preview is None:
        raise ValueError("Generate and review the workbook preview first.")
    if workbook_preview.draft_fingerprint != draft.fingerprint:
        raise ValueError(
            "The plate layout changed after preview. Generate a fresh "
            "workbook preview before saving."
        )
    if not confirmed:
        raise ValueError("Confirm the reviewed workbook preview first.")
    is_edit = draft.mode == "edit"
    if draft.mode == "new":
        if new_config_draft is None or not new_config_draft.valid:
            raise ValueError("Build and validate master_config.yaml before saving the run.")
    if is_edit:
        if overwrite_name.strip() != draft.experiment_name:
            raise ValueError(
                "Type the exact run name to authorize the overwrite."
            )
        if edit_config_draft is None:
            raise ValueError("Resolve the master_config.yaml syntax first.")
        if not edit_config_draft.valid:
            raise ValueError(
                "Resolve the master_config.yaml validation errors "
                "before overwriting the run."
            )
    return SetupSaveSpec(
        master_config_text=(
            edit_config_text if is_edit
            else new_config_text if draft.mode == "new" else None
        ),
        overwrite_existing=is_edit,
    )
