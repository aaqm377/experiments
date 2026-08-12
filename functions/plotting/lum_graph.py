#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Luminescence plotting for standard and mixed workflows.

This module consumes either the standard transform output or the time-series
side of the mixed transform output and renders:
  - configured-scale line plots across the full time course
  - configured-scale condition-specific line plots
  - initial- and peak-normalized line plots, including per-replicate traces
  - reference-normalized readouts supplied by data_transform.py
  - configured-scale OD600 bar plots from mixed snapshot data
  - configured-scale bar plots at selected timepoints
"""

from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
from contextlib import nullcontext
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.backends.backend_pdf import PdfPages

from .plotting_functions import (
    build_color_mapping,
    build_bar_style_dict,
    build_legend_handles,
    bar_palette_from_styles,
    add_bar_data_labels,
    resolve_control_subsets,
    save_figure_pdf_and_svg,
    sort_controls_first,
)
from .light_overlay import apply_light_overlay


def _slice_subset_to_range(subset: pd.DataFrame, line_graph_range) -> pd.DataFrame:
    if subset.empty:
        return subset

    if line_graph_range == -1:
        pos = len(subset) - 1
    else:
        mask = subset["time"] == line_graph_range
        if not mask.any():
            pos = subset["time"].sub(line_graph_range).abs().to_numpy().argmin()
        else:
            pos = mask.to_numpy().nonzero()[0][0]

    return subset.iloc[: pos + 1].copy()


def _infer_wavelength_list(
    grouped: pd.DataFrame,
    wavelength_bundle: dict | list | tuple | None,
) -> list[str]:
    if isinstance(wavelength_bundle, dict):
        time_wavelengths = wavelength_bundle.get("time")
        if time_wavelengths:
            return list(time_wavelengths)

    if isinstance(wavelength_bundle, (list, tuple)):
        return list(wavelength_bundle)

    candidates = []
    for col in grouped.columns:
        if not col.startswith("mean_"):
            continue
        if "fold/ref" in col or col.endswith("_norm0"):
            continue
        raw_name = col[len("mean_"):]
        if raw_name and raw_name not in {"wl1", "wl2", "norm"}:
            candidates.append(raw_name)

    if not candidates:
        raise ValueError("Could not infer a wavelength from the transform output.")

    return candidates[:1]


def _as_list(value) -> list:
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return list(value)
    return [value]


def _normalize_lum_inputs(
    grouped_input,
    final_combined_input,
    wavelength_input,
    norm_string_input,
) -> tuple[dict, dict, dict, dict]:
    """Normalize standard and mixed transform outputs to one bundle shape."""
    if isinstance(grouped_input, pd.DataFrame):
        if not isinstance(final_combined_input, pd.DataFrame):
            raise TypeError(
                "Standard grouped and final inputs must both be pandas DataFrames."
            )
        return (
            {"time": grouped_input},
            {"time": final_combined_input},
            {"time": _as_list(wavelength_input)},
            {"time": _as_list(norm_string_input)},
        )

    if isinstance(grouped_input, dict):
        if not isinstance(final_combined_input, dict):
            raise TypeError("Mixed grouped and final inputs must both be dictionaries.")
        if "time" not in grouped_input or "time" not in final_combined_input:
            raise ValueError("Mixed transform inputs must contain a 'time' entry.")
        return grouped_input, final_combined_input, wavelength_input, norm_string_input

    raise TypeError(
        "plot_lum_graph expects either standard DataFrames or mixed source dictionaries."
    )


def _infer_reference_normalized_readouts(
    grouped: pd.DataFrame,
    norm_string_bundle,
    source_kind: str,
) -> list[str]:
    """Return readouts such as RFP/OD600 produced by data_transform.py."""
    if isinstance(norm_string_bundle, dict):
        readouts = _as_list(norm_string_bundle.get(source_kind))
    else:
        readouts = _as_list(norm_string_bundle)

    if not readouts:
        readouts = []
        for col in grouped.columns:
            if not col.startswith("mean_"):
                continue
            if "/" not in col or "fold/ref" in col or col.endswith("_norm0"):
                continue
            readouts.append(col[len("mean_"):])

    readouts = list(dict.fromkeys(readouts))
    missing = [readout for readout in readouts if f"mean_{readout}" not in grouped.columns]
    if missing:
        raise ValueError(
            "Reference-normalized readouts are missing from transformed data: "
            f"{missing}."
        )
    return readouts


def _infer_snap_wavelength_list(grouped: pd.DataFrame, wavelength_bundle: dict | None) -> list[str]:
    """Return snapshot readouts available for OD/reference bar plots."""
    if isinstance(wavelength_bundle, dict):
        snap_wavelengths = wavelength_bundle.get("snap")
        if snap_wavelengths:
            return list(snap_wavelengths)

    candidates = []
    for col in grouped.columns:
        if not col.startswith("mean_"):
            continue
        if "fold/ref" in col or col.endswith("_norm0"):
            continue
        raw_name = col[len("mean_"):]
        if raw_name:
            candidates.append(raw_name)
    return candidates


def _resolve_snapshot_times(grouped: pd.DataFrame, config: dict) -> list[float]:
    snapshot_times = config.get("snapshot_time")
    if snapshot_times is None:
        snapshot_times = [grouped["time"].min(), grouped["time"].max()]
    elif not isinstance(snapshot_times, (list, tuple)):
        snapshot_times = [snapshot_times]

    resolved = []
    for snapshot_time in snapshot_times:
        if snapshot_time == -1:
            resolved.append(float(grouped["time"].max()))
        elif snapshot_time == 0:
            resolved.append(float(grouped["time"].min()))
        else:
            resolved.append(float(snapshot_time))
    # Preserve order but remove duplicates.
    seen = set()
    out = []
    for value in resolved:
        if value not in seen:
            seen.add(value)
            out.append(value)
    return out


def _subset_at_time(df: pd.DataFrame, snapshot_time: float) -> pd.DataFrame:
    return df[df["time"].sub(snapshot_time).abs() < 1e-6].copy()


def _normalization_denominator(series_df: pd.DataFrame, value_col: str, method: str):
    """Return the initial or peak denominator for one replicate series."""
    values = pd.to_numeric(series_df[value_col], errors="coerce")
    if method == "peak":
        return values.max()

    ordered = series_df.assign(__normalization_value=values).sort_values("time")
    time_zero = ordered["time"].sub(0).abs() < 1e-6
    if time_zero.any():
        return ordered.loc[time_zero, "__normalization_value"].mean()
    return ordered["__normalization_value"].iloc[0]


def _add_temporal_normalization_variants(
    grouped: pd.DataFrame,
    final_combined_df: pd.DataFrame,
    readouts: list[str],
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, dict[str, str]]]:
    """Add initial- and peak-normalized replicate values and grouped statistics."""
    grouped = grouped.copy()
    final_combined_df = final_combined_df.copy()

    required_columns = {"time", "unique_label"}
    missing = required_columns - set(final_combined_df.columns)
    if missing:
        raise ValueError(
            "Temporal normalization requires final-data columns: "
            f"{sorted(missing)}."
        )

    series_columns = ["unique_label"]
    if "replicate" in final_combined_df.columns:
        series_columns.append("replicate")

    group_keys = ["unique_label", "time"]
    grouped_index = pd.MultiIndex.from_frame(grouped[group_keys])
    variants: dict[str, dict[str, str]] = {}

    for readout in readouts:
        if readout not in final_combined_df.columns:
            raise ValueError(
                f"Expected raw readout column '{readout}' for temporal normalization."
            )

        variants[readout] = {}
        for method in ("initial", "peak"):
            normalized_col = f"{readout}_norm_{method}"
            final_combined_df[normalized_col] = float("nan")

            for _, series_df in final_combined_df.groupby(
                series_columns,
                dropna=False,
                sort=False,
            ):
                denominator = _normalization_denominator(series_df, readout, method)
                if pd.isna(denominator) or denominator == 0:
                    continue
                final_combined_df.loc[series_df.index, normalized_col] = (
                    pd.to_numeric(series_df[readout], errors="coerce") / denominator
                )

            stats = (
                final_combined_df.groupby(group_keys, dropna=False)[normalized_col]
                .agg(["mean", "std"])
            )
            grouped[f"mean_{normalized_col}"] = stats["mean"].reindex(grouped_index).to_numpy()
            grouped[f"std_{normalized_col}"] = stats["std"].reindex(grouped_index).to_numpy()
            variants[readout][method] = normalized_col

    return grouped, final_combined_df, variants


def _axis_variants(config: dict, section: str) -> tuple[tuple[str, str], ...]:
    """Return only the explicitly configured Y-axis scale for one plot family."""
    section_config = config.get(section, {})
    configured = (
        section_config.get("yaxis", "linear")
        if isinstance(section_config, dict)
        else "linear"
    )
    axis = str(configured).strip().casefold()
    if axis not in {"linear", "log"}:
        raise ValueError(
            f"{section}.yaxis must be either 'linear' or 'log'; got {configured!r}."
        )
    return ((axis, "Linear Y" if axis == "linear" else "Log Y"),)


def _variant_title(base_title: str, axis_label: str, normalization: str | None = None) -> str:
    if normalization:
        return f"{normalization.title()} Normalized {base_title} - {axis_label}"
    return f"{base_title} - {axis_label}"


def _plot_slug(title: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", title).strip("_").lower()
    return slug or "plot"


def _register_plot(
    config: dict,
    svg_stem: str,
    page_index: int,
    title: str,
) -> bool:
    """Record one stable page identity and decide whether it should be rendered."""
    key = f"{page_index:02d}_{_plot_slug(title)}"
    registry = config.setdefault("_plot_registry", [])
    registry.append(
        {
            "key": key,
            "page": page_index,
            "title": title,
            "svg_filename": f"{key}.svg",
            "svg_relative_path": f"svg/{svg_stem}/{key}.svg",
        }
    )
    target = config.get("_target_plot_key")
    should_render = target is None or target == key
    if should_render:
        config.setdefault("_rendered_plot_keys", set()).add(key)
    return should_render


def _save_registered_figure(
    pdf,
    results_folder: str,
    svg_stem: str,
    page_index: int,
    config: dict,
) -> None:
    save_figure_pdf_and_svg(
        pdf,
        results_folder,
        svg_stem,
        page_index,
        export_pdf=bool(config.get("_export_pdf", True)),
        export_svg=bool(config.get("_export_svg", False)),
        write_plot_index=False,
    )


def _write_plot_index(
    results_folder: str,
    output_stem: str,
    registry: list[dict],
) -> Path:
    """Persist the PDF-page-to-SVG identity map used by the results hub."""
    index_folder = Path(results_folder) / "svg" / output_stem
    index_folder.mkdir(parents=True, exist_ok=True)
    index_path = index_folder / "plot_index.json"
    payload = {
        "version": 1,
        "output_stem": output_stem,
        "pdf_relative_path": f"{output_stem}.pdf",
        "producer": {
            "stage": "plotting",
            "module": "lum_graph",
        },
        "plots": registry,
    }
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
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, index_path)
    finally:
        temporary.unlink(missing_ok=True)
    return index_path.resolve()


def _add_half_value_line(ax) -> None:
    """Mark the half-value threshold on normalized plots."""
    ax.axhline(y=0.5, color="red", linestyle="--", linewidth=1.5, zorder=0)


def _set_ylim_for_scale(ax, ylim, yscale: str) -> None:
    """Apply configured limits while allowing a positive automatic log lower bound."""
    if ylim is None or ylim == "auto":
        return
    if (
        yscale == "log"
        and isinstance(ylim, (list, tuple))
        and len(ylim) >= 2
        and ylim[0] is not None
        and ylim[0] <= 0
    ):
        ax.set_ylim(top=ylim[1])
        return
    ax.set_ylim(ylim)


def _apply_normalized_ylim(ax, config, yscale: str = "linear") -> None:
    """Apply an optional y-limit to normalized plots."""
    normalized_ylim = config["line_plot"].get("normalized_ylim")
    _set_ylim_for_scale(ax, normalized_ylim, yscale)


def _apply_line_axes(
    ax,
    config,
    *,
    normalized: bool = False,
    use_configured_ylim: bool = True,
    yscale: str = "linear",
) -> None:
    """Apply shared line-plot axis limits from config."""
    line_plot_config = config["line_plot"]

    xlim = line_plot_config.get("xlim")
    if xlim is not None:
        ax.set_xlim(xlim)

    if normalized:
        _apply_normalized_ylim(ax, config, yscale)
        return

    if not use_configured_ylim:
        return

    ylim = line_plot_config.get("ylim")
    _set_ylim_for_scale(ax, ylim, yscale)


def _line_marker_style(config: dict) -> dict:
    """Return optional marker-edge styling without changing the default style."""
    border_color = config["line_plot"].get("border_color")
    return {"markeredgecolor": border_color} if border_color else {}


def _apply_bar_axes(ax, config, *, ylim=None, yaxis=None) -> None:
    """Apply shared bar-plot axis limits from config."""
    bar_plot_config = config["bar_plot"]

    xlim = bar_plot_config.get("xlim")
    if xlim is not None:
        ax.set_xlim(xlim)

    if ylim is None:
        ylim = bar_plot_config.get("ylim")
    resolved_yaxis = yaxis or bar_plot_config.get("yaxis", "linear")
    ax.set_yscale(resolved_yaxis)
    _set_ylim_for_scale(ax, ylim, resolved_yaxis)


def _display_wavelength_label(label: str) -> str:
    """Use intensity terminology for luminescence plots."""
    if isinstance(label, str) and label.lower() == "luminescence":
        return "Intensity"
    return label


def _is_od600_readout(readout: str) -> bool:
    """Return whether a plotted readout is the raw OD600 channel."""
    return str(readout).strip().upper() == "OD600"


def _resolve_readout_ylabel(
    readout: str,
    readout_index: int,
    wavelength_list: list[str],
    configured_labels: list[str],
) -> str:
    """Use configured raw labels only when they map one-to-one to wavelengths."""
    if len(configured_labels) == len(wavelength_list) and readout_index < len(wavelength_list):
        return _display_wavelength_label(configured_labels[readout_index])
    return _display_wavelength_label(readout)


def _condition_plot_subsets(
    grouped: pd.DataFrame,
    final_combined_df: pd.DataFrame,
    condition_reporter: str,
    config: dict,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return one condition's grouped/raw rows, adding controls to experiments."""
    condition_grouped = grouped[
        grouped["condition_reporter"] == condition_reporter
    ].copy()
    condition_final = final_combined_df[
        final_combined_df["condition_reporter"] == condition_reporter
    ].copy()

    if "control" not in condition_grouped.columns:
        return condition_grouped, condition_final

    control_values = (
        condition_grouped["control"].astype(str).str.strip().str.lower()
    )
    if not control_values.eq("experimental").any():
        return condition_grouped, condition_final

    neg_group, pos_group, neg_final, pos_final = resolve_control_subsets(
        grouped,
        final_combined_df,
        exclude_control_reporters=config.get("exclude_control_reporters"),
    )

    # A shared condition_reporter label can occasionally contain both a control
    # and an experimental row. Exclude rows already present in the condition
    # subset so a control is never plotted twice.
    neg_group = neg_group.drop(index=condition_grouped.index, errors="ignore")
    pos_group = pos_group.drop(index=condition_grouped.index, errors="ignore")
    neg_final = neg_final.drop(index=condition_final.index, errors="ignore")
    pos_final = pos_final.drop(index=condition_final.index, errors="ignore")

    condition_grouped = pd.concat(
        [neg_group, pos_group, condition_grouped],
        ignore_index=True,
    )
    condition_final = pd.concat(
        [neg_final, pos_final, condition_final],
        ignore_index=True,
    )
    return (
        sort_controls_first(condition_grouped, config),
        sort_controls_first(condition_final, config),
    )


def _plot_condition_bar(
    pdf,
    results_folder: str,
    svg_stem: str,
    page_index: int,
    subset: pd.DataFrame,
    ind_subset: pd.DataFrame,
    value_col: str,
    mean_col: str,
    std_col: str,
    title: str,
    ylabel: str,
    config: dict,
    color_mapping: dict,
    bar_palette: dict,
    *,
    ylim=None,
    yaxis=None,
    label_fmt: str = "%.2f",
) -> int:
    """Render one per-condition bar plot with SD and individual points."""
    if not _register_plot(config, svg_stem, page_index, title):
        return page_index + 1
    plt.figure(figsize=(16, 8))
    ax = plt.gca()
    jitter_value = bool(max(subset["count"]) > 3) if "count" in subset.columns and not subset.empty else False

    sns.barplot(
        data=subset,
        x="unique_label",
        y=mean_col,
        hue="unique_label",
        width=config["bar_plot"]["bar_width"],
        errorbar=None,
        palette=bar_palette,
        legend=config["bar_plot"]["legend"]["value"],
    )

    plt.errorbar(
        x=range(len(subset)),
        y=subset[mean_col],
        yerr=subset[std_col] if std_col in subset.columns else None,
        fmt="none",
        capsize=5,
        color="black",
    )

    add_bar_data_labels(ax, config, fmt=label_fmt)

    if value_col in ind_subset.columns and not ind_subset.empty:
        sns.stripplot(
            data=ind_subset,
            x="unique_label",
            y=value_col,
            color="black",
            size=config["bar_plot"]["ind_data_points"]["size"],
            jitter=jitter_value,
            dodge=False,
            alpha=0.6,
            ax=ax,
        )

    legend_handles = build_legend_handles(ax, subset, config, color_mapping, plot_kind="bar")
    if config["bar_plot"]["legend"]["value"]:
        plt.legend(
            handles=legend_handles,
            title=config["bar_plot"]["legend"]["title"],
            loc=config["bar_plot"]["legend"]["loc"],
        )
    else:
        leg = ax.get_legend()
        if leg is not None:
            leg.remove()

    ax.set_xticks(range(len(subset)))
    ax.set_xticklabels(subset["plotting_label"], rotation=config["bar_plot"]["xtick_rotation"])
    _apply_bar_axes(ax, config, ylim=ylim, yaxis=yaxis)

    plt.title(title, size=config["bar_plot"]["axes_titlesize"])
    plt.xlabel(config["bar_plot"]["xlabel"])
    plt.ylabel(ylabel)
    plt.tight_layout()

    _save_registered_figure(
        pdf,
        results_folder,
        svg_stem,
        page_index,
        config,
    )
    plt.close()
    return page_index + 1


def _plot_mean_line(
    pdf,
    results_folder: str,
    svg_stem: str,
    page_index: int,
    data: pd.DataFrame,
    value_col: str,
    std_col: str,
    title: str,
    ylabel: str,
    config: dict,
    color_mapping: dict,
    palette: dict,
    line_range,
    *,
    yscale: str,
    normalized: bool = False,
    use_configured_ylim: bool = True,
) -> int:
    """Render one grouped mean line plot and return the next page index."""
    if not _register_plot(config, svg_stem, page_index, title):
        return page_index + 1
    plt.figure(figsize=(16, 8))
    ax = plt.gca()

    for unique_label in data["unique_label"].dropna().unique():
        subset = data[data["unique_label"] == unique_label].copy()
        subset = _slice_subset_to_range(subset, line_range)
        if subset.empty:
            continue

        sns.lineplot(
            data=subset,
            x="time",
            y=value_col,
            marker=config["line_plot"]["marker"],
            linestyle=config["line_plot"]["style"],
            hue="unique_label",
            palette=palette,
            legend=config["line_plot"]["legend"]["value"],
            **_line_marker_style(config),
        )
        if std_col in subset.columns:
            plt.fill_between(
                subset["time"],
                subset[value_col] - subset[std_col],
                subset[value_col] + subset[std_col],
                alpha=config["line_plot"]["fill"]["alpha"],
            )

    legend_handles = build_legend_handles(ax, data, config, color_mapping, plot_kind="line")
    if config["line_plot"]["legend"]["value"]:
        plt.legend(
            handles=legend_handles,
            title=config["line_plot"]["legend"]["title"],
            loc=config["line_plot"]["legend"]["loc"],
        )
    else:
        legend = ax.get_legend()
        if legend is not None:
            legend.remove()

    ax.set_yscale(yscale)
    if normalized:
        _add_half_value_line(ax)
    _apply_line_axes(
        ax,
        config,
        normalized=normalized,
        use_configured_ylim=use_configured_ylim,
        yscale=yscale,
    )
    plt.title(title, size=config["line_plot"]["axes_titlesize"])
    plt.xlabel(config["line_plot"]["xlabel"])
    plt.ylabel(ylabel)
    apply_light_overlay(ax, config["line_plot"])
    plt.tight_layout()

    _save_registered_figure(
        pdf,
        results_folder,
        svg_stem,
        page_index,
        config,
    )
    plt.close()
    return page_index + 1


def _plot_replicate_line(
    pdf,
    results_folder: str,
    svg_stem: str,
    page_index: int,
    data: pd.DataFrame,
    value_col: str,
    title: str,
    ylabel: str,
    config: dict,
    color_mapping: dict,
    palette: dict,
    line_range,
    *,
    yscale: str,
    normalized: bool = False,
    use_configured_ylim: bool = True,
) -> int:
    """Render one per-replicate line plot and return the next page index."""
    if not _register_plot(config, svg_stem, page_index, title):
        return page_index + 1
    plt.figure(figsize=(16, 8))
    ax = plt.gca()

    if "replicate" in data.columns:
        replicate_values = data["replicate"].dropna().unique()
    else:
        replicate_values = [None]

    for replicate in replicate_values:
        replicate_subset = data if replicate is None else data[data["replicate"] == replicate]
        replicate_subset = _slice_subset_to_range(replicate_subset.copy(), line_range)
        if replicate_subset.empty:
            continue
        sns.lineplot(
            data=replicate_subset,
            x="time",
            y=value_col,
            marker=config["line_plot"]["marker"],
            linestyle=config["line_plot"]["style"],
            hue="unique_label",
            palette=palette,
            legend=config["line_plot"]["legend"]["value"],
            **_line_marker_style(config),
        )

    legend_handles = build_legend_handles(ax, data, config, color_mapping, plot_kind="line")
    if config["line_plot"]["legend"]["value"]:
        plt.legend(
            handles=legend_handles,
            title=config["line_plot"]["legend"]["title"],
            loc=config["line_plot"]["legend"]["loc"],
        )
    else:
        legend = ax.get_legend()
        if legend is not None:
            legend.remove()

    ax.set_yscale(yscale)
    if normalized:
        _add_half_value_line(ax)
    _apply_line_axes(
        ax,
        config,
        normalized=normalized,
        use_configured_ylim=use_configured_ylim,
        yscale=yscale,
    )
    plt.title(title, size=config["line_plot"]["axes_titlesize"])
    plt.xlabel(config["line_plot"]["xlabel"])
    plt.ylabel(ylabel)
    apply_light_overlay(ax, config["line_plot"])
    plt.tight_layout()

    _save_registered_figure(
        pdf,
        results_folder,
        svg_stem,
        page_index,
        config,
    )
    plt.close()
    return page_index + 1


def plot_lum_graph(
    grouped_bundle: dict | pd.DataFrame,
    final_combined_bundle: dict | pd.DataFrame,
    experiment_path: str,
    wavelength_bundle: dict | list,
    norm_string_bundle: dict | list,
    config,
) -> None:
    """
    Plot luminescence line graphs and first/last timepoint bar graphs from the
    standard or mixed transform outputs.
    """
    config = dict(config)
    export_config = config.get("export", {})
    if export_config is None:
        export_config = {}
    if not isinstance(export_config, dict):
        raise TypeError("plotting.params.export must be a mapping.")
    config["_export_pdf"] = bool(
        config.get("_export_pdf", export_config.get("pdf", True))
    )
    config["_export_svg"] = bool(
        config.get("_export_svg", export_config.get("svg", False))
    )
    config["_plot_registry"] = []
    config["_rendered_plot_keys"] = set()

    (
        grouped_bundle,
        final_combined_bundle,
        wavelength_bundle,
        norm_string_bundle,
    ) = _normalize_lum_inputs(
        grouped_bundle,
        final_combined_bundle,
        wavelength_bundle,
        norm_string_bundle,
    )

    grouped = grouped_bundle["time"].copy()
    final_combined_df = final_combined_bundle["time"].copy()
    snap_grouped = grouped_bundle.get("snap")
    snap_final_combined_df = final_combined_bundle.get("snap")
    snap_grouped = snap_grouped.copy() if isinstance(snap_grouped, pd.DataFrame) else None
    snap_final_combined_df = (
        snap_final_combined_df.copy() if isinstance(snap_final_combined_df, pd.DataFrame) else None
    )
    wavelength_list = _infer_wavelength_list(grouped, wavelength_bundle)
    normalized_readout_list = _infer_reference_normalized_readouts(
        grouped,
        norm_string_bundle,
        "time",
    )
    plot_readout_list = list(dict.fromkeys(wavelength_list + normalized_readout_list))

    grouped = grouped[grouped["condition_reporter"].astype(str).str.lower() != "blank"].copy()
    final_combined_df = final_combined_df[final_combined_df["condition_reporter"].astype(str).str.lower() != "blank"].copy()
    if snap_grouped is not None:
        snap_grouped = snap_grouped[snap_grouped["condition_reporter"].astype(str).str.lower() != "blank"].copy()
    if snap_final_combined_df is not None:
        snap_final_combined_df = snap_final_combined_df[
            snap_final_combined_df["condition_reporter"].astype(str).str.lower() != "blank"
        ].copy()

    temporal_normalization_readouts = [
        readout
        for readout in plot_readout_list
        if not _is_od600_readout(readout)
    ]
    grouped, final_combined_df, normalization_variants = (
        _add_temporal_normalization_variants(
            grouped,
            final_combined_df,
            temporal_normalization_readouts,
        )
    )

    grouped = sort_controls_first(grouped, config)
    final_combined_df = sort_controls_first(final_combined_df, config)
    if snap_grouped is not None:
        snap_grouped = sort_controls_first(snap_grouped, config)
    if snap_final_combined_df is not None:
        snap_final_combined_df = sort_controls_first(snap_final_combined_df, config)

    plt.close("all")
    sns.set(style="whitegrid")

    rc_params = {
        "axes.titlesize": config["line_plot"]["axes_titlesize"],
        "axes.labelsize": config["line_plot"]["axes_labelsize"],
        "legend.fontsize": config["line_plot"]["legend_fontsize"],
        "xtick.labelsize": config["line_plot"]["xtick_labelsize"],
        "ytick.labelsize": config["line_plot"]["ytick_labelsize"],
    }
    plt.rcParams.update(rc_params)

    results_folder = os.path.join(experiment_path, "results")
    os.makedirs(results_folder, exist_ok=True)
    output_stem = config.get("output_stem", "lum_graphs")
    pdf_file_path = os.path.join(results_folder, f"{output_stem}.pdf")
    svg_stem = output_stem
    svg_output_folder = os.path.join(results_folder, "svg", svg_stem)
    if config.get("_target_plot_key") is None and os.path.isdir(svg_output_folder):
        shutil.rmtree(svg_output_folder)
    page_index = 1

    color_mapping, _, _ = build_color_mapping(grouped, config)
    bar_style_dict = build_bar_style_dict(color_mapping, config)
    bar_palette = bar_palette_from_styles(bar_style_dict, grouped, config)
    snap_bar_palette = (
        bar_palette_from_styles(bar_style_dict, snap_grouped, config)
        if snap_grouped is not None
        else {}
    )

    line_range = config.get("line_graph_range", -1)
    ylabel_list = config["line_plot"].get("ylabel_wl", [])
    snapshot_times = _resolve_snapshot_times(grouped, config)

    pdf_context = (
        PdfPages(pdf_file_path)
        if config["_export_pdf"]
        else nullcontext(None)
    )
    with pdf_context as pdf:
        # ------------------------------------------------------------------
        # 1) Overall luminescence line plot across all conditions
        # ------------------------------------------------------------------
        for i, wavelength in enumerate(plot_readout_list):
            display_wavelength = _display_wavelength_label(wavelength)
            is_od600 = _is_od600_readout(wavelength)
            mean_col = f"mean_{wavelength}"
            std_col = f"std_{wavelength}"
            if mean_col not in grouped.columns:
                raise ValueError(f"Expected column '{mean_col}' in mixed transform output.")

            for yscale, axis_label in _axis_variants(config, "line_plot"):
                page_index = _plot_mean_line(
                    pdf,
                    results_folder,
                    svg_stem,
                    page_index,
                    grouped,
                    mean_col,
                    std_col,
                    _variant_title(
                        f"{display_wavelength} per Condition",
                        axis_label,
                    ),
                    _resolve_readout_ylabel(
                        wavelength,
                        i,
                        wavelength_list,
                        ylabel_list,
                    ),
                    config,
                    color_mapping,
                    bar_palette,
                    line_range,
                    yscale=yscale,
                    use_configured_ylim=not is_od600,
                )

            if is_od600:
                continue

            for normalization, normalized_col in normalization_variants[wavelength].items():
                mean_normalized_col = f"mean_{normalized_col}"
                std_normalized_col = f"std_{normalized_col}"
                for yscale, axis_label in _axis_variants(config, "line_plot"):
                    page_index = _plot_mean_line(
                        pdf,
                        results_folder,
                        svg_stem,
                        page_index,
                        grouped,
                        mean_normalized_col,
                        std_normalized_col,
                        _variant_title(
                            f"{display_wavelength} per Condition",
                            axis_label,
                            normalization,
                        ),
                        f"{normalization.title()} Normalized {display_wavelength}",
                        config,
                        color_mapping,
                        bar_palette,
                        line_range,
                        yscale=yscale,
                        normalized=True,
                    )

        # ------------------------------------------------------------------
        # 2) Condition-specific line plots, including controls
        # ------------------------------------------------------------------
        for cond_rep, df_cr in grouped.groupby("condition_reporter"):
            cond_subset, rep_subset_df = _condition_plot_subsets(
                grouped,
                final_combined_df,
                cond_rep,
                config,
            )
            for i, wavelength in enumerate(plot_readout_list):
                display_wavelength = _display_wavelength_label(wavelength)
                is_od600 = _is_od600_readout(wavelength)
                mean_col = f"mean_{wavelength}"
                std_col = f"std_{wavelength}"
                for yscale, axis_label in _axis_variants(config, "line_plot"):
                    page_index = _plot_mean_line(
                        pdf,
                        results_folder,
                        svg_stem,
                        page_index,
                        cond_subset,
                        mean_col,
                        std_col,
                        _variant_title(
                            f"{cond_rep} - Mean {display_wavelength} per Condition",
                            axis_label,
                        ),
                        _resolve_readout_ylabel(
                            wavelength,
                            i,
                            wavelength_list,
                            ylabel_list,
                        ),
                        config,
                        color_mapping,
                        bar_palette,
                        line_range,
                        yscale=yscale,
                        use_configured_ylim=not is_od600,
                    )

                # Per-replicate raw line plot
                for yscale, axis_label in _axis_variants(config, "line_plot"):
                    page_index = _plot_replicate_line(
                        pdf,
                        results_folder,
                        svg_stem,
                        page_index,
                        rep_subset_df,
                        wavelength,
                        _variant_title(
                            f"{cond_rep} - {display_wavelength} per Condition per Replicate",
                            axis_label,
                        ),
                        _resolve_readout_ylabel(
                            wavelength,
                            i,
                            wavelength_list,
                            ylabel_list,
                        ),
                        config,
                        color_mapping,
                        bar_palette,
                        line_range,
                        yscale=yscale,
                        use_configured_ylim=not is_od600,
                    )

                if is_od600:
                    continue

                for normalization, normalized_col in normalization_variants[wavelength].items():
                    mean_normalized_col = f"mean_{normalized_col}"
                    std_normalized_col = f"std_{normalized_col}"
                    for yscale, axis_label in _axis_variants(config, "line_plot"):
                        page_index = _plot_mean_line(
                            pdf,
                            results_folder,
                            svg_stem,
                            page_index,
                            cond_subset,
                            mean_normalized_col,
                            std_normalized_col,
                            _variant_title(
                                (
                                    f"{cond_rep} - {normalization.title()} Normalized "
                                    f"{display_wavelength} per Condition"
                                ),
                                axis_label,
                            ),
                            f"{normalization.title()} Normalized {display_wavelength}",
                            config,
                            color_mapping,
                            bar_palette,
                            line_range,
                            yscale=yscale,
                            normalized=True,
                        )
                        page_index = _plot_replicate_line(
                            pdf,
                            results_folder,
                            svg_stem,
                            page_index,
                            rep_subset_df,
                            normalized_col,
                            _variant_title(
                                (
                                    f"{cond_rep} - {normalization.title()} Normalized "
                                    f"{display_wavelength} per Condition per Replicate"
                                ),
                                axis_label,
                            ),
                            f"{normalization.title()} Normalized {display_wavelength}",
                            config,
                            color_mapping,
                            bar_palette,
                            line_range,
                            yscale=yscale,
                            normalized=True,
                        )

        # ------------------------------------------------------------------
        # 3) OD600 bar plot from the snapshot side of the mixed bundle
        # ------------------------------------------------------------------
        od600_bar_config = config.get("od600_bar_plot", {})
        if od600_bar_config is None:
            od600_bar_config = {}
        if (
            od600_bar_config.get("value", True)
            and snap_grouped is not None
            and snap_final_combined_df is not None
        ):
            snap_normalized_readouts = _infer_reference_normalized_readouts(
                snap_grouped,
                norm_string_bundle,
                "snap",
            )
            snap_plot_readouts = list(
                dict.fromkeys(
                    _infer_snap_wavelength_list(snap_grouped, wavelength_bundle)
                    + snap_normalized_readouts
                )
            )
            for snap_wavelength in snap_plot_readouts:
                snap_mean_col = f"mean_{snap_wavelength}"
                snap_std_col = f"std_{snap_wavelength}"
                if snap_mean_col not in snap_grouped.columns:
                    continue

                snap_subset = snap_grouped.copy()
                snap_ind_subset = snap_final_combined_df.copy()
                if "time" in snap_subset.columns and snap_subset["time"].nunique(dropna=True) > 1:
                    snap_time = od600_bar_config.get("snapshot_time", snap_subset["time"].min())
                    snap_subset = _subset_at_time(snap_subset, float(snap_time))
                    snap_ind_subset = _subset_at_time(snap_ind_subset, float(snap_time))
                if snap_subset.empty:
                    continue

                for yscale, axis_label in _axis_variants(
                    config,
                    "od600_bar_plot",
                ):
                    page_index = _plot_condition_bar(
                        pdf,
                        results_folder,
                        svg_stem,
                        page_index,
                        snap_subset,
                        snap_ind_subset,
                        snap_wavelength,
                        snap_mean_col,
                        snap_std_col,
                        _variant_title(
                            f"{snap_wavelength} per Condition",
                            axis_label,
                        ),
                        (
                            snap_wavelength
                            if snap_wavelength in snap_normalized_readouts
                            else od600_bar_config.get("ylabel", snap_wavelength)
                        ),
                        config,
                        color_mapping,
                        snap_bar_palette,
                        ylim=od600_bar_config.get("ylim", "auto"),
                        yaxis=yscale,
                        label_fmt=od600_bar_config.get("data_label_fmt", "%.2f"),
                    )

        # ------------------------------------------------------------------
        # 4) Luminescence bar plots at the first and last timepoints
        # ------------------------------------------------------------------
        for snapshot_time in snapshot_times:
            subset = _subset_at_time(grouped, snapshot_time)
            ind_subset = _subset_at_time(final_combined_df, snapshot_time)

            if subset.empty:
                continue

            for i, wavelength in enumerate(plot_readout_list):
                display_wavelength = _display_wavelength_label(wavelength)
                mean_col = f"mean_{wavelength}"
                std_col = f"std_{wavelength}"

                for yscale, axis_label in _axis_variants(config, "bar_plot"):
                    page_index = _plot_condition_bar(
                        pdf,
                        results_folder,
                        svg_stem,
                        page_index,
                        subset,
                        ind_subset,
                        wavelength,
                        mean_col,
                        std_col,
                        _variant_title(
                            (
                                f"{display_wavelength} per Condition "
                                f"({snapshot_time:.2f}h Timepoint)"
                            ),
                            axis_label,
                        ),
                        _resolve_readout_ylabel(
                            wavelength,
                            i,
                            wavelength_list,
                            ylabel_list,
                        ),
                        config,
                        color_mapping,
                        bar_palette,
                        ylim=(
                            "auto"
                            if _is_od600_readout(wavelength)
                            else config["bar_plot"].get("ylim")
                        ),
                        yaxis=yscale,
                        label_fmt="%.2f",
                    )

    target_plot_key = config.get("_target_plot_key")
    if target_plot_key is not None:
        if target_plot_key not in config["_rendered_plot_keys"]:
            raise ValueError(f"Unknown luminescence plot key: {target_plot_key}")
    else:
        _write_plot_index(
            results_folder,
            output_stem,
            config["_plot_registry"],
        )

    if config["_export_pdf"]:
        print(f"✅ Luminescence graphs saved to: {pdf_file_path}")


def export_plot_svg(
    grouped_bundle: dict | pd.DataFrame,
    final_combined_bundle: dict | pd.DataFrame,
    experiment_path: str,
    wavelength_bundle: dict | list,
    norm_string_bundle: dict | list,
    config: dict,
    plot_key: str,
) -> Path:
    """Render one indexed luminescence graph as SVG and return its saved path."""
    targeted_config = dict(config)
    targeted_config["_target_plot_key"] = str(plot_key)
    targeted_config["_export_pdf"] = False
    targeted_config["_export_svg"] = True
    plot_lum_graph(
        grouped_bundle,
        final_combined_bundle,
        experiment_path,
        wavelength_bundle,
        norm_string_bundle,
        targeted_config,
    )
    output_stem = targeted_config.get("output_stem", "lum_graphs")
    svg_path = (
        Path(experiment_path)
        / "results"
        / "svg"
        / str(output_stem)
        / f"{plot_key}.svg"
    ).resolve()
    if not svg_path.is_file():
        raise RuntimeError(f"SVG export did not create the expected file: {svg_path}")
    return svg_path
