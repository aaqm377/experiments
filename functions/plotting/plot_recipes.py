"""Portable recipes captured from canonical Matplotlib experiment plots.

Recipes are JSON-safe descriptions of the data artists and semantic context of
one generated graph. They deliberately avoid a UI dependency so the plotting
pipeline can create them and a future Run Hub can consume them.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

import matplotlib.axes
import matplotlib.collections
import matplotlib.figure
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon, Rectangle
import numpy as np

from .plot_labels import label_metadata
from .legend_labels import legend_metadata


PLOT_RECIPE_VERSION = 1

_LEGEND_LOCATIONS = {
    0: "best",
    1: "upper right",
    2: "upper left",
    3: "lower left",
    4: "lower right",
    5: "right",
    6: "center left",
    7: "center right",
    8: "lower center",
    9: "upper center",
    10: "center",
}


def condition_recipe_context(
    frame: Any,
    *,
    label_columns: Sequence[str] = ("unique_label", "plotting_label", "condition_reporter"),
    plot_family: str,
    recompute_controls: Mapping[str, str] | None = None,
    x_label_fields: Mapping[str, bool] | None = None,
) -> dict[str, object]:
    """Build explicit, stable condition metadata for a producer-owned recipe.

    Plotting modules call this with the dataframe that they intentionally use
    to group and label a graph.  ``unique_label`` is preferred because the
    transform constructs it from every experimental parameter, avoiding a
    display-only condition name as the identity.  This function deliberately
    records *available* conditions only; artists still need their own
    provenance before a plot can safely offer per-condition filtering.
    """
    columns = tuple(str(column) for column in label_columns)
    selected_column = next(
        (column for column in columns if column in getattr(frame, "columns", ())),
        None,
    )
    conditions: list[dict[str, str]] = []
    if selected_column is not None:
        seen = set()
        for raw_label in frame[selected_column].tolist():
            if raw_label is None:
                continue
            label = str(raw_label).strip()
            if not label or label.casefold() == "nan" or label in seen:
                continue
            seen.add(label)
            # ``unique_label`` is the transform-owned, full condition identity
            # (not a display label). Keeping it verbatim lets producer-created
            # artists and custom legend handles refer to the same stable ID.
            condition = {"id": label, "label": label}
            if "unique_label" in getattr(frame, "columns", ()):
                matching = frame[frame["unique_label"].astype(str) == label]
                if not matching.empty:
                    condition["label_metadata"] = label_metadata(matching.iloc[0])
                    condition["legend_metadata"] = legend_metadata(matching.iloc[0])
            conditions.append(condition)
    return {
        "plot_family": str(plot_family),
        "condition_identity": {
            "column": selected_column,
            "strategy": "producer_dataframe_unique_label",
        },
        "conditions": conditions,
        "recompute_controls": {
            str(name): str(stage)
            for name, stage in dict(recompute_controls or {}).items()
        },
        "x_label_fields": _json_value(dict(x_label_fields or {})),
    }


def artist_snapshot(ax) -> dict[str, set[int]]:
    """Record the artists present before one producer-owned plotting call."""
    return {
        "lines": {id(artist) for artist in ax.lines},
        "collections": {id(artist) for artist in ax.collections},
        "patches": {id(artist) for artist in ax.patches},
    }


def tag_new_condition_artists(
    ax,
    before: Mapping[str, set[int]],
    condition_ids: str | Sequence[str],
) -> None:
    """Attach producer-declared IDs to artists created by one plot call.

    One condition tags every new artist. Multiple IDs are only attached when
    the producer knows they align to the created artist's coordinate sequence;
    the recipe adapter validates that alignment before filtering.
    """
    ids = (
        tuple(str(value) for value in condition_ids if str(value))
        if isinstance(condition_ids, Sequence) and not isinstance(condition_ids, (str, bytes))
        else (str(condition_ids),)
    )
    if not ids:
        return
    created = []
    for name, artists in (("lines", ax.lines), ("collections", ax.collections), ("patches", ax.patches)):
        known = before.get(name, set())
        created.extend(artist for artist in artists if id(artist) not in known)
    for artist in created:
        if len(ids) == 1:
            setattr(artist, "_experiment_condition_id", ids[0])
        else:
            setattr(artist, "_experiment_condition_ids", ids)


def tag_errorbar_artists(container, condition_ids: str | Sequence[str]) -> None:
    """Tag lines, caps, and segment collections returned by ``errorbar``."""
    for position, group in enumerate(getattr(container, "lines", ())):
        if group is None:
            continue
        artists = group if isinstance(group, (list, tuple)) else (group,)
        for artist in artists:
            setattr(artist, "_experiment_artist_role", "uncertainty" if position > 0 else "data")
            if isinstance(condition_ids, Sequence) and not isinstance(condition_ids, (str, bytes)):
                setattr(artist, "_experiment_condition_ids", tuple(str(value) for value in condition_ids))
            else:
                setattr(artist, "_experiment_condition_id", str(condition_ids))


def tag_new_category_bars(
    ax,
    before: Mapping[str, set[int]],
    condition_ids: Sequence[str],
) -> None:
    """Tag bars using the producer-defined categorical order on the x axis."""
    for patch in ax.patches:
        if id(patch) in before.get("patches", set()):
            continue
        try:
            position = int(round(float(patch.get_x() + patch.get_width() / 2)))
        except (AttributeError, TypeError, ValueError):
            continue
        if 0 <= position < len(condition_ids):
            setattr(patch, "_experiment_condition_id", str(condition_ids[position]))


def tag_new_category_points(
    ax,
    before: Mapping[str, set[int]],
    condition_ids: Sequence[str],
) -> None:
    """Tag strip/scatter offsets using the producer-defined categorical order."""
    for collection in ax.collections:
        if id(collection) in before.get("collections", set()):
            continue
        offsets = collection.get_offsets()
        if offsets is None:
            continue
        point_ids = []
        for point in offsets:
            try:
                position = int(round(float(point[0])))
            except (IndexError, TypeError, ValueError):
                continue
            if 0 <= position < len(condition_ids):
                point_ids.append(str(condition_ids[position]))
        if point_ids:
            setattr(collection, "_experiment_condition_ids", tuple(point_ids))


def _json_value(value: Any) -> Any:
    """Convert common plotting values to JSON-compatible, finite data."""
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, (float, np.floating)):
        numeric = float(value)
        return numeric if math.isfinite(numeric) else None
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, Mapping):
        return {str(key): _json_value(item) for key, item in value.items()}
    if isinstance(value, (Sequence, np.ndarray)) and not isinstance(value, (str, bytes)):
        return [_json_value(item) for item in value]
    return str(value)


def _line_series(ax: matplotlib.axes.Axes) -> list[dict[str, object]]:
    series = []
    for position, line in enumerate(ax.get_lines(), start=1):
        x_values = _json_value(line.get_xdata(orig=False))
        y_values = _json_value(line.get_ydata(orig=False))
        if not x_values or not y_values:
            continue
        label = line.get_label()
        value = {
                "id": f"line-{position}",
                "mark": "line" if line.get_linestyle() not in {"", "None", "none"} else "point",
                "label": None if label.startswith("_") else label,
                "x": x_values,
                "y": y_values,
                "style": {
                    "color": _json_value(line.get_color()),
                    "alpha": _json_value(line.get_alpha()),
                    "linewidth": _json_value(line.get_linewidth()),
                    "linestyle": line.get_linestyle(),
                    "marker": line.get_marker(),
                    "markersize": _json_value(line.get_markersize()),
                    "zorder": _json_value(line.get_zorder()),
                },
        }
        value.update(_artist_conditions(line))
        series.append(value)
    return series


def _scatter_series(ax: matplotlib.axes.Axes) -> list[dict[str, object]]:
    series = []
    for position, collection in enumerate(ax.collections, start=1):
        if isinstance(collection, matplotlib.collections.LineCollection):
            segments = [
                _json_value(np.asarray(segment))
                for segment in collection.get_segments()
                if np.asarray(segment).ndim == 2 and np.asarray(segment).shape[1] >= 2
            ]
            if segments:
                value = {
                        "id": f"segments-{position}",
                        "mark": "segments",
                        "label": None,
                        "segments": segments,
                        "style": {
                            "color": _json_value(collection.get_colors()),
                            "alpha": _json_value(collection.get_alpha()),
                            "linewidth": _json_value(collection.get_linewidths()),
                            "linestyle": _json_value(collection.get_linestyles()),
                            "zorder": _json_value(collection.get_zorder()),
                        },
                }
                value.update(_artist_conditions(collection))
                series.append(value)
            continue
        if isinstance(collection, matplotlib.collections.PolyCollection):
            polygons = [
                _json_value(path.vertices)
                for path in collection.get_paths()
                if path.vertices.ndim == 2 and path.vertices.shape[1] >= 2
            ]
            if polygons:
                value = {
                        "id": f"polygon-{position}",
                        "mark": "polygon",
                        "label": None,
                        "polygons": polygons,
                        "style": {
                            "facecolor": _json_value(collection.get_facecolors()),
                            "edgecolor": _json_value(collection.get_edgecolors()),
                            "alpha": _json_value(collection.get_alpha()),
                        },
                }
                value.update(_artist_conditions(collection))
                series.append(value)
            continue
        offsets = collection.get_offsets()
        if offsets is None or len(offsets) == 0:
            continue
        array = np.asarray(offsets)
        if array.ndim != 2 or array.shape[1] < 2:
            continue
        label = collection.get_label()
        value = {
                "id": f"points-{position}",
                "mark": "point",
                "label": None if label.startswith("_") else label,
                "x": _json_value(array[:, 0]),
                "y": _json_value(array[:, 1]),
                "style": {
                    "alpha": _json_value(collection.get_alpha()),
                    "color": _json_value(collection.get_facecolors()),
                    "sizes": _json_value(
                        collection.get_sizes()
                        if hasattr(collection, "get_sizes")
                        else None
                    ),
                    "zorder": _json_value(collection.get_zorder()),
                },
        }
        value.update(_artist_conditions(collection))
        series.append(value)
    return series


def _bar_series(ax: matplotlib.axes.Axes) -> list[dict[str, object]]:
    values = []
    for patch in ax.patches:
        # ``Axes.patches`` also includes non-bar artists such as the Polygon
        # created by ``axvspan``.  Only Rectangle artists expose the bar
        # geometry captured below; including every Patch breaks recipes for
        # line plots with shaded overlays.
        if not isinstance(patch, Rectangle):
            continue
        width = patch.get_width()
        height = patch.get_height()
        if width == 0 and height == 0:
            continue
        value = {
                "x": _json_value(patch.get_x() + width / 2),
                "y": _json_value(height),
                "width": _json_value(width),
                "bottom": _json_value(patch.get_y()),
                "style": {
                    "color": _json_value(patch.get_facecolor()),
                    "alpha": _json_value(patch.get_alpha()),
                    "hatch": patch.get_hatch(),
                    "zorder": _json_value(patch.get_zorder()),
                },
        }
        value.update(_artist_conditions(patch))
        values.append(value)
    return [{"id": "bars", "mark": "bar", "values": values}] if values else []


def _span_series(ax: matplotlib.axes.Axes) -> list[dict[str, object]]:
    """Capture ``axvspan`` overlays, whose y coordinates use axes fractions."""
    spans = []
    for position, patch in enumerate(ax.patches, start=1):
        if not isinstance(patch, Polygon):
            continue
        vertices = np.asarray(patch.get_xy())
        if vertices.ndim != 2 or vertices.shape[1] < 2:
            continue
        x_values = vertices[:, 0]
        y_values = vertices[:, 1]
        # ``axvspan`` produces a Polygon in a blended data-x/axes-y transform.
        # Restricting to the normalized y range avoids interpreting arbitrary
        # data-coordinate Polygon patches as spans.
        if not np.all(np.isfinite(vertices)) or np.min(y_values) < 0 or np.max(y_values) > 1:
            continue
        x_start = float(np.min(x_values))
        x_end = float(np.max(x_values))
        if x_start >= x_end:
            continue
        spans.append(
            {
                "id": f"span-{position}",
                "mark": "span",
                "x_start": _json_value(x_start),
                "x_end": _json_value(x_end),
                "ymin": _json_value(float(np.min(y_values))),
                "ymax": _json_value(float(np.max(y_values))),
                "style": {
                    "color": _json_value(patch.get_facecolor()),
                    "alpha": _json_value(patch.get_alpha()),
                    "linewidth": _json_value(patch.get_linewidth()),
                    "linestyle": patch.get_linestyle(),
                    "zorder": _json_value(patch.get_zorder()),
                },
            }
        )
    return spans


def _artist_conditions(artist) -> dict[str, object]:
    """Return producer-supplied condition provenance for a rendered artist."""
    result = {}
    condition_id = getattr(artist, "_experiment_condition_id", None)
    if isinstance(condition_id, str) and condition_id:
        result["condition_id"] = condition_id
    else:
        condition_ids = getattr(artist, "_experiment_condition_ids", None)
        if isinstance(condition_ids, Sequence) and not isinstance(condition_ids, (str, bytes)):
            normalized = [str(value) for value in condition_ids if str(value)]
            if normalized:
                result["condition_ids"] = normalized
    role = getattr(artist, "_experiment_artist_role", None)
    if role in {"data", "uncertainty"}:
        result["role"] = role
    return result


def _text_style(text) -> dict[str, object]:
    return {
        "fontsize": _json_value(text.get_fontsize()),
        "fontweight": _json_value(text.get_fontweight()),
        "color": _json_value(text.get_color()),
    }


def _tick_label_style(labels) -> dict[str, object]:
    label = next((item for item in labels if item.get_text()), None)
    return _text_style(label) if label is not None else {}


def _axis_recipe(ax: matplotlib.axes.Axes) -> dict[str, object]:
    legend = ax.get_legend()
    legend_items = []
    if legend is not None:
        handles = getattr(legend, "legend_handles", None)
        if handles is None:
            handles = getattr(legend, "legendHandles", [])
        legend_conditions = getattr(ax, "_experiment_legend_conditions", {})
        for label, handle in zip(legend.get_texts(), handles):
            item: dict[str, object] = {"label": label.get_text()}
            if isinstance(handle, Line2D):
                item["mark"] = "line"
                item["style"] = {
                    "color": _json_value(handle.get_color()),
                    "linestyle": handle.get_linestyle(),
                    "marker": handle.get_marker(),
                    "linewidth": _json_value(handle.get_linewidth()),
                    "markersize": _json_value(handle.get_markersize()),
                }
            elif isinstance(handle, Patch):
                item["mark"] = "patch"
                item["style"] = {
                    "facecolor": _json_value(handle.get_facecolor()),
                    "edgecolor": _json_value(handle.get_edgecolor()),
                    "hatch": handle.get_hatch(),
                }
            else:
                continue
            condition_ids = legend_conditions.get(item["label"])
            if isinstance(condition_ids, Sequence) and not isinstance(condition_ids, (str, bytes)):
                item["condition_ids"] = [
                    str(value) for value in condition_ids if str(value)
                ]
            legend_items.append(item)
    return {
        "title": ax.get_title(),
        "title_style": _text_style(ax.title),
        "grid": any(line.get_visible() for line in [*ax.get_xgridlines(), *ax.get_ygridlines()]),
        "axisbelow": _json_value(ax.get_axisbelow()),
        "x": {
            "label": ax.get_xlabel(),
            "label_style": _text_style(ax.xaxis.label),
            "scale": ax.get_xscale(),
            "limits": _json_value(ax.get_xlim()),
            "ticks": _json_value(ax.get_xticks()),
            "tick_labels": [label.get_text() for label in ax.get_xticklabels()],
            "tick_label_style": _tick_label_style(ax.get_xticklabels()),
            "tick_label_rotation": _json_value(
                ax.get_xticklabels()[0].get_rotation()
                if ax.get_xticklabels()
                else None
            ),
        },
        "y": {
            "label": ax.get_ylabel(),
            "label_style": _text_style(ax.yaxis.label),
            "scale": ax.get_yscale(),
            "limits": _json_value(ax.get_ylim()),
            "ticks": _json_value(ax.get_yticks()),
            "tick_label_style": _tick_label_style(ax.get_yticklabels()),
        },
        "legend": {
            "identity_fields": _json_value(getattr(ax, "_experiment_legend_identity_fields", None)),
            "visible": legend is not None,
            "title": legend.get_title().get_text() if legend is not None else "",
            "location": _LEGEND_LOCATIONS.get(getattr(legend, "_loc", 0), "best"),
            "items": legend_items,
            "text_style": _tick_label_style(legend.get_texts()) if legend is not None else {},
            "title_style": _text_style(legend.get_title()) if legend is not None else {},
            "framealpha": _json_value(legend.get_frame().get_alpha()) if legend is not None else None,
        },
    }


def set_plot_recipe_context(
    figure: matplotlib.figure.Figure,
    context: Mapping[str, object],
) -> None:
    """Attach producer-provided source/encoding context to one figure."""
    setattr(figure, "_experiment_plot_recipe_context", _json_value(context))


def recipe_from_matplotlib(
    figure: matplotlib.figure.Figure,
    *,
    plot_key: str,
    title: str | None = None,
    producer: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Return one portable recipe from a fully rendered canonical figure."""
    if not figure.axes:
        raise ValueError("Cannot create a plot recipe from a figure without axes.")
    axes = figure.axes[0]
    width, height = figure.get_size_inches()
    context = getattr(figure, "_experiment_plot_recipe_context", {})
    if not isinstance(context, Mapping):
        context = {}
    return {
        "version": PLOT_RECIPE_VERSION,
        "plot_key": str(plot_key),
        "title": str(title or axes.get_title()),
        "renderer": "matplotlib",
        "figure": {"width_inches": _json_value(width), "height_inches": _json_value(height)},
        "axes": _axis_recipe(axes),
        "series": [
            *_line_series(axes),
            *_scatter_series(axes),
            *_bar_series(axes),
            *_span_series(axes),
        ],
        "conditions": _json_value(context.get("conditions", [])),
        "source": _json_value(context),
        "producer": _json_value(dict(producer or {})),
    }


def validate_plot_recipe(value: Mapping[str, object]) -> None:
    """Reject malformed recipes before they are stored in a plot index."""
    if value.get("version") != PLOT_RECIPE_VERSION:
        raise ValueError("Unsupported plot recipe version.")
    if not str(value.get("plot_key") or "").strip():
        raise ValueError("Plot recipe needs a plot_key.")
    if value.get("renderer") != "matplotlib":
        raise ValueError("Plot recipe renderer must be matplotlib.")
    if not isinstance(value.get("axes"), Mapping):
        raise ValueError("Plot recipe needs axes metadata.")
    if not isinstance(value.get("series"), list):
        raise ValueError("Plot recipe series must be a list.")
    conditions = value.get("conditions", [])
    if not isinstance(conditions, list):
        raise ValueError("Plot recipe conditions must be a list.")
    seen_condition_ids = set()
    for condition in conditions:
        if not isinstance(condition, Mapping):
            raise ValueError("Each plot recipe condition must be a mapping.")
        condition_id = condition.get("id")
        label = condition.get("label")
        if not isinstance(condition_id, str) or not condition_id.strip():
            raise ValueError("Each plot recipe condition needs a nonempty id.")
        if not isinstance(label, str) or not label.strip():
            raise ValueError("Each plot recipe condition needs a nonempty label.")
        if condition_id in seen_condition_ids:
            raise ValueError(f"Duplicate plot recipe condition id {condition_id!r}.")
        seen_condition_ids.add(condition_id)
