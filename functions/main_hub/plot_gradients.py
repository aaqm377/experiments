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


def condition_role(condition: Mapping[str, object]) -> str | None:
    """Read producer metadata, never infer a role from a label or color."""
    for metadata in (condition.get("legend_metadata"), condition.get("label_metadata"), condition):
        if isinstance(metadata, Mapping):
            role = str(metadata.get("control", "")).strip().casefold()
            if role in {"experimental", "negative", "positive"}:
                return role
    return None


def normalize_gradient(value: object) -> dict[str, object]:
    if not isinstance(value, Mapping) or set(value) - {"enabled", "palette", "low", "high", "flat", "negative", "positive"}:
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

    Only explicitly classified experimental conditions receive gradients or
    flat colors. Individual edits override experimental/control group colors.
    Only explicitly linked bars/lines/legend entries are recolored; standalone
    point faces can follow colors on non-bar plots, never on bar plots.
    Shared or unlinked artists are never assigned identities by position.
    """
    colors = {}
    conditions = recipe.get("conditions", [])
    ids = [item["id"] for item in conditions if condition_role(item) == "experimental"]
    if gradient and gradient["enabled"]:
        low, high = to_rgb(gradient["low"]), to_rgb(gradient["high"])
        for index, condition_id in enumerate(ids):
            fraction = index / max(len(ids) - 1, 1)
            colors[condition_id] = to_hex([
                a + fraction * (b - a) for a, b in zip(low, high)
            ])
    elif gradient and "flat" in gradient:
        colors.update({identity: gradient["flat"] for identity in ids})
    if gradient:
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
    for item in result.get("axes", {}).get("legend", {}).get("items", []):
        paint(item)
    return result
