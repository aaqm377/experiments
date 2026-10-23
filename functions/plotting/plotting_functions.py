#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Sep  8 13:39:14 2025

@author: andres

List of all the functions necessary for all graph.py.

"""

from __future__ import annotations
from contextlib import contextmanager
from contextvars import ContextVar
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import math
from collections import OrderedDict
import matplotlib.patches as mpatches
import pandas as pd
import matplotlib.pyplot as plt
from collections import OrderedDict
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from functions.plotting.legend_labels import LEGEND_IDENTITY_FIELDS

try:  # Supports direct-file loading used by legacy utility tests.
    from .plot_recipes import recipe_from_matplotlib, validate_plot_recipe
except ImportError:  # pragma: no cover - exercised by importlib file loading
    from functions.plotting.plot_recipes import recipe_from_matplotlib, validate_plot_recipe


_TARGET_SVG_PLOT_KEY: ContextVar[str | None] = ContextVar(
    "target_svg_plot_key",
    default=None,
)


@contextmanager
def targeted_svg_export(plot_key: str):
    """Save only one shared-helper plot while a plotting module reruns."""
    token = _TARGET_SVG_PLOT_KEY.set(str(plot_key))
    try:
        yield
    finally:
        _TARGET_SVG_PLOT_KEY.reset(token)


def _write_shared_plot_index(
    results_folder: str,
    svg_stem: str,
    page_index: int,
    plot_key: str,
    title: str,
    recipe: dict[str, object] | None = None,
) -> None:
    """Update the generic PDF-page index used by legacy plotting modules."""
    index_folder = Path(results_folder) / "svg" / svg_stem
    if page_index == 1 and index_folder.is_dir():
        shutil.rmtree(index_folder)
    index_folder.mkdir(parents=True, exist_ok=True)
    index_path = index_folder / "plot_index.json"
    payload = {
        "version": 1,
        "output_stem": svg_stem,
        "pdf_relative_path": f"{svg_stem}.pdf",
        "producer": {
            "stage": "plotting",
            "module": "shared_pdf_bundle",
        },
        "plots": [],
    }
    if page_index > 1 and index_path.is_file():
        try:
            existing = json.loads(index_path.read_text(encoding="utf-8"))
            if isinstance(existing, dict) and isinstance(existing.get("plots"), list):
                payload = existing
        except (OSError, TypeError, ValueError, json.JSONDecodeError):
            pass
    plot_entry: dict[str, object] = {
        "key": plot_key,
        "page": page_index,
        "title": title,
        "svg_filename": f"{plot_key}.svg",
        "svg_relative_path": f"svg/{svg_stem}/{plot_key}.svg",
    }
    if recipe is not None:
        validate_plot_recipe(recipe)
        plot_entry["recipe"] = recipe
    payload["plots"].append(plot_entry)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=".plot-index.",
        suffix=".json",
        dir=index_folder,
        text=True,
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
            handle.write("\n")
        temporary.replace(index_path)
    finally:
        temporary.unlink(missing_ok=True)


# ==============================
# Color utils
# ==============================

def hex_to_rgb(h: str) -> tuple[int, int, int]:
    """Convert #RRGGBB -> (R, G, B)."""
    h = h.strip()
    if not re.fullmatch(r"#?[0-9a-fA-F]{6}", h):
        raise ValueError(f"Invalid hex color: {h}")
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb: tuple[float, float, float]) -> str:
    """Convert (R, G, B) -> #RRGGBB; clamps to [0,255]."""
    r, g, b = (int(round(x)) for x in rgb)
    r = max(0, min(255, r))
    g = max(0, min(255, g))
    b = max(0, min(255, b))
    return f"#{r:02x}{g:02x}{b:02x}"


def linear_gradient(start_hex: str, end_hex: str, n: int) -> list[str]:
    """
    Inclusive gradient of n hex colors from start_hex -> end_hex.
    n=1 follows your rule: return the darker (end) color only.
    """
    if n <= 0:
        return []
    if n == 1:
        return [end_hex]
    s = hex_to_rgb(start_hex)
    e = hex_to_rgb(end_hex)
    out = []
    for i in range(n):
        t = i / (n - 1)  # 0..1
        rgb = (s[0] + (e[0]-s[0])*t, s[1] + (e[1]-s[1])*t, s[2] + (e[2]-s[2])*t)
        out.append(rgb_to_hex(rgb))
    return out


def save_figure_pdf_and_svg(
    pdf,
    results_folder: str,
    svg_stem: str,
    page_index: int,
    *,
    export_pdf: bool = True,
    export_svg: bool = False,
    write_plot_index: bool = True,
    recipe_context: dict[str, object] | None = None,
) -> None:
    """
    Save the active figure to the PDF, index it, and optionally write its SVG.

    Shared plotting modules default to PDF plus index. During a targeted Main
    Hub export, only the matching stable plot key is written as SVG.
    """
    fig = plt.gcf()
    if export_pdf and pdf is not None:
        pdf.savefig(fig, bbox_inches="tight")
    title = ""
    if getattr(fig, "_suptitle", None) is not None:
        title = fig._suptitle.get_text() or ""
    if not title and fig.axes:
        title = fig.axes[0].get_title() or ""

    slug_source = title or svg_stem
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", slug_source).strip("_").lower()
    if not slug:
        slug = svg_stem

    plot_key = f"{page_index:02d}_{slug}"
    # Legacy producers can provide their grouping and recomputation metadata
    # without teaching this shared exporter about their dataframe structure.
    # A producer-specific context attached directly to the Figure takes
    # precedence, which is used by specialised plotters such as curve-fit.
    if recipe_context is not None and not hasattr(fig, "_experiment_plot_recipe_context"):
        setattr(fig, "_experiment_plot_recipe_context", recipe_context)
    recipe = recipe_from_matplotlib(
        fig,
        plot_key=plot_key,
        title=title or svg_stem,
        producer={"module": "shared_pdf_bundle"},
    )
    target_plot_key = _TARGET_SVG_PLOT_KEY.get()
    if write_plot_index and target_plot_key is None:
        _write_shared_plot_index(
            results_folder,
            svg_stem,
            page_index,
            plot_key,
            title or svg_stem,
            recipe,
        )

    svg_folder = os.path.join(results_folder, "svg", svg_stem)
    os.makedirs(svg_folder, exist_ok=True)
    svg_file_path = os.path.join(svg_folder, f"{plot_key}.svg")
    if export_svg or target_plot_key == plot_key:
        # Keep labels editable in vector editors instead of outlining glyphs.
        with plt.rc_context({"svg.fonttype": "none"}):
            fig.savefig(svg_file_path, format="svg", bbox_inches="tight")


def _value_column_name(df: pd.DataFrame, base_name: str) -> str | None:
    """Return the canonical parameter value column name when present."""
    column_name = f"{base_name}_value"
    if column_name in df.columns:
        return column_name
    return None


def _row_value(row: dict | pd.Series, base_name: str):
    """Return the canonical row value for a parameter."""
    column_name = f"{base_name}_value"
    try:
        return row.get(column_name, None)
    except AttributeError:
        return row[column_name] if column_name in row else None


def sort_controls_first(df: pd.DataFrame, config: dict | None = None) -> pd.DataFrame:
    """
    Return a copy sorted so negative/positive controls appear before experimental rows.

    Experimental rows are grouped by condition_reporter first, then sorted by the
    configured gradient parameter value when available so the rendered plot
    order matches increasing dose/value within each condition/reporter block.
    The helper tolerates either `control` or `Control` column naming.
    """
    control_col = next((col for col in ("control", "Control") if col in df.columns), None)
    if control_col is None:
        return df

    out = df.copy()
    control_order = {"negative": 0, "positive": 1, "experimental": 2}
    control_rank = (
        out[control_col]
        .astype(str)
        .str.strip()
        .str.lower()
        .map(control_order)
        .fillna(99)
        .astype(int)
    )
    out = out.assign(_control_rank=control_rank)

    def _numeric_sort_key(column_name: str) -> pd.Series:
        if column_name not in out.columns:
            return pd.Series([float("inf")] * len(out), index=out.index)
        return pd.to_numeric(out[column_name], errors="coerce").fillna(float("inf"))

    gradient_by = None
    if isinstance(config, dict):
        gradient_by = (config.get("color_mapping", {}) or {}).get("gradient_by")
    if gradient_by not in ("parameter_1", "parameter_2"):
        ind1_col = _value_column_name(out, "parameter_1")
        ind2_col = _value_column_name(out, "parameter_2")
        if ind1_col is not None and out[ind1_col].notna().any():
            gradient_by = "parameter_1"
        elif ind2_col is not None and out[ind2_col].notna().any():
            gradient_by = "parameter_2"

    primary_conc_col = _value_column_name(out, gradient_by) if gradient_by in ("parameter_1", "parameter_2") else None
    other_base = "parameter_2" if gradient_by == "parameter_1" else "parameter_1"
    secondary_conc_col = _value_column_name(out, other_base)

    sort_cols = ["_control_rank"]
    for candidate in ("condition_reporter", "Condition_Reporter"):
        if candidate in out.columns:
            sort_cols.append(candidate)
    if primary_conc_col is not None:
        out = out.assign(_primary_conc=_numeric_sort_key(primary_conc_col))
        sort_cols.append("_primary_conc")
    if secondary_conc_col in out.columns:
        out = out.assign(_secondary_conc=_numeric_sort_key(secondary_conc_col))
        sort_cols.append("_secondary_conc")
    for candidate in ("unique_label", "plotting_label"):
        if candidate in out.columns:
            sort_cols.append(candidate)

    drop_cols = [c for c in ("_control_rank", "_primary_conc", "_secondary_conc") if c in out.columns]
    return out.sort_values(sort_cols, kind="stable").drop(columns=drop_cols)


def resolve_control_subsets(
    grouped: pd.DataFrame,
    final_combined_df: pd.DataFrame,
    host_condition: str | None = None,
    exclude_control_reporters: list[str] | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Return negative/positive control subsets for grouped and raw data.

    The per-condition plots should show the full control set, matching the
    combined plots. `host_condition` is accepted for backward compatibility but
    does not filter the returned control rows.
    """
    neg_group = grouped[grouped["control"] == "negative"]
    pos_group = grouped[grouped["control"] == "positive"]
    neg_final = final_combined_df[final_combined_df["control"] == "negative"]
    pos_final = final_combined_df[final_combined_df["control"] == "positive"]

    exclude_control_reporters = [str(x).strip() for x in (exclude_control_reporters or []) if str(x).strip()]
    if exclude_control_reporters:
        reporter_col = "reporter" if "reporter" in neg_group.columns or "reporter" in pos_group.columns else None
        if reporter_col is not None:
            neg_group = neg_group[~neg_group[reporter_col].astype(str).isin(exclude_control_reporters)]
            pos_group = pos_group[~pos_group[reporter_col].astype(str).isin(exclude_control_reporters)]
            neg_final = neg_final[~neg_final[reporter_col].astype(str).isin(exclude_control_reporters)]
            pos_final = pos_final[~pos_final[reporter_col].astype(str).isin(exclude_control_reporters)]

    return neg_group, pos_group, neg_final, pos_final


# ==============================
# Config helpers
# ==============================

def experimental_series_name(config: dict, gradient_by: str) -> str:
    """
    Human-readable label in the legend for the experimental gradient series.
    """
    if gradient_by == "parameter_1":
        return config.get("parameter_1", "Parameter 1")
    if gradient_by == "parameter_2":
        # YAML uses e.g. 'blue_light'
        return config.get("parameter_2", "Parameter 2").replace("_", " ").title()
    return gradient_by


def _isnum(x):
    try:
        float(x)
        return True
    except Exception:
        return False


def _optional_text(value) -> str:
    """Return stripped text, treating pandas missing values as empty."""

    if value is None or pd.isna(value):
        return ""
    return str(value).strip()


def _format_label_barline(key, row, config):
    """
    Rich label formatter for bar/line graphs.
    Uses the full 6-tuple canonical key:
      (condition_reporter, parameter_1, parameter_1_value,
       parameter_2, parameter_2_value, control)

    Only displays the parameter that the gradient is defined over
    (config['color_mapping']['gradient_by']).

    Units are taken from the per-condition row (DataFrame), not config.
    """
    (
        condition_reporter,
        parameter_1,
        parameter_1_value,
        parameter_2,
        parameter_2_value,
        control,
    ) = key

    # Units from DataFrame row if available
    if row is not None:
        ind1_units = _optional_text(row.get("parameter_1_units"))
        ind2_units = _optional_text(row.get("parameter_2_units"))
    else:
        # Fallback to empty strings if no row info
        ind1_units = ""
        ind2_units = ""

    # Which parameter controls the gradient?
    cm = config.get("color_mapping", {})
    gradient_by = cm.get("gradient_by", "parameter_1")  # default

    def _format_parameter_label(name, conc, units):
        if not name or str(name) in ("None", ""):
            return ""

        if conc in (None, "", "None"):
            return str(name)

        units = str(units).strip()
        conc_str = f"{conc} {units}".strip()
        return f"{name} ({conc_str})".strip()

    # --- Controls: include the active parameter and units ---
    if control == "negative":
        label = config.get("legend_negative_label", "Negative Control")
        if gradient_by == "parameter_2":
            control_parameter = _format_parameter_label(parameter_2, parameter_2_value, ind2_units)
            if not control_parameter:
                control_parameter = _format_parameter_label(parameter_1, parameter_1_value, ind1_units)
        else:
            control_parameter = _format_parameter_label(parameter_1, parameter_1_value, ind1_units)
            if not control_parameter:
                control_parameter = _format_parameter_label(parameter_2, parameter_2_value, ind2_units)
        return f"{label} | {control_parameter}".strip(" |") if control_parameter else label
    if control == "positive":
        label = config.get("legend_positive_label", "Positive Control")
        if gradient_by == "parameter_2":
            control_parameter = _format_parameter_label(parameter_2, parameter_2_value, ind2_units)
            if not control_parameter:
                control_parameter = _format_parameter_label(parameter_1, parameter_1_value, ind1_units)
        else:
            control_parameter = _format_parameter_label(parameter_1, parameter_1_value, ind1_units)
            if not control_parameter:
                control_parameter = _format_parameter_label(parameter_2, parameter_2_value, ind2_units)
        return f"{label} | {control_parameter}".strip(" |") if control_parameter else label

    # --- Experimental: show only the gradient parameter ---
    label = ""

    if gradient_by == "parameter_2":
        # Legend varies over parameter_2 concentration
        if parameter_2 and parameter_2 not in ("None", ""):
            conc2_str = (
                f"{parameter_2_value}{ind2_units}"
                if parameter_2_value not in (None, "None", "")
                else ""
            )
            label = f"{parameter_2} {conc2_str}".strip()
        # Fallbacks if parameter_2 info is missing
        elif parameter_1 and parameter_1 not in ("None", ""):
            conc1_str = (
                f"{parameter_1_value}{ind1_units}"
                if parameter_1_value not in (None, "None", "")
                else ""
            )
            label = f"{parameter_1} {conc1_str}".strip()
        else:
            label = (
                str(condition_reporter)
                if condition_reporter not in (None, "None", "")
                else ""
            )

    else:
        # Default: gradient_by == "parameter_1"
        if parameter_1 and parameter_1 not in ("None", ""):
            conc1_str = (
                f"{parameter_1_value}{ind1_units}"
                if parameter_1_value not in (None, "None", "")
                else ""
            )
            label = f"{parameter_1} {conc1_str}".strip()
        # Fallbacks if parameter_1 info is missing
        elif parameter_2 and parameter_2 not in ("None", ""):
            conc2_str = (
                f"{parameter_2_value}{ind2_units}"
                if parameter_2_value not in (None, "None", "")
                else ""
            )
            label = f"{parameter_2} {conc2_str}".strip()
        else:
            label = (
                str(condition_reporter)
                if condition_reporter not in (None, "None", "")
                else ""
            )

    return label

def _format_label_mic(key, row, config):
    """
    Human-readable labels for MIC plots (full condition).
    Units are taken from the per-condition row (DataFrame), not config.
    """
    condition_reporter, parameter_1, parameter_1_value, parameter_2, parameter_2_value, control = key

    # Units from DataFrame row if available
    if row is not None:
        units = _optional_text(row.get("parameter_2_units"))
    else:
        units = ""

    light_str = str(parameter_2).replace("_", " ").title() if parameter_2 else "Light"
    conc_str = f"{parameter_2_value}{units}" if parameter_2_value not in (None, "", "None") else ""
    rep = condition_reporter or ""
    ctl = control.title() if isinstance(control, str) else ""

    if control == "experimental":
        return f"{rep} | {light_str} {conc_str}".strip()
    else:
        return f"{rep} | {light_str} {conc_str} ({ctl} Control)".strip()


def add_bar_data_labels(ax, config, fmt="%.2f"):
    if not config['bar_plot'].get('data_labels', False):
        return

    label_padding = config['bar_plot']['error_bars'].get('label_padding', 2)
    label_size = config['bar_plot'].get('data_labelsize', None)

    for container in ax.containers:
        if hasattr(container, "datavalues"):
            labels = ax.bar_label(
                container,
                fmt=fmt,
                padding=label_padding,
                fontsize=label_size,   # <-- key line
            )
            for label in labels:
                label.set_bbox(dict(
                    facecolor='white',
                    edgecolor='none',
                    boxstyle='round,pad=0.1'
                ))
    
    
# ==============================
# Mapping builders
# ==============================

# ================================================================
# === 1. Canonical color key maker ===============================
# ================================================================


def make_color_key(row: dict | pd.Series) -> tuple:
    """Return the canonical 6-tuple key for consistent color mapping."""
    return (
        row.get("condition_reporter", None),
        row.get("parameter_1", None),
        _row_value(row, "parameter_1"),
        row.get("parameter_2", None),
        _row_value(row, "parameter_2"),
        row.get("control", None),
    )



# ================================================================
# === 2. Build color mapping =====================================
# ================================================================

def build_color_mapping(grouped: pd.DataFrame, config: dict) -> tuple[dict, list, list]:
    """
    Returns (color_mapping, unique_values_sorted).

    Generalized version for all legend cases (bar, line, MIC).
    Keyed by 6-tuple:
      (condition_reporter, parameter_1, parameter_1_value,
       parameter_2, parameter_2_value, control)
    """
    cm = config["color_mapping"]
    ctrl_pal = config["palettes"]["control"]
    exp_palettes = config["palettes"]["experimental"]
    use_gradient = cm.get("use_gradient", True)
    gradient_palette_name = cm.get("gradient_palette", None)
    gradient_by = cm.get("gradient_by", "parameter_1")

    color_mapping = OrderedDict()
    unique_values = []

    # -----------------------------------------------------------------
    # Build unique condition rows for color assignment
    # -----------------------------------------------------------------
    required_cols = [
        "condition_reporter",
        "parameter_1",
        "parameter_2",
        "control",
    ]
    ind1_value_col = _value_column_name(grouped, "parameter_1")
    ind2_value_col = _value_column_name(grouped, "parameter_2")
    if ind1_value_col is None or ind2_value_col is None:
        raise ValueError("Grouped dataframe is missing one or more parameter value columns.")
    required_cols.extend([ind1_value_col, ind2_value_col])
    unique_rows = grouped[required_cols].drop_duplicates().copy()

    # -----------------------------------------------------------------
    # CASE A: Non-gradient mode → Matplotlib color cycle for all
    # -----------------------------------------------------------------
    if not use_gradient:
        cycle = plt.rcParams["axes.prop_cycle"].by_key()["color"]
        for i, (_, row) in enumerate(unique_rows.iterrows()):
            key = make_color_key(row)
            color_mapping[key] = cycle[i % len(cycle)]
            unique_values.append(key)
        return color_mapping, unique_values, required_cols

    # -----------------------------------------------------------------
    # CASE B: Gradient mode → fixed control palette + gradient for exp.
    # -----------------------------------------------------------------
    # Controls first
    controls = unique_rows[unique_rows["control"].isin(["negative", "positive"])]
    for _, row in controls.iterrows():
        key = make_color_key(row)
        ctl = row["control"]
        color_mapping[key] = ctrl_pal.get(ctl, "#808080")
        unique_values.append(key)

    # Experimentals next
    exp_subset = unique_rows[unique_rows["control"] == "experimental"]
    if exp_subset.empty:
        return color_mapping, unique_values, required_cols

    # Determine which parameter controls color variation
    GB = gradient_by
    GB_conc = _value_column_name(grouped, GB)
    other = "parameter_2" if GB == "parameter_1" else "parameter_1"
    other_conc = _value_column_name(grouped, other)
    if GB_conc is None or other_conc is None:
        raise ValueError("Grouped dataframe is missing one or more parameter value columns.")

    # Get gradient palette
    palette_list = exp_palettes.get(gradient_palette_name, [])
    if len(palette_list) < 2:
        raise ValueError(
            f"Experimental palette '{gradient_palette_name}' must define ≥2 colors."
        )
    start_hex, end_hex = palette_list[0], palette_list[-1]

    # Group experimentals by context (everything except gradient dimension)
    context_cols = ["condition_reporter", other, other_conc]
    for ctx_vals, ctx_df in exp_subset.groupby(context_cols, dropna=False):
        # unique sorted concentrations
        concs = (
            ctx_df[GB_conc]
            .dropna()
            .sort_values(key=lambda s: s.map(lambda x: float(x) if str(x).replace(".", "", 1).isdigit() else str(x)))
            .unique()
            .tolist()
        )
        if len(concs) == 0:
            continue
        steps = linear_gradient(start_hex, end_hex, len(concs))
        conc_to_color = dict(zip(concs, steps))
        for _, r in ctx_df.iterrows():
            key = make_color_key(r)
            color_mapping[key] = conc_to_color.get(r[GB_conc], steps[-1])
            unique_values.append(key)

    return color_mapping, unique_values, required_cols




# ================================================================
# === 3. Resolve color ===========================================
# ================================================================
def normalize_to_color_key(key_like) -> tuple:
    """Normalize any key-like input (tuple, string, dict, Series) to the 6-tuple form."""
    if isinstance(key_like, tuple):
        # pad or trim to length 6
        if len(key_like) == 6:
            return key_like
        elif len(key_like) < 6:
            return tuple(list(key_like) + [None] * (6 - len(key_like)))
        else:
            return key_like[:6]
    if isinstance(key_like, (dict, pd.Series)):
        return make_color_key(key_like)
    if isinstance(key_like, str):
        # control-only label
        return (None, None, None, None, None, key_like)
    return (None, None, None, None, None, None)


def resolve_color(color_mapping: dict, config: dict, key_like, index_map: dict | None = None) -> str:
    """
    Return the mapped color for any key-like input.
    If `index_map` is provided, expand a shorter tuple into the canonical 6-tuple
    according to that mapping.

    index_map: {short_index -> canonical_index}
       Example (MIC grouping by [rep, parameter_2, parameter_2_value, control]):
           {0:0, 1:3, 2:4, 3:5}
    """
    cm = config["color_mapping"]
    use_gradient = cm.get("use_gradient", True)
    ctrl_pal = config["palettes"]["control"]

    # --- Expand short key if mapping is given ---
    if isinstance(key_like, tuple) and index_map:
        full = [None] * 6
        for short_i, full_i in index_map.items():
            if short_i < len(key_like):
                full[full_i] = key_like[short_i]
        key = tuple(full)
    else:
        key = normalize_to_color_key(key_like)

    # --- Exact match ---
    if key in color_mapping:
        return color_mapping[key]

    # --- 2️⃣ Wildcard “any-position” partial match ---
    #     Each non-None value in key must appear somewhere in mapping_key.
    for mapping_key, color in color_mapping.items():
    # match succeeds if every non-None element of key equals the corresponding position in mapping_key
        if all(
            (k_val is None) or (k_val == m_val)
            for k_val, m_val in zip(key, mapping_key)
        ):
            return color

    # --- Control fallback (gradient mode) ---
    control = key[-1]
    if use_gradient and control in ("negative", "positive"):
        return ctrl_pal.get(control, "#808080")

    # --- Final fallback ---
    return "#808080"


# ================================================================
# === 4. Build bar style dict & seaborn palette ==================
# ================================================================
def build_bar_style_dict(color_mapping: dict, config: dict) -> dict:
    """Mirror color_mapping into a style dictionary."""
    style_dict = {}
    for key, color in color_mapping.items():
        style_dict[key] = {"color": color}
    return style_dict


def bar_palette_from_styles(
    bar_style_dict: dict, grouped: pd.DataFrame, config: dict
) -> dict:
    """
    Build a Seaborn-compatible palette {unique_label -> hex_color}.
    Looks up each row’s canonical key in bar_style_dict.
    """
    palette = {}
    for _, row in grouped.iterrows():
        label = row["unique_label"]
        key = make_color_key(row)
        palette[label] = bar_style_dict.get(key, {}).get("color", "#808080")
    return palette




# ================================================================
# === 5. Build legend handles ====================================
# ================================================================

# def build_legend_handles(ax, grouped: pd.DataFrame, config: dict, color_mapping: dict, plot_kind="line"):
#     """
#     Build per-plot legend handles directly from color_mapping.
#     Works for 'bar', 'line', and 'mic' plots.
#     """
#     legend_case = config["legend_handles_case"].lower()
#     cm = config["color_mapping"]
#     use_gradient = cm.get("use_gradient", True)

#     items = OrderedDict()

#     # Choose label formatter
#     if legend_case in ("mic",):
#         formatter = _format_label_mic
#     else:
#         formatter = _format_label_barline

#     # Controls first
#     for key, color in color_mapping.items():
#         control = key[-1]
#         if control in ("negative", "positive"):
#             label = formatter(key, config)
#             if label not in items:
#                 items[label] = color

#     # Experimentals next
#     for key, color in color_mapping.items():
#         control = key[-1]
#         if control != "experimental":
#             continue
#         label = formatter(key, config)
#         if label not in items:
#             items[label] = color

#     # Create matplotlib handles
#     handles = []
#     for lbl, col in items.items():
#         if plot_kind == "bar":
#             h = Patch(facecolor=col, edgecolor="black", linewidth=0.5, label=lbl)
#         else:  # line plot
#             style = config.get("line_plot", {}).get("style", "-")
#             marker = config.get("line_plot", {}).get("marker", "o")
#             h = Line2D([0], [0], color=col, linestyle=style, marker=marker, label=lbl)
#         handles.append(h)

#     # Apply to axis
#     if handles:
#         ax.legend(
#             handles=handles,
#             title=config.get("legend_title", None),
#             loc=config.get("legend_loc", "best"),
#         )
#     return handles

def build_legend_handles(
    ax,
    grouped: pd.DataFrame,
    config: dict,
    color_mapping: dict,
    plot_kind: str = "line",
):
    """
    Build per-plot legend handles directly from color_mapping.
    Works for 'bar', 'line', and 'mic' plots.

    Units (parameter_1_units / parameter_2_units) are taken from the
    per-condition rows in `grouped`, not from `config`.
    """

    setattr(ax, "_experiment_legend_identity_fields", LEGEND_IDENTITY_FIELDS)
    legend_case = str(
        config.get("legend_handles_case") or plot_kind
    ).casefold()
    cm = config["color_mapping"]
    use_gradient = cm.get("use_gradient", True)

    items: OrderedDict[str, tuple[object, tuple[str, ...]]] = OrderedDict()

    # ----------------------------------------------------------
    # 1. Choose label formatter (must accept: (key, row, config))
    # ----------------------------------------------------------
    if legend_case in ("mic",):
        formatter = _format_label_mic
    else:
        formatter = _format_label_barline

    # ----------------------------------------------------------
    # 2. Build a lookup from canonical color key -> representative row
    #    so we can get units from the DataFrame for labels.
    # ----------------------------------------------------------
    key_cols = [
        "condition_reporter",
        "parameter_1",
        "parameter_1_units",
        "parameter_2",
        "parameter_2_units",
        "control",        
    ]
    ind1_value_col = _value_column_name(grouped, "parameter_1")
    ind2_value_col = _value_column_name(grouped, "parameter_2")
    if ind1_value_col is None or ind2_value_col is None:
        raise ValueError("Grouped dataframe is missing one or more parameter value columns.")
    key_cols.extend([ind1_value_col, ind2_value_col])
    available_cols = [c for c in key_cols if c in grouped.columns]
    unique_rows = grouped[available_cols].drop_duplicates().copy()

    row_lookup = {}
    for _, row in unique_rows.iterrows():
        key = make_color_key(row)  # canonical 6-tuple (no units)
        # first come, first served for a given condition key
        if key not in row_lookup:
            row_lookup[key] = row

    def get_row_for_key(key):
        """
        Retrieve a representative row for this canonical 6-tuple key.
        If an exact match isn't found (e.g., weird type mismatches),
        fall back to a simple search over grouped.
        """
        row = row_lookup.get(key)
        if row is not None:
            return row

        # Fallback: try to match by core fields in grouped
        (
            condition_reporter,
            parameter_1,
            parameter_1_value,
            parameter_2,
            parameter_2_value,
            control,
        ) = key

        candidates = grouped[grouped["control"] == control]
        if "condition_reporter" in grouped.columns:
            candidates = candidates[candidates["condition_reporter"] == condition_reporter]

        # helper to compare concs even if str vs float
        def equal(a, b):
            try:
                return float(a) == float(b)
            except Exception:
                return str(a) == str(b)

        for _, r in candidates.iterrows():
            ok1 = (
                _row_value(r, "parameter_1") is None
                or equal(_row_value(r, "parameter_1"), parameter_1_value)
            )
            ok2 = (
                _row_value(r, "parameter_2") is None
                or equal(_row_value(r, "parameter_2"), parameter_2_value)
            )
            if ok1 and ok2:
                return r

        return None  # no good match found; formatter will see row=None

    plotted_keys = {
        make_color_key(row)
        for _, row in grouped.iterrows()
    }

    def condition_ids_for_key(key) -> tuple[str, ...]:
        if "unique_label" not in grouped.columns:
            return ()
        return tuple(
            dict.fromkeys(
                str(row["unique_label"])
                for _, row in grouped.iterrows()
                if make_color_key(row) == key and str(row["unique_label"])
            )
        )

    def add_legend_item(label: str, color: object, key) -> None:
        condition_ids = condition_ids_for_key(key)
        if label not in items:
            items[label] = (color, condition_ids)
            return
        current_color, current_ids = items[label]
        items[label] = (
            current_color,
            tuple(dict.fromkeys([*current_ids, *condition_ids])),
        )

    # ----------------------------------------------------------
    # 3. Build labels: controls first, then experimentals
    # ----------------------------------------------------------

    # Controls first
    for key, color in color_mapping.items():
        control = key[-1]
        if control in ("negative", "positive"):
            if key not in plotted_keys:
                continue
            row = get_row_for_key(key)
            label = formatter(key, row, config)
            if label:
                add_legend_item(label, color, key)

    # Experimentals next
    for key, color in color_mapping.items():
        control = key[-1]
        if control != "experimental":
            continue
        if key not in plotted_keys:
            continue
        row = get_row_for_key(key)
        label = formatter(key, row, config)
        if label:
            add_legend_item(label, color, key)

    # ----------------------------------------------------------
    # 4. Create matplotlib handles
    # ----------------------------------------------------------
    handles = []
    legend_conditions = {}
    for lbl, (col, condition_ids) in items.items():
        if plot_kind == "bar":
            h = Patch(facecolor=col, edgecolor="black", linewidth=0.5, label=lbl)
        else:  # line plot
            style = config.get("line_plot", {}).get("style", "-")
            marker = config.get("line_plot", {}).get("marker", "o")
            h = Line2D([0], [0], color=col, linestyle=style, marker=marker, label=lbl)
        setattr(h, "_experiment_condition_ids", condition_ids)
        legend_conditions[lbl] = condition_ids
        handles.append(h)

    # ----------------------------------------------------------
    # 5. Apply to axis
    # ----------------------------------------------------------
    if handles:
        setattr(ax, "_experiment_legend_conditions", legend_conditions)
        ax.legend(
            handles=handles,
            title=config.get("legend_title", None),
            loc=config.get("legend_loc", "best"),
        )

    return handles



# ==============================
# Template for future shared fns
# ==============================
# def your_function_name(arg1: Type, arg2: Type, *, option: bool=False) -> ReturnType:
#     """
#     Short description
#     Parameters
#     ----------
#     arg1 : Type
#         Meaning.
#     arg2 : Type
#         Meaning.
#     option : bool, optional
#         Meaning, by default False.
#     Returns
#     -------
#     ReturnType
#         What this returns.
#     """
#     ...


# CHATGPT Notes:
    # I used public names (hex_to_rgb, not _hex_to_rgb) since the module is meant to be imported.
    
    # Everything is type-hinted and documented.
    
    # The three high-level builders you call from plots are:
    
        # build_color_mapping(...)
        
        # build_bar_style_dict(...)
        
        # build_legend_handles(...)
        
        # plus bar_palette_from_styles(...)
