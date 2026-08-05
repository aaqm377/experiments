# Data Analysis

This document describes the analysis layer that will live in `functions/data_analysis/`.

## Purpose

- Run reusable post-transform analyses before plotting or export.
- Keep analysis code separate from dataframe transformation and plotting.
- Make each analysis script selectable from `master_config.yaml`.

## Current Structure

- `functions/data_analysis/curve_fit.py`
- `functions/data_analysis/curve_fit.yaml`

## Config Contract

The master config is expected to grow a `data_analysis` block with:

- A top-level toggle that turns analysis on or off.
- A list of analysis scripts to run in order.
- Script-specific `file` and `module_type` values that mirror the existing step templates.

## Curve Fit Notes

The first concrete analysis family lives in `functions/data_analysis/curve_fit.py`.

- `fit_family` selects the fit implementation.
- Supported fit families are `single_exponential_decay`, `linear`, `logarithmic`, `hill`, and `sinusoidal`.
- The fit implementation is registry-based: each family declares its model function, parameter names, minimum point count, initial guess, bounds, optional validation, and optional derived metrics in one place.
- `module_type` is still accepted as an alias for the fit-family selector so older config drafts can be reused.
- `analysis_target` or `fit_target` chooses the y-column to fit. It can be a single column or a list of columns, such as `mean_Luminescence` and `mean_Luminescence_norm0`, when the same analysis should run on mean and normalized data.
- `x_column` chooses the x-axis column and defaults to `time`.
- `group_by` optionally overrides the per-series grouping columns used for fitting.
- `plot_fits` controls whether curve-fit diagnostics are plotted. It defaults to `true`.
- `fit_plot.output_stem` controls the diagnostics PDF/index name stem and defaults to `curve_fit_plots`; older `fit_plot_output_stem` config is still accepted.
- `fit_plot.export.pdf` defaults to `true`, while `fit_plot.export.svg` defaults to `false`. Setting SVG to `true` remains available for an intentional bulk export.
- `fit_plot.points` controls how many points are used for the smooth fitted curve and defaults to `200`; older `fit_plot_points` config is still accepted.
- `fit_plot` can also set figure size, axis limits, y-axis scale, axis/tick font sizes, input point styling, input SD error-bar styling, fit-line styling, and legend placement.

For `single_exponential_decay`, the model is `y = A * exp(-k * t) + C`.

- Initial `A` comes from the maximum of the selected data.
- Initial `C` comes from the minimum of the selected data.
- Initial `k` is `1.0`.
- The fit constrains `A >= 0`, `k >= 0`, and `C >= 0` so the solver stays in the decay regime with a nonnegative signal baseline.
- The returned fit table includes `t_half`, computed as `ln(2) / k`, plus the fitted `half_value` and `initial_value` for reference.

Other supported model forms:

- `linear`: `y = m * x + b`.
- `logarithmic`: `y = A * log(x) + B`; all x values must be greater than `0`.
- `hill`: `y = bottom + (top - bottom) * x^n / (EC50^n + x^n)`; x values must be non-negative.
- `sinusoidal`: `y = amplitude * sin(angular_frequency * x + phase) + offset`.

## Export Contract

When analysis is enabled, `master_main.py` collects every analysis return value into a single dictionary and writes `results/analysis.xlsx`.

- Each analysis script becomes one sheet.
- Sheet names come from the analysis script file name, such as `curve_fit` or `stats`.
- The exported sheet contains the analysis module's returned data converted to a tabular form when needed.

## Notes

- The current scaffold is intentionally minimal.
- `master_main.py` now reads `data_analysis.enabled` and runs each configured script in order before plotting.
- `master_main.py` now also exports the analysis outputs to `results/analysis.xlsx`.
- `curve_fit.py` now writes its own `results/analysis/curve_fit_results.xlsx` workbook with cleaned `fit_input`, a stable `plot_input` sheet used for on-demand figure regeneration, and the `fit_results` summary table.
- `curve_fit.py` includes `MASE` in the fit summary table and diagnostics legend. MASE is computed as the fit mean absolute error divided by the mean absolute one-step naive change in the same sorted series; it is reported as `NaN` when the naive denominator is zero or unavailable.
- `curve_fit.py` supports multi-target fitting. When `analysis_target` is a list, each target gets its own fit result rows and diagnostics pages while sharing the same model family, x-column, and grouping rules.
- `curve_fit.py` now writes `results/analysis/curve_fit_plots.pdf` and `results/analysis/svg/curve_fit_plots/plot_index.json` by default. Each fitted series gets an indexed diagnostics page with the data points used for fitting, available input standard-deviation error bars, the fitted curve, and a combined legend whose title shows the model equation plus the R^2/MASE/parameter summary. Failed fits still get a data-only page with the equation and failure message. Main Hub renders those PDF pages directly and creates a matching SVG only when its card's download action is used.
- Curve-fit diagnostics infer standard-deviation columns from mean targets when possible, such as `mean_Luminescence` to `std_Luminescence` and `mean_Luminescence_norm0` to `std_Luminescence_norm0`; `std_column` can override this with a single column name or a target-to-SD mapping.
- `curve_fit.py` now includes `t_half` in the returned analysis table so `analysis.xlsx` captures the half-life for each fitted series.
- `curve_fit.py` keeps fit-family-specific logic in a registry so additional models can be added without changing the group iteration, export, or diagnostics plotting paths.
- Future analysis modules should follow the same naming pattern as the other step folders so the config stays easy to read and update.
