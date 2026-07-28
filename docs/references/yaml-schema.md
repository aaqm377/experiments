# YAML Schema Reference

This file should document the meaning of each `master_config.yaml` field.

## Candidate Sections

- Input file settings.
- Readout type.
- Analysis toggle and analysis script list.
- Plot type.
- Plot labels.
- Gradient and palette settings.
- Graph parameters.

## Status

This is a placeholder for a field-by-field configuration reference.

## Fields Observed In Current Notes

- `file_name`
- `inducers`
- `plate_format`
- `readout_type`
- `data_analysis`
- `plot_type`
- `gradient_palette`
- `gradient_num`
- `plotting_label`
- graph parameters

## Analysis Block Notes

- `data_analysis.enabled`: turns the stage on or off.
- `data_analysis.scripts`: ordered list of analysis script entries.
- Each script entry should include `file` and `params.module_type`.
- `master_main.py` exports the collected outputs to `results/analysis.xlsx`, using one sheet per analysis script.

## Luminescence Plot Parameters

- `plotting.params.line_plot.normalized_ylim`: optional `[ymin, ymax]` pair applied only to the normalized luminescence plots in `functions/plotting/lum_graph.py`.
- `plotting.params.line_plot.yaxis`: required `linear` or `log` scale for line plots.
- `plotting.params.bar_plot.yaxis`: required `linear` or `log` scale for selected-timepoint bars.
- `plotting.params.od600_bar_plot.yaxis`: required `linear` or `log` scale for mixed snapshot OD600 bars.
- `plotting.params.export.pdf`: writes the combined multipage PDF; defaults to `true`.
- `plotting.params.export.svg`: writes every indexed plot as SVG; defaults to `false` because the main hub can generate a selected SVG on demand.

## Curve Fit Parameters

The `curve_fit` analysis module currently supports a single exponential-decay family.

- `fit_family` or `module_type`: selects the fit family. Use `single_exponential_decay`.
- `analysis_target` or `fit_target`: names the y-column to fit.
- `x_column`: names the x-axis column, usually `time`.
- `group_by`: optional list of columns used to fit each series independently.
- `fit_plot`: optional nested diagnostics plotting settings for output naming, curve resolution, axes, point styling, error-bar styling, fit-line styling, and legend placement.
- `single_exponential_decay` uses the model `y = A * exp(-k * t) + C`.
- The initial guesses are `A = max(data)`, `C = min(data)`, and `k = 1.0`.
- The fit bounds keep `A >= 0`, `k >= 0`, and `C >= 0` for decay-only fits with a nonnegative signal baseline.
- The returned analysis table includes `t_half`, `half_value`, and `initial_value` for each fitted series.

## Guidance

Document each field with:

- What it controls.
- Whether it is required.
- What values are allowed.
- A minimal example.

## Template Relationship

The YAML files in `functions/` are step templates that feed the run-specific `master_config.yaml`:

- `functions/data_import/<name>.yaml` populates `STEP 1: DATA IMPORT`.
- `functions/df_transform/<name>.yaml` populates `STEP 2: DATAFRAME TRANSFORMATION`.
- `functions/data_analysis/<name>.yaml` populates `STEP 3: DATA ANALYSIS`.
- `functions/plotting/<name>.yaml` populates `STEP 4: PLOTTING`.

The selected YAML block should match the `.py` module chosen for that step so the config and code stay synchronized.
