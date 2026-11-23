"""Pure change descriptions and scoped resets against an editor's starting values."""
from copy import deepcopy
from dataclasses import dataclass
import json


SECTION_FIELDS = {
    "Conditions": ("included_conditions", "bar_timepoint"),
    "Appearance": ("gradient_enabled", "gradient_parameter", "gradient_control_mode", "gradient_palette", "gradient_low", "gradient_high",
                   "gradient_negative", "gradient_positive", "_history_aux", "_gradient_auto_colors", "point_borders",
                   "markers_visible", "line_width", "standard_error_visible", "half_value_line_visible",
                   "condition_styles", "standard_error_colors"),
    "Axes": ("xlabel", "ylabel", "xscale", "yscale", "xlim", "ylim", "grid",
             "x_tick_rotation", "x_label_fields", "auto_fit_conditions", "x_tick_fontsize",
             "y_tick_fontsize", "x_label_fontsize", "y_label_fontsize"),
    "Title & legend": ("title", "title_fontsize", "legend_visible", "legend_title", "legend_location",
                       "legend_label_fields", "legend_identity_fields", "legend_fontsize"),
    "Light schedule": tuple("light_schedule_" + suffix for suffix in (
        "enabled", "type", "unit", "intervals", "start", "end", "light_duration",
        "dark_duration", "position", "height", "color", "alpha")),
    "Figure": ("width_inches", "height_inches", "data_values_visible", "data_value_fontsize"),
    "Transfer & advanced": ("series", "master_visual_override"),
}
LABELS = {"_history_aux": "Palette endpoints", "condition_styles": "Individual appearance",
          "standard_error_colors": "Individual StdE colors", "included_conditions": "Displayed conditions",
          "legend_title": "Legend Title",
          "series": "Advanced series styles", "master_visual_override": "Pasted override draft"}
JSON_FIELDS = {"series", "xlim", "ylim", "light_schedule_intervals"}


def _comparable(field, value):
    if field in JSON_FIELDS and isinstance(value, str):
        try:
            return json.loads(value)
        except (ValueError, TypeError):
            return value
    if isinstance(value, (list, tuple)):
        return tuple(value)
    return value


def _display(value):
    if isinstance(value, dict):
        return f"{len(value)} entries"
    if isinstance(value, (list, tuple)):
        return f"{len(value)} conditions"
    if value is None or value == "":
        return "Original / empty"
    text = str(value)
    return text if len(text) <= 90 else text[:87] + "…"


@dataclass(frozen=True)
class FieldChange:
    section: str
    field: str
    label: str
    before: str
    after: str
    details: tuple = ()


def describe_changes(starting, current):
    """Compare editable values, ignoring navigation and JSON whitespace."""
    changes = []
    for section, fields in SECTION_FIELDS.items():
        for field in fields:
            if _comparable(field, starting.get(field)) == _comparable(field, current.get(field)):
                continue
            before, after = starting.get(field), current.get(field)
            label = LABELS.get(field, field.replace("_", " ").capitalize())
            details = []
            if field in {"condition_styles", "standard_error_colors"} and isinstance(before, dict) and isinstance(after, dict):
                for identity in sorted(before.keys() | after.keys()):
                    old, new = before.get(identity), after.get(identity)
                    if old == new:
                        continue
                    if field == "condition_styles" and isinstance(old, str) and isinstance(new, str):
                        old_parts, new_parts = old.split("|", 2), new.split("|", 2)
                        if len(old_parts) == len(new_parts) == 3:
                            for name, left, right in zip(("Color", "Line style", "Marker"), old_parts, new_parts):
                                if left.strip() != right.strip():
                                    details.append((identity, name, _display(left.strip()), _display(right.strip())))
                            continue
                    details.append((identity, "StdE color" if field == "standard_error_colors" else "Style", _display(old), _display(new)))
            if isinstance(before, dict) and isinstance(after, dict):
                count = sum(before.get(key) != after.get(key) for key in before.keys() | after.keys())
                after_text = f"{count} entr{'y' if count == 1 else 'ies'} changed"
            else:
                after_text = _display(after)
            changes.append(FieldChange(section, field, label, _display(before), after_text, tuple(details)))
    return tuple(changes)


def reset_section(starting, current, section):
    """Restore only fields owned by the chosen section; never mutate inputs."""
    fields = SECTION_FIELDS[section]
    updated = deepcopy(current)
    for field in fields:
        if field in starting:
            updated[field] = deepcopy(starting[field])
        else:
            updated.pop(field, None)
    return updated


def reset_condition(starting, current, identity):
    """Restore one condition's main style and StdE color, preserving all others."""
    updated = deepcopy(current)
    for field in ("condition_styles", "standard_error_colors"):
        if identity in starting.get(field, {}):
            updated.setdefault(field, {})[identity] = deepcopy(starting[field][identity])
    return updated
