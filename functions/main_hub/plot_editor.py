"""Repository-facing service for the native, per-plot Run Hub editor.

The module discovers canonical recipes, converts editor fields into the safe
Stage 4 override contract, and explicitly joins a rendered SVG to the Stage 2
immutable iteration registry. It deliberately has no Marimo dependency.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

import yaml
from matplotlib import rcParams
from matplotlib import colors as mcolors
from matplotlib.font_manager import FontProperties
from functions.main_hub.visual_override_transfer import remap_visual_overrides, visual_override_source_layout
from functions.main_hub.plot_artist_controls import standard_error_color_defaults

from functions.main_hub.controller import RunRecord, describe_run
from functions.pipeline_stages import load_stage_cache
from functions.main_hub.plot_iterations import (
    PlotIdentity,
    PlotIteration,
    inspect_plot_iterations,
    save_plot_iteration,
)
from functions.main_hub.plot_recipe_adapter import (
    FONT_SIZE_FIELDS,
    PlotRecipeAdapterError,
    normalize_plot_recipe_overrides,
    recipe_conditions,
    recipe_supports_condition_filter,
    render_plot_recipe_svg,
)
from functions.plotting.plot_labels import X_LABEL_FIELDS, is_analysis_plot, normalize_x_label_fields
from functions.plotting.legend_labels import normalize_legend_fields, legend_field_options
from functions.main_hub.plot_gradients import condition_role, standard_condition_colors, resolve_condition_colors


PLOT_INDEX_NAME = "plot_index.json"
MASTER_VISUAL_OVERRIDE_VERSION = 1


class PlotEditorError(ValueError):
    """Raised when a canonical recipe cannot be safely edited or saved."""


def _master_plot_type(plot: "EditablePlotRecipe") -> dict[str, object]:
    """Record the series marks and producer for a portable override."""
    producer = plot.recipe.get("producer")
    producer_module = (
        str(producer.get("module", ""))
        if isinstance(producer, Mapping)
        else ""
    )
    series = plot.recipe.get("series")
    marks = [
        str(item.get("mark", ""))
        for item in series
        if isinstance(item, Mapping)
    ] if isinstance(series, list) else []
    return {"producer_module": producer_module, "series_marks": marks}


def master_visual_override_json(
    plot: "EditablePlotRecipe",
    overrides: Mapping[str, object],
) -> str:
    """Encode one compatible, copy-pasteable Master Visual Override line."""
    try:
        normalized = normalize_plot_recipe_overrides(plot.recipe, overrides)
    except PlotRecipeAdapterError as error:
        raise PlotEditorError(str(error)) from error
    # Keep minute schedules in their entered unit so a pasted override is
    # converted once by the target renderer, just like a newly entered one.
    if "light_schedule" in overrides:
        normalized["light_schedule"] = overrides["light_schedule"]
    return json.dumps(
        {
            "master_visual_override_version": MASTER_VISUAL_OVERRIDE_VERSION,
            "plot_type": _master_plot_type(plot),
            "source_layout": visual_override_source_layout(plot.recipe),
            "overrides": normalized,
        },
        separators=(",", ":"),
        sort_keys=True,
    )


def parse_master_visual_override(
    plot: "EditablePlotRecipe",
    value: object,
    *, warnings: list[str] | None = None,
) -> dict[str, object]:
    """Validate a pasted Master Visual Override for this plot's type."""
    if not isinstance(value, str) or not value.strip():
        return {}
    try:
        payload = json.loads(value)
    except json.JSONDecodeError as error:
        raise PlotEditorError("Master Visual Override must be a single JSON object.") from error
    if not isinstance(payload, Mapping):
        raise PlotEditorError("Master Visual Override must be a JSON object.")
    if payload.get("master_visual_override_version") != MASTER_VISUAL_OVERRIDE_VERSION:
        raise PlotEditorError("Unsupported Master Visual Override version.")
    raw_overrides = payload.get("overrides")
    if not isinstance(raw_overrides, Mapping):
        raise PlotEditorError("Master Visual Override must contain an overrides object.")
    try:
        raw_overrides, skipped = remap_visual_overrides(
            payload.get("plot_type"), _master_plot_type(plot), payload.get("source_layout"),
            plot.recipe, raw_overrides)
        normalized = normalize_plot_recipe_overrides(plot.recipe, raw_overrides)
        if "bar_timepoint" in normalized and _bar_timepoint_hours(plot) is None:
            normalized.pop("bar_timepoint")
            skipped += ("Skipped the source timepoint because the target has no timepoint control.",)
    except (ValueError, PlotRecipeAdapterError) as error:
        raise PlotEditorError(f"Master Visual Override is incompatible: {error}") from error
    if warnings is not None:
        warnings.extend(skipped)
    if "light_schedule" in raw_overrides:
        normalized["light_schedule"] = raw_overrides["light_schedule"]
    return normalized


@dataclass(frozen=True)
class EditablePlotRecipe:
    """One recipe-bearing canonical plot, scoped to a run and output stem."""

    identity: PlotIdentity
    title: str
    page: int
    recipe: Mapping[str, object]
    index_path: Path
    index_sha256: str
    analysis: bool = False

    @property
    def id(self) -> str:
        return f"{self.identity.output_stem}:{self.identity.plot_key}"

    @property
    def label(self) -> str:
        prefix = "A" if self.analysis else ""
        return f"({prefix}{self.page}) {self.title} · {self.identity.output_stem}"


@dataclass(frozen=True)
class PlotEditorPreview:
    """A rendered, unsaved visual iteration tied to one index revision."""

    plot: EditablePlotRecipe
    svg: str
    overrides: Mapping[str, object]
    renderer: Mapping[str, object]

    @property
    def changed(self) -> bool:
        return bool(self.overrides)


@dataclass(frozen=True)
class PlotEditorCondition:
    """A stable condition ID with the label displayed by the editor."""

    id: str
    label: str


@dataclass(frozen=True)
class PlotEditorBarTimepoint:
    """One transformed-data timepoint available to a cache-backed Bar plot."""

    hours: float

    @property
    def label(self) -> str:
        return f"{self.hours:.3f} h"


@dataclass(frozen=True)
class PlotEditorRecreationSource:
    """One immutable saved edit that a user may load into the editor."""

    identity: PlotIdentity
    baseline_id: str
    iteration: str
    title: str
    artifact_path: Path
    source_data_fingerprint: str
    overrides: Mapping[str, object]
    stale: bool
    baseline_label: str
    reuse_error: str | None = None

    @property
    def id(self) -> str:
        return f"{self.baseline_id}:{self.iteration}"

    @property
    def label(self) -> str:
        return f"{self.iteration} · {self.title} · {self.baseline_label}"

    @property
    def reusable(self) -> bool:
        return self.reuse_error is None


def _record(run: RunRecord | str | Path) -> RunRecord:
    return run if isinstance(run, RunRecord) else describe_run(run)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _safe_recipe_entry(
    index_path: Path,
    output_stem: str,
    raw: object,
    index_sha256: str,
    *,
    analysis: bool,
) -> EditablePlotRecipe | None:
    if not isinstance(raw, Mapping):
        return None
    try:
        plot_key = str(raw["key"])
        title = str(raw["title"])
        page = int(raw["page"])
        recipe = raw["recipe"]
    except (KeyError, TypeError, ValueError):
        return None
    if not isinstance(recipe, Mapping):
        return None
    recipe = _upgrade_replicate_line_condition_provenance(recipe)
    try:
        normalize_plot_recipe_overrides(recipe)
    except PlotRecipeAdapterError:
        return None
    return EditablePlotRecipe(
        identity=PlotIdentity(output_stem=output_stem, plot_key=plot_key),
        title=title,
        page=page,
        recipe=recipe,
        index_path=index_path.resolve(),
        index_sha256=index_sha256,
        analysis=analysis,
    )


def _upgrade_replicate_line_condition_provenance(
    recipe: Mapping[str, object],
) -> dict[str, object]:
    """Attach safe condition links to legacy Lum per-replicate line recipes.

    Current Lum plotting writes these links directly. Older recipes can be
    upgraded in memory only when their source explicitly declares a
    ``replicate_line`` producer and all untagged line artists form exact,
    repeated blocks of the recorded condition catalog. This matches the
    producer's one-replicate-at-a-time hue order; anything less exact remains
    uneditable by condition.
    """
    upgraded = copy.deepcopy(dict(recipe))
    source = upgraded.get("source")
    series = upgraded.get("series")
    if (
        not isinstance(source, Mapping)
        or source.get("plot_kind") != "replicate_line"
        or not isinstance(series, list)
    ):
        return upgraded
    try:
        conditions = recipe_conditions(upgraded)
    except PlotRecipeAdapterError:
        return upgraded
    condition_ids = tuple(condition["id"] for condition in conditions)
    lines = [
        item
        for item in series
        if isinstance(item, dict) and item.get("mark") == "line"
    ]
    if (
        not condition_ids
        or not lines
        or len(lines) % len(condition_ids) != 0
        or any("condition_id" in line or "condition_ids" in line for line in lines)
    ):
        return upgraded
    for position, line in enumerate(lines):
        line["condition_id"] = condition_ids[position % len(condition_ids)]
    return upgraded


def list_editable_plot_recipes(
    run: RunRecord | str | Path,
) -> tuple[EditablePlotRecipe, ...]:
    """Discover valid current plot recipes without materializing SVGs or indexes."""
    record = _record(run)
    results = record.path / "results"
    if not results.is_dir():
        return ()
    recipes = []
    for index_path in sorted(results.rglob(PLOT_INDEX_NAME), key=lambda path: str(path).casefold()):
        try:
            relative = index_path.relative_to(results)
        except ValueError:
            continue
        if any(part.startswith(".") for part in relative.parts):
            continue
        try:
            payload = json.loads(index_path.read_text(encoding="utf-8"))
            output_stem = str(payload["output_stem"])
            entries = payload["plots"]
        except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError):
            continue
        if not isinstance(entries, list):
            continue
        index_sha256 = _sha256(index_path)
        analysis = is_analysis_plot(relative, payload.get("producer"))
        for entry in entries:
            plot = _safe_recipe_entry(
                index_path, output_stem, entry, index_sha256, analysis=analysis
            )
            if plot is not None:
                recipes.append(plot)
    recipes.sort(
        key=lambda plot: (
            plot.identity.output_stem.casefold(),
            plot.page,
            plot.title.casefold(),
        )
    )
    return tuple(recipes)


def select_editable_plot_recipe(
    run: RunRecord | str | Path,
    recipe_id: str | None,
) -> EditablePlotRecipe | None:
    """Resolve a current editable plot by its stable output-stem/key identity."""
    if not recipe_id:
        return None
    matches = [plot for plot in list_editable_plot_recipes(run) if plot.id == recipe_id]
    if not matches:
        raise PlotEditorError(
            "The selected plot recipe is unavailable or changed. Reload the editor."
        )
    return matches[0]


def _axis_mapping(recipe: Mapping[str, object], name: str) -> Mapping[str, object]:
    axes = recipe.get("axes")
    if not isinstance(axes, Mapping):
        raise PlotEditorError("The selected recipe has no axes metadata.")
    axis = axes.get(name)
    if not isinstance(axis, Mapping):
        raise PlotEditorError(f"The selected recipe has no {name}-axis metadata.")
    return axis


def _limit_text(value: object) -> str:
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return json.dumps(list(value))
    return "auto"


def plot_editor_conditions(
    plot: EditablePlotRecipe,
) -> tuple[PlotEditorCondition, ...]:
    """Return conditions only when their visual provenance is filter-safe."""
    try:
        if not recipe_supports_condition_filter(plot.recipe):
            return ()
        return tuple(
            PlotEditorCondition(id=condition["id"], label=condition["label"])
            for condition in recipe_conditions(plot.recipe)
        )
    except PlotRecipeAdapterError as error:
        raise PlotEditorError(str(error)) from error


def plot_editor_condition_filter_message(plot: EditablePlotRecipe) -> str | None:
    """Explain why a legacy recipe cannot safely filter conditions."""
    if plot_editor_conditions(plot):
        return None
    source = plot.recipe.get("source")
    if isinstance(source, Mapping) and source.get("condition_identity"):
        return (
            "This plot family records its full condition catalog but does not yet "
            "record explicit condition-to-artist links. Visual editing is available; "
            "condition filtering is intentionally unavailable rather than inferred "
            "from color, artist order, or legend position."
        )
    return "Condition filtering requires a normal Plotting rerun to create condition provenance."


def _bar_timepoint_hours(plot: EditablePlotRecipe) -> float | None:
    source = plot.recipe.get("source")
    if not isinstance(source, Mapping) or source.get("plot_kind") != "condition_bar":
        return None
    data = source.get("data")
    grouped = data.get("grouped") if isinstance(data, Mapping) else None
    raw_times = grouped.get("time") if isinstance(grouped, Mapping) else None
    if not isinstance(raw_times, (list, tuple)) or len(raw_times) != 1:
        return None
    try:
        return float(raw_times[0])
    except (TypeError, ValueError):
        return None


def _dataframes(value: object) -> tuple[tuple[str, object], ...]:
    """Return cache dataframes without taking a hard pandas dependency here."""
    if hasattr(value, "columns") and hasattr(value, "loc"):
        return (("time", value),)
    if isinstance(value, Mapping):
        return tuple(
            (str(name), frame)
            for name, frame in value.items()
            if hasattr(frame, "columns") and hasattr(frame, "loc")
        )
    return ()


def _bar_condition_ids(plot: EditablePlotRecipe) -> tuple[str, ...]:
    for series in plot.recipe.get("series", []):
        if not isinstance(series, Mapping) or series.get("mark") != "bar":
            continue
        values = series.get("values")
        if not isinstance(values, (list, tuple)):
            continue
        identifiers = [
            str(value.get("condition_id"))
            for value in values
            if isinstance(value, Mapping) and value.get("condition_id")
        ]
        if identifiers:
            return tuple(identifiers)
    return ()


def _bar_cache_frames(
    run: RunRecord | str | Path,
    plot: EditablePlotRecipe,
) -> tuple[object, object, str]:
    """Resolve the transform-cache frames that produced one canonical Bar plot."""
    source = plot.recipe.get("source")
    encoding = source.get("encoding") if isinstance(source, Mapping) else None
    value_column = encoding.get("y") if isinstance(encoding, Mapping) else None
    canonical_time = _bar_timepoint_hours(plot)
    condition_ids = _bar_condition_ids(plot)
    if not isinstance(value_column, str) or canonical_time is None or not condition_ids:
        raise PlotEditorError("This Bar recipe has insufficient source metadata for timepoint editing.")
    payload = load_stage_cache(_record(run).path, "df_transform")
    if not isinstance(payload, Mapping):
        raise PlotEditorError("The Transform cache is unavailable for Bar timepoint editing.")
    grouped_candidates = _dataframes(payload.get("grouped"))
    individual_candidates = dict(_dataframes(payload.get("df")))
    candidates: list[tuple[int, str, object]] = []
    for name, frame in grouped_candidates:
        columns = getattr(frame, "columns", ())
        if not {"time", "unique_label", value_column}.issubset(columns):
            continue
        times = frame["time"]
        matching_time = times.map(
            lambda value: isinstance(value, (int, float))
            and math.isclose(float(value), canonical_time, rel_tol=0, abs_tol=1e-8)
        )
        subset = frame.loc[matching_time]
        found_ids = {str(value) for value in subset["unique_label"].tolist()}
        if not set(condition_ids).issubset(found_ids):
            continue
        # Prefer a frame whose canonical values match exactly.  This resolves
        # legacy recipes that predate an explicit time/snapshot source marker.
        expected = {}
        for series in plot.recipe.get("series", []):
            if isinstance(series, Mapping) and series.get("mark") == "bar":
                for value in series.get("values", []):
                    if isinstance(value, Mapping) and value.get("condition_id"):
                        expected[str(value["condition_id"])] = float(value.get("y", 0))
        observed = {
            str(row["unique_label"]): float(row[value_column])
            for _, row in subset.iterrows()
            if str(row["unique_label"]) in expected
        }
        match_count = sum(
            math.isclose(observed.get(identifier, float("nan")), expected_value, rel_tol=1e-7, abs_tol=1e-9)
            for identifier, expected_value in expected.items()
        )
        candidates.append((match_count, name, frame))
    if not candidates:
        raise PlotEditorError(
            "No matching transformed time-series data is available for this Bar recipe. "
            "Run Transform → Plotting first."
        )
    _match_count, source_name, grouped = max(
        candidates, key=lambda item: (item[0], item[1] == "time")
    )
    individual = individual_candidates.get(source_name)
    if individual is None and len(individual_candidates) == 1:
        individual = next(iter(individual_candidates.values()))
    if individual is None:
        raise PlotEditorError("The Transform cache lacks individual rows for Bar timepoint editing.")
    return grouped, individual, source_name


def plot_editor_bar_timepoints(
    run: RunRecord | str | Path,
    plot: EditablePlotRecipe,
) -> tuple[PlotEditorBarTimepoint, ...]:
    """List all valid transformed times for one cache-backed condition-Bar recipe."""
    if _bar_timepoint_hours(plot) is None:
        return ()
    grouped, _individual, _source_name = _bar_cache_frames(run, plot)
    condition_ids = set(_bar_condition_ids(plot))
    raw_times = grouped["time"].dropna().tolist()
    times = []
    for value in sorted({float(item) for item in raw_times if isinstance(item, (int, float))}):
        subset = _time_subset(grouped, value)
        available = {str(item) for item in subset["unique_label"].tolist()}
        if condition_ids.issubset(available):
            times.append(value)
    return tuple(PlotEditorBarTimepoint(hours=value) for value in times)


def nearest_bar_timepoint(
    candidates: tuple[PlotEditorBarTimepoint, ...],
    requested_hours: object,
) -> float | None:
    """Snap a typed Bar time to the nearest valid cached transform timepoint."""
    if (not candidates or isinstance(requested_hours, bool)
            or not isinstance(requested_hours, (int, float)) or not math.isfinite(requested_hours)):
        return None
    requested = float(requested_hours)
    return min((item.hours for item in candidates), key=lambda hours: (abs(hours - requested), hours))


def _time_subset(frame, timepoint: float):
    return frame.loc[
        frame["time"].map(
            lambda value: isinstance(value, (int, float))
            and math.isclose(float(value), timepoint, rel_tol=0, abs_tol=1e-8)
        )
    ].copy()


def _updated_bar_title(title: str, timepoint: float) -> str:
    value = f"{timepoint:.3f}".rstrip("0").rstrip(".")
    return re.sub(r"\([^)]*h Timepoint\)", f"({value}h Timepoint)", title, count=1)


def _bar_recipe_for_timepoint(
    run: RunRecord | str | Path,
    plot: EditablePlotRecipe,
    requested_hours: float,
) -> tuple[dict[str, object], float]:
    """Create a recipe-backed Bar snapshot from the existing transform cache."""
    candidates = plot_editor_bar_timepoints(run, plot)
    resolved = nearest_bar_timepoint(candidates, requested_hours)
    if resolved is None:
        raise PlotEditorError("This plot has no selectable transformed Bar timepoints.")
    grouped, individual, source_name = _bar_cache_frames(run, plot)
    source = plot.recipe.get("source")
    encoding = source.get("encoding") if isinstance(source, Mapping) else None
    value_column = str(encoding.get("y")) if isinstance(encoding, Mapping) else ""
    error_column = str(encoding.get("error")) if isinstance(encoding, Mapping) else ""
    raw_value_column = value_column.removeprefix("mean_")
    condition_ids = _bar_condition_ids(plot)
    group_subset = _time_subset(grouped, resolved)
    individual_subset = _time_subset(individual, resolved)
    group_rows = {
        str(row["unique_label"]): row
        for _, row in group_subset.iterrows()
        if str(row["unique_label"]) in condition_ids
    }
    if set(condition_ids) - set(group_rows):
        raise PlotEditorError("The selected timepoint is missing one or more canonical conditions.")
    recipe = copy.deepcopy(dict(plot.recipe))
    old_series = recipe.get("series")
    if not isinstance(old_series, list):
        raise PlotEditorError("The selected Bar recipe has no renderable series.")
    old_bars = next(
        (item for item in old_series if isinstance(item, Mapping) and item.get("mark") == "bar"),
        None,
    )
    if not isinstance(old_bars, Mapping):
        raise PlotEditorError("The selected recipe has no Bar series.")
    values = []
    for raw_value in old_bars.get("values", []):
        if not isinstance(raw_value, Mapping):
            continue
        item = dict(raw_value)
        condition_id = str(item.get("condition_id") or "")
        if condition_id not in group_rows:
            continue
        item["y"] = float(group_rows[condition_id][value_column])
        values.append(item)
    point_style = next(
        (
            dict(item.get("style", {}))
            for item in old_series
            if isinstance(item, Mapping)
            and item.get("mark") == "point"
            and isinstance(item.get("style"), Mapping)
            and "sizes" in item["style"]
        ),
        {"color": "black", "alpha": 0.6, "sizes": [64], "zorder": 4},
    )
    point_style.setdefault("zorder", 4)
    point_x: list[float] = []
    point_y: list[float] = []
    point_ids: list[str] = []
    value_to_plot = raw_value_column if raw_value_column in individual_subset.columns else value_column
    bar_positions = {
        str(value.get("condition_id")): float(value.get("x"))
        for value in values
        if value.get("condition_id") is not None
    }
    for condition_id in condition_ids:
        rows = individual_subset.loc[
            individual_subset["unique_label"].astype(str) == condition_id
        ]
        count = len(rows)
        for position, (_, row) in enumerate(rows.iterrows()):
            offset = 0.0 if count <= 3 else ((position - (count - 1) / 2) * 0.03)
            point_x.append(bar_positions[condition_id] + offset)
            point_y.append(float(row[value_to_plot]))
            point_ids.append(condition_id)
    error_values = [
        float(group_rows[condition_id][error_column]) if error_column in group_rows[condition_id].index else 0.0
        for condition_id in condition_ids
    ]
    recipe["series"] = [
        {"id": "bars", "mark": "bar", "values": values},
        {
            "id": "errorbars",
            "mark": "errorbar",
            "x": [bar_positions[condition_id] for condition_id in condition_ids],
            "y": [float(group_rows[condition_id][value_column]) for condition_id in condition_ids],
            "yerr": error_values,
            "condition_ids": list(condition_ids),
            "style": {"color": "black", "capsize": 5, "zorder": 3},
        },
        {
            "id": "individual-points",
            "mark": "point",
            "x": point_x,
            "y": point_y,
            "condition_ids": point_ids,
            "style": point_style,
        },
    ]
    title = _updated_bar_title(str(recipe.get("title", plot.title)), resolved)
    recipe["title"] = title
    axes = recipe.get("axes")
    if isinstance(axes, Mapping):
        axes = dict(axes)
        axes["title"] = title
        recipe["axes"] = axes
    source_copy = copy.deepcopy(dict(source)) if isinstance(source, Mapping) else {}
    source_copy["bar_timepoint"] = {
        "requested_hours": float(requested_hours),
        "resolved_hours": resolved,
        "selection": "nearest_cached_transform_time",
        "source": source_name,
    }
    recipe["source"] = source_copy
    return recipe, resolved


def _font_size_default(style: object, rc_key: str) -> float:
    """Use captured points, resolving relative Matplotlib defaults for old recipes."""
    size = style.get("fontsize") if isinstance(style, Mapping) else None
    return FontProperties(size=size if size is not None else rcParams[rc_key]).get_size_in_points()


def plot_editor_defaults(plot: EditablePlotRecipe) -> dict[str, object]:
    """Return editor defaults based on the selected canonical recipe."""
    x_axis = _axis_mapping(plot.recipe, "x")
    y_axis = _axis_mapping(plot.recipe, "y")
    axes = plot.recipe["axes"]
    if not isinstance(axes, Mapping):  # Defensive for type checkers and old recipes.
        raise PlotEditorError("The selected recipe has invalid axes metadata.")
    legend = axes.get("legend") if isinstance(axes.get("legend"), Mapping) else {}
    figure = plot.recipe.get("figure") if isinstance(plot.recipe.get("figure"), Mapping) else {}
    source = plot.recipe.get("source") if isinstance(plot.recipe.get("source"), Mapping) else {}
    x_label_fields = normalize_x_label_fields(source.get("x_label_fields")) or {}
    defaults = {
        "title": str(axes.get("title", plot.title)),
        "xlabel": str(x_axis.get("label", "")),
        "ylabel": str(y_axis.get("label", "")),
        "xscale": str(x_axis.get("scale", "linear")),
        "yscale": str(y_axis.get("scale", "linear")),
        "xlim": _limit_text(x_axis.get("limits")),
        "ylim": _limit_text(y_axis.get("limits")),
        "grid": bool(axes.get("grid", False)),
        "legend_visible": bool(legend.get("visible", False)),
        "legend_title": "Experimental Conditions",
        "legend_location": str(legend.get("location", "best")),
        "width_inches": float(figure.get("width_inches", 8)),
        "height_inches": float(figure.get("height_inches", 5)),
        "master_visual_override": "",
        "series": "{}",
        "condition_styles": plot_editor_condition_style_texts(plot),
        "gradient_enabled": False,
        "gradient_parameter": "parameter_1",
        "gradient_control_mode": "auto",
        "gradient_palette": "Blue",
        "gradient_low": "#d6eaff",
        "gradient_high": "#1e5b99",
        "gradient_negative": "#eaeaea",
        "gradient_positive": "#6f6f6f",
        "_gradient_auto_colors": {},
        "point_borders": False,
        "markers_visible": True,
        "line_width": None,
        "standard_error_visible": True,
        "half_value_line_visible": True,
        "standard_error_colors": standard_error_color_defaults(plot.recipe),
        "data_values_visible": False,
        "light_schedule_enabled": False,
        "light_schedule_type": "intervals",
        "light_schedule_unit": "hours",
        "light_schedule_intervals": "[[0, 1]]",
        "light_schedule_start": 0.0,
        "light_schedule_end": 1.0,
        "light_schedule_light_duration": 0.25,
        "light_schedule_dark_duration": 0.75,
        "light_schedule_position": "top",
        "light_schedule_height": 0.045,
        "light_schedule_color": "#3B82F6",
        "light_schedule_alpha": 0.45,
        "x_tick_rotation": float(x_axis.get("tick_label_rotation", 0) or 0),
        "bar_timepoint": _bar_timepoint_hours(plot),
        "included_conditions": tuple(condition.id for condition in plot_editor_conditions(plot)),
        "auto_fit_conditions": False,
        "x_label_fields": x_label_fields,
        "legend_label_fields": normalize_x_label_fields(source.get("legend_label_fields")) or {},
        "legend_identity_fields": {},
        "title_fontsize": _font_size_default(axes.get("title_style"), "axes.titlesize"),
        "x_tick_fontsize": _font_size_default(x_axis.get("tick_label_style"), "xtick.labelsize"),
        "y_tick_fontsize": _font_size_default(y_axis.get("tick_label_style"), "ytick.labelsize"),
        "x_label_fontsize": _font_size_default(x_axis.get("label_style"), "axes.labelsize"),
        "y_label_fontsize": _font_size_default(y_axis.get("label_style"), "axes.labelsize"),
        "legend_fontsize": _font_size_default(legend.get("text_style"), "legend.fontsize"),
        "data_value_fontsize": _font_size_default({}, "font.size"),
    }
    defaults.update(_master_config_light_schedule_defaults(plot))
    standard_colors = standard_condition_colors(plot.recipe)
    for condition in plot.recipe.get("conditions", []):
        role = condition_role(condition)
        if role in {"negative", "positive"}:
            text = defaults["condition_styles"].get(condition["id"])
            if text:
                defaults[f"gradient_{role}"] = text.split("|")[0].strip()
        if condition["id"] in standard_colors:
            text = defaults["condition_styles"].get(condition["id"])
            if text:
                parts = [part.strip() for part in text.split("|", maxsplit=2)]
                if len(parts) == 3:
                    parts[0] = standard_colors[condition["id"]]
                    defaults["condition_styles"][condition["id"]] = " | ".join(parts)
    return defaults


def _master_config_light_schedule_defaults(plot: EditablePlotRecipe) -> dict[str, object]:
    """Seed the editor from its run's canonical light schedule when present."""
    run_path = next((parent.parent for parent in plot.index_path.parents if parent.name == "results"), None)
    if run_path is None:
        return {}
    try:
        config = yaml.safe_load((run_path / "master_config.yaml").read_text(encoding="utf-8"))
        overlay = config["plotting"]["params"]["line_plot"]["light_overlay"]
        schedule = overlay["schedule"]
    except (OSError, KeyError, TypeError, yaml.YAMLError):
        return {}
    if not isinstance(overlay, Mapping) or not overlay.get("enabled") or not isinstance(schedule, Mapping):
        return {}
    result = {
        "light_schedule_type": str(schedule.get("type", "intervals")),
        "light_schedule_unit": str(schedule.get("unit", "hours")),
        "light_schedule_position": str(overlay.get("position", "top")),
        "light_schedule_height": float(overlay.get("height", 0.045)),
        "light_schedule_color": _hex_color(overlay.get("color", "#3B82F6")),
        "light_schedule_alpha": float(overlay.get("alpha", 0.45)),
    }
    if result["light_schedule_type"] == "intervals":
        result["light_schedule_intervals"] = json.dumps(schedule.get("intervals", []))
    elif result["light_schedule_type"] == "duty_cycle":
        result["light_schedule_start"] = float(schedule.get("start", 0))
        result["light_schedule_end"] = float(schedule.get("end", 1))
        phases = schedule.get("phases", [])
        if isinstance(phases, list):
            for phase in phases:
                if not isinstance(phase, Mapping) or "duration" not in phase:
                    continue
                if str(phase.get("state", "")).casefold() == "light":
                    result["light_schedule_light_duration"] = float(phase["duration"])
                elif str(phase.get("state", "")).casefold() == "dark":
                    result["light_schedule_dark_duration"] = float(phase["duration"])
    return result


def _condition_line_series(plot: EditablePlotRecipe) -> dict[str, tuple[Mapping[str, object], ...]]:
    """Return all independently editable line artists owned by each condition.

    A condition style cell changes every line owned by that condition. Aggregated
    artists (such as shared error bars) and bars cannot safely accept a
    per-condition line/marker override, so they remain available through the
    advanced series JSON control.
    """
    result: dict[str, list[Mapping[str, object]]] = {}
    raw_series = plot.recipe.get("series")
    if not isinstance(raw_series, list):
        return result
    for item in raw_series:
        if not isinstance(item, Mapping) or item.get("mark") != "line":
            continue
        condition_id = item.get("condition_id")
        if not condition_id:
            owners = item.get("condition_ids")
            if isinstance(owners, list) and len(owners) == 1:
                condition_id = owners[0]
        if isinstance(condition_id, str) and condition_id:
            result.setdefault(condition_id, []).append(item)
    return {condition_id: tuple(items) for condition_id, items in result.items()}


def _style_text(style: Mapping[str, object]) -> str:
    """Make a compact, editable ``color | line | marker`` value."""
    color = _hex_color(style.get("color", ""))
    return " | ".join(
        (
            str(color or ""),
            str(style.get("linestyle", "-") or "none"),
            str(style.get("marker", "none") or "none"),
        )
    )


def _hex_color(value: object) -> str:
    """Present recipe colors as a six-digit hex value, never RGB percentages."""
    if isinstance(value, str):
        candidate = value.strip()
        if re.fullmatch(r"[0-9a-fA-F]{6}", candidate):
            candidate = f"#{candidate}"
    else:
        candidate = value
    try:
        return mcolors.to_hex(candidate, keep_alpha=False)
    except (TypeError, ValueError):
        return str(value)


def _require_hex_color(value: object, *, field: str) -> str:
    color = str(value).strip()
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        raise PlotEditorError(f"{field} must be a six-digit hex color such as #3B82F6.")
    return color


def plot_editor_condition_style_texts(plot: EditablePlotRecipe) -> dict[str, str]:
    """Return editable line-style or bar-color text keyed by condition ID.

    The text format is ``color | line style | marker`` (for example,
    ``#336699 | -- | o``). Bar-only entries expose color with fixed style/marker
    placeholders; unlinked/shared artists remain deliberately absent.
    """
    result = {
        condition_id: _style_text(
            series[0].get("style") if isinstance(series[0].get("style"), Mapping) else {}
        )
        for condition_id, series in _condition_line_series(plot).items()
    }
    for series in plot.recipe.get("series", []):
        if series.get("mark") != "bar":
            continue
        for bar in series.get("values", []):
            condition_id = bar.get("condition_id")
            if condition_id and condition_id not in result:
                style = bar.get("style", series.get("style", {}))
                color = style.get("color", style.get("facecolor", ""))
                result[condition_id] = f"{_hex_color(color)} | - | none"
    return result


def _read_recreation_source(
    iteration: PlotIteration,
    *,
    plot: EditablePlotRecipe,
) -> PlotEditorRecreationSource | None:
    """Read a verified saved-edit sidecar without changing the artifact."""
    if (
        iteration.kind != "edited"
        or iteration.artifact_path is None
        or iteration.sidecar_path is None
        or iteration.artifact_sha256 is None
        or not iteration.artifact_path.is_file()
        or not iteration.sidecar_path.is_file()
        or _sha256(iteration.artifact_path) != iteration.artifact_sha256
    ):
        return None
    try:
        payload = json.loads(iteration.sidecar_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    if not isinstance(payload, Mapping):
        return None
    source = payload.get("source")
    overrides = payload.get("overrides")
    if (
        payload.get("output_stem") != plot.identity.output_stem
        or payload.get("plot_key") != plot.identity.plot_key
        or payload.get("baseline_id") != iteration.baseline_id
        or payload.get("iteration") != iteration.iteration
        or payload.get("artifact_sha256") != iteration.artifact_sha256
        or not isinstance(source, Mapping)
        or not isinstance(overrides, Mapping)
    ):
        return None
    reuse_error = None
    try:
        normalized = normalize_plot_recipe_overrides(plot.recipe, overrides)
        included = normalized.get("included_conditions")
        if included is not None:
            current = {condition.id for condition in plot_editor_conditions(plot)}
            missing = sorted(set(str(value) for value in included) - current)
            if missing:
                reuse_error = (
                    "This saved edit filters conditions that are absent from the "
                    "new baseline: " + ", ".join(missing)
                )
    except PlotRecipeAdapterError as error:
        normalized = dict(overrides)
        reuse_error = f"This saved edit is incompatible with the new recipe: {error}"
    return PlotEditorRecreationSource(
        identity=plot.identity,
        baseline_id=iteration.baseline_id,
        iteration=iteration.iteration,
        title=iteration.title,
        artifact_path=iteration.artifact_path,
        source_data_fingerprint=str(source.get("transform_fingerprint") or ""),
        overrides=dict(normalized),
        stale=iteration.stale,
        baseline_label=iteration.baseline_label,
        reuse_error=reuse_error,
    )


def list_plot_editor_recreation_sources(
    run: RunRecord | str | Path,
    plot: EditablePlotRecipe,
) -> tuple[PlotEditorRecreationSource, ...]:
    """List verified current and stale saved edits without mutating state."""
    entry = inspect_plot_iterations(run).plot(
        plot.identity.output_stem,
        plot.identity.plot_key,
    )
    sources = [
        source
        for iteration in entry.iterations
        if (source := _read_recreation_source(iteration, plot=plot)) is not None
    ]
    return tuple(
        sorted(
            sources,
            key=lambda source: (not source.stale, source.baseline_id, source.iteration),
            reverse=True,
        )
    )


def select_plot_editor_recreation_source(
    sources: tuple[PlotEditorRecreationSource, ...],
    source_id: str | None,
) -> PlotEditorRecreationSource | None:
    """Resolve an explicitly selected stale edit without guessing a version."""
    if source_id is None:
        return None
    for source in sources:
        if source.id == source_id:
            return source
    raise PlotEditorError("The selected stale iteration is unavailable; reload the editor.")


def plot_editor_fields_from_recreation(
    plot: EditablePlotRecipe,
    source: PlotEditorRecreationSource | None,
) -> dict[str, object]:
    """Load one reviewed stale edit as current-baseline preview fields.

    This never writes an artifact. A source with incompatible condition IDs is
    still available for visual comparison but cannot be replayed automatically.
    """
    fields = plot_editor_defaults(plot)
    if source is None:
        return fields
    if not source.reusable:
        return fields
    return _fields_from_overrides(plot, source.overrides, fields)


def _fields_from_overrides(
    plot: EditablePlotRecipe, overrides: Mapping[str, object], current_fields: Mapping[str, object],
) -> dict[str, object]:
    """Translate safe override properties to editable controls without UI effects."""
    fields = copy.deepcopy(dict(current_fields))
    if overrides.get("auto_fit_conditions") is True:
        # Missing axis limits in a saved auto-fit edit mean autoscaling, not the
        # canonical numeric range shown by ordinary editor defaults.
        for name in ("xlim", "ylim"):
            if name not in overrides:
                fields[name] = "auto"
    if "grid" in overrides:
        fields["grid"] = bool(overrides["grid"])
    if isinstance(overrides.get("gradient"), Mapping):
        fields["gradient_parameter"] = overrides["gradient"].get("parameter", "order")
        fields["gradient_control_mode"] = overrides["gradient"].get("control_mode", "legacy")
        for key, value in overrides["gradient"].items():
            fields[f"gradient_{key}"] = value
    if "point_borders" in overrides:
        fields["point_borders"] = overrides["point_borders"]
    if "line_width" in overrides:
        fields["line_width"] = overrides["line_width"]
    for name in ("markers_visible", "standard_error_visible", "half_value_line_visible"):
        if name in overrides:
            fields[name] = overrides[name]
    for condition_id, color in overrides.get("standard_error_colors", {}).items():
        if condition_id in fields["standard_error_colors"]:
            fields["standard_error_colors"][condition_id] = _hex_color(color)
    if "data_values_visible" in overrides:
        fields["data_values_visible"] = bool(overrides["data_values_visible"])
    for name in FONT_SIZE_FIELDS:
        if name in overrides:
            fields[name] = overrides[name]
    if isinstance(overrides.get("legend_label_fields"), Mapping):
        fields["legend_label_fields"] = dict(overrides["legend_label_fields"])
    if isinstance(overrides.get("legend_identity_fields"), Mapping):
        # The widget snapshot contains its producer's visible catalog, not all
        # fields recognized across every producer. Match it exactly so Apply
        # and Undo/Redo can acknowledge restoration instead of waiting forever.
        fields["legend_identity_fields"] = {
            name: bool(overrides["legend_identity_fields"].get(name, False))
            for name in legend_field_options(plot.recipe)}
    for name in ("title", "xlabel", "ylabel", "xscale", "yscale"):
        if name in overrides:
            fields[name] = str(overrides[name])
    if "x_tick_rotation" in overrides:
        fields["x_tick_rotation"] = float(overrides["x_tick_rotation"])
    if "bar_timepoint" in overrides:
        fields["bar_timepoint"] = float(overrides["bar_timepoint"])
    if isinstance(overrides.get("x_label_fields"), Mapping):
        fields["x_label_fields"] = dict(overrides["x_label_fields"])
    for name in ("xlim", "ylim"):
        if name in overrides:
            fields[name] = _limit_text(overrides[name])
    legend = overrides.get("legend")
    if isinstance(legend, Mapping):
        if "visible" in legend:
            fields["legend_visible"] = bool(legend["visible"])
        if "title" in legend:
            fields["legend_title"] = str(legend["title"])
        if "location" in legend:
            fields["legend_location"] = str(legend["location"])
    figure = overrides.get("figure")
    if isinstance(figure, Mapping):
        if "width_inches" in figure:
            fields["width_inches"] = float(figure["width_inches"])
        if "height_inches" in figure:
            fields["height_inches"] = float(figure["height_inches"])
    for condition_id, color in overrides.get("condition_colors", {}).items():
        if condition_id in fields["condition_styles"]:
            parts = fields["condition_styles"][condition_id].split("|", 2)
            parts[0] = str(color)
            fields["condition_styles"][condition_id] = " | ".join(part.strip() for part in parts)
    if isinstance(overrides.get("series"), Mapping):
        # Per-condition line styling now has a first-class table cell.  Replay
        # those old saved overrides into those cells instead of leaving them in
        # the advanced JSON editor.  Besides showing users the actual saved
        # values, this keeps the JSON widget focused on styles that cannot be
        # represented by the three table properties.
        editable_by_series_id = {
            str(series.get("id")): (condition_id, series)
            for condition_id, items in _condition_line_series(plot).items()
            for series in items
            if series.get("id") is not None
        }
        remaining_series: dict[str, object] = dict(_parse_series_text(str(fields["series"])))
        for series_id, raw_style in overrides["series"].items():
            editable = editable_by_series_id.get(str(series_id))
            if (
                editable is None
                or not isinstance(raw_style, Mapping)
            ):
                remaining_series[str(series_id)] = raw_style
                continue
            condition_id, base_series = editable
            editable_style = {key: value for key, value in raw_style.items()
                              if key in {"color", "linestyle", "marker"}}
            advanced_style = {key: value for key, value in raw_style.items()
                              if key not in {"color", "linestyle", "marker"}}
            if advanced_style:
                remaining_series[str(series_id)] = advanced_style
            else:
                remaining_series.pop(str(series_id), None)
            if not editable_style:
                continue
            base_style = base_series.get("style")
            style = dict(base_style) if isinstance(base_style, Mapping) else {}
            # Marker/line-only edits must not turn a captured canonical color
            # into an explicit override over the new cycle or gradient.
            style["color"] = fields["condition_styles"][condition_id].split("|")[0].strip()
            style.update(editable_style)
            fields["condition_styles"][condition_id] = _style_text(style)
        fields["series"] = json.dumps(remaining_series, sort_keys=True)
    light_interval = overrides.get("light_interval")
    if isinstance(light_interval, Mapping):
        fields["light_interval_enabled"] = True
        for name in ("start", "end", "position", "height", "color", "alpha"):
            if name in light_interval:
                fields[f"light_interval_{name}"] = light_interval[name]
    light_schedule = overrides.get("light_schedule")
    if isinstance(light_schedule, Mapping):
        fields["light_schedule_enabled"] = True
        for name in (
            "type", "unit", "position", "height", "color", "alpha",
            "start", "end", "light_duration", "dark_duration",
        ):
            if name in light_schedule:
                fields[f"light_schedule_{name}"] = (
                    _hex_color(light_schedule[name])
                    if name == "color"
                    else light_schedule[name]
                )
        if light_schedule.get("type") == "intervals":
            fields["light_schedule_intervals"] = json.dumps(light_schedule.get("intervals", []))
    if isinstance(overrides.get("included_conditions"), list):
        fields["included_conditions"] = tuple(
            str(value) for value in overrides["included_conditions"]
        )
    if "included_conditions" in overrides or "auto_fit_conditions" in overrides:
        fields["auto_fit_conditions"] = bool(overrides.get("auto_fit_conditions", False))
    if isinstance(overrides.get("gradient"), Mapping) and fields.get("gradient_enabled"):
        defaults = plot_editor_defaults(plot)["condition_styles"]
        gradient = {key: fields[f"gradient_{key}"] for key in
                    ("enabled", "palette", "low", "high", "negative", "positive", "parameter", "control_mode")}
        automatic = resolve_condition_colors(plot.recipe, gradient, included_conditions=fields.get("included_conditions"))
        remembered = dict(fields.get("_gradient_auto_colors", {}))
        explicit = set(overrides.get("condition_colors", {}))
        series_colors = overrides.get("series", {})
        for identity, artists in _condition_line_series(plot).items():
            if any("color" in series_colors.get(str(item.get("id")), {}) for item in artists):
                explicit.add(identity)
        for identity, color in automatic.items():
            current = fields["condition_styles"].get(identity)
            baseline = defaults.get(identity)
            if identity not in explicit and current and baseline and current.split("|", 1)[0].strip() == baseline.split("|", 1)[0].strip():
                parts = current.split("|", 2)
                parts[0] = color
                fields["condition_styles"][identity] = " | ".join(part.strip() for part in parts)
                remembered[identity] = color
        fields["_gradient_auto_colors"] = remembered
    return fields


def apply_master_visual_override(
    plot: EditablePlotRecipe, current_fields: Mapping[str, object], value: object,
    *, warnings: list[str] | None = None,
) -> dict[str, object]:
    """Validate a portable payload and return editable fields; never mask controls.

    Only supplied properties change. The paste buffer remains available for
    reference, and active palette endpoints are synchronized for restoration.
    """
    if not isinstance(value, str) or not value.strip():
        raise PlotEditorError("Paste a Master Visual Override before applying.")
    overrides = parse_master_visual_override(plot, value, warnings=warnings)
    unavailable_legend_fields = {
        key for key, selected in overrides.get("legend_identity_fields", {}).items()
        if selected and key not in legend_field_options(plot.recipe)}
    if unavailable_legend_fields and warnings is not None:
        warnings.append("Skipped legend fields unavailable in the target selector: " + ", ".join(sorted(unavailable_legend_fields)))
    unsupported_errors = set(overrides.get("standard_error_colors", {})) - set(standard_error_color_defaults(plot.recipe))
    if unsupported_errors and warnings is not None:
        warnings.append("Skipped standard-error colors with no independently owned error artist: " + "; ".join(sorted(unsupported_errors)))
    if "light_interval" in overrides:
        interval = overrides.pop("light_interval")
        overrides["light_schedule"] = {
            **interval, "type": "intervals", "unit": "hours",
            "intervals": [[interval["start"], interval["end"]]],
        }
    fields = _fields_from_overrides(plot, overrides, current_fields)
    gradient = overrides.get("gradient")
    if isinstance(gradient, Mapping) and "_history_aux" in fields:
        endpoints = fields["_history_aux"].setdefault("endpoints", {})
        for endpoint in ("low", "high"):
            endpoints[f'{fields["gradient_palette"]}_{endpoint}'] = fields[f"gradient_{endpoint}"]
    fields["master_visual_override"] = value
    build_plot_editor_overrides(plot, fields)
    return fields


def _parse_limit_text(value: str, *, field: str) -> object:
    text = value.strip()
    if not text or text.casefold() == "auto":
        return "auto"
    try:
        result = json.loads(text)
    except json.JSONDecodeError as error:
        raise PlotEditorError(f"{field} must be 'auto' or JSON such as [0, 10].") from error
    return result


def _parse_series_text(value: str) -> Mapping[str, object]:
    text = value.strip()
    if not text:
        return {}
    try:
        result = json.loads(text)
    except json.JSONDecodeError as error:
        raise PlotEditorError("Series styles must be a JSON object.") from error
    if not isinstance(result, Mapping):
        raise PlotEditorError("Series styles must be a JSON object.")
    return result


def _condition_style_overrides(
    plot: EditablePlotRecipe,
    value: object,
    automatic_colors: Mapping[str, str] | None = None,
) -> dict[str, dict[str, object]]:
    """Translate condition style boxes into validated per-series overrides."""
    if not isinstance(value, Mapping):
        raise PlotEditorError("Condition styles must be a condition-to-style mapping.")
    line_series = _condition_line_series(plot)
    defaults = plot_editor_defaults(plot)["condition_styles"]
    overrides: dict[str, dict[str, object]] = {}
    for condition_id, raw_text in value.items():
        condition_id = str(condition_id)
        if condition_id not in defaults:
            # The UI includes a disabled placeholder for conditions represented
            # only by points/bars/shared artists. It is informational, not an
            # attempted style override.
            if raw_text == "Shared artist (advanced JSON)":
                continue
            raise PlotEditorError(
                f"Condition {condition_id!r} does not have an independently editable line."
            )
        if not isinstance(raw_text, str):
            raise PlotEditorError(f"Condition style for {condition_id!r} must be text.")
        if raw_text == defaults[condition_id]:
            continue
        parts = [part.strip() for part in raw_text.split("|", 2)]
        if len(parts) != 3 or not all(parts):
            raise PlotEditorError(
                "Condition styles must use 'color | line style | marker', "
                "for example '#336699 | -- | o'."
            )
        color, linestyle, marker = parts
        _require_hex_color(color, field=f"Condition style for {condition_id!r}")
        baseline_parts = [part.strip() for part in defaults[condition_id].split("|", 2)]
        if condition_id not in line_series and parts[1:] != baseline_parts[1:]:
            raise PlotEditorError("Bar conditions support HEX color edits only; keep style and marker unchanged.")
        for series in line_series.get(condition_id, ()):
            overrides[str(series.get("id"))] = {
                key: value for key, value, baseline in zip(
                    ("color", "linestyle", "marker"), parts, baseline_parts,
                ) if value != baseline and not (key == "color" and automatic_colors
                                                and value.lower() == automatic_colors.get(condition_id, "").lower())
            }
    return overrides


def apply_gradient_to_displayed_conditions(plot: EditablePlotRecipe, fields: Mapping[str, object]) -> dict[str, object]:
    """Let the selected gradient replace displayed conditions' explicit main colors.

    Other style properties, hidden conditions, and independently styled error
    artists remain untouched. The complete proposal is validated by the caller.
    """
    if not fields.get("gradient_enabled"):
        raise PlotEditorError("Enable Use Gradient before applying it.")
    selected = set(fields.get("included_conditions", ()))
    if not selected:
        raise PlotEditorError("Select at least one condition to display before applying a gradient.")
    eligible = {item["id"] for item in plot.recipe.get("conditions", [])
                if item.get("id") in selected and condition_role(item) in {"negative", "positive", "experimental"}}
    if not eligible:
        raise PlotEditorError("No displayed conditions have a recognized experimental or control role for the gradient.")
    defaults = plot_editor_defaults(plot)["condition_styles"]
    result = copy.deepcopy(dict(fields))
    styles = result["condition_styles"]
    for identity in eligible & defaults.keys():
        current = styles.get(identity, defaults[identity])
        parts = current.split("|", 2) if isinstance(current, str) else []
        if len(parts) != 3:
            raise PlotEditorError(f"Fix the appearance for {identity!r} before applying the gradient.")
        parts[0] = defaults[identity].split("|", 2)[0].strip()
        styles[identity] = " | ".join(part.strip() for part in parts)
    series_styles = dict(_parse_series_text(str(result["series"])))
    series_changed = False
    is_bar = any(item.get("mark") == "bar" for item in plot.recipe.get("series", []))
    for artist in plot.recipe.get("series", []):
        if artist.get("mark") not in {"line", "bar"} or artist.get("role") == "uncertainty":
            continue
        if is_bar and artist.get("mark") == "line" and artist.get("style", {}).get("linestyle") in {"none", "None", ""}:
            continue
        identities = ([artist["condition_id"]] if artist.get("condition_id") else artist.get("condition_ids", []))
        key = str(artist.get("id"))
        style = series_styles.get(key)
        if identities and set(identities).issubset(eligible) and isinstance(style, Mapping) and "color" in style:
            clean = dict(style)
            clean.pop("color")
            series_changed = True
            if clean:
                series_styles[key] = clean
            else:
                series_styles.pop(key)
    if series_changed:
        result["series"] = json.dumps(series_styles, sort_keys=True)
    active = [item for item in plot.recipe.get("conditions", []) if item.get("id") in selected]
    if active and not any(condition_role(item) == "experimental" for item in active):
        # A legacy fixed-control iteration needs automatic mode for a control-only
        # selection to follow the newly applied palette.
        result["gradient_control_mode"] = "auto"
    gradient = {key: result[f"gradient_{key}"] for key in
                ("enabled", "palette", "low", "high", "negative", "positive", "parameter", "control_mode")}
    colors = resolve_condition_colors(plot.recipe, gradient, included_conditions=result.get("included_conditions"))
    remembered = dict(result.get("_gradient_auto_colors", {}))
    for identity in eligible & styles.keys() & colors.keys():
        parts = styles[identity].split("|", 2)
        parts[0] = colors[identity]
        styles[identity] = " | ".join(part.strip() for part in parts)
        remembered[identity] = colors[identity]
    result["_gradient_auto_colors"] = remembered
    return result


def plot_editor_display_fields(
    plot: EditablePlotRecipe, fields: Mapping[str, object], overrides: Mapping[str, object],
) -> dict[str, object]:
    """Reflect automatic preview colors in the condition controls without making them manual."""
    gradient = overrides.get("gradient")
    if not isinstance(gradient, Mapping):
        return dict(fields)
    colors = resolve_condition_colors(plot.recipe, gradient, included_conditions=fields["included_conditions"])
    styles = dict(fields["condition_styles"])
    explicit = overrides.get("condition_colors", {})
    advanced = overrides.get("series", {})
    remembered = {}
    for identity, artists in _condition_line_series(plot).items():
        if any("color" in advanced.get(str(artist.get("id")), {}) for artist in artists):
            colors.pop(identity, None)
    for identity in (styles.keys() & colors.keys()) - explicit.keys():
        _, line, marker = styles[identity].split("|", 2)
        color = colors[identity]
        styles[identity] = f"{color} | {line.strip()} | {marker.strip()}"
        remembered[identity] = color
    return {**fields, "condition_styles": styles, "_gradient_auto_colors": remembered}


def condition_style_validation_errors(
    plot: EditablePlotRecipe,
    value: object,
) -> dict[str, str]:
    """Return per-condition validation messages without aborting a preview.

    The condition table is edited one cell at a time, so callers need to mark
    the offending cell instead of treating a temporary typo as a notebook-wide
    rendering failure. The authoritative override builder still validates the
    complete mapping before rendering or saving.
    """
    if not isinstance(value, Mapping):
        return {"__table__": "Condition styles must be a condition-to-style mapping."}
    errors: dict[str, str] = {}
    for condition_id, raw_text in value.items():
        try:
            _condition_style_overrides(plot, {str(condition_id): raw_text})
        except PlotEditorError as error:
            errors[str(condition_id)] = str(error)
    return errors


def build_plot_editor_overrides(
    plot: EditablePlotRecipe,
    fields: Mapping[str, object],
) -> dict[str, object]:
    """Expose user-input conversion failures through the editor error contract."""
    try:
        return _build_plot_editor_overrides(plot, fields)
    except PlotEditorError:
        raise
    except (ValueError, TypeError, OverflowError) as error:
        raise PlotEditorError(f"Invalid plot input: {error}") from error


def _build_plot_editor_overrides(
    plot: EditablePlotRecipe,
    fields: Mapping[str, object],
) -> dict[str, object]:
    """Turn UI field values into only the visual decisions that differ from v0."""
    defaults = plot_editor_defaults(plot)
    required = set(defaults)
    missing = sorted(name for name in required if name not in fields)
    if missing:
        raise PlotEditorError(f"Editor fields are missing: {', '.join(missing)}.")
    overrides: dict[str, object] = {}
    if fields["line_width"] is not None:
        overrides["line_width"] = fields["line_width"]
    for name in ("markers_visible", "standard_error_visible", "half_value_line_visible"):
        if not isinstance(fields[name], bool):
            raise PlotEditorError(f"{name} must be true or false.")
        overrides[name] = fields[name]
    error_colors = fields["standard_error_colors"]
    if not isinstance(error_colors, Mapping):
        raise PlotEditorError("Standard error colors must be a condition-to-HEX mapping.")
    changed_errors = {}
    for condition_id, color in error_colors.items():
        if condition_id not in defaults["standard_error_colors"]:
            raise PlotEditorError(f"No independently editable standard error for {condition_id!r}.")
        color = _require_hex_color(color, field="Standard error color")
        if color != defaults["standard_error_colors"][condition_id]:
            changed_errors[condition_id] = color
    if changed_errors:
        overrides["standard_error_colors"] = changed_errors
    gradient = {
        key: fields[f"gradient_{key}"] for key in ("enabled", "palette", "low", "high", "negative", "positive", "parameter", "control_mode")
    }
    if plot.recipe.get("conditions"):
        overrides["gradient"] = gradient
    if any(item.get("mark") == "point" or item.get("style", {}).get("marker", "none") not in {"none", "None", "", None}
           for item in plot.recipe.get("series", [])):
        overrides["point_borders"] = bool(fields["point_borders"])
    if bool(fields["data_values_visible"]) != defaults["data_values_visible"]:
        overrides["data_values_visible"] = bool(fields["data_values_visible"])
    identity_fields = normalize_legend_fields(fields["legend_identity_fields"])
    if identity_fields is None:
        raise PlotEditorError("Legend identity fields must be a checklist mapping.")
    if any(identity_fields.values()):
        overrides["legend_identity_fields"] = identity_fields
    for name in FONT_SIZE_FIELDS:
        if fields[name] != defaults[name]:
            overrides[name] = fields[name]
    legend_fields = normalize_x_label_fields(fields["legend_label_fields"])
    if legend_fields is None:
        raise PlotEditorError("Legend label fields must be a checklist mapping.")
    if ("legend_identity_fields" not in overrides and any(legend_fields.values())
            and legend_fields != normalize_x_label_fields(defaults["legend_label_fields"])):
        overrides["legend_label_fields"] = legend_fields
    for name in ("title", "xlabel", "ylabel", "xscale", "yscale"):
        value = str(fields[name])
        if value != defaults[name]:
            overrides[name] = value
    for name in ("xlim", "ylim"):
        value = _parse_limit_text(str(fields[name]), field=name)
        baseline = _parse_limit_text(str(defaults[name]), field=name)
        if value != baseline or (bool(fields["auto_fit_conditions"]) and value != "auto"):
            # Auto-fit otherwise ignores captured limits. A numeric field is an
            # explicit fixed range even when it equals the captured baseline.
            overrides[name] = value
    if bool(fields["grid"]) != defaults["grid"]:
        overrides["grid"] = bool(fields["grid"])
    rotation = fields["x_tick_rotation"]
    if isinstance(rotation, bool) or not isinstance(rotation, (int, float)) or not math.isfinite(rotation):
        raise PlotEditorError("X-label rotation must be a finite number of degrees.")
    if rotation != defaults["x_tick_rotation"]:
        overrides["x_tick_rotation"] = float(rotation)
    fields_selection = normalize_x_label_fields(fields["x_label_fields"])
    if fields_selection is None:
        raise PlotEditorError("X-label fields must be a checklist mapping.")
    baseline_selection = normalize_x_label_fields(defaults["x_label_fields"])
    # Old recipes did not capture a checklist. An empty legacy selection means
    # "preserve recorded tick labels", not "replace labels with blanks".
    if any(fields_selection.values()) and fields_selection != baseline_selection:
        overrides["x_label_fields"] = fields_selection
    default_timepoint = defaults["bar_timepoint"]
    requested_timepoint = fields["bar_timepoint"]
    if default_timepoint is None:
        if requested_timepoint is not None:
            raise PlotEditorError(
                "Bar timepoint selection requires a cache-backed condition-Bar recipe."
            )
    elif not isinstance(requested_timepoint, (int, float)):
        raise PlotEditorError("Bar timepoint must be a number of hours.")
    elif not math.isclose(
        float(requested_timepoint), float(default_timepoint), rel_tol=0, abs_tol=1e-8
    ):
        overrides["bar_timepoint"] = float(requested_timepoint)
    legend = {
        "visible": bool(fields["legend_visible"]),
        "location": str(fields["legend_location"]),
    }
    baseline_legend = {
        "visible": defaults["legend_visible"],
        "location": defaults["legend_location"],
    }
    if legend != baseline_legend:
        overrides["legend"] = legend
    legend_title = fields["legend_title"]
    captured_legend = plot.recipe["axes"].get("legend", {})
    captured_title = captured_legend.get("title") if isinstance(captured_legend, Mapping) else None
    if legend_title != defaults["legend_title"] or (legend["visible"] and legend_title != captured_title):
        overrides.setdefault("legend", {})["title"] = legend_title
    figure = {
        "width_inches": fields["width_inches"],
        "height_inches": fields["height_inches"],
    }
    baseline_figure = {
        "width_inches": defaults["width_inches"],
        "height_inches": defaults["height_inches"],
    }
    if figure != baseline_figure:
        overrides["figure"] = figure
    if bool(fields["light_schedule_enabled"]):
        schedule_type = str(fields["light_schedule_type"])
        schedule = {
            "type": schedule_type,
            "unit": str(fields["light_schedule_unit"]),
            "position": str(fields["light_schedule_position"]),
            "height": fields["light_schedule_height"],
            "color": _require_hex_color(fields["light_schedule_color"], field="Light schedule color"),
            "alpha": fields["light_schedule_alpha"],
        }
        if schedule_type == "intervals":
            try:
                schedule["intervals"] = json.loads(str(fields["light_schedule_intervals"]))
            except json.JSONDecodeError as error:
                raise PlotEditorError("Light intervals must be JSON such as [[0, 1], [2, 3]].") from error
        elif schedule_type == "duty_cycle":
            schedule.update(
                {
                    "start": fields["light_schedule_start"],
                    "end": fields["light_schedule_end"],
                    "light_duration": fields["light_schedule_light_duration"],
                    "dark_duration": fields["light_schedule_dark_duration"],
                }
            )
        else:
            raise PlotEditorError("Light schedule type must be 'intervals' or 'duty_cycle'.")
        overrides["light_schedule"] = schedule
        # Canonical light overlays are captured as span artists. An editor
        # schedule replaces those spans instead of layering a second schedule.
        overrides["replace_light_overlay"] = True
    series = dict(_parse_series_text(str(fields["series"])))
    # The condition table is the approachable editor for the primary line of
    # each condition.  Its explicit choices take precedence over advanced JSON
    # for the same line, which keeps the live preview unsurprising.
    automatic_colors = dict(fields.get("_gradient_auto_colors", {}))
    if gradient["enabled"]:
        for identity, color in resolve_condition_colors(plot.recipe, gradient, included_conditions=fields["included_conditions"]).items():
            automatic_colors.setdefault(identity, color)
    for series_id, style in _condition_style_overrides(plot, fields["condition_styles"], automatic_colors).items():
        series[series_id] = {**series.get(series_id, {}), **style}
    condition_colors = {}
    for condition_id, baseline in defaults["condition_styles"].items():
        current = fields["condition_styles"].get(condition_id, baseline)
        color = current.split("|")[0].strip()
        if color != baseline.split("|")[0].strip() and color.lower() != automatic_colors.get(condition_id, "").lower():
            condition_colors[condition_id] = _require_hex_color(color, field="Condition color")
    if condition_colors:
        overrides["condition_colors"] = condition_colors
    if series:
        overrides["series"] = dict(series)
    conditions = plot_editor_conditions(plot)
    raw_included_conditions = fields["included_conditions"]
    if not isinstance(raw_included_conditions, (list, tuple, set)):
        raise PlotEditorError("Included conditions must be a list of condition IDs.")
    included_conditions = tuple(str(value) for value in raw_included_conditions)
    if conditions:
        available_conditions = tuple(condition.id for condition in conditions)
        unknown_conditions = sorted(set(included_conditions) - set(available_conditions))
        if unknown_conditions:
            raise PlotEditorError(
                f"Unknown included condition(s): {', '.join(unknown_conditions)}."
            )
        canonical_included_conditions = tuple(
            condition_id
            for condition_id in available_conditions
            if condition_id in set(included_conditions)
        )
        if canonical_included_conditions != available_conditions:
            overrides["included_conditions"] = list(canonical_included_conditions)
            if bool(fields["auto_fit_conditions"]):
                overrides["auto_fit_conditions"] = True
    elif included_conditions or bool(fields["auto_fit_conditions"]):
        raise PlotEditorError(
            "Condition filtering requires a normal Plotting rerun to create condition provenance."
        )
    try:
        normalized = normalize_plot_recipe_overrides(plot.recipe, overrides)
        # Preserve the authored schedule (including duty-cycle parameters) for
        # the preview and sidecar. Validation retains the declared time unit;
        # only drawing converts it to the plot's hour-based x-axis.
        # Other overrides retain their usual
        # normalized representation (for example, hex colors).
        if "light_schedule" in overrides:
            normalized["light_schedule"] = overrides["light_schedule"]
        return normalized
    except PlotRecipeAdapterError as error:
        raise PlotEditorError(str(error)) from error


def preview_plot_editor(
    run: RunRecord | str | Path | EditablePlotRecipe,
    plot: EditablePlotRecipe | Mapping[str, object],
    fields: Mapping[str, object] | None = None,
) -> PlotEditorPreview:
    """Render the selected plot in memory without touching run artifacts."""
    # Keep the original two-argument service call available for visual-only
    # callers and older tests. A run is required only when a Bar timepoint is
    # changed, because that request reads the existing transform cache.
    if fields is None:
        fields = plot
        plot = run
        run = None
    if not isinstance(plot, EditablePlotRecipe) or not isinstance(fields, Mapping):
        raise PlotEditorError("Plot editor preview requires a recipe and field mapping.")
    overrides = build_plot_editor_overrides(plot, fields)
    try:
        recipe = plot.recipe
        selected_timepoint = overrides.get("bar_timepoint")
        if isinstance(selected_timepoint, (int, float)):
            if run is None:
                raise PlotEditorError("Select a run before changing a Bar timepoint.")
            recipe, resolved_timepoint = _bar_recipe_for_timepoint(
                run, plot, float(selected_timepoint)
            )
            # Keep a user-authored title intact, while an untouched canonical
            # title follows the selected data snapshot automatically.
            defaults = plot_editor_defaults(plot)
            if str(fields["title"]) == str(defaults["title"]):
                overrides = dict(overrides)
                overrides["title"] = str(recipe.get("title", plot.title))
            overrides = dict(overrides)
            overrides["bar_timepoint"] = resolved_timepoint
        svg, _normalized, renderer = render_plot_recipe_svg(recipe, overrides)
    except PlotRecipeAdapterError as error:
        raise PlotEditorError(str(error)) from error
    except (ValueError, TypeError, OverflowError) as error:
        # Matplotlib also validates freeform text (e.g. MathText), colors and
        # dimensions during drawing. Keep these failures recoverable in the UI.
        raise PlotEditorError(f"Cannot render these plot inputs: {error}") from error
    return PlotEditorPreview(
        plot=plot,
        svg=svg,
        # Preserve the raw editor choices in the sidecar. In particular, a
        # minute-based light schedule must remain in minutes when reopened.
        # The renderer converts to hours only when drawing schedule patches.
        overrides=overrides,
        renderer=renderer,
    )


def save_plot_editor_preview(
    run: RunRecord | str | Path,
    preview: PlotEditorPreview,
) -> PlotIteration:
    """Save a current preview only if its plot-index recipe has not changed."""
    record = _record(run)
    current = select_editable_plot_recipe(record, preview.plot.id)
    if current is None or current.index_sha256 != preview.plot.index_sha256:
        raise PlotEditorError(
            "The canonical plot changed after this preview. Reload and review the new baseline first."
        )
    return save_plot_iteration(
        record,
        preview.plot.identity.output_stem,
        preview.plot.identity.plot_key,
        svg=preview.svg,
        overrides=preview.overrides,
        renderer=preview.renderer,
        title=str(preview.overrides.get("title", preview.plot.title)),
        plot_spec_version=int(preview.plot.recipe.get("version", 1)),
    )
