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
    if not isinstance(value, Mapping) or set(value) - {"enabled", "palette", "low", "high", "flat", "negative", "positive", "parameter"}:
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
    result = {"enabled": enabled, "palette": palette, "parameter": parameter}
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


def apply_condition_colors(
    recipe: Mapping[str, object],
    gradient: Mapping[str, object] | None = None,
    condition_colors: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Color experimental bars/lines; controls and point faces remain separate.

    Gradients apply only to classified experimental conditions. With gradients
    off, the standard cycle applies to every linked condition. Individual edits
    override either mode; explicit legacy flat payloads remain replayable.
    Only explicitly linked bars/lines/legend entries are recolored; standalone
    point faces can follow colors on non-bar plots, never on bar plots.
    Shared or unlinked artists are never assigned identities by position.
    """
    colors = {}
    conditions = recipe.get("conditions", [])
    ids = [item["id"] for item in conditions if condition_role(item) == "experimental"]
    if gradient and gradient["enabled"]:
        low, high = to_rgb(gradient["low"]), to_rgb(gradient["high"])
        parameter = gradient.get("parameter", "order")
        fractions = {}
        if parameter == "order":
            fractions = {identity: index / max(len(ids) - 1, 1) for index, identity in enumerate(ids)}
        else:
            numeric = {}
            for condition in conditions:
                if condition_role(condition) != "experimental":
                    continue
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
            colors.update({identity: standard[identity] for identity in ids})
            if numeric:
                minimum, maximum = min(numeric.values()), max(numeric.values())
                fractions = {identity: float((value - minimum) / (maximum - minimum)) if maximum != minimum else 0.0
                             for identity, value in numeric.items()}
        for condition_id, fraction in fractions.items():
            colors[condition_id] = to_hex([
                a + fraction * (b - a) for a, b in zip(low, high)
            ])
    elif gradient:
        # Explicit legacy flat payloads can still replay historical snapshots.
        # New editor payloads omit flat and always use the standard cycle.
        if "flat" in gradient:
            colors.update({identity: gradient["flat"] for identity in ids})
        else:
            colors.update(standard_condition_colors(recipe))
    if gradient and (gradient["enabled"] or "flat" in gradient):
        for condition in conditions:
            role = condition_role(condition)
            if role in {"negative", "positive"} and role in gradient:
                colors[condition["id"]] = gradient[role]
    colors.update(condition_colors or {})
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
