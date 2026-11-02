"""Pure display controls for data lines, markers and condition-linked uncertainty.

Controls never recalculate uncertainty or alter the canonical recipe. Legacy
bands/segments require condition provenance; caps additionally require matching
error segments. Explicit uncertainty roles take precedence for newer recipes.
"""

from copy import deepcopy
from matplotlib.colors import to_hex, to_rgba


CAP_MARKERS = {"_", "|", 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11}


def _owners(item):
    return [item["condition_id"]] if item.get("condition_id") else list(item.get("condition_ids", []))


def uncertainty_series_ids(recipe):
    series = recipe.get("series", [])
    segment_owners = {owner for item in series if item.get("mark") in {"segments", "errorbar"}
                      for owner in _owners(item)}
    result = set()
    for item in series:
        mark, owners = item.get("mark"), _owners(item)
        if item.get("role") is not None:
            if item["role"] == "uncertainty":
                result.add(item["id"])
            continue
        marker = item.get("style", {}).get("marker")
        if (mark == "errorbar"
                or mark in {"polygon", "segments"} and owners
                or mark == "point" and isinstance(marker, (str, int)) and marker in CAP_MARKERS
                and owners and set(owners).issubset(segment_owners)):
            result.add(item["id"])
    return result


def _components(item):
    """Split only explicitly aligned, multi-condition uncertainty artists."""
    owners = _owners(item)
    if len(set(owners)) <= 1:
        return [item]
    mark = item.get("mark")
    keys = {"segments": ("segments",), "polygon": ("polygons",),
            "point": ("x", "y"), "errorbar": ("x", "y", "yerr")}.get(mark, ())
    if not keys or any(not isinstance(item.get(key), list) or len(item[key]) != len(owners) for key in keys):
        return [item]  # Never guess ownership for unaligned/shared geometry.
    result = []
    for index, owner in enumerate(owners):
        part = deepcopy(item)
        part.update(id=f'{item["id"]}::uncertainty::{index}', condition_id=owner)
        part.pop("condition_ids", None)
        for key in keys:
            part[key] = [item[key][index]]
        for key in ("color", "facecolor", "edgecolor"):
            colors = part.get("style", {}).get(key)
            if isinstance(colors, list) and len(colors) == len(owners) and colors and isinstance(colors[0], list):
                part["style"][key] = colors[index]
        result.append(part)
    return result


def standard_error_color_defaults(recipe):
    """Return editable HEX colors only for independently owned uncertainty."""
    errors = uncertainty_series_ids(recipe)
    colors = {}
    for item in recipe.get("series", []):
        if item["id"] not in errors:
            continue
        for part in _components(item):
            owners = set(_owners(part))
            if len(owners) != 1:
                continue
            style = part.get("style", {})
            color = style.get("facecolor", style.get("color", "#808080"))
            if isinstance(color, list) and color and isinstance(color[0], list):
                color = color[0]
            try:
                color = to_hex(color)
            except (ValueError, TypeError):
                color = "#808080"
            colors.setdefault(next(iter(owners)), color)
    return colors


def prepare_artist_controls(recipe, series_overrides, *, markers_visible=True,
                            standard_error_visible=True, standard_error_colors=None, line_width=None):
    """Return a display recipe and effective artist overrides, without I/O."""
    result, effective = deepcopy(recipe), deepcopy(dict(series_overrides))
    errors = uncertainty_series_ids(recipe)
    colors = standard_error_colors or {}
    prepared = []
    for item in result.get("series", []):
        is_error = item["id"] in errors
        parts = _components(item) if is_error and colors else [item]
        for part in parts:
            style = dict(effective.get(item["id"], {}))
            if is_error:
                if not standard_error_visible:
                    style["visible"] = False
                owners = set(_owners(part))
                if len(owners) == 1 and next(iter(owners)) in colors:
                    color = colors[next(iter(owners))]
                    base = part.setdefault("style", {})
                    raw_color = base.get("facecolor", base.get("color"))
                    if isinstance(raw_color, list) and raw_color and isinstance(raw_color[0], list):
                        raw_color = raw_color[0]
                    if base.get("alpha") is None and raw_color is not None:
                        try:
                            base["alpha"] = to_rgba(raw_color)[3]
                        except (TypeError, ValueError):
                            pass  # Unknown baseline alpha is left to Matplotlib.
                    style["color"] = color
                    if part.get("mark") == "polygon":
                        part.setdefault("style", {})["facecolor"] = color
            elif not markers_visible:
                if part.get("mark") == "point":
                    style["visible"] = False
                elif part.get("mark") == "line":
                    style["marker"] = "none"
            if line_width is not None and not is_error and part.get("mark") == "line":
                style["linewidth"] = line_width
            effective[part["id"]] = style
            prepared.append(part)
    result["series"] = prepared
    if not markers_visible:
        for item in result.get("axes", {}).get("legend", {}).get("items", []):
            item.setdefault("style", {})["marker"] = "none"
    return result, effective
