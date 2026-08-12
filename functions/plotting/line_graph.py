#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Aug 6 9:18:00 2025

@author: andres

Plotting dataframe into bar graphs, including:
    Mean wavelength for all time points with SD
    Mean OD600/OD700 for all time points with SD
    Normalized Wavelength/(OD600 or OD700) for all time points with SD
    Fold change mean wavelength for all time points with SD
    bar graph of mean wavelength for specified hour
    Add graphing per 'unique_label'
    Repeat mean/norm/fold wavelength for each wavelength
        - Wrap in a for loop, wavelength_list[0] will always be OD600/OD700, go through rest
            e.g. for wavelength in wavelength_list[1:], plot mean_wavelength, wavelength/wavelength_list[0]
"""

# ====================================================================================================

from contextlib import nullcontext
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
)
from .light_overlay import apply_light_overlay


def _wavelength_ylabel(
    config: dict,
    plot_key: str,
    index: int,
    wavelength: str,
) -> str:
    """Resolve an optional legacy wavelength label with a data-name fallback."""

    plot_config = config.get(plot_key, {})
    labels = plot_config.get("ylabel_wl", [])
    if isinstance(labels, list) and index < len(labels) and labels[index]:
        return str(labels[index])
    return str(wavelength)


def _save_line_figure(pdf, results_folder, svg_stem, page_index, ax, config) -> None:
    """Add any configured light schedule before saving a time-series figure."""
    apply_light_overlay(ax, config["line_plot"])
    save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)


def plot_line_graph(
                   grouped: pd.DataFrame,
                   final_combined_df: pd.DataFrame, 
                   experiment_path: str,
                   wavelength_list: list,
                   norm_string: list,
                   config) ->                           None:
    
    #%% Plotting Setup
    
    # Drop Blank conditions from plotting
    grouped = grouped[grouped['condition_reporter'] != 'Blank'].copy()
    final_combined_df = final_combined_df[final_combined_df['condition_reporter'] != 'Blank'].copy()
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
    

    # Create a "Results" folder if it doesn't exist
    results_folder = os.path.join(experiment_path, 'results')
    os.makedirs(results_folder, exist_ok=True)
    output_stem = config.get('output_stem', 'line_graphs')
    pdf_file_path = os.path.join(results_folder, f'{output_stem}.pdf')
    svg_stem = output_stem
    page_index = 1



# ====================================================================================================
# ====================================================================================================

    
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
    # bar_palette       = bar_palette_from_styles(bar_style_dict)
    # #legend_handles    = build_legend_handles(grouped, config, color_mapping)
    
    
    
    # Check count for jitter value
    if max(grouped['count']) > 3:
        jitter_value = True
    else:
        jitter_value = False
        
        
    # # Calculate final timepoint for graphing
    # if config['line_graph_range'] == -1:
    #     line_graph_range = max(grouped['time'])
    # else:
    #     line_graph_range = config['line_graph_range']
        


# ====================================================================================================
# ====================================================================================================
# ====================================================================================================


    # Start saving plots
    pdf_context = (
        PdfPages(pdf_file_path)
        if config.get("_export_pdf", True)
        else nullcontext(None)
    )
    with pdf_context as pdf:

        
        # ====================================================================================================
        # ====================================================================================================
        

        #%% # Plot for all condition + reporter combination

        for i, wavelength in enumerate(wavelength_list):
        
            if i == 0: 
                
                # Mean Wavelength #1 (OD600 or OD700)
                plt.figure(figsize=(16, 8))
                ax = plt.gca()

                for unique_label in grouped['unique_label'].unique():
                    
                    subset = grouped[grouped['unique_label'] == unique_label]
    
    
                    # Calculate final timepoint for graphing
                    if config['line_graph_range'] == -1:
                        # last position (integer)
                        pos = len(subset) - 1
                    else:
                        # find the first row where Time matches the requested value
                        mask = (subset['time'] == config['line_graph_range'])
                        if not mask.any():
                            # find nearest time:
                            pos = (subset['time'].sub(config['line_graph_range']).abs().to_numpy().argmin())
                        else:
                            # integer position of the first match
                            pos = mask.to_numpy().nonzero()[0][0]
                    
                    # slice up to and including that row
                    subset = subset.iloc[:pos+1]
                    
                    
                    # Timeline Graph
                    sns.lineplot(
                        data =      subset,
                        x =         'time',
                        y =         f'mean_{wavelength}',
                        marker =    config['line_plot']['marker'],
                        linestyle = config['line_plot']['style'],
                        hue =       'unique_label',
                        palette =   bar_palette,
                        legend =    config['line_plot']['legend']['value']
                    )
                    plt.fill_between(
                                    subset['time'],
                                    subset[f'mean_{wavelength}'] - subset[f'std_{wavelength}'],
                                    subset[f'mean_{wavelength}'] + subset[f'std_{wavelength}'],
                        alpha =     config['line_plot']['fill']['alpha'])
                
                # TODO: overlay controllers
                
                
                # # Legend
                legend_handles = build_legend_handles(ax, grouped, config, color_mapping, plot_kind="line")

                if config['line_plot']['legend']['value']:
                    plt.legend(
                        handles=legend_handles,
                        title=config['line_plot']['legend']['title'],
                        loc=config['line_plot']['legend']['loc'],
                    )
                else:
                    leg = ax.get_legend()
                    if leg is not None:
                        leg.remove()

        
                # Figure Customizations
                
                # # Shift x-ticks
                # if config['line_plot']['xtick_shift'] != 0:
                    
                #     xtick_shift = (subset['time'] - config['line_plot']['xtick_shift']).reset_index(drop=True)
                    
                #     xtick_range = np.linspace(
                #                     start = xtick_shift.iloc[0],
                #                     stop  = xtick_shift.iloc[-1],
                #                     num   = config['line_plot']['xtick_size']).tolist()
                #     ax.set_xticks(xtick_shift)
                #     ax.set_xticklabels(xtick_range, rotation=config['bar_plot']['xtick_rotation'])
        

                
                # Figure Customizations

                plt.title(f'{wavelength} per Condition', size = config['line_plot']['axes_titlesize'])
                plt.xlabel(config['line_plot']['xlabel'])
                plt.ylabel(
                    _wavelength_ylabel(
                        config,
                        "line_plot",
                        i,
                        wavelength,
                    )
                )
                plt.tight_layout()
                
                _save_line_figure(pdf, results_folder, svg_stem, page_index, ax, config)
                page_index += 1
                plt.close()
        
        # ====================================================================================================
        # ====================================================================================================
        
        #%% Reporter-specific cases
        
            if i > 0:
            
                    
                #%% Mean Wavelength (Reporters)
                plt.figure(figsize=(16, 8))
                ax = plt.gca()
                
                for unique_label in grouped['unique_label'].unique():
                    
                    subset = grouped[grouped['unique_label'] == unique_label]

                    # Calculate final timepoint for graphing
                    if config['line_graph_range'] == -1:
                        # last position (integer)
                        pos = len(subset) - 1
                    else:
                        # find the first row where Time matches the requested value
                        mask = (subset['time'] == config['line_graph_range'])
                        if not mask.any():
                            # handle "not found" gracefully (choose one):
                            # 1) fallback to last:
                            # pos = len(subset) - 1
                            # 2) OR find nearest time:
                            pos = (subset['time'].sub(config['line_graph_range']).abs().to_numpy().argmin())
                        else:
                            # integer position of the first match
                            pos = mask.to_numpy().nonzero()[0][0]
                    
                    # slice up to and including that row
                    subset = subset.iloc[:pos+1]
                    
                    # Timeline Graph
                    sns.lineplot(
                        data =      subset,
                        x =         'time',
                        y =         f'mean_{wavelength}',
                        marker =    config['line_plot']['marker'],
                        linestyle = config['line_plot']['style'],
                        hue =       'unique_label',
                        palette =   bar_palette,
                        legend =    config['line_plot']['legend']['value']
                    )
                    plt.fill_between(
                                    subset['time'],
                                    subset[f'mean_{wavelength}'] - subset[f'std_{wavelength}'],
                                    subset[f'mean_{wavelength}'] + subset[f'std_{wavelength}'],
                        alpha =     config['line_plot']['fill']['alpha'])
                
                # TODO: overlay controllers

                # # Legend
                legend_handles = build_legend_handles(ax, subset, config, color_mapping, plot_kind="line")

                if config['line_plot']['legend']['value']:
                    plt.legend(
                        handles=legend_handles,
                        title=config['line_plot']['legend']['title'],
                        loc=config['line_plot']['legend']['loc'],
                    )
                else:
                    leg = ax.get_legend()
                    if leg is not None:
                        leg.remove()
                    
                
                

                # Figure Customizations
                # ax.set_xticks(range(len(grouped)))
                # ax.set_xticklabels(grouped['plotting_label'], rotation=config['bar_plot']['xtick_rotation'])
        
 
                ax.set_yscale(config['bar_plot']['yaxis'])
        
                plt.title(f'{wavelength} per Condition', size = config['line_plot']['axes_titlesize'])
                plt.xlabel(config['line_plot']['xlabel'])
                plt.ylabel(
                    _wavelength_ylabel(
                        config,
                        "line_plot",
                        i,
                        wavelength,
                    )
                )
                plt.tight_layout()
                
                _save_line_figure(pdf, results_folder, svg_stem, page_index, ax, config)
                page_index += 1
                plt.close()
                
                # ====================================================================================================
                # ====================================================================================================
                
                #%% Normalized Wavelength (Reporters / OD600 or / OD700)
                plt.figure(figsize=(16, 8))
                ax = plt.gca()
                
                for unique_label in grouped['unique_label'].unique():
                    
                    subset = grouped[grouped['unique_label'] == unique_label]


                    # Calculate final timepoint for graphing
                    if config['line_graph_range'] == -1:
                        # last position (integer)
                        pos = len(subset) - 1
                    else:
                        # find the first row where Time matches the requested value
                        mask = (subset['time'] == config['line_graph_range'])
                        if not mask.any():
                            # handle "not found" gracefully (choose one):
                            # 1) fallback to last:
                            # pos = len(subset) - 1
                            # 2) OR find nearest time:
                            pos = (subset['time'].sub(config['line_graph_range']).abs().to_numpy().argmin())
                        else:
                            # integer position of the first match
                            pos = mask.to_numpy().nonzero()[0][0]
                    
                    # slice up to and including that row
                    subset = subset.iloc[:pos+1]
                    
                    # Timeline Graph
                    sns.lineplot(
                        data =      subset,
                        x =         'time',
                        y =         f'mean_{norm_string[i-1]}',
                        marker =    config['line_plot']['marker'],
                        linestyle = config['line_plot']['style'],
                        hue =       'unique_label',
                        palette =   bar_palette,
                        legend =    config['line_plot']['legend']['value']
                    )
                    plt.fill_between(
                                    subset['time'],
                                    subset[f'mean_{norm_string[i-1]}'] - subset[f'std_{norm_string[i-1]}'],
                                    subset[f'mean_{norm_string[i-1]}'] + subset[f'std_{norm_string[i-1]}'],
                        alpha =     config['line_plot']['fill']['alpha'])
                
                # TODO: overlay controllers

                # # Legend
                legend_handles = build_legend_handles(ax, subset, config, color_mapping, plot_kind="line")

                if config['line_plot']['legend']['value']:
                    plt.legend(
                        handles=legend_handles,
                        title=config['line_plot']['legend']['title'],
                        loc=config['line_plot']['legend']['loc'],
                    )
                else:
                    leg = ax.get_legend()
                    if leg is not None:
                        leg.remove()


                # Figure Customizations
                # ax.set_xticks(range(len(grouped)))
                # ax.set_xticklabels(grouped['plotting_label'], rotation=config['bar_plot']['xtick_rotation'])
        

        
                plt.title(f'{norm_string[i-1]} per Condition', size = config['line_plot']['axes_titlesize'])
                plt.xlabel(config['line_plot']['xlabel'])
                plt.ylabel(f'{norm_string[i-1]}')
                plt.tight_layout()
                
                _save_line_figure(pdf, results_folder, svg_stem, page_index, ax, config)
                page_index += 1
                plt.close()
                
                # ====================================================================================================
                # ====================================================================================================
                
                #%% Fold-change Wavelength (Reporters / Negative Control)
                plt.figure(figsize=(16, 8))
                ax = plt.gca()
                
                for unique_label in grouped['unique_label'].unique():
                    
                    subset = grouped[grouped['unique_label'] == unique_label]
                    
                    # Calculate final timepoint for graphing
                    if config['line_graph_range'] == -1:
                        # last position (integer)
                        pos = len(subset) - 1
                    else:
                        # find the first row where Time matches the requested value
                        mask = (subset['time'] == config['line_graph_range'])
                        if not mask.any():
                            # handle "not found" gracefully (choose one):
                            # 1) fallback to last:
                            # pos = len(subset) - 1
                            # 2) OR find nearest time:
                            pos = (subset['time'].sub(config['line_graph_range']).abs().to_numpy().argmin())
                        else:
                            # integer position of the first match
                            pos = mask.to_numpy().nonzero()[0][0]
                    
                    # slice up to and including that row
                    subset = subset.iloc[:pos+1]
                    
                    
                    
                    # Timeline Graph
                    sns.lineplot(
                        data =      subset,
                        x =         'time',
                        y =         f'mean_{norm_string[i-1]} - fold/ref',
                        marker =    config['line_plot']['marker'],
                        linestyle = config['line_plot']['style'],
                        hue =       'unique_label',
                        palette =   bar_palette,
                        legend =    config['line_plot']['legend']['value']
                    )
                    # plt.fill_between(
                    #                 subset['time'],
                    #                 subset[f'mean_{norm_string[i-1]} - fold/ref'] - subset[f'std_{norm_string[i-1]} - fold/ref'],
                    #                 subset[f'mean_{norm_string[i-1]} - fold/ref'] + subset[f'std_{norm_string[i-1]} - fold/ref'],
                    #     alpha =     config['line_plot']['fill']['alpha'])
                
                # TODO: overlay controllers

                # # Legend
                legend_handles = build_legend_handles(ax, subset, config, color_mapping, plot_kind="line")

                if config['line_plot']['legend']['value']:
                    plt.legend(
                        handles=legend_handles,
                        title=config['line_plot']['legend']['title'],
                        loc=config['line_plot']['legend']['loc'],
                    )
                else:
                    leg = ax.get_legend()
                    if leg is not None:
                        leg.remove()
                    
                
                # 

                # # Figure Customizations
                # ax.set_xticks(range(len(grouped)))
                # ax.set_xticklabels(grouped['plotting_label'], rotation=config['bar_plot']['xtick_rotation'])
        
                
        
                plt.title(f'{wavelength} Fold Change per Condition', size = config['line_plot']['axes_titlesize'])
                plt.xlabel(config['line_plot']['xlabel'])
                plt.ylabel(f'{wavelength} Fold Change (Relative to Negative Control)')
                plt.tight_layout()
                
                _save_line_figure(pdf, results_folder, svg_stem, page_index, ax, config)
                page_index += 1
                plt.close()
            
                # ====================================================================================================
                # ====================================================================================================

                # Time-point wavelength readout
                # TODO: split into conditions?
            
            
            
            for snapshot_time in config['snapshot_time']:
                
                if snapshot_time == -1:
                    snapshot_time = max(grouped['time'])
                
                subset = grouped[
                    (grouped['time'].sub(snapshot_time).abs() < 1e-6)
                ]
                #subset = subset[subset['condition_reporter'] == cond_rep]
                
                ind_subset = final_combined_df[
                    (final_combined_df['time'].sub(snapshot_time).abs() < 1e-6)
                ]
                #ind_subset = ind_subset[ind_subset['condition_reporter'] == cond_rep]
                
                # # If you're doing a snapshot plot, match the same time filter
                # if 'snapshot_time' in config and config['snapshot_time'] is not None:
                #     ind_subset = ind_subset[ind_subset['time'] == config['snapshot_time']]
                    
                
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
                    legend =    config['bar_plot']['legend']['value']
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
                
                # # Legend
                legend_handles = build_legend_handles(ax, subset, config, color_mapping, plot_kind="bar")

                if config['bar_plot']['legend']['value']:
                    plt.legend(
                        handles=legend_handles,
                        title=config['bar_plot']['legend']['title'],
                        loc=config['bar_plot']['legend']['loc'],
                    )
                else:
                    leg = ax.get_legend()
                    if leg is not None:
                        leg.remove()
                    
                    
                # Figure Customizations
                ax.set_xticks(range(len(subset)))
                ax.set_xticklabels(subset['plotting_label'], rotation=config['bar_plot']['xtick_rotation'])
 
                ax.set_yscale(config['bar_plot']['yaxis'])

                plt.title(f"{wavelength} per Condition ({snapshot_time:.2f}h Timepoint)", 
                          size = config['bar_plot']['axes_titlesize'])
                plt.xlabel(config['bar_plot']['xlabel'])
                plt.ylabel(
                    _wavelength_ylabel(
                        config,
                        "bar_plot",
                        i,
                        wavelength,
                    )
                )
                plt.tight_layout()
                
                save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
                page_index += 1
                plt.close()



        # ====================================================================================================
        # ====================================================================================================
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        
        

        #%% # Plot for each condition + reporter combination
        for cond_rep, df_cr in grouped.groupby('condition_reporter'):
            
            for i, wavelength in enumerate(wavelength_list):
            
                if i == 0: 
                    
                    #%% Mean Wavelength #1 (OD600 or OD700)
                    plt.figure(figsize=(16, 8))
                    ax = plt.gca()
                    
                    for unique_label in df_cr['unique_label'].unique():
                        
                        subset = df_cr[df_cr['unique_label'] == unique_label]
        
        
                        # Calculate final timepoint for graphing
                        if config['line_graph_range'] == -1:
                            # last position (integer)
                            pos = len(subset) - 1
                        else:
                            # find the first row where Time matches the requested value
                            mask = (subset['time'] == config['line_graph_range'])
                            if not mask.any():
                                # find nearest time:
                                pos = (subset['time'].sub(config['line_graph_range']).abs().to_numpy().argmin())
                            else:
                                # integer position of the first match
                                pos = mask.to_numpy().nonzero()[0][0]
                        
                        # slice up to and including that row
                        subset = subset.iloc[:pos+1]
                        
                        
                        # Timeline Graph (mean)
                        sns.lineplot(
                            data =      subset,
                            x =         'time',
                            y =         f'mean_{wavelength}',
                            marker =    config['line_plot']['marker'],
                            linestyle = config['line_plot']['style'],
                            hue =       'unique_label',
                            palette =   bar_palette,
                            legend =    config['line_plot']['legend']['value']
                        )
                        plt.fill_between(
                                        subset['time'], 
                                        subset[f'mean_{wavelength}'] - subset[f'std_{wavelength}'],
                                        subset[f'mean_{wavelength}'] + subset[f'std_{wavelength}'],
                            alpha =     config['line_plot']['fill']['alpha'])
                    
                    # TODO: overlay controllers
                    
                    
                    # Legend
                    legend_handles = build_legend_handles(ax, subset, config, color_mapping, plot_kind="line")

                    if config['line_plot']['legend']['value']:
                        plt.legend(
                            handles=legend_handles,
                            title=config['line_plot']['legend']['title'],
                            loc=config['line_plot']['legend']['loc'],
                        )
                    else:
                        leg = ax.get_legend()
                        if leg is not None:
                            leg.remove()
                    
            
                    
            
                    
            
                    # Figure Customizations
                    
                    # # Shift x-ticks
                    # if config['line_plot']['xtick_shift'] != 0:
                        
                    #     xtick_shift = (subset['time'] - config['line_plot']['xtick_shift']).reset_index(drop=True)
                        
                    #     xtick_range = np.linspace(
                    #                     start = xtick_shift.iloc[0],
                    #                     stop  = xtick_shift.iloc[-1],
                    #                     num   = config['line_plot']['xtick_size']).tolist()
                    #     ax.set_xticks(xtick_shift)
                    #     ax.set_xticklabels(xtick_range, rotation=config['bar_plot']['xtick_rotation'])
            

                    
                    # Figure Customizations

                    plt.title(f'{cond_rep} - Mean {wavelength} per Condition', size = config['line_plot']['axes_titlesize'])
                    plt.xlabel(config['line_plot']['xlabel'])
                    plt.ylabel(
                        _wavelength_ylabel(
                            config,
                            "line_plot",
                            i,
                            wavelength,
                        )
                    )
                    plt.tight_layout()
                    
                    _save_line_figure(pdf, results_folder, svg_stem, page_index, ax, config)
                    page_index += 1
                    plt.close()
                    
                    
                    
                    #%% Replicates Graph
                    plt.figure(figsize=(16, 8))
                    ax = plt.gca()
                    
                    subset = final_combined_df[final_combined_df['unique_label'] == unique_label]
    
    
                    # Calculate final timepoint for graphing
                    if config['line_graph_range'] == -1:
                        # last position (integer)
                        pos = len(subset) - 1
                    else:
                        # find the first row where Time matches the requested value
                        mask = (subset['time'] == config['line_graph_range'])
                        if not mask.any():
                            # find nearest time:
                            pos = (subset['time'].sub(config['line_graph_range']).abs().to_numpy().argmin())
                        else:
                            # integer position of the first match
                            pos = mask.to_numpy().nonzero()[0][0]
                    
                    # slice up to and including that row
                    subset = subset.iloc[:pos+1]
                    
                    
                    # Timeline Graph (individual)
                    for rep in subset['replicate'].unique():
                        
                        sns.lineplot(
                            data =      subset[subset['replicate'] == rep],
                            x =         'time',
                            y =         f'{wavelength}',
                            marker =    config['line_plot']['marker'],
                            linestyle = config['line_plot']['style'],
                            hue =       'unique_label',
                            palette =   bar_palette,
                            legend =    config['line_plot']['legend']['value']
                        )
                    # plt.fill_between(
                    #                 subset['time'],
                    #                 subset[f'mean_{wavelength}'] - subset[f'std_{wavelength}'],
                    #                 subset[f'mean_{wavelength}'] + subset[f'std_{wavelength}'],
                    #     alpha =     config['line_plot']['fill']['alpha'])
                
                    # TODO: overlay controllers
                
                
                    # Legend
                    legend_handles = build_legend_handles(ax, subset, config, color_mapping, plot_kind="line") # change subset to rep?

                    if config['line_plot']['legend']['value']:
                        plt.legend(
                            handles=legend_handles,
                            title=config['line_plot']['legend']['title'],
                            loc=config['line_plot']['legend']['loc'],
                        )
                    else:
                        leg = ax.get_legend()
                        if leg is not None:
                            leg.remove()
                    
            
                    
            
                    # Figure Customizations
                    
                    # # Shift x-ticks
                    # if config['line_plot']['xtick_shift'] != 0:
                        
                    #     xtick_shift = (subset['time'] - config['line_plot']['xtick_shift']).reset_index(drop=True)
                        
                    #     xtick_range = np.linspace(
                    #                     start = xtick_shift.iloc[0],
                    #                     stop  = xtick_shift.iloc[-1],
                    #                     num   = config['line_plot']['xtick_size']).tolist()
                    #     ax.set_xticks(xtick_shift)
                    #     ax.set_xticklabels(xtick_range, rotation=config['bar_plot']['xtick_rotation'])
            
    
                    
                    # Figure Customizations
    
                    plt.title(f'{cond_rep} - {wavelength} per Condition per Replicate', size = config['line_plot']['axes_titlesize'])
                    plt.xlabel(config['line_plot']['xlabel'])
                    plt.ylabel(
                        _wavelength_ylabel(
                            config,
                            "line_plot",
                            i,
                            wavelength,
                        )
                    )
                    plt.tight_layout()
                    
                    _save_line_figure(pdf, results_folder, svg_stem, page_index, ax, config)
                    page_index += 1
                    plt.close()
            
            # ====================================================================================================
            # ====================================================================================================
            
            # Reporter-specific cases
            
                if i > 0: 
                
                        
                    #%% Mean Wavelength (Reporters)
                    plt.figure(figsize=(16, 8))
                    ax = plt.gca()
                    
                    for unique_label in df_cr['unique_label'].unique():
                        
                        subset = df_cr[df_cr['unique_label'] == unique_label]

                        # Calculate final timepoint for graphing
                        if config['line_graph_range'] == -1:
                            # last position (integer)
                            pos = len(subset) - 1
                        else:
                            # find the first row where Time matches the requested value
                            mask = (subset['time'] == config['line_graph_range'])
                            if not mask.any():
                                # handle "not found" gracefully (choose one):
                                # 1) fallback to last:
                                # pos = len(subset) - 1
                                # 2) OR find nearest time:
                                pos = (subset['time'].sub(config['line_graph_range']).abs().to_numpy().argmin())
                            else:
                                # integer position of the first match
                                pos = mask.to_numpy().nonzero()[0][0]
                        
                        # slice up to and including that row
                        subset = subset.iloc[:pos+1]
                        
                        # Timeline Graph
                        sns.lineplot(
                            data =      subset,
                            x =         'time',
                            y =         f'mean_{wavelength}',
                            marker =    config['line_plot']['marker'],
                            linestyle = config['line_plot']['style'],
                            hue =       'unique_label',
                            palette =   bar_palette,
                            legend =    config['line_plot']['legend']['value']
                        )
                        plt.fill_between(
                                        subset['time'],
                                        subset[f'mean_{wavelength}'] - subset[f'std_{wavelength}'],
                                        subset[f'mean_{wavelength}'] + subset[f'std_{wavelength}'],
                            alpha =     config['line_plot']['fill']['alpha'])
                    
                    # TODO: overlay controllers

                    # Legend
                    legend_handles = build_legend_handles(ax, subset, config, color_mapping, plot_kind="line")

                    if config['line_plot']['legend']['value']:
                        plt.legend(
                            handles=legend_handles,
                            title=config['line_plot']['legend']['title'],
                            loc=config['line_plot']['legend']['loc'],
                        )
                    else:
                        leg = ax.get_legend()
                        if leg is not None:
                            leg.remove()
                        
                    
                    # 

                    # Figure Customizations
                    # ax.set_xticks(range(len(grouped)))
                    # ax.set_xticklabels(grouped['plotting_label'], rotation=config['bar_plot']['xtick_rotation'])
            

            
                    plt.title(f'{cond_rep} - {wavelength} per Condition', size = config['line_plot']['axes_titlesize'])
                    plt.xlabel(config['line_plot']['xlabel'])
                    plt.ylabel(
                        _wavelength_ylabel(
                            config,
                            "line_plot",
                            i,
                            wavelength,
                        )
                    )
                    plt.tight_layout()
                    
                    _save_line_figure(pdf, results_folder, svg_stem, page_index, ax, config)
                    page_index += 1
                    plt.close()
                    
                   
                    #%% Replicates Graph
                    plt.figure(figsize=(16, 8))
                    ax = plt.gca()
                    
                    subset = final_combined_df[final_combined_df['unique_label'] == unique_label]
    
    
                    # Calculate final timepoint for graphing
                    if config['line_graph_range'] == -1:
                        # last position (integer)
                        pos = len(subset) - 1
                    else:
                        # find the first row where Time matches the requested value
                        mask = (subset['time'] == config['line_graph_range'])
                        if not mask.any():
                            # find nearest time:
                            pos = (subset['time'].sub(config['line_graph_range']).abs().to_numpy().argmin())
                        else:
                            # integer position of the first match
                            pos = mask.to_numpy().nonzero()[0][0]
                    
                    # slice up to and including that row
                    subset = subset.iloc[:pos+1]
                    
                    
                    # Timeline Graph (individual)
                    for rep in subset['replicate'].unique():
                        
                        sns.lineplot(
                            data =      subset[subset['replicate'] == rep],
                            x =         'time',
                            y =         f'{wavelength}',
                            marker =    config['line_plot']['marker'],
                            linestyle = config['line_plot']['style'],
                            hue =       'unique_label',
                            palette =   bar_palette,
                            legend =    config['line_plot']['legend']['value']
                        )
                    # plt.fill_between(
                    #                 subset['time'],
                    #                 subset[f'mean_{wavelength}'] - subset[f'std_{wavelength}'],
                    #                 subset[f'mean_{wavelength}'] + subset[f'std_{wavelength}'],
                    #     alpha =     config['line_plot']['fill']['alpha'])
                
                    # TODO: overlay controllers
                
                
                    # Legend
                    legend_handles = build_legend_handles(ax, subset, config, color_mapping, plot_kind="line")

                    if config['line_plot']['legend']['value']:
                        plt.legend(
                            handles=legend_handles,
                            title=config['line_plot']['legend']['title'],
                            loc=config['line_plot']['legend']['loc'],
                        )
                    else:
                        leg = ax.get_legend()
                        if leg is not None:
                            leg.remove()
                    
            
                    
            
                    # Figure Customizations
                    
                    # # Shift x-ticks
                    # if config['line_plot']['xtick_shift'] != 0:
                        
                    #     xtick_shift = (subset['time'] - config['line_plot']['xtick_shift']).reset_index(drop=True)
                        
                    #     xtick_range = np.linspace(
                    #                     start = xtick_shift.iloc[0],
                    #                     stop  = xtick_shift.iloc[-1],
                    #                     num   = config['line_plot']['xtick_size']).tolist()
                    #     ax.set_xticks(xtick_shift)
                    #     ax.set_xticklabels(xtick_range, rotation=config['bar_plot']['xtick_rotation'])
            
    
                    
                    # Figure Customizations
    
                    plt.title(f'{cond_rep} - {wavelength} per Condition per Replicate', size = config['line_plot']['axes_titlesize'])
                    plt.xlabel(config['line_plot']['xlabel'])
                    plt.ylabel(
                        _wavelength_ylabel(
                            config,
                            "line_plot",
                            i,
                            wavelength,
                        )
                    )
                    plt.tight_layout()
                    
                    _save_line_figure(pdf, results_folder, svg_stem, page_index, ax, config)
                    page_index += 1
                    plt.close()
                    
                    # ====================================================================================================
                    # ====================================================================================================
                    
                    #%% Normalized Wavelength (Reporters / OD600 or / OD700)
                    plt.figure(figsize=(16, 8))
                    ax = plt.gca()
                    
                    for unique_label in df_cr['unique_label'].unique():
                        
                        subset = df_cr[df_cr['unique_label'] == unique_label]


                        # Calculate final timepoint for graphing
                        if config['line_graph_range'] == -1:
                            # last position (integer)
                            pos = len(subset) - 1
                        else:
                            # find the first row where Time matches the requested value
                            mask = (subset['time'] == config['line_graph_range'])
                            if not mask.any():
                                # handle "not found" gracefully (choose one):
                                # 1) fallback to last:
                                # pos = len(subset) - 1
                                # 2) OR find nearest time:
                                pos = (subset['time'].sub(config['line_graph_range']).abs().to_numpy().argmin())
                            else:
                                # integer position of the first match
                                pos = mask.to_numpy().nonzero()[0][0]
                        
                        # slice up to and including that row
                        subset = subset.iloc[:pos+1]
                        
                        # Timeline Graph
                        sns.lineplot(
                            data =      subset,
                            x =         'time',
                            y =         f'mean_{norm_string[i-1]}',
                            marker =    config['line_plot']['marker'],
                            linestyle = config['line_plot']['style'],
                            hue =       'unique_label',
                            palette =   bar_palette,
                            legend =    config['line_plot']['legend']['value']
                        )
                        plt.fill_between(
                                        subset['time'],
                                        subset[f'mean_{norm_string[i-1]}'] - subset[f'std_{norm_string[i-1]}'],
                                        subset[f'mean_{norm_string[i-1]}'] + subset[f'std_{norm_string[i-1]}'],
                            alpha =     config['line_plot']['fill']['alpha'])
                    
                    # TODO: overlay controllers

                    # Legend
                    legend_handles = build_legend_handles(ax, subset, config, color_mapping, plot_kind="line")

                    if config['line_plot']['legend']['value']:
                        plt.legend(
                            handles=legend_handles,
                            title=config['line_plot']['legend']['title'],
                            loc=config['line_plot']['legend']['loc'],
                        )
                    else:
                        leg = ax.get_legend()
                        if leg is not None:
                            leg.remove()
                        
                    
                    # 

                    # Figure Customizations
                    # ax.set_xticks(range(len(grouped)))
                    # ax.set_xticklabels(grouped['plotting_label'], rotation=config['bar_plot']['xtick_rotation'])
            

            
                    plt.title(f'{cond_rep} - {norm_string[i-1]} per Condition', size = config['line_plot']['axes_titlesize'])
                    plt.xlabel(config['line_plot']['xlabel'])
                    plt.ylabel(f'{norm_string[i-1]}')
                    plt.tight_layout()
                    
                    _save_line_figure(pdf, results_folder, svg_stem, page_index, ax, config)
                    page_index += 1
                    plt.close()
                    
                    # ====================================================================================================
                    # ====================================================================================================
                    
                    #%% Fold-change Wavelength (Reporters / Negative Control)
                    plt.figure(figsize=(16, 8))
                    ax = plt.gca()
                    
                    for unique_label in df_cr['unique_label'].unique():
                        
                        subset = df_cr[df_cr['unique_label'] == unique_label]
                        
                        # Calculate final timepoint for graphing
                        if config['line_graph_range'] == -1:
                            # last position (integer)
                            pos = len(subset) - 1
                        else:
                            # find the first row where Time matches the requested value
                            mask = (subset['time'] == config['line_graph_range'])
                            if not mask.any():
                                # handle "not found" gracefully (choose one):
                                # 1) fallback to last:
                                # pos = len(subset) - 1
                                # 2) OR find nearest time:
                                pos = (subset['time'].sub(config['line_graph_range']).abs().to_numpy().argmin())
                            else:
                                # integer position of the first match
                                pos = mask.to_numpy().nonzero()[0][0]
                        
                        # slice up to and including that row
                        subset = subset.iloc[:pos+1]
                        
                        
                        
                        # Timeline Graph
                        sns.lineplot(
                            data =      subset,
                            x =         'time',
                            y =         f'mean_{norm_string[i-1]} - fold/ref',
                            marker =    config['line_plot']['marker'],
                            linestyle = config['line_plot']['style'],                            
                            hue =       'unique_label',
                            palette =   bar_palette,
                            legend =    config['line_plot']['legend']['value']
                        )
                        # plt.fill_between(
                        #                 subset['time'],
                        #                 subset[f'mean_{norm_string[i-1]} - fold/ref'] - subset[f'std_{norm_string[i-1]} - fold/ref'],
                        #                 subset[f'mean_{norm_string[i-1]} - fold/ref'] + subset[f'std_{norm_string[i-1]} - fold/ref'],
                        #     alpha =     config['line_plot']['fill']['alpha'])
                    
                    # TODO: overlay controllers

                    # Legend
                    legend_handles = build_legend_handles(ax, subset, config, color_mapping, plot_kind="line")

                    if config['bar_plot']['legend']['value']:
                        plt.legend(
                            handles=legend_handles,
                            title=config['bar_plot']['legend']['title'],
                            loc=config['bar_plot']['legend']['loc'],
                        )
                    else:
                        leg = ax.get_legend()
                        if leg is not None:
                            leg.remove()
                        
                    
                    # 

                    # # Figure Customizations
                    # ax.set_xticks(range(len(grouped)))
                    # ax.set_xticklabels(grouped['plotting_label'], rotation=config['bar_plot']['xtick_rotation'])
            
                    
            
                    plt.title(f'{cond_rep} - {wavelength} Fold Change per Condition', size = config['line_plot']['axes_titlesize'])
                    plt.xlabel(config['line_plot']['xlabel'])
                    plt.ylabel(f'{wavelength} Fold Change (Relative to Negative Control)')
                    plt.tight_layout()
                    
                    _save_line_figure(pdf, results_folder, svg_stem, page_index, ax, config)
                    page_index += 1
                    plt.close()
                
                    # ====================================================================================================
                    # ====================================================================================================

                    # Time-point wavelength readout
                    # TODO: split into conditions?
                
                
                #%% Snapshots from time series
                for snapshot_time in config['snapshot_time']:
                    
                    if snapshot_time == -1:
                        snapshot_time = max(grouped['time'])
                    
                    subset = grouped[
                        (grouped['time'].sub(snapshot_time).abs() < 1e-6)
                    ]
                    subset = subset[subset['condition_reporter'] == cond_rep]
                    
                    ind_subset = final_combined_df[
                        (final_combined_df['time'].sub(snapshot_time).abs() < 1e-6)
                    ]
                    ind_subset = ind_subset[ind_subset['condition_reporter'] == cond_rep]
                    
                    # # If you're doing a snapshot plot, match the same time filter
                    # if 'snapshot_time' in config and config['snapshot_time'] is not None:
                    #     ind_subset = ind_subset[ind_subset['time'] == config['snapshot_time']]
                        
                    
                    plt.figure(figsize=(16, 8))
                    
                    # Bar Plot (Reporter)
                    sns.barplot(
                        data =      subset,
                        x =         'unique_label',
                        y =         f'mean_{wavelength}',
                        hue =       'unique_label',
                        width =     config['bar_plot']['bar_width'],
                        errorbar =  None,  # Do not aggregate
                        palette =   bar_palette,
                        legend =    config['bar_plot']['legend']['value']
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
    
                    ax = plt.gca()
                    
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
                    legend_handles = build_legend_handles(ax, subset, config, color_mapping, plot_kind="bar")

                    if config['bar_plot']['legend']['value']:
                        plt.legend(
                            handles=legend_handles,
                            title=config['bar_plot']['legend']['title'],
                            loc=config['bar_plot']['legend']['loc'],
                        )
                    else:
                        leg = ax.get_legend()
                        if leg is not None:
                            leg.remove()
                        
                        
                    # Figure Customizations
                    ax.set_xticks(range(len(subset)))
                    ax.set_xticklabels(subset['plotting_label'], rotation=config['bar_plot']['xtick_rotation'])
 
                    ax.set_yscale(config['bar_plot']['yaxis'])

                    plt.title(f"{cond_rep} - {wavelength} per Condition ({snapshot_time:.2f}h Timepoint)", 
                              size = config['bar_plot']['axes_titlesize'])
                    plt.xlabel(config['bar_plot']['xlabel'])
                    plt.ylabel(
                        _wavelength_ylabel(
                            config,
                            "bar_plot",
                            i,
                            wavelength,
                        )
                    )
                    plt.tight_layout()
                    
                    save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
                    page_index += 1
                    plt.close()
                    
        
        
        # ====================================================================================================
        # ====================================================================================================       
        
        
        



    #%%
    print(f"✅ Line graphs saved to: {pdf_file_path}")
