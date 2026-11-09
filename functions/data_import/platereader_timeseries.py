#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Aug 5 14:13:00 2025

@author: andres

1) Extracting plate reader wavelength readings from time series data.
2) Performing normalization and basis statistics on data.
3) Exporting data files with individual and grouped conditions.
"""

# ====================================================================================================

# from datetime import timedelta
from typing import Tuple
import pandas as pd                     # Data Analysis
import datetime
import os
import re
import math
from pathlib import Path

from .template_compat import read_template_metadata
from functions.readouts import is_optical_density_readout


def _is_empty_reader_placeholder(df: pd.DataFrame) -> bool:
    """Recognize an unacquired export sheet without discarding measurements.

    Require all three reader metadata placeholders, recognizable time-series
    well headers, and empty well cells. Any unexpected snapshot content makes
    the classification fail closed, so malformed real data is not skipped.
    """
    if df.shape[1] < 2:
        return False
    first = df.iloc[:, 0].astype(str).str.strip()
    for marker in ("Date", "Time", "Reading Type"):
        matches = df.index[first.str.casefold() == marker.casefold()]
        if len(matches) != 1 or str(df.iloc[matches[0], 1]).strip() != "???":
            return False
    headers = []
    for index in range(len(df)):
        row = df.iloc[index]
        columns = [i for i, value in enumerate(row) if isinstance(value, str)
                   and re.fullmatch(r"[A-P](?:[1-9]|1[0-9]|2[0-4])", value.strip(), re.IGNORECASE)]
        if columns and any(isinstance(value, str) and value.strip().casefold() == "time" for value in row):
            headers.append((index, columns))
    if not headers:
        return False
    for index, columns in headers:
        end = next((i for i in range(index + 1, len(df)) if pd.notna(df.iloc[i, 0]) and str(df.iloc[i, 0]).strip()), len(df))
        if df.iloc[index + 1:end, columns].notna().any().any():
            return False
    results = df.index[first.str.casefold() == "results"]
    if len(results) != 1:
        return False
    # Snapshot results use a single numeric column-heading row, followed by
    # row labels in B and readout labels in O. Reject all other populated cells.
    remaining = df.iloc[results[0] + 1:]
    heading = next((i for i in range(len(remaining)) if pd.notna(remaining.iloc[i, 2:14]).any()), None)
    if heading is None:
        return False
    header = remaining.iloc[heading]
    values = [value for value in header.iloc[2:14] if pd.notna(value)]
    if (not values or values != list(range(1, len(values) + 1))
            or remaining.iloc[:heading].notna().any().any()
            or header.iloc[:2].notna().any() or header.iloc[14:].notna().any()):
        return False
    for _, row in remaining.iloc[heading + 1:].iterrows():
        for index, value in enumerate(row):
            if pd.isna(value):
                continue
            if index == 1 and isinstance(value, str) and re.fullmatch(r"[A-P]", value.strip(), re.IGNORECASE):
                continue
            if index == 14 and isinstance(value, str) and "[" in value and "]" in value:
                continue
            return False
    return True


def _template_sheet_for_reader_sheet(df: pd.DataFrame, sheet_name: str, template_sheets: list[str]) -> str:
    """Match multi-plate templates using the workbook's explicit plate number."""
    if len(template_sheets) == 1:
        return template_sheets[0]
    marker = df.iloc[:, 0].astype(str).str.strip().str.casefold()
    rows = df.index[marker == "plate number"]
    value = df.iloc[rows[0], 1] if len(rows) == 1 and df.shape[1] > 1 else None
    match = re.fullmatch(r"plate\s*([1-9]\d*)", str(value).strip(), re.IGNORECASE)
    target = f"Sheet{int(match.group(1))}" if match else None
    if target not in template_sheets:
        raise ValueError(f"Sheet '{sheet_name}' has plate number {value!r}, which cannot be matched to a template.xlsx sheet; verify the plate mapping.")
    return target

def extract_2_wavelengths_timeseries_data(
                                          file_path: str,
                                          config) ->            Tuple[pd.DataFrame, 
                                                                      list]:
    
    
    # Load the Excel file
    excel_file = pd.ExcelFile(file_path)
    template_path = os.path.abspath(os.path.join(os.path.dirname(file_path), '..', 'template.xlsx'))
    template_sheets = pd.ExcelFile(template_path).sheet_names
    template_cache = {}
    
    
    # List to store combined DataFrames for each sheet
    combined_dfs = []
    
    
    # Variable to store time_0 from the first sheet
    first_time_0_value = None

    
    
    # Loop through each sheet in the Excel file
    for sheet_name in excel_file.sheet_names:
        df = excel_file.parse(sheet_name, header=None)
        if _is_empty_reader_placeholder(df):
            print(f"Skipping unacquired empty placeholder sheet: {sheet_name}")
            continue
        template_sheet = _template_sheet_for_reader_sheet(df, sheet_name, template_sheets)
    
    
        # Dictionary to store the stacked DataFrames
        # tables_dict = {}
    
    
        # Initialize the row index to start searching from the beginning
        current_row = 0
    
    
    
        ### Step 1: Create list of wavelengths and readout names to find tables ###
        
        
        # Create wavelength variable with names of different read wavelength_list
        wavelength_list = []
        for i, value in enumerate(df.iloc[:, 0]):
            if str(value).strip() == "Results":
                break  # Stop collecting once "Results" is found
            if str(value).strip() == "Read":
                right_value = df.iloc[i, 1]
                wavelength_list.append(str(right_value).strip()) 
        
        
        try:
            plate_row = df[df[0] == 'Layout'].index[0]
        except IndexError:
            raise ValueError(f"No 'Layout' found in sheet '{sheet_name}'.")
            
        
        # Create list of unique readouts in snapshot table
        readout_names = []
        seen = set()
        for val in df[0][plate_row:-1]:  # skip first entry
            if val not in seen and pd.notna(val) and val != 'Results' and val != 'Layout':
                readout_names.append(val)
                seen.add(val)
    
        
        # Find time_0 by locating the "Time" cell in the first column and getting the value to the right
        time_marker = df[0].astype(str).str.strip().str.lower()
        time_matches = df[time_marker == 'time'].index
        if len(time_matches) == 0:
            raise ValueError(f"No 'Time' row found in sheet '{sheet_name}'.")
        time_row_index = time_matches[0]  # Locate the row with "Time"
        time_0 = df.iloc[time_row_index, 1]  # Get the value to the right of "Time"
        
        
        # Convert time_0 to numeric value (in hours)
        if isinstance(time_0, (pd.Timestamp, datetime.datetime)):
            time_0_value = time_0.hour + time_0.minute / 60 + time_0.second / 3600  # Convert to hours as float
        elif isinstance(time_0, datetime.time):
            time_0_value = time_0.hour + time_0.minute / 60 + time_0.second / 3600
        else:
            try:
                time_0_value = float(time_0)
                if not math.isfinite(time_0_value):
                    raise ValueError("time must be finite")
            except (ValueError, TypeError) as error:
                raise ValueError(f"Sheet '{sheet_name}' has invalid acquisition Time {time_0!r}; verify the source workbook before processing.") from error
        
        
        # If processing the first sheet and first_time_0_value is not set, store time_0_value
        if first_time_0_value is None:
            first_time_0_value = time_0_value
    
    
    
        # for loop: find table, extract, put into wl variable
        # GO DOWN FIRST COLUMN, FIND readout_names, EXTRACT TABLE TO wl
        
        
        for i, table_name in enumerate(readout_names):
          # Retrieve the initial stacked table from tables_dict using table_name
          # initial_stacked_df = tables_dict[table_name]
     
     
          # Move to the row where the corresponding table name (e.g., "OD600 B:600", "CFP B:433,475") is found
          # Default to empty time series
          stacked_time_series_df = pd.DataFrame()
         
         
          # Try locating the row with the current table_name
          table_matched = df.loc[current_row:, 0] == table_name
          if not table_matched.any():
              #print(f"No '{table_name}' found in sheet '{sheet_name}'. Proceeding with snapshot only.")
              table_row = None
          else:
              table_row = df.loc[current_row:, 0][table_matched].index[0]
     
     
              # Move 2 rows down from the located table row
              start_row = table_row + 2
         
         
              # Find the column that contains "Time" in the row 2 rows after the located table row
              # try:
              #     start_col = df.loc[start_row].eq('Time').idxmax()  # Finds the first column index with "Time"
              # except ValueError:
              #     #print(f"'Time' not found after '{table_name}' in sheet '{sheet_name}'.")
              #     continue
     
     
              # Initialize a list to store the rows for the time series data
              time_series_data = []
         
         
              # Collect rows until a non-empty cell is found in the first column
              for row in range(start_row, len(df)):
                  if pd.notna(df.iloc[row, 0]) and df.iloc[row, 0] != '':  # Stop collecting when a non-empty cell is found
                      break
                  time_series_data.append(df.iloc[row])  # Append the entire row
     
             
              if time_series_data:
                time_series_df = pd.DataFrame(time_series_data)
           

                # Set the first row as column names and remove it from the data
                time_series_df.columns = time_series_df.iloc[0]
                time_series_df = time_series_df[1:]
           
           
                # Drop temperature column
                time_series_df = time_series_df.drop(columns=[f"T° {table_name}"], errors='ignore')
           
           
                # Remove first (usually metadata) column
                time_series_df = time_series_df.iloc[:, 1:]
           
           
                # Set time column as index
                time_series_df.set_index(time_series_df.columns[0], inplace=True)
           
           
                # Calculate time delta
                def time_to_hours(t):
                    if isinstance(t, (pd.Timestamp, datetime.datetime)):
                        return t.hour + t.minute / 60 + t.second / 3600
                    elif isinstance(t, datetime.time):
                        return t.hour + t.minute / 60 + t.second / 3600
                    else:
                        raise ValueError(f"Unsupported time format: {t}")
               
                time_1 = time_series_df.index[0]
                time_2 = time_series_df.index[1]
                time_delta = time_to_hours(time_2) - time_to_hours(time_1)
           
                time_series_df.index = [time_0_value + i * time_delta for i in range(len(time_series_df))]
           
           
                # Stack
                stacked_time_series_df = time_series_df.stack().reset_index()
                
            
                # Relabel Columns
                stacked_time_series_df.columns = ['time', 'position', f'{wavelength_list[i]}']
                
                # Add 'Position', reindex, merge with template, and export
                # concatenated_df['Position'] = concatenated_df['Row'] + concatenated_df['Column'].astype(str)
                # concatenated_df = concatenated_df.drop(columns=['Row', 'Column'])
                
                concatenated_df = stacked_time_series_df.set_index('position')
               
                if template_sheet not in template_cache:
                    template_cache[template_sheet] = read_template_metadata(template_path, sheet_name=template_sheet)
                template_df = template_cache[template_sheet]
                combined_df = concatenated_df.merge(template_df, left_index=True, right_index=True, how='outer', suffixes=('', '_template'))
               
                if first_time_0_value is not None:
                    combined_df['time'] = combined_df['time'] - first_time_0_value
                #else:
                    #print(f"Warning: 'time_0' not found for sheet '{sheet_name}'. Skipping time adjustment.")
               
               
                # Export and store
                # print(f"Exported combined data for '{table_name}' to 'results'.")
                combined_dfs.append(combined_df)
        
    # After processing all sheets, concatenate all combined DataFrames vertically
    if not combined_dfs:
        raise ValueError("No acquired time-series measurements were found in the workbook.")
    final_combined_df = pd.concat(combined_dfs) 




    return final_combined_df, wavelength_list


def extract_wavelength_2_source_timeseries_data(
    file_path: str,
    config,
) -> Tuple[pd.DataFrame, list]:
    """
    Prompt for two independent time-series source files, parse each one with the
    existing time-series importer, and merge the resulting canonical dataframes
    on ``position`` and ``time``.

    The first source is treated as the OD/reference file. This helper assumes
    each source file contributes exactly one wavelength column.
    """

    def _list_xlsx_files(folder: Path, exclude: set[Path] | None = None) -> list[Path]:
        excluded = exclude or set()
        return sorted(
            path for path in folder.glob("*.xlsx")
            if not path.name.startswith("~$") and path not in excluded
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

    def _normalize_position_time_dataframe(df: pd.DataFrame) -> pd.DataFrame:
        normalized = df.copy()

        if 'position' not in normalized.columns:
            normalized = normalized.reset_index()

        if 'position' not in normalized.columns and normalized.columns.size > 0:
            first_col = normalized.columns[0]
            normalized = normalized.rename(columns={first_col: 'position'})

        if 'position' not in normalized.columns:
            raise ValueError("Could not locate a 'position' column after resetting the index.")

        if 'time' not in normalized.columns:
            if 'time' in normalized.index.names:
                normalized = normalized.reset_index()
            if 'time' not in normalized.columns:
                raise ValueError("Could not locate a 'time' column after resetting the index.")

        return normalized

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

    od_reference_path = _configured_source("od_reference_file", raw_data_candidates)
    if od_reference_path is None:
        print("Select the OD/reference source first.")
        od_reference_path = _choose_from_terminal(
            "Choose the OD/reference .xlsx file from raw_data:",
            raw_data_candidates,
            allow_multiple=False,
        )[0]

    second_candidates = _list_xlsx_files(raw_data_dir, exclude={od_reference_path})
    second_source_path = _configured_source("second_source_file", second_candidates)
    if second_source_path is None:
        second_source_path = _choose_from_terminal(
            "Choose the second wavelength .xlsx file from raw_data:",
            second_candidates,
            allow_multiple=False,
        )[0]

    od_reference_file = str(od_reference_path)
    second_source_file = str(second_source_path)

    od_df, od_wavelength_list = extract_2_wavelengths_timeseries_data(od_reference_file, config)
    second_df, second_wavelength_list = extract_2_wavelengths_timeseries_data(second_source_file, config)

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

    od_df = _normalize_position_time_dataframe(od_df)
    second_df = _normalize_position_time_dataframe(second_df)

    od_position_time = od_df[['position', 'time']].dropna()
    second_position_time = second_df[['position', 'time']].dropna()

    if len(od_position_time.drop_duplicates()) != len(od_position_time):
        raise ValueError(
            f"OD/reference source '{od_reference_file}' contains duplicate position/time pairs. "
            "This merge path expects one row per position and timepoint."
        )
    if len(second_position_time.drop_duplicates()) != len(second_position_time):
        raise ValueError(
            f"Second source '{second_source_file}' contains duplicate position/time pairs. "
            "This merge path expects one row per position and timepoint."
        )

    od_pairs = set(map(tuple, od_position_time.itertuples(index=False, name=None)))
    second_pairs = set(map(tuple, second_position_time.itertuples(index=False, name=None)))
    if od_pairs != second_pairs:
        missing_from_second = sorted(od_pairs - second_pairs)
        missing_from_od = sorted(second_pairs - od_pairs)
        raise ValueError(
            "The two source files do not have matching position/time pairs. "
            f"Missing from second source: {missing_from_second}. "
            f"Missing from OD/reference source: {missing_from_od}."
        )

    od_df = od_df.sort_values(['position', 'time']).reset_index(drop=True)
    second_df = second_df.sort_values(['position', 'time']).reset_index(drop=True)

    shared_columns = [
        col for col in od_df.columns
        if col in second_df.columns and col not in {'position', 'time', od_wavelength, second_wavelength}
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
        second_df[['position', 'time', second_wavelength]],
        on=['position', 'time'],
        how='inner',
        validate='one_to_one',
    )

    ordered_columns = [col for col in od_df.columns if col != od_wavelength]
    ordered_columns.append(od_wavelength)
    ordered_columns.append(second_wavelength)
    ordered_columns = [col for col in ordered_columns if col in merged_df.columns]

    merged_df = merged_df[ordered_columns].copy()

    print(
        f"Prepared merged time-series data from '{od_reference_file}' (OD/reference) "
        f"and '{second_source_file}'."
    )

    return merged_df, [od_wavelength, second_wavelength]
