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
import tempfile
import numpy as np

from functions.data_import.plate_mapping import PLATE_KEY
from functions.readouts import order_readouts_by_od


_PARAMETER_METADATA_COLUMNS = (
    "parameter_1",
    "parameter_1_value",
    "parameter_1_units",
    "parameter_2",
    "parameter_2_value",
    "parameter_2_units",
)

_LEGACY_TEMPLATE_ALIASES = {
    "inducer_1": "parameter_1",
    "inducer_1_units": "parameter_1_units",
    "inducer_1_value": "parameter_1_value",
    "inducer_1_concentration": "parameter_1_value",
    "inducer_2": "parameter_2",
    "inducer_2_units": "parameter_2_units",
    "inducer_2_value": "parameter_2_value",
    "inducer_2_concentration": "parameter_2_value",
    "parameter_1_concentration": "parameter_1_value",
    "parameter_2_concentration": "parameter_2_value",
}


def _canonicalize_parameter_metadata(df: pd.DataFrame) -> pd.DataFrame:
    """
    Normalize imported template metadata to the canonical parameter_* schema.

    Older runs can still carry inducer_* and *_concentration columns from
    legacy template workbooks. This transform is the last compatibility bridge
    before downstream analysis and plotting, which now expect parameter_* only.
    """
    canonicalized = df.copy()

    for source_col, target_col in _LEGACY_TEMPLATE_ALIASES.items():
        if source_col not in canonicalized.columns:
            continue
        if target_col not in canonicalized.columns:
            canonicalized[target_col] = canonicalized[source_col]
        else:
            target_series = canonicalized[target_col]
            missing_target = target_series.isna() | target_series.map(
                lambda value: isinstance(value, str) and value.strip() == ""
            )
            canonicalized.loc[missing_target, target_col] = canonicalized.loc[missing_target, source_col]

    drop_columns = [col for col in _LEGACY_TEMPLATE_ALIASES if col in canonicalized.columns]
    canonicalized = canonicalized.drop(columns=drop_columns, errors="ignore")
    for column in (
        "condition",
        "reporter",
        "selection",
        *_PARAMETER_METADATA_COLUMNS,
        "replicate",
        "control",
        "reference",
    ):
        if column not in canonicalized.columns:
            canonicalized[column] = pd.NA
    return canonicalized


def _resolve_normalization_method(config) -> str:
    """Return the configured per-series normalization method."""
    normalization_config = config.get("normalization", {}) if isinstance(config, dict) else {}
    if isinstance(normalization_config, str):
        method = normalization_config
    elif isinstance(normalization_config, dict):
        method = normalization_config.get("method", "init")
    else:
        method = "init"

    method = str(method or "init").strip().lower()
    if method in {"time_zero", "time-zero", "t0", "initial"}:
        method = "init"
    if method not in {"init", "max"}:
        raise ValueError("normalization.method must be 'init' or 'max'.")
    return method


def _series_normalization_denominator(series_df: pd.DataFrame, value_col: str, method: str):
    """Calculate the denominator for one normalized series."""
    value_series = pd.to_numeric(series_df[value_col], errors="coerce")
    if method == "max":
        return value_series.max()

    sorted_df = series_df.assign(__norm_value=value_series).sort_values("time")
    time_zero_mask = sorted_df["time"].sub(0).abs() < 1e-6
    if time_zero_mask.any():
        return sorted_df.loc[time_zero_mask, "__norm_value"].mean()
    return sorted_df["__norm_value"].iloc[0]


def _normalize_columns(
    df: pd.DataFrame,
    value_columns: list[str],
    method: str = "init",
) -> tuple[pd.DataFrame, list[str]]:
    """Add per-series normalized columns for the requested value columns."""
    normalized = df.copy()
    created_columns: list[str] = []

    if "time" not in normalized.columns:
        raise ValueError("normalization requires a 'time' column.")
    if "unique_label" not in normalized.columns:
        raise ValueError("normalization requires a 'unique_label' column.")

    method = _resolve_normalization_method({"normalization": {"method": method}})

    series_cols = ["unique_label"]
    if PLATE_KEY in normalized.columns:
        series_cols.append(PLATE_KEY)
    if "replicate" in normalized.columns:
        series_cols.append("replicate")

    for value_col in value_columns:
        if value_col not in normalized.columns:
            continue

        norm_col = f"{value_col}_norm0"
        normalized[norm_col] = np.nan

        for _, series_df in normalized.groupby(series_cols, dropna=False, sort=False):
            series_df = series_df.sort_values("time")
            denom = _series_normalization_denominator(series_df, value_col, method)

            if pd.isna(denom) or denom == 0:
                normalized.loc[series_df.index, norm_col] = np.nan
            else:
                normalized.loc[series_df.index, norm_col] = pd.to_numeric(
                    series_df[value_col],
                    errors="coerce",
                ) / denom

        created_columns.append(norm_col)

    return normalized, created_columns


def _safe_od_ratio(
    numerator: pd.Series,
    denominator: pd.Series,
) -> tuple[pd.Series, int]:
    """Divide by OD while retaining invalid denominators as missing values.

    Blank correction can legitimately leave a zero or negative OD value. Such
    wells cannot support a meaningful per-cell reporter ratio, so they must not
    become positive/negative infinity in exported data or plots.
    """
    numerator_values = pd.to_numeric(numerator, errors="coerce")
    denominator_values = pd.to_numeric(denominator, errors="coerce")
    invalid_denominator = denominator_values.isna() | (denominator_values <= 0)
    ratio = numerator_values.div(denominator_values.mask(invalid_denominator))
    return ratio.replace([np.inf, -np.inf], np.nan), int(invalid_denominator.sum())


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


def _write_excel_atomic(output_path: str, grouped: pd.DataFrame, final_combined_df: pd.DataFrame) -> None:
    """
    Write Excel output via a local temp file, then atomically replace the target.

    Some experiment folders live on slower or sync-managed filesystems where
    openpyxl times out while writing large ZIP members in place. Writing under
    the local temp directory avoids that slow path.
    """
    output_dir = os.path.dirname(output_path) or "."
    os.makedirs(output_dir, exist_ok=True)

    temp_handle = tempfile.NamedTemporaryFile(suffix=".xlsx", dir=tempfile.gettempdir(), delete=False)
    temp_path = temp_handle.name
    temp_handle.close()

    try:
        with pd.ExcelWriter(temp_path, engine='openpyxl') as writer:
            grouped.to_excel(writer, sheet_name='grouped_df', index=True)
            final_combined_df.to_excel(writer, sheet_name='final_combined_df', index=True)
        os.replace(temp_path, output_path)
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


def _remove_stale_mixed_source_exports(results_folder: str) -> None:
    """Remove old per-source mixed transform exports from earlier pipeline versions."""
    stale_names = (
        'final_data.xlsx',
        'grouped_sample.csv',
        'final_combined_sample.csv',
    )
    for source_kind in ("snap", "time"):
        source_folder = os.path.join(results_folder, source_kind)
        for stale_name in stale_names:
            stale_path = os.path.join(source_folder, stale_name)
            if os.path.exists(stale_path):
                os.remove(stale_path)


def _write_mixed_excel_atomic(
    output_path: str,
    grouped_bundle: dict[str, pd.DataFrame],
    df_bundle: dict[str, pd.DataFrame],
) -> None:
    """
    Write mixed snap/time transform output into one workbook.

    The dataframes stay separate in memory for plotting, but the exported
    workbook keeps both sources together so inspection has one canonical file.
    """
    output_dir = os.path.dirname(output_path) or "."
    os.makedirs(output_dir, exist_ok=True)

    temp_handle = tempfile.NamedTemporaryFile(suffix=".xlsx", dir=tempfile.gettempdir(), delete=False)
    temp_path = temp_handle.name
    temp_handle.close()

    try:
        with pd.ExcelWriter(temp_path, engine='openpyxl') as writer:
            for source_kind in ("snap", "time"):
                grouped = grouped_bundle.get(source_kind)
                final_combined_df = df_bundle.get(source_kind)
                if grouped is not None:
                    grouped.to_excel(writer, sheet_name=f'{source_kind}_grouped_df', index=True)
                if final_combined_df is not None:
                    final_combined_df.to_excel(writer, sheet_name=f'{source_kind}_final_combined_df', index=True)
        os.replace(temp_path, output_path)
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


def df_transform_data(
    results_folder: str,
    final_combined_df: pd.DataFrame,
    wavelength_list: list,
    config,
    write_output: bool = True,
) -> Tuple[pd.DataFrame, pd.DataFrame, list]:

    # Ensure OD600/OD700 is the normalization denominator regardless of the
    # order in which readouts appeared in the source workbook.
    wavelength_list = order_readouts_by_od(wavelength_list)

    # Ensure we're working on our own copy, not a view
    final_combined_df = final_combined_df.copy()
    final_combined_df = _canonicalize_parameter_metadata(final_combined_df)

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
    def is_blank(x):
        if pd.isna(x):
            return True
        return str(x).strip() == ""

    def fmt_value(x):
        if is_blank(x):
            return ""
        try:
            return f"{float(x):g}"  # strips unnecessary zeros
        except (TypeError, ValueError):
            return str(x)

    def fmt_text(x):
        if is_blank(x):
            return ""
        return str(x)

    def parameter_label(row, parameter_prefix):
        name = fmt_text(row[f'{parameter_prefix}'])
        value = fmt_value(row[f'{parameter_prefix}_value'])
        units = fmt_text(row[f'{parameter_prefix}_units'])

        if not name and not value and not units:
            return ""
        if value or units:
            return f"{name} ({value}{units})"
        return name

    def make_unique_label(row):
        parts = [fmt_text(row['condition_reporter'])]
        for parameter_prefix in ['parameter_1', 'parameter_2']:
            label = parameter_label(row, parameter_prefix)
            if label:
                parts.append(label)
        return "\n".join(part for part in parts if part)

    final_combined_df['unique_label'] = final_combined_df.apply(
        make_unique_label,
        axis=1,
    )

    # ---------- Composite label for PLOTTING ----------
    final_combined_df.loc[:, 'plotting_label'] = ''

    label_parts = {
        'condition':            lambda row: row['condition'],
        'reporter':             lambda row: row['reporter'],
        'condition_reporter':   lambda row: f"{row['condition']} ({row['reporter']})",
        'parameter_1':          lambda row: parameter_label(row, 'parameter_1'),
        'parameter_2':          lambda row: parameter_label(row, 'parameter_2'),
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
# Modify this if the canonical parameter metadata columns change.
# ====================================================================================================    
    
    # Define which columns are the keys (used to match rows)
    key_columns = ['position', 
                   'time', 
                   'condition', 
                   'reporter',
                   'selection', 
                   *_PARAMETER_METADATA_COLUMNS,
                   'replicate', 
                   'control', 
                   'reference',
                   'condition_reporter',
                   'unique_label',
                   'plotting_label']
    if PLATE_KEY in final_combined_df.columns:
        key_columns.insert(0, PLATE_KEY)
    
# ====================================================================================================
# Modify this if the canonical parameter metadata columns change.
# ====================================================================================================    
    
    
    # Combine duplicated rows with NaNs into one row using groupby and first non-null values
    final_combined_df = final_combined_df.groupby(key_columns, dropna=False).first().reset_index()
    
    
    # Handle missing metadata
    final_combined_df['selection'] = final_combined_df['selection'].fillna('none')
    final_combined_df['parameter_1'] = final_combined_df['parameter_1'].fillna('none')
    final_combined_df['parameter_2'] = final_combined_df['parameter_2'].fillna('none')
    
    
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

    # Create wavelength/OD columns before generating their per-series
    # normalized companions. Otherwise _normalize_columns skips these targets
    # because they do not exist yet.
    invalid_od_wells = 0
    for wavelength, normalized_wavelength in zip(wavelength_list[1:], norm_string):
        ratio, invalid_count = _safe_od_ratio(
            final_combined_df[wavelength],
            final_combined_df[wavelength_list[0]],
        )
        final_combined_df[normalized_wavelength] = ratio
        invalid_od_wells = max(invalid_od_wells, invalid_count)

    if invalid_od_wells:
        print(
            "Warning: "
            f"{invalid_od_wells} well(s) have a non-positive or missing "
            f"{wavelength_list[0]} after blank correction; their OD-normalized "
            "values were set to NaN."
        )

    # Add normalized columns for all raw and OD-normalized values we can export.
    normalization_targets = list(dict.fromkeys(wavelength_list + norm_string))
    normalization_method = _resolve_normalization_method(config)
    final_combined_df, norm0_columns = _normalize_columns(
        final_combined_df,
        normalization_targets,
        method=normalization_method,
    )

    for i, wavelength in enumerate(wavelength_list):
        
        
        if len(wavelength_list) == 1: #Only one OD reading

            grouped = _build_grouped_stats(
                final_combined_df,
                ['time',
                 'condition',
                 'reporter',
                 'selection',
                 'parameter_1',
                 'parameter_1_value',
                 'parameter_1_units',
                 'parameter_2',
                 'parameter_2_value',
                 'parameter_2_units',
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
                    grouped[std_col] = grouped.groupby(['condition_reporter', 'selection', 'parameter_1', 'parameter_2', 'time'])[std_col].transform(lambda x: x.fillna(x.mean()))

            # Calculating normalized wavelength/reference
            fold_string = f"{wavelength} - fold/ref"
            
            # TODO: Support per-condition/per-parameter reference normalization when needed.
            if (grouped['reference'] == 'ref').any():
                mean_ref_value = grouped.loc[grouped['reference'] == 'ref', f'mean_{wavelength}'].values[0]  # TODO: for loop for wavelength
                grouped[f'mean_{fold_string}'] = grouped[f'mean_{wavelength}'] / mean_ref_value                        # TODO: for loop for wavelength
                final_combined_df[f'mean_{fold_string}'] = final_combined_df[wavelength] / mean_ref_value              # TODO: for loop for wavelength
            
            
        
        if i > 0: # For wavelength readings that include more than OD
            final_combined_df[norm_string[i-1]], _ = _safe_od_ratio(
                final_combined_df[wavelength_list[i]],
                final_combined_df[wavelength_list[0]],
            )
            grouped = _build_grouped_stats(
                final_combined_df,
                ['time',
                 'condition',
                 'reporter',
                 'selection',
                 'parameter_1',
                 'parameter_1_value',
                 'parameter_1_units',
                 'parameter_2',
                 'parameter_2_value',
                 'parameter_2_units',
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
                    grouped[std_col] = grouped.groupby(['condition_reporter', 'selection', 'parameter_1', 'parameter_2', 'time'])[std_col].transform(lambda x: x.fillna(x.mean()))
            
        
            # Calculating normalized wavelength/reference
            fold_string = f"{norm_string[i-1]} - fold/ref"
            
            
            # TODO: Support per-condition/per-parameter reference normalization when needed.
            if (grouped['reference'] == 'ref').any():
                mean_ref_value = grouped.loc[grouped['reference'] == 'ref', f'mean_{wavelength}'].values[0]  # TODO: for loop for wavelength
                grouped[f'mean_{fold_string}'] = grouped[f'mean_{wavelength}'] / mean_ref_value                        # TODO: for loop for wavelength
                final_combined_df[f'mean_{fold_string}'] = final_combined_df[wavelength] / mean_ref_value              # TODO: for loop for wavelength
            
            # TODO: CHECK MATH ON THIS
            # std_ref_value = grouped.loc[grouped['Reference'] == 'ref', f'std_{wavelength}'].values[0]  # TODO: for loop for wavelength
            # grouped[f'std_{fold_string}'] = grouped[f'std_{wavelength}'] / std_ref_value                        # TODO: for loop for wavelength
            # final_combined_df[f'std_{fold_string}'] = final_combined_df[wavelength] / std_ref_value              # TODO: for loop for wavelength
            


# ====================================================================================================
# ====================================================================================================


   
    
    if write_output:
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
            _write_excel_atomic(output_path, grouped, final_combined_df)

    



    return grouped, final_combined_df, norm_string


def df_transform_mix_data(
    results_folder: str,
    import_bundle: dict,
    config,
) -> Tuple[dict, dict, dict, dict]:
    """
    Run the existing single-source transform in parallel for the snap and
    timeseries inputs returned by ``platereader_mix.py``.

    The in-memory outputs remain separate for plotting, while the exported
    workbook is written once under ``results_folder`` with source-specific
    sheets.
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

        grouped, df, norm_string = df_transform_data(
            results_folder,
            source_df,
            source_wavelengths,
            config,
            write_output=False,
        )
        return source_kind, grouped, df, norm_string

    # Keep the mixed import parallel, but write transform outputs one source at
    # a time. Concurrent openpyxl saves have caused intermittent timeouts on
    # larger runs even when the source workbooks target different files.
    for source_kind in ("snap", "time"):
        source_kind, grouped, df, norm_string = _run_source(source_kind)
        grouped_bundle[source_kind] = grouped
        df_bundle[source_kind] = df
        norm_string_bundle[source_kind] = norm_string
        wavelength_bundle[source_kind] = import_bundle[source_kind].get("wavelength_list", [])

    _remove_stale_mixed_source_exports(results_folder)

    output_path = os.path.join(results_folder, 'final_data.xlsx')
    if sys.gettrace() is not None:
        print("[DEBUG MODE] Writing mixed CSV samples instead of full Excel to avoid debugger timeout.")
        for source_kind in ("snap", "time"):
            grouped_bundle[source_kind].head(100).to_csv(
                os.path.join(results_folder, f'{source_kind}_grouped_sample.csv')
            )
            df_bundle[source_kind].head(100).to_csv(
                os.path.join(results_folder, f'{source_kind}_final_combined_sample.csv')
            )
    else:
        _write_mixed_excel_atomic(output_path, grouped_bundle, df_bundle)

    print(
        "Prepared mixed transform outputs for snap and timeseries sources "
        f"in '{output_path}'."
    )

    return grouped_bundle, df_bundle, norm_string_bundle, wavelength_bundle
