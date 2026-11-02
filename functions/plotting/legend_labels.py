"""Legend identity components, separate from bar-axis display labels."""

from typing import Mapping, Sequence

import pandas as pd


LEGEND_IDENTITY_FIELDS = (
    "condition_reporter", "parameter_1", "parameter_1_value", "parameter_1_units",
    "parameter_2", "parameter_2_value", "parameter_2_units", "control",
)
PARAMETER_RESPONSE_LEGEND_FIELDS = (
    "condition_reporter", "selection", "parameter_2", "parameter_2_value",
    "parameter_2_units", "control", "reference",
)
ALL_LEGEND_FIELDS = tuple(dict.fromkeys((*LEGEND_IDENTITY_FIELDS, *PARAMETER_RESPONSE_LEGEND_FIELDS)))


def legend_metadata(row: Mapping[str, object]) -> dict[str, str]:
    """Capture raw identity components without combining parameter names/values."""
    result = {}
    for field in ALL_LEGEND_FIELDS:
        value = row.get(field)
        if value is None or pd.isna(value):
            result[field] = ""
        elif field.endswith("_value"):
            try:
                result[field] = f"{float(value):g}"
            except (ValueError, TypeError):
                result[field] = str(value).strip()
        else:
            result[field] = str(value).strip()
    return result


def normalize_legend_fields(value: object) -> dict[str, bool] | None:
    if not isinstance(value, Mapping):
        return None
    return {field: bool(value.get(field, False)) for field in ALL_LEGEND_FIELDS}


def legend_field_options(recipe: Mapping[str, object]) -> tuple[str, ...]:
    """Prefer the producing legend's recorded fields, with legacy producer fallback."""
    axes = recipe.get("axes", {})
    legend = axes.get("legend", {}) if isinstance(axes, Mapping) else {}
    fields = legend.get("identity_fields") if isinstance(legend, Mapping) else None
    if isinstance(fields, (list, tuple)):
        return tuple(field for field in fields if field in ALL_LEGEND_FIELDS)
    source = recipe.get("source", {})
    producer = recipe.get("producer", {})
    if (isinstance(source, Mapping) and source.get("plot_family") == "mic"
            or isinstance(producer, Mapping) and producer.get("module") == "MIC_graph"):
        return PARAMETER_RESPONSE_LEGEND_FIELDS
    return LEGEND_IDENTITY_FIELDS


def format_legend_identity(
    metadata: Mapping[str, object], fields: Mapping[str, bool],
    *, order: Sequence[str] = ALL_LEGEND_FIELDS,
) -> str:
    """Join identities, composing each selected parameter as name (value+unit)."""
    parts = []
    consumed = set()
    for field in order:
        if field in consumed:
            continue
        parameter = next((f"parameter_{number}" for number in (1, 2)
                          if field in {f"parameter_{number}", f"parameter_{number}_value", f"parameter_{number}_units"}), None)
        if parameter:
            group = (parameter, f"{parameter}_value", f"{parameter}_units")
            consumed.update(group)
            name, value, unit = (str(metadata.get(key, "")).strip()
                                 if key in order and fields.get(key) else "" for key in group)
            detail = value + unit
            text = f"{name} ({detail})" if name and detail else name or detail
        else:
            text = str(metadata.get(field, "")).strip() if fields.get(field) else ""
        if text:
            parts.append(text)
    return " | ".join(parts)
