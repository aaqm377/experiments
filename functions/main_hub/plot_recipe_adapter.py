"""Render safe, plot-local visual edits from a stored canonical plot recipe.

This adapter is intentionally independent from Marimo and the iteration
registry.  It accepts immutable recipe data, validates a small override
surface, and returns a fresh in-memory Matplotlib figure or SVG.  A caller may
then preview it or hand the SVG to ``save_plot_iteration`` explicitly.
"""

from __future__ import annotations

from dataclasses import dataclass
from numbers import Real
import math
import re
from typing import Callable, Mapping, Sequence

import matplotlib
from matplotlib import colors as mcolors
from matplotlib import patheffects
from matplotlib.collections import LineCollection, PathCollection
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon

from functions.plotting.plot_recipes import PLOT_RECIPE_VERSION, validate_plot_recipe
from functions.plotting.svg_export import render_editable_svg, SVG_DATA_DPI, SVG_EXPORT_VERSION
from .plot_gradients import normalize_gradient, apply_condition_colors
from functions.plotting.plot_labels import (
    X_LABEL_FIELDS, format_fold_change_value, format_x_label, normalize_x_label_fields,
)
from functions.plotting.legend_labels import (
    ALL_LEGEND_FIELDS, format_legend_identity, legend_field_options, normalize_legend_fields,
)
from functions.main_hub.plot_artist_controls import prepare_artist_controls


_SCALES = {"linear", "log", "symlog", "logit"}
_FOLD_CHANGE_NAME = re.compile(r"\bfold\s+(?:change|ref(?:erence)?)\b", re.IGNORECASE)
_LEGEND_LOCATIONS = {
    "best",
    "upper right",
    "upper left",
    "lower left",
    "lower right",
    "right",
    "center left",
    "center right",
    "lower center",
    "upper center",
    "center",
}
_LINESTYLES = {"-", "--", "-.", ":", "", "None", "none"}
_MARKERS = {
    ".",
    ",",
    "o",
    "v",
    "^",
    "<",
    ">",
    "1",
    "2",
    "3",
    "4",
    "8",
    "s",
    "p",
    "P",
    "*",
    "h",
    "H",
    "+",
    "x",
    "X",
    "D",
    "d",
    "|",
    "_",
    "",
    "None",
    "none",
}
FONT_SIZE_FIELDS = (
    "title_fontsize", "x_tick_fontsize", "y_tick_fontsize", "x_label_fontsize",
    "y_label_fontsize", "legend_fontsize", "data_value_fontsize",
)
_OVERRIDE_FIELDS = {
    "line_width",
    "markers_visible", "standard_error_visible", "standard_error_colors", "half_value_line_visible",
    "gradient", "condition_colors", "point_borders",
    *FONT_SIZE_FIELDS,
    "legend_label_fields",
    "legend_identity_fields",
    "title",
    "xlabel",
    "ylabel",
    "xscale",
    "yscale",
    "xlim",
    "ylim",
    "grid",
    "legend",
    "figure",
    "series",
    "x_tick_rotation",
    "x_label_fields",
    "bar_timepoint",
    "light_interval",
    "light_schedule",
    "replace_light_overlay",
    "included_conditions",
    "auto_fit_conditions",
    "data_values_visible",
}
_SERIES_OVERRIDE_FIELDS = {
    "visible",
    "color",
    "alpha",
    "linewidth",
    "linestyle",
    "marker",
    "markersize",
    "size",
    "hatch",
}
_SUPPORTED_MARKS = {"line", "point", "bar", "errorbar", "segments", "polygon", "span"}
_STYLE_FIELDS_BY_MARK = {
    "line": {"visible", "color", "alpha", "linewidth", "linestyle", "marker", "markersize"},
    "point": {"visible", "color", "alpha", "size"},
    "bar": {"visible", "color", "alpha", "linewidth", "linestyle", "hatch"},
    "errorbar": {"visible", "color", "alpha", "linewidth", "linestyle"},
    "segments": {"visible", "color", "alpha", "linewidth", "linestyle"},
    "polygon": {"visible", "color", "alpha", "linewidth", "linestyle", "hatch"},
    "span": {"visible", "color", "alpha", "linewidth", "linestyle"},
}


class PlotRecipeAdapterError(ValueError):
    """Raised when a recipe or visual override cannot be safely rendered."""


@dataclass(frozen=True)
class RecipeRender:
    """A fresh, in-memory rendering and the normalized edit inputs behind it."""

    figure: Figure
    title: str
    overrides: dict[str, object]

    @property
    def renderer(self) -> dict[str, object]:
        return {
            "name": "plot_recipe_adapter",
            "recipe_version": PLOT_RECIPE_VERSION,
            "matplotlib_version": matplotlib.__version__,
            "svg_export": SVG_EXPORT_VERSION,
            "svg_data_dpi": SVG_DATA_DPI,
        }


def _mapping(value: object, *, field: str) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise PlotRecipeAdapterError(f"{field} must be a mapping.")
    return value


def _string(value: object, *, field: str, allow_empty: bool = True) -> str:
    if not isinstance(value, str):
        raise PlotRecipeAdapterError(f"{field} must be text.")
    result = value.strip()
    if not allow_empty and not result:
        raise PlotRecipeAdapterError(f"{field} cannot be empty.")
    return result


def _number(value: object, *, field: str, minimum: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise PlotRecipeAdapterError(f"{field} must be numeric.")
    result = float(value)
    if not math.isfinite(result):
        raise PlotRecipeAdapterError(f"{field} must be a finite number.")
    if minimum is not None and result < minimum:
        raise PlotRecipeAdapterError(f"{field} must be at least {minimum:g}.")
    return result


def _limits(value: object, *, field: str, scale: str) -> object:
    if value == "auto" or value is None:
        return "auto"
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)) or len(value) != 2:
        raise PlotRecipeAdapterError(f"{field} must be 'auto' or a two-number range.")
    low = _number(value[0], field=f"{field}[0]")
    high = _number(value[1], field=f"{field}[1]")
    if low >= high:
        raise PlotRecipeAdapterError(f"{field} must increase from low to high.")
    if scale in {"log", "logit"} and low <= 0:
        raise PlotRecipeAdapterError(f"{field} must be positive for {scale} scale.")
    return [low, high]


def _color(value: object, *, field: str) -> object:
    if isinstance(value, str) and value.strip():
        color = value.strip()
        # Older palettes and manually edited recipes sometimes store hex
        # without its leading '#'. Matplotlib rejects that form even though
        # the intended color is unambiguous.
        if re.fullmatch(r"(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})", color):
            color = f"#{color}"
        if mcolors.is_color_like(color):
            return color
        raise PlotRecipeAdapterError(f"{field} must be a valid Matplotlib color.")
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
        values = list(value)
        if len(values) in {3, 4} and all(isinstance(item, Real) for item in values):
            color = tuple(float(item) for item in values)
            if mcolors.is_color_like(color):
                return color
    raise PlotRecipeAdapterError(f"{field} must be a Matplotlib color string or RGB(A) tuple.")


def _style_override(value: object, *, series_marks: Mapping[str, str]) -> dict[str, object]:
    mapping = _mapping(value, field="series")
    normalized: dict[str, object] = {}
    for series_id, raw_style in mapping.items():
        if series_id not in series_marks:
            raise PlotRecipeAdapterError(f"Unknown recipe series {series_id!r}.")
        style = _mapping(raw_style, field=f"series.{series_id}")
        unsupported = set(style) - _SERIES_OVERRIDE_FIELDS
        if unsupported:
            raise PlotRecipeAdapterError(
                f"Unsupported style override(s) for {series_id}: {', '.join(sorted(unsupported))}."
            )
        inapplicable = set(style) - _STYLE_FIELDS_BY_MARK.get(series_marks[series_id], set())
        if inapplicable:
            raise PlotRecipeAdapterError(
                f"Style override(s) {', '.join(sorted(inapplicable))} do not apply to "
                f"{series_marks[series_id]} series {series_id!r}."
            )
        output: dict[str, object] = {}
        for name, item in style.items():
            if name == "visible":
                if not isinstance(item, bool):
                    raise PlotRecipeAdapterError(f"series.{series_id}.visible must be true or false.")
                output[name] = item
            elif name == "color":
                output[name] = _color(item, field=f"series.{series_id}.color")
            elif name == "alpha":
                alpha = _number(item, field=f"series.{series_id}.alpha", minimum=0)
                if alpha > 1:
                    raise PlotRecipeAdapterError(f"series.{series_id}.alpha cannot exceed 1.")
                output[name] = alpha
            elif name in {"linewidth", "markersize", "size"}:
                output[name] = _number(item, field=f"series.{series_id}.{name}", minimum=0)
            elif name == "linestyle":
                linestyle = _string(item, field=f"series.{series_id}.linestyle")
                if linestyle not in _LINESTYLES:
                    raise PlotRecipeAdapterError(f"Unsupported line style {linestyle!r}.")
                output[name] = linestyle
            elif name == "marker":
                marker = _string(item, field=f"series.{series_id}.marker")
                if marker not in _MARKERS:
                    raise PlotRecipeAdapterError(f"Unsupported marker {marker!r}.")
                output[name] = marker
            elif name == "hatch":
                output[name] = _string(item, field=f"series.{series_id}.hatch")
        normalized[str(series_id)] = output
    return normalized


def recipe_conditions(recipe: Mapping[str, object]) -> tuple[dict[str, str], ...]:
    """Return validated, producer-defined condition identities for a recipe."""
    raw_conditions = recipe.get("conditions", [])
    if not isinstance(raw_conditions, list):
        raise PlotRecipeAdapterError("recipe.conditions must be a list.")
    conditions: list[dict[str, str]] = []
    seen = set()
    for raw_condition in raw_conditions:
        condition = _mapping(raw_condition, field="recipe condition")
        condition_id = _string(condition.get("id"), field="recipe condition id", allow_empty=False)
        label = _string(condition.get("label"), field="recipe condition label", allow_empty=False)
        if condition_id in seen:
            raise PlotRecipeAdapterError(f"Duplicate recipe condition {condition_id!r}.")
        seen.add(condition_id)
        conditions.append({"id": condition_id, "label": label})
    return tuple(conditions)


def _series_condition_ids(series: Mapping[str, object]) -> tuple[str, ...]:
    condition_id = series.get("condition_id")
    if isinstance(condition_id, str) and condition_id:
        return (condition_id,)
    raw_ids = series.get("condition_ids")
    if isinstance(raw_ids, Sequence) and not isinstance(raw_ids, (str, bytes)):
        return tuple(str(value) for value in raw_ids if str(value))
    if str(series.get("mark")) == "bar":
        values = series.get("values")
        if isinstance(values, Sequence) and not isinstance(values, (str, bytes)):
            ids = []
            for raw_value in values:
                if isinstance(raw_value, Mapping):
                    value_id = raw_value.get("condition_id")
                    if isinstance(value_id, str) and value_id:
                        ids.append(value_id)
            return tuple(ids)
    return ()


def recipe_supports_condition_filter(recipe: Mapping[str, object]) -> bool:
    """Whether a recipe has enough explicit artist provenance to filter safely."""
    conditions = recipe_conditions(recipe)
    if not conditions:
        return False
    series = recipe.get("series", [])
    if not isinstance(series, list):
        return False
    return any(
        isinstance(item, Mapping) and _series_condition_ids(item)
        for item in series
    )


def _normalize_included_conditions(
    recipe: Mapping[str, object],
    value: object,
) -> list[str]:
    if not recipe_supports_condition_filter(recipe):
        raise PlotRecipeAdapterError(
            "Condition filtering requires a normal Plotting rerun to create condition provenance."
        )
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        raise PlotRecipeAdapterError("included_conditions must be a list of condition IDs.")
    available = [condition["id"] for condition in recipe_conditions(recipe)]
    requested = [
        _string(item, field="included_conditions item", allow_empty=False)
        for item in value
    ]
    unknown = sorted(set(requested) - set(available))
    if unknown:
        raise PlotRecipeAdapterError(
            f"Unknown included condition(s): {', '.join(unknown)}."
        )
    requested_set = set(requested)
    return [condition_id for condition_id in available if condition_id in requested_set]


def _light_interval_override(value: object) -> dict[str, object]:
    """Validate one plot-local interval drawn in axes-fraction coordinates."""
    interval = _mapping(value, field="light_interval")
    unsupported = set(interval) - {"start", "end", "position", "height", "color", "alpha"}
    if unsupported:
        raise PlotRecipeAdapterError(
            "light_interval accepts only start, end, position, height, color, and alpha."
        )
    start = _number(interval.get("start"), field="light_interval.start")
    end = _number(interval.get("end"), field="light_interval.end")
    if end <= start:
        raise PlotRecipeAdapterError("light_interval.end must be greater than start.")
    position = _string(
        interval.get("position", "top"), field="light_interval.position", allow_empty=False
    )
    if position not in {"top", "bottom"}:
        raise PlotRecipeAdapterError("light_interval.position must be 'top' or 'bottom'.")
    height = _number(interval.get("height", 0.045), field="light_interval.height", minimum=0)
    if not height or height > 1:
        raise PlotRecipeAdapterError("light_interval.height must be greater than 0 and at most 1.")
    alpha = _number(interval.get("alpha", 0.45), field="light_interval.alpha", minimum=0)
    if alpha > 1:
        raise PlotRecipeAdapterError("light_interval.alpha cannot exceed 1.")
    return {
        "start": start,
        "end": end,
        "position": position,
        "height": height,
        "color": _color(interval.get("color", "#3B82F6"), field="light_interval.color"),
        "alpha": alpha,
    }


def _light_schedule_override(value: object) -> dict[str, object]:
    """Validate a schedule while retaining values in its declared unit.

    This representation is safe to validate repeatedly, save, copy and reopen.
    Only the drawing boundary converts to the plot's hour-based time axis.
    """
    schedule = _mapping(value, field="light_schedule")
    schedule_type = _string(schedule.get("type"), field="light_schedule.type", allow_empty=False)
    unit = _string(schedule.get("unit", "hours"), field="light_schedule.unit", allow_empty=False)
    if unit not in {"hours", "minutes"}:
        raise PlotRecipeAdapterError("light_schedule.unit must be 'hours' or 'minutes'.")
    interval = _light_interval_override({
        "start": 0,
        "end": 1,
        "position": schedule.get("position", "top"),
        "height": schedule.get("height", 0.045),
        "color": schedule.get("color", "#3B82F6"),
        "alpha": schedule.get("alpha", 0.45),
    })
    intervals: list[list[float]] = []
    if schedule_type == "intervals":
        raw_intervals = schedule.get("intervals")
        if not isinstance(raw_intervals, Sequence) or isinstance(raw_intervals, (str, bytes)):
            raise PlotRecipeAdapterError("light_schedule.intervals must be a list of [start, end] pairs.")
        for raw in raw_intervals:
            pair = _limits(raw, field="light_schedule.intervals entry", scale="linear")
            if pair == "auto":
                raise PlotRecipeAdapterError("light_schedule intervals cannot be auto.")
            intervals.append([float(pair[0]), float(pair[1])])
    elif schedule_type == "duty_cycle":
        # Expanded duty schedules retain intervals in their declared unit too.
        if "intervals" in schedule and "start" not in schedule:
            raw_intervals = schedule["intervals"]
            if not isinstance(raw_intervals, Sequence) or isinstance(raw_intervals, (str, bytes)):
                raise PlotRecipeAdapterError("light_schedule.intervals must be a list of [start, end] pairs.")
            for raw in raw_intervals:
                pair = _limits(raw, field="light_schedule.intervals entry", scale="linear")
                if pair == "auto":
                    raise PlotRecipeAdapterError("light_schedule intervals cannot be auto.")
                intervals.append([float(pair[0]), float(pair[1])])
        else:
            start = _number(schedule.get("start"), field="light_schedule.start")
            end = _number(schedule.get("end"), field="light_schedule.end")
            light_duration = _number(schedule.get("light_duration"), field="light_schedule.light_duration", minimum=0)
            dark_duration = _number(schedule.get("dark_duration"), field="light_schedule.dark_duration", minimum=0)
            if end <= start or not light_duration or not dark_duration:
                raise PlotRecipeAdapterError("Duty-cycle end must follow start; light and dark durations must be positive.")
            period = light_duration + dark_duration
            if (not math.isfinite(period) or start + period <= start
                    or (end - start) / period > 10000):
                raise PlotRecipeAdapterError("Duty cycle must advance time and contain at most 10000 intervals.")
            current = start
            while current < end:
                next_time = min(current + light_duration, end)
                intervals.append([current, next_time])
                next_cycle = current + period
                if next_cycle <= current:
                    raise PlotRecipeAdapterError("Duty-cycle durations are too small to advance time.")
                current = next_cycle
    else:
        raise PlotRecipeAdapterError("light_schedule.type must be 'intervals' or 'duty_cycle'.")
    result = {
        "type": schedule_type,
        "unit": unit,
        "intervals": intervals,
        "position": interval["position"],
        "height": interval["height"],
        "color": interval["color"],
        "alpha": interval["alpha"],
    }
    if schedule_type == "duty_cycle" and "start" in schedule:
        result.update(
            {
                "start": schedule["start"],
                "end": schedule["end"],
                "light_duration": schedule["light_duration"],
                "dark_duration": schedule["dark_duration"],
            }
        )
    return result


def normalize_plot_recipe_overrides(
    recipe: Mapping[str, object],
    overrides: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Validate and normalize the limited visual edits supported by Stage 4."""
    try:
        validate_plot_recipe(recipe)
    except ValueError as error:
        raise PlotRecipeAdapterError(str(error)) from error
    axes = _mapping(recipe["axes"], field="recipe.axes")
    x_axis = _mapping(axes.get("x"), field="recipe.axes.x")
    y_axis = _mapping(axes.get("y"), field="recipe.axes.y")
    raw = dict(overrides or {})
    unsupported = set(raw) - _OVERRIDE_FIELDS
    if unsupported:
        raise PlotRecipeAdapterError(
            f"Unsupported plot override(s): {', '.join(sorted(unsupported))}."
        )
    normalized: dict[str, object] = {}
    if "point_borders" in raw:
        if not isinstance(raw["point_borders"], bool):
            raise PlotRecipeAdapterError("point_borders must be true or false.")
        normalized["point_borders"] = raw["point_borders"]
    if "line_width" in raw:
        width = None if raw["line_width"] is None else _number(raw["line_width"], field="Line width", minimum=0.1)
        if width is not None and width > 30:
            raise PlotRecipeAdapterError("Line width must be between 0.1 and 30 points.")
        normalized["line_width"] = width
    for name in ("markers_visible", "standard_error_visible", "half_value_line_visible"):
        if name in raw:
            if not isinstance(raw[name], bool):
                raise PlotRecipeAdapterError(f"{name} must be true or false.")
            normalized[name] = raw[name]
    if "standard_error_colors" in raw:
        colors = _mapping(raw["standard_error_colors"], field="standard_error_colors")
        available = {item["id"] for item in recipe_conditions(recipe)}
        if set(colors) - available:
            raise PlotRecipeAdapterError("Standard error colors contain unknown condition IDs.")
        normalized["standard_error_colors"] = {
            key: _color(value, field=f"standard_error_colors.{key}") for key, value in colors.items()}
    if "gradient" in raw:
        try:
            normalized["gradient"] = normalize_gradient(raw["gradient"])
        except ValueError as error:
            raise PlotRecipeAdapterError(str(error)) from error
        if normalized["gradient"]["enabled"] and not recipe_supports_condition_filter(recipe):
            raise PlotRecipeAdapterError("Gradient requires explicit condition-to-artist provenance; rerun Plotting.")
    if "condition_colors" in raw:
        colors = _mapping(raw["condition_colors"], field="condition_colors")
        available = {item["id"] for item in recipe_conditions(recipe)}
        if set(colors) - available:
            raise PlotRecipeAdapterError("Condition colors contain unknown condition IDs.")
        normalized["condition_colors"] = {
            key: _color(value, field=f"condition_colors.{key}") for key, value in colors.items()
        }
    for name in FONT_SIZE_FIELDS:
        if name in raw:
            size = _number(raw[name], field=name, minimum=1)
            if not math.isfinite(size) or size > 200:
                raise PlotRecipeAdapterError(f"{name} must be between 1 and 200 points.")
            normalized[name] = size
    if "data_values_visible" in raw:
        if not isinstance(raw["data_values_visible"], bool):
            raise PlotRecipeAdapterError("data_values_visible must be true or false.")
        normalized["data_values_visible"] = raw["data_values_visible"]
    for name in ("title", "xlabel", "ylabel"):
        if name in raw:
            normalized[name] = _string(raw[name], field=name)
    for name, fallback in (("xscale", x_axis.get("scale", "linear")), ("yscale", y_axis.get("scale", "linear"))):
        candidate = raw.get(name, fallback)
        scale = _string(candidate, field=name, allow_empty=False).casefold()
        if scale not in _SCALES:
            raise PlotRecipeAdapterError(f"Unsupported {name} {scale!r}.")
        if name in raw:
            normalized[name] = scale
    for name, scale in (
        ("xlim", str(normalized.get("xscale", x_axis.get("scale", "linear")))),
        ("ylim", str(normalized.get("yscale", y_axis.get("scale", "linear")))),
    ):
        if name in raw:
            normalized[name] = _limits(raw[name], field=name, scale=str(scale))
    if "grid" in raw:
        if not isinstance(raw["grid"], bool):
            raise PlotRecipeAdapterError("grid must be true or false.")
        normalized["grid"] = raw["grid"]
    if "x_tick_rotation" in raw:
        rotation = _number(
            raw["x_tick_rotation"],
            field="x_tick_rotation",
            minimum=-360,
        )
        if rotation > 360:
            raise PlotRecipeAdapterError(
                "x_tick_rotation must be between -360 and 360 degrees."
            )
        normalized["x_tick_rotation"] = rotation
    if "x_label_fields" in raw:
        fields = normalize_x_label_fields(raw["x_label_fields"])
        if fields is None or not isinstance(raw["x_label_fields"], Mapping):
            raise PlotRecipeAdapterError("x_label_fields must be a field-to-boolean mapping.")
        unknown = set(raw["x_label_fields"]) - set(X_LABEL_FIELDS)
        if unknown:
            raise PlotRecipeAdapterError(
                "Unsupported x_label_fields: " + ", ".join(sorted(unknown)) + "."
            )
        if not any(fields.values()):
            raise PlotRecipeAdapterError("Select at least one x-label field.")
        normalized["x_label_fields"] = fields
    if "legend_label_fields" in raw:
        selection = _mapping(raw["legend_label_fields"], field="legend_label_fields")
        if set(selection) - set(X_LABEL_FIELDS) or any(
            not isinstance(value, bool) for value in selection.values()
        ):
            raise PlotRecipeAdapterError("legend_label_fields must use supported fields and boolean values.")
        fields = normalize_x_label_fields(selection)
        if not any(fields.values()):
            raise PlotRecipeAdapterError("Select at least one legend-label field.")
        legend_items = _legend_with_condition_items(recipe, axes.get("legend", {})).get("items", [])
        if not _condition_label_metadata(recipe) or not any(
            isinstance(item, Mapping) and item.get("condition_ids") for item in legend_items
        ):
            raise PlotRecipeAdapterError(
                "Legend label fields require captured condition metadata; regenerate this plot first."
            )
        normalized["legend_label_fields"] = fields
    if "legend_identity_fields" in raw:
        selection = _mapping(raw["legend_identity_fields"], field="legend_identity_fields")
        if set(selection) - set(ALL_LEGEND_FIELDS) or any(not isinstance(value, bool) for value in selection.values()):
            raise PlotRecipeAdapterError("legend_identity_fields must use supported identity fields and boolean values.")
        fields = normalize_legend_fields(selection)
        if not any(fields.values()):
            raise PlotRecipeAdapterError("Select at least one legend identity field.")
        if any(enabled and name not in legend_field_options(recipe) for name, enabled in fields.items()):
            raise PlotRecipeAdapterError("The selected field is not part of this plot's legend identity.")
        metadata_by_id = _legend_identity_metadata(recipe)
        inferred_legend = _legend_items_with_inferred_conditions(
            _legend_with_condition_items(recipe, axes.get("legend", {})), metadata_by_id,
        )
        items = inferred_legend.get("items", [])
        if not metadata_by_id or not any(
            isinstance(item, Mapping) and item.get("condition_ids") for item in items
        ):
            raise PlotRecipeAdapterError(
                "Legend identity fields require recorded condition labels or identity metadata; regenerate this plot first."
            )
        normalized["legend_identity_fields"] = fields
    if "bar_timepoint" in raw:
        normalized["bar_timepoint"] = _number(
            raw["bar_timepoint"], field="bar_timepoint", minimum=0
        )
    if "light_interval" in raw:
        normalized["light_interval"] = _light_interval_override(raw["light_interval"])
    if "light_schedule" in raw:
        normalized["light_schedule"] = _light_schedule_override(raw["light_schedule"])
    if "replace_light_overlay" in raw:
        if not isinstance(raw["replace_light_overlay"], bool):
            raise PlotRecipeAdapterError("replace_light_overlay must be true or false.")
        normalized["replace_light_overlay"] = raw["replace_light_overlay"]
    if "legend" in raw:
        legend = _mapping(raw["legend"], field="legend")
        unsupported_legend = set(legend) - {"visible", "location", "title"}
        if unsupported_legend:
            raise PlotRecipeAdapterError("legend accepts only visible, location, and title.")
        result: dict[str, object] = {}
        if "visible" in legend:
            if not isinstance(legend["visible"], bool):
                raise PlotRecipeAdapterError("legend.visible must be true or false.")
            result["visible"] = legend["visible"]
        if "location" in legend:
            location = _string(legend["location"], field="legend.location", allow_empty=False)
            if location not in _LEGEND_LOCATIONS:
                raise PlotRecipeAdapterError(f"Unsupported legend location {location!r}.")
            result["location"] = location
        if "title" in legend:
            result["title"] = _string(legend["title"], field="legend.title")
        normalized["legend"] = result
    if "figure" in raw:
        figure = _mapping(raw["figure"], field="figure")
        if set(figure) - {"width_inches", "height_inches"}:
            raise PlotRecipeAdapterError("figure accepts only width_inches and height_inches.")
        result = {}
        for name in ("width_inches", "height_inches"):
            if name in figure:
                result[name] = _number(figure[name], field=f"figure.{name}", minimum=2)
                if result[name] > 30:
                    raise PlotRecipeAdapterError(f"figure.{name} cannot exceed 30 inches.")
        if not result:
            raise PlotRecipeAdapterError("figure must specify a width or height.")
        normalized["figure"] = result
    if "series" in raw:
        series = recipe.get("series")
        if not isinstance(series, list):
            raise PlotRecipeAdapterError("recipe.series must be a list.")
        normalized["series"] = _style_override(
            raw["series"],
            series_marks={
                str(item.get("id")): str(item.get("mark"))
                for item in series
                if isinstance(item, Mapping)
            },
        )
    if "included_conditions" in raw:
        normalized["included_conditions"] = _normalize_included_conditions(
            recipe,
            raw["included_conditions"],
        )
    if "auto_fit_conditions" in raw:
        if "included_conditions" not in raw:
            raise PlotRecipeAdapterError(
                "auto_fit_conditions requires an included_conditions override."
            )
        if not isinstance(raw["auto_fit_conditions"], bool):
            raise PlotRecipeAdapterError("auto_fit_conditions must be true or false.")
        normalized["auto_fit_conditions"] = raw["auto_fit_conditions"]
    return normalized


def _pairs(x_values: object, y_values: object) -> tuple[list[float], list[float]]:
    if not isinstance(x_values, Sequence) or not isinstance(y_values, Sequence):
        raise PlotRecipeAdapterError("Recipe series coordinates must be lists.")
    pairs = [
        (float(x), float(y))
        for x, y in zip(x_values, y_values)
        if isinstance(x, Real) and not isinstance(x, bool) and isinstance(y, Real) and not isinstance(y, bool)
    ]
    if not pairs:
        return [], []
    return [pair[0] for pair in pairs], [pair[1] for pair in pairs]


def _color_from_style(style: Mapping[str, object], name: str = "color") -> object | None:
    value = style.get(name)
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
        values = list(value)
        if values and isinstance(values[0], Sequence) and not isinstance(values[0], (str, bytes)):
            value = values[0]
    if value is None:
        return None
    try:
        return _color(value, field=f"recipe.style.{name}")
    except PlotRecipeAdapterError:
        return None


def _style_kwargs(style: Mapping[str, object], override: Mapping[str, object]) -> dict[str, object]:
    result: dict[str, object] = {}
    color = override.get("color", _color_from_style(style))
    if color is not None:
        result["color"] = color
    for name in (
        "alpha",
        "linewidth",
        "linestyle",
        "marker",
        "markersize",
        "hatch",
        "zorder",
    ):
        value = override.get(name, style.get(name))
        if value is not None:
            result[name] = value
    return result


def _text_kwargs(style: object) -> dict[str, object]:
    """Return safe baseline text properties captured from the canonical axes."""
    if not isinstance(style, Mapping):
        return {}
    result: dict[str, object] = {}
    size = style.get("fontsize")
    if isinstance(size, Real) and not isinstance(size, bool) and float(size) > 0:
        result["fontsize"] = float(size)
    weight = style.get("fontweight")
    if isinstance(weight, (str, int, float)) and not isinstance(weight, bool):
        result["fontweight"] = weight
    color = _color_from_style(style)
    if color is not None:
        result["color"] = color
    return result


def _tick_label_size(style: object) -> float | None:
    if not isinstance(style, Mapping):
        return None
    size = style.get("fontsize")
    if isinstance(size, Real) and not isinstance(size, bool) and float(size) > 0:
        return float(size)
    return None


def _active_condition_ids(
    series: Mapping[str, object],
    active_conditions: set[str] | None,
    *,
    count: int | None = None,
) -> list[str] | None:
    """Return aligned IDs for a series, or ``None`` for an unconditioned artist."""
    condition_id = series.get("condition_id")
    if isinstance(condition_id, str) and condition_id:
        return [condition_id] * count if count is not None else [condition_id]
    raw_ids = series.get("condition_ids")
    if not isinstance(raw_ids, Sequence) or isinstance(raw_ids, (str, bytes)):
        return None
    ids = [str(value) for value in raw_ids if str(value)]
    if count is not None and len(ids) != count:
        # Recipe capture only emits aligned IDs. A malformed/mismatched list is
        # not safely filterable, so retain it rather than guessing its mapping.
        return None
    return ids


def _is_included(condition_id: str | None, active_conditions: set[str] | None) -> bool:
    return active_conditions is None or condition_id is None or condition_id in active_conditions


def _filtered_pairs(series: Mapping[str, object], active_conditions: set[str] | None) -> tuple[list[float], list[float]]:
    x_values, y_values = _pairs(series.get("x"), series.get("y"))
    condition_ids = _active_condition_ids(series, active_conditions, count=len(x_values))
    if condition_ids is None:
        return x_values, y_values
    pairs = [
        (x, y)
        for x, y, condition_id in zip(x_values, y_values, condition_ids)
        if _is_included(condition_id, active_conditions)
    ]
    return [pair[0] for pair in pairs], [pair[1] for pair in pairs]


def _filtered_bar_positions(
    series: Sequence[object], active_conditions: set[str] | None,
) -> dict[float, float]:
    """Pack selected category bars into full-width, consecutive slots."""
    if active_conditions is None:
        return {}
    source_positions: set[float] = set()
    for raw_series in series:
        if not isinstance(raw_series, Mapping) or raw_series.get("mark") != "bar":
            continue
        values = raw_series.get("values")
        if not isinstance(values, Sequence) or isinstance(values, (str, bytes)):
            continue
        for value in values:
            if not isinstance(value, Mapping) or value.get("condition_id") not in active_conditions:
                continue
            x = value.get("x")
            if isinstance(x, Real) and not isinstance(x, bool):
                source_positions.add(float(x))
    return {position: float(index) for index, position in enumerate(sorted(source_positions))}


def _remap_bar_x_values(values: list[float], bar_positions: Mapping[float, float]) -> list[float]:
    return [bar_positions.get(value, value) for value in values]


def _render_series(
    axes,
    series: Mapping[str, object],
    override: Mapping[str, object],
    active_conditions: set[str] | None,
    point_borders: bool | None = None,
    bar_positions: Mapping[float, float] | None = None,
    data_value_label: Callable[[float], str] | None = None,
    data_value_fontsize: float | None = None,
) -> None:
    if override.get("visible") is False:
        return
    mark = _string(series.get("mark"), field="recipe series mark", allow_empty=False)
    if mark not in _SUPPORTED_MARKS:
        raise PlotRecipeAdapterError(f"Recipe mark {mark!r} is not supported by the adapter.")
    style = _mapping(series.get("style", {}), field="recipe series style")
    label = series.get("label") if isinstance(series.get("label"), str) else None
    kwargs = _style_kwargs(style, override)
    if label:
        kwargs["label"] = label
    if mark in {"line", "point"}:
        x_values, y_values = _filtered_pairs(series, active_conditions)
        if bar_positions:
            x_values = _remap_bar_x_values(x_values, bar_positions)
        if not x_values:
            return
        if mark == "line":
            kwargs.pop("hatch", None)
            if point_borders is not None:
                kwargs.update(markeredgecolor="black" if point_borders else "none",
                              markeredgewidth=1 if point_borders else 0)
            axes.plot(x_values, y_values, **kwargs)
        else:
            size = override.get("size", style.get("sizes"))
            if isinstance(size, Sequence) and not isinstance(size, (str, bytes)):
                size = list(size)[0] if list(size) else None
            if "markersize" in style and "sizes" not in style:
                # Matplotlib represents error-bar caps as marker-only lines.
                # Preserve the cap marker instead of turning it into dots.
                kwargs.pop("hatch", None)
                kwargs["linestyle"] = "none"
                # Error-bar caps are marker-only lines too; removing their
                # marker edges would erase the uncertainty caps themselves.
                if point_borders is not None and style.get("marker") not in {"_", "|", 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11}:
                    kwargs.update(markeredgecolor="black" if point_borders else "none",
                                  markeredgewidth=1 if point_borders else 0)
                axes.plot(x_values, y_values, **kwargs)
            else:
                if size is not None:
                    kwargs["s"] = size
                # Keep per-replicate face colors, including aligned arrays.
                raw_colors = style.get("color")
                if "color" not in override and isinstance(raw_colors, list) and raw_colors and isinstance(raw_colors[0], list):
                    color_ids = series.get("condition_ids")
                    if len(raw_colors) > 1 and isinstance(color_ids, list) and len(color_ids) == len(raw_colors):
                        raw_colors = [color for color, identity in zip(raw_colors, color_ids)
                                      if _is_included(str(identity), active_conditions)]
                    kwargs["color"] = raw_colors
                kwargs.pop("linewidth", None)
                kwargs.pop("linestyle", None)
                kwargs.pop("marker", None)
                kwargs.pop("markersize", None)
                kwargs.pop("hatch", None)
                if point_borders is not None:
                    kwargs.update(edgecolors="black" if point_borders else "none",
                                  linewidths=1 if point_borders else 0)
                axes.scatter(x_values, y_values, **kwargs)
        return
    if mark == "bar":
        values = series.get("values")
        if not isinstance(values, Sequence):
            raise PlotRecipeAdapterError("Bar recipe needs values.")
        for value in values:
            item = _mapping(value, field="bar value")
            condition_id = item.get("condition_id")
            if isinstance(condition_id, str) and not _is_included(condition_id, active_conditions):
                continue
            x = _number(item.get("x"), field="bar x")
            y = _number(item.get("y"), field="bar y")
            width = 0.8 if bar_positions and x in bar_positions else _number(
                item.get("width"), field="bar width", minimum=0,
            )
            x = bar_positions.get(x, x) if bar_positions else x
            bottom = _number(item.get("bottom", 0), field="bar bottom")
            bar_style = _mapping(item.get("style", style), field="bar style")
            bar_kwargs = _style_kwargs(bar_style, override)
            bar_kwargs.pop("marker", None)
            bar_kwargs.pop("markersize", None)
            axes.bar(x, y, width=width, bottom=bottom, **bar_kwargs)
            if data_value_label is not None:
                offset = 3 if y >= 0 else -3
                axes.annotate(
                    data_value_label(y), (x, bottom + y), xytext=(0, offset),
                    textcoords="offset points", ha="center",
                    va="bottom" if y >= 0 else "top",
                    fontsize=data_value_fontsize,
                    bbox={"facecolor": "white", "alpha": 0.5, "edgecolor": "none", "pad": 0.25},
                )
        return
    if mark == "errorbar":
        x_values, y_values = _pairs(series.get("x"), series.get("y"))
        raw_errors = series.get("yerr")
        if not isinstance(raw_errors, Sequence) or isinstance(raw_errors, (str, bytes)):
            raise PlotRecipeAdapterError("Error-bar recipe needs yerr values.")
        errors = [
            float(value)
            for value in raw_errors
            if isinstance(value, Real) and not isinstance(value, bool)
        ]
        if not x_values or len(errors) != len(x_values):
            raise PlotRecipeAdapterError("Error-bar recipe has misaligned coordinates.")
        condition_ids = _active_condition_ids(series, active_conditions, count=len(x_values))
        if condition_ids is not None:
            selected = [
                (x, y, error)
                for x, y, error, condition_id in zip(x_values, y_values, errors, condition_ids)
                if _is_included(condition_id, active_conditions)
            ]
            x_values = [value[0] for value in selected]
            y_values = [value[1] for value in selected]
            errors = [value[2] for value in selected]
        if not x_values:
            return
        if bar_positions:
            x_values = _remap_bar_x_values(x_values, bar_positions)
        kwargs.pop("marker", None)
        kwargs.pop("markersize", None)
        kwargs.pop("hatch", None)
        kwargs["fmt"] = "none"
        capsize = style.get("capsize", 5)
        if isinstance(capsize, Real) and not isinstance(capsize, bool):
            kwargs["capsize"] = float(capsize)
        axes.errorbar(x_values, y_values, yerr=errors, **kwargs)
        return
    if mark == "span":
        x_start = _number(series.get("x_start"), field="span x_start")
        x_end = _number(series.get("x_end"), field="span x_end")
        ymin = _number(series.get("ymin", 0), field="span ymin", minimum=0)
        ymax = _number(series.get("ymax", 1), field="span ymax", minimum=0)
        if x_start >= x_end or ymin >= ymax or ymax > 1:
            raise PlotRecipeAdapterError("Span recipe has invalid bounds.")
        kwargs.pop("marker", None)
        kwargs.pop("markersize", None)
        kwargs.pop("hatch", None)
        axes.axvspan(x_start, x_end, ymin=ymin, ymax=ymax, **kwargs)
        return
    if mark == "segments":
        raw_segments = series.get("segments")
        if not isinstance(raw_segments, Sequence):
            raise PlotRecipeAdapterError("Segment recipe needs segments.")
        condition_ids = _active_condition_ids(
            series,
            active_conditions,
            count=len(raw_segments),
        )
        segments = []
        for position, raw_segment in enumerate(raw_segments):
            if condition_ids is not None and not _is_included(
                condition_ids[position], active_conditions
            ):
                continue
            if not isinstance(raw_segment, Sequence) or len(raw_segment) < 2:
                continue
            x_values, y_values = _pairs(
                [point[0] for point in raw_segment if isinstance(point, Sequence) and len(point) >= 2],
                [point[1] for point in raw_segment if isinstance(point, Sequence) and len(point) >= 2],
            )
            if len(x_values) >= 2:
                if bar_positions:
                    x_values = _remap_bar_x_values(x_values, bar_positions)
                segments.append(list(zip(x_values, y_values)))
        if segments:
            # Matplotlib serializes a solid LineCollection pattern as
            # ``[[0.0, None]]``; that representation is not accepted again by
            # the constructor. Explicit user overrides remain simple strings.
            if not isinstance(kwargs.get("linestyle"), str):
                kwargs.pop("linestyle", None)
            kwargs.pop("marker", None)
            kwargs.pop("markersize", None)
            kwargs.pop("hatch", None)
            axes.add_collection(LineCollection(segments, **kwargs))
        return
    polygons = series.get("polygons")
    if not isinstance(polygons, Sequence):
        raise PlotRecipeAdapterError("Polygon recipe needs polygons.")
    facecolor = _color_from_style(style, "facecolor")
    edgecolor = _color_from_style(style, "edgecolor")
    kwargs.pop("color", None)
    kwargs.pop("marker", None)
    kwargs.pop("markersize", None)
    if facecolor is not None:
        kwargs["facecolor"] = facecolor
    if edgecolor is not None:
        kwargs["edgecolor"] = edgecolor
    condition_ids = _active_condition_ids(
        series,
        active_conditions,
        count=len(polygons),
    )
    for position, raw_polygon in enumerate(polygons):
        if condition_ids is not None and not _is_included(
            condition_ids[position], active_conditions
        ):
            continue
        if not isinstance(raw_polygon, Sequence):
            continue
        x_values, y_values = _pairs(
            [point[0] for point in raw_polygon if isinstance(point, Sequence) and len(point) >= 2],
            [point[1] for point in raw_polygon if isinstance(point, Sequence) and len(point) >= 2],
        )
        if len(x_values) >= 3:
            axes.add_patch(Polygon(list(zip(x_values, y_values)), closed=True, **kwargs))


def _apply_recipe_ticks(axes, axis_recipe: Mapping[str, object], axis_name: str) -> None:
    ticks = axis_recipe.get("ticks")
    if not isinstance(ticks, Sequence) or isinstance(ticks, (str, bytes)):
        return
    numeric_ticks = [float(value) for value in ticks if isinstance(value, Real) and not isinstance(value, bool)]
    if not numeric_ticks:
        return
    if axis_name == "x":
        labels = axis_recipe.get("tick_labels")
        if isinstance(labels, Sequence) and not isinstance(labels, (str, bytes)) and len(labels) == len(numeric_ticks):
            axes.set_xticks(numeric_ticks, [str(label) for label in labels])
        else:
            axes.set_xticks(numeric_ticks)
    else:
            axes.set_yticks(numeric_ticks)


def _uses_continuous_x_axis(series: Sequence[object], x_recipe: Mapping[str, object]) -> bool:
    """Keep category labels for condition bars, including those with overlays."""
    if any(isinstance(item, Mapping) and item.get("mark") == "bar" and _series_condition_ids(item)
           for item in series):
        return False
    if any(
        isinstance(item, Mapping)
        and item.get("mark") in {"line", "point", "errorbar", "segments", "span"}
        for item in series
    ):
        return True
    # Standalone numeric bar plots can also use a continuous range. Legacy
    # category bars instead carry names or values different from the positions.
    ticks = x_recipe.get("ticks")
    labels = x_recipe.get("tick_labels")
    if not isinstance(ticks, (list, tuple)) or not isinstance(labels, (list, tuple)):
        return False
    try:
        return bool(ticks) and len(ticks) == len(labels) and all(
            math.isclose(float(tick), float(str(label).replace("−", "-")), abs_tol=1e-9)
            for tick, label in zip(ticks, labels)
        )
    except (ValueError, TypeError):
        return False


def _apply_filtered_bar_ticks(
    axes,
    series: Sequence[object],
    x_recipe: Mapping[str, object],
    active_conditions: set[str] | None,
    bar_positions: Mapping[float, float],
) -> None:
    """Keep only category labels whose explicitly tagged bars remain visible."""
    if active_conditions is None:
        return
    raw_ticks = x_recipe.get("ticks")
    raw_labels = x_recipe.get("tick_labels")
    if not isinstance(raw_ticks, Sequence) or isinstance(raw_ticks, (str, bytes)):
        return
    if not isinstance(raw_labels, Sequence) or isinstance(raw_labels, (str, bytes)):
        return
    tick_labels = {
        float(tick): str(label)
        for tick, label in zip(raw_ticks, raw_labels)
        if isinstance(tick, Real) and not isinstance(tick, bool)
    }
    selected: list[tuple[float, str]] = []
    seen = set()
    for raw_series in series:
        if not isinstance(raw_series, Mapping) or raw_series.get("mark") != "bar":
            continue
        values = raw_series.get("values")
        if not isinstance(values, Sequence) or isinstance(values, (str, bytes)):
            continue
        for raw_value in values:
            if not isinstance(raw_value, Mapping):
                continue
            condition_id = raw_value.get("condition_id")
            if not isinstance(condition_id, str) or condition_id not in active_conditions:
                continue
            x = raw_value.get("x")
            if not isinstance(x, Real) or isinstance(x, bool):
                continue
            source_x = float(x)
            x_value = bar_positions.get(source_x, source_x)
            if x_value in seen:
                continue
            seen.add(x_value)
            label = min(tick_labels, key=lambda tick: abs(tick - source_x), default=source_x)
            selected.append((x_value, tick_labels.get(label, str(x_value))))
    if selected:
        axes.set_xticks(
            [item[0] for item in selected],
            [item[1] for item in selected],
        )


def _apply_bar_label_fields(
    axes,
    recipe: Mapping[str, object],
    series: Sequence[object],
    fields: Mapping[str, bool],
    active_conditions: set[str] | None,
    bar_positions: Mapping[float, float],
) -> None:
    """Replace bar tick text from captured condition metadata only."""
    raw_conditions = recipe.get("conditions")
    if not isinstance(raw_conditions, Sequence) or isinstance(raw_conditions, (str, bytes)):
        return
    metadata_by_id = {
        str(item.get("id")): item.get("label_metadata")
        for item in raw_conditions
        if isinstance(item, Mapping) and isinstance(item.get("label_metadata"), Mapping)
    }
    selected: list[tuple[float, str]] = []
    seen = set()
    for raw_series in series:
        if not isinstance(raw_series, Mapping) or raw_series.get("mark") != "bar":
            continue
        values = raw_series.get("values")
        if not isinstance(values, Sequence) or isinstance(values, (str, bytes)):
            continue
        for value in values:
            if not isinstance(value, Mapping):
                continue
            condition_id = str(value.get("condition_id") or "")
            x = value.get("x")
            metadata = metadata_by_id.get(condition_id)
            if (
                not condition_id
                or active_conditions is not None and condition_id not in active_conditions
                or not isinstance(x, Real)
                or isinstance(x, bool)
                or not isinstance(metadata, Mapping)
                or float(x) in seen
            ):
                continue
            source_x = float(x)
            x_value = bar_positions.get(source_x, source_x)
            if x_value in seen:
                continue
            seen.add(x_value)
            selected.append((x_value, format_x_label(metadata, fields)))
    if selected:
        axes.set_xticks([item[0] for item in selected], [item[1] for item in selected])


def _condition_label_metadata(recipe: Mapping[str, object], key: str = "label_metadata") -> dict[str, object]:
    return {
        str(item["id"]): item[key]
        for item in recipe.get("conditions", [])
        if isinstance(item, Mapping) and isinstance(item.get(key), Mapping)
    }


def _legacy_identity_metadata(value: Mapping[str, object]) -> dict[str, str]:
    """Recover safe identity components from an older recipe's label metadata.

    Plot recipes predating raw legend metadata still preserve condition labels
    such as ``IPTG (20µM)``.  Those labels are immutable recipe data, so
    splitting their numeric value and units is a visual-only compatibility
    fallback; it never guesses a control classification or changes grouping.
    """
    result = {field: "" for field in ALL_LEGEND_FIELDS}
    result["condition_reporter"] = str(value.get("condition_reporter", "")).strip()
    for number in ("1", "2"):
        raw = str(value.get(f"parameter_{number}", "")).strip()
        match = re.fullmatch(r"(.*?)\s*\(([^()]*)\)", raw)
        name, detail = (match.group(1).strip(), match.group(2).strip()) if match else (raw, "")
        result[f"parameter_{number}"] = name
        numeric = re.fullmatch(r"([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)\s*(.*)", detail)
        if numeric:
            result[f"parameter_{number}_value"] = numeric.group(1)
            result[f"parameter_{number}_units"] = numeric.group(2).strip()
    return result


def _legend_identity_metadata(recipe: Mapping[str, object]) -> dict[str, object]:
    """Return captured metadata, or a deterministic legacy-label fallback."""
    captured = _condition_label_metadata(recipe, "legend_metadata")
    if captured:
        return captured
    return {
        str(item["id"]): _legacy_identity_metadata(item["label_metadata"])
        for item in recipe.get("conditions", [])
        if isinstance(item, Mapping)
        and isinstance(item.get("id"), str)
        and isinstance(item.get("label_metadata"), Mapping)
    }


def _legend_with_condition_items(
    recipe: Mapping[str, object], legend: object,
) -> dict[str, object]:
    """Build legend keys from recorded artists when the producer omitted a legend."""
    legend = dict(legend) if isinstance(legend, Mapping) else {}
    if legend.get("items"):
        return legend
    series = recipe.get("series", [])
    is_bar = any(artist.get("mark") == "bar" for artist in series)
    by_condition = {}
    for artist in series:
        mark = artist.get("mark")
        if is_bar:
            if mark != "bar":
                continue
            samples = artist.get("values", [])
        elif mark in {"line", "point"} and artist.get("role") != "uncertainty":
            samples = (artist,)
        else:
            continue
        for sample in samples:
            identities = _series_condition_ids(sample)
            if len(identities) == 1:
                by_condition.setdefault(identities[0], sample.get("style", artist.get("style", {})))
    legend["items"] = [
        {"label": condition["label"].replace("\n", " · "), "condition_ids": [condition["id"]],
         "mark": "patch" if is_bar else "line", "style": by_condition[condition["id"]]}
        for condition in recipe_conditions(recipe) if condition["id"] in by_condition
    ]
    return legend


def _legend_items_with_inferred_conditions(
    legend_recipe: Mapping[str, object], metadata_by_id: Mapping[str, object],
) -> dict[str, object]:
    """Link legacy legend entries when their recorded condition name is unique."""
    resolved = dict(legend_recipe)
    raw_items = legend_recipe.get("items")
    if not isinstance(raw_items, Sequence) or isinstance(raw_items, (str, bytes)):
        return resolved
    items: list[object] = []
    for raw_item in raw_items:
        if not isinstance(raw_item, Mapping):
            items.append(raw_item)
            continue
        item = dict(raw_item)
        linked = item.get("condition_ids")
        if isinstance(linked, Sequence) and not isinstance(linked, (str, bytes)) and linked:
            items.append(item)
            continue
        label = item.get("label")
        identity = str(label).split("|", 1)[0].strip() if isinstance(label, str) else ""
        inferred = [
            condition_id for condition_id, metadata in metadata_by_id.items()
            if isinstance(metadata, Mapping)
            and str(metadata.get("condition_reporter", "")).strip() == identity
        ]
        if inferred:
            item["condition_ids"] = inferred
        items.append(item)
    resolved["items"] = items
    return resolved


def _legend_handles(
    legend_recipe: Mapping[str, object],
    active_conditions: set[str] | None,
    series: Sequence[object],
    series_overrides: Mapping[str, object],
    metadata_by_id: Mapping[str, object],
    label_fields: Mapping[str, bool] | None,
    identity_fields: bool = False,
    field_order: Sequence[str] = ALL_LEGEND_FIELDS,
) -> tuple[list[object], list[str]]:
    raw_items = legend_recipe.get("items")
    if not isinstance(raw_items, Sequence) or isinstance(raw_items, (str, bytes)):
        return [], []
    handles: list[object] = []
    labels: list[str] = []
    seen_conditions: set[tuple] = set()

    def style_for_conditions(condition_ids: set[str], legend_mark: object) -> dict[str, object] | None:
        """Find the rendered style for the first linked visible artist.

        Bar recipes store one artist with one style per value, rather than one
        series per condition. Looking only at ``series.condition_id`` therefore
        leaves grouped bar legend swatches at their pre-editor color.
        """
        # Prefer a matching artist so mixed plots keep the distinct colors
        # and line styles of the data represented by each swatch.
        preferred_mark = "line" if legend_mark == "line" else "bar"
        for raw_series in sorted(series, key=lambda item: not (
            isinstance(item, Mapping) and item.get("mark") == preferred_mark
        )):
            if not isinstance(raw_series, Mapping):
                continue
            series_id = str(raw_series.get("id"))
            override = series_overrides.get(series_id)
            series_condition = raw_series.get("condition_id")
            if (
                series_condition in condition_ids
                and _is_included(str(series_condition), active_conditions)
            ):
                style = raw_series.get("style")
                resolved = dict(style) if isinstance(style, Mapping) else {}
                if isinstance(override, Mapping):
                    resolved.update(override)
                return resolved
            if raw_series.get("mark") != "bar":
                continue
            values = raw_series.get("values")
            if not isinstance(values, Sequence) or isinstance(values, (str, bytes)):
                continue
            for raw_value in values:
                if (
                    not isinstance(raw_value, Mapping)
                    or raw_value.get("condition_id") not in condition_ids
                    or not _is_included(str(raw_value.get("condition_id")), active_conditions)
                ):
                    continue
                style = raw_value.get("style", raw_series.get("style", {}))
                resolved = dict(style) if isinstance(style, Mapping) else {}
                if isinstance(override, Mapping):
                    resolved.update(override)
                return resolved
        return None

    for raw_item in raw_items:
        item = _mapping(raw_item, field="recipe legend item")
        label = item.get("label")
        if not isinstance(label, str):
            continue
        raw_condition_ids = item.get("condition_ids")
        if (
            active_conditions is not None
            and isinstance(raw_condition_ids, Sequence)
            and not isinstance(raw_condition_ids, (str, bytes))
            and not any(str(value) in active_conditions for value in raw_condition_ids)
        ):
            continue
        style = _mapping(item.get("style", {}), field="recipe legend style")
        resolved_style = dict(style)
        condition_ids = (
            {str(value) for value in raw_condition_ids}
            if isinstance(raw_condition_ids, Sequence) and not isinstance(raw_condition_ids, (str, bytes))
            else set()
        )
        if label_fields is not None and condition_ids:
            selected_labels = []
            for condition_id in sorted(condition_ids):
                if not _is_included(condition_id, active_conditions):
                    continue
                metadata = metadata_by_id.get(condition_id)
                if not isinstance(metadata, Mapping):
                    raise PlotRecipeAdapterError(
                        "Legend label fields require captured metadata for every linked condition; regenerate this plot first."
                    )
                text = (format_legend_identity(metadata, label_fields, order=field_order) if identity_fields
                        else format_x_label(metadata, label_fields))
                if not text:
                    raise PlotRecipeAdapterError("The selected legend fields are empty for a plotted condition.")
                if text not in selected_labels:
                    selected_labels.append(text)
            label = " / ".join(selected_labels)
        # The condition-table editor changes recipe series. Reuse that exact
        # rendered style for the matching legend item, including bar values
        # that each carry their own condition ID and color.
        mark = item.get("mark")
        linked_style = style_for_conditions(condition_ids, mark)
        if linked_style is not None:
            resolved_style.update(linked_style)
        if mark == "line":
            handle = Line2D([], [], **_style_kwargs(resolved_style, {}))
            swatch = ("line", mcolors.to_rgba(handle.get_color(), handle.get_alpha()),
                      handle.get_linestyle(), handle.get_linewidth(), repr(handle.get_marker()),
                      handle.get_markersize())
        elif mark == "patch":
            # Condition recoloring writes the portable ``color`` property.
            # Prefer it over the captured patch facecolor so the legend and
            # rendered condition use the same custom HEX value.
            facecolor = (
                _color_from_style(resolved_style, "color")
                or _color_from_style(resolved_style, "facecolor")
            )
            handle = Patch(facecolor=facecolor, hatch=resolved_style.get("hatch"))
            swatch = ("patch", handle.get_facecolor(), handle.get_hatch())
        else:
            continue
        if condition_ids:
            key = (label, swatch)
            if key in seen_conditions:
                continue
            seen_conditions.add(key)
        handles.append(handle)
        labels.append(label)
    return handles, labels


def _outline_legend_swatches(legend) -> None:
    """Give pale legend samples contrast without styling the plotted artists."""
    handles = getattr(legend, "legend_handles", None)
    if handles is None:
        handles = legend.legendHandles
    for handle in handles:
        if isinstance(handle, (Patch, PathCollection)):
            handle.set_edgecolor("#333333")
            handle.set_linewidth(0.8)
        elif isinstance(handle, Line2D):
            handle.set_path_effects([
                patheffects.withStroke(linewidth=handle.get_linewidth() + 1, foreground="#333333"),
            ])


def _apply_limits_if_valid(
    setter,
    limits: object,
    *,
    field: str,
    scale: str,
) -> None:
    """Apply captured limits only when they remain valid for the active scale.

    A canonical linear plot can legitimately have a zero or negative bound.
    If an editor changes that axis to log, retaining the old bound would make
    Matplotlib emit a warning and silently ignore part of the requested range.
    In that case leave the autoscaled positive data extent in place instead.
    Explicit editor overrides have already been validated upstream.
    """
    if limits == "auto" or limits is None:
        return
    try:
        _limits(limits, field=field, scale=scale)
    except PlotRecipeAdapterError:
        return
    setter(limits)


def _render_light_interval(axes, interval: Mapping[str, object]) -> None:
    """Draw one editor-added light interval without changing recipe data."""
    height = float(interval["height"])
    if interval["position"] == "top":
        ymin, ymax = 1 - height, 1
    else:
        ymin, ymax = 0, height
    axes.axvspan(
        float(interval["start"]),
        float(interval["end"]),
        ymin=ymin,
        ymax=ymax,
        color=interval["color"],
        alpha=float(interval["alpha"]),
        linewidth=0,
        zorder=1.5,
        label="_editor_light_interval",
    )


def _render_light_schedule(axes, schedule: Mapping[str, object]) -> None:
    """Draw the selected schedule only; schedule tabs never combine outputs."""
    scale = 1 / 60 if schedule["unit"] == "minutes" else 1.0
    for start, end in schedule["intervals"]:
        _render_light_interval(
            axes,
            {
                "start": start * scale,
                "end": end * scale,
                "position": schedule["position"],
                "height": schedule["height"],
                "color": schedule["color"],
                "alpha": schedule["alpha"],
            },
        )


def is_half_value_line(recipe: Mapping[str, object], series: Mapping[str, object]) -> bool:
    """Recognize the axes-relative half-value line in legacy normalized recipes."""
    return ("normalized" in str(recipe.get("plot_key", "")).lower()
            and series.get("mark") == "line" and not _series_condition_ids(series)
            and series.get("x") == [0.0, 1.0] and series.get("y") == [0.5, 0.5]
            and str(series.get("style", {}).get("color", "")).lower() == "red")


def render_plot_recipe(
    recipe: Mapping[str, object],
    overrides: Mapping[str, object] | None = None,
) -> RecipeRender:
    """Rebuild one canonical recipe with safe visual-only overrides."""
    normalized = normalize_plot_recipe_overrides(recipe, overrides)
    recipe = apply_condition_colors(
        recipe, normalized.get("gradient"), normalized.get("condition_colors"), normalized.get("included_conditions"),
    )
    recipe, effective_series_overrides = prepare_artist_controls(
        recipe, normalized.get("series", {}),
        markers_visible=normalized.get("markers_visible", True),
        standard_error_visible=normalized.get("standard_error_visible", True),
        standard_error_colors=normalized.get("standard_error_colors"),
        line_width=normalized.get("line_width"))
    axes_recipe = _mapping(recipe["axes"], field="recipe.axes")
    x_recipe = _mapping(axes_recipe.get("x"), field="recipe.axes.x")
    y_recipe = _mapping(axes_recipe.get("y"), field="recipe.axes.y")
    figure_recipe = _mapping(recipe.get("figure", {}), field="recipe.figure")
    figure_override = _mapping(normalized.get("figure", {}), field="figure")
    width = _number(figure_override.get("width_inches", figure_recipe.get("width_inches", 8)), field="figure.width_inches", minimum=2)
    height = _number(figure_override.get("height_inches", figure_recipe.get("height_inches", 5)), field="figure.height_inches", minimum=2)
    figure = Figure(figsize=(width, height))
    axes = figure.add_subplot(1, 1, 1)
    active_conditions = (
        set(normalized["included_conditions"])
        if "included_conditions" in normalized
        else None
    )
    auto_fit_conditions = bool(normalized.get("auto_fit_conditions", False))
    series = recipe.get("series")
    if not isinstance(series, list):
        raise PlotRecipeAdapterError("recipe.series must be a list.")
    bar_positions = _filtered_bar_positions(series, active_conditions)
    series_overrides = effective_series_overrides
    data_value_label = None
    if normalized.get("data_values_visible", False):
        # The saved recipe identifies the measurement even if the editor
        # overrides the plot title or removes the Y-axis label.
        labels = (recipe.get("plot_key", ""), axes_recipe.get("title", ""), y_recipe.get("label", ""))
        fold_change = any(_FOLD_CHANGE_NAME.search(re.sub(r"[_/-]", " ", str(label))) for label in labels)
        data_value_label = format_fold_change_value if fold_change else "{:g}".format
    data_value_fontsize = normalized.get("data_value_fontsize")
    layer_order = {"bar": 0, "segments": 1, "errorbar": 2, "line": 3, "point": 4, "polygon": 5, "span": 6}
    ordered_series = sorted(
        enumerate(series),
        key=lambda item: (
            layer_order.get(
                str(item[1].get("mark")) if isinstance(item[1], Mapping) else "",
                99,
            ),
            item[0],
        ),
    )
    for _position, item in ordered_series:
        series_item = _mapping(item, field="recipe series")
        if is_half_value_line(recipe, series_item):
            style_override = _mapping(series_overrides.get(str(series_item.get("id")), {}), field="series override")
            if normalized.get("half_value_line_visible", True) and style_override.get("visible", True):
                axes.axhline(0.5, **_style_kwargs(_mapping(series_item.get("style", {}), field="series style"), style_override))
            continue
        if normalized.get("replace_light_overlay") and series_item.get("mark") == "span":
            continue
        _render_series(
            axes,
            series_item,
            _mapping(series_overrides.get(str(series_item.get("id")), {}), field="series override"),
            active_conditions,
            normalized.get("point_borders"),
            bar_positions,
            data_value_label,
            data_value_fontsize,
        )
    title_kwargs = _text_kwargs(axes_recipe.get("title_style"))
    if "title_fontsize" in normalized:
        title_kwargs["fontsize"] = normalized["title_fontsize"]
    axes.set_title(
        str(normalized.get("title", axes_recipe.get("title", recipe.get("title", "")))),
        **title_kwargs,
    )
    axes.set_xlabel(
        str(normalized.get("xlabel", x_recipe.get("label", ""))),
        **_text_kwargs(x_recipe.get("label_style")),
    )
    axes.set_ylabel(
        str(normalized.get("ylabel", y_recipe.get("label", ""))),
        **_text_kwargs(y_recipe.get("label_style")),
    )
    xscale = str(normalized.get("xscale", x_recipe.get("scale", "linear")))
    yscale = str(normalized.get("yscale", y_recipe.get("scale", "linear")))
    axes.set_xscale(xscale)
    axes.set_yscale(yscale)
    axes.relim()
    axes.autoscale_view()
    if not auto_fit_conditions:
        # Leave the scale's locator and formatter in place for edited numeric
        # axes. Captured ticks are fixed to the old view and can leave a new
        # range without labels. Category ticks still name the recorded bars.
        x_limits = normalized.get("xlim", x_recipe.get("limits", "auto"))
        y_limits = normalized.get("ylim", y_recipe.get("limits", "auto"))
        if x_limits != "auto" and (
            {"xlim", "xscale"}.isdisjoint(normalized) or not _uses_continuous_x_axis(series, x_recipe)
        ):
            _apply_recipe_ticks(axes, x_recipe, "x")
        if y_limits != "auto" and {"ylim", "yscale"}.isdisjoint(normalized):
            _apply_recipe_ticks(axes, y_recipe, "y")
    _apply_filtered_bar_ticks(axes, series, x_recipe, active_conditions, bar_positions)
    x_label_fields = normalized.get("x_label_fields")
    if isinstance(x_label_fields, Mapping):
        _apply_bar_label_fields(
            axes,
            recipe,
            series,
            x_label_fields,
            active_conditions,
            bar_positions,
        )
    rotation = normalized.get("x_tick_rotation", x_recipe.get("tick_label_rotation"))
    if rotation is not None:
        for label in axes.get_xticklabels():
            label.set_rotation(float(rotation))
    x_tick_size = _tick_label_size(x_recipe.get("tick_label_style"))
    y_tick_size = _tick_label_size(y_recipe.get("tick_label_style"))
    x_tick_size = normalized.get("x_tick_fontsize", x_tick_size)
    y_tick_size = normalized.get("y_tick_fontsize", y_tick_size)
    for axis, name in ((axes.xaxis, "x_label_fontsize"), (axes.yaxis, "y_label_fontsize")):
        if name in normalized:
            axis.label.set_fontsize(normalized[name])
    if x_tick_size is not None:
        axes.tick_params(axis="x", labelsize=x_tick_size)
    if y_tick_size is not None:
        axes.tick_params(axis="y", labelsize=y_tick_size)
    for name, setter, scale in (
        ("xlim", axes.set_xlim, xscale),
        ("ylim", axes.set_ylim, yscale),
    ):
        axis_recipe = x_recipe if name == "xlim" else y_recipe
        limits = normalized.get(name, axis_recipe.get("limits", "auto"))
        if auto_fit_conditions and name not in normalized:
            continue
        _apply_limits_if_valid(setter, limits, field=name, scale=scale)
    if bar_positions and "xlim" not in normalized:
        axes.set_xlim(-0.5, len(bar_positions) - 0.5)
    if "light_interval" in normalized:
        _render_light_interval(axes, _mapping(normalized["light_interval"], field="light_interval"))
    if "light_schedule" in normalized:
        _render_light_schedule(axes, _mapping(normalized["light_schedule"], field="light_schedule"))
    # Canonical Seaborn Bar plots place the grid beneath their patches.
    # Recipes written before axisbelow was captured use that same safe default.
    axes.set_axisbelow(bool(axes_recipe.get("axisbelow", True)))
    axes.grid(bool(normalized.get("grid", axes_recipe.get("grid", False))))
    baseline_legend = _mapping(axes_recipe.get("legend", {}), field="recipe.axes.legend")
    legend = dict(baseline_legend)
    legend.update(_mapping(normalized.get("legend", {}), field="legend"))
    if legend.get("visible", False):
        legend_metadata = _legend_identity_metadata(recipe)
        linked_legend = _legend_items_with_inferred_conditions(
            _legend_with_condition_items(recipe, baseline_legend), legend_metadata,
        )
        handles, labels = _legend_handles(
            linked_legend,
            active_conditions,
            series,
            series_overrides,
            legend_metadata if "legend_identity_fields" in normalized else _condition_label_metadata(recipe),
            normalized.get("legend_identity_fields", normalized.get("legend_label_fields")),
            "legend_identity_fields" in normalized,
            legend_field_options(recipe),
        )
        legend_kwargs: dict[str, object] = {
            "title": str(legend.get("title", "")),
            "loc": str(legend.get("location", "best")),
        }
        text_size = _tick_label_size(baseline_legend.get("text_style"))
        text_size = normalized.get("legend_fontsize", text_size)
        title_size = _tick_label_size(baseline_legend.get("title_style"))
        title_size = normalized.get("legend_fontsize", title_size)
        framealpha = baseline_legend.get("framealpha")
        if text_size is not None:
            legend_kwargs["fontsize"] = text_size
        if title_size is not None:
            legend_kwargs["title_fontsize"] = title_size
        if isinstance(framealpha, Real) and not isinstance(framealpha, bool):
            legend_kwargs["framealpha"] = float(framealpha)
        if handles:
            _outline_legend_swatches(axes.legend(handles, labels, **legend_kwargs))
        else:
            handles, labels = axes.get_legend_handles_labels()
            if handles:
                _outline_legend_swatches(axes.legend(**legend_kwargs))
    figure.tight_layout()
    return RecipeRender(
        figure=figure,
        title=axes.get_title(),
        overrides=normalized,
    )


def render_plot_recipe_svg(
    recipe: Mapping[str, object],
    overrides: Mapping[str, object] | None = None,
) -> tuple[str, dict[str, object], dict[str, object]]:
    """Render a recipe to standalone SVG text for preview or iteration saving."""
    rendered = render_plot_recipe(recipe, overrides)
    try:
        svg = render_editable_svg(rendered.figure, bbox_inches="tight")
        return svg, rendered.overrides, rendered.renderer
    finally:
        rendered.figure.clear()
