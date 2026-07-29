"""Selected-plate widget factory for the integrated setup workflow."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Sequence

import marimo as mo

from ..integrated_setup import (
    PLATE_GEOMETRIES,
    PLATE_TYPE_OPTIONS,
    plate_widget_cells,
)
from ..plate_widget import PlateLayoutWidget


@dataclass(frozen=True)
class SetupPlateWidgets:
    grid: Any
    plate_type: Any
    apply_plate_type: Any


def build_plate_selector(
    *,
    draft: Any,
    requested_plate: int,
    on_change: Callable[[int], None],
) -> Any:
    """Build a bounded selected-plate dropdown for the current draft."""
    options = (
        {
            f"Plate {index} · {plate_type}": index
            for index, plate_type in enumerate(draft.plate_types, start=1)
        }
        if draft is not None
        else {"No draft loaded": 1}
    )
    plate = (
        min(max(int(requested_plate), 1), draft.num_plates)
        if draft is not None
        else 1
    )
    label = next(
        (
            option_label
            for option_label, value in options.items()
            if value == plate
        ),
        next(iter(options)),
    )
    return mo.ui.dropdown(
        options=options,
        value=label,
        allow_select_none=False,
        label="Plate to edit",
        on_change=on_change,
        full_width=True,
        disabled=draft is None,
    )


def build_setup_plate_widgets(
    *,
    draft: Any,
    plate: int,
    selected_wells: Sequence[str],
) -> SetupPlateWidgets:
    """Build the well grid and current plate-type controls."""
    if draft is None:
        plate_rows = ["A"]
        plate_columns = [1]
        plate_cells = [
            {
                "well": "A1",
                "text": "Create a setup draft",
                "summary": "Create a setup draft to begin.",
                "color": None,
            }
        ]
        retained_selection: list[str] = []
        current_plate_type = "Exposure"
    else:
        plate_rows, num_columns = PLATE_GEOMETRIES[draft.plate_format]
        plate_columns = list(range(1, num_columns + 1))
        plate_cells = plate_widget_cells(draft, int(plate))
        valid_wells = {cell["well"] for cell in plate_cells}
        retained_selection = [
            well for well in selected_wells if well in valid_wells
        ]
        current_plate_type = draft.plate_types[int(plate) - 1]
    return SetupPlateWidgets(
        grid=mo.ui.anywidget(
            PlateLayoutWidget(
                rows=list(plate_rows),
                columns=list(plate_columns),
                cells=list(plate_cells),
                selected_wells=retained_selection,
                disabled=draft is None,
            )
        ),
        plate_type=mo.ui.dropdown(
            options=list(PLATE_TYPE_OPTIONS),
            value=(
                current_plate_type
                if current_plate_type in PLATE_TYPE_OPTIONS
                else "Exposure"
            ),
            label="Selected plate type",
            full_width=True,
            disabled=draft is None,
        ),
        apply_plate_type=mo.ui.run_button(
            label="Update plate type",
            full_width=True,
            disabled=draft is None,
        ),
    )
