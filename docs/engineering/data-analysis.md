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

- `fit_family` selects the fit implementation. For now, `single_exponential_decay` is supported.
- `module_type` is still accepted as an alias for the fit-family selector so older config drafts can be reused.
- `analysis_target` or `fit_target` chooses the y-column to fit.
- `x_column` chooses the x-axis column and defaults to `time`.
- `group_by` optionally overrides the per-series grouping columns used for fitting.

For `single_exponential_decay`, the model is `y = A * exp(-k * t) + C`.

- Initial `A` comes from the maximum of the selected data.
- Initial `C` comes from the minimum of the selected data.
- Initial `k` is `1.0`.
- The fit constrains `A >= 0` and `k >= 0` so the solver stays in the decay regime.
- The returned fit table includes `t_half`, computed as `ln(2) / k`, plus the fitted `half_value` and `initial_value` for reference.

## Export Contract

When analysis is enabled, `master_main.py` collects every analysis return value into a single dictionary and writes `results/analysis.xlsx`.

- Each analysis script becomes one sheet.
- Sheet names come from the analysis script file name, such as `curve_fit` or `stats`.
- The exported sheet contains the analysis module's returned data converted to a tabular form when needed.

## Notes

- The current scaffold is intentionally minimal.
- `master_main.py` now reads `data_analysis.enabled` and runs each configured script in order before plotting.
- `master_main.py` now also exports the analysis outputs to `results/analysis.xlsx`.
- `curve_fit.py` now writes its own `results/curve_fit_results.xlsx` workbook with both the cleaned fit input and the fit summary table.
- `curve_fit.py` now includes `t_half` in the returned analysis table so `analysis.xlsx` captures the half-life for each fitted series.
- Future analysis modules should follow the same naming pattern as the other step folders so the config stays easy to read and update.
