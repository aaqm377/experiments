"""Pure compatibility and identity mapping for portable visual options.

No UI, mutable session state, file access, or data transformations live here.
Artist numbers are local implementation details, never cross-plot identities.
"""

from __future__ import annotations

import copy
from collections import defaultdict
from typing import Mapping


def _owners(series: Mapping[str, object]) -> tuple[str, ...]:
    owner = series.get("condition_id")
    if isinstance(owner, str) and owner:
        return (owner,)
    owners = series.get("condition_ids")
    if isinstance(owners, list):
        return tuple(sorted(set(str(value) for value in owners)))
    if series.get("mark") == "bar":
        return tuple(sorted({str(value["condition_id"]) for value in series.get("values", [])
                             if isinstance(value, Mapping) and value.get("condition_id")}))
    return ()


def visual_override_source_layout(recipe: Mapping[str, object]) -> dict[str, object]:
    """Capture only artist ownership, not measurements or run-specific paths."""
    return {
        "series": [{"id": str(item["id"]), "mark": str(item["mark"]),
                    "condition_ids": list(_owners(item))}
                   for item in recipe.get("series", [])],
    }


def _chart_kind(marks: list[str]) -> frozenset[str]:
    """Recognize the main mark even when a recipe has reference or error artists."""
    for mark in ("bar", "line", "point"):
        if mark in marks:
            return frozenset({mark})
    return frozenset(marks)


def remap_visual_overrides(
    source_type: object, target_type: Mapping[str, object], source_layout: object,
    target_recipe: Mapping[str, object], overrides: Mapping[str, object],
) -> tuple[dict[str, object], tuple[str, ...]]:
    """Transfer general options; remap owned artists, report skipped specifics.

    Compatibility follows the main chart mark. Series styles still require
    matching artist kinds and ownership. Legacy JSON without ownership can
    transfer general and condition options.
    """
    if not isinstance(source_type, Mapping):
        raise ValueError("Master Visual Override must contain plot_type metadata.")
    source_marks = source_type.get("series_marks")
    if not isinstance(source_marks, list) or not all(isinstance(mark, str) for mark in source_marks):
        raise ValueError("Master Visual Override must contain valid series marks.")
    if _chart_kind(source_marks) != _chart_kind(target_type.get("series_marks", [])):
        raise ValueError("This Master Visual Override was created for a different plot type. "
                         "Copy between plots of the same chart type, such as bar to bar or line to line.")

    result = copy.deepcopy(dict(overrides))
    warnings: list[str] = []
    available = [str(item["id"]) for item in target_recipe.get("conditions", [])]
    available_set = set(available)
    missing: set[str] = set()
    for name in ("condition_colors", "standard_error_colors"):
        colors = result.get(name)
        if isinstance(colors, Mapping):
            missing.update(set(colors) - available_set)
            result[name] = {key: value for key, value in colors.items() if key in available_set}
    selected = result.get("included_conditions")
    if isinstance(selected, list) and all(isinstance(value, str) for value in selected):
        missing.update(set(selected) - available_set)
        matched = [value for value in available if value in set(selected)]
        if selected and not matched:
            # No correspondence must not silently blank the target chart.
            result.pop("included_conditions", None)
            result.pop("auto_fit_conditions", None)
            warnings.append("No selected conditions matched; the target selection was kept.")
        else:
            result["included_conditions"] = matched

    styles = result.get("series")
    if isinstance(styles, Mapping) and styles:
        if source_layout is None:
            result.pop("series")
            warnings.append("Skipped numbered series styles: this older JSON has no condition ownership. "
                            "Copy fresh JSON from the source plot to transfer them safely.")
        else:
            if not isinstance(source_layout, Mapping) or not isinstance(source_layout.get("series"), list):
                raise ValueError("Invalid Master Visual Override source-layout metadata.")
            source_series: dict[str, Mapping[str, object]] = {}
            for item in source_layout["series"]:
                if (not isinstance(item, Mapping) or not isinstance(item.get("id"), str)
                        or not isinstance(item.get("mark"), str)
                        or not isinstance(item.get("condition_ids"), list)
                        or not all(isinstance(value, str) for value in item["condition_ids"])
                        or item["id"] in source_series):
                    raise ValueError("Invalid or duplicate source-series ownership metadata.")
                source_series[item["id"]] = item
            source_keys: dict[tuple, list[str]] = defaultdict(list)
            target_keys: dict[tuple, list[str]] = defaultdict(list)
            for item in source_series.values():
                source_keys[(item["mark"], _owners(item))].append(item["id"])
            for item in target_recipe.get("series", []):
                target_keys[(item["mark"], _owners(item))].append(item["id"])
            mapped = {}
            skipped = []
            for artist_id, style in styles.items():
                item = source_series.get(artist_id)
                owners = _owners(item) if item else ()
                key = (item["mark"], owners) if item else None
                missing.update(set(owners) - available_set)
                targets = target_keys.get(key, [])
                if not owners or len(source_keys.get(key, [])) != 1 or len(targets) != 1:
                    skipped.append(str(artist_id))
                else:
                    mapped[targets[0]] = style
            result["series"] = mapped
            if skipped:
                warnings.append("Skipped unmatched, unowned or ambiguous series styles: " + ", ".join(skipped) + ".")
    if missing:
        warnings.append("Unmatched source conditions (settings skipped): " + "; ".join(sorted(missing)) + ".")
    return result, tuple(warnings)
