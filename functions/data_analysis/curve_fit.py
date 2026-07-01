#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Jun  1 2026

@author: andres

Curve-fitting analysis for transformed experiment data.

This module is organized as a small dispatcher so future fit families can be
added without changing the analysis hook that ``master_main.py`` imports.
"""

from __future__ import annotations

from collections.abc import Iterable
import os

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit


_DEFAULT_FIT_FAMILY = "single_exponential_decay"
_DEFAULT_X_COLUMN = "time"
_DEFAULT_FIT_SOURCE = "time"
_DEFAULT_GROUP_COLUMNS = ("unique_label", "condition_reporter", "plotting_label")
_EXCLUDED_COLUMNS = {
    "time",
    "position",
    "replicate",
    "count",
    "condition",
    "reporter",
    "selection",
    "parameter_1",
    "parameter_1_value",
    "parameter_1_units",
    "parameter_2",
    "parameter_2_value",
    "parameter_2_units",
    "control",
    "reference",
    "condition_reporter",
    "unique_label",
    "plotting_label",
}
# Transformed analysis inputs are canonical parameter_* only, so fit-target
# inference can ignore the stable metadata contract without carrying legacy
# inducer_* exclusions here.


def single_exponential_decay(t, A, k, C):
    """Single exponential decay model: y = A * exp(-k * t) + C."""
    return A * np.exp(-k * t) + C


def _normalise_scalar_or_list(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, Iterable):
        return [str(item) for item in value if str(item).strip()]
    return [str(value)]


def _resolve_fit_family(config: dict) -> str:
    """Resolve the requested fit family from config aliases."""
    raw_family = config.get("fit_family") or config.get("module_type") or _DEFAULT_FIT_FAMILY
    family = str(raw_family).strip().lower()

    aliases = {
        "curve_fit": "single_exponential_decay",
        "analyze_curve_fit": "single_exponential_decay",
        "single_exp": "single_exponential_decay",
        "single_exponential": "single_exponential_decay",
        "single_exponential_decay": "single_exponential_decay",
        "exponential_decay": "single_exponential_decay",
    }
    return aliases.get(family, family)


def _resolve_fit_source(config: dict, grouped_df, final_df) -> tuple[pd.DataFrame, pd.DataFrame, str]:
    """Select a dataframe bundle when analysis receives mixed-source inputs."""
    fit_source = str(config.get("fit_source", _DEFAULT_FIT_SOURCE)).strip().lower()

    if isinstance(grouped_df, dict) and isinstance(final_df, dict):
        if fit_source in grouped_df and fit_source in final_df:
            return grouped_df[fit_source], final_df[fit_source], fit_source

        if fit_source == "time" and "time" in grouped_df and "time" in final_df:
            return grouped_df["time"], final_df["time"], "time"

        if fit_source == "snap" and "snap" in grouped_df and "snap" in final_df:
            return grouped_df["snap"], final_df["snap"], "snap"

        first_key = next(iter(grouped_df))
        return grouped_df[first_key], final_df[first_key], first_key

    if isinstance(grouped_df, dict) or isinstance(final_df, dict):
        raise TypeError("curve_fit received an unsupported mixed input; grouped and final data must both be dicts or both be dataframes.")

    return grouped_df, final_df, fit_source


def _resolve_x_column(config: dict, df: pd.DataFrame) -> str:
    x_column = str(config.get("x_column", _DEFAULT_X_COLUMN)).strip()
    if x_column not in df.columns:
        raise ValueError(f"Curve fitting requires x column '{x_column}', but it was not found.")
    return x_column


def _resolve_group_columns(config: dict, df: pd.DataFrame) -> list[str]:
    """Choose grouping columns for per-series fitting."""
    config_group_columns = _normalise_scalar_or_list(config.get("group_by"))
    if config_group_columns:
        return [col for col in config_group_columns if col in df.columns]

    for candidate in _DEFAULT_GROUP_COLUMNS:
        if candidate in df.columns:
            return [candidate]

    return []


def _candidate_target_columns(config: dict, grouped_df: pd.DataFrame, final_df: pd.DataFrame) -> list[str]:
    """Return candidate y columns in priority order."""
    explicit_targets = _normalise_scalar_or_list(config.get("analysis_target") or config.get("fit_target"))
    if explicit_targets:
        return explicit_targets

    candidates: list[str] = []
    for df in (grouped_df, final_df):
        for col in df.columns:
            if col in _EXCLUDED_COLUMNS:
                continue
            if col == "mean_time" or col == "mean_count" or col.startswith("std_"):
                continue
            if pd.api.types.is_numeric_dtype(df[col]):
                candidates.append(col)

    return list(dict.fromkeys(candidates))


def _resolve_target_column(
    config: dict,
    grouped_df: pd.DataFrame,
    final_df: pd.DataFrame,
) -> tuple[pd.DataFrame, str]:
    """
    Select the dataframe/column pair used for fitting.

    Priority:
    1. Exact target in grouped_df or final_df.
    2. mean_<target> in grouped_df if exact target is not present there.
    """
    candidates = _candidate_target_columns(config, grouped_df, final_df)
    if not candidates:
        raise ValueError(
            "Could not infer a curve-fit target column. Set 'analysis_target' in the data_analysis params."
        )

    if len(candidates) > 1 and "analysis_target" not in config and "fit_target" not in config:
        print(
            "No explicit analysis target was provided. "
            f"Using the first inferred target column: '{candidates[0]}'. "
            f"Other numeric candidates were: {candidates[1:]}"
        )

    for target in candidates:
        if target in grouped_df.columns:
            return grouped_df, target
        if target in final_df.columns:
            return final_df, target

        mean_target = f"mean_{target}"
        if mean_target in grouped_df.columns:
            return grouped_df, mean_target

    raise ValueError(
        "The requested curve-fit target column was not found in grouped or final data. "
        f"Candidates checked: {candidates}"
    )


def _resolve_target_column_from_df(
    config: dict,
    target_df: pd.DataFrame,
) -> str:
    """Resolve a target column when the caller already selected the source dataframe."""
    explicit_targets = _normalise_scalar_or_list(config.get("analysis_target") or config.get("fit_target"))
    if explicit_targets:
        for target in explicit_targets:
            if target in target_df.columns:
                return target
            mean_target = f"mean_{target}"
            if mean_target in target_df.columns:
                return mean_target
        raise ValueError(
            "The requested analysis target was not found in the selected dataframe. "
            f"Requested targets: {explicit_targets}"
        )

    for col in target_df.columns:
        if col in _EXCLUDED_COLUMNS:
            continue
        if col == "mean_time" or col == "mean_count" or col.startswith("std_"):
            continue
        if pd.api.types.is_numeric_dtype(target_df[col]):
            return col

    raise ValueError("Could not infer a curve-fit target column from the selected dataframe.")


def _prepare_fit_frame(
    df: pd.DataFrame,
    x_column: str,
    y_column: str,
    group_columns: list[str],
) -> pd.DataFrame:
    """Return a cleaned frame with only the columns needed for fitting."""
    required_columns = [x_column, y_column] + group_columns
    missing = [col for col in required_columns if col not in df.columns]
    if missing:
        raise ValueError(f"Cannot fit because the following columns are missing: {missing}")

    fit_frame = df[required_columns].copy()
    fit_frame[x_column] = pd.to_numeric(fit_frame[x_column], errors="coerce")
    fit_frame[y_column] = pd.to_numeric(fit_frame[y_column], errors="coerce")
    fit_frame = fit_frame.dropna(subset=[x_column, y_column]).copy()
    return fit_frame


def _fit_single_exponential_decay(x: np.ndarray, y: np.ndarray) -> dict:
    """Fit ``y = A * exp(-k * t) + C`` using the requested initial guesses."""
    if len(x) < 3:
        raise ValueError("Single exponential decay requires at least 3 data points.")

    initial_A = float(np.nanmax(y))
    initial_C = float(np.nanmin(y))
    initial_k = 1.0
    p0 = [initial_A, initial_k, initial_C]

    params, covariance = curve_fit(
        single_exponential_decay,
        x,
        y,
        p0=p0,
        bounds=([0.0, 0.0, -np.inf], [np.inf, np.inf, np.inf]),
        maxfev=10000,
    )

    fitted = single_exponential_decay(x, *params)
    residuals = y - fitted
    ss_res = float(np.sum(residuals ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r_squared = np.nan if ss_tot == 0 else float(1 - (ss_res / ss_tot))
    rmse = float(np.sqrt(np.mean(residuals ** 2)))

    if covariance is None or np.any(~np.isfinite(covariance)):
        stderr = np.array([np.nan, np.nan, np.nan], dtype=float)
    else:
        stderr = np.sqrt(np.diag(covariance))

    initial_value = float(params[0] + params[2])
    half_value = float(params[2] + (params[0] / 2.0))
    t_half = np.nan if params[1] <= 0 else float(np.log(2.0) / params[1])

    return {
        "A": float(params[0]),
        "k": float(params[1]),
        "C": float(params[2]),
        "A_std_err": float(stderr[0]),
        "k_std_err": float(stderr[1]),
        "C_std_err": float(stderr[2]),
        "initial_A": initial_A,
        "initial_k": initial_k,
        "initial_C": initial_C,
        "initial_value": initial_value,
        "half_value": half_value,
        "t_half": t_half,
        "rmse": rmse,
        "r_squared": r_squared,
        "n_points": int(len(x)),
    }


def _build_group_key(group_df: pd.DataFrame, group_columns: list[str]) -> str:
    if not group_columns:
        return "all_data"
    if len(group_columns) == 1:
        value = group_df.iloc[0][group_columns[0]]
        return str(value)
    return " | ".join(f"{col}={group_df.iloc[0][col]}" for col in group_columns)


def _fit_grouped_series(
    fit_frame: pd.DataFrame,
    x_column: str,
    y_column: str,
    group_columns: list[str],
    fit_family: str,
) -> pd.DataFrame:
    """Run the requested fit family on each group of rows."""
    if group_columns:
        grouped_iter = fit_frame.groupby(group_columns, dropna=False, sort=False)
    else:
        grouped_iter = [("all_data", fit_frame)]

    fit_results = []
    for group_key, group_df in grouped_iter:
        working_df = group_df.sort_values(x_column).copy()
        x = working_df[x_column].to_numpy(dtype=float)
        y = working_df[y_column].to_numpy(dtype=float)

        result = {
            "fit_family": fit_family,
            "x_column": x_column,
            "y_column": y_column,
            "group_key": _build_group_key(working_df, group_columns),
            "status": "success",
            "message": "",
        }
        for column in group_columns:
            result[column] = working_df.iloc[0][column]

        try:
            if fit_family == "single_exponential_decay":
                result.update(_fit_single_exponential_decay(x, y))
            else:
                raise NotImplementedError(f"Unsupported fit family: {fit_family}")
        except Exception as exc:
            result.update(
                {
                    "status": "failed",
                    "message": str(exc),
                    "A": np.nan,
                    "k": np.nan,
                    "C": np.nan,
                    "A_std_err": np.nan,
                    "k_std_err": np.nan,
                    "C_std_err": np.nan,
                    "initial_A": np.nan,
                    "initial_k": np.nan,
                    "initial_C": np.nan,
                    "initial_value": np.nan,
                    "half_value": np.nan,
                    "t_half": np.nan,
                    "rmse": np.nan,
                    "r_squared": np.nan,
                    "n_points": int(len(x)),
                }
            )

        fit_results.append(result)

    return pd.DataFrame(fit_results)


def analyze_curve_fit(grouped_df, final_df, results_folder, wavelength_list, norm_string, config):
    """
    Run curve fitting on transformed experiment data.

    Parameters in ``config`` that affect fitting:
    - ``fit_family`` or ``module_type``: selects the fit family.
    - ``analysis_target``: target y column to fit.
    - ``x_column``: x-axis column, defaults to ``time``.
    - ``group_by``: optional grouping columns for per-series fits.
    """
    fit_family = _resolve_fit_family(config)

    grouped_df, final_df, fit_source = _resolve_fit_source(config, grouped_df, final_df)
    target_df, y_column = _resolve_target_column(config, grouped_df, final_df)
    if isinstance(grouped_df, pd.DataFrame):
        y_column = _resolve_target_column_from_df(config, target_df)
    x_column = _resolve_x_column(config, target_df)
    group_columns = _resolve_group_columns(config, target_df)
    fit_frame = _prepare_fit_frame(target_df, x_column, y_column, group_columns)

    print(
        f"Running curve fit family '{fit_family}' on source '{fit_source}' and column '{y_column}' "
        f"using x='{x_column}' grouped by {group_columns or ['all_data']}."
    )

    fit_results = _fit_grouped_series(
        fit_frame,
        x_column=x_column,
        y_column=y_column,
        group_columns=group_columns,
        fit_family=fit_family,
    )

    output_path = os.path.join(results_folder, "curve_fit_results.xlsx")
    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        fit_frame.to_excel(writer, sheet_name="fit_input", index=False)
        fit_results.to_excel(writer, sheet_name="fit_results", index=False)

    print(f"Saved curve-fit results to '{output_path}'.")
    return fit_results
