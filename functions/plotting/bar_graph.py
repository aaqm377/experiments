#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 11 11:32:21 2025

@author: andres

Plotting dataframe into bar graphs, including:
    Mean wavelength
    Mean OD600/OD700
    Normalized Wavelength/(OD600 or OD700)
    Fold change mean wavelength
    
    SOON: Add graphing per 'unique_label'
    SOON: Repeat mean/norm/fold wavelength for each wavelength
        - Wrap in a for loop, wavelength_list[0] will always be OD600, go through rest
            e.g. for wavelength in wavelength_list[1:], plot mean_wavelength, wavelength/wavelength_list[0]
"""

# ====================================================================================================

from contextlib import nullcontext
import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.backends.backend_pdf import PdfPages

from functions.readouts import order_readouts_by_od
from .plot_labels import configured_x_label_fields, format_fold_change_value, frame_x_labels


from .plotting_functions import (
    build_color_mapping,
    build_bar_style_dict,
    build_legend_handles,
    bar_palette_from_styles,
    resolve_color,
    add_bar_data_labels,
    save_figure_pdf_and_svg,
    sort_controls_first,
)
from .plot_recipes import (
    artist_snapshot,
    condition_recipe_context,
    tag_errorbar_artists,
    tag_new_category_bars,
    tag_new_category_points,
)

def _plot_legend(ax, grouped_subset, config, color_mapping, show_legend: bool) -> None:
    legend_handles = build_legend_handles(ax, grouped_subset, config, color_mapping, plot_kind="bar")

    if show_legend:
        plt.legend(
            handles=legend_handles,
            title=config['bar_plot']['legend'].get('title'),
            loc=config['bar_plot']['legend']['loc'],
            title_fontsize=config['bar_plot']['legend'].get("title_fontsize"),
        )
    else:
        leg = ax.get_legend()
        if leg is not None:
            leg.remove()


def _apply_x_axis_labels(ax, labels, config) -> None:
    show_tick_labels = config["bar_plot"].get("show_xtick_labels", True)
    show_xlabel = config["bar_plot"].get("show_xlabel", True)

    if show_tick_labels:
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=config["bar_plot"]["xtick_rotation"])
    else:
        ax.set_xticks([])
        ax.set_xticklabels([])

    if show_xlabel:
        ax.set_xlabel(config["bar_plot"].get("xlabel"))
    else:
        ax.set_xlabel("")


def _plot_x_labels(frame, config):
    """Return Step 4 labels, with the legacy transformed label as fallback."""
    return frame_x_labels(frame, configured_x_label_fields(config))


def _apply_bar_axes(ax, config, *, apply_ylim: bool = True) -> None:
    """Apply shared bar-plot y-axis scale and optional limits.

    Matplotlib's autoscaling considers bars and error bars but not the text
    annotations created by ``bar_label``. Reserve a small proportional margin
    when limits are automatic so value labels remain legible above the bars.
    """
    bar_config = config["bar_plot"]
    ax.set_yscale(bar_config.get("yaxis", "linear"))

    ylim = bar_config.get("ylim")
    if apply_ylim and ylim is not None and ylim != "auto":
        ax.set_ylim(ylim)
    elif ylim is None or ylim == "auto":
        ax.margins(y=0.10)


def _plot_fold_reference_page(
    *,
    pdf,
    grouped: pd.DataFrame,
    individual: pd.DataFrame,
    config: dict,
    palette: dict,
    color_mapping: dict,
    fold_column: str,
    title: str,
    ylabel: str,
    results_folder: str,
    svg_stem: str,
    page_index: int,
    jitter_value,
    apply_full_axes: bool,
) -> int:
    """Plot one reference-fold page when a reference sample exists."""

    if (
        fold_column not in grouped.columns
        or fold_column not in individual.columns
        or not grouped[fold_column].notna().any()
    ):
        return page_index

    plt.figure(figsize=(16, 8))
    ax = plt.gca()
    condition_ids = tuple(str(value) for value in grouped["unique_label"].tolist())
    artists_before = artist_snapshot(ax)
    sns.barplot(
        data=grouped,
        x="unique_label",
        y=fold_column,
        hue="unique_label",
        width=config["bar_plot"]["bar_width"],
        errorbar=None,
        palette=palette,
        order=condition_ids,
        hue_order=condition_ids,
        legend=False,
    )
    tag_new_category_bars(ax, artists_before, condition_ids)
    add_bar_data_labels(ax, config, fmt=format_fold_change_value)
    artists_before = artist_snapshot(ax)
    sns.stripplot(
        data=individual[individual["unique_label"] != "Blank"],
        x="unique_label",
        y=fold_column,
        color="black",
        size=config["bar_plot"]["ind_data_points"]["size"],
        jitter=jitter_value,
        dodge=False,
        alpha=0.6,
        ax=ax,
    )
    tag_new_category_points(ax, artists_before, condition_ids)
    _plot_legend(ax, grouped, config, color_mapping, show_legend=True)
    _apply_x_axis_labels(ax, _plot_x_labels(grouped, config), config)
    if apply_full_axes:
        _apply_bar_axes(ax, config)
    else:
        ax.set_yscale(config["bar_plot"]["yaxis"])
    plt.title(title, size=config["bar_plot"]["axes_titlesize"])
    if config["bar_plot"].get("show_xlabel", True):
        plt.xlabel(config["bar_plot"].get("xlabel"))
    plt.ylabel(ylabel)
    plt.tight_layout()
    save_figure_pdf_and_svg(
        pdf,
        results_folder,
        svg_stem,
        page_index,
        recipe_context=config.get("_plot_recipe_context"),
    )
    plt.close()
    return page_index + 1


def plot_bar_graph(
                   grouped: pd.DataFrame,
                   final_combined_df: pd.DataFrame, 
                   experiment_path: str,
                   wavelength_list: list,
                   norm_string: list,
                   config) ->                           None:
    
    #%% Plotting Setup
    wavelength_list = order_readouts_by_od(wavelength_list)
    
    config = dict(config)
    # Drop Blank conditions from plotting
    grouped = grouped[grouped['condition_reporter'].str.lower() != 'blank'].copy()
    final_combined_df = final_combined_df[final_combined_df['condition_reporter'].str.lower() != 'blank'].copy()
    grouped = sort_controls_first(grouped, config)
    final_combined_df = sort_controls_first(final_combined_df, config)
    config["_plot_recipe_context"] = condition_recipe_context(
        grouped,
        plot_family="bar",
        x_label_fields=configured_x_label_fields(config),
        recompute_controls={
            "normalization": "df_transform",
            "aggregation": "df_transform",
        },
    )
    
    
    # Close all open plots
    plt.close('all')
    
    
    # Set Seaborn style
    sns.set(style="whitegrid")
    
    
    # Set larger font sizes
    plt.rcParams.update({
        'axes.titlesize': config['bar_plot']['axes_titlesize'],
        'axes.labelsize': config['bar_plot']['axes_labelsize'],
        'legend.fontsize': config['bar_plot']['legend_fontsize'],
        'xtick.labelsize': config['bar_plot']['xtick_labelsize'],
        'ytick.labelsize': config['bar_plot']['ytick_labelsize']
    })
    
    
    # ====================================================================================================
    
    # TODO
    # 1) add a line_graph function
    # 2) add color gradient
        # a) check color used (input from .yaml), choose color accordingly (if x y or z, use this hex code)
        # b) calculate how many light conditions, divide max and min between these to create gradient
        
    # ====================================================================================================
    
    

    

    # Create a "Results" folder if it doesn't exist
    results_folder = os.path.join(experiment_path, 'results')
    os.makedirs(results_folder, exist_ok=True)
    output_stem = config.get('output_stem', 'bar_plot')
    pdf_file_path = os.path.join(results_folder, f'{output_stem}.pdf')
    svg_stem = output_stem
    page_index = 1



# ====================================================================================================
# ====================================================================================================

    # Automatize gradient generation
    # if R/G/B -> exp_hue = [low, high]
    # if exp_cond = n -> len(unique_values) == n, unique_values = [low, ..., high]
    # 

    
    # TODO: Add an additional step in which it sees whether there is 1 or 2 inducers. If 2, assign a palette per inducer
    
    #%%
    # ------------------ Color + styles + legend (shared utils) ------------------

    color_mapping, unique_values, required_cols = build_color_mapping(grouped, config)
    bar_style_dict = build_bar_style_dict(color_mapping, config)
    bar_palette = bar_palette_from_styles(bar_style_dict, grouped, config)

    # color_mapping, unique_values = build_color_mapping(grouped, config)
    # # print("COLOR MAPPING:", color_mapping)
    # # print("UNIQUE VALUES:", unique_values)
    # # bar_style_dict    = build_bar_style_dict(grouped, config, color_mapping)
    # bar_style_dict    = build_bar_style_dict(color_mapping, config)
    # bar_palette = bar_palette_from_styles(bar_style_dict, grouped, config)

    
    # print("Palette keys sample:", list(bar_palette.keys())[:3])
    # print("Unique label sample:", grouped['unique_label'].unique()[:3])
    
    
    
    #%%

    # Check count for jitter value
    if max(grouped['count']) > 3:
        jitter_value = True
    else:
        jitter_value = False
    


# ====================================================================================================
# ====================================================================================================
# ====================================================================================================

# ====================================================================================================
# TODO: FIX HASHING, ADD TO LEGEND

        # # Hashing
        # # for patch, label in zip(ax.containers[0], grouped['unique_label']):
        # #     hatch = bar_style_dict[label]['hatch']
        # #     patch.set_hatch(hatch)
        
        # for bar in ax.patches:
        #     # Get the x location of the bar (center of the bar)
        #     x = bar.get_x() + bar.get_width() / 2
        
        #     # Find closest matching tick label
        #     xticks = ax.get_xticks()
        #     xticklabels = [tick.get_text() for tick in ax.get_xticklabels()]
        
        #     # Match x position to tick label
        #     closest_idx = min(range(len(xticks)), key=lambda i: abs(xticks[i] - x))
        #     label = xticklabels[closest_idx]
        
        #     if label in bar_style_dict:
        #         hatch = bar_style_dict[label]['hatch']
        #         bar.set_hatch(hatch)
# ====================================================================================================


    #%% Start saving plots
    pdf_context = (
        PdfPages(pdf_file_path)
        if config.get("_export_pdf", True)
        else nullcontext(None)
    )
    with pdf_context as pdf:

        # ====================================================================================================

        # TODO
        # 3) sort data points according to experimental before plotting
            # a) find a way of grouping controls and experimental separate
        # 4) Add a bar graph for normalized data
        
        # ====================================================================================================
        
        
        
        # ====================================================================================================
        # ====================================================================================================
        
        
        # Wavelength #1 (OD600 or OD700)
        plt.figure(figsize=(16, 8))
        ax = plt.gca()
        condition_ids = tuple(str(value) for value in grouped["unique_label"].tolist())
        
        # Bar Graph
        artists_before = artist_snapshot(ax)
        sns.barplot(
            data =      grouped,
            x =         'unique_label',
            y =         f'mean_{wavelength_list[0]}',
            hue =       'unique_label',
            width =     config['bar_plot']['bar_width'],
            errorbar =  None,  # Do not aggregate
            palette =   bar_palette,
            order =     condition_ids,
            hue_order = condition_ids,
            legend =    False #config['bar_plot']['legend']['value']
        )
        tag_new_category_bars(ax, artists_before, condition_ids)
        
        
        
        # Error Bars
        error_container = plt.errorbar(
            x =         range(len(grouped)),
            y =         grouped[f'mean_{wavelength_list[0]}'],
            yerr =      grouped[f'std_{wavelength_list[0]}'],
            fmt =       'none',
            capsize =   5,
            color =     'black'
            )   
        tag_errorbar_artists(error_container, condition_ids)
        
        # Data Labels
        add_bar_data_labels(ax, config, fmt="%.2f")
        
        
        # Individual Data Points
        artists_before = artist_snapshot(ax)
        sns.stripplot(
            data =      final_combined_df[final_combined_df['unique_label'] != 'Blank'],
            x =         'unique_label',
            y =         wavelength_list[0],
            color =     'black',
            size =      config['bar_plot']['ind_data_points']['size'],
            jitter =    jitter_value,
            dodge =     False,
            alpha =     0.6,
            ax =        ax
        )
        tag_new_category_points(ax, artists_before, condition_ids)
        
        # Legend
        legend_handles = build_legend_handles(ax, grouped, config, color_mapping, plot_kind="bar")

        if config['bar_plot']['legend']['value']:
            plt.legend(
                handles =   legend_handles,
                title =     config['bar_plot']['legend'].get('title'), 
                loc =       config['bar_plot']['legend']['loc'],
                title_fontsize=config['bar_plot']['legend'].get("title_fontsize"),
            )
        else:
            leg = ax.get_legend()
            if leg is not None:
                leg.remove()
            
        # Figure Customizations
        _apply_x_axis_labels(ax, _plot_x_labels(grouped, config), config)
        _apply_bar_axes(ax, config, apply_ylim=False)

        plt.title(f'{wavelength_list[0]} per Condition',
                  size = config['bar_plot']['axes_titlesize'])
        
        if config['bar_plot'].get('show_xlabel', True):
            plt.xlabel(config['bar_plot'].get('xlabel'))
        #plt.ylabel(config['bar_plot']['ylabel_wl'][0])
        
        plt.ylabel(wavelength_list[0])
        
        plt.tight_layout()
        
        save_figure_pdf_and_svg(
            pdf,
            results_folder,
            svg_stem,
            page_index,
            recipe_context=config.get("_plot_recipe_context"),
        )
        page_index += 1
        plt.close()

        if len(wavelength_list) == 1:
            print(
                "Single-wavelength bar run: skipped reporter-normalized and "
                "reference-fold pages."
            )
            return


        # ====================================================================================================
        # ====================================================================================================

        # Control comparison plots:
        # show the negative/positive control conditions together, grouped by host.
        control_grouped = grouped[grouped["control"].isin(["negative", "positive"])].copy()
        control_final_combined_df = final_combined_df[
            final_combined_df["control"].isin(["negative", "positive"])
        ].copy()

        # ====================================================================================================
        
        # TODO: wrap following plots in for loop for each wavelength
        # for i, wavelength in enumerate(wavelength_list):   
        
        
        # Wavelength #2
        plt.figure(figsize=(16, 8))
        ax = plt.gca()
        
        # Bar Plot
        artists_before = artist_snapshot(ax)
        sns.barplot(
            data =      grouped,
            x =         'unique_label',
            y =         f'mean_{wavelength_list[1]}',
            hue =       'unique_label',
            width =     config['bar_plot']['bar_width'],
            errorbar =  None,  # Do not aggregate
            palette =   bar_palette,
            order =     condition_ids,
            hue_order = condition_ids,
            legend =    False #config['bar_plot']['legend']['value']
            )
        tag_new_category_bars(ax, artists_before, condition_ids)
        
        # Error Bars
        error_container = plt.errorbar(
            x =         range(len(grouped)),
            y =         grouped[f'mean_{wavelength_list[1]}'],
            yerr =      grouped[f'std_{wavelength_list[1]}'],
            fmt =       'none',
            capsize =   5,
            color =     'black'
            )
        tag_errorbar_artists(error_container, condition_ids)

        
        # Data Labels
        add_bar_data_labels(ax, config, fmt="%.2f")
        
        # Individual Data Points
        artists_before = artist_snapshot(ax)
        sns.stripplot(
            data =      final_combined_df[final_combined_df['unique_label'] != 'Blank'],
            x =         'unique_label',
            y =         wavelength_list[1],
            color =     'black',
            size =      config['bar_plot']['ind_data_points']['size'],
            jitter =    jitter_value,
            dodge =     False,
            alpha =     0.6,
            ax =        ax
        )
        tag_new_category_points(ax, artists_before, condition_ids)
        
        # Legend
        legend_handles = build_legend_handles(ax, grouped, config, color_mapping, plot_kind="bar")

        if config['bar_plot']['legend']['value']:
            plt.legend(
                handles =   legend_handles,
                title =     config['bar_plot']['legend'].get('title'), 
                loc =       config['bar_plot']['legend']['loc'],
                title_fontsize=config['bar_plot']['legend'].get("title_fontsize"),
            )
        else:
            leg = ax.get_legend()
            if leg is not None:
                leg.remove()
            
        # Figure Customizations
        _apply_x_axis_labels(ax, _plot_x_labels(grouped, config), config)
        _apply_bar_axes(ax, config)

        plt.title(f'{wavelength_list[1]} per Condition', size = config['bar_plot']['axes_titlesize'])
        if config['bar_plot'].get('show_xlabel', True):
            plt.xlabel(config['bar_plot'].get('xlabel'))
        #plt.ylabel(config['bar_plot']['ylabel_wl'][1])
        plt.ylabel(f'{wavelength_list[1]}')
        plt.tight_layout()
        
        save_figure_pdf_and_svg(
            pdf,
            results_folder,
            svg_stem,
            page_index,
            recipe_context=config.get("_plot_recipe_context"),
        )
        page_index += 1
        plt.close()
        
        
        # ====================================================================================================
        # ====================================================================================================
        
        
        # Normalized Wavelength #2 (WL1 / OD600 or / OD700)
        plt.figure(figsize=(16, 8))  
        ax = plt.gca()


        # Bar Plot
        artists_before = artist_snapshot(ax)
        sns.barplot(
            data =          grouped,
            x =             'unique_label',
            y =             f'mean_{norm_string[0]}',
            hue =           'unique_label',
            width =         config['bar_plot']['bar_width'],
            errorbar =      None, #Do not aggregate
            palette =       bar_palette,
            order =         condition_ids,
            hue_order =     condition_ids,
            legend =        False #config['bar_plot']['legend']['value']
        )
        tag_new_category_bars(ax, artists_before, condition_ids)

        # Error Bars
        error_container = plt.errorbar(
            x =         range(len(grouped)),
            y =         grouped[f'mean_{norm_string[0]}'],
            yerr =      grouped[f'std_{norm_string[0]}'],
            fmt =       'none',
            capsize =   5,
            color =     'black'
            )
        tag_errorbar_artists(error_container, condition_ids)
        
        # Data Labels
        add_bar_data_labels(ax, config, fmt="%.2f")
        
        # Individual Data Points
        artists_before = artist_snapshot(ax)
        sns.stripplot(
            data =      final_combined_df[final_combined_df['unique_label'] != 'Blank'],
            x =         'unique_label',
            y =         norm_string[0],
            color =     'black',
            size =      config['bar_plot']['ind_data_points']['size'],
            jitter =    jitter_value,
            dodge =     False,
            alpha =     0.6,
            ax =        ax
        )
        tag_new_category_points(ax, artists_before, condition_ids)
        
        # Legend
        legend_handles = build_legend_handles(ax, grouped, config, color_mapping, plot_kind="bar")

        if config['bar_plot']['legend']['value']:
            plt.legend(
                handles =   legend_handles,
                title =     config['bar_plot']['legend'].get('title'), 
                loc =       config['bar_plot']['legend']['loc'],
                title_fontsize=config['bar_plot']['legend'].get("title_fontsize"),
            )
        else:
            leg = ax.get_legend()
            if leg is not None:
                leg.remove()
            
        # Figure Customizations
        _apply_x_axis_labels(ax, _plot_x_labels(grouped, config), config)
        _apply_bar_axes(ax, config)
       
        plt.title(f'{norm_string[0]} per Condition', size = config['bar_plot']['axes_titlesize'])
        if config['bar_plot'].get('show_xlabel', True):
            plt.xlabel(config['bar_plot'].get('xlabel'))
        plt.ylabel(norm_string[0])
        
        plt.tight_layout()

        save_figure_pdf_and_svg(
            pdf,
            results_folder,
            svg_stem,
            page_index,
            recipe_context=config.get("_plot_recipe_context"),
        )
        page_index += 1
        plt.close()
        

        # ====================================================================================================
        # ====================================================================================================
        
        
        page_index = _plot_fold_reference_page(
            pdf=pdf,
            grouped=grouped,
            individual=final_combined_df,
            config=config,
            palette=bar_palette,
            color_mapping=color_mapping,
            fold_column=f"mean_{norm_string[0]} - fold/ref",
            title=f"{wavelength_list[1]} Fold Change per Condition",
            ylabel=(
                f"{wavelength_list[1]} Fold Change "
                "(Relative to Negative Control)"
            ),
            results_folder=results_folder,
            svg_stem=svg_stem,
            page_index=page_index,
            jitter_value=jitter_value,
            apply_full_axes=True,
        )
        
        
    print(f"✅ Bar graphs saved to: {pdf_file_path}")
