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
- `functions/plotting/plot_recipes.py`
- `functions/plotting/bar_graph.yaml`
- `functions/plotting/line_graph.yaml`
- `functions/plotting/lum_graph.yaml`
- `functions/plotting/MIC_graph.yaml`

## Current Shape

The plotting layer is organized around module-specific plot functions and YAML configuration blocks. `lum_graph.py` accepts either the standard transform DataFrames used by one-source time-series runs or the source-keyed transform bundles used by mixed runs. For mixed runs, it also plots the snapshot OD600 output when that data is available.

The bar, line, luminescence, and MIC templates use 24 pt plot titles, 16 pt axis
labels and ticks, and 16 pt legend text and titles. Visible legends use
Matplotlib's `best` placement. The defaults match the saved styling of
plot 3 in `261111_mag_test_r10`.

Each producer emits one **all-condition canonical page** for each scientific
plot type. It does not also emit control-only, experimental-only, or
condition/reporter-only versions of that same page. Run Hub uses the explicit
`unique_label` artist provenance stored in the canonical recipe to make those
condition subsets as plot-local, immutable iterations. Raw/normalized/fold
views, mean/replicate displays, readouts, and axis-scale choices remain
separate plot types and therefore separate canonical pages. Lum and Line-graph
condition-Bar plots are the exception: each readout has one initial-timepoint
canonical page; later measured timepoints are selected from the Transform cache
in Run Hub and saved only when reviewed as immutable iterations. `bar_graph.py`
is a static transformed-data producer, so it keeps one all-condition page per
readout and has no timepoint selector to duplicate.

Reference-normalized readouts produced by `data_transform.py`, such as
`RFP/OD600`, are discovered from `norm_string` and plotted alongside each raw
wavelength. They receive all-condition full-time-course, per-replicate, and
initial-timepoint Bar pages matching the corresponding raw readouts. Mixed
snapshot sources can also produce reference-normalized bar pages when those
columns are present.

`lum_graph.py` generates both initial- and peak-normalized views from the raw
per-replicate time series. Initial normalization divides each replicate by its
time-zero value (or its earliest value when no zero timepoint exists); peak
normalization divides it by that replicate's maximum. The plotter then computes
the grouped mean and standard deviation for each normalization basis. Raw
OD600 remains unnormalized.

Each plot family uses its configured Y-axis scale instead of automatically
creating both scales. Line pages read `line_plot.yaxis`, initial-timepoint
Lum Bars read `bar_plot.yaxis`, and mixed snapshot OD600 bars read
`od600_bar_plot.yaxis`; each value must be `linear` or `log`. Titles and stable
plot keys retain the corresponding `Linear Y` or `Log Y` tag so the experiment
hub can classify each page. Titles identify the scientific view rather than a
condition subset; condition scope is represented by the recipe and any saved
iteration overrides.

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

New canonical index entries also include an optional, JSON-safe `recipe`.
`plot_recipes.py` captures the final Matplotlib artists (line, point, and bar
coordinates), axes, labels, scales, limits, and styles. `lum_graph.py` adds
the plot kind, grouped/individual row summaries, encodings, and aggregation
meaning for its line and condition-bar pages. The shared PDF/index helper
records the same rendered recipe for `bar_graph.py` and other shared-helper
producers. Recipes are the read-only input for a future per-plot editor; they
do not change canonical plotting, transform data, or on-demand SVG behavior.
Filled confidence bands, error-bar segments, category tick labels, and
serializable legend handles are also included so a recipe renderer can retain
the readable canonical structure. The framework-free
`functions/main_hub/plot_recipe_adapter.py` reconstructs one recipe with a
strict visual-only override whitelist and returns an in-memory figure or SVG;
it neither writes files nor changes pipeline output. Shared legacy line, MIC,
and CFU producers now add the full transformed `unique_label` condition catalog
and explicitly tag their lines, bands, bars, error bars, individual points, and
custom legend entries at creation time. Curve-fit diagnostic entries likewise
tag their input, SD, fitted-curve, and legend artists with the declared fit
group and persist fit group/model metadata. These tags permit filtering only
after the relevant producer has been rerun; the adapter never guesses links
from color or artist order.

The shared `save_figure_pdf_and_svg` path used by bar, line, MIC, and CFU
plotters follows the same PDF-first policy. It writes or refreshes the plot
index as each PDF page is saved but does not save routine SVGs. When Main Hub
requests one of those indexed pages, it reruns the configured plotter with PDF
writing disabled and the shared helper saves only the matching stable plot key.

New SVG exports preserve labels as editable SVG `<text>` elements using a scoped
`svg.fonttype: none` setting. This applies to shared canonical/on-demand exports,
Run Hub recipe previews and saved iterations, and interactive-fit SVG exports.
MathText may use multiple editable text spans for mixed fonts and superscripts.
The shared `functions/plotting/svg_export.py` exporter bakes plotted lines, fit
curves, bars, markers, error bars, bands, spans and data annotations into embedded
300-dpi PNG layers at the figure's physical dimensions. Inset axes follow the
same rule. Data values are not resampled or altered; artist order, clipping,
transparency and layering are preserved. Presentation text (titles, axis/tick
labels and legends), axes, gridlines and legend symbols stay editable vectors.
Edit data-related styling through the Main Hub recipe controls and regenerate
rather than moving individual marks in a vector editor.

SVG cleanup unwraps only attribute-free groups and Matplotlib's unreferenced
inert automatic wrappers. It retains semantic/custom groups, referenced IDs,
styles, transforms, opacity and clipping. Artist raster flags and global styles
are restored even on render failure, keeping PDF/PNG rendering unchanged.
Recipe iteration metadata records the SVG export policy/version and raster DPI.
Fonts must be available in the editor for matching text appearance.

This reduces editable object count rather than guaranteeing smaller byte size:
embedded 300-dpi image layers can increase bytes for otherwise simple plots.
Enlarging the figure beyond its export size magnifies the data pixels; choose
the intended physical figure dimensions before exporting.

Existing SVG files and immutable iteration/evidence artifacts are not rewritten.
An existing download still returns its existing artifact; generate a new export
or save a new plot iteration after restarting Main Hub to obtain editable text.

Run Hub card captions start with their matching page number in `(n)` form, and
each eligible card exposes its own **Download SVG** action beside **Open full
size**. The number is interface metadata: it is not added to the title drawn
inside the PDF or SVG. Stable SVG filenames retain the existing
`NN_<slug>.svg` convention, so the interface label does not rename artifacts or
invalidate evidence provenance. An on-demand download updates only the card's
download state; it does not recreate the report or clear the active plot search
and filters.

## Interactive plot iterations

The current PDF-first and on-demand-SVG workflow remains the canonical plotting
path. The native Run Hub editor layers immutable, plot-specific iterations over
that baseline rather than changing `master_config.yaml` or rerunning the
complete graph set for a visual correction. `v0` is the indexed canonical PDF
page (with an optional on-demand SVG); `v1` and later iterations are saved
separately with source-data, configuration, and override provenance. After
every successful Plotting stage, `master_main.py` registers the canonical
baseline. A changed configuration, transform fingerprint, or plot index makes
old edits stale but preserves them for comparison and explicit recreation on
the new baseline. The complete contract lives in
[`interactive-plot-iterations.md`](interactive-plot-iterations.md).

Legend generation now stays scoped to the rows actually present in the plotted
subset, so control-only figures do not inherit legend entries from unrelated
conditions elsewhere in the run.

## Notes

- Keep figure naming and output stems explicit.
- Keep layout and styling conventions documented separately from code.
- Put reusable plot rules in documentation when they matter across multiple modules.
- Keep temporal normalization calculations per replicate before grouped means
  are computed.
