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

import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.backends.backend_pdf import PdfPages


from .plotting_functions import (
    build_color_mapping,
    build_bar_style_dict,
    build_legend_handles,
    bar_palette_from_styles,
    resolve_color,
    add_bar_data_labels,
    save_figure_pdf_and_svg,
    sort_controls_first,
    sort_control_comparison_rows,
    resolve_control_subsets,
)


EXPERIMENTAL_HOST_CONDITION_MAP = {
    "pBbS5a-Cre": "MG1655 WT",
    "pBbS[Tac]a-Cre": "Marionette_Wild",
}


def _resolve_host_condition(df_cr: pd.DataFrame) -> str | None:
    """
    Resolve the host condition for a grouped condition row.

    We prefer explicit strain/host metadata if it exists later, but for the
    current dataset we fall back to a small reporter-to-host mapping.
    """
    for host_col in ("host_condition", "Host Condition", "strain", "Strain"):
        if host_col in df_cr.columns:
            host_values = (
                df_cr[host_col]
                .dropna()
                .astype(str)
                .str.strip()
            )
            host_values = host_values[host_values != ""].unique().tolist()
            if host_values:
                return host_values[0]

    if "condition" not in df_cr.columns or df_cr.empty:
        return None

    base_condition = str(df_cr["condition"].iloc[0]).strip()
    if not base_condition:
        return None

    # If the condition itself is already a host condition, use it directly.
    if base_condition in ("MG1655 WT", "Marionette_Wild"):
        return base_condition

    return EXPERIMENTAL_HOST_CONDITION_MAP.get(base_condition, base_condition)


def _plot_legend(ax, grouped_subset, config, color_mapping, show_legend: bool) -> None:
    legend_handles = build_legend_handles(ax, grouped_subset, config, color_mapping, plot_kind="bar")

    if show_legend:
        plt.legend(
            handles=legend_handles,
            title=config['bar_plot']['legend'].get('title'),
            loc=config['bar_plot']['legend']['loc'],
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


def _apply_bar_axes(ax, config, *, apply_ylim: bool = True) -> None:
    """Apply shared bar-plot y-axis scale and optional limits."""
    bar_config = config["bar_plot"]
    ax.set_yscale(bar_config.get("yaxis", "linear"))

    ylim = bar_config.get("ylim")
    if apply_ylim and ylim is not None and ylim != "auto":
        ax.set_ylim(ylim)


def plot_bar_graph(
                   grouped: pd.DataFrame,
                   final_combined_df: pd.DataFrame, 
                   experiment_path: str,
                   wavelength_list: list,
                   norm_string: list,
                   config) ->                           None:
    
    #%% Plotting Setup
    
    # Drop Blank conditions from plotting
    grouped = grouped[grouped['condition_reporter'].str.lower() != 'blank'].copy()
    final_combined_df = final_combined_df[final_combined_df['condition_reporter'].str.lower() != 'blank'].copy()
    grouped = sort_controls_first(grouped, config)
    final_combined_df = sort_controls_first(final_combined_df, config)
    
    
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
    with PdfPages(pdf_file_path) as pdf:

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
        
        # Bar Graph
        sns.barplot(
            data =      grouped,
            x =         'unique_label',
            y =         f'mean_{wavelength_list[0]}',
            hue =       'unique_label',
            width =     config['bar_plot']['bar_width'],
            errorbar =  None,  # Do not aggregate
            palette =   bar_palette,
            legend =    False #config['bar_plot']['legend']['value']
        )
        
        
        
        # Error Bars
        plt.errorbar(
            x =         range(len(grouped)),
            y =         grouped[f'mean_{wavelength_list[0]}'],
            yerr =      grouped[f'std_{wavelength_list[0]}'],
            fmt =       'none',
            capsize =   5,
            color =     'black'
            )   
        
        # Data Labels
        add_bar_data_labels(ax, config, fmt="%.2f")
        
        
        # Individual Data Points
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
        
        # Legend
        legend_handles = build_legend_handles(ax, grouped, config, color_mapping, plot_kind="bar")

        if config['bar_plot']['legend']['value']:
            plt.legend(
                handles =   legend_handles,
                title =     config['bar_plot']['legend'].get('title'), 
                loc =       config['bar_plot']['legend']['loc'],
            )
        else:
            leg = ax.get_legend()
            if leg is not None:
                leg.remove()
            
        # Figure Customizations
        _apply_x_axis_labels(ax, grouped['plotting_label'], config)
        _apply_bar_axes(ax, config, apply_ylim=False)

        plt.title(f'{wavelength_list[0]} per Condition',
                  size = config['bar_plot']['axes_titlesize'])
        
        if config['bar_plot'].get('show_xlabel', True):
            plt.xlabel(config['bar_plot'].get('xlabel'))
        #plt.ylabel(config['bar_plot']['ylabel_wl'][0])
        
        plt.ylabel(wavelength_list[0])
        
        plt.tight_layout()
        
        save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
        page_index += 1
        plt.close()


        # ====================================================================================================
        # ====================================================================================================

        # Control comparison plots:
        # show the negative/positive control conditions together, grouped by host.
        control_grouped = grouped[grouped["control"].isin(["negative", "positive"])].copy()
        control_final_combined_df = final_combined_df[
            final_combined_df["control"].isin(["negative", "positive"])
        ].copy()

        if not control_grouped.empty:
            control_grouped = sort_control_comparison_rows(control_grouped)
            control_final_combined_df = sort_control_comparison_rows(control_final_combined_df)

            control_color_mapping, _, _ = build_color_mapping(control_grouped, config)
            control_bar_style_dict = build_bar_style_dict(control_color_mapping, config)
            control_bar_palette = bar_palette_from_styles(
                control_bar_style_dict, control_grouped, config
            )

            # Wavelength #1 control comparison
            plt.figure(figsize=(16, 8))
            ax = plt.gca()

            sns.barplot(
                data=control_grouped,
                x="unique_label",
                y=f"mean_{wavelength_list[0]}",
                hue="unique_label",
                width=config["bar_plot"]["bar_width"],
                errorbar=None,
                palette=control_bar_palette,
                legend=False,
            )

            plt.errorbar(
                x=range(len(control_grouped)),
                y=control_grouped[f"mean_{wavelength_list[0]}"],
                yerr=control_grouped[f"std_{wavelength_list[0]}"],
                fmt="none",
                capsize=5,
                color="black",
            )

            add_bar_data_labels(ax, config, fmt="%.2f")

            sns.stripplot(
                data=control_final_combined_df[control_final_combined_df["unique_label"] != "Blank"],
                x="unique_label",
                y=wavelength_list[0],
                color="black",
                size=config["bar_plot"]["ind_data_points"]["size"],
                jitter=jitter_value,
                dodge=False,
                alpha=0.6,
                ax=ax,
            )

            _plot_legend(ax, control_grouped, config, control_color_mapping, show_legend=True)

            _apply_x_axis_labels(ax, control_grouped["plotting_label"], config)
            plt.title(
                f'{wavelength_list[0]} Control Conditions',
                size=config["bar_plot"]["axes_titlesize"],
            )
            if config["bar_plot"].get("show_xlabel", True):
                plt.xlabel(config["bar_plot"].get("xlabel"))
            plt.ylabel(f"{wavelength_list[0]}")
            plt.tight_layout()

            save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
            page_index += 1
            plt.close()

            # Wavelength #2 control comparison
            plt.figure(figsize=(16, 8))
            ax = plt.gca()

            sns.barplot(
                data=control_grouped,
                x="unique_label",
                y=f"mean_{wavelength_list[1]}",
                hue="unique_label",
                width=config["bar_plot"]["bar_width"],
                errorbar=None,
                palette=control_bar_palette,
                legend=False,
            )

            plt.errorbar(
                x=range(len(control_grouped)),
                y=control_grouped[f"mean_{wavelength_list[1]}"],
                yerr=control_grouped[f"std_{wavelength_list[1]}"],
                fmt="none",
                capsize=5,
                color="black",
            )

            add_bar_data_labels(ax, config, fmt="%.2f")

            sns.stripplot(
                data=control_final_combined_df[control_final_combined_df["unique_label"] != "Blank"],
                x="unique_label",
                y=wavelength_list[1],
                color="black",
                size=config["bar_plot"]["ind_data_points"]["size"],
                jitter=jitter_value,
                dodge=False,
                alpha=0.6,
                ax=ax,
            )

            _plot_legend(ax, control_grouped, config, control_color_mapping, show_legend=True)

            _apply_x_axis_labels(ax, control_grouped["plotting_label"], config)
            ax.set_yscale(config["bar_plot"]["yaxis"])
            plt.title(
                f'{wavelength_list[1]} Control Conditions',
                size=config["bar_plot"]["axes_titlesize"],
            )
            if config["bar_plot"].get("show_xlabel", True):
                plt.xlabel(config["bar_plot"].get("xlabel"))
            plt.ylabel(f"{wavelength_list[1]}")
            plt.tight_layout()

            save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
            page_index += 1
            plt.close()

            # Normalized control comparison
            plt.figure(figsize=(16, 8))
            ax = plt.gca()

            sns.barplot(
                data=control_grouped,
                x="unique_label",
                y=f"mean_{norm_string[0]}",
                hue="unique_label",
                width=config["bar_plot"]["bar_width"],
                errorbar=None,
                palette=control_bar_palette,
                legend=False,
            )

            plt.errorbar(
                x=range(len(control_grouped)),
                y=control_grouped[f"mean_{norm_string[0]}"],
                yerr=control_grouped[f"std_{norm_string[0]}"],
                fmt="none",
                capsize=5,
                color="black",
            )

            add_bar_data_labels(ax, config, fmt="%.2f")

            sns.stripplot(
                data=control_final_combined_df[control_final_combined_df["unique_label"] != "Blank"],
                x="unique_label",
                y=norm_string[0],
                color="black",
                size=config["bar_plot"]["ind_data_points"]["size"],
                jitter=jitter_value,
                dodge=False,
                alpha=0.6,
                ax=ax,
            )

            _plot_legend(ax, control_grouped, config, control_color_mapping, show_legend=True)

            _apply_x_axis_labels(ax, control_grouped["plotting_label"], config)
            ax.set_yscale(config["bar_plot"]["yaxis"])
            plt.title(
                f'{norm_string[0]} Control Conditions',
                size=config["bar_plot"]["axes_titlesize"],
            )
            if config["bar_plot"].get("show_xlabel", True):
                plt.xlabel(config["bar_plot"].get("xlabel"))
            plt.ylabel(norm_string[0])
            plt.tight_layout()

            save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
            page_index += 1
            plt.close()

            # Fold-change control comparison
            plt.figure(figsize=(16, 8))
            ax = plt.gca()

            sns.barplot(
                data=control_grouped,
                x="unique_label",
                y=f"mean_{norm_string[0]} - fold/ref",
                hue="unique_label",
                width=config["bar_plot"]["bar_width"],
                errorbar=None,
                palette=control_bar_palette,
                legend=False,
            )

            add_bar_data_labels(ax, config, fmt="%.2f")

            sns.stripplot(
                data=control_final_combined_df[control_final_combined_df["unique_label"] != "Blank"],
                x="unique_label",
                y=f"mean_{norm_string[0]} - fold/ref",
                color="black",
                size=config["bar_plot"]["ind_data_points"]["size"],
                jitter=jitter_value,
                dodge=False,
                alpha=0.6,
                ax=ax,
            )

            _plot_legend(ax, control_grouped, config, control_color_mapping, show_legend=True)

            _apply_x_axis_labels(ax, control_grouped["plotting_label"], config)
            ax.set_yscale(config["bar_plot"]["yaxis"])
            plt.title(
                f'{wavelength_list[1]} Fold Change Control Conditions',
                size=config["bar_plot"]["axes_titlesize"],
            )
            if config["bar_plot"].get("show_xlabel", True):
                plt.xlabel(config["bar_plot"].get("xlabel"))
            plt.ylabel(f'{wavelength_list[1]} Fold Change (Relative to Negative Control)')
            plt.tight_layout()

            save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
            page_index += 1
            plt.close()


        # ====================================================================================================
        # ====================================================================================================
        
        # TODO: wrap following plots in for loop for each wavelength
        # for i, wavelength in enumerate(wavelength_list):   
        
        
        # Wavelength #2
        plt.figure(figsize=(16, 8))
        ax = plt.gca()
        
        # Bar Plot
        sns.barplot(
            data =      grouped,
            x =         'unique_label',
            y =         f'mean_{wavelength_list[1]}',
            hue =       'unique_label',
            width =     config['bar_plot']['bar_width'],
            errorbar =  None,  # Do not aggregate
            palette =   bar_palette,
            legend =    False #config['bar_plot']['legend']['value']
            )
        
        # Error Bars
        plt.errorbar(
            x =         range(len(grouped)),
            y =         grouped[f'mean_{wavelength_list[1]}'],
            yerr =      grouped[f'std_{wavelength_list[1]}'],
            fmt =       'none',
            capsize =   5,
            color =     'black'
            )

        
        # Data Labels
        add_bar_data_labels(ax, config, fmt="%.2f")
        
        # Individual Data Points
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
        
        # Legend
        legend_handles = build_legend_handles(ax, grouped, config, color_mapping, plot_kind="bar")

        if config['bar_plot']['legend']['value']:
            plt.legend(
                handles =   legend_handles,
                title =     config['bar_plot']['legend'].get('title'), 
                loc =       config['bar_plot']['legend']['loc'],
            )
        else:
            leg = ax.get_legend()
            if leg is not None:
                leg.remove()
            
        # Figure Customizations
        _apply_x_axis_labels(ax, grouped['plotting_label'], config)
        _apply_bar_axes(ax, config)

        plt.title(f'{wavelength_list[1]} per Condition', size = config['bar_plot']['axes_titlesize'])
        if config['bar_plot'].get('show_xlabel', True):
            plt.xlabel(config['bar_plot'].get('xlabel'))
        #plt.ylabel(config['bar_plot']['ylabel_wl'][1])
        plt.ylabel(f'{wavelength_list[1]}')
        plt.tight_layout()
        
        save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
        page_index += 1
        plt.close()
        
        
        # ====================================================================================================
        # ====================================================================================================
        
        
        # Normalized Wavelength #2 (WL1 / OD600 or / OD700)
        plt.figure(figsize=(16, 8))  
        ax = plt.gca()


        # Bar Plot
        sns.barplot(
            data =          grouped,
            x =             'unique_label',
            y =             f'mean_{norm_string[0]}',
            hue =           'unique_label',
            width =         config['bar_plot']['bar_width'],
            errorbar =      None, #Do not aggregate
            palette =       bar_palette,
            legend =        False #config['bar_plot']['legend']['value']
        )

        # Error Bars
        plt.errorbar(
            x =         range(len(grouped)),
            y =         grouped[f'mean_{norm_string[0]}'],
            yerr =      grouped[f'std_{norm_string[0]}'],
            fmt =       'none',
            capsize =   5,
            color =     'black'
            )
        
        # Data Labels
        add_bar_data_labels(ax, config, fmt="%.2f")
        
        # Individual Data Points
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
        
        # Legend
        legend_handles = build_legend_handles(ax, grouped, config, color_mapping, plot_kind="bar")

        if config['bar_plot']['legend']['value']:
            plt.legend(
                handles =   legend_handles,
                title =     config['bar_plot']['legend'].get('title'), 
                loc =       config['bar_plot']['legend']['loc'],
            )
        else:
            leg = ax.get_legend()
            if leg is not None:
                leg.remove()
            
        # Figure Customizations
        _apply_x_axis_labels(ax, grouped['plotting_label'], config)
        _apply_bar_axes(ax, config)
       
        plt.title(f'{norm_string[0]} per Condition', size = config['bar_plot']['axes_titlesize'])
        if config['bar_plot'].get('show_xlabel', True):
            plt.xlabel(config['bar_plot'].get('xlabel'))
        plt.ylabel(norm_string[0])
        
        plt.tight_layout()

        save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
        page_index += 1
        plt.close()
        

        # ====================================================================================================
        # ====================================================================================================
        
        
        # Fold-change Wavelength #2 (WL1 / Negative Control)
        plt.figure(figsize=(16, 8))  
        ax = plt.gca()
        
        
        # Bar Plot
        sns.barplot(
            data =          grouped,
            x =             'unique_label',
            y =             f'mean_{norm_string[0]} - fold/ref',
            hue =           'unique_label',
            width =         config['bar_plot']['bar_width'],
            errorbar =      None, #Do not aggregate
            palette =       bar_palette,
            legend =        False #config['bar_plot']['legend']['value']
        )
      

        # # Error Bars
        # plt.errorbar(
        #     x =         range(len(grouped)),
        #     y =         grouped[f'mean_{norm_string[0]} - fold/ref'],
        #     yerr =      grouped[f'std_{norm_string[0]} - fold/ref'],
        #     fmt =       'none',
        #     capsize =   5,
        #     color =     'black'
        #     )
        
        # Data Labels
        add_bar_data_labels(ax, config, fmt="%.2f")
        
        # Individual Data Points
        sns.stripplot(
            data =      final_combined_df[final_combined_df['unique_label'] != 'Blank'],
            x =         'unique_label',
            y =         f'mean_{norm_string[0]} - fold/ref',
            color =     'black',
            size =      config['bar_plot']['ind_data_points']['size'],
            jitter =    jitter_value,
            dodge =     False,
            alpha =     0.6,
            ax =        ax
        )
        
        # Legend
        legend_handles = build_legend_handles(ax, grouped, config, color_mapping, plot_kind="bar")

        if config['bar_plot']['legend']['value']:
            plt.legend(
                handles =   legend_handles,
                title =     config['bar_plot']['legend'].get('title'), 
                loc =       config['bar_plot']['legend']['loc'],
            )
        else:
            leg = ax.get_legend()
            if leg is not None:
                leg.remove()
            
        # Figure Customizations
        _apply_x_axis_labels(ax, grouped['plotting_label'], config)
        _apply_bar_axes(ax, config)
       
        plt.title(f'{wavelength_list[1]} Fold Change per Condition', size = config['bar_plot']['axes_titlesize'])
        if config['bar_plot'].get('show_xlabel', True):
            plt.xlabel(config['bar_plot'].get('xlabel'))
        plt.ylabel(f'{wavelength_list[1]} Fold Change (Relative to Negative Control)')
        plt.tight_layout()

        save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
        page_index += 1
        plt.close()
        
        
        # ====================================================================================================
        # ====================================================================================================       
        
        # ADD FOR LOOP FOR EACH EXPERIMENTAL CONDITION
        
        #%% # Plot for each condition + reporter combination
        for cond_rep, df_cr in grouped.groupby('condition_reporter'):

            host_condition = _resolve_host_condition(df_cr)

            neg_group, pos_group, neg_final, pos_final = resolve_control_subsets(
                grouped,
                final_combined_df,
                host_condition=host_condition,
                exclude_control_reporters=config.get('exclude_control_reporters'),
            )

            rep_final = final_combined_df[final_combined_df['condition_reporter'] == cond_rep]
            
            current_control = df_cr['control'].iloc[0]
                
            
            for i, wavelength in enumerate(wavelength_list):

                if current_control == 'negative':
                    
                    subset = pd.concat(
                                [
                                    df_cr,       # this cond_rep (negative control)
                                    pos_group,   # all positive controls
                                ],
                                ignore_index=True,
                            )
                
                    ind_subset = pd.concat(
                                [
                                    rep_final,   # this cond_rep in final_combined_df
                                    pos_final,   # all positive controls in final_combined_df
                                ],
                                ignore_index=True,
                            ) 
                    
                elif current_control == 'positive':
                    
                    subset = pd.concat(
                                [
                                    neg_group,   # all negative controls
                                    df_cr,       # this cond_rep (positive control)
                                ],
                                ignore_index=True,
                            )
                
                    ind_subset = pd.concat(
                                [
                                    neg_final,   # all negative controls in final_combined_df
                                    rep_final,   # this cond_rep in final_combined_df
                                ],
                                ignore_index=True,
                            )

                else:
                    
                    subset = pd.concat(
                                [
                                    # df_cr,
                                    neg_group,   # all negative controls
                                    pos_group,   # all positive controls
                                    df_cr,       # this experimental reporter
                                ],
                                ignore_index=True,
                            )
                
                    ind_subset = pd.concat(
                                [
                                    # rep_final,
                                    neg_final,   # all negative controls in final_combined_df
                                    pos_final,   # all positive controls in final_combined_df
                                    rep_final,   # this experimental reporter in final_combined_df
                                ],
                                ignore_index=True,
                            )
                    
                    
                
                # subset = pd.DataFrame()
                # #subset = subset._append(grouped[grouped['condition_reporter'] == cond_rep])
                # subset = subset._append(grouped[grouped['control'] == 'negative'])
                # subset = subset._append(grouped[grouped['control'] == 'positive'])
                # subset = subset._append(grouped[grouped['condition_reporter'] == cond_rep])

                # ind_subset = pd.DataFrame()
                # #ind_subset = ind_subset._append(final_combined_df[final_combined_df['condition_reporter'] == cond_rep])
                # ind_subset = ind_subset._append(final_combined_df[final_combined_df['control'] == 'negative'])
                # ind_subset = ind_subset._append(final_combined_df[final_combined_df['control'] == 'positive'])            
                # ind_subset = ind_subset._append(final_combined_df[final_combined_df['condition_reporter'] == cond_rep])
                    
                    
                
                # subset = pd.DataFrame()
                # #subset = subset._append(grouped[grouped['condition_reporter'] == cond_rep])
                # subset = subset._append(grouped[grouped['control'] == 'negative'])
                # subset = subset._append(grouped[grouped['control'] == 'positive'])
                # subset = subset._append(grouped[grouped['condition_reporter'] == cond_rep])

                # ind_subset = pd.DataFrame()
                # #ind_subset = ind_subset._append(final_combined_df[final_combined_df['condition_reporter'] == cond_rep])
                # ind_subset = ind_subset._append(final_combined_df[final_combined_df['control'] == 'negative'])
                # ind_subset = ind_subset._append(final_combined_df[final_combined_df['control'] == 'positive'])            
                # ind_subset = ind_subset._append(final_combined_df[final_combined_df['condition_reporter'] == cond_rep])

                
                # New color_mapping and legend configuration using the subset
                color_mapping, unique_values, required_cols = build_color_mapping(subset, config)
                bar_style_dict = build_bar_style_dict(color_mapping, config)
                bar_palette = bar_palette_from_styles(bar_style_dict, subset, config)
                
                
                if i == 0:
                    
                    # Wavelength #1 (OD600 or OD700)
                    plt.figure(figsize=(16, 8))
                    ax = plt.gca()
                    
                    # Bar Graph
                    sns.barplot(
                        data =      subset,
                        x =         'unique_label',
                        y =         f'mean_{wavelength_list[0]}',
                        hue =       'unique_label',
                        width =     config['bar_plot']['bar_width'],
                        errorbar =  None,  # Do not aggregate
                        palette =   bar_palette,
                        legend =    False #config['bar_plot']['legend']['value']
                    )
                    
                    
                    
                    # Error Bars
                    plt.errorbar(
                        x =         range(len(subset)),
                        y =         subset[f'mean_{wavelength_list[0]}'],
                        yerr =      subset[f'std_{wavelength_list[0]}'],
                        fmt =       'none',
                        capsize =   5,
                        color =     'black'
                        )   
                    
                    # Data Labels
                    add_bar_data_labels(ax, config, fmt="%.2f")
                    
                    
                    # Individual Data Points
                    sns.stripplot(
                        data =      ind_subset[ind_subset['unique_label'] != 'Blank'],
                        x =         'unique_label',
                        y =         wavelength_list[0],
                        color =     'black',
                        size =      config['bar_plot']['ind_data_points']['size'],
                        jitter =    jitter_value,
                        dodge =     False,
                        alpha =     0.6,
                        ax =        ax
                    )
                    
                    # Legend
                    _plot_legend(ax, subset, config, color_mapping, show_legend=True)
                        
                    # Figure Customizations
                    _apply_x_axis_labels(ax, subset['plotting_label'], config)

                    plt.title(f'{cond_rep} - {wavelength_list[0]} per Condition',
                              size = config['bar_plot']['axes_titlesize'])
                    
                    if config['bar_plot'].get('show_xlabel', True):
                        plt.xlabel(config['bar_plot'].get('xlabel'))
                    #plt.ylabel(config['bar_plot']['ylabel_wl'][0])
                    plt.ylabel(f'{wavelength_list[0]}')
                    
                    plt.tight_layout()
                    
                    save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
                    page_index += 1
                    plt.close()
                
                
                # Reporter-specific cases
            
                if i > 0:     
                        
                    # Wavelength #2
                    plt.figure(figsize=(16, 8))
                    ax = plt.gca()

                    
                    
                    # Bar Plot (Reporter)
                    sns.barplot(
                        data =      subset,
                        x =         'unique_label',
                        y =         f'mean_{wavelength}',
                        hue =       'unique_label',
                        width =     config['bar_plot']['bar_width'],
                        errorbar =  None,  # Do not aggregate
                        palette =   bar_palette,
                        legend =    False #config['bar_plot']['legend']['value']
                        )
                    
                    # # TODO: Bar Plot (OD600 or OD700)
                    # sns.barplot(
                    #     data =      subset,
                    #     x =         'plotting_label',
                    #     y =         f'mean_{wavelength}',
                    #     hue =       'unique_label',
                    #     width =     config['bar_plot']['bar_width'],
                    #     errorbar =  None,  # Do not aggregate
                    #     palette =   bar_palette
                    #     )
                    
                    # Error Bars
                    plt.errorbar(
                        x =         range(len(subset)),
                        y =         subset[f'mean_{wavelength}'],
                        yerr =      subset[f'std_{wavelength}'],
                        fmt =       'none',
                        capsize =   5,
                        color =     'black'
                        )
    
                    
                    # Data Labels
                    add_bar_data_labels(ax, config, fmt="%.2f")
                    
                    # Individual Data Points
                    sns.stripplot(
                        data =      ind_subset,
                        x =         'unique_label',
                        y =         wavelength,
                        color =     'black',
                        size =      config['bar_plot']['ind_data_points']['size'],
                        jitter =    jitter_value,
                        dodge =     False,
                        alpha =     0.6,
                        ax =        ax
                    )
                    
                    # Legend
                    _plot_legend(ax, subset, config, color_mapping, show_legend=True)
                        
                    # Figure Customizations
                    _apply_x_axis_labels(ax, subset['plotting_label'], config)
 
                    ax.set_yscale(config['bar_plot']['yaxis'])

                    ax.set_ylim(config['bar_plot'].get('ylim'))

                    plt.title(f"{cond_rep} - {wavelength} per Condition", 
                              size = config['bar_plot']['axes_titlesize'])
                    if config['bar_plot'].get('show_xlabel', True):
                        plt.xlabel(config['bar_plot'].get('xlabel'))
                    #plt.ylabel(config['bar_plot']['ylabel_wl'][i])
                    plt.ylabel(f'{wavelength_list[i]}')
                    plt.tight_layout()
                    
                    save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
                    page_index += 1
                    plt.close()
                    
                    # ====================================================================================================
                    # ====================================================================================================
                    
                    
                    # Normalized Wavelength #2 (WL1 / OD600 or / OD700)
                    plt.figure(figsize=(16, 8))  
                    ax = plt.gca()


                    # Bar Plot
                    sns.barplot(
                        data =          subset,
                        x =             'unique_label',
                        y =             f'mean_{norm_string[0]}',
                        hue =           'unique_label',
                        width =         config['bar_plot']['bar_width'],
                        errorbar =      None, #Do not aggregate
                        palette =       bar_palette,
                        legend =        False #config['bar_plot']['legend']['value']
                    )

                    # Error Bars
                    plt.errorbar(
                        x =         range(len(subset)),
                        y =         subset[f'mean_{norm_string[0]}'],
                        yerr =      subset[f'std_{norm_string[0]}'],
                        fmt =       'none',
                        capsize =   5,
                        color =     'black'
                        )
                    
                    # Data Labels
                    add_bar_data_labels(ax, config, fmt="%.2f")
                    
                    # Individual Data Points
                    sns.stripplot(
                        data =      ind_subset[ind_subset['unique_label'] != 'Blank'],
                        x =         'unique_label',
                        y =         norm_string[0],
                        color =     'black',
                        size =      config['bar_plot']['ind_data_points']['size'],
                        jitter =    jitter_value,
                        dodge =     False,
                        alpha =     0.6,
                        ax =        ax
                    )
                    
                    # Legend
                    _plot_legend(ax, subset, config, color_mapping, show_legend=True)
                        
                    # Figure Customizations
                    _apply_x_axis_labels(ax, subset['plotting_label'], config)
                    
                    ax.set_yscale(config['bar_plot']['yaxis'])
                   
                    ax.set_ylim(config['bar_plot'].get('ylim')) 
                   
                    plt.title(f'{cond_rep} - {norm_string[0]} per Condition', size = config['bar_plot']['axes_titlesize'])
                    if config['bar_plot'].get('show_xlabel', True):
                        plt.xlabel(config['bar_plot'].get('xlabel'))
                    plt.ylabel(norm_string[0])
                    
                    plt.tight_layout()

                    save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
                    page_index += 1
                    plt.close()
        
        
    print(f"✅ Bar graphs saved to: {pdf_file_path}")
