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
from concurrent.futures import ThreadPoolExecutor
import pandas as pd                     # Data Analysis
import os
import sys
import numpy as np


def _time_zero_normalize_columns(df: pd.DataFrame, value_columns: list[str]) -> tuple[pd.DataFrame, list[str]]:
    """Add per-series time-zero normalized columns for the requested value columns."""
    normalized = df.copy()
    created_columns: list[str] = []

    if "time" not in normalized.columns:
        raise ValueError("time-zero normalization requires a 'time' column.")
    if "unique_label" not in normalized.columns:
        raise ValueError("time-zero normalization requires a 'unique_label' column.")

    series_cols = ["unique_label"]
    if "replicate" in normalized.columns:
        series_cols.append("replicate")

    for value_col in value_columns:
        if value_col not in normalized.columns:
            continue

        norm_col = f"{value_col}_norm0"
        normalized[norm_col] = np.nan

        for _, series_df in normalized.groupby(series_cols, dropna=False, sort=False):
            series_df = series_df.sort_values("time")
            time_zero_mask = series_df["time"].sub(0).abs() < 1e-6
            if time_zero_mask.any():
                denom = series_df.loc[time_zero_mask, value_col].mean()
            else:
                denom = series_df[value_col].iloc[0]

            if pd.isna(denom) or denom == 0:
                normalized.loc[series_df.index, norm_col] = np.nan
            else:
                normalized.loc[series_df.index, norm_col] = series_df[value_col] / denom

        created_columns.append(norm_col)

    return normalized, created_columns


def _build_grouped_stats(
    df: pd.DataFrame,
    group_cols: list[str],
    value_cols: list[str],
    count_col: str,
) -> pd.DataFrame:
    """Aggregate mean/std/count for the requested value columns."""
    agg_spec = {}
    for value_col in value_cols:
        if value_col in df.columns:
            agg_spec[f"mean_{value_col}"] = (value_col, "mean")
            agg_spec[f"std_{value_col}"] = (value_col, "std")

    if count_col not in df.columns:
        raise ValueError(f"Cannot build grouped stats; missing count column '{count_col}'.")
    agg_spec["count"] = (count_col, "size")

    return df.groupby(group_cols, dropna=False).agg(**agg_spec).reset_index()


def df_transform_data(
    results_folder: str,
    final_combined_df: pd.DataFrame,
    wavelength_list: list,
    config,
) -> Tuple[pd.DataFrame, pd.DataFrame, list]:

    # Ensure we're working on our own copy, not a view
    final_combined_df = final_combined_df.copy()

    # Remove rows with empty cells in condition+reporter, then copy to break view
    final_combined_df = final_combined_df.dropna(
        subset=['condition', 'reporter'],
        how='all'
    ).copy()

    # ---------- Add 'condition_reporter' ----------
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

    final_combined_df.loc[:, 'condition_reporter'] = final_combined_df.apply(
        combine_condition_reporter,
        axis=1,
    )

    # ---------- Composite label for ANALYSIS ----------
    def fmt_conc(x):
        if pd.isna(x):
            return ""
        return f"{x:g}"  # strips unnecessary zeros

    conc1_str = final_combined_df['inducer_1_concentration'].map(fmt_conc)
    conc2_str = final_combined_df['inducer_2_concentration'].map(fmt_conc)

    def s(col):
        # NaN -> '' and everything -> string
        return final_combined_df[col].astype(str)  # NaN becomes 'nan'

    
    final_combined_df['unique_label'] = (
          s('condition_reporter') + "\n"
        + s('inducer_1') + " (" + s('inducer_1_concentration') + s('inducer_1_units') + ")\n"
        + s('inducer_2') + " (" + s('inducer_2_concentration') + s('inducer_2_units') + ")"
    )

    # ---------- Composite label for PLOTTING ----------
    final_combined_df.loc[:, 'plotting_label'] = ''

    label_parts = {
        'condition':            lambda row: row['condition'],
        'reporter':             lambda row: row['reporter'],
        'condition_reporter':   lambda row: f"{row['condition']} ({row['reporter']})",
        'inducer_1':            lambda row: f"{row['inducer_1']} ({fmt_conc(row['inducer_1_concentration'])}{row['inducer_1_units']})",
        'inducer_2':            lambda row: f"{row['inducer_2']} ({fmt_conc(row['inducer_2_concentration'])}{row['inducer_2_units']})",
    }

    def make_label(row):
        parts = []
        for key, include in config['plotting_label'].items():
            if include and key in label_parts:
                val = label_parts[key](row)
                if pd.notna(val) and val != '':
                    parts.append(str(val))
        return "\n".join(parts)

    final_combined_df.loc[:, 'plotting_label'] = final_combined_df.apply(
        make_label,
        axis=1,
    )

    # ---------- Round time ----------
    final_combined_df.loc[:, 'time'] = final_combined_df['time'].round(5)

    
                                                              
                                                              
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
                   'inducer_1_units',
                   'inducer_2', 
                   'inducer_2_concentration',
                   'inducer_2_units',
                   'replicate', 
                   'control', 
                   'reference',
                   'condition_reporter',
                   'unique_label',
                   'plotting_label']
    
# ====================================================================================================
# Modify this as template.xlsx changes
# ====================================================================================================    
    
    
    # Combine duplicated rows with NaNs into one row using groupby and first non-null values
    final_combined_df = final_combined_df.groupby(key_columns, dropna=False).first().reset_index()
    
    
    # Handle missing metadata
    final_combined_df['selection'] = final_combined_df['selection'].fillna('none')
    final_combined_df['inducer_1'] = final_combined_df['inducer_1'].fillna('none')
    final_combined_df['inducer_2'] = final_combined_df['inducer_2'].fillna('none')
    
    
    # Convert values to numeric
    for col in ['time'] + wavelength_list:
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

    # Add time-zero normalized columns for all raw and OD-normalized values we can export.
    normalization_targets = list(dict.fromkeys(wavelength_list + norm_string))
    final_combined_df, norm0_columns = _time_zero_normalize_columns(final_combined_df, normalization_targets)

    for i, wavelength in enumerate(wavelength_list):
        
        
        if len(wavelength_list) == 1: #Only one OD reading

            grouped = _build_grouped_stats(
                final_combined_df,
                ['time',
                 'condition',
                 'reporter',
                 'selection',
                 'inducer_1',
                 'inducer_1_concentration',
                 'inducer_1_units',
                 'inducer_2',
                 'inducer_2_concentration',
                 'inducer_2_units',
                 'control',
                 'reference',
                 'condition_reporter',
                 'unique_label',
                 'plotting_label'],
                [wavelength_list[0], f'{wavelength_list[0]}_norm0'],
                wavelength_list[0],
            )

            # Fill any missing group values
            for col in [wavelength_list[0], f'{wavelength_list[0]}_norm0']:
                std_col = f'std_{col}'
                if std_col in grouped.columns:
                    grouped[std_col] = grouped.groupby(['condition_reporter', 'selection', 'inducer_1', 'inducer_2', 'time'])[std_col].transform(lambda x: x.fillna(x.mean()))

            # Calculating normalized wavelength/reference
            fold_string = f"{wavelength} - fold/ref"
            
            # TODO: Add a for loop that subset per Condition + Inducer 1 + Inducer 2?
            if not (grouped['reference'] == 'ref').any():
                raise ValueError("'ref' not found in Reference column.")
    
            mean_ref_value = grouped.loc[grouped['reference'] == 'ref', f'mean_{wavelength}'].values[0]  # TODO: for loop for wavelength
            grouped[f'mean_{fold_string}'] = grouped[f'mean_{wavelength}'] / mean_ref_value                        # TODO: for loop for wavelength
            final_combined_df[f'mean_{fold_string}'] = final_combined_df[wavelength] / mean_ref_value              # TODO: for loop for wavelength
            
            
        
        if i > 0: # For wavelength readings that include more than OD
            final_combined_df[norm_string[i-1]] = final_combined_df[wavelength_list[i]]/final_combined_df[wavelength_list[0]]
            grouped = _build_grouped_stats(
                final_combined_df,
                ['time',
                 'condition',
                 'reporter',
                 'selection',
                 'inducer_1',
                 'inducer_1_concentration',
                 'inducer_1_units',
                 'inducer_2',
                 'inducer_2_concentration',
                 'inducer_2_units',
                 'control',
                 'reference',
                 'condition_reporter',
                 'unique_label',
                 'plotting_label'],
                [
                    wavelength_list[0],
                    wavelength_list[i],
                    norm_string[i-1],
                    f'{wavelength_list[0]}_norm0',
                    f'{wavelength_list[i]}_norm0',
                    f'{norm_string[i-1]}_norm0',
                ],
                wavelength_list[0],
            )

            # Fill any missing group values
            for col in [
                wavelength_list[0],
                wavelength_list[i],
                norm_string[i-1],
                f'{wavelength_list[0]}_norm0',
                f'{wavelength_list[i]}_norm0',
                f'{norm_string[i-1]}_norm0',
            ]:
                std_col = f'std_{col}'
                if std_col in grouped.columns:
                    grouped[std_col] = grouped.groupby(['condition_reporter', 'selection', 'inducer_1', 'inducer_2', 'time'])[std_col].transform(lambda x: x.fillna(x.mean()))
            
        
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


def df_transform_mix_data(
    results_folder: str,
    import_bundle: dict,
    config,
) -> Tuple[dict, dict, dict, dict]:
    """
    Run the existing single-source transform in parallel for the snap and
    timeseries inputs returned by ``platereader_mix.py``.

    Each source is written to its own subfolder under ``results_folder`` so the
    outputs remain separate until plotting decides whether and how to combine
    them.
    """

    if not isinstance(import_bundle, dict):
        raise TypeError("df_transform_mix_data expects a dict with 'snap' and 'time' entries.")

    required_keys = {"snap", "time"}
    missing_keys = required_keys - set(import_bundle)
    if missing_keys:
        raise ValueError(f"df_transform_mix_data missing required bundle keys: {sorted(missing_keys)}")

    grouped_bundle = {}
    df_bundle = {}
    norm_string_bundle = {}
    wavelength_bundle = {}

    def _run_source(source_kind: str):
        source_bundle = import_bundle[source_kind]
        if not isinstance(source_bundle, dict):
            raise TypeError(f"import_bundle['{source_kind}'] must be a dict.")

        source_df = source_bundle.get("df")
        source_wavelengths = source_bundle.get("wavelength_list")
        if source_df is None or source_wavelengths is None:
            raise ValueError(
                f"import_bundle['{source_kind}'] must contain 'df' and 'wavelength_list' entries."
            )

        source_results_folder = os.path.join(results_folder, source_kind)
        os.makedirs(source_results_folder, exist_ok=True)

        grouped, df, norm_string = df_transform_data(
            source_results_folder,
            source_df,
            source_wavelengths,
            config,
        )
        return source_kind, grouped, df, norm_string

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(_run_source, source_kind) for source_kind in ("snap", "time")]
        for future in futures:
            source_kind, grouped, df, norm_string = future.result()
            grouped_bundle[source_kind] = grouped
            df_bundle[source_kind] = df
            norm_string_bundle[source_kind] = norm_string
            wavelength_bundle[source_kind] = import_bundle[source_kind].get("wavelength_list", [])

    print(
        "Prepared mixed transform outputs for snap and timeseries sources "
        f"under '{results_folder}'."
    )

    return grouped_bundle, df_bundle, norm_string_bundle, wavelength_bundle
