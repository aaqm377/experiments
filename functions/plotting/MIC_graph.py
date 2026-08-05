#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Oct 17 13:19:00 2025

@author: andres

Plotting dataframe into MIC graphs, including:
    OD600 per different concentrations
    OD600 per time for different concentrations
    Concentration snapshot - OD600 vs conditions bar graph
    
    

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


def plot_mic_graph(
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

    parameter_1 = 'parameter_1'
    parameter_2 = 'parameter_2'
    parameter_1_value = 'parameter_1_value'
    parameter_2_value = 'parameter_2_value'
    
    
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
    # 2) add color gradient
        # a) check color used (input from .yaml), choose color accordingly (if x y or z, use this hex code)
        # b) calculate how many light conditions, divide max and min between these to create gradient
        
    # ====================================================================================================
    
    

    

    # Create a "Results" folder if it doesn't exist
    results_folder = os.path.join(experiment_path, 'results')
    os.makedirs(results_folder, exist_ok=True)
    output_stem = config.get('output_stem', 'MIC_graphs')
    pdf_file_path = os.path.join(results_folder, f'{output_stem}.pdf')
    svg_stem = output_stem
    page_index = 1



# ====================================================================================================
# ====================================================================================================

    # Automatize gradient generation
    # if R/G/B -> exp_hue = [low, high]
    # if exp_cond = n -> len(unique_values) == n, unique_values = [low, ..., high]
    # 

    
    # TODO: Add an additional step in which it sees whether there is 1 or 2 parameters. If 2, assign a palette per parameter
    
    #%%
    # ------------------ Color + styles + legend (shared utils) ------------------
    
    color_mapping, unique_values, required_cols = build_color_mapping(grouped, config)
    bar_style_dict = build_bar_style_dict(color_mapping, config)
    bar_palette = bar_palette_from_styles(bar_style_dict, grouped, config)
    
    # color_mapping, unique_values = build_color_mapping(grouped, config)
    # # print("COLOR MAPPING:", color_mapping)
    # # print("UNIQUE VALUES:", unique_values)
    # bar_style_dict    = build_bar_style_dict(color_mapping, config)
    # bar_palette = bar_palette_from_styles(bar_style_dict, grouped, config)

    #legend_handles    = build_legend_handles(grouped, config, color_mapping)
    
    
    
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

        # TODO
        # 3) sort data points according to experimental before plotting
            # a) find a way of grouping controls and experimental separate
        # 4) Add a bar graph for normalized data
        
        # ====================================================================================================
        
        # ====================================================================================================
        # ====================================================================================================
        
        #%% Begin plotting
        
        
        for i, wavelength in enumerate(wavelength_list):
        
            if i == 0: 
        
                #%% Plot MIC assay for all conditions        
        
                plt.figure(figsize=(16, 8))
                ax = plt.gca()
                
                for key, subset in grouped.groupby(['condition_reporter', parameter_2, parameter_2_value, 'control'], sort=False):
                    
                    index_map = {0:0, 1:3, 2:4, 3:5}  # short -> canonical
                    # For our generated key, a subset of the canonical key, we match positions to canonical positions
                    # In this case, 'condition_reporter' is the same for both, but positions 1:3 match 3:5 in the canon
                    subset = subset.sort_values(by=parameter_1_value)

                    label = f'{key[0]} | {key[1]} {key[2]}'
                    color = resolve_color(color_mapping, config, key, index_map=index_map)

                    # Line graph
                    ax.plot(
                                        subset[parameter_1_value],
                                        subset[f'mean_{wavelength}'],
                            marker =    config['line_plot']['marker'],
                            linestyle = config['line_plot']['style'],
                            color =     color,
                            label =     label,
                        )   
                    
                    # Error bars instead of fill
                    ax.errorbar(
                            x =          subset[parameter_1_value],
                            y =          subset[f'mean_{wavelength}'],
                            yerr =       subset[f'std_{wavelength}'],
                            fmt =        'none',                        # no connecting line (since ax.plot already did that)
                            ecolor =     color,                      # match the line color
                            elinewidth = 1.2,                    # thickness of error bar lines
                            capsize =    4,                         # small horizontal caps at each end
                            alpha =      config['line_plot']['fill']['alpha']  # optional transparency for subtle look
                        )
                
                # Legend
                # if config['line_plot']['legend']['value']:
                #     plt.legend(handles = legend_handles,
                #                 title =  config['line_plot']['legend']['title'],
                #                 loc =    config['line_plot']['legend']['loc'])
                
                # Build a legend for this plot only
                legend_handles = build_legend_handles(ax, grouped, config, color_mapping, plot_kind="line")

                if config['line_plot']['legend']['value']:
                    plt.legend(
                                handles =   legend_handles,
                                title =     config['line_plot']['legend']['title'],
                                loc =       config['line_plot']['legend']['loc']
                    )

                        
                # Figure Customizations
                plt.xlim(config['line_plot'].get('xlim'))
                plt.ylim(config['line_plot'].get('ylim'))
                
                plt.xticks(size =       config['line_plot']['xtick_labelsize'],
                           rotation =   config['line_plot']['xtick_rotation'])
                plt.yticks(size =       config['line_plot']['ytick_labelsize'],
                           rotation =   config['line_plot'].get('ytick_rotation', 0))

                plt.title(f'{wavelength} per Condition - {label}', 
                          size =        config['line_plot']['axes_titlesize'])
                
                plt.xlabel('Chloramphenicol Concentration (µg/mL)',
                           size =       config['line_plot'].get(
                               'xlabel_labelsize',
                               config['line_plot'].get('axes_labelsize', 12),
                           )) #TODO: make interchangeable
                plt.ylabel(f"{wavelength}",
                           size =       config['line_plot'].get(
                               'ylabel_labelsize',
                               config['line_plot'].get('axes_labelsize', 12),
                           ))
                
                plt.tight_layout()
                
                save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
                page_index += 1
                plt.close()

        
         # ====================================================================================================
         # ====================================================================================================
         
             #%% Individual line graphs per condition
                
                for key, subset in grouped.groupby(['condition_reporter', parameter_2, parameter_2_value, 'control'], sort=False):
       
                    plt.figure(figsize=(16, 8))
                    ax = plt.gca()       
       
                    index_map = {0:0, 1:3, 2:4, 3:5}  # short -> canonical
                    # For our generated key, a subset of the canonical key, we match positions to canonical positions
                    # In this case, 'condition_reporter' is the same for both, but positions 1:3 match 3:5 in the canon
                    subset = subset.sort_values(by=parameter_1_value)

                    label = f'{key[0]} | {key[1]} {key[2]}'
                    color = resolve_color(color_mapping, config, key, index_map=index_map)

                    
                    # Line graph
                    ax.plot(
                                    subset[parameter_1_value],
                                    subset[f'mean_{wavelength}'],
                        marker =    config['line_plot']['marker'],
                        linestyle = config['line_plot']['style'],
                        color =     color,
                        label =     label,
                    )
                    
                    # Error bars instead of fill
                    ax.errorbar(
                        x =          subset[parameter_1_value],
                        y =          subset[f'mean_{wavelength}'],
                        yerr =       subset[f'std_{wavelength}'],
                        fmt =        'none',                        # no connecting line (since ax.plot already did that)
                        ecolor =     color,                      # match the line color
                        elinewidth = 1.2,                    # thickness of error bar lines
                        capsize =    4,                         # small horizontal caps at each end
                        alpha =      config['line_plot']['fill']['alpha']  # optional transparency for subtle look
                    )
                    
                    
                    # Individual data points
                    ind_subset = final_combined_df[
                        (final_combined_df['condition_reporter'] == key[0]) &
                        (final_combined_df[parameter_2] == key[1]) &
                        (final_combined_df[parameter_2_value] == key[2]) &
                        (final_combined_df['control'] == key[3])
                    ].copy()
                
                    if not ind_subset.empty:
                        # Sort replicates by parameter_1_value for consistent line plotting
                        ind_subset = ind_subset.sort_values(by=parameter_1_value)
                
                        for rep in ind_subset['replicate'].unique():
                            rep_df = ind_subset[ind_subset['replicate'] == rep]
                
                            # Plot each replicate as scattered or connected line
                            ax.plot(
                                                    rep_df[parameter_1_value],
                                                    rep_df[f'{wavelength}'],
                                    marker =        config['line_plot']['ind_data_points'].get('marker', 'o'),
                                    markersize =    config['line_plot']['ind_data_points']['size'],
                                    linestyle =     'none',  # use 'none' for points only, or '-' for connecting lines
                                    color =         color,
                                    alpha =         config['line_plot']['ind_data_points'].get('alpha', 0.6),  # make individual replicates semi-transparent
                                                            
                            )
       
                    # Build a legend for this plot only
                    legend_handles = build_legend_handles(ax, subset, config, color_mapping, plot_kind="line")

                    if config['line_plot']['legend']['value']:
                        plt.legend(
                                    handles =   legend_handles,
                                    title =     config['line_plot']['legend']['title'],
                                    loc =       config['line_plot']['legend']['loc']
                        )
                        
                        
                    # Figure Customizations
                    plt.xlim(config['line_plot'].get('xlim'))
                    plt.ylim(config['line_plot'].get('ylim'))
                    
                    plt.xticks(size =       config['line_plot']['xtick_labelsize'],
                               rotation =   config['line_plot']['xtick_rotation'])
                    plt.yticks(size =       config['line_plot']['ytick_labelsize'],
                               rotation =   config['line_plot'].get('ytick_rotation', 0))

                    plt.title(f'{wavelength} per Condition - {label}', 
                              size =        config['line_plot']['axes_titlesize'])
                    
                    plt.xlabel('Chloramphenicol Concentration (µg/mL)',
                               size =       config['line_plot'].get(
                                   'xlabel_labelsize',
                                   config['line_plot'].get('axes_labelsize', 12),
                               )) #TODO: make interchangeable
                    plt.ylabel(f"{wavelength}",
                               size =       config['line_plot'].get(
                                   'ylabel_labelsize',
                                   config['line_plot'].get('axes_labelsize', 12),
                               ))
                    
                    plt.tight_layout()
                    
                    save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index)
                    page_index += 1
                    plt.close()
         
         
         #%% Concentration-specific bar graphs cases
         
             
             #plt.figure(figsize=(16, 8))      
             
             
        
        
        



    #%%
    print(f"✅ MIC graphs saved to: {pdf_file_path}")
