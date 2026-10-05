"""Starting-point widget factory for the integrated setup workflow."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

import marimo as mo


@dataclass(frozen=True)
class SetupStartWidgets:
    clone_source: Any
    default_plate_type: Any
    edit_source: Any
    initialize: Any
    plate_count: Any
    plate_format: Any
    family: Any


def build_setup_start_widgets(
    *,
    mode: str,
    run_records: Sequence[Any],
    preferred_edit_name: str | None = None,
) -> SetupStartWidgets:
    """Build source and new-layout controls for the selected setup mode."""
    cloneable_runs = [
        record
        for record in run_records
        if (record.path / "gen_template_info.yaml").is_file()
    ]
    editable_runs = [
        record
        for record in cloneable_runs
        if (record.path / "master_config.yaml").is_file()
    ]
    clone_options = {
        record.name: str(record.path)
        for record in cloneable_runs
    }
    edit_options = {
        record.name: str(record.path)
        for record in editable_runs
    }
    return SetupStartWidgets(
        clone_source=mo.ui.dropdown(
            options=clone_options,
            value=next(iter(clone_options), None),
            allow_select_none=False,
            searchable=True,
            label="Previous run to clone",
            full_width=True,
            disabled=mode != "clone" or not clone_options,
        ),
        edit_source=mo.ui.dropdown(
            options=edit_options,
            value=preferred_edit_name if preferred_edit_name in edit_options else next(iter(edit_options), None),
            allow_select_none=False,
            searchable=True,
            label="Current run to edit in place",
            full_width=True,
            disabled=mode != "edit" or not edit_options,
        ),
        family=mo.ui.text(
            placeholder=(
                "Leave blank to keep the source family"
                if mode == "clone"
                else "experiment_family"
            ),
            label="Experiment family",
            full_width=True,
            disabled=mode == "edit",
        ),
        plate_format=mo.ui.dropdown(
            options=["6", "12", "24", "48", "96"],
            value="96",
            label="Plate format",
            full_width=True,
            disabled=mode != "new",
        ),
        plate_count=mo.ui.number(
            start=1,
            stop=8,
            step=1,
            value=1,
            label="Number of plates",
            full_width=True,
            disabled=mode != "new",
        ),
        default_plate_type=mo.ui.dropdown(
            options=["Exposure", "Readout"],
            value="Exposure",
            label="Default plate type",
            full_width=True,
            disabled=mode != "new",
        ),
        initialize=mo.ui.run_button(
            label=(
                "Load run for editing"
                if mode == "edit"
                else "Create editable setup draft"
            ),
            kind="success",
            full_width=True,
        ),
    )
