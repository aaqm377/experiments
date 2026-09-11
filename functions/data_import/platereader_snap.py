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
from pathlib import Path

from .template_compat import read_template_metadata
from functions.readouts import is_optical_density_readout


def _format_plate_column_label(value) -> str:
    """Return plate-reader column labels without Excel float artifacts."""
    if pd.isna(value):
        return ""
    try:
        numeric_value = float(value)
    except (TypeError, ValueError):
        return str(value).strip()
    if numeric_value.is_integer():
        return str(int(numeric_value))
    return str(value).strip()


def extract_2_wavelengths_snap_data(
                                    file_path: str,
                                    config) ->              Tuple[pd.DataFrame,  
                                                                  list]:
    
    
    # Load the Excel file
    excel_file = pd.ExcelFile(file_path)
    
    
    # List to store combined DataFrames for each sheet
    combined_dfs = []
    
    
    # Loop through each sheet in the Excel file
    for sheet_num, sheet_name in enumerate(excel_file.sheet_names):
        
        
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
            concatenated_df['position'] = (
                concatenated_df['row'].astype(str)
                + concatenated_df['column'].map(_format_plate_column_label)
            )
            concatenated_df = concatenated_df.drop(columns=['row', 'column'])
            concatenated_df = concatenated_df.set_index('position')
            
            template_path = os.path.abspath(os.path.join(os.path.dirname(file_path), '..', 'template.xlsx'))
            
            
            
            
            
            
            
            # # Extract data from sheet
            # df = excel_file.parse(sheet_name, header=None)
            
            #template_df = pd.read_excel(template_path, index_col='position')
            template_workbook = pd.ExcelFile(template_path)
            template_sheet_name = f'Sheet{sheet_num+1}'
            if template_sheet_name not in template_workbook.sheet_names:
                template_sheet_name = template_workbook.sheet_names[0]
            template_df = read_template_metadata(
                template_path,
                sheet_name=template_sheet_name,
            )
            combined_df = concatenated_df.merge(template_df, left_index=True, right_index=True, how='outer', suffixes=('', '_template'))
            
            
            
            
            
            
            
            
            
            
            if first_time_0_value is not None:
                combined_df['time'] = combined_df['time'] - first_time_0_value
            #else:
                #print(f"Warning: 'time_0' not found for sheet '{sheet_name}'. Skipping time adjustment.")
            
            
            
            # Export and store
            print(f"Exported combined data for '{wavelength} ({sheet_name})' to 'results'.")
        
            combined_dfs.append(combined_df) # TODO: If several wavelength readout breaks with several sheets, consider moving this out of for loop
            
   
   
    
    # After processing all sheets, concatenate all combined DataFrames vertically
    final_combined_df = pd.concat(combined_dfs) 
    
    

    return final_combined_df, wavelength_list


def extract_wavelength_2_source_snap_data(
    file_path: str,
    config,
) -> Tuple[pd.DataFrame, list]:
    """
    Prompt for two independent snapshot-source files, parse each one with the
    existing snapshot importer, and merge the resulting canonical dataframes on
    ``position``.

    The first source is treated as the OD/reference file. This helper assumes
    each source file contributes a single wavelength column. The returned
    dataframe keeps the same column contract expected by ``df_transform``.
    """

    def _list_xlsx_files(folder: Path, exclude: set[Path] | None = None) -> list[Path]:
        excluded = exclude or set()
        return sorted(
            path for path in folder.glob("*.xlsx")
            if path.name.startswith("~$") is False and path not in excluded
        )

    def _choose_from_terminal(
        prompt: str,
        candidates: list[Path],
        allow_multiple: bool = False,
    ) -> list[Path]:
        if not candidates:
            raise ValueError("No .xlsx files found for selection.")

        print(prompt)
        for idx, candidate in enumerate(candidates, start=1):
            print(f"  [{idx}] {candidate.name}")

        while True:
            if allow_multiple:
                response = input("Select one or more files by number, separated by commas: ").strip()
                if not response:
                    print(f"Enter one or more numbers between 1 and {len(candidates)}.")
                    continue

                selected_indexes: list[int] = []
                valid = True
                for token in response.split(","):
                    token = token.strip()
                    if not token.isdigit():
                        valid = False
                        break
                    index = int(token)
                    if index < 1 or index > len(candidates):
                        valid = False
                        break
                    if index not in selected_indexes:
                        selected_indexes.append(index)

                if valid and selected_indexes:
                    return [candidates[index - 1] for index in selected_indexes]

                print(f"Enter one or more numbers between 1 and {len(candidates)}.")
            else:
                response = input("Select a file by number: ").strip()
                if response.isdigit():
                    index = int(response)
                    if 1 <= index <= len(candidates):
                        return [candidates[index - 1]]

                print(f"Enter a number between 1 and {len(candidates)}.")

    raw_data_dir = Path(file_path).expanduser().resolve().parent if file_path else Path.cwd()
    if raw_data_dir.name != "raw_data":
        raw_data_dir = raw_data_dir / "raw_data"

    if not raw_data_dir.is_dir():
        raise ValueError(f"Could not find raw_data directory: {raw_data_dir}")

    raw_data_candidates = _list_xlsx_files(raw_data_dir)
    if not raw_data_candidates:
        raise ValueError(f"No .xlsx files found in raw_data directory: {raw_data_dir}")

    def _configured_source(key: str, candidates: list[Path]) -> Path | None:
        configured = config.get(key)
        if configured in (None, ""):
            return None
        if not isinstance(configured, str):
            raise ValueError(f"{key} must be a workbook filename.")
        resolved = raw_data_dir / configured
        if resolved not in candidates:
            available = ", ".join(path.name for path in candidates)
            raise ValueError(
                f"Configured {key} '{configured}' is not available in raw_data. "
                f"Available files: {available}"
            )
        return resolved

    od_reference_path = _configured_source(
        "od_reference_file",
        raw_data_candidates,
    )
    if od_reference_path is None:
        print("Select the OD/reference source first.")
        od_reference_path = _choose_from_terminal(
            "Choose the OD/reference .xlsx file from raw_data:",
            raw_data_candidates,
            allow_multiple=False,
        )[0]

    second_candidates = _list_xlsx_files(
        raw_data_dir,
        exclude={od_reference_path},
    )
    second_source_path = _configured_source(
        "second_source_file",
        second_candidates,
    )
    if second_source_path is None:
        second_source_path = _choose_from_terminal(
            "Choose the second wavelength .xlsx file from raw_data:",
            second_candidates,
            allow_multiple=False,
        )[0]

    od_reference_file = str(od_reference_path)
    second_source_file = str(second_source_path)

    od_df, od_wavelength_list = extract_2_wavelengths_snap_data(od_reference_file, config)
    second_df, second_wavelength_list = extract_2_wavelengths_snap_data(second_source_file, config)

    if len(od_wavelength_list) != 1:
        raise ValueError(
            f"OD/reference source '{od_reference_file}' produced {len(od_wavelength_list)} wavelengths. "
            "This helper expects exactly one wavelength per source file."
        )
    if len(second_wavelength_list) != 1:
        raise ValueError(
            f"Second source '{second_source_file}' produced {len(second_wavelength_list)} wavelengths. "
            "This helper expects exactly one wavelength per source file."
        )

    od_wavelength = od_wavelength_list[0]
    second_wavelength = second_wavelength_list[0]

    if not is_optical_density_readout(od_wavelength):
        raise ValueError(
            "The OD/reference source resolved to "
            f"'{od_wavelength}', not OD600 or OD700. Select the OD workbook "
            "as the first source."
        )

    if od_wavelength == second_wavelength:
        raise ValueError(
            "The OD/reference file and the second source file resolved to the same wavelength name. "
            "Please provide two distinct source files."
        )

    def _normalize_position_dataframe(df: pd.DataFrame) -> pd.DataFrame:
        normalized = df.copy()

        if 'position' not in normalized.columns:
            normalized = normalized.reset_index()

        if 'position' not in normalized.columns and normalized.columns.size > 0:
            first_col = normalized.columns[0]
            normalized = normalized.rename(columns={first_col: 'position'})

        if 'position' not in normalized.columns:
            raise ValueError("Could not locate a 'position' column after resetting the index.")

        return normalized

    od_df = _normalize_position_dataframe(od_df)
    second_df = _normalize_position_dataframe(second_df)

    if od_df['position'].duplicated().any():
        raise ValueError(
            f"OD/reference source '{od_reference_file}' contains duplicate positions. "
            "This merge path expects one row per position."
        )
    if second_df['position'].duplicated().any():
        raise ValueError(
            f"Second source '{second_source_file}' contains duplicate positions. "
            "This merge path expects one row per position."
        )

    od_positions = set(od_df['position'].dropna().tolist())
    second_positions = set(second_df['position'].dropna().tolist())
    if od_positions != second_positions:
        missing_from_second = sorted(od_positions - second_positions)
        missing_from_od = sorted(second_positions - od_positions)
        raise ValueError(
            "The two source files do not have matching plate positions. "
            f"Missing from second source: {missing_from_second}. "
            f"Missing from OD/reference source: {missing_from_od}."
        )

    od_df = od_df.sort_values('position').reset_index(drop=True)
    second_df = second_df.sort_values('position').reset_index(drop=True)

    shared_columns = [
        col for col in od_df.columns
        if col in second_df.columns and col not in {'position', od_wavelength, second_wavelength}
    ]
    mismatched_columns = [
        col for col in shared_columns
        if not od_df[col].reset_index(drop=True).equals(second_df[col].reset_index(drop=True))
    ]
    if mismatched_columns:
        raise ValueError(
            "The two source files disagree in shared columns: "
            f"{mismatched_columns}. "
            "They should share the same template-derived metadata."
        )

    merged_df = od_df.merge(
        second_df[['position', second_wavelength]],
        on='position',
        how='inner',
        validate='one_to_one',
    )

    ordered_columns = [col for col in od_df.columns if col != od_wavelength]
    ordered_columns.append(od_wavelength)
    ordered_columns.append(second_wavelength)
    ordered_columns = [col for col in ordered_columns if col in merged_df.columns]

    merged_df = merged_df[ordered_columns].copy()

    print(
        f"Prepared merged snapshot data from '{od_reference_file}' (OD/reference) "
        f"and '{second_source_file}'."
    )

    return merged_df, [od_wavelength, second_wavelength]
