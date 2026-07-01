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

The plotting layer is organized around module-specific plot functions and YAML configuration blocks. The bar-graph path currently carries the most behavior, including control comparisons, per-condition plotting, and styling logic. The mixed luminescence path now uses `lum_graph.py` to plot timeseries-only outputs from the mixed transform bundle.

`lum_graph.py` now treats the transform output as the source of truth for
time-zero normalization. It reads the exported `*_norm0` columns from the
grouped/final dataframes instead of recalculating those values inside the
plotting stage.

The normalized luminescence plots can also accept `line_plot.normalized_ylim`
from `master_config.yaml` to clamp the y-axis only on the time-zero-normalized
pages.

The mixed luminescence plotter now applies `line_plot.xlim` on both raw and
time-zero-normalized line pages. Raw line pages also honor `line_plot.ylim`,
while normalized pages continue to use `line_plot.normalized_ylim` when it is
set.

Legend generation now stays scoped to the rows actually present in the plotted
subset, so control-only figures do not inherit legend entries from unrelated
conditions elsewhere in the run.

## Notes

- Keep figure naming and output stems explicit.
- Keep layout and styling conventions documented separately from code.
- Put reusable plot rules in documentation when they matter across multiple modules.
- Prefer exporting reusable normalization logic from the transform layer so plot modules stay focused on presentation.
