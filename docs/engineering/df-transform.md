# Data Transformation

This document describes the dataframe transformation layer in `functions/df_transform/`.

## Scope

- Convert imported plate-reader data into grouped analysis tables.
- Build plotting labels and analysis labels from experiment metadata.
- Normalize values where the selected workflow requires it.

## Main Files

- `functions/df_transform/data_transform.py`
- `functions/df_transform/data_transform.yaml`

## Current Shape

The transform layer currently:

- Creates composite labels for analysis and plotting.
- Groups rows into summary tables.
- Handles blank subtraction and wavelength-specific normalization.
- Exports normalized columns alongside the raw and OD-normalized values so downstream plots can read the normalized series directly from the final dataframes.
- Exports processed outputs for downstream plotting and inspection.

The same module now also contains `df_transform_mix_data(...)`, which accepts
the separate snap/time bundles returned by `platereader_mix.py` and runs the
existing single-source transform logic independently on each source. The mix
workflow keeps OD600 and luminescence separate at transform time, but the
resulting final dataframes still include normalized columns for each
available series so plotting no longer has to recompute them.

The active transform path now canonicalizes legacy template metadata at the
input boundary. Older runs can still arrive with `inducer_*` and
`*_concentration` columns from legacy `template.xlsx` files, but
`data_transform.py` converts those inputs to the canonical `parameter_*` and
`*_value` fields before grouping, analysis, export, or plotting consume the
data. The exported transform outputs are parameter-only.

If canonical `parameter_*` columns exist but contain empty cells, the transform
fills those cells from matching legacy alias columns before labels are built.
`unique_label` and `plotting_label` share the same parameter label formatter so
parameter names, values, and units stay consistent and missing values do not
render as literal `nan` text.

The mixed transform path now processes the `snap` and `time` sources
sequentially and exports one `results/final_data.xlsx` workbook. That workbook
uses source-specific sheets: `snap_grouped_df`, `snap_final_combined_df`,
`time_grouped_df`, and `time_final_combined_df`. The in-memory return value
still keeps the snap and time dataframes separate so plotting can use the snap
dataframe for OD600 bars and the time dataframe for luminescence time series.
The Excel save still writes through a local temp file before atomically
replacing the target workbook in the experiment folder.

The matching template file, `functions/df_transform/data_transform.yaml`, now
documents both the standard single-source transform and the mixed transform
entry point. It also exposes `normalization.method`, where `init` divides each
series by its initial/time-zero value and `max` divides each series by its
maximum value. Existing normalized export columns keep the `*_norm0` suffix for
compatibility with current plot and analysis configs.

## Notes

- Keep the transform stage separate from file selection and raw import.
- Keep template-dependent column logic visible and easy to update when the run format changes.
- Use the YAML config to control which metadata fields contribute to plotting labels.
- When a plot family needs normalization, add the normalized columns in the transform layer and treat plotting as a read-only consumer of those exports.
- Keep any remaining legacy metadata aliasing isolated at the transform input boundary until the import layer can canonicalize old template workbooks earlier in the pipeline.
