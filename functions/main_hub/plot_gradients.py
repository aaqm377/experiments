"""Pure palette validation and provenance-linked recipe coloring (no I/O/UI)."""

from copy import deepcopy
import re
from collections.abc import Mapping
from decimal import Decimal, InvalidOperation

from matplotlib.colors import to_hex, to_rgb
from matplotlib import rcParamsDefault


GRADIENT_PALETTES = {
    "Blue": ("#d6eaff", "#1e5b99"),
    "Green": ("#B3FFB3", "#008000"),
    "Red": ("#FFB3B3", "#CC0000"),
    "Custom": ("#d6eaff", "#1e5b99"),
}


def standard_condition_colors(recipe: Mapping[str, object]) -> dict[str, str]:
    """Stable standard cycle by full condition order, independent of filters."""
    cycle = rcParamsDefault["axes.prop_cycle"].by_key()["color"]
    return {item["id"]: to_hex(cycle[index % len(cycle)])
            for index, item in enumerate(recipe.get("conditions", []))}


def condition_role(condition: Mapping[str, object]) -> str | None:
    """Read producer metadata, never infer a role from a label or color."""
    for metadata in (condition.get("legend_metadata"), condition.get("label_metadata"), condition):
        if isinstance(metadata, Mapping):
            role = str(metadata.get("control", "")).strip().casefold()
            if role in {"experimental", "negative", "positive"}:
                return role
    return None


def normalize_gradient(value: object) -> dict[str, object]:
    if not isinstance(value, Mapping) or set(value) - {"enabled", "palette", "low", "high", "flat", "negative", "positive", "parameter", "control_mode"}:
        raise ValueError("Gradient must contain enabled, palette, low, and high settings.")
    enabled = value.get("enabled", False)
    if not isinstance(enabled, bool):
        raise ValueError("Gradient enabled must be true or false.")
    palette = value.get("palette", "Blue")
    if not isinstance(palette, str) or palette not in GRADIENT_PALETTES:
        raise ValueError("Gradient palette must be Blue, Green, Red, or Custom.")
    parameter = value.get("parameter", "order")
    if not isinstance(parameter, str) or parameter not in {"order", "parameter_1", "parameter_2"}:
        raise ValueError("Gradient parameter must be parameter_1, parameter_2, or order.")
    control_mode = value.get("control_mode", "legacy")
    if control_mode not in ("auto", "legacy"):
        raise ValueError("Control coloring must be auto or legacy.")
    result = {"enabled": enabled, "palette": palette, "parameter": parameter, "control_mode": control_mode}
    for key, fallback in zip(("low", "high"), GRADIENT_PALETTES[palette]):
        color = str(value.get(key, fallback)).strip()
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
            raise ValueError(f"Gradient {key} must be a six-digit HEX code such as #336699.")
        result[key] = color
    for key in ("flat", "negative", "positive"):
        if key in value:
            color = str(value[key]).strip()
            if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
                raise ValueError(f"Gradient {key} must be a six-digit HEX code.")
            result[key] = color
    return result


def resolve_condition_colors(
    recipe: Mapping[str, object],
    gradient: Mapping[str, object] | None = None,
    condition_colors: Mapping[str, object] | None = None,
    included_conditions: object = None,
) -> dict[str, str]:
    """Resolve condition colors consistently for rendering and editor controls."""
    colors = {}
    conditions = recipe.get("conditions", [])
    ids = [item["id"] for item in conditions if condition_role(item) == "experimental"]
    def gradient_colors(group, low_hex, high_hex, parameter):
        low, high = to_rgb(low_hex), to_rgb(high_hex)
        group_ids = [item["id"] for item in group]
        fractions = {}
        if parameter == "order":
            fractions = {identity: index / max(len(group_ids) - 1, 1) for index, identity in enumerate(group_ids)}
        else:
            numeric = {}
            for condition in group:
                for metadata in (condition.get("legend_metadata"), condition.get("label_metadata"), condition):
                    raw = metadata.get(parameter + "_value") if isinstance(metadata, Mapping) else None
                    if raw is not None and str(raw).strip():
                        break
                try:
                    number = Decimal(str(raw).strip())
                    if number.is_finite():
                        numeric[condition["id"]] = number
                except (InvalidOperation, ValueError):
                    pass
            standard = standard_condition_colors(recipe)
            colors.update({identity: standard[identity] for identity in group_ids})
            if numeric:
                minimum, maximum = min(numeric.values()), max(numeric.values())
                fractions = {identity: float((value - minimum) / (maximum - minimum)) if maximum != minimum else 0.0
                             for identity, value in numeric.items()}
        for condition_id, fraction in fractions.items():
            colors[condition_id] = to_hex([
                a + fraction * (b - a) for a, b in zip(low, high)
            ])
    if gradient and gradient["enabled"]:
        parameter = gradient.get("parameter", "order")
        gradient_colors([item for item in conditions if condition_role(item) == "experimental"], gradient["low"], gradient["high"], parameter)
        if gradient.get("control_mode", "legacy") == "auto":
            active = set(included_conditions) if included_conditions is not None else {item["id"] for item in conditions}
            has_experimental = any(item["id"] in active and condition_role(item) == "experimental" for item in conditions)
            control_low = gradient.get("negative", "#eaeaea") if has_experimental else gradient["low"]
            control_high = gradient.get("positive", "#6f6f6f") if has_experimental else gradient["high"]
            gradient_colors([item for item in conditions if condition_role(item) in {"negative", "positive"}], control_low, control_high, parameter)
    elif gradient:
        # Explicit legacy flat payloads can still replay historical snapshots.
        # New editor payloads omit flat and always use the standard cycle.
        if "flat" in gradient:
            colors.update({identity: gradient["flat"] for identity in ids})
        else:
            colors.update(standard_condition_colors(recipe))
    if gradient and (gradient["enabled"] or "flat" in gradient) and (not gradient["enabled"] or gradient.get("control_mode", "legacy") == "legacy"):
        for condition in conditions:
            role = condition_role(condition)
            if role in {"negative", "positive"} and role in gradient:
                colors[condition["id"]] = gradient[role]
    colors.update(condition_colors or {})
    return colors


def apply_condition_colors(
    recipe: Mapping[str, object],
    gradient: Mapping[str, object] | None = None,
    condition_colors: Mapping[str, object] | None = None,
    included_conditions: object = None,
) -> dict[str, object]:
    """Color linked artists and legends without recoloring bar replicate points."""
    conditions = recipe.get("conditions", [])
    colors = resolve_condition_colors(recipe, gradient, condition_colors, included_conditions)
    result = deepcopy(recipe)

    def paint(item, fallback=None):
        ids = ([item["condition_id"]] if item.get("condition_id")
               else item.get("condition_ids", []))
        chosen = {colors.get(identity) for identity in ids}
        if len(chosen) != 1 or None in chosen:
            return
        color = chosen.pop()
        style = dict(item.get("style", fallback or {}))
        style["color"] = color
        if "facecolor" in style:
            style["facecolor"] = color
        if "facecolors" in style:
            style["facecolors"] = [color]
        item["style"] = style

    is_bar = any(item.get("mark") == "bar" for item in result.get("series", []))
    for item in result.get("series", []):
        if item.get("mark") not in {"bar", "line", "point"}:
            continue
        if is_bar and item.get("mark") in {"point", "line"}:
            # Marker-only Line2D artists can also encode replicate points.
            if item.get("mark") == "point" or item.get("style", {}).get("linestyle") in {"none", "None", ""}:
                continue
        paint(item)
        if item.get("mark") == "bar":
            for bar in item.get("values", []):
                paint(bar, item.get("style"))
    legend = result.get("axes", {}).get("legend", {})
    items = []
    labels = {item["id"]: item.get("label", item["id"]) for item in conditions}
    for item in legend.get("items", []):
        linked = item.get("condition_ids", [])
        if len(linked) > 1 and len({colors.get(identity) for identity in linked}) > 1:
            # A single grouped swatch cannot represent several unique colors.
            for identity in linked:
                entry = deepcopy(item)
                entry["condition_ids"] = [identity]
                entry["label"] = f"{item.get('label', '')} · {labels.get(identity, identity)}"
                paint(entry)
                items.append(entry)
        else:
            paint(item)
            items.append(item)
    if "items" in legend:
        legend["items"] = items
    return result
