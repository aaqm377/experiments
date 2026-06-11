#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Aug  8 14:37:42 2025

@author: andres

1) Performing normalization and basis statistics on data.
2) Exporting data files with individual and grouped conditions.
"""

# ====================================================================================================

from typing import Tuple
import pandas as pd                     # Data Analysis
import os
import sys
import numpy as np

def df_transform_data(
                      results_folder: str, 
                      final_combined_df: pd.DataFrame, 
                      wavelength_list:   list,
                      config) ->                        Tuple[pd.DataFrame,
                                                              pd.DataFrame,
                                                              list]:
    
                                                              
    # Remove rows with empty cells in the "Condition" column
    final_combined_df = final_combined_df.drop(
                                final_combined_df[final_combined_df[['condition', 'reporter']].isna().all(axis=1)].index
                                )    
    
    # Add 'Condition_Reporter' Column
    def combine_condition_reporter(row):
        cond = row['condition']
        rep = row['reporter']
    
        if pd.notna(cond) and pd.notna(rep) and rep != '':
            return f"{cond}{chr(10)}{rep}"
        elif pd.notna(cond):
            return cond
        elif pd.notna(rep) and rep != '':
            return rep
        else:
            return np.nan

    final_combined_df['condition_reporter'] = final_combined_df.apply(combine_condition_reporter, axis=1)


    # Composite label for ANALYSIS
    final_combined_df['unique_label'] = (
          final_combined_df['condition_reporter'] + "\n"
        + final_combined_df['inducer_1'] + " (" + final_combined_df['inducer_1_concentration'].astype(int).astype(str) + config['inducer_1_units'] + ") \n"
        + final_combined_df['inducer_2'] + " (" + final_combined_df['inducer_2_concentration'].astype(int).astype(str) + config['inducer_2_units'] + ")" 
    )
    
    
    
    
    # Composite label for PLOTTING
    # Start with an empty column
    final_combined_df['plotting_label'] = ''
    
    # Define mapping from config keys to dataframe columns (and formatting rules)
    # TEMPLATE for adding new label parts:
        # 'yaml_key': lambda row: f"{row['ColumnName']}{optional_formatting}"
        #   - 'yaml_key' must match config['plotting_label'][yaml_key] in YAML
        #   - Access the DataFrame column(s) you want (row['...'])
        #   - Apply formatting as needed, e.g. add units or parentheses
        #   - Return a string; leave logic for NaN/empty handling to the main loop
        # Example:
        # 'strain': lambda row: f"Strain: {row['Strain']}"

    label_parts = {
        'condition':            lambda row: row['condition'],
        'reporter':             lambda row: row['reporter'],
        'condition_reporter':   lambda row: f"{row['condition']} ({row['reporter']})",
        'inducer_1':            lambda row: f"{row['inducer_1']} ({int(row['inducer_1_concentration'])}{config['inducer_1_units']})",
        'inducer_2':            lambda row: f"{row['inducer_2']} ({int(row['inducer_2_concentration'])}{config['inducer_2_units']})"
    }
    
    # Build the label row by row
    def make_label(row):
        parts = []
        for key, include in config['plotting_label'].items():
            if include and key in label_parts:
                val = label_parts[key](row)
                if pd.notna(val) and val != '':
                    parts.append(str(val))
        return "\n".join(parts)
    
    final_combined_df['plotting_label'] = final_combined_df.apply(make_label, axis=1)
    
                                                              
                                                              
# ====================================================================================================
# Modify this as template.xlsx changes
# ====================================================================================================    
    
    # Define which columns are the keys (used to match rows)
    key_columns = ['position', 
                   'time', 
                   'condition', 
                   'reporter',
                   'selection', 
                   'inducer_1', 
                   'inducer_1_concentration',
                   'inducer_2', 
                   'inducer_2_concentration',
                   'replicate', 
                   'control', 
                   'reference',
                   'condition_reporter',
                   'unique_label',
                   'plotting_label']
    
# ====================================================================================================
# Modify this as template.xlsx changes
# ====================================================================================================    
    
    
    # Round 'time' values for proper matching
    final_combined_df['time'] = [round(val, 5) for val in final_combined_df['time']]
    
    
    # Combine duplicated rows with NaNs into one row using groupby and first non-null values
    final_combined_df = final_combined_df.groupby(key_columns, dropna=False).first().reset_index()
    
    
    # Handle missing metadata
    final_combined_df['selection'] = final_combined_df['selection'].fillna('none')
    final_combined_df['inducer_1'] = final_combined_df['inducer_1'].fillna('none')
    final_combined_df['inducer_2'] = final_combined_df['inducer_2'].fillna('none')
    
    
    # Convert values to numeric
    for col in ['time', wavelength_list[0], wavelength_list[1]]:
        final_combined_df[col] = pd.to_numeric(final_combined_df[col], errors='coerce')
    
    
    # Blank subtraction
    blank_median = final_combined_df.loc[
        final_combined_df['condition'].str.lower() == 'blank',
        final_combined_df.columns[final_combined_df.columns == wavelength_list[0]][0]
    ].median()
    
    if pd.notna(blank_median):
        final_combined_df[wavelength_list[0]] -= blank_median


# ====================================================================================================
# ====================================================================================================
# For loop for wavelength


    # Calculating normalized Wavelength/OD600
    # norm_string = f'{wavelength_list[1]}/{wavelength_list[0]}'  # wavelength_list[0] = OD600
    norm_string = [f'{val}/{wavelength_list[0]}' for val in wavelength_list[1:]]

    for i, wavelength in enumerate(wavelength_list):
        
        if i > 0:
            final_combined_df[norm_string[i-1]] = final_combined_df[wavelength_list[i]]/final_combined_df[wavelength_list[0]]
    
    
            # Grouping and statistics
            grouped = final_combined_df.groupby(
                ['time',
                 'condition', 
                 'reporter',
                 'selection', 
                 'inducer_1', 
                 'inducer_1_concentration', 
                 'inducer_2', 
                 'inducer_2_concentration',
                 'control',
                 'reference',
                 'condition_reporter',
                 'unique_label',
                 'plotting_label'],
                dropna=False
                ).agg(
                mean_wl1  = (wavelength_list[0], 'mean'),   # wl1 = OD600
                std_wl1   = (wavelength_list[0], 'std'),
                mean_wl2  = (wavelength_list[i], 'mean'),
                std_wl2   = (wavelength_list[i], 'std'),
                mean_norm = (norm_string[i-1],   'mean'),   # norm = wl2/wl1 = wl2/OD600
                std_norm  = (norm_string[i-1],   'std'),
                count     = (wavelength_list[0], 'size')
            ).reset_index()
                    
            
            # Rename columns
            grouped.rename(columns = {'mean_wl1'  : f'mean_{wavelength_list[0]}',
                                      'std_wl1'   : f'std_{wavelength_list[0]}',
                                      'mean_wl2'  : f'mean_{wavelength_list[i]}',
                                      'std_wl2'   : f'std_{wavelength_list[i]}',
                                      'mean_norm' : f'mean_{norm_string[i-1]}',
                                      'std_norm'  : f'std_{norm_string[i-1]}'
                                      },
                           inplace = True)
                    
                    
            # Fill any missing group values
            grouped[f'std_{wavelength_list[0]}'] = grouped.groupby(['condition_reporter', 'selection', 'inducer_1', 'inducer_2', 'time'])[f'std_{wavelength_list[0]}'].transform(lambda x: x.fillna(x.mean()))
            grouped[f'std_{wavelength_list[i]}'] = grouped.groupby(['condition_reporter', 'selection', 'inducer_1', 'inducer_2', 'time'])[f'std_{wavelength_list[i]}'].transform(lambda x: x.fillna(x.mean()))
            grouped[f'std_{norm_string[i-1]}']   = grouped.groupby(['condition_reporter', 'selection', 'inducer_1', 'inducer_2', 'time'])[f'std_{norm_string[i-1]}'].transform(lambda x: x.fillna(x.mean()))
            
        
            # Calculating normalized wavelength/reference
            fold_string = f"{norm_string[i-1]} - fold/ref"
            
            
            # TODO: Add a for loop that subset per Condition + Inducer 1 + Inducer 2?
            if not (grouped['reference'] == 'ref').any():
                raise ValueError("'ref' not found in Reference column.")
    
            mean_ref_value = grouped.loc[grouped['reference'] == 'ref', f'mean_{wavelength}'].values[0]  # TODO: for loop for wavelength
            grouped[f'mean_{fold_string}'] = grouped[f'mean_{wavelength}'] / mean_ref_value                        # TODO: for loop for wavelength
            final_combined_df[f'mean_{fold_string}'] = final_combined_df[wavelength] / mean_ref_value              # TODO: for loop for wavelength
            
            # TODO: CHECK MATH ON THIS
            # std_ref_value = grouped.loc[grouped['Reference'] == 'ref', f'std_{wavelength}'].values[0]  # TODO: for loop for wavelength
            # grouped[f'std_{fold_string}'] = grouped[f'std_{wavelength}'] / std_ref_value                        # TODO: for loop for wavelength
            # final_combined_df[f'std_{fold_string}'] = final_combined_df[wavelength] / std_ref_value              # TODO: for loop for wavelength
            


# ====================================================================================================
# ====================================================================================================


   
    
    # Export 'grouped' and 'final_combined_df' sheets
    output_path = os.path.join(results_folder, 'final_data.xlsx')
    
    
    # Check if running inside a debugger
    if sys.gettrace() is not None:
        # Debug mode: write lighter CSVs to avoid Excel I/O slowdown
        print("[DEBUG MODE] Writing small CSV samples instead of full Excel to avoid debugger timeout.")
        grouped.head(100).to_csv(os.path.join(results_folder, 'grouped_sample.csv'))
        final_combined_df.head(100).to_csv(os.path.join(results_folder, 'final_combined_sample.csv'))
    else:
        # Normal mode: write full Excel
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            grouped.to_excel(writer, sheet_name='grouped_df', index=True)
            final_combined_df.to_excel(writer, sheet_name='final_combined_df', index=True)

    



    return grouped, final_combined_df, norm_string