"""Parameter 1 response curves and per-readout bars (legacy MIC entry point)."""

from contextlib import nullcontext
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import pandas as pd

from functions.parameter_series import parameter_axis_label, parameter_series_frame
from functions.readouts import order_readouts_by_od
from .bar_graph import plot_bar_graph
from .legend_labels import PARAMETER_RESPONSE_LEGEND_FIELDS
from .plot_recipes import condition_recipe_context, tag_errorbar_artists, artist_snapshot, tag_new_condition_artists
from .plotting_functions import save_figure_pdf_and_svg, build_color_mapping, resolve_color


def plot_mic_graph(grouped, final_combined_df, experiment_path, wavelength_list, norm_string, config):
    """Plot each wavelength against numeric Parameter 1, at each fixed time.

    Keep the historical entry point/config keys for existing MIC runs. Bar
    pages call the shared bar renderer with one wavelength at a time so every
    readout gets identical styling without requiring OD-normalized columns.
    """
    grouped = grouped.loc[grouped.condition_reporter.str.lower().ne("blank")].copy()
    final = final_combined_df.loc[final_combined_df.condition_reporter.str.lower().ne("blank")].copy()
    if grouped.empty:
        return
    wavelengths = order_readouts_by_od(wavelength_list)
    responses = parameter_series_frame(grouped)
    replicates = parameter_series_frame(final)
    colors, _, _ = build_color_mapping(grouped, config)
    settings = {**config.get("bar_plot", {}), **config.get("line_plot", {})}
    settings["xlabel"] = config.get("line_plot", {}).get("xlabel")
    root = Path(experiment_path) / "results"
    root.mkdir(parents=True, exist_ok=True)
    stem = config.get("output_stem", "MIC_graphs")
    pdf_context = PdfPages(root / f"{stem}.pdf") if config.get("_export_pdf", True) else nullcontext(None)
    page = 1
    with pdf_context as pdf:
        for wavelength in wavelengths:
            for (_, _, time), page_rows in responses.groupby(
                ["parameter_1", "parameter_1_units", "_source_time"], dropna=False, sort=False,
            ):
                fig, ax = plt.subplots(figsize=(16, 8))
                for identity, subset in page_rows.groupby("unique_label", sort=False):
                    subset = subset.loc[subset.time.notna()].sort_values("time")
                    if subset.empty:
                        continue
                    if subset.time.duplicated().any():
                        raise ValueError("Duplicate aggregate Parameter 1 values within a response series.")
                    row = subset.iloc[0]
                    key = (row.condition_reporter, row.parameter_2, row.parameter_2_value, row.control)
                    color = resolve_color(colors, config, key, index_map={0: 0, 1: 3, 2: 4, 3: 5})
                    label = " | ".join(str(row[k]) for k in ("condition_reporter", "selection", "parameter_2", "parameter_2_value", "parameter_2_units", "control", "reference") if pd.notna(row[k]))
                    ids = tuple(subset._source_condition_id.astype(str))
                    ax._experiment_legend_conditions = {
                        **getattr(ax, "_experiment_legend_conditions", {}),
                        label: tuple(dict.fromkeys((*getattr(ax, "_experiment_legend_conditions", {}).get(label, ()), *ids))),
                    }
                    before = artist_snapshot(ax)
                    ax.plot(subset.time, subset[f"mean_{wavelength}"], marker=settings.get("marker", "o"), linestyle=settings.get("style", "-"), color=color, label=label)
                    tag_new_condition_artists(ax, before, ids)
                    errors = ax.errorbar(subset.time, subset[f"mean_{wavelength}"], yerr=subset[f"std_{wavelength}"].fillna(0), fmt="none", color=color, capsize=4, alpha=settings.get("fill", {}).get("alpha", 0.4))
                    tag_errorbar_artists(errors, ids)
                    points = replicates.loc[replicates.unique_label.eq(identity)].sort_values("time")
                    point_style = settings.get("ind_data_points", {})
                    before = artist_snapshot(ax)
                    ax.plot(points.time, points[wavelength], linestyle="none", marker=point_style.get("marker", "o"), markersize=point_style.get("size", 5), alpha=point_style.get("alpha", 0.6), color=color)
                    tag_new_condition_artists(ax, before, tuple(points._source_condition_id.astype(str)))
                ax.set_xlabel(settings.get("xlabel") or parameter_axis_label(page_rows), fontsize=settings.get("xlabel_labelsize", settings.get("axes_labelsize", 16)))
                ax.set_ylabel(wavelength, fontsize=settings.get("ylabel_labelsize", settings.get("axes_labelsize", 16)))
                ax.set_title(f"{wavelength} vs {parameter_axis_label(page_rows)} — {time:g} h", fontsize=settings.get("axes_titlesize", 20))
                ax.set_xlim(settings.get("xlim"))
                ax.set_ylim(settings.get("ylim"))
                ax.set_xscale(settings.get("xaxis", "linear"))
                ax.set_yscale(settings.get("yaxis", "linear"))
                ax.tick_params(axis="x", labelsize=settings.get("xtick_labelsize", 12), labelrotation=settings.get("xtick_rotation", 0))
                ax.tick_params(axis="y", labelsize=settings.get("ytick_labelsize", 12), labelrotation=settings.get("ytick_rotation", 0))
                legend = settings.get("legend", {})
                ax._experiment_legend_identity_fields = PARAMETER_RESPONSE_LEGEND_FIELDS
                if legend.get("value", True):
                    ax.legend(
                        title=legend.get("title"),
                        loc=legend.get("loc", "best"),
                        fontsize=settings.get("legend_fontsize", 10),
                        title_fontsize=legend.get("title_fontsize"),
                    )
                ax.grid(True, alpha=0.3)
                fig.tight_layout()
                context = condition_recipe_context(grouped.loc[page_rows.index], plot_family="mic", recompute_controls={"normalization": "df_transform", "aggregation": "df_transform"})
                save_figure_pdf_and_svg(pdf, str(root), stem, page, recipe_context=context)
                page += 1
                plt.close(fig)
    if config.get("include_bar_plots", True):
        for time_index, (time, subset) in enumerate(grouped.groupby("time", sort=True), 1):
            for wavelength_index, wavelength in enumerate(wavelengths, 1):
                bar_config = {**config, "legend_handles_case": "bar", "output_stem": f"{stem}_bars_t{time_index}_w{wavelength_index}"}
                plot_bar_graph(subset, final.loc[final.time.eq(time)], experiment_path, [wavelength], [], bar_config)
