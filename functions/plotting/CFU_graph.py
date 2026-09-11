#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Aug 22 15:35:14 2025

@author: andres
Plotting dataframe into CFU-oriented graphs, including:
    OD600 per different concentrations
    OD600 per time for different concentrations
    Concentration snapshot - OD600 vs conditions bar graph
    
    

"""

# ====================================================================================================

from contextlib import nullcontext
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.backends.backend_pdf import PdfPages

from functions.readouts import order_readouts_by_od
import matplotlib.patches as mpatches

from .plotting_functions import save_figure_pdf_and_svg
from .plotting_functions import sort_controls_first
from .plot_recipes import (
    artist_snapshot,
    condition_recipe_context,
    tag_new_category_bars,
    tag_new_category_points,
    tag_errorbar_artists,
    tag_new_condition_artists,
)


def _resolve_display_column(df: pd.DataFrame, base_name: str) -> str:
    """Resolve legacy display columns and newer parameter-based labels."""
    candidates = []
    if base_name == "parameter_1":
        candidates = ["Parameter 1 Value", "Inducer 1 Concentration"]
    elif base_name == "parameter_2":
        candidates = ["Parameter 2 Value", "Inducer 2 Concentration"]

    for candidate in candidates:
        if candidate in df.columns:
            return candidate
    return f"{base_name} Concentration"


def plot_CFU_graph(
                   grouped: pd.DataFrame,
                   final_combined_df: pd.DataFrame, 
                   experiment_path: str,
                   wavelength_list: list,
                   norm_string: list,
                   config) ->                           None:
    wavelength_list = order_readouts_by_od(wavelength_list)
    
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
    output_stem = config.get('output_stem', 'graphs')
    pdf_file_path = os.path.join(results_folder, f'{output_stem}.pdf')
    svg_stem = output_stem
    page_index = 1



# ====================================================================================================
# ====================================================================================================

    # # Assign color to each unique_label (Parameter 1, hashings)
    # ind1_unique_values = sorted(grouped.loc[grouped['Control'] == 'experimental', 'Parameter 1 Value'].unique())
    # experimental_palette_1 = config['palettes']['experimental']['hashing']
    # if len(ind1_unique_values) > len(experimental_palette_1):
    #     raise ValueError(f"Not enough hatch patterns defined for Parameter 1 levels "
    #                  f"({len(ind1_unique_values)} levels but only {len(experimental_palette_1)} patterns).")
    
    # ind1_pattern_mapping = dict(zip(ind1_unique_values, experimental_palette_1))
    # # print(f'map: {ind1_pattern_mapping}')


    # # Assign color to each unique_label (Parameter 2, gradients)
    # ind2_unique_values = sorted(grouped.loc[grouped['Control'] == 'experimental', 'Parameter 2 Value'].unique())
    # experimental_palette_2 = config['palettes']['experimental'][config['light_color_1']]
    # if len(ind2_unique_values) != len(experimental_palette_2):
    #     raise ValueError(f"Mismatch in 'Parameter 2 Value' values ({len(ind2_unique_values)}) and "
    #                  f"number of shades in assigned palette ({len(experimental_palette_2)}).")

    # ind2_color_mapping = dict(zip(ind2_unique_values, experimental_palette_2))
    # # print(f'map: {ind2_color_mapping}')

# ====================================================================================================
# ====================================================================================================

    # Automatize gradient generation
    # if R/G/B -> exp_hue = [low, high]
    # if exp_cond = n -> len(unique_values) == n, unique_values = [low, ..., high]
    # 

    
    # TODO: Add an additional step in which it sees whether there is 1 or 2 parameters. If 2, assign a palette per parameter
    
    
    
    gradient_by = config['color_mapping']['gradient_by']
    gradient_value_column = _resolve_display_column(grouped, gradient_by)
    gradient_units = config.get(f"{gradient_by}_units", config.get(f"inducer_{gradient_by[-1]}_units", ""))

    if config['color_mapping']['use_gradient']:
        
        unique_values = sorted(grouped.loc[grouped['Control'] == 'experimental', gradient_value_column].unique())
        color_palette = config['palettes']['experimental'].get(config['color_mapping']['gradient_palette'], [])
        
        if len(unique_values) != len(color_palette):
            raise ValueError(f"Mismatch in '{gradient_value_column}' values ({len(unique_values)}) and "
                             f"number of shades in assigned palette '{config['color_mapping']['gradient_palette']}' ({len(color_palette)}).")
        
        color_mapping = dict(zip(unique_values, color_palette))
        
    else:
        
        # Apply a flat color to all unique experimental conditions
        unique_values = sorted(grouped.loc[grouped['Control'] == 'experimental', gradient_value_column].unique())
        color_mapping = {val: config['color_mapping']['flat_color'] for val in unique_values}




    # Step 2: Create bar color dictionary
    # bar_color_dict = {}
    # for idx, row in grouped.iterrows():
    #     if row['Control'] == 'negative':
    #         bar_color_dict[row['unique_label']] = config['palettes']['control']['negative']
    #     elif row['Control'] == 'positive':
    #         bar_color_dict[row['unique_label']] = config['palettes']['control']['positive']
    #     elif row['Control'] == 'experimental':
    #         conc = row['Parameter 2 Value']
    #         bar_color_dict[row['unique_label']] = ind2_color_mapping.get(conc, '#ff00ff')  # fallback color if not found

    

# If adding hatching, choose the hatch pattern from the Parameter 1 value under each if/elif branch.
    bar_style_dict = {}
    # for _, row in grouped.iterrows():
    #     unique_label = row['unique_label']
    #     control_type = row['Control']
    
    #     if control_type == 'negative':
            
    #         bar_style_dict[unique_label] = {
    #             'color': config['palettes']['control']['negative'],
    #             # 'hatch': hatch,
    #         }
    #     elif control_type == 'positive':
    #         bar_style_dict[unique_label] = {
    #             'color': config['palettes']['control']['positive'],
    #             # 'hatch': hatch,
    #         }
    #     elif control_type == 'experimental':
    #         ind2_conc = row['Parameter 2 Value']
    #         ind1_conc = row['Parameter 1 Value']
    #         bar_style_dict[unique_label] = {
    #             'color': ind2_color_mapping.get(ind2_conc, '#ff00ff'),  # fallback color
    #             #'hatch': ind1_pattern_mapping.get(ind1_conc, '')        # fallback no pattern
    #         }
    
    for _, row in grouped.iterrows():
        unique_label = row['unique_label']
        control_type = row['Control']
    
        if control_type == 'negative':
            bar_style_dict[unique_label] = {
                'color': config['palettes']['control']['negative'],
            }
        elif control_type == 'positive':
            bar_style_dict[unique_label] = {
                'color': config['palettes']['control']['positive'],
            }
        elif control_type == 'experimental':
            gradient_val = row[gradient_value_column]
            bar_style_dict[unique_label] = {
                'color': color_mapping.get(gradient_val, '#ff00ff'),  # fallback to magenta
            }
    
    
    
    bar_palette = {k: v['color'] for k, v in bar_style_dict.items()}
    #print(bar_palette)
    
    
    # LEGEND

    # Track which labels and colors we've already added
    legend_items = {}
    legend_conditions = {}
    
    
    # Go through the grouped DataFrame and record Control-based entries
    # for idx, row in grouped.iterrows():
        
    #     control_type = row['Control']
    #     if control_type in ['negative', 'positive']:
    #         label = f"{control_type.capitalize()} Control"
    #         color = config['palettes']['control'][control_type]
    #     elif control_type == 'experimental':
    #         conc = row['Parameter 2 Value']
    #         label = f"{conc}{config['parameter_2_units']} {config['light_color_1'].capitalize()}"
    #         color = ind2_color_mapping.get(conc, '#ff00ff')  # fallback magenta if not found
    #     else:
    #         continue  # skip unrecognized control types
    
    #     # Avoid duplicates
    #     if label not in legend_items:
    #         legend_items[label] = color
    
    
    for _, row in grouped.iterrows():
        control_type = row['Control']
    
        if control_type in ['negative', 'positive']:
            label = f"{control_type.capitalize()} Control"
            color = config['palettes']['control'][control_type]
    
        elif control_type == 'experimental':
            gradient_val = row[gradient_value_column]
            label = f"{gradient_val}{gradient_units} {config[gradient_by]}"
            color = color_mapping.get(gradient_val, '#ff00ff')
    
        else:
            continue

        if label not in legend_items:
            legend_items[label] = color
        condition_id = str(row.get("unique_label", "")).strip()
        if condition_id:
            legend_conditions.setdefault(label, []).append(condition_id)
    
    # Create the legend handles
    legend_handles = [
        mpatches.Patch(color=color, label=label)
        for label, color in legend_items.items()
                    ]
    legend_condition_ids = {
        label: tuple(dict.fromkeys(condition_ids))
        for label, condition_ids in legend_conditions.items()
    }
    
    # Check count for jitter value
    if max(grouped['count']) > 3:
        jitter_value = True
    else:
        jitter_value = False

    grouped = sort_controls_first(grouped, config)
    final_combined_df = sort_controls_first(final_combined_df, config)
    config = dict(config)
    config["_plot_recipe_context"] = condition_recipe_context(
        grouped,
        plot_family="cfu",
        recompute_controls={
            "normalization": "df_transform",
            "aggregation": "df_transform",
        },
    )
        
        
    # # Calculate final timepoint for graphing
    # if config['line_graph_range'] == -1:
    #     line_graph_range = max(grouped['Time'])
    # else:
    #     line_graph_range = config['line_graph_range']
        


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
        




        # One canonical all-condition page per plot type.  Its explicitly
        # tagged artists let Run Hub recreate a condition subset as an
        # immutable plot iteration.
        for cond_rep, df_cr in [("All Conditions", grouped)]:
            
            # TODO: Edit this, no wavelengths are being added
            for i, wavelength in enumerate(wavelength_list):
            
                if i == 0: 
                    
                    # Mean Wavelength #1 (OD600)
                    plt.figure(figsize=(16, 8))
                    
                    for unique_label in df_cr['unique_label'].unique():
                        
                        subset = df_cr[df_cr['unique_label'] == unique_label]
        
        
                        # Calculate final timepoint for graphing
                        if config['line_graph_range'] == -1:
                            # last position (integer)
                            pos = len(subset) - 1
                        else:
                            # find the first row where Time matches the requested value
                            mask = (subset['Time'] == config['line_graph_range'])
                            if not mask.any():
                                # find nearest time:
                                pos = (subset['Time'].sub(config['line_graph_range']).abs().to_numpy().argmin())
                            else:
                                # integer position of the first match
                                pos = mask.to_numpy().nonzero()[0][0]
                        
                        # slice up to and including that row
                        subset = subset.iloc[:pos+1]
                        
                        
                        # Timeline Graph
                        artists_before = artist_snapshot(plt.gca())
                        sns.lineplot(
                            data =      subset,
                            x =         'Time',
                            y =         f'mean_{wavelength}',
                            marker =    config['line_plot']['marker'],
                            hue =       'unique_label',
                            palette =   bar_palette
                        )
                        plt.fill_between(
                                        subset['Time'],
                                        subset[f'mean_{wavelength}'] - subset[f'std_{wavelength}'],
                                        subset[f'mean_{wavelength}'] + subset[f'std_{wavelength}'],
                            alpha =     config['line_plot']['fill']['alpha'])
                        tag_new_condition_artists(plt.gca(), artists_before, str(unique_label))
                    
                    
            
                    # TODO: overlay controllers
            
                    ax = plt.gca()
            
                    # Figure Customizations
                    
                    # # Shift x-ticks
                    # if config['line_plot']['xtick_shift'] != 0:
                        
                    #     xtick_shift = (subset['Time'] - config['line_plot']['xtick_shift']).reset_index(drop=True)
                        
                    #     xtick_range = np.linspace(
                    #                     start = xtick_shift.iloc[0],
                    #                     stop  = xtick_shift.iloc[-1],
                    #                     num   = config['line_plot']['xtick_size']).tolist()
                    #     ax.set_xticks(xtick_shift)
                    #     ax.set_xticklabels(xtick_range, rotation=config['bar_plot']['xtick_rotation'])
            
                    # # Legend
                    setattr(plt.gca(), "_experiment_legend_conditions", legend_condition_ids)
                    plt.legend(handles =    legend_handles,
                                title =      config['line_plot']['legend']['title'],
                                loc =        config['line_plot']['legend']['loc'])
            
                    plt.title(f'{cond_rep} - {wavelength} per Condition', size = config['line_plot']['axes_titlesize'])
                    plt.xlabel(config['line_plot']['xlabel'])
                    plt.ylabel(config['line_plot']['ylabel_wl'][i])
                    plt.tight_layout()
                    
                    save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index, recipe_context=config.get("_plot_recipe_context"))
                    page_index += 1
                    plt.close()
            
            # ====================================================================================================
            # ====================================================================================================
            
            # Reporter-specific cases
            
                if i > 0: 
                
                        
                    # Mean Wavelength (Reporters)
                    plt.figure(figsize=(16, 8))
                    
                    for unique_label in df_cr['unique_label'].unique():
                        
                        subset = df_cr[df_cr['unique_label'] == unique_label]

                        # Calculate final timepoint for graphing
                        if config['line_graph_range'] == -1:
                            # last position (integer)
                            pos = len(subset) - 1
                        else:
                            # find the first row where Time matches the requested value
                            mask = (subset['Time'] == config['line_graph_range'])
                            if not mask.any():
                                # handle "not found" gracefully (choose one):
                                # 1) fallback to last:
                                # pos = len(subset) - 1
                                # 2) OR find nearest time:
                                pos = (subset['Time'].sub(config['line_graph_range']).abs().to_numpy().argmin())
                            else:
                                # integer position of the first match
                                pos = mask.to_numpy().nonzero()[0][0]
                        
                        # slice up to and including that row
                        subset = subset.iloc[:pos+1]
                        
                        # Timeline Graph
                        artists_before = artist_snapshot(plt.gca())
                        sns.lineplot(
                            data =      subset,
                            x =         'Time',
                            y =         f'mean_{wavelength}',
                            marker =    config['line_plot']['marker'],
                            hue =       'unique_label',
                            palette =   bar_palette
                        )
                        plt.fill_between(
                                        subset['Time'],
                                        subset[f'mean_{wavelength}'] - subset[f'std_{wavelength}'],
                                        subset[f'mean_{wavelength}'] + subset[f'std_{wavelength}'],
                            alpha =     config['line_plot']['fill']['alpha'])
                        tag_new_condition_artists(plt.gca(), artists_before, str(unique_label))
                    
            
                    # TODO: overlay controllers
                    
                    # ax = plt.gca()

                    # Figure Customizations
                    # ax.set_xticks(range(len(grouped)))
                    # ax.set_xticklabels(grouped['plotting_label'], rotation=config['bar_plot']['xtick_rotation'])
            
                    # # Legend
                    setattr(plt.gca(), "_experiment_legend_conditions", legend_condition_ids)
                    plt.legend(handles =    legend_handles,
                                title =      config['line_plot']['legend']['title'],
                                loc =        config['line_plot']['legend']['loc'])
            
                    plt.title(f'{cond_rep} - {wavelength} per Condition', size = config['line_plot']['axes_titlesize'])
                    plt.xlabel(config['line_plot']['xlabel'])
                    plt.ylabel(config['line_plot']['ylabel_wl'][i])
                    plt.tight_layout()
                    
                    save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index, recipe_context=config.get("_plot_recipe_context"))
                    page_index += 1
                    plt.close()
                    
                    # ====================================================================================================
                    # ====================================================================================================
                    
                    # Normalized Wavelength (Reporters / OD600)
                    plt.figure(figsize=(16, 8))
                    
                    for unique_label in df_cr['unique_label'].unique():
                        
                        subset = df_cr[df_cr['unique_label'] == unique_label]


                        # Calculate final timepoint for graphing
                        if config['line_graph_range'] == -1:
                            # last position (integer)
                            pos = len(subset) - 1
                        else:
                            # find the first row where Time matches the requested value
                            mask = (subset['Time'] == config['line_graph_range'])
                            if not mask.any():
                                # handle "not found" gracefully (choose one):
                                # 1) fallback to last:
                                # pos = len(subset) - 1
                                # 2) OR find nearest time:
                                pos = (subset['Time'].sub(config['line_graph_range']).abs().to_numpy().argmin())
                            else:
                                # integer position of the first match
                                pos = mask.to_numpy().nonzero()[0][0]
                        
                        # slice up to and including that row
                        subset = subset.iloc[:pos+1]
                        
                        # Timeline Graph
                        artists_before = artist_snapshot(plt.gca())
                        sns.lineplot(
                            data =      subset,
                            x =         'Time',
                            y =         f'mean_{norm_string[i-1]}',
                            marker =    config['line_plot']['marker'],
                            hue =       'unique_label',
                            palette =   bar_palette
                        )
                        plt.fill_between(
                                        subset['Time'],
                                        subset[f'mean_{norm_string[i-1]}'] - subset[f'std_{norm_string[i-1]}'],
                                        subset[f'mean_{norm_string[i-1]}'] + subset[f'std_{norm_string[i-1]}'],
                            alpha =     config['line_plot']['fill']['alpha'])
                        tag_new_condition_artists(plt.gca(), artists_before, str(unique_label))
                    
            
                    # TODO: overlay controllers
                    
                    # ax = plt.gca()

                    # Figure Customizations
                    # ax.set_xticks(range(len(grouped)))
                    # ax.set_xticklabels(grouped['plotting_label'], rotation=config['bar_plot']['xtick_rotation'])
            
                    # # Legend
                    setattr(plt.gca(), "_experiment_legend_conditions", legend_condition_ids)
                    plt.legend(handles =    legend_handles,
                                title =      config['line_plot']['legend']['title'],
                                loc =        config['line_plot']['legend']['loc'])
            
                    plt.title(f'{cond_rep} - {norm_string[i-1]} per Condition', size = config['line_plot']['axes_titlesize'])
                    plt.xlabel(config['line_plot']['xlabel'])
                    plt.ylabel(f'{norm_string[i-1]}')
                    plt.tight_layout()
                    
                    save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index, recipe_context=config.get("_plot_recipe_context"))
                    page_index += 1
                    plt.close()
                    
                    # ====================================================================================================
                    # ====================================================================================================
                    
                    # Fold-change Wavelength (Reporters / Negative Control)
                    plt.figure(figsize=(16, 8))
                    
                    for unique_label in df_cr['unique_label'].unique():
                        
                        subset = df_cr[df_cr['unique_label'] == unique_label]
                        
                        # Calculate final timepoint for graphing
                        if config['line_graph_range'] == -1:
                            # last position (integer)
                            pos = len(subset) - 1
                        else:
                            # find the first row where Time matches the requested value
                            mask = (subset['Time'] == config['line_graph_range'])
                            if not mask.any():
                                # handle "not found" gracefully (choose one):
                                # 1) fallback to last:
                                # pos = len(subset) - 1
                                # 2) OR find nearest time:
                                pos = (subset['Time'].sub(config['line_graph_range']).abs().to_numpy().argmin())
                            else:
                                # integer position of the first match
                                pos = mask.to_numpy().nonzero()[0][0]
                        
                        # slice up to and including that row
                        subset = subset.iloc[:pos+1]
                        
                        # Timeline Graph
                        artists_before = artist_snapshot(plt.gca())
                        sns.lineplot(
                            data =      subset,
                            x =         'Time',
                            y =         f'mean_{norm_string[i-1]} - fold/ref',
                            marker =    config['line_plot']['marker'],
                            hue =       'unique_label',
                            palette =   bar_palette
                        )
                        tag_new_condition_artists(plt.gca(), artists_before, str(unique_label))
                        # plt.fill_between(
                        #                 subset['Time'],
                        #                 subset[f'mean_{norm_string[i-1]} - fold/ref'] - subset[f'std_{norm_string[i-1]} - fold/ref'],
                        #                 subset[f'mean_{norm_string[i-1]} - fold/ref'] + subset[f'std_{norm_string[i-1]} - fold/ref'],
                        #     alpha =     config['line_plot']['fill']['alpha'])
                    
            
                    # TODO: overlay controllers
                    
                    # ax = plt.gca()

                    # Figure Customizations
                    # ax.set_xticks(range(len(grouped)))
                    # ax.set_xticklabels(grouped['plotting_label'], rotation=config['bar_plot']['xtick_rotation'])
            
                    # # Legend
                    setattr(plt.gca(), "_experiment_legend_conditions", legend_condition_ids)
                    plt.legend(handles =    legend_handles,
                                title =      config['line_plot']['legend']['title'],
                                loc =        config['line_plot']['legend']['loc'])
            
                    plt.title(f'{cond_rep} - {wavelength} Fold Change per Condition', size = config['line_plot']['axes_titlesize'])
                    plt.xlabel(config['line_plot']['xlabel'])
                    plt.ylabel(f'{wavelength} Fold Change (Relative to Negative Control)')
                    plt.tight_layout()
                    
                    save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index, recipe_context=config.get("_plot_recipe_context"))
                    page_index += 1
                    plt.close()
                
                    # ====================================================================================================
                    # ====================================================================================================

                    # Time-point wavelength readout
                    # TODO: split into conditions?
                
                
                
                for snapshot_time in config['snapshot_time']:
                    
                    if snapshot_time == -1:
                        snapshot_time = max(grouped['Time'])
                    
                    subset = grouped[
                        (grouped['Time'].sub(snapshot_time).abs() < 1e-6)
                    ]
                    
                    ind_subset = final_combined_df[
                        (final_combined_df['Time'].sub(snapshot_time).abs() < 1e-6)
                    ]
                    
                    # # If you're doing a snapshot plot, match the same time filter
                    # if 'snapshot_time' in config and config['snapshot_time'] is not None:
                    #     ind_subset = ind_subset[ind_subset['Time'] == config['snapshot_time']]
                        
                    
                    plt.figure(figsize=(16, 8))
                    ax = plt.gca()
                    condition_ids = tuple(str(value) for value in subset["unique_label"].tolist())
                    
                    # Bar Plot (Reporter)
                    artists_before = artist_snapshot(ax)
                    sns.barplot(
                        data =      subset,
                        x =         'plotting_label',
                        y =         f'mean_{wavelength}',
                        hue =       'unique_label',
                        width =     config['bar_plot']['bar_width'],
                        errorbar =  None,  # Do not aggregate
                        palette =   bar_palette
                        )
                    tag_new_category_bars(ax, artists_before, condition_ids)
                    
                    # # TODO: Bar Plot (OD600)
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
                    error_container = plt.errorbar(
                        x =         range(len(subset)),
                        y =         subset[f'mean_{wavelength}'],
                        yerr =      subset[f'std_{wavelength}'],
                        fmt =       'none',
                        capsize =   5,
                        color =     'black'
                        )
                    tag_errorbar_artists(error_container, condition_ids)
    
                    ax = plt.gca()
                    
                    # Data Labels
                    if config['bar_plot']['data_labels']:
                        for container in ax.containers:
                            if hasattr(container, "datavalues"):
                                labels = ax.bar_label(container, fmt='%.2f', padding = config['bar_plot']['error_bars']['label_padding'])
                                for label in labels:
                                    label.set_bbox(dict(facecolor='white', edgecolor='none', boxstyle='round,pad=0.1'))
                    
                    # Individual Data Points
                    artists_before = artist_snapshot(ax)
                    sns.stripplot(
                        data =      ind_subset,
                        x =         'plotting_label',
                        y =         wavelength,
                        color =     'black',
                        size =      config['bar_plot']['ind_data_points']['size'],
                        jitter =    jitter_value,
                        dodge =     False,
                        alpha =     0.6,
                        ax =        ax
                    )
                    tag_new_category_points(ax, artists_before, condition_ids)
                    
                    # Legend
                    setattr(plt.gca(), "_experiment_legend_conditions", legend_condition_ids)
                    plt.legend(handles =    legend_handles,
                               title =      config['bar_plot']['legend']['title'],
                               loc =        config['bar_plot']['legend']['loc'])
                    
                    # Figure Customizations
                    ax.set_xticks(range(len(subset)))
                    ax.set_xticklabels(subset['plotting_label'], rotation=config['bar_plot']['xtick_rotation'])
    
                    plt.title(f"{cond_rep} - {wavelength} per Condition ({snapshot_time:.2f}h Timepoint)", 
                              size = config['bar_plot']['axes_titlesize'])
                    plt.xlabel(config['bar_plot']['xlabel'])
                    plt.ylabel(config['bar_plot']['ylabel_wl'][1])
                    plt.tight_layout()
                    
                    save_figure_pdf_and_svg(pdf, results_folder, svg_stem, page_index, recipe_context=config.get("_plot_recipe_context"))
                    page_index += 1
                    plt.close()
                    
        
        
        # ====================================================================================================
        # ====================================================================================================       
        
        
        




    print(f"✅ Graphs saved to: {pdf_file_path}")
