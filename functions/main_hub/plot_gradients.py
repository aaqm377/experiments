"""Pure palette validation and provenance-linked recipe coloring (no I/O/UI)."""

from copy import deepcopy
import re
from collections.abc import Mapping

from matplotlib.colors import to_hex, to_rgb


GRADIENT_PALETTES = {
    "Blue": ("#d6eaff", "#1e5b99"),
    "Green": ("#B3FFB3", "#008000"),
    "Red": ("#FFB3B3", "#CC0000"),
    "Custom": ("#d6eaff", "#1e5b99"),
}


def normalize_gradient(value: object) -> dict[str, object]:
    if not isinstance(value, Mapping) or set(value) - {"enabled", "palette", "low", "high"}:
        raise ValueError("Gradient must contain enabled, palette, low, and high settings.")
    enabled = value.get("enabled", False)
    if not isinstance(enabled, bool):
        raise ValueError("Gradient enabled must be true or false.")
    palette = value.get("palette", "Blue")
    if not isinstance(palette, str) or palette not in GRADIENT_PALETTES:
        raise ValueError("Gradient palette must be Blue, Green, Red, or Custom.")
    result = {"enabled": enabled, "palette": palette}
    for key, fallback in zip(("low", "high"), GRADIENT_PALETTES[palette]):
        color = str(value.get(key, fallback)).strip()
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
            raise ValueError(f"Gradient {key} must be a six-digit HEX code such as #336699.")
        result[key] = color
    return result


def apply_condition_colors(
    recipe: Mapping[str, object],
    gradient: Mapping[str, object] | None = None,
    condition_colors: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Color a copy in catalog order; explicit condition edits win over palette.

    Only explicitly linked artists/bar values/legend entries are recolored.
    Shared or unlinked artists are never assigned identities by position.
    """
    colors = {}
    if gradient and gradient["enabled"]:
        ids = [item["id"] for item in recipe.get("conditions", [])]
        low, high = to_rgb(gradient["low"]), to_rgb(gradient["high"])
        for index, condition_id in enumerate(ids):
            fraction = index / max(len(ids) - 1, 1)
            colors[condition_id] = to_hex([
                a + fraction * (b - a) for a, b in zip(low, high)
            ])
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

    for item in result.get("series", []):
        if item.get("mark") == "span":
            continue
        paint(item)
        if item.get("mark") == "bar":
            for bar in item.get("values", []):
                paint(bar, item.get("style"))
    for item in result.get("axes", {}).get("legend", {}).get("items", []):
        paint(item)
    return result
