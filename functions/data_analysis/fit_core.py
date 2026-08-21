"""Framework-free curve-fit models and result calculations.

This module is the mathematical source of truth for both the configured
pipeline analysis and future interactive analysis.  It deliberately has no
knowledge of dataframes, files, plotting, Marimo, or pipeline configuration.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit


DEFAULT_FIT_FAMILY = "single_exponential_decay"
DEFAULT_FIT_PLOT_POINTS = 200


@dataclass(frozen=True)
class FitFamilySpec:
    """The declared mathematical contract for one supported fit family."""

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


def _single_exp_initial_guess(x: np.ndarray, y: np.ndarray) -> list[float]:
    return [float(np.nanmax(y)), 1.0, float(np.nanmin(y))]


def _linear_initial_guess(x: np.ndarray, y: np.ndarray) -> list[float]:
    if len(x) < 2 or np.allclose(x, x[0]):
        return [0.0, float(np.nanmean(y))]
    slope, intercept = np.polyfit(x, y, deg=1)
    return [float(slope), float(intercept)]


def _validate_positive_x(x: np.ndarray, family_name: str) -> None:
    if np.any(x <= 0):
        raise ValueError(f"{family_name} fitting requires all x values to be greater than 0.")


def _validate_nonnegative_x(x: np.ndarray, family_name: str) -> None:
    if np.any(x < 0):
        raise ValueError(f"{family_name} fitting requires all x values to be greater than or equal to 0.")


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
        bounds=lambda x, y: ([0.0, 0.0, 0.0], [np.inf, np.inf, np.inf]),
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


def supported_fit_families() -> tuple[str, ...]:
    """Return canonical fit-family IDs in their stable registration order."""
    return tuple(_FIT_FAMILIES)


def resolve_fit_family(value: str | None) -> str:
    """Resolve a user or configuration value to its canonical fit-family ID."""
    family = str(value or DEFAULT_FIT_FAMILY).strip().lower()
    return _FIT_FAMILY_ALIASES.get(family, family)


def fit_family_spec(fit_family: str) -> FitFamilySpec:
    """Return the declared contract for a canonical fit-family ID."""
    try:
        return _FIT_FAMILIES[fit_family]
    except KeyError as exc:
        supported = ", ".join(sorted(_FIT_FAMILIES))
        raise NotImplementedError(f"Unsupported fit family: {fit_family}. Supported families: {supported}") from exc


def empty_fit_result(fit_family: str, n_points: int) -> dict:
    """Build a NaN-filled result shell for a failed fit."""
    spec = fit_family_spec(fit_family)
    result = {
        "MASE": np.nan,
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


def fit_model_family(x: np.ndarray, y: np.ndarray, fit_family: str) -> dict:
    """Fit one canonical model family and return its parameters and diagnostics."""
    spec = fit_family_spec(fit_family)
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
    absolute_errors = np.abs(residuals)
    naive_absolute_errors = np.abs(np.diff(y))
    naive_mae = float(np.mean(naive_absolute_errors)) if len(naive_absolute_errors) else np.nan
    mase = np.nan if pd.isna(naive_mae) or naive_mae == 0 else float(np.mean(absolute_errors) / naive_mae)
    ss_res = float(np.sum(residuals ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r_squared = np.nan if ss_tot == 0 else float(1 - (ss_res / ss_tot))
    rmse = float(np.sqrt(np.mean(residuals ** 2)))

    if covariance is None or np.any(~np.isfinite(covariance)):
        stderr = np.full(len(spec.param_names), np.nan, dtype=float)
    else:
        stderr = np.sqrt(np.diag(covariance))

    result = {
        "MASE": mase,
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


def build_fit_curve(
    fit_result,
    fit_family: str,
    x_min: float,
    x_max: float,
    num_points: int = DEFAULT_FIT_PLOT_POINTS,
) -> pd.DataFrame:
    """Build a smooth fitted curve for plotting an already successful fit."""
    spec = fit_family_spec(fit_family)
    num_points = max(int(num_points), 2)
    x_values = np.linspace(float(x_min), float(x_max), num_points)
    params = [float(fit_result[param_name]) for param_name in spec.param_names]
    y_values = spec.model(x_values, *params)
    return pd.DataFrame({"x": x_values, "y": y_values})


def format_fit_annotation(fit_result) -> str:
    """Return the compact fit summary used by static and interactive views."""
    fit_family = fit_result["fit_family"]
    spec = fit_family_spec(fit_family)
    if fit_result["status"] != "success":
        return f"{spec.equation}\nFit failed: {fit_result['message']}"

    r_squared = fit_result["r_squared"]
    r_squared_text = "nan" if pd.isna(r_squared) else f"{float(r_squared):.4f}"
    mase = fit_result["MASE"]
    mase_text = "nan" if pd.isna(mase) else f"{float(mase):.4f}"
    lines = [spec.equation, f"R^2 = {r_squared_text}", f"MASE = {mase_text}"]
    for param_name in spec.param_names:
        lines.append(f"{param_name} = {float(fit_result[param_name]):.4g}")
    if "t_half" in fit_result.index and pd.notna(fit_result["t_half"]):
        lines.append(f"t_half = {float(fit_result['t_half']):.4g}")
    return "\n".join(lines)
