#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Luminescence plotting for standard and mixed workflows.

This module consumes either the standard transform output or the time-series
side of the mixed transform output and renders:
  - luminescence line plots across the full time course
  - condition-specific line plots
  - normalized line plots, including per-replicate traces
  - reference-normalized readouts supplied by data_transform.py
  - OD600 bar plots from the snapshot side of the mixed bundle
  - bar plots at the first and last timepoints
"""

from __future__ import annotations

import os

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
    save_figure_pdf_and_svg,
    sort_controls_first,
)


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


def _add_half_value_line(ax) -> None:
    """Mark the half-value threshold on normalized plots."""
    ax.axhline(y=0.5, color="red", linestyle="--", linewidth=1.5, zorder=0)


def _apply_normalized_ylim(ax, config) -> None:
    """Apply an optional y-limit to normalized plots."""
    normalized_ylim = config["line_plot"].get("normalized_ylim")
    if normalized_ylim is not None:
        ax.set_ylim(normalized_ylim)


def _apply_line_axes(ax, config, *, normalized: bool = False) -> None:
    """Apply shared line-plot axis limits from config."""
    line_plot_config = config["line_plot"]

    xlim = line_plot_config.get("xlim")
    if xlim is not None:
        ax.set_xlim(xlim)

    if normalized:
        _apply_normalized_ylim(ax, config)
        return

    ylim = line_plot_config.get("ylim")
    if ylim is not None:
        ax.set_ylim(ylim)


def _apply_bar_axes(ax, config, *, ylim=None, yaxis=None) -> None:
    """Apply shared bar-plot axis limits from config."""
    bar_plot_config = config["bar_plot"]

    xlim = bar_plot_config.get("xlim")
    if xlim is not None:
        ax.set_xlim(xlim)

    if ylim is None:
        ylim = bar_plot_config.get("ylim")
    if ylim != "auto" and ylim is not None:
        ax.set_ylim(ylim)

    ax.set_yscale(yaxis or bar_plot_config.get("yaxis", "linear"))


def _display_wavelength_label(label: str) -> str:
    """Use intensity terminology for luminescence plots."""
    if isinstance(label, str) and label.lower() == "luminescence":
        return "Intensity"
    return label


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

    save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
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
    page_index = 1

    color_mapping, _, _ = build_color_mapping(grouped, config)
    bar_style_dict = build_bar_style_dict(color_mapping, config)
    bar_palette = bar_palette_from_styles(bar_style_dict, grouped, config)
    snap_bar_palette = (
        bar_palette_from_styles(bar_style_dict, snap_grouped, config)
        if snap_grouped is not None
        else {}
    )

    yscale = config["line_plot"].get("yaxis", "linear")
    line_range = config.get("line_graph_range", -1)
    ylabel_list = config["line_plot"].get("ylabel_wl", [])
    snapshot_times = _resolve_snapshot_times(grouped, config)
    jitter_value = bool(max(grouped["count"]) > 3) if not grouped.empty else False

    with PdfPages(pdf_file_path) as pdf:
        # ------------------------------------------------------------------
        # 1) Overall luminescence line plot across all conditions
        # ------------------------------------------------------------------
        for i, wavelength in enumerate(plot_readout_list):
            display_wavelength = _display_wavelength_label(wavelength)
            mean_col = f"mean_{wavelength}"
            std_col = f"std_{wavelength}"
            norm0_col = f"{wavelength}_norm0"
            mean_norm0_col = f"mean_{norm0_col}"
            std_norm0_col = f"std_{norm0_col}"
            if mean_col not in grouped.columns:
                raise ValueError(f"Expected column '{mean_col}' in mixed transform output.")
            if mean_norm0_col not in grouped.columns:
                raise ValueError(f"Expected column '{mean_norm0_col}' in mixed transform output.")

            plt.figure(figsize=(16, 8))
            ax = plt.gca()

            for unique_label in grouped["unique_label"].dropna().unique():
                subset = grouped[grouped["unique_label"] == unique_label].copy()
                subset = _slice_subset_to_range(subset, line_range)
                if subset.empty:
                    continue

                sns.lineplot(
                    data=subset,
                    x="time",
                    y=mean_col,
                    marker=config["line_plot"]["marker"],
                    linestyle=config["line_plot"]["style"],
                    hue="unique_label",
                    palette=bar_palette,
                    legend=config["line_plot"]["legend"]["value"],
                )
                if std_col in subset.columns:
                    plt.fill_between(
                        subset["time"],
                        subset[mean_col] - subset[std_col],
                        subset[mean_col] + subset[std_col],
                        alpha=config["line_plot"]["fill"]["alpha"],
                    )

            legend_handles = build_legend_handles(ax, grouped, config, color_mapping, plot_kind="line")
            if config["line_plot"]["legend"]["value"]:
                plt.legend(
                    handles=legend_handles,
                    title=config["line_plot"]["legend"]["title"],
                    loc=config["line_plot"]["legend"]["loc"],
                )
            else:
                leg = ax.get_legend()
                if leg is not None:
                    leg.remove()

            ax.set_yscale(yscale)
            _apply_line_axes(ax, config)
            plt.title(f"{display_wavelength} per Condition", size=config["line_plot"]["axes_titlesize"])
            plt.xlabel(config["line_plot"]["xlabel"])
            plt.ylabel(_resolve_readout_ylabel(wavelength, i, wavelength_list, ylabel_list))
            plt.tight_layout()

            save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
            page_index += 1
            plt.close()

            plt.figure(figsize=(16, 8))
            ax = plt.gca()

            for unique_label in grouped["unique_label"].dropna().unique():
                subset = grouped[grouped["unique_label"] == unique_label].copy()
                subset = _slice_subset_to_range(subset, line_range)
                if subset.empty:
                    continue

                sns.lineplot(
                    data=subset,
                    x="time",
                    y=mean_norm0_col,
                    marker=config["line_plot"]["marker"],
                    linestyle=config["line_plot"]["style"],
                    hue="unique_label",
                    palette=bar_palette,
                    legend=config["line_plot"]["legend"]["value"],
                )
                if std_norm0_col in subset.columns:
                    plt.fill_between(
                        subset["time"],
                        subset[mean_norm0_col] - subset[std_norm0_col],
                        subset[mean_norm0_col] + subset[std_norm0_col],
                        alpha=config["line_plot"]["fill"]["alpha"],
                    )

            legend_handles = build_legend_handles(ax, grouped, config, color_mapping, plot_kind="line")
            if config["line_plot"]["legend"]["value"]:
                plt.legend(
                    handles=legend_handles,
                    title=config["line_plot"]["legend"]["title"],
                    loc=config["line_plot"]["legend"]["loc"],
                )
            else:
                leg = ax.get_legend()
                if leg is not None:
                    leg.remove()

            ax.set_yscale("linear")
            plt.title(
                f"Normalized {display_wavelength} per Condition",
                size=config["line_plot"]["axes_titlesize"],
            )
            plt.xlabel(config["line_plot"]["xlabel"])
            plt.ylabel(f"Normalized {display_wavelength}")
            _add_half_value_line(ax)
            _apply_line_axes(ax, config, normalized=True)
            plt.tight_layout()

            save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
            page_index += 1
            plt.close()

        # ------------------------------------------------------------------
        # 2) Condition-specific line plots, including controls
        # ------------------------------------------------------------------
        for cond_rep, df_cr in grouped.groupby("condition_reporter"):
            for i, wavelength in enumerate(plot_readout_list):
                display_wavelength = _display_wavelength_label(wavelength)
                mean_col = f"mean_{wavelength}"
                std_col = f"std_{wavelength}"
                norm0_col = f"{wavelength}_norm0"
                mean_norm0_col = f"mean_{norm0_col}"
                std_norm0_col = f"std_{norm0_col}"

                plt.figure(figsize=(16, 8))
                ax = plt.gca()

                for unique_label in df_cr["unique_label"].dropna().unique():
                    subset = df_cr[df_cr["unique_label"] == unique_label].copy()
                    subset = _slice_subset_to_range(subset, line_range)
                    if subset.empty:
                        continue

                    sns.lineplot(
                        data=subset,
                        x="time",
                        y=mean_col,
                        marker=config["line_plot"]["marker"],
                        linestyle=config["line_plot"]["style"],
                        hue="unique_label",
                        palette=bar_palette,
                        legend=config["line_plot"]["legend"]["value"],
                    )
                    if std_col in subset.columns:
                        plt.fill_between(
                            subset["time"],
                            subset[mean_col] - subset[std_col],
                            subset[mean_col] + subset[std_col],
                            alpha=config["line_plot"]["fill"]["alpha"],
                        )

                legend_handles = build_legend_handles(ax, df_cr, config, color_mapping, plot_kind="line")
                if config["line_plot"]["legend"]["value"]:
                    plt.legend(
                        handles=legend_handles,
                        title=config["line_plot"]["legend"]["title"],
                        loc=config["line_plot"]["legend"]["loc"],
                    )
                else:
                    leg = ax.get_legend()
                    if leg is not None:
                        leg.remove()

                ax.set_yscale(yscale)
                _apply_line_axes(ax, config)
                plt.title(
                    f"{cond_rep} - Mean {display_wavelength} per Condition",
                    size=config["line_plot"]["axes_titlesize"],
                )
                plt.xlabel(config["line_plot"]["xlabel"])
                plt.ylabel(_resolve_readout_ylabel(wavelength, i, wavelength_list, ylabel_list))
                plt.tight_layout()

                save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
                page_index += 1
                plt.close()

                plt.figure(figsize=(16, 8))
                ax = plt.gca()

                cond_subset = grouped[grouped["condition_reporter"] == cond_rep].copy()
                if mean_norm0_col not in cond_subset.columns:
                    raise ValueError(f"Expected column '{mean_norm0_col}' in mixed transform output.")

                for unique_label in cond_subset["unique_label"].dropna().unique():
                    subset = cond_subset[cond_subset["unique_label"] == unique_label].copy()
                    subset = _slice_subset_to_range(subset, line_range)
                    if subset.empty:
                        continue

                    sns.lineplot(
                        data=subset,
                        x="time",
                        y=mean_norm0_col,
                        marker=config["line_plot"]["marker"],
                        linestyle=config["line_plot"]["style"],
                        hue="unique_label",
                        palette=bar_palette,
                        legend=config["line_plot"]["legend"]["value"],
                    )
                    if std_norm0_col in subset.columns:
                        plt.fill_between(
                            subset["time"],
                            subset[mean_norm0_col] - subset[std_norm0_col],
                            subset[mean_norm0_col] + subset[std_norm0_col],
                            alpha=config["line_plot"]["fill"]["alpha"],
                        )

                legend_handles = build_legend_handles(ax, cond_subset, config, color_mapping, plot_kind="line")
                if config["line_plot"]["legend"]["value"]:
                    plt.legend(
                        handles=legend_handles,
                        title=config["line_plot"]["legend"]["title"],
                        loc=config["line_plot"]["legend"]["loc"],
                    )
                else:
                    leg = ax.get_legend()
                    if leg is not None:
                        leg.remove()

                ax.set_yscale("linear")
                plt.title(
                    f"{cond_rep} - Normalized {display_wavelength} per Condition",
                    size=config["line_plot"]["axes_titlesize"],
                )
                plt.xlabel(config["line_plot"]["xlabel"])
                plt.ylabel(f"Normalized {display_wavelength}")
                _add_half_value_line(ax)
                _apply_line_axes(ax, config, normalized=True)
                plt.tight_layout()

                save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
                page_index += 1
                plt.close()

                # Per-replicate normalized line plot
                plt.figure(figsize=(16, 8))
                ax = plt.gca()

                rep_subset_df = final_combined_df[final_combined_df["condition_reporter"] == cond_rep].copy()
                if norm0_col not in rep_subset_df.columns:
                    raise ValueError(f"Expected column '{norm0_col}' in mixed transform output.")

                for rep in rep_subset_df["replicate"].dropna().unique():
                    rep_subset = rep_subset_df[rep_subset_df["replicate"] == rep].copy()
                    rep_subset = _slice_subset_to_range(rep_subset, line_range)
                    if rep_subset.empty:
                        continue

                    sns.lineplot(
                        data=rep_subset,
                        x="time",
                        y=norm0_col,
                        marker=config["line_plot"]["marker"],
                        linestyle=config["line_plot"]["style"],
                        hue="unique_label",
                        palette=bar_palette,
                        legend=config["line_plot"]["legend"]["value"],
                    )

                legend_handles = build_legend_handles(ax, rep_subset_df, config, color_mapping, plot_kind="line")
                if config["line_plot"]["legend"]["value"]:
                    plt.legend(
                        handles=legend_handles,
                        title=config["line_plot"]["legend"]["title"],
                        loc=config["line_plot"]["legend"]["loc"],
                    )
                else:
                    leg = ax.get_legend()
                    if leg is not None:
                        leg.remove()

                ax.set_yscale("linear")
                plt.title(
                    f"{cond_rep} - Normalized {display_wavelength} per Condition per Replicate",
                    size=config["line_plot"]["axes_titlesize"],
                )
                plt.xlabel(config["line_plot"]["xlabel"])
                plt.ylabel(f"Normalized {display_wavelength}")
                _add_half_value_line(ax)
                _apply_line_axes(ax, config, normalized=True)
                plt.tight_layout()

                save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
                page_index += 1
                plt.close()

                plt.figure(figsize=(16, 8))
                ax = plt.gca()

                subset = final_combined_df[final_combined_df["condition_reporter"] == cond_rep].copy()
                subset = _slice_subset_to_range(subset, line_range)

                for rep in subset["replicate"].dropna().unique():
                    rep_subset = subset[subset["replicate"] == rep]
                    sns.lineplot(
                        data=rep_subset,
                        x="time",
                        y=wavelength,
                        marker=config["line_plot"]["marker"],
                        linestyle=config["line_plot"]["style"],
                        hue="unique_label",
                        palette=bar_palette,
                        legend=config["line_plot"]["legend"]["value"],
                    )

                legend_handles = build_legend_handles(ax, subset, config, color_mapping, plot_kind="line")
                if config["line_plot"]["legend"]["value"]:
                    plt.legend(
                        handles=legend_handles,
                        title=config["line_plot"]["legend"]["title"],
                        loc=config["line_plot"]["legend"]["loc"],
                    )
                else:
                    leg = ax.get_legend()
                    if leg is not None:
                        leg.remove()

                ax.set_yscale(yscale)
                _apply_line_axes(ax, config)
                plt.title(
                    f"{cond_rep} - {display_wavelength} per Condition per Replicate",
                    size=config["line_plot"]["axes_titlesize"],
                )
                plt.xlabel(config["line_plot"]["xlabel"])
                plt.ylabel(_resolve_readout_ylabel(wavelength, i, wavelength_list, ylabel_list))
                plt.tight_layout()

                save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
                page_index += 1
                plt.close()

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
                    f"{snap_wavelength} per Condition",
                    (
                        snap_wavelength
                        if snap_wavelength in snap_normalized_readouts
                        else od600_bar_config.get("ylabel", snap_wavelength)
                    ),
                    config,
                    color_mapping,
                    snap_bar_palette,
                    ylim=od600_bar_config.get("ylim", "auto"),
                    yaxis=od600_bar_config.get("yaxis", "linear"),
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

                plt.figure(figsize=(16, 8))
                ax = plt.gca()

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

                add_bar_data_labels(ax, config, fmt="%.2f")

                sns.stripplot(
                    data=ind_subset,
                    x="unique_label",
                    y=wavelength,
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
                ax.set_yscale(config["bar_plot"]["yaxis"])

                plt.title(
                    f"{display_wavelength} per Condition ({snapshot_time:.2f}h Timepoint)",
                    size=config["bar_plot"]["axes_titlesize"],
                )
                plt.xlabel(config["bar_plot"]["xlabel"])
                plt.ylabel(_resolve_readout_ylabel(wavelength, i, wavelength_list, ylabel_list))
                plt.tight_layout()

                save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
                page_index += 1
                plt.close()

    print(f"✅ Luminescence graphs saved to: {pdf_file_path}")
