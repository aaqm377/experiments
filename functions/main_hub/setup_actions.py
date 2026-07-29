"""Typed plate-layout actions for the main hub's reactive setup shell."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from .integrated_setup import (
    BLANK_PRESET,
    SetupDraft,
    apply_well_values,
    build_layout_clipboard,
    clear_wells,
    paste_layout_clipboard,
    selected_well_targets,
    set_plate_type,
)


WellTarget = tuple[int, str]


@dataclass(frozen=True)
class ChangePlateTypeAction:
    plate: int
    plate_type: str
    selected_targets: tuple[WellTarget, ...]


@dataclass(frozen=True)
class ClearWellValuesAction:
    plate: int
    targets: tuple[WellTarget, ...]


@dataclass(frozen=True)
class ApplyWellValuesAction:
    plate: int
    targets: tuple[WellTarget, ...]
    preset: str
    checked_fields: tuple[str, ...]
    field_values: Mapping[str, object]


@dataclass(frozen=True)
class LayoutActionResult:
    draft: SetupDraft
    selected_wells: tuple[str, ...]
    message: str


@dataclass(frozen=True)
class ClipboardActionResult:
    clipboard: Mapping[str, object] | None
    draft: SetupDraft | None
    selected_wells: tuple[str, ...]
    message: str


def perform_layout_action(
    draft: SetupDraft | None,
    action: ChangePlateTypeAction | ClearWellValuesAction | ApplyWellValuesAction,
) -> LayoutActionResult:
    """Apply one validated layout action without mutating notebook state."""
    if draft is None:
        raise ValueError("Create a setup draft first.")
    if isinstance(action, ChangePlateTypeAction):
        updated = set_plate_type(
            draft,
            action.plate,
            action.plate_type,
        )
        return LayoutActionResult(
            draft=updated,
            selected_wells=tuple(
                well for _, well in action.selected_targets
            ),
            message=f"Updated plate {action.plate} to {action.plate_type}.",
        )
    if not action.targets:
        raise ValueError("Select at least one well.")
    if isinstance(action, ClearWellValuesAction):
        updated = clear_wells(draft, action.targets)
        verb = "Cleared"
    elif isinstance(action, ApplyWellValuesAction):
        if action.preset == "blank":
            values: Mapping[str, object] = BLANK_PRESET
        else:
            if not action.checked_fields:
                raise ValueError(
                    "Check at least one field to apply to the selected wells."
                )
            values = {
                field: (
                    int(action.field_values[field])
                    if field == "replicate"
                    else action.field_values[field]
                )
                for field in action.checked_fields
            }
        updated = apply_well_values(
            draft,
            action.targets,
            values,
        )
        verb = "Applied values to"
    else:
        raise TypeError(f"Unsupported layout action: {type(action).__name__}")
    return LayoutActionResult(
        draft=updated,
        selected_wells=tuple(well for _, well in action.targets),
        message=(
            f"{verb} {len(action.targets)} well(s) on plate {action.plate}."
        ),
    )


def perform_clipboard_action(
    draft: SetupDraft | None,
    *,
    action: str,
    selected_wells: tuple[str, ...],
    plate: int,
    clipboard: Mapping[str, object] | None,
) -> ClipboardActionResult:
    """Apply one keyboard copy/paste event without mutating notebook state."""
    if draft is None:
        raise ValueError("Create a setup draft first.")
    targets = selected_well_targets(
        selected_wells,
        plate=int(plate),
        plate_format=draft.plate_format,
    )
    if action == "copy":
        if not targets:
            raise ValueError("Select at least one well to copy.")
        copied = build_layout_clipboard(draft, targets)
        return ClipboardActionResult(
            clipboard=copied,
            draft=None,
            selected_wells=(),
            message=(
                f"Copied {len(targets)} well(s) with Control/Command+C."
            ),
        )
    if action == "paste":
        if clipboard is None:
            raise ValueError("Copy one or more wells before pasting.")
        if not targets:
            raise ValueError("Select a paste destination.")
        updated, count = paste_layout_clipboard(
            draft,
            targets,
            clipboard,
        )
        return ClipboardActionResult(
            clipboard=None,
            draft=updated,
            selected_wells=tuple(well for _, well in targets),
            message=(
                f"Pasted values into {count} well(s) with Control/Command+V."
            ),
        )
    raise ValueError(f"Unsupported clipboard action: {action}")
