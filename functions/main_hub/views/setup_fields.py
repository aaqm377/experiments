"""Selected-well field-editor widgets for the integrated setup workflow."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Sequence

import marimo as mo


@dataclass(frozen=True)
class WellEditorWidgets:
    apply_values: Any
    clear_values: Any
    field_inputs: Mapping[str, Any]
    well_preset: Any


def _text_value(values: Mapping[str, object], field: str) -> str:
    value = values.get(field)
    return "" if value is None else str(value)


def _dropdown_options(
    options: Sequence[str],
    values: Mapping[str, object],
    field: str,
) -> list[str]:
    current = _text_value(values, field)
    return list(options) if current in options else [current, *options]


def build_well_editor_widgets(
    values: Mapping[str, object],
    *,
    available: bool,
    control_options: Sequence[str],
    reference_options: Sequence[str],
    selection_options: Sequence[str],
) -> WellEditorWidgets:
    """Build the cohesive selected-well field controls from canonical values."""
    replicate_value = values.get("replicate")
    try:
        replicate_value = max(1, int(replicate_value))
    except (TypeError, ValueError):
        replicate_value = 1
    disabled = not available
    field_inputs = {
        "condition": mo.ui.text(
            value=_text_value(values, "condition"),
            label="Condition",
            full_width=True,
            disabled=disabled,
        ),
        "reporter": mo.ui.text(
            value=_text_value(values, "reporter"),
            label="Reporter",
            full_width=True,
            disabled=disabled,
        ),
        "selection": mo.ui.dropdown(
            options=_dropdown_options(
                selection_options,
                values,
                "selection",
            ),
            value=_text_value(values, "selection"),
            label="Selection",
            full_width=True,
            disabled=disabled,
        ),
        "parameter_1": mo.ui.text(
            value=_text_value(values, "parameter_1"),
            label="Parameter 1",
            full_width=True,
            disabled=disabled,
        ),
        "parameter_1_value": mo.ui.text(
            value=_text_value(values, "parameter_1_value"),
            label="Parameter 1 value",
            full_width=True,
            disabled=disabled,
        ),
        "parameter_1_units": mo.ui.text(
            value=_text_value(values, "parameter_1_units"),
            label="Parameter 1 units",
            full_width=True,
            disabled=disabled,
        ),
        "parameter_2": mo.ui.text(
            value=_text_value(values, "parameter_2"),
            label="Parameter 2",
            full_width=True,
            disabled=disabled,
        ),
        "parameter_2_value": mo.ui.text(
            value=_text_value(values, "parameter_2_value"),
            label="Parameter 2 value",
            full_width=True,
            disabled=disabled,
        ),
        "parameter_2_units": mo.ui.text(
            value=_text_value(values, "parameter_2_units"),
            label="Parameter 2 units",
            full_width=True,
            disabled=disabled,
        ),
        "replicate": mo.ui.number(
            start=1,
            stop=1000,
            step=1,
            value=replicate_value,
            label="Replicate",
            full_width=True,
            disabled=disabled,
        ),
        "control": mo.ui.dropdown(
            options=_dropdown_options(
                control_options,
                values,
                "control",
            ),
            value=_text_value(values, "control"),
            label="Control",
            full_width=True,
            disabled=disabled,
        ),
        "reference": mo.ui.dropdown(
            options=_dropdown_options(
                reference_options,
                values,
                "reference",
            ),
            value=_text_value(values, "reference"),
            label="Reference",
            full_width=True,
            disabled=disabled,
        ),
    }
    return WellEditorWidgets(
        apply_values=mo.ui.run_button(
            label="Apply to selected wells",
            kind="success",
            full_width=True,
            disabled=disabled,
        ),
        clear_values=mo.ui.run_button(
            label="Clear selected wells",
            full_width=True,
            disabled=disabled,
        ),
        field_inputs=field_inputs,
        well_preset=mo.ui.radio(
            options={"Custom values": "custom", "Blank preset": "blank"},
            value="Custom values",
            inline=True,
            label="Well preset",
            disabled=disabled,
        ),
    )
