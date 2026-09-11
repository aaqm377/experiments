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

from functions.readouts import order_readouts_by_od


from .plotting_functions import (
    build_color_mapping,
    build_bar_style_dict,
    build_legend_handles,
    bar_palette_from_styles,
)


def plot_bar_graph(
                   grouped: pd.DataFrame,
                   final_combined_df: pd.DataFrame, 
                   experiment_path: str,
                   wavelength_list: list,
                   norm_string: list,
                   config) ->                           None:
    
    #%% Plotting Setup
    wavelength_list = order_readouts_by_od(wavelength_list)
    
    # Drop Blank conditions from plotting
    grouped = grouped[grouped['condition_reporter'] != 'Blank'].copy()
    final_combined_df = final_combined_df[final_combined_df['condition_reporter'] != 'Blank'].copy()
    
    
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
    pdf_file_path = os.path.join(results_folder, 'bar_graphs.pdf')



# ====================================================================================================
# ====================================================================================================

    # Automatize gradient generation
    # if R/G/B -> exp_hue = [low, high]
    # if exp_cond = n -> len(unique_values) == n, unique_values = [low, ..., high]
    # 

    
    # TODO: Add an additional step in which it sees whether there is 1 or 2 inducers. If 2, assign a palette per inducer
    
    #%%
    # ------------------ Color + styles + legend (shared utils) ------------------
    color_mapping, _ = build_color_mapping(grouped, config)
    bar_style_dict    = build_bar_style_dict(grouped, config, color_mapping)
    bar_palette       = bar_palette_from_styles(bar_style_dict)
    legend_handles    = build_legend_handles(grouped, config, color_mapping)
    
    
    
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
        
        # bar Graph
        sns.barplot(
            data =      grouped,
            x =         'unique_label',
            y =         f'mean_{wavelength_list[0]}',
            hue =       'unique_label',
            width =     config['bar_plot']['bar_width'],
            errorbar =  None,  # Do not aggregate
            palette =   bar_palette,
            legend =    config['bar_plot']['legend']['value']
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

        ax = plt.gca()
        
        # Data Labels
        if config['bar_plot']['data_labels']:
            for container in ax.containers:
                if hasattr(container, "datavalues"):
                    labels = ax.bar_label(container, fmt='%.2f', padding = config['bar_plot']['error_bars']['label_padding'])
                    for label in labels:
                        label.set_bbox(dict(facecolor='white', edgecolor='none', boxstyle='round,pad=0.1'))
        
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
        if config['bar_plot']['legend']['value']:
            plt.legend(handles =    legend_handles,
                       title =      config['bar_plot']['legend']['title'],
                       loc =        config['bar_plot']['legend']['loc'])
            
        # Figure Customizations
        ax.set_xticks(range(len(grouped)))
        ax.set_xticklabels(grouped['plotting_label'], rotation=config['bar_plot']['xtick_rotation'])

        plt.title(f'{wavelength_list[0]} per Condition',  size = config['bar_plot']['axes_titlesize'])
        plt.xlabel(config['bar_plot']['xlabel'])
        plt.ylabel(config['bar_plot']['ylabel_wl'][0])
        plt.tight_layout()
        
        plt.close()
        
        
        # ====================================================================================================
        # ====================================================================================================
        
        # TODO: wrap following plots in for loop for each wavelength
        # for i, wavelength in enumerate(wavelength_list):   
        
        
        # Wavelength #2
        plt.figure(figsize=(16, 8))

        # Bar Plot
        sns.barplot(
            data =      grouped,
            x =         'unique_label',
            y =         f'mean_{wavelength_list[1]}',
            hue =       'unique_label',
            width =     config['bar_plot']['bar_width'],
            errorbar =  None,  # Do not aggregate
            palette =   bar_palette,
            legend =    config['bar_plot']['legend']['value']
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

        ax = plt.gca()
        
        # Data Labels
        if config['bar_plot']['data_labels']:
            for container in ax.containers:
                if hasattr(container, "datavalues"):
                    labels = ax.bar_label(container, fmt='%.2f', padding = config['bar_plot']['error_bars']['label_padding'])
                    for label in labels:
                        label.set_bbox(dict(facecolor='white', edgecolor='none', boxstyle='round,pad=0.1'))
        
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
        if config['bar_plot']['legend']['value']:
            plt.legend(handles =    legend_handles,
                       title =      config['bar_plot']['legend']['title'],
                       loc =        config['bar_plot']['legend']['loc'])
        
        # Figure Customizations
        ax.set_xticks(range(len(grouped)))
        ax.set_xticklabels(grouped['plotting_label'], rotation=config['bar_plot']['xtick_rotation'])

        ax.set_yscale(config['bar_plot']['yaxis'])

        plt.title(f'{wavelength_list[1]} per Condition', size = config['bar_plot']['axes_titlesize'])
        plt.xlabel(config['bar_plot']['xlabel'])
        plt.ylabel(config['bar_plot']['ylabel_wl'][1])
        plt.tight_layout()
        
        plt.close()
        
        
        # ====================================================================================================
        # ====================================================================================================
        
        
        # Normalized Wavelength #2 (WL1 / OD600 or / OD700)
        plt.figure(figsize=(16, 8))  
        
        # Bar Plot
        sns.barplot(
            data =          grouped,
            x =             'unique_label',
            y =             f'mean_{norm_string[0]}',
            hue =           'unique_label',
            width =         config['bar_plot']['bar_width'],
            errorbar =      None, #Do not aggregate
            palette =       bar_palette,
            legend =    config['bar_plot']['legend']['value']
        )

        ax = plt.gca()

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
        if config['bar_plot']['data_labels']:
            for container in ax.containers:
                if hasattr(container, "datavalues"):
                    labels = ax.bar_label(container, fmt='%.2f', padding = config['bar_plot']['error_bars']['label_padding'])
                    for label in labels:
                        label.set_bbox(dict(facecolor='white', edgecolor='none', boxstyle='round,pad=0.1'))
        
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
        if config['bar_plot']['legend']['value']:
            plt.legend(handles =    legend_handles,
                       title =      config['bar_plot']['legend']['title'],
                       loc =        config['bar_plot']['legend']['loc'])
        
        # Figure Customizations
        ax.set_xticks(range(len(grouped)))
        ax.set_xticklabels(grouped['plotting_label'], rotation=config['bar_plot']['xtick_rotation'])
        
        ax.set_yscale(config['bar_plot']['yaxis'])
       
        plt.title(f'{norm_string[0]} per Condition', size = config['bar_plot']['axes_titlesize'])
        plt.xlabel(config['bar_plot']['xlabel'])
        plt.ylabel(norm_string[0])
        plt.tight_layout()

        plt.close()
        

        # ====================================================================================================
        # ====================================================================================================
        
        
        # Fold-change Wavelength #2 (WL1 / Negative Control)
        plt.figure(figsize=(16, 8))  
        
        # Bar Plot
        sns.barplot(
            data =          grouped,
            x =             'unique_label',
            y =             f'mean_{norm_string[0]} - fold/ref',
            hue =           'unique_label',
            width =         config['bar_plot']['bar_width'],
            errorbar =      None, #Do not aggregate
            palette =       bar_palette,
            legend =    config['bar_plot']['legend']['value']
        )

        ax = plt.gca()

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
        if config['bar_plot']['data_labels']:
            for container in ax.containers:
                if hasattr(container, "datavalues"):
                    labels = ax.bar_label(container, fmt='%.2f', padding = config['bar_plot']['error_bars']['label_padding'])
                    for label in labels:
                        label.set_bbox(dict(facecolor='white', edgecolor='none', boxstyle='round,pad=0.1'))
        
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
        if config['bar_plot']['legend']['value']:
            plt.legend(handles =    legend_handles,
                       title =      config['bar_plot']['legend']['title'],
                       loc =        config['bar_plot']['legend']['loc'])
        
        # Figure Customizations
        ax.set_xticks(range(len(grouped)))
        ax.set_xticklabels(grouped['plotting_label'], rotation=config['bar_plot']['xtick_rotation'])
 
        ax.set_yscale(config['bar_plot']['yaxis'])
       
        plt.title(f'{wavelength_list[1]} Fold Change per Condition', size = config['bar_plot']['axes_titlesize'])
        plt.xlabel(config['bar_plot']['xlabel'])
        plt.ylabel(f'{wavelength_list[1]} Fold Change (Relative to Negative Control)')
        plt.tight_layout()

        plt.close()
        
        
        # ====================================================================================================
        # ====================================================================================================       
        
        
        




    print(f"✅ Bar graphs saved to: {pdf_file_path}")
