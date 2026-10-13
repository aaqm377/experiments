"""Metadata-based display presets; a preset is a one-time selection, not a rule."""
from dataclasses import dataclass
import json
from decimal import Decimal, InvalidOperation
from collections.abc import Mapping
from .plot_gradients import condition_role

FILTER_FIELDS = (
    "condition_reporter", "condition", "reporter", "selection", "parameter_1",
    "parameter_1_value", "parameter_1_units", "parameter_2", "parameter_2_value",
    "parameter_2_units", "control", "reference", "replicate",
)


@dataclass(frozen=True)
class ConditionPreset:
    id: str
    label: str
    condition_ids: tuple[str, ...]


def condition_presets(recipe):
    conditions = recipe.get("conditions", [])
    controls = {item["id"] for item in conditions if condition_role(item) in {"negative", "positive"}}
    groups = {}
    for item in conditions:
        metadata = {}
        for source in (item, item.get("label_metadata"), item.get("legend_metadata")):
            if isinstance(source, Mapping):
                metadata.update(source)
        for field in FILTER_FIELDS:
            value = metadata.get(field)
            if value is None or isinstance(value, (dict, list)) or str(value).strip() == "":
                continue
            # Numeric strings and numbers represent the same metadata value.
            token = str(value).strip()
            if field.endswith("_value"):
                try:
                    number = Decimal(token)
                    if not number.is_finite():
                        continue
                    token = format(number, "f")
                    if "." in token:
                        token = token.rstrip("0").rstrip(".")
                    if number == 0:
                        token = "0"
                except InvalidOperation:
                    pass
            groups.setdefault((field, token), set()).add(item["id"])
    result = []
    for (field, value), matched in sorted(groups.items()):
        selected = matched | controls
        result.append(ConditionPreset(json.dumps([field, value]), f"{field} = {value} (+ controls)",
                      tuple(item["id"] for item in conditions if item["id"] in selected)))
    return tuple(result)


def apply_condition_presets(presets, selected_ids, condition_order=None):
    """Union selected presets, retaining source order and their control members."""
    requested = set(selected_ids)
    available = {preset.id for preset in presets}
    if requested - available:
        raise ValueError("Unknown condition preset.")
    selected = set()
    for preset in presets:
        if preset.id in requested:
            selected.update(preset.condition_ids)
    order = condition_order if condition_order is not None else dict.fromkeys(
        identity for preset in presets for identity in preset.condition_ids)
    return tuple(identity for identity in order if identity in selected)
