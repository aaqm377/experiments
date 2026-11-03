"""Pure, property-scoped appearance updates for explicitly selected conditions."""

from copy import deepcopy
from dataclasses import dataclass
import re

from .plot_editor import PlotEditorError


PROPERTIES = ("color", "linestyle", "marker", "standard_error_color")


@dataclass(frozen=True)
class BatchAppearanceUpdate:
    fields: dict
    changed_conditions: tuple[str, ...]
    warnings: tuple[str, ...]


def _targets(plot, selected):
    order = [item["id"] for item in plot.recipe.get("conditions", [])]
    requested = set(selected)
    if requested - set(order):
        raise PlotEditorError("The styling selection includes conditions unavailable in this plot.")
    return tuple(identity for identity in order if identity in requested)


def _supported(plot, fields, identity, property):
    if property == "standard_error_color":
        return identity in fields.get("standard_error_colors", {})
    if identity not in fields.get("condition_styles", {}):
        return False
    if property == "color":
        return True
    return any(item.get("mark") == "line" and item.get("role") != "uncertainty"
               and item.get("condition_id") == identity for item in plot.recipe.get("series", []))


def batch_appearance_summary(plot, fields, selected):
    """Describe individual settings and capability counts; never alter visibility."""
    targets = _targets(plot, selected)
    summary = {}
    for property in PROPERTIES:
        values = []
        for identity in targets:
            if not _supported(plot, fields, identity, property):
                continue
            if property == "standard_error_color":
                value = fields["standard_error_colors"][identity]
            else:
                value = fields["condition_styles"][identity].split("|", 2)[PROPERTIES.index(property)].strip()
            values.append(value)
        unique = set(values)
        summary[property] = {"count": len(values), "value": next(iter(unique)) if len(unique) == 1 else "Mixed" if values else "Not available"}
    return summary


def batch_appearance_update(plot, fields, selected, changes):
    """Return new fields, skipping unsupported targets with explicit warnings.

    The caller validates/renders the complete proposal before committing history.
    Unchecked properties, global settings and display selection remain untouched.
    """
    targets = _targets(plot, selected)
    if not targets:
        raise PlotEditorError("Select at least one condition to style.")
    if not changes:
        raise PlotEditorError("Check at least one appearance property to change.")
    if set(changes) - set(PROPERTIES):
        raise PlotEditorError("Unsupported batch appearance property.")
    if any(not isinstance(value, str) for value in changes.values()):
        raise PlotEditorError("Batch appearance values must be text.")
    for property in ("color", "standard_error_color"):
        if property in changes and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(changes[property])):
            raise PlotEditorError("Batch colors must be six-digit HEX values such as #336699.")
    updated = deepcopy(dict(fields))
    changed, warnings, supported = set(), [], 0
    for property, value in changes.items():
        skipped = []
        for identity in targets:
            if not _supported(plot, fields, identity, property):
                skipped.append(identity)
                continue
            supported += 1
            if property == "standard_error_color":
                if updated["standard_error_colors"][identity] != value:
                    updated["standard_error_colors"][identity] = value
                    changed.add(identity)
            else:
                parts = [part.strip() for part in updated["condition_styles"][identity].split("|", 2)]
                index = PROPERTIES.index(property)
                if parts[index] != value:
                    parts[index] = value
                    updated["condition_styles"][identity] = " | ".join(parts)
                    changed.add(identity)
        if skipped:
            warnings.append(f"Skipped {property.replace('_', ' ')} for {len(skipped)} condition(s) without independent support: " + "; ".join(skipped))
    if not supported:
        raise PlotEditorError("None of the checked properties can be edited independently for these conditions.")
    return BatchAppearanceUpdate(updated, tuple(identity for identity in targets if identity in changed), tuple(warnings))
