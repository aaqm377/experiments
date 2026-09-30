# Interactive Curve Fit

## Parameter 1 response fits

Run Hub's **Interactive Curve Fit → X variable** now offers **Elapsed time**
and **Parameter 1**. Choose Parameter 1, select a fixed-condition series and
`mean_OD600` (or another available output), brush the desired range, and click
**Calculate fit**. The existing model choices, reviewed save, and SVG/PNG
export workflow apply to both X variables.

Parameter 1 mode combines concentration levels while holding condition,
reporter, selection, parameter names/units, Parameter 2 value, control,
reference, and measurement time fixed. It uses persisted grouped means and
SDs with the associated replicate points. X values are numeric and sorted;
duplicate aggregate X values within a series are rejected rather than silently
averaged. `functions/parameter_series.py` defines the shared grouping contract
used by the parameter plots and the fit catalog.

Time mode preserves the existing `unique_label` series identity. Parameter
mode uses a stable serialized identity for the fixed metadata, excluding
Parameter 1 value. Saved records and input fingerprints include `x_column`,
and saved chart settings contain the actual parameter name and units. Existing
schema-1 `timepoints` fields retain their names for compatibility but contain
the selected X coordinates; consult `source.x_column` (default `time` for older
records) for their meaning. Exponential half-response values likewise use the
selected X units. Source workbooks are never rewritten by fitting.

`MIC_graph.py` retains the `plot_mic_graph` entry point, but now renders every
raw wavelength versus Parameter 1 with labels derived from the data. Each
measurement time and parameter name/unit pair gets its own response page.
By default it also delegates each wavelength/time bar page to `bar_graph.py`,
using the same `bar_plot` settings. `include_bar_plots: false` disables these
pages. Response plots use `line_plot`; `line_plot.xlabel: null` derives the
axis label and `xlim: null` fits the measured parameter range. Bar PDFs/SVGs
have separate `<output_stem>_bars_tN_wN` stems to avoid overwriting response
pages. Interactive fitting reads finalized data, so either plot style can be
studied with the same fitted parameter response.

The historical time-series-only descriptions below describe the original
workflow; the grouping and axis rules above extend it to parameter responses.

## Reload and update saved IF fits

Use **Reload saved fits**, then choose an IF under **Reload IF0X for editing**.
The selector lists the latest valid revision of each run-local IF. **New fit**
starts an independent analysis and allocates the next IF identifier.

Reload restores the saved X variable, full condition identity, output column,
model, selected-range rationale, and X-range endpoints. The numeric start/end
fields make the restored range visible and editable; a new horizontal brush
takes precedence, and editing the numeric fields resets the brush chart.
Changing the model or range does not reset the rationale text.

When the workbook hash and exact selected X values, means, and SDs match, the
saved parameters, diagnostics, and fitted curve are restored without running
the optimizer. Changed inputs clear that calculation until **Calculate fit**
is clicked. Changed finalized data produce a historical-data warning and
require a fresh calculation/review; missing saved condition/output identities
are not silently replaced with the first available choice. Saving also rereads
the selected values and rejects data changes since calculation.
The **Saved IFNN vN snapshot** accordion shows the original selected data and
curve independently of current finalized data, including when a changed
workbook prevents that historical computation from being reused.

After review, **Update IFNN (new revision)** keeps the IF identity but writes a
new immutable revision, for example:

```text
results/interactive_fits/IF01.json       original/v1
results/interactive_fits/IF01.v2.json    updated fit, same IF01 identity
results/interactive_fits/IF01.v3.json    next update
```

Each revision records its revision number and predecessor path/hash. Writes
use the existing run-local lock and atomic-create semantics; a competing
update, altered selected record, or stale head requires reload before saving.
Reload saved fits after an update to edit its newest revision. Legacy records
without a revision field remain v1 and need no migration.

Exports list all valid revisions and use revision-specific names such as
`IF01.v2.svg` and `IF01.v2.png`. Original `IF01.svg` exports and curated `F0X`
snapshots remain valid, since original JSON files are never rewritten. Each
export/curation retains the exact source revision's path and hash; an update
does not automatically export or recurate evidence.

`functions/main_hub/interactive_fit_reload.py` owns read-only restoration;
`interactive_fit_records.py` owns explicit revision writes;
`functions/experiment_records/interactive_fit_evidence.py` validates/discovers
revision records and derivatives. The notebook owns selector/range widgets
and explicit calculate/approve/save triggers; fit mathematics are unchanged.

The stage descriptions below retain the original new-fit workflow; revision
updates extend that workflow without changing its immutable-record guarantees.

## Status

**Stages 1–9 complete.** This document fixes the data and provenance contract
for the Run Hub **Interactive Curve Fit** workspace. Stage 2 extracted the
framework-free shared fit core, Stage 3 provides its read-only finalized-data
catalog, Stage 4 provides selectors and a horizontal-brush time-series view,
Stage 5 provides an explicit in-memory calculation and diagnostics view, and
Stage 6 validates choices and captures a range rationale, and Stage 7 saves a
reviewed calculation as a separate immutable artifact. The workspace does not
change pipeline output or `master_config.yaml`.

## Purpose

The workspace will let a scientist choose one experimental condition and one
pipeline-produced time-series output, brush a time interval, calculate a
declared curve-fit model, inspect the result, and explicitly save that result
as a reproducible interactive analysis artifact.

It is intentionally distinct from **Edit a plot**. Plot editing is a
visual-only recreation of an existing canonical plot; changing a fit model or
the observations used for a fit is an analysis decision.

## Stage 1 decisions

### Condition identity

The condition selector uses the complete transformed `unique_label` value as
its stable identity. Short display labels may be shown alongside it, but are
not used for selection, persistence, or artifact matching. This preserves all
condition parameters when multiple conditions share a shorter name.

### Data-source exposure

The workspace exposes every compatible numeric output produced by the selected
run's finalized time-series workbooks. It does not expose arbitrary raw
workbook columns or recompute transformations in the browser.

For a standard time-series run, source records are discovered from:

| Role | Workbook sheet | Examples |
| --- | --- | --- |
| Replicate display | `final_data.xlsx` / `final_combined_df` | `OD600`, `Luminescence`, `Luminescence/OD600`, `Luminescence_norm0` |
| Aggregate fit source | `final_data.xlsx` / `grouped_df` | `mean_OD600`, `mean_Luminescence`, `mean_Luminescence_norm0` |
| Aggregate uncertainty | `final_data.xlsx` / `grouped_df` | `std_OD600`, `std_Luminescence`, `std_Luminescence_norm0` |

The source catalog must pair an aggregate `mean_<readout>` with its replicate
`<readout>` and, when present, `std_<readout>` counterpart. Every selector
option displays both a human-readable description and the exact persisted
column name. For example: `Luminescence — time-zero normalized
(mean_Luminescence_norm0)`.

The first implementation will display individual replicate points plus the
matching grouped mean and standard deviation, and fit the grouped mean. A
future per-well fitting mode is a distinct analysis mode and must not reuse an
aggregate-fit artifact identifier.

### Time and selection semantics

`time` is a numeric elapsed-hours axis from finalized pipeline data. A brush
selection denotes one contiguous interval, snaps to the exact recorded
timepoints, and persists both its inclusive endpoints and the exact selected
timepoint values. The preview visually distinguishes selected from excluded
observations. A non-contiguous point selection is out of scope for the first
version because it is harder to interpret and reproduce.

### Fit families and validation

The initial model selector reuses the existing curve-fit registry:

- single exponential decay;
- linear;
- logarithmic;
- Hill;
- sinusoidal.

Each family retains its existing initial-guess, bounds, domain validation, and
minimum-point requirements. The workspace must reject invalid selections
before fitting, including insufficient selected observations, non-positive
times for logarithmic fits, negative times for Hill fits, unavailable source
columns, and numerical convergence failures.

Fitting happens only after an explicit **Calculate fit** action. Dragging or
changing selectors prepares a preview request but does not repeatedly invoke
an optimizer.

### Interpretation and saved output

An in-memory result must show the model equation, selected condition and
source, selected timepoints, parameters and standard errors, RMSE, MASE, R²,
point count, and family-specific derived values such as half-life. An optional
scientist note records the rationale for the selected time interval.

A later explicit save creates an immutable interactive-fit artifact. It must
record at least the run ID, `unique_label`, source workbook/sheet/columns,
selected values and timepoints, model and settings, fit result and diagnostics,
source-data fingerprint, code/configuration fingerprints, chart settings,
note, and timestamp. Saved interactive fits receive an independent identifier
such as `IF01`; they do not alter canonical PDFs, regular analysis workbooks,
raw data, `master_config.yaml`, or `plot_iterations/`.

An approved saved artifact may later be exported and curated as `F0X` evidence
through an explicit evidence workflow. Promoting it into a canonical pipeline
analysis remains a separate future action that produces and reviews a full
configuration draft.

## Responsibility map

| Boundary | Owns | Inputs | Outputs | Side effects | Depends on |
| --- | --- | --- | --- | --- | --- |
| Curve-fit domain | model registry, selection validation, fitting, diagnostics | numeric x/y arrays, fit-family ID | typed fit result and smooth curve | none | NumPy, SciPy |
| Time-series catalog | compatible source discovery and aggregate/replicate/SD pairing | run path, finalized workbook | typed condition and output choices | workbook reads | pandas, run artifacts |
| Interactive-fit service | request assembly, fingerprints, save validation and immutable artifact writes | catalog source, selected condition/range/model, note | preview or saved record | explicit artifact save only | domain, catalog, filesystem |
| Run Hub view | controls, interactive brush chart, result display | explicit view model and widgets | rendered Marimo elements | none | Marimo and selected interactive chart adapter |
| `main_hub.py` | reactive widget ownership and explicit calculate/save triggers | widget values | service calls and rendered tab | no hidden fitting state | view and service |

Dependency direction is:

```text
Run Hub Marimo widgets / interactive chart
              -> interactive-fit service
                 -> time-series catalog + curve-fit domain
```

The curve-fit domain must not import Marimo, notebook state, or filesystem
services. The notebook must not own fit math, workbook parsing, or mutable
artifact state.

## Implementation boundaries

`functions/data_analysis/fit_core.py` is the mathematical source of truth. It
owns the fit-family registry, model functions, aliases, validation, fitting,
diagnostics, and smooth-curve generation. Both the configured pipeline and a
future interactive workspace call that core.

`functions/data_analysis/curve_fit.py` remains the pipeline adapter: it
resolves pipeline configuration, prepares/group dataframes, writes analysis
workbooks, and renders static diagnostic pages. Its static diagnostic-PDF
renderer remains separate because an interactive chart needs a different
presentation adapter and should not be extracted merely because the renderer
is long.

## Stage 3 finalized-data catalog

`functions/main_hub/interactive_curve_fit.py` now provides the framework-free,
read-only catalog service for one selected run:

- `load_curve_fit_catalog(run)` reads only `results/final_data.xlsx` and
  resolves either the standard `grouped_df`/`final_combined_df` sheets or the
  explicit `time_grouped_df`/`time_final_combined_df` pair of a mixed run.
- It exposes each complete `unique_label` as a `CurveFitCondition` and every
  numeric `mean_<readout>` as a `CurveFitOutput` in persisted column order.
- Each output explicitly records its matching replicate `<readout>` and
  optional `std_<readout>` columns, normalization classification, and a clear
  incompatibility message when replicate display data is unavailable.
- `curve_fit_catalog_readiness(...)` combines the selected condition, output,
  measured timepoints, and requested model family. It reports insufficient
  timepoints, unmeasured selections, and model-domain restrictions before any
  optimizer is run.

The service never falls back to a transform cache or raw workbooks. If a run
lacks suitable persisted final data, it returns an actionable error telling the
user to run Transform first.

## Stage 4 interactive selection view

Run Hub now includes an **Interactive Curve Fit** tab. It reads the selected
run's typed catalog and offers complete `unique_label` base-condition,
finalized-output, and shared-model selectors. Its Plotly chart always renders
the selected condition's individual replicate markers and grouped mean, with
standard-deviation bars when available.

The chart uses a horizontal box brush. A selected interval is passed through
the catalog service, which inclusively snaps it to the exact persisted
aggregate timepoints. Until a brush is made, all measured timepoints remain
selected. The tab reports model/readiness feedback for that snapped selection;
it deliberately has no optimizer, save action, or artifact write yet. Those
are later stages, so changing this view cannot alter pipeline output, canonical
figures, or `master_config.yaml`.

Plotly is a Hub-only UI dependency (declared in the `hub` Pixi feature and
`requirements-main-hub.txt`). The catalog, series loader, and selection
snapping remain framework-free so their behavior is covered by ordinary unit
tests.

## Stage 5 explicit fit calculation and explanation

**Calculate fit** is enabled only for a model-compatible snapped selection.
It calls the shared `fit_core.fit_model_family(...)` once, using the selected
aggregate mean values—the same default fitting source as the configured
pipeline. Adjusting the condition, output, model, or brush never invokes an
optimizer; it clears the displayed calculation until the user makes another
explicit request.

The in-memory result preserves the selected timepoints and their aggregate
values, compatible standard deviations, declared model/equation, fitted curve,
parameters and parameter standard errors, RMSE, MASE, R², point count, and
family-specific derived values such as exponential-decay half-life. Its result
chart shows selected observations in color, excluded observations muted, SD
bars where available, a shaded fitted interval, and the overlay only over that
selected interval. Standard deviations remain display uncertainty rather than
silently changing the shared pipeline's unweighted fitting behavior.

No calculation is written to disk in this stage. Persisting and curating an
interactive fit is a later explicit artifact workflow.

## Stage 6 validation and range rationale

The model-readiness gate is the single pre-fit validation source. It disables
**Calculate fit** and gives a direct reason when a brush contains too few
measured points, contains an unmeasured timepoint, or violates a model domain
(for example, time zero in a logarithmic fit). Compatible choices also state
the scientific/mathematical assumption of the selected model so the user can
judge whether it is appropriate before fitting.

Unexpected numerical failures are retained as an in-memory failed result with
actionable guidance: convergence failures suggest a simpler model, a different
range, or inspection of the aggregate series; domain failures identify the
unsuitable model/range constraint. No failed calculation writes an artifact.

The optional **Selected-range rationale** field lets the scientist record why
the selected interval was used. Its trimmed value is captured in the current
in-memory computation and shown in the fit summary.

## Stage 7 immutable approved-fit records

After a successful calculation, the Run Hub requires an explicit review
checkbox before enabling **Save approved fit as IF0X**. Saving creates exactly
one new JSON artifact at:

```text
experiment_data/<run>/results/interactive_fits/IFNN.json
```

`IFNN` is a run-local, monotonic identifier (`IF01`, `IF02`, and so on). The
save service holds a run-local file lock, chooses the next identifier, and
atomically creates the JSON file. An existing record is never rewritten. A
calculation cannot be saved if its exact selected timepoints no longer match
the current brush selection.

Each artifact is self-describing. It records the full `unique_label`
condition ID; source workbook hash, sheets, and aggregate/replicate/SD column
names; requested interval; exact selected timepoints, values, and SDs; a
fingerprint of those selected inputs; model/equation/initial guesses/parameter
estimates and uncertainty; diagnostics and fitted curve; chart-display
settings; optional range rationale; UTC timestamp; and the current Git,
`master_config.yaml`, and source-workbook revisions.

The service is isolated in
`functions/main_hub/interactive_fit_records.py`. Its only write target is the
new `results/interactive_fits/` directory. It never writes raw data,
`final_data.xlsx`, pipeline analysis results, canonical PDFs/SVGs, plot
iterations, or `master_config.yaml`. This makes an interactive fit a reviewed
analysis record rather than a silent replacement for the configured pipeline.

## Stage 8 export and evidence promotion

The **Export saved fit** controls list only validated `IFNN.json` records and
create an SVG or PNG derivative in the same `results/interactive_fits/`
folder. The renderer uses only the exact selected aggregate values, standard
deviations, fitted curve, title, and axis settings embedded in the saved
record; it does not reread or alter raw workbooks, finalized results, or
pipeline figures. Each export has a companion sidecar that records the source
`IFNN.json` path/hash, data fingerprint, condition/source column, model, output
format, artifact hash, and export timestamp. Existing export files are never
overwritten.

Each exported chart uses the same compact legend convention as configured
curve-fit diagnostics: its legend title contains the saved model equation,
available R²/MASE/RMSE diagnostics, and every fitted parameter estimate with
its standard error when estimable. These values come from the immutable fit
record, rather than being recalculated during export.

Only a verified `IFNN.svg` export can be selected under **Experiment record →
Curated evidence**. When explicitly promoted, it becomes the next immutable
`F0X.svg` snapshot. The evidence manifest and generated Markdown gallery retain
the `IFNN` ID, original-fit record hash/path, export sidecar hash/path,
model, and selected-data fingerprint. This gives conclusions an exact,
reviewable chain:

```text
IFNN.json (approved fit) → IFNN.svg (verified export) → F0X.svg (curated evidence)
```

PNG exports are presentation artifacts only and are deliberately not evidence
sources, because the existing curated-evidence gallery uses SVG snapshots.
Promoting an interactive fit into a canonical pipeline curve-fit configuration
remains out of scope and must be a future, separate configuration-review
workflow.

## Stage 9 validation and rollout

The Interactive Curve Fit workflow is validated as an additive, legacy-safe
Run Hub capability. Its focused tests cover all of the following:

- an inclusive horizontal brush snapping only to exact persisted timepoints;
- all five registered model families, with their interactive parameter and
  R² results compared directly to the configured pipeline adapter on the same
  persisted grouped-mean series;
- minimum-point, domain, unavailable-output, and convergence failures;
- immutable `IFNN` persistence and rejection of a save when the selection has
  changed after calculation;
- SVG/PNG export integrity and `IFNN.svg → F0X.svg` provenance promotion; and
- stale derivative detection: an SVG/PNG sidecar is no longer listed or
  eligible for evidence if its source `IFNN.json` hash has changed.

An `IFNN` record deliberately remains a historical, immutable analysis
snapshot when later pipeline data or configuration changes. It embeds the
source-workbook and `master_config.yaml` hashes needed to recognize that
historical context; it is never silently rebound to current data. In contrast,
an altered fit record is rejected by its derivative sidecar hash chain so an
export can never masquerade as a different saved fit.

Runs that do not expose a persisted compatible time-series pair fail without
falling back to raw data or caches. The UI reports whether `final_data.xlsx`
is absent (run Transform), the expected finalized sheet pair is unavailable,
the required `time`/`unique_label` columns are absent, no numeric
`mean_<readout>` columns exist, or a selected output lacks replicate display
data. This leaves legacy runs usable elsewhere in Run Hub while making the
Interactive Curve Fit prerequisite explicit.

The likely feature slice is:

```text
functions/data_analysis/fit_core.py            shared fitting core
functions/data_analysis/curve_fit.py           pipeline dataframe/export adapter
functions/main_hub/interactive_curve_fit.py   catalog, selection snapping, in-memory calculation
functions/main_hub/interactive_fit_records.py immutable interactive-fit IDs, provenance, atomic JSON save
functions/experiment_records/interactive_fit_evidence.py
                                                IF export rendering, export verification, evidence eligibility
functions/main_hub/views/interactive_curve_fit.py
                                                stateless Plotly/Marimo presentation
main_hub.py                                   visible widgets and reactive wiring
```

No feature module may import `main_hub.py`.

## Acceptance criteria for Stage 1

- `unique_label` is the sole persisted condition identity.
- All compatible finalized raw and normalized output columns are discoverable
  and displayed with exact source-column names.
- The default fit target is the grouped mean; replicate points and compatible
  standard deviations remain visible for interpretation.
- A saved fit can reproduce its exact selected data and model independently of
  the live UI.
- The interactive workflow cannot silently change a pipeline baseline or a
  canonical plot.
