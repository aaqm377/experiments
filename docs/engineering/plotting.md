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

`lum_graph.py` generates both initial- and peak-normalized views from the raw
per-replicate time series. Initial normalization divides each replicate by its
time-zero value (or its earliest value when no zero timepoint exists); peak
normalization divides it by that replicate's maximum. The plotter then computes
the grouped mean and standard deviation for each normalization basis. Raw
OD600 remains unnormalized.

Each plot family uses its configured Y-axis scale instead of automatically
creating both scales. Line pages read `line_plot.yaxis`, selected-timepoint
bars read `bar_plot.yaxis`, and mixed snapshot OD600 bars read
`od600_bar_plot.yaxis`; each value must be `linear` or `log`. Titles and stable
plot keys retain the corresponding `Linear Y` or `Log Y` tag so the experiment
hub can classify each page. Condition-specific titles keep the condition label
first so condition-scope classification remains reliable.

Normalized luminescence plots can accept `line_plot.normalized_ylim` from
`master_config.yaml` to clamp only normalized pages. On a log page, a
non-positive configured lower bound is ignored while the configured upper
bound is retained.

The mixed luminescence plotter applies `line_plot.xlim` on raw and normalized
line pages. Raw non-OD line pages honor `line_plot.ylim`, normalized pages use
`line_plot.normalized_ylim` when set, and raw OD600 line pages autoscale.
Set `line_plot.border_color` to a Matplotlib color to apply that color to the
edge of each line-plot data marker; leave it blank to retain the existing
marker styling.

Time-series plotters share `line_plot.light_overlay`, which is disabled by
default. When enabled, it renders colored intervals behind the data either as
a narrow `timeline` strip at the top or bottom of the axes, or as a full-height
`span`. Its schedule accepts either a repeating `duty_cycle` with ordered
light/dark phases, or explicit `[start, end]` `intervals`. Schedule times use
the configured `minutes` or `hours` unit and are converted to the plots'
hour-based x-axis before rendering; intervals outside the displayed x-range
are clipped.

`lum_graph.py` also renders an OD600 per-condition bar plot when the mixed
transform bundle includes snapshot data with `mean_OD600`/`std_OD600` columns.
The page uses the same bar styling and legend machinery as the luminescence
snapshot bars, with optional `od600_bar_plot` settings for visibility, y-axis
limits, label text, and value label formatting.

Routine `lum_graph.py` runs write the multipage PDF and
`results/svg/<output_stem>/plot_index.json`. The index maps each stable plot key
and title to its PDF page and intended SVG filename. Bulk SVG output is disabled
by default through `export.svg: false`; `export.svg: true` remains available
when every page is needed. The main hub uses the index to regenerate exactly
one selected page as SVG on demand, saves it beside the index, and returns that
same file as a browser download.

Plot indexes also identify their producing stage and module. This lets Main Hub
route a missing luminescence SVG to `lum_graph.py` while routing an indexed
analysis graph to its analysis exporter. Indexed PDF pages remain visible in
the Run Hub before any SVG has been generated.

The shared `save_figure_pdf_and_svg` path used by bar, line, MIC, and CFU
plotters follows the same PDF-first policy. It writes or refreshes the plot
index as each PDF page is saved but does not save routine SVGs. When Main Hub
requests one of those indexed pages, it reruns the configured plotter with PDF
writing disabled and the shared helper saves only the matching stable plot key.

Run Hub card captions start with their matching page number in `(n)` form, and
each eligible card exposes its own **Download SVG** action beside **Open full
size**. The number is interface metadata: it is not added to the title drawn
inside the PDF or SVG. Stable SVG filenames retain the existing
`NN_<slug>.svg` convention, so the interface label does not rename artifacts or
invalidate evidence provenance. An on-demand download updates only the card's
download state; it does not recreate the report or clear the active plot search
and filters.

Legend generation now stays scoped to the rows actually present in the plotted
subset, so control-only figures do not inherit legend entries from unrelated
conditions elsewhere in the run.

## Notes

- Keep figure naming and output stems explicit.
- Keep layout and styling conventions documented separately from code.
- Put reusable plot rules in documentation when they matter across multiple modules.
- Keep temporal normalization calculations per replicate before grouped means
  are computed.
