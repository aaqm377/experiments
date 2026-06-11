#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 11 10:57:01 2025

@author: andres

Extracting plate reader wavelength readings from single snapshot data.
2) Performing normalization and basis statistics on data.
3) Exporting data files with individual and grouped conditions.
"""

# ====================================================================================================

# from datetime import timedelta
from typing import Tuple
import pandas as pd                     # Data Analysis
import datetime
import os

def extract_2_wavelengths_snap_data(
                                    file_path: str,
                                    config) ->              Tuple[pd.DataFrame,  
                                                                  list]:
    
    
    # Load the Excel file
    excel_file = pd.ExcelFile(file_path)
    
    

    
    

    
   
    # Loop through each sheet in the Excel file
    for sheet_num, sheet_name in enumerate(excel_file.sheet_names):
        
        # List to store combined DataFrames for each sheet
        combined_dfs = []
        
        
        # Extract data from sheet
        df = excel_file.parse(sheet_name, header=None)
    
    
        # Dictionary to store the stacked DataFrames
        # tables_dict = {}
    

        # Variable to store time_0 from the first sheet
        first_time_0_value = None


        # Find time_0 by locating the "Time" cell in the first column and getting the value to the right
        time_row_index = df[df[0] == 'Time'].index[0]  # Locate the row with "Time" # DONT CHANGE TO LOWERCASE
        time_0 = df.iloc[time_row_index, 1]  # Get the value to the right of "Time"
        
        
        # Convert time_0 to numeric value (in hours)
        if isinstance(time_0, (pd.Timestamp, datetime.datetime)):
            time_0_value = time_0.hour + time_0.minute / 60 + time_0.second / 3600  # Convert to hours as float
        elif isinstance(time_0, datetime.time):
            time_0_value = time_0.hour + time_0.minute / 60 + time_0.second / 3600
        else:
            time_0_value = float(time_0)  # Convert to float if it's a string or numeric
        
        
        # If processing the first sheet and first_time_0_value is not set, store time_0_value
        if first_time_0_value is None:
            first_time_0_value = time_0_value
            
            
            
            
    
        # Initialize the row index to start searching from the beginning
        # current_row = 0
    
    
    
        # ### Step 1: Find the first occurrence of "Results" and process the Snapshot table ###
        
        # Create wavelength variable with names of different read wavelength_list
        wavelength_list = []
        for i, value in enumerate(df.iloc[:, 0]):
            if str(value).strip() == "Results":
                break  # Stop collecting once "Results" is found
            if str(value).strip() == "Read":
                right_value = df.iloc[i, 1]
                wavelength_list.append(str(right_value).strip()) 
        
        
        # Find the first occurrence of "Results"
        try:
            plate_row = df[df[0] == 'Results'].index[0]
        except IndexError:
            raise ValueError(f"No 'Results' found in sheet '{sheet_name}'.")
        
        
        # Move two columns to the right of the first column, then search down for the first occurrence of "1"
        search_col = df.columns[2]  # Column index 2 (3rd column)
        search_series = df.loc[plate_row + 1:, search_col]
        try:
            start_row = search_series[search_series == 1].index[0]
        except IndexError:
            raise ValueError(f"'1' not found in column {search_col} below 'Results' in sheet '{sheet_name}'.")
    
    
        # Find the column that contains "1" in the row after the 'Results' row
        try:
            start_col = df.loc[start_row].eq(1).idxmax()  # Finds the first column index with "1"
        except ValueError:
            print(f"'1' not found in the row after 'Results' in sheet '{sheet_name}'.")
            continue


        # Extract the desired columns and rows starting from the cell with "1"
        extracted_df = df.iloc[start_row: start_row + config['row_num'] * len(wavelength_list) + 1, 
                               start_col: start_col + config['col_num']                        + 1]
        
        
        # Set the column names to be the values in the first row of the extracted data
        column_names = extracted_df.iloc[0].values  # Extract the first row as column names
    
    
        # Create a new DataFrame with these column names and the rest of the data
        final_df = pd.DataFrame(extracted_df.values[1:], columns=column_names)
    
    
        # Create list of unique readouts in snapshot table
        readout_names = []
        seen = set()
        for val in final_df[final_df.columns[-1]]:  # skip first entry
            if val not in seen:
                readout_names.append(val)
                seen.add(val)
    
    
        # Create a dictionary with all of the data per wavelength measurement
        wl = {}
        for i, wavelength in enumerate(wavelength_list):
            
            # Filter final_df into wavelength tables based on the last column values
            wl[wavelength] = final_df[final_df.iloc[:, -1] == readout_names[i]].drop(columns=[final_df.columns[-1]])
            
            # Set the index to be letters
            wl[wavelength].index = list(config['index_num'])
            
            # Stack each table
            wl[wavelength] = wl[wavelength].stack().reset_index()
            
            # Rename columns for each stacked table
            wl[wavelength].columns = ['row', 'column', wavelength_list[i]]
            
            # Set index for each DataFrame
            wl[wavelength] = wl[wavelength].set_index(['row', 'column'])
            
            # Add Time to the index
            wl[wavelength]['time'] = time_0_value                           # Add a Time column with the numeric value
            wl[wavelength] = wl[wavelength].set_index('time', append=True)  # Append the Time to the index
            
            
            
            # Rename and reset index
            concatenated_df = wl[wavelength].reset_index()
        
            # Add 'Position', reindex, merge with template, and export
            concatenated_df['position'] = concatenated_df['row'] + concatenated_df['column'].astype(str)
            concatenated_df = concatenated_df.drop(columns=['row', 'column'])
            concatenated_df = concatenated_df.set_index('position')
            
            template_path = os.path.abspath(os.path.join(os.path.dirname(file_path), '..', 'template.xlsx'))
            
            
            
            
            
            
            
            # # Extract data from sheet
            # df = excel_file.parse(sheet_name, header=None)
            
            template_df = pd.read_excel(template_path, index_col='position')
            combined_df = concatenated_df.merge(template_df, left_index=True, right_index=True, how='outer', suffixes=('', '_template'))
            
            
            
            
            
            
            
            
            
            
            if first_time_0_value is not None:
                combined_df['time'] = combined_df['time'] - first_time_0_value
            #else:
                #print(f"Warning: 'time_0' not found for sheet '{sheet_name}'. Skipping time adjustment.")
            
            
            
            # Export and store
            print(f"Exported combined data for '{wavelength}' to 'results'.")
            combined_dfs.append(combined_df) # TODO: If several wavelength readout breaks with several sheets, consider moving this out of for loop
            
   
   
    
    # After processing all sheets, concatenate all combined DataFrames vertically
    final_combined_df = pd.concat(combined_dfs) 
    
    

    return final_combined_df, wavelength_list
