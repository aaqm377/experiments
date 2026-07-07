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

from collections.abc import Callable, Iterable
from dataclasses import dataclass
import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.backends.backend_pdf import PdfPages
from scipy.optimize import curve_fit


_DEFAULT_FIT_FAMILY = "single_exponential_decay"
_DEFAULT_X_COLUMN = "time"
_DEFAULT_FIT_SOURCE = "time"
_DEFAULT_GROUP_COLUMNS = ("unique_label", "condition_reporter", "plotting_label")
_DEFAULT_FIT_PLOT_POINTS = 200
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


@dataclass(frozen=True)
class FitFamilySpec:
    model: Callable
    equation: str
    param_names: tuple[str, ...]
    min_points: int
    initial_guess: Callable[[np.ndarray, np.ndarray], list[float]]
    bounds: Callable[[np.ndarray, np.ndarray], tuple[list[float], list[float]]]
    validate: Callable[[np.ndarray, np.ndarray], None] | None = None
    derived_metrics: Callable[[np.ndarray], dict] | None = None


def single_exponential_decay(t, A, k, C):
    """Single exponential decay model: y = A * exp(-k * t) + C."""
    return A * np.exp(-k * t) + C


def linear(x, m, b):
    """Linear model: y = m * x + b."""
    return (m * x) + b


def logarithmic(x, A, B):
    """Logarithmic model: y = A * log(x) + B."""
    return (A * np.log(x)) + B


def hill(x, bottom, top, ec50, hill_coefficient):
    """Hill model: y = bottom + (top - bottom) * x^n / (EC50^n + x^n)."""
    numerator = np.power(x, hill_coefficient)
    denominator = np.power(ec50, hill_coefficient) + numerator
    return bottom + ((top - bottom) * numerator / denominator)


def sinusoidal(x, amplitude, angular_frequency, phase, offset):
    """Sinusoidal model: y = amplitude * sin(angular_frequency * x + phase) + offset."""
    return amplitude * np.sin((angular_frequency * x) + phase) + offset


def _normalise_scalar_or_list(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, Iterable):
        return [str(item) for item in value if str(item).strip()]
    return [str(value)]


def _config_bool(config: dict, key: str, default: bool) -> bool:
    value = config.get(key, default)
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "y", "on"}
    return bool(value)


def _single_exp_initial_guess(x: np.ndarray, y: np.ndarray) -> list[float]:
    return [float(np.nanmax(y)), 1.0, float(np.nanmin(y))]


def _linear_initial_guess(x: np.ndarray, y: np.ndarray) -> list[float]:
    if len(x) < 2 or np.allclose(x, x[0]):
        return [0.0, float(np.nanmean(y))]
    slope, intercept = np.polyfit(x, y, deg=1)
    return [float(slope), float(intercept)]


def _logarithmic_initial_guess(x: np.ndarray, y: np.ndarray) -> list[float]:
    _validate_positive_x(x, "Logarithmic")
    slope, intercept = np.polyfit(np.log(x), y, deg=1)
    return [float(slope), float(intercept)]


def _hill_initial_guess(x: np.ndarray, y: np.ndarray) -> list[float]:
    _validate_nonnegative_x(x, "Hill")
    positive_x = x[x > 0]
    ec50 = float(np.nanmedian(positive_x)) if len(positive_x) else 1.0
    return [float(np.nanmin(y)), float(np.nanmax(y)), ec50, 1.0]


def _sinusoidal_initial_guess(x: np.ndarray, y: np.ndarray) -> list[float]:
    x_span = float(np.nanmax(x) - np.nanmin(x))
    y_span = float(np.nanmax(y) - np.nanmin(y))
    amplitude = y_span / 2.0 if y_span > 0 else 1.0
    angular_frequency = (2.0 * np.pi / x_span) if x_span > 0 else 1.0
    return [amplitude, angular_frequency, 0.0, float(np.nanmean(y))]


def _unbounded(param_count: int):
    return ([-np.inf] * param_count, [np.inf] * param_count)


def _validate_positive_x(x: np.ndarray, family_name: str) -> None:
    if np.any(x <= 0):
        raise ValueError(f"{family_name} fitting requires all x values to be greater than 0.")


def _validate_nonnegative_x(x: np.ndarray, family_name: str) -> None:
    if np.any(x < 0):
        raise ValueError(f"{family_name} fitting requires all x values to be greater than or equal to 0.")


def _single_exp_derived_metrics(params: np.ndarray) -> dict:
    initial_value = float(params[0] + params[2])
    half_value = float(params[2] + (params[0] / 2.0))
    t_half = np.nan if params[1] <= 0 else float(np.log(2.0) / params[1])
    return {
        "initial_value": initial_value,
        "half_value": half_value,
        "t_half": t_half,
    }


_FIT_FAMILIES = {
    "single_exponential_decay": FitFamilySpec(
        model=single_exponential_decay,
        equation="y = A * exp(-k * x) + C",
        param_names=("A", "k", "C"),
        min_points=3,
        initial_guess=_single_exp_initial_guess,
        bounds=lambda x, y: ([0.0, 0.0, -np.inf], [np.inf, np.inf, np.inf]),
        derived_metrics=_single_exp_derived_metrics,
    ),
    "linear": FitFamilySpec(
        model=linear,
        equation="y = m * x + b",
        param_names=("m", "b"),
        min_points=2,
        initial_guess=_linear_initial_guess,
        bounds=lambda x, y: _unbounded(2),
    ),
    "logarithmic": FitFamilySpec(
        model=logarithmic,
        equation="y = A * log(x) + B",
        param_names=("A", "B"),
        min_points=2,
        initial_guess=_logarithmic_initial_guess,
        bounds=lambda x, y: _unbounded(2),
        validate=lambda x, y: _validate_positive_x(x, "Logarithmic"),
    ),
    "hill": FitFamilySpec(
        model=hill,
        equation="y = bottom + (top - bottom) * x^n / (EC50^n + x^n)",
        param_names=("bottom", "top", "ec50", "hill_coefficient"),
        min_points=4,
        initial_guess=_hill_initial_guess,
        bounds=lambda x, y: ([-np.inf, -np.inf, np.finfo(float).eps, np.finfo(float).eps], [np.inf, np.inf, np.inf, np.inf]),
        validate=lambda x, y: _validate_nonnegative_x(x, "Hill"),
    ),
    "sinusoidal": FitFamilySpec(
        model=sinusoidal,
        equation="y = amplitude * sin(angular_frequency * x + phase) + offset",
        param_names=("amplitude", "angular_frequency", "phase", "offset"),
        min_points=4,
        initial_guess=_sinusoidal_initial_guess,
        bounds=lambda x, y: _unbounded(4),
    ),
}


_FIT_FAMILY_ALIASES = {
    "curve_fit": "single_exponential_decay",
    "analyze_curve_fit": "single_exponential_decay",
    "single_exp": "single_exponential_decay",
    "single_exponential": "single_exponential_decay",
    "single_exponential_decay": "single_exponential_decay",
    "exponential_decay": "single_exponential_decay",
    "exp_decay": "single_exponential_decay",
    "linear": "linear",
    "line": "linear",
    "lin": "linear",
    "log": "logarithmic",
    "logarithmic": "logarithmic",
    "hill": "hill",
    "hill_equation": "hill",
    "dose_response": "hill",
    "sin": "sinusoidal",
    "sine": "sinusoidal",
    "sinusoidal": "sinusoidal",
    "sine_wave": "sinusoidal",
}


def _fit_family_spec(fit_family: str) -> FitFamilySpec:
    try:
        return _FIT_FAMILIES[fit_family]
    except KeyError as exc:
        supported = ", ".join(sorted(_FIT_FAMILIES))
        raise NotImplementedError(f"Unsupported fit family: {fit_family}. Supported families: {supported}") from exc


def _resolve_fit_family(config: dict) -> str:
    """Resolve the requested fit family from config aliases."""
    raw_family = config.get("fit_family") or config.get("module_type") or _DEFAULT_FIT_FAMILY
    family = str(raw_family).strip().lower()
    return _FIT_FAMILY_ALIASES.get(family, family)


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


def _empty_fit_result(fit_family: str, n_points: int) -> dict:
    """Build a NaN-filled fit result shell for failed fits."""
    spec = _fit_family_spec(fit_family)
    result = {
        "rmse": np.nan,
        "r_squared": np.nan,
        "n_points": int(n_points),
    }
    for param_name in spec.param_names:
        result[param_name] = np.nan
        result[f"{param_name}_std_err"] = np.nan
        result[f"initial_{param_name}"] = np.nan

    if fit_family == "single_exponential_decay":
        result.update(
            {
                "initial_value": np.nan,
                "half_value": np.nan,
                "t_half": np.nan,
            }
        )

    return result


def _fit_model_family(x: np.ndarray, y: np.ndarray, fit_family: str) -> dict:
    """Fit one model family using the registered model specification."""
    spec = _fit_family_spec(fit_family)
    if len(x) < spec.min_points:
        raise ValueError(f"{fit_family} requires at least {spec.min_points} data points.")
    if spec.validate is not None:
        spec.validate(x, y)

    p0 = list(spec.initial_guess(x, y))
    params, covariance = curve_fit(
        spec.model,
        x,
        y,
        p0=p0,
        bounds=spec.bounds(x, y),
        maxfev=10000,
    )

    fitted = spec.model(x, *params)
    residuals = y - fitted
    ss_res = float(np.sum(residuals ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r_squared = np.nan if ss_tot == 0 else float(1 - (ss_res / ss_tot))
    rmse = float(np.sqrt(np.mean(residuals ** 2)))

    if covariance is None or np.any(~np.isfinite(covariance)):
        stderr = np.full(len(spec.param_names), np.nan, dtype=float)
    else:
        stderr = np.sqrt(np.diag(covariance))

    result = {
        "rmse": rmse,
        "r_squared": r_squared,
        "n_points": int(len(x)),
    }
    for index, param_name in enumerate(spec.param_names):
        result[param_name] = float(params[index])
        result[f"{param_name}_std_err"] = float(stderr[index])
        result[f"initial_{param_name}"] = float(p0[index])

    if spec.derived_metrics is not None:
        result.update(spec.derived_metrics(params))

    return result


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
            result.update(_fit_model_family(x, y, fit_family))
        except Exception as exc:
            result.update({"status": "failed", "message": str(exc)})
            result.update(_empty_fit_result(fit_family, len(x)))

        fit_results.append(result)

    return pd.DataFrame(fit_results)


def _build_fit_curve(
    fit_result,
    fit_family: str,
    x_min: float,
    x_max: float,
    num_points: int = _DEFAULT_FIT_PLOT_POINTS,
) -> pd.DataFrame:
    """Build a smooth fitted curve for plotting."""
    spec = _fit_family_spec(fit_family)
    num_points = max(int(num_points), 2)
    x_values = np.linspace(float(x_min), float(x_max), num_points)
    params = [float(fit_result[param_name]) for param_name in spec.param_names]
    y_values = spec.model(x_values, *params)
    return pd.DataFrame({"x": x_values, "y": y_values})


def _format_fit_annotation(fit_result) -> str:
    """Return a compact text summary for a fit diagnostics plot."""
    fit_family = fit_result["fit_family"]
    spec = _fit_family_spec(fit_family)
    if fit_result["status"] != "success":
        return f"{spec.equation}\nFit failed: {fit_result['message']}"

    r_squared = fit_result["r_squared"]
    r_squared_text = "nan" if pd.isna(r_squared) else f"{float(r_squared):.4f}"
    lines = [spec.equation, f"R^2 = {r_squared_text}"]
    for param_name in spec.param_names:
        lines.append(f"{param_name} = {float(fit_result[param_name]):.4g}")
    if "t_half" in fit_result.index and pd.notna(fit_result["t_half"]):
        lines.append(f"t_half = {float(fit_result['t_half']):.4g}")
    return "\n".join(lines)


def _fit_rows_for_result(
    fit_frame: pd.DataFrame,
    fit_result,
    group_columns: list[str],
) -> pd.DataFrame:
    """Return the rows that were used for one fit result."""
    if not group_columns:
        return fit_frame.copy()

    mask = pd.Series(True, index=fit_frame.index)
    for column in group_columns:
        value = fit_result[column]
        if pd.isna(value):
            mask &= fit_frame[column].isna()
        else:
            mask &= fit_frame[column] == value
    return fit_frame.loc[mask].copy()


def _plot_fit_diagnostics(
    fit_frame: pd.DataFrame,
    fit_results: pd.DataFrame,
    results_folder: str,
    x_column: str,
    y_column: str,
    group_columns: list[str],
    fit_family: str,
    config: dict,
) -> str | None:
    """Write one diagnostics PDF page per fitted series."""
    if not _config_bool(config, "plot_fits", True):
        return None

    os.makedirs(results_folder, exist_ok=True)
    output_stem = str(config.get("fit_plot_output_stem", "curve_fit_plots")).strip() or "curve_fit_plots"
    output_path = os.path.join(results_folder, f"{output_stem}.pdf")
    fit_plot_points = int(config.get("fit_plot_points", _DEFAULT_FIT_PLOT_POINTS))

    plt.close("all")
    sns.set(style="whitegrid")

    with PdfPages(output_path) as pdf:
        for _, fit_result in fit_results.iterrows():
            subset = _fit_rows_for_result(fit_frame, fit_result, group_columns).sort_values(x_column)
            if subset.empty:
                continue

            fig, ax = plt.subplots(figsize=(16, 8))
            sns.scatterplot(
                data=subset,
                x=x_column,
                y=y_column,
                color="black",
                s=55,
                ax=ax,
                label="Fit input",
            )

            if fit_result["status"] == "success":
                fit_curve = _build_fit_curve(
                    fit_result,
                    fit_family=fit_family,
                    x_min=subset[x_column].min(),
                    x_max=subset[x_column].max(),
                    num_points=fit_plot_points,
                )
                sns.lineplot(
                    data=fit_curve,
                    x="x",
                    y="y",
                    color="#1f77b4",
                    linewidth=2.5,
                    ax=ax,
                    label="Fit",
                )

            ax.set_title(f"{fit_result['group_key']} - {fit_family}")
            ax.set_xlabel(x_column)
            ax.set_ylabel(y_column)
            handles, labels = ax.get_legend_handles_labels()
            ax.legend(
                handles=handles,
                labels=labels,
                title=_format_fit_annotation(fit_result),
                loc="best",
                framealpha=0.9,
            )
            fig.tight_layout()
            pdf.savefig(fig)
            plt.close(fig)

    return output_path


def analyze_curve_fit(grouped_df, final_df, results_folder, wavelength_list, norm_string, config):
    """
    Run curve fitting on transformed experiment data.

    Parameters in ``config`` that affect fitting:
    - ``fit_family`` or ``module_type``: selects the fit family.
    - ``analysis_target``: target y column to fit.
    - ``x_column``: x-axis column, defaults to ``time``.
    - ``group_by``: optional grouping columns for per-series fits.
    - ``plot_fits``: writes a diagnostics PDF when true; defaults to true.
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

    fit_plot_path = _plot_fit_diagnostics(
        fit_frame,
        fit_results,
        results_folder=results_folder,
        x_column=x_column,
        y_column=y_column,
        group_columns=group_columns,
        fit_family=fit_family,
        config=config,
    )
    if fit_plot_path is not None:
        print(f"Saved curve-fit diagnostics plots to '{fit_plot_path}'.")

    return fit_results
