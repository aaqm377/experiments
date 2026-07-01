#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Luminescence plotting for the mixed workflow.

This module consumes the time-series side of the mixed transform output and
renders:
  - luminescence line plots across the full time course
  - condition-specific line plots
  - time-zero normalized line plots, including per-replicate traces
  - bar plots at the first and last timepoints

The OD600 side of the mixed bundle is left untouched for later plot-time
handling.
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


def _infer_wavelength_list(grouped: pd.DataFrame, wavelength_bundle: dict | None) -> list[str]:
    if isinstance(wavelength_bundle, dict):
        time_wavelengths = wavelength_bundle.get("time")
        if time_wavelengths:
            return list(time_wavelengths)

    candidates = []
    for col in grouped.columns:
        if not col.startswith("mean_"):
            continue
        if "fold/ref" in col:
            continue
        raw_name = col[len("mean_"):]
        if raw_name and raw_name not in {"wl1", "wl2", "norm"}:
            candidates.append(raw_name)

    if not candidates:
        raise ValueError("Could not infer a luminescence wavelength from the mixed transform output.")

    return candidates[:1]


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


def _display_wavelength_label(label: str) -> str:
    """Use intensity terminology for luminescence plots."""
    if isinstance(label, str) and label.lower() == "luminescence":
        return "Intensity"
    return label


def plot_lum_graph(
    grouped_bundle: dict,
    final_combined_bundle: dict,
    experiment_path: str,
    wavelength_bundle: dict,
    norm_string_bundle: dict,
    config,
) -> None:
    """
    Plot luminescence line graphs and first/last timepoint bar graphs from the
    mixed transform outputs.
    """

    if not isinstance(grouped_bundle, dict) or "time" not in grouped_bundle:
        raise ValueError("plot_lum_graph expects the mixed grouped bundle with a 'time' entry.")
    if not isinstance(final_combined_bundle, dict) or "time" not in final_combined_bundle:
        raise ValueError("plot_lum_graph expects the mixed dataframe bundle with a 'time' entry.")

    grouped = grouped_bundle["time"].copy()
    final_combined_df = final_combined_bundle["time"].copy()
    wavelength_list = _infer_wavelength_list(grouped, wavelength_bundle)

    grouped = grouped[grouped["condition_reporter"].astype(str).str.lower() != "blank"].copy()
    final_combined_df = final_combined_df[final_combined_df["condition_reporter"].astype(str).str.lower() != "blank"].copy()
    grouped = sort_controls_first(grouped, config)
    final_combined_df = sort_controls_first(final_combined_df, config)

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

    yscale = config["line_plot"].get("yaxis", "linear")
    line_range = config.get("line_graph_range", -1)
    ylabel_list = config["line_plot"].get("ylabel_wl", [])
    snapshot_times = _resolve_snapshot_times(grouped, config)
    jitter_value = bool(max(grouped["count"]) > 3) if not grouped.empty else False

    with PdfPages(pdf_file_path) as pdf:
        # ------------------------------------------------------------------
        # 1) Overall luminescence line plot across all conditions
        # ------------------------------------------------------------------
        for i, wavelength in enumerate(wavelength_list):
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
            plt.ylabel(_display_wavelength_label(ylabel_list[i] if i < len(ylabel_list) else wavelength))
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
                f"{display_wavelength} normalized to time 0 per Condition",
                size=config["line_plot"]["axes_titlesize"],
            )
            plt.xlabel(config["line_plot"]["xlabel"])
            plt.ylabel(f"Normalized {display_wavelength} / t0")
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
            for i, wavelength in enumerate(wavelength_list):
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
                plt.ylabel(_display_wavelength_label(ylabel_list[i] if i < len(ylabel_list) else wavelength))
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
                    f"{cond_rep} - {display_wavelength} normalized to time 0 per Condition",
                    size=config["line_plot"]["axes_titlesize"],
                )
                plt.xlabel(config["line_plot"]["xlabel"])
                plt.ylabel(f"Normalized {display_wavelength} / t0")
                _add_half_value_line(ax)
                _apply_line_axes(ax, config, normalized=True)
                plt.tight_layout()

                save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
                page_index += 1
                plt.close()

                # Per-replicate line plot normalized to each series' own time-zero value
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
                    f"{cond_rep} - {display_wavelength} normalized to time 0 per Condition per Replicate",
                    size=config["line_plot"]["axes_titlesize"],
                )
                plt.xlabel(config["line_plot"]["xlabel"])
                plt.ylabel(f"Normalized {display_wavelength} / t0")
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
                plt.ylabel(_display_wavelength_label(ylabel_list[i] if i < len(ylabel_list) else wavelength))
                plt.tight_layout()

                save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
                page_index += 1
                plt.close()

        # ------------------------------------------------------------------
        # 3) Bar plots at the first and last timepoints
        # ------------------------------------------------------------------
        for snapshot_time in snapshot_times:
            subset = _subset_at_time(grouped, snapshot_time)
            ind_subset = _subset_at_time(final_combined_df, snapshot_time)

            if subset.empty:
                continue

            for i, wavelength in enumerate(wavelength_list):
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
                plt.ylabel(_display_wavelength_label(ylabel_list[i] if i < len(ylabel_list) else wavelength))
                plt.tight_layout()

                save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
                page_index += 1
                plt.close()

    print(f"✅ Luminescence graphs saved to: {pdf_file_path}")
