# Plotting

This document describes the plotting layer in `functions/plotting/`.

## Scope

- Generate publication-style figures from processed experiment tables.
- Support bar graphs, line graphs, MIC-style figures, and related plot families.
- Keep plot styling and plot selection controlled by configuration.

## Main Files

- `functions/plotting/bar_graph.py`
- `functions/plotting/line_graph.py`
- `functions/plotting/lum_graph.py`
- `functions/plotting/MIC_graph.py`
- `functions/plotting/CFU_graph.py`
- `functions/plotting/plotting_functions.py`
- `functions/plotting/bar_graph.yaml`
- `functions/plotting/line_graph.yaml`
- `functions/plotting/lum_graph.yaml`
- `functions/plotting/MIC_graph.yaml`

## Current Shape

The plotting layer is organized around module-specific plot functions and YAML configuration blocks. The bar-graph path currently carries the most behavior, including control comparisons, per-condition plotting, and styling logic. `lum_graph.py` accepts either the standard transform DataFrames used by one-source time-series runs or the source-keyed transform bundles used by mixed runs. For mixed runs, it also plots the snapshot OD600 output when that data is available.

Reference-normalized readouts produced by `data_transform.py`, such as
`RFP/OD600`, are discovered from `norm_string` and plotted alongside each raw
wavelength. They receive the same full-time-course, condition-specific,
per-replicate, and selected-timepoint bar pages as the corresponding raw
readouts. Mixed snapshot sources can also produce reference-normalized bar
pages when those columns are present.

`lum_graph.py` now treats the transform output as the source of truth for
normalization. It reads the exported `*_norm0` columns from the
grouped/final dataframes instead of recalculating those values inside the
plotting stage.

The normalized luminescence plots can also accept `line_plot.normalized_ylim`
from `master_config.yaml` to clamp the y-axis only on the normalized
pages.

The mixed luminescence plotter now applies `line_plot.xlim` on both raw and
normalized line pages. Raw line pages also honor `line_plot.ylim`,
while normalized pages continue to use `line_plot.normalized_ylim` when it is
set.

`lum_graph.py` also renders an OD600 per-condition bar plot when the mixed
transform bundle includes snapshot data with `mean_OD600`/`std_OD600` columns.
The page uses the same bar styling and legend machinery as the luminescence
snapshot bars, with optional `od600_bar_plot` settings for visibility, y-axis
limits, y-axis scale, label text, and value label formatting.

Legend generation now stays scoped to the rows actually present in the plotted
subset, so control-only figures do not inherit legend entries from unrelated
conditions elsewhere in the run.

## Notes

- Keep figure naming and output stems explicit.
- Keep layout and styling conventions documented separately from code.
- Put reusable plot rules in documentation when they matter across multiple modules.
- Prefer exporting reusable normalization logic from the transform layer so plot modules stay focused on presentation.
