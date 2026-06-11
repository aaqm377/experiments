#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Sep  8 13:39:14 2025

@author: andres

List of all the functions necessary for all graph.py.

"""

from __future__ import annotations
import re
import math
from collections import OrderedDict
import matplotlib.patches as mpatches
import pandas as pd
import matplotlib.pyplot as plt
from collections import OrderedDict
from matplotlib.patches import Patch
from matplotlib.lines import Line2D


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




# ==============================
# Config helpers
# ==============================

def gradient_units_from_config(config: dict, gradient_by: str) -> str:
    """
    gradient_by is 'inducer_1' or 'inducer_2'. We read units like 'inducer_1_units'.
    """
    suffix = gradient_by[-1]  # '1' or '2'
    return (config.get(f"inducer_{suffix}_units") or "").strip()


def experimental_series_name(config: dict, gradient_by: str) -> str:
    """
    Human-readable label in the legend for the experimental gradient series.
    """
    if gradient_by == "inducer_1":
        return config.get("inducer_1", "Inducer 1")
    if gradient_by == "inducer_2":
        # YAML uses e.g. 'blue_light'
        return (config.get("inducer_2", "Inducer 2").replace("_", " ").title())
    return gradient_by


# def resolve_color(color_mapping: dict, config: dict, color_key: tuple) -> str:
#     """
#     Centralized color resolver.

#     Accepts color_key of length 2 or 3:
#       (inducer_2, conc)              -> assumes experimental
#       (inducer_2, conc, control)     -> full specification
#     """
#     ctrl_pal = config['palettes']['control']

#     # gracefully handle both tuple lengths
#     if len(color_key) == 2:
#         inducer_2, conc = color_key
#         control_status = 'experimental'
#     elif len(color_key) == 3:
#         inducer_2, conc, control_status = color_key
#     else:
#         raise ValueError(f"Unexpected color_key format: {color_key}")

#     # now same logic
#     if control_status == 'negative':
#         return ctrl_pal.get('negative', '#ff00ff')
#     elif control_status == 'positive':
#         return ctrl_pal.get('positive', '#ff00ff')
#     else:
#         return color_mapping.get((inducer_2, conc, 'experimental'), '#ff00ff')

def resolve_color(color_mapping: dict, config: dict, color_key) -> str:
    """
    Resolve a color from the precomputed color_mapping with consistent rules.

    MIC:
      - If use_gradient=True and key denotes a control, return control palette immediately.
      - Otherwise prefer exact key; then try downgraded legacy forms (4→3→2).
      - When use_gradient=False, NEVER pull from control palette; trust mapping only.

    BAR/LINE:
      - Prefer mapping; if use_gradient=True and key is a control label, use control palette.
    """
    cm = config['color_mapping']
    legend_case = config['legend_handles_case'].lower()
    use_gradient = cm.get('use_gradient', True)
    ctrl_pal = config['palettes']['control']

    def is_control_key(k):
        if isinstance(k, tuple):
            return k and (k[-1] in ('negative', 'positive'))
        return k in ('negative', 'positive')

    # 0) Exact hit always wins
    if color_key in color_mapping:
        return color_mapping[color_key]

    # ---------------- MIC ----------------
    if legend_case == 'mic':
        # If gradient mode and the requested key is a control → SHORT-CIRCUIT
        if use_gradient and is_control_key(color_key):
            # honor fixed control palette in gradient mode
            label = color_key[-1] if isinstance(color_key, tuple) else color_key
            return ctrl_pal.get(label, '#808080')

        # Flexible matching across key shapes
        cond_rep = inducer_2 = conc = control = None
        if isinstance(color_key, tuple):
            if len(color_key) == 4:
                cond_rep, inducer_2, conc, control = color_key
            elif len(color_key) == 3:
                inducer_2, conc, control = color_key
            elif len(color_key) == 2:
                inducer_2, conc = color_key
                control = 'experimental'

        # Try 4-tuple (new MIC non-gradient mapping)
        if cond_rep is not None:
            k4 = (cond_rep, inducer_2, conc, control)
            if k4 in color_mapping:
                return color_mapping[k4]

        # Try 3-tuple (legacy MIC gradient mapping)
        if (inducer_2 is not None) and (conc is not None) and (control is not None):
            k3 = (inducer_2, conc, control)
            if k3 in color_mapping:
                return color_mapping[k3]

        # Try experimental 2-tuple (rare legacy fallback)
        if (inducer_2 is not None) and (conc is not None):
            k2 = (inducer_2, conc, 'experimental')
            if k2 in color_mapping:
                return color_mapping[k2]

        # If we’re here:
        # - Gradient=True: only controls may fall back to palette (handled above).
        # - Gradient=False: do not force controls; mapping or a neutral fallback.
        return '#808080'

    # -------------- BAR / LINE --------------
    # If we reach here, prefer mapping (already checked). Handle controls only in gradient mode.
    if use_gradient and is_control_key(color_key):
        label = color_key[-1] if isinstance(color_key, tuple) else color_key
        return ctrl_pal.get(label, '#808080')

    # As a last resort
    return color_mapping.get(color_key, '#808080')

def _isnum(x):
    try:
        float(x)
        return True
    except Exception:
        return False


def _format_label_barline(conc, config):
    cm = config['color_mapping']
    gradient_by = cm.get('gradient_by', 'inducer_1')
    units = gradient_units_from_config(config, gradient_by)
    series_name = experimental_series_name(config, gradient_by)
    conc_str = f"{conc}{units}" if units else f"{conc}"
    return f"{conc_str} {series_name}".strip()


def _format_label_mic(key, config):
    """key can be (inducer_2, conc, control) or (cond_rep, inducer_2, conc, control)"""
    units = (config.get('inducer_2_units') or '').strip()
    if not isinstance(key, tuple):
        return str(key)

    if len(key) == 3:
        inducer_2, conc, control = key
        cond_rep = None
    elif len(key) == 4:
        cond_rep, inducer_2, conc, control = key
    else:
        return str(key)

    light_str = str(inducer_2).replace('_', ' ').title() if isinstance(inducer_2, str) else inducer_2
    conc_str = f"{conc}{units}".strip()

    if control == 'experimental':
        return f"{cond_rep} | {light_str} {conc_str}" if cond_rep is not None else f"{light_str} {conc_str}"
    else:
        base = "Negative Control" if control == "negative" else ("Positive Control" if control == "positive" else str(control))
        core = f"{cond_rep} | {base}" if cond_rep is not None else base
        # include context (inducer/conc) only if you want per-row control entries shown distinctly:
        # return f"{core} — {light_str} {conc_str}"
        return core
    
    
# ==============================
# Mapping builders
# ==============================

# def build_color_mapping(grouped: pd.DataFrame, config: dict) -> tuple[dict, list]:
#     """
#     Returns (color_mapping, unique_values_sorted).
#     color_mapping: dict from concentration -> hex color.
#     Respects config['color_mapping'] for gradient/flat modes and gradient_num logic.
#     """
#     cm = config['color_mapping']
#     gradient_by = cm['gradient_by']               # 'inducer_1' or 'inducer_2' # TODO: BROKEN, add conditional for case if ['use_gradient'] = False
#     conc_col = f"{gradient_by}_concentration"

#     unique_values = (
#         grouped.loc[grouped['control'] == 'experimental', conc_col]
#         .dropna()
#         .unique()
#         .tolist()
#     )
#     try:
#         unique_values = sorted(unique_values, key=float)
#     except Exception:
#         unique_values = sorted(unique_values)

#     if cm['use_gradient']:
#         palette_name = cm['gradient_palette']
#         palette_list = config['palettes']['experimental'].get(palette_name, [])
#         if len(palette_list) < 2:
#             raise ValueError(
#                 f"Experimental palette '{palette_name}' must define at least two colors (light & dark)."
#             )
#         start_hex, end_hex = palette_list[0], palette_list[-1]

#         #requested = int(cm.get('gradient_num', len(unique_values)))
#         requested = grouped[conc_col].unique().size

#         # strict 1:1 mapping to avoid overlaps
#         if requested != len(unique_values):
#             raise ValueError(
#                 f"Requested gradient_num={requested} but found {len(unique_values)} unique '{conc_col}' values. "
#                 f"Make them match to avoid ambiguous color mapping."
#             )
#         steps = linear_gradient(start_hex, end_hex, requested)
#         color_mapping = dict(zip(unique_values, steps))
#     else:
#         flat = cm['flat_color']
#         color_mapping = {val: flat for val in unique_values}

#     return color_mapping, unique_values

# def build_color_mapping(grouped: pd.DataFrame, config: dict) -> tuple[dict, list]:
#     """
#     Returns (color_mapping, unique_values_sorted).

#     For 'bar' or 'line' legend cases:
#         color_mapping: {concentration -> hex color}
#     For 'MIC' legend case:
#         color_mapping: {(inducer_2, inducer_2_concentration) -> hex color}
#     """
#     cm = config['color_mapping']
#     legend_case = config['legend_handles_case'].lower()
    
#     # ------------------------------------------------------------------------------------------
#     # CASE 1: Standard gradient (bar or line)
#     # ------------------------------------------------------------------------------------------
#     if legend_case in ('bar', 'line'):
#         gradient_by = cm['gradient_by']  # 'inducer_1' or 'inducer_2'
#         conc_col = f"{gradient_by}_concentration"

#         unique_values = (
#             grouped.loc[grouped['control'] == 'experimental', conc_col]
#             .dropna()
#             .unique()
#             .tolist()
#         )
#         try:
#             unique_values = sorted(unique_values, key=float)
#         except Exception:
#             unique_values = sorted(unique_values)

#         if cm['use_gradient']:
#             palette_name = cm['gradient_palette']
#             palette_list = config['palettes']['experimental'].get(palette_name, [])
#             if len(palette_list) < 2:
#                 raise ValueError(
#                     f"Experimental palette '{palette_name}' must define at least two colors (light & dark)."
#                 )
#             start_hex, end_hex = palette_list[0], palette_list[-1]
#             requested = len(unique_values)
#             steps = linear_gradient(start_hex, end_hex, requested)
#             color_mapping = dict(zip(unique_values, steps))
#         else:
#             flat = cm['flat_color']
#             color_mapping = {val: flat for val in unique_values}

#         return color_mapping, unique_values

#     # ------------------------------------------------------------------------------------------
#     # CASE 2: MIC plots — color by (inducer_2, inducer_2_concentration)
#     # ------------------------------------------------------------------------------------------
#     elif legend_case in ('mic'):
#         color_mapping = {}
#         unique_values = []

#         # --- ① Controls first ---
#         present = set(grouped['control'].unique())
#         ctrl_pal = config['palettes']['control']
#         if 'negative' in present:
#             color_mapping[('any', 'any', 'negative')] = ctrl_pal['negative']
#         if 'positive' in present:
#             color_mapping[('any', 'any', 'positive')] = ctrl_pal['positive']

#         # --- ② Experimental combinations ---
#         unique_rows = (
#             grouped[['inducer_2', 'inducer_2_concentration', 'control']]
#             .dropna()
#             .drop_duplicates()
#         )
        

#         for _, row in unique_rows.iterrows():
#             inducer_2, conc, control = row['inducer_2'], row['inducer_2_concentration'], row['control']

#             # Skip controls (already handled)
#             if control != 'experimental':
#                 continue
            
#             palette_used = config['color_mapping']['gradient_palette']
#             palette_list = config['palettes']['experimental'].get(palette_used, [])
#             if not palette_list:
#                 raise ValueError(f"No experimental palette found for inducer_2='{inducer_2}'.")

#             # Determine concentration order for this inducer
#             try:
#                 all_concs = (
#                     grouped.loc[grouped['inducer_2'] == inducer_2, 'inducer_2_concentration']
#                     .dropna()
#                     .unique()
#                 )
#                 all_concs = sorted(all_concs, key=float)
#             except Exception:
#                 all_concs = sorted(all_concs)

#             # Pick appropriate color from light→dark gradient
#             if len(all_concs) > 1:
#                 idx = all_concs.index(conc)
#                 color = linear_gradient(palette_list[0], palette_list[-1], len(all_concs))[idx]
#             else:
#                 color = palette_list[-1]

#             color_mapping[(inducer_2, conc, 'experimental')] = color
#             unique_values.append((inducer_2, conc, 'experimental'))
        

#         return color_mapping, unique_values

#     # ------------------------------------------------------------------------------------------
#     else:
#         raise ValueError(f"Unrecognized legend_handle_case: {legend_case}")



def build_color_mapping(grouped: pd.DataFrame, config: dict) -> tuple[dict, list]:
    """
    Unified color assignment for all legend cases.
    Returns (color_mapping, unique_values_sorted).

    • If cm['use_gradient'] = True:
        - controls use fixed colors from config['palettes']['control']
        - experimentals use gradient from config['palettes']['experimental']
    • If cm['use_gradient'] = False:
        - all conditions (controls + experimentals) use Matplotlib color cycle
    """

    cm = config['color_mapping']
    legend_case = config['legend_handles_case'].lower()
    color_mapping = {}
    unique_values = []

    # -------------------------------------------------------------------------
    # STEP 0: Extract palettes & parameters
    # -------------------------------------------------------------------------
    ctrl_pal = config['palettes']['control']
    exp_palettes = config['palettes']['experimental']
    use_gradient = cm.get('use_gradient', True)
    gradient_palette_name = cm.get('gradient_palette', None)

    # -------------------------------------------------------------------------
    # CASE 1: 'bar' or 'line' legend — gradient by inducer_1 or inducer_2
    # -------------------------------------------------------------------------
    if legend_case in ('bar', 'line'):
        gradient_by = cm['gradient_by']  # 'inducer_1' or 'inducer_2'
        conc_col = f"{gradient_by}_concentration"

        # Identify all relevant conditions
        unique_conditions = grouped[[conc_col, 'control']].dropna().drop_duplicates()

        if use_gradient:
            # --- Controls first (fixed colors)
            present_controls = set(grouped['control'].dropna().unique())
            if 'negative' in present_controls:
                color_mapping['negative'] = ctrl_pal['negative']
            if 'positive' in present_controls:
                color_mapping['positive'] = ctrl_pal['positive']

            # --- Experimental gradient
            exp_subset = grouped[grouped['control'] == 'experimental']
            unique_values = (
                exp_subset[conc_col].dropna().unique().tolist()
            )
            try:
                unique_values = sorted(unique_values, key=float)
            except Exception:
                unique_values = sorted(unique_values)

            palette_name = gradient_palette_name
            palette_list = exp_palettes.get(palette_name, [])
            if len(palette_list) < 2:
                raise ValueError(
                    f"Experimental palette '{palette_name}' must define at least two colors (light & dark)."
                )

            start_hex, end_hex = palette_list[0], palette_list[-1]
            steps = linear_gradient(start_hex, end_hex, len(unique_values))
            for val, color in zip(unique_values, steps):
                color_mapping[val] = color

        else:
            # --- No gradient: use Matplotlib color cycle for all (controls + exp)
            cycle = plt.rcParams['axes.prop_cycle'].by_key()['color']
            all_labels = unique_conditions[conc_col].astype(str) + "_" + unique_conditions['control']
            all_labels = all_labels.tolist()

            for i, (_, row) in enumerate(unique_conditions.iterrows()):
                conc = row[conc_col]
                control = row['control']
                key = conc if control == 'experimental' else control
                color_mapping[key] = cycle[i % len(cycle)]

            # Sorting just experimentals for downstream use
            exp_subset = grouped[grouped['control'] == 'experimental']
            unique_values = sorted(exp_subset[conc_col].dropna().unique(), key=lambda x: float(x) if str(x).replace('.', '', 1).isdigit() else str(x))

        return color_mapping, unique_values

    # -------------------------------------------------------------------------
    # CASE 2: 'mic' legend — color by (inducer_2, inducer_2_concentration)
    # -------------------------------------------------------------------------
    elif legend_case == 'mic':
        exp_rows = (
            grouped[['condition_reporter', 'inducer_2', 'inducer_2_concentration', 'control']]
            .dropna()
            .drop_duplicates()
        )

        # -------------------------------------------------------------
        # GRADIENT MODE: fixed controls + gradient experimentals
        # -------------------------------------------------------------
        if use_gradient:
            present_controls = set(grouped['control'].dropna().unique())
            if 'negative' in present_controls:
                color_mapping[('any', 'any', 'negative')] = ctrl_pal['negative']
            if 'positive' in present_controls:
                color_mapping[('any', 'any', 'positive')] = ctrl_pal['positive']

            for _, row in exp_rows.iterrows():
                condition_reporter, inducer_2, conc, control = row
                if control != 'experimental':
                    continue

                palette_list = exp_palettes.get(gradient_palette_name, [])
                if not palette_list:
                    raise ValueError(
                        f"No experimental palette found for inducer_2='{inducer_2}'."
                    )

                # Determine gradient step
                try:
                    all_concs = (
                        grouped.loc[grouped['inducer_2'] == inducer_2, 'inducer_2_concentration']
                        .dropna().unique()
                    )
                    all_concs = sorted(all_concs, key=float)
                except Exception:
                    all_concs = sorted(all_concs)

                if len(all_concs) > 1:
                    idx = all_concs.index(conc)
                    color = linear_gradient(palette_list[0], palette_list[-1], len(all_concs))[idx]
                else:
                    color = palette_list[-1]

                key = (inducer_2, conc, control)
                color_mapping[key] = color
                unique_values.append(key)

        # -------------------------------------------------------------
        # NON-GRADIENT MODE: every unique condition gets its own cycle color
        # -------------------------------------------------------------
        else:
            cycle = plt.rcParams['axes.prop_cycle'].by_key()['color']

            # Build a list of all unique condition rows (includes all controls)
            unique_rows = (
                grouped[['condition_reporter', 'inducer_2', 'inducer_2_concentration', 'control']]
                .dropna()
                .drop_duplicates()
            )

            # Assign one color per row, not per grouped control tuple
            for i, (_, row) in enumerate(unique_rows.iterrows()):
                condition_reporter = row['condition_reporter']
                inducer_2 = row['inducer_2']
                conc = row['inducer_2_concentration']
                control = row['control']

                key = (condition_reporter, inducer_2, conc, control)
                color_mapping[key] = cycle[i % len(cycle)]
                unique_values.append(key)

        return color_mapping, unique_values

    # -------------------------------------------------------------------------
    else:
        raise ValueError(f"Unrecognized legend_handles_case: {legend_case}")


# def build_bar_style_dict(grouped: pd.DataFrame, config: dict, color_mapping: dict) -> dict:
#     """
#     Returns {unique_label: {'color': hex}} mapping for every row, including control colors.
#     """
#     out = {}
#     gradient_by = config['color_mapping']['gradient_by']
#     for _, row in grouped.iterrows():
#         unique_label = row['unique_label']
#         control_type = row['control']

#         if control_type == 'negative':
#             out[unique_label] = {'color': config['palettes']['control']['negative']}
#         elif control_type == 'positive':
#             out[unique_label] = {'color': config['palettes']['control']['positive']}
#         elif control_type == 'experimental':
#             gradient_val = row[f"{gradient_by}_concentration"]
#             out[unique_label] = {'color': color_mapping.get(gradient_val, '#ff00ff')}
#     return out

def build_bar_style_dict(color_mapping: dict, config: dict) -> dict:
    """
    Build style dict without overriding resolved colors.
    In gradient mode only, controls can use the fixed control palette IF the mapping lacks a color.
    Otherwise, always trust color_mapping.
    """
    use_gradient = config['color_mapping'].get('use_gradient', True)
    ctrl_pal = config['palettes']['control']

    def is_control_key(k):
        if isinstance(k, tuple):
            return k and (k[-1] in ('negative', 'positive'))
        return k in ('negative', 'positive')

    style = {}
    for key, mapped_color in color_mapping.items():
        color = mapped_color

        if use_gradient and is_control_key(key):
            # Only in gradient mode can we consider palette;
            # but if mapping already has a color, KEEP IT.
            label = key[-1] if isinstance(key, tuple) else key
            if mapped_color is None or mapped_color == '':
                color = ctrl_pal.get(label, '#808080')

        style[key] = {'color': color}
    return style


# def bar_palette_from_styles(bar_style_dict: dict) -> dict:
#     """Flatten {'A': {'color': '#...'}} -> {'A': '#...'} for seaborn palette=..."""
#     return {k: v['color'] for k, v in bar_style_dict.items()}

def bar_palette_from_styles(bar_style_dict: dict, grouped: pd.DataFrame, config: dict) -> dict:
    """
    Build a Seaborn-compatible palette {unique_label -> hex_color}.
    The key used for color lookup depends on config['color_mapping']['gradient_by'].
    """
    cm = config['color_mapping']
    gradient_by = cm.get('gradient_by', 'inducer_1')  # 'inducer_1' or 'inducer_2'

    palette = {}

    for _, row in grouped.iterrows():
        label = row['unique_label']
        control = row['control']

        # Decide which inducer column to use for color differentiation
        if gradient_by == 'inducer_1':
            inducer = row.get('inducer_1')
            conc = row.get('inducer_1_concentration')
        else:
            inducer = row.get('inducer_2')
            conc = row.get('inducer_2_concentration')

        # Construct the tuple key in the same structure used by color_mapping / bar_style_dict
        # MIC-like or line/bar-like keys all end with the control type
        color_key = (inducer, conc, control)

        # Use resolve_color to safely fetch the right color from your mapping logic
        try:
            color = resolve_color(bar_style_dict, config, color_key)
        except Exception:
            # Fallback: direct lookup or neutral grey
            color = bar_style_dict.get(color_key, {}).get('color', '#808080')

        palette[label] = color

    return palette


# def build_legend_handles(grouped: pd.DataFrame, config: dict, color_mapping: dict) -> list:
#     """
#     Builds stable legend handles:
#       - Negative Control
#       - Positive Control
#       - Experimental entries sorted by concentration
#     """
#     items = OrderedDict()
#     legend_case = config['legend_handles_case'].lower()
    
    
#     # CASE 1: Bar or Line Graph
#     if legend_case in ('bar', 'line'):
        
#         # Controls first, if present
#         present = set(grouped['control'].unique())
#         ctrl_pal = config['palettes']['control']
#         if 'negative' in present:
#             items['Negative Control'] = ctrl_pal['negative']
#         if 'positive' in present:
#             items['Positive Control'] = ctrl_pal['positive']
    
#         # Experimental entries
#         gradient_by = config['color_mapping']['gradient_by']
#         units = gradient_units_from_config(config, gradient_by)
#         series_name = experimental_series_name(config, gradient_by)
#         conc_col = f"{gradient_by}_concentration"
    
#         exp_concs = (
#             grouped.loc[grouped['control'] == 'experimental', conc_col]
#             .dropna()
#             .unique()
#         )
#         try:
#             exp_concs = sorted(exp_concs, key=float)
#         except Exception:
#             exp_concs = sorted(exp_concs)
    
#         for conc in exp_concs:
#             if conc is None or (isinstance(conc, float) and math.isnan(conc)):
#                 continue
#             conc_str = f"{conc}{units}" if units else f"{conc}"
#             label = f"{conc_str} {series_name}".strip()
#             color_key = (gradient_by, conc, 'experimental')
#             color = resolve_color(color_mapping, config, color_key)

#             if label not in items:
#                 items[label] = color
    
    
#     # CASE 2: MIC Graph
#     # elif legend_case in ('mic'):
    
#     #     ctrl_pal = config['palettes']['control']
#     #     present = set(grouped['control'].unique())

#     #     # Controls first
#     #     if 'negative' in present:
#     #         items['Negative Control'] = ctrl_pal['negative']
#     #     if 'positive' in present:
#     #         items['Positive Control'] = ctrl_pal['positive']

#     #     # Experimental series
#     #     grouping_cols = ['condition_reporter', 'inducer_2', 'inducer_2_concentration', 'control']
#     #     exp_groups = (
#     #         grouped.loc[grouped['control'] == 'experimental', grouping_cols]
#     #         .drop_duplicates()
#     #     )

#     #     for _, row in exp_groups.iterrows():
#     #         rep = row['condition_reporter']
#     #         light = row['inducer_2']
#     #         light_str = str(light).replace('_', ' ').title() if isinstance(light, str) else light
#     #         conc = row['inducer_2_concentration']
#     #         conc_str = f"{conc}{config.get('inducer_2_units', '')}".strip()

#     #         label = f"{rep} - {light_str} {conc_str}".strip()
#     #         color_key = (light, conc)
#     #         color = resolve_color(color_mapping, config, color_key)

#     #         if label not in items:
#     #             items[label] = color
    
#     elif legend_case in ('mic'):
#         ctrl_pal = config['palettes']['control']
#         units = (config.get('inducer_2_units') or '').strip()
    
#         # Include control column in grouping
#         grouping_cols = ['condition_reporter', 'inducer_2', 'inducer_2_concentration', 'control']
#         all_groups = grouped[grouping_cols].drop_duplicates()
    
#         for _, row in all_groups.iterrows():
#             rep = row['condition_reporter']
#             light = row['inducer_2']
#             light_str = str(light).replace('_', ' ').title() if isinstance(light, str) else light
#             conc = row['inducer_2_concentration']
#             conc_str = f"{conc}{units}".strip()
#             control = row['control']
    
#             # Build readable label
#             label = f"{rep} - {light_str} {conc_str}".strip()
    
#             # Select color based on control type
#             if control == 'negative':
#                 color = ctrl_pal['negative']
#                 label = f"{label} (Negative Control)"
#             elif control == 'positive':
#                 color = ctrl_pal['positive']
#                 label = f"{label} (Positive Control)"
#             else:
#                 color_key = (light, conc, 'experimental')
#                 color = resolve_color(color_mapping, config, color_key)
    
#             # Store in OrderedDict if unique
#             if label not in items:
#                 items[label] = color
    
    
#     handles = [mpatches.Patch(color=c, label=lbl) for lbl, c in items.items()]

#     return handles

def build_legend_handles(ax, grouped: pd.DataFrame, config: dict, color_mapping: dict, plot_kind: str = "line"):
    """
    Build legend strictly by reusing the same color keys as color_mapping expects,
    then resolving color via resolve_color(color_mapping, config, key).

    plot_kind: "line" -> Line2D handles, "bar" -> Patch handles
    """
    legend_case = config['legend_handles_case'].lower()
    cm = config['color_mapping']
    use_gradient = cm.get('use_gradient', True)

    items = OrderedDict()

    # ---------------- BAR / LINE ----------------
    if legend_case in ('bar', 'line'):
        gradient_by = cm['gradient_by']
        conc_col = f"{gradient_by}_concentration"

        present = set(grouped['control'].dropna().unique())

        # Controls first (but color always via resolve_color)
        for ctl in ('negative', 'positive'):
            if ctl in present:
                label = "Negative Control" if ctl == 'negative' else "Positive Control"
                color = resolve_color(color_mapping, config, ctl)
                items[label] = color

        # Experimentals sorted
        exp_concs = grouped.loc[grouped['control'] == 'experimental', conc_col].dropna().unique().tolist()
        try:
            exp_concs = sorted(exp_concs, key=float)
        except Exception:
            exp_concs = sorted(exp_concs)

        for conc in exp_concs:
            if conc is None or (isinstance(conc, float) and math.isnan(conc)):
                continue
            label = _format_label_barline(conc, config)
            # For bar/line we resolve by the concentration (your mapping uses conc keys when exp)
            color = resolve_color(color_mapping, config, conc)
            if label not in items:
                items[label] = color

    # ---------------- MIC ----------------
    elif legend_case in ('mic'):
        # Build keys exactly as color_mapping expects
        if use_gradient:
            # include condition_reporter so labels match non-gradient richness
            uniq = (
                grouped[['condition_reporter', 'inducer_2', 'inducer_2_concentration', 'control']]
                .dropna()
                .drop_duplicates()
            )
        
            # ---- Controls first ----
            for ctl in ('negative', 'positive'):
                rows = uniq.loc[uniq['control'] == ctl]
                for _, r in rows.iterrows():
                    key = (r['condition_reporter'], r['inducer_2'], r['inducer_2_concentration'], ctl)
                    label = _format_label_mic(key, config)  # full descriptive label
                    color = resolve_color(color_mapping, config, key)
                    if label not in items:
                        items[label] = color
        
            # ---- Experimental entries ----
            exps = uniq.loc[uniq['control'] == 'experimental']
            def conc_key(v):
                try:
                    return float(v)
                except Exception:
                    return str(v)
            exps = exps.sort_values(
                by=['condition_reporter', 'inducer_2', 'inducer_2_concentration'],
                key=lambda s: s.map(conc_key) if s.name == 'inducer_2_concentration' else s
            )
            for _, r in exps.iterrows():
                key = (r['condition_reporter'], r['inducer_2'], r['inducer_2_concentration'], 'experimental')
                label = _format_label_mic(key, config)  # full descriptive label
                color = resolve_color(color_mapping, config, key)
                if label not in items:
                    items[label] = color

        else:
            # mapping keys: (condition_reporter, inducer_2, conc, control)
            uniq = (
                grouped[['condition_reporter', 'inducer_2', 'inducer_2_concentration', 'control']]
                .dropna()
                .drop_duplicates()
            )
            # sort: controls first per reporter, then exp by inducer/conc
            # controls
            for ctl in ('negative', 'positive'):
                rows = uniq.loc[uniq['control'] == ctl]
                for _, r in rows.iterrows():
                    key = (r['condition_reporter'], r['inducer_2'], r['inducer_2_concentration'], ctl)
                    label = _format_label_mic(key, config)
                    color = resolve_color(color_mapping, config, key)
                    if label not in items:
                        items[label] = color
            # experimental
            exps = uniq.loc[uniq['control'] == 'experimental']
            def conc_key(v):
                return float(v) if _isnum(v) else str(v)
            exps = exps.sort_values(
                by=['condition_reporter', 'inducer_2', 'inducer_2_concentration'],
                key=lambda s: s.map(conc_key) if s.name == 'inducer_2_concentration' else s
            )
            for _, r in exps.iterrows():
                key = (r['condition_reporter'], r['inducer_2'], r['inducer_2_concentration'], 'experimental')
                label = _format_label_mic(key, config)
                color = resolve_color(color_mapping, config, key)
                if label not in items:
                    items[label] = color

    # ---------------- render legend ----------------
    handles = []
    labels = []
    for lbl, col in items.items():
        if plot_kind == "bar":
            h = Patch(facecolor=col, edgecolor='black', linewidth=0.5, label=lbl)
        else:
            line_style = config.get('line_plot', {}).get('style', '-')
            marker = config.get('line_plot', {}).get('marker', 'o')
            h = Line2D([0], [0], color=col, linestyle=line_style, marker=marker, label=lbl)
        handles.append(h)
        labels.append(lbl)

    if handles:
        ax.legend(handles=handles, labels=labels, title=config.get('legend_title', None))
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