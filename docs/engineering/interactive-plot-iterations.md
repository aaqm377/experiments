# Interactive Plot Iterations

## Status and purpose

This document defines the Stage 1–10 contract and service boundary for the
native, interactive Run Hub. It defines how a user may adjust one
generated graph without changing the run's `master_config.yaml`, rerunning
every graph, or losing the provenance of an evidence figure.

The current pipeline remains authoritative for baseline output. It continues to
produce the configured multipage PDFs and stable `plot_index.json` records.
`functions/main_hub/plot_iterations.py` now implements the framework-free
registry, baseline discovery, immutable iteration storage, active-pointer, and
comparison services. `functions/plotting/plot_recipes.py` now captures the
exact rendered data artists, axes, styles, and producer-supplied semantics for
new canonical plots. `functions/main_hub/plot_recipe_adapter.py` now rebuilds
one such recipe with validated visual-only edits in memory. The Marimo Run Hub
now composes these services through its plot-local editor. Successful Plotting
runs register new canonical baselines, and the editor supports explicit stale-
iteration comparison/recreation; richer data-aware editing remains later work.

Stage 8 extends recipe capture to the legacy line, MIC, and CFU producers and
to curve-fit diagnostics. Those recipes declare their producer-owned plot
family, stable full-condition identity, and explicit links from generated
lines, bands, bars, error bars, points, and legends to that identity. A normal
rerun writes this new provenance into its plot index, after which the existing
condition checklist can filter the full visual condition. The stage also records
which stage owns each data-affecting control. The new Run Hub **Recompute data** tab makes
normalization and aggregation changes through `df_transform.params`, and a
curve-fit model change through the matching `data_analysis` script. It shows a
full configuration diff, queues the required downstream stages, and records
the control, responsible stage, and diff in the job attempt. These are never
saved as visual `vN` iterations.

## Principles

1. **Canonical pipeline output is the baseline.** Each indexed graph begins as
   iteration `v0`, derived from the exact `master_config.yaml`, transformed
   data, and plotting attempt that produced its PDF page.
2. **A per-plot edit never changes global configuration.** Saving `v1` or a
   later iteration must not modify `master_config.yaml`, the canonical PDF, or
   any unrelated plot.
3. **Saved iterations are immutable.** A new edit always creates the next
   iteration; it does not overwrite `v1`, `v2`, or the baseline.
4. **Exploration and evidence remain distinct.** Unsaved controls are
   session-local. A saved iteration is a persistent, provenance-bearing SVG.
   An `F0X` entry may cite only a materialized, saved SVG with its plot,
   baseline, and iteration identity recorded.
5. **A global rerun creates a new baseline.** Existing edited iterations are
   retained as historical artifacts and are never silently reapplied to new
   data or configuration.
6. **Do not create bulk SVG output merely to create version labels.** `v0` is
   a logical baseline backed by the indexed PDF page. Its SVG is materialized
   only when the existing on-demand download/export path is used.

## Terms

| Term | Meaning |
| --- | --- |
| **Plot key** | Stable producer-assigned identity, such as `01_intensity_per_condition_linear_y`. It is not a display title. |
| **Output stem** | Producer output group, such as `lum_graphs` or `bar_plot`. A plot key is unique only within its output stem. |
| **Baseline** | One immutable canonical plotting context, identified by the configuration, transformed-data, producer, and plot-index fingerprints. |
| **`v0`** | The canonical graph in a baseline. It is represented by a PDF page and optional on-demand SVG; it is not copied solely for versioning. |
| **Iteration** | A saved per-plot rendering derived from one baseline, numbered `v1`, `v2`, and so on. |
| **Active iteration** | The one version Run Hub displays and offers as the default download for a particular plot. It is a mutable pointer, not a replacement of an artifact. |
| **Stale iteration** | An iteration whose baseline is not the run's current canonical plotting baseline. It remains inspectable but is not silently reused. |

## Run-local layout

Existing canonical artifacts stay where they are:

```text
results/
├── <output_stem>.pdf
├── svg/<output_stem>/plot_index.json
└── svg/<output_stem>/<plot-key>.svg      # optional, on-demand v0 SVG
```

Per-plot editor artifacts are deliberately separate from both canonical SVGs
and the existing full-run rollback folder, `results/.plot_versions/`:

```text
results/
└── plot_iterations/
    ├── index.json
    └── <output-stem>/
        └── <plot-key>/
            └── <baseline-id>/
                ├── <plot-key>_v1.svg
                ├── <plot-key>_v1.json
                ├── <plot-key>_v2.svg
                └── <plot-key>_v2.json
```

`results/plot_iterations/` is visible rather than hidden because these are
intentional, user-authored result artifacts. `.plot_versions/` continues to
mean a complete snapshot used only for transactional Plotting → Reporting
rollback and restoration.

## Index schema

`results/plot_iterations/index.json` is the only mutable registry. It uses
atomic replacement and schema version `1`. Individual iteration SVGs and JSON
sidecars are immutable after creation.

```json
{
  "schema_version": 1,
  "run_id": "260528_nluc_test_r2",
  "current_baseline_id": "b-9f42c03d1a8e-227fd6c091a2",
  "baselines": [
    {
      "id": "b-9f42c03d1a8e-227fd6c091a2",
      "created_at": "2026-08-17T14:30:00-04:00",
      "master_config_sha256": "...",
      "transform_fingerprint": "...",
      "plot_indexes": [
        {
          "output_stem": "lum_graphs",
          "relative_path": "svg/lum_graphs/plot_index.json",
          "sha256": "...",
          "producer": {"stage": "plotting", "module": "lum_graph"}
        }
      ]
    }
  ],
  "plots": [
    {
      "output_stem": "lum_graphs",
      "plot_key": "01_intensity_per_condition_linear_y",
      "active": {
        "baseline_id": "b-9f42c03d1a8e-227fd6c091a2",
        "iteration": "v1"
      },
      "iterations": [
        {
          "baseline_id": "b-9f42c03d1a8e-227fd6c091a2",
          "iteration": "v0",
          "kind": "canonical",
          "title": "Intensity per Condition - Linear Y",
          "pdf_relative_path": "lum_graphs.pdf",
          "page": 1,
          "svg_relative_path": "svg/lum_graphs/01_intensity_per_condition_linear_y.svg",
          "svg_materialized": false
        },
        {
          "baseline_id": "b-9f42c03d1a8e-227fd6c091a2",
          "iteration": "v1",
          "kind": "edited",
          "parent": "v0",
          "artifact_relative_path": "plot_iterations/lum_graphs/01_intensity_per_condition_linear_y/b-9f42c03d1a8e-227fd6c091a2/01_intensity_per_condition_linear_y_v1.svg",
          "sidecar_relative_path": "plot_iterations/lum_graphs/01_intensity_per_condition_linear_y/b-9f42c03d1a8e-227fd6c091a2/01_intensity_per_condition_linear_y_v1.json",
          "created_at": "2026-08-17T14:41:00-04:00"
        }
      ]
    }
  ]
}
```

The baseline identifier is deterministic from the full master-config hash and
the transform-state fingerprint (each shortened for readability), followed by
a combined plot-index hash. The Stage 2 service also records each index's
producer and individual hash. Re-running Reporting alone does not create a new
baseline.

## Iteration sidecar schema

Each edited SVG has a same-name JSON sidecar. It makes the figure useful after
the live Marimo session has ended.

```json
{
  "schema_version": 1,
  "run_id": "260528_nluc_test_r2",
  "output_stem": "lum_graphs",
  "plot_key": "01_intensity_per_condition_linear_y",
  "baseline_id": "b-9f42c03d1a8e-227fd6c091a2",
  "iteration": "v1",
  "parent": "v0",
  "created_at": "2026-08-17T14:41:00-04:00",
  "source": {
    "master_config_sha256": "...",
    "transform_fingerprint": "...",
    "plot_index_sha256": "...",
    "plot_spec_version": 1
  },
  "overrides": {
    "title": "Intensity by Condition",
    "ylim": "auto",
    "legend": {"location": "best"}
  },
  "renderer": {"name": "matplotlib", "version": "..."},
  "artifact_sha256": "..."
}
```

`plot_spec_version` identifies the plot-recipe format used to render the
iteration. A producer must supply a valid interactive plot recipe before it
can create an edited iteration.

## Canonical plot recipes

New indexed canonical plots may include an optional `recipe` object in their
existing `plot_index.json` entry. The enclosing index remains backward
compatible with older runs: consumers that do not understand recipes can keep
using the key, PDF page, and on-demand SVG fields unchanged.

```json
{
  "key": "01_intensity_per_condition_linear_y",
  "page": 1,
  "title": "Intensity per Condition - Linear Y",
  "recipe": {
    "version": 1,
    "plot_key": "01_intensity_per_condition_linear_y",
    "renderer": "matplotlib",
    "axes": {
      "x": {"label": "Conditions", "scale": "linear"},
      "y": {"label": "Intensity", "scale": "linear"}
    },
    "conditions": [
      {"id": "stable unique_label", "label": "Human-readable plotting label"}
    ],
    "series": ["exact rendered artists with explicit condition IDs"],
    "source": {
      "plot_kind": "condition_bar",
      "encoding": {"x": "unique_label", "y": "mean_Intensity"}
    }
  }
}
```

`recipe_from_matplotlib()` is deliberately renderer-focused: it records the
coordinates and styling actually drawn by canonical Matplotlib output, rather
than attempting to reproduce a plotter's scientific calculations in a second
implementation. `lum_graph.py` and `line_graph.py` additionally supply their
grouped/individual row summaries, encodings, and aggregation semantics for
cache-backed condition-Bar plots. The common PDF/index writer records generic
recipes for static producers such as `bar_graph.py`; those retain exact
rendered marks and axes but do not offer a timepoint selector when there is no
time-series source to select from.

Recipes preserve line, point, bar, error-bar segment, and filled-band/polygon
artists. They also preserve category ticks and serializable legend handles, so
a locally edited rendering does not turn a readable condition plot back into
unlabeled numeric positions.

Lum, Line, and static Bar producers attach condition provenance before recipe capture: one
`condition_id` for a whole artist or aligned `condition_ids` for point and
segment artists. The stable identity is `unique_label`, while the checklist
displays the full `unique_label` so every parameter remains distinguishable.
Legend items record the IDs they represent. The adapter consumes this metadata
only; it never guesses a condition from
artist order, color, or legend position.

### Canonical condition coverage

Canonical PDF pages must be **all-condition supersets**. Plotters do not emit
separate control-only, experimental-only, or condition/reporter-only variants
of a page that has the same readout, normalization, aggregation, timepoint,
and axis configuration. The Run Hub Conditions table creates those views as
saved, immutable `v1+` iterations of the all-condition `v0` instead.

Distinct scientific views remain distinct pages: raw versus normalized or
reference-fold values, mean versus replicate observations, readouts, and
configured axis scales are not condition subsets. Lum and Line-graph
condition-Bar pages use the initial measurement as their sole canonical
timepoint; later cached measurements are provenance-bearing iterations of that
page. When a retired
subset page included individual observations, its all-condition replacement
must include them before recipe capture. This ensures every artist needed by
the subset is present, explicitly tagged, and therefore filterable without
changing source data or rerunning Plotting.

Recipes are compact metadata, not a replacement for transformed tables. They
make visual edits and coordinate inspection possible without bulk SVG export;
data-changing transformations still require an explicit later adapter.

## Allowed edits and recomputation boundary

The first editor supports visual, plot-local overrides only:

- title, x/y labels, x-label rotation, scale, limits, ticks, grid, and figure dimensions;
- color palette, line/marker/bar styling, alpha, and visible traces;
- legend visibility, placement, and metadata-based label fields; and
- displayed conditions or time window when the recipe can preserve the exact
  source-row identity.

**Legend identity fields** follows the selected plot's legend builder, not
**Bar x-label fields**. Shared bar/line legends expose `condition_reporter`,
`parameter_1`, `parameter_1_value`, `parameter_1_units`, `parameter_2`,
`parameter_2_value`, `parameter_2_units`, and `control`. These are the canonical
six-part color/legend identity plus the units used by its label formatter;
parameter names, values, and units remain separate selectable components.
Parameter-response (MIC) curves instead expose `condition_reporter`, `selection`,
`parameter_2`, `parameter_2_value`, `parameter_2_units`, `control`, and `reference`.
The producer records its actual field catalog and raw `legend_metadata` in the
recipe; the UI uses that catalog, with producer-specific fallbacks for older
recipes. It does not parse identity components out of rendered strings.

Selected components appear in the producer's order separated by ` | `.
A shared legend handle displays
distinct visible-condition labels separated by ` / `; identical labels collapse
without combining data or changing condition IDs. Unconditioned entries such as
fit keys keep their original labels. An empty selection preserves canonical text.
For older recipes, the editor derives the condition name and parameter
name/value/unit components from their recorded `label_metadata`, and can infer
an unambiguous legend-condition link from the recorded legend's leading
condition name. It never invents control, selection, or reference metadata.
Only recipes lacking both that recorded label data and an unambiguous link
require a Plotting rerun before this control can relabel their legends.

Font-size controls beside their corresponding objects independently set the plot title, X ticks,
Y ticks, X label, Y label, and legend text (including its title). They start from captured recipe
styles, using Matplotlib defaults only for missing legacy styles. Explicit sizes
must be finite numbers from 1 to 200 points. `title_fontsize`, `x_tick_fontsize`, `y_tick_fontsize`,
`x_label_fontsize`, `y_label_fontsize`, `legend_fontsize`, and
`legend_identity_fields` are visual-only overrides preserved in immutable iteration
sidecars, stale-edit recreation, and portable Master Visual Override JSON. They
never modify the run's configuration or measurement data.

**Show data values on bars** adds the recorded bar value directly above (or
below for a negative value) each bar. Its **Data-value font size** lives in the
same font-size dictionary and both settings remain visual-only overrides. Value
labels use a white 50%-alpha background so error bars remain readable behind them.
The earlier `legend_label_fields` override remains renderable/recreatable for
compatibility with saved iterations, but is no longer the dropdown's contract.

For a Lum or Line-graph condition-bar plot, the editor exposes every valid
timepoint already present in the run's Transform cache. Its slider steps through those values and
the numeric field snaps a typed value to the nearest measured timepoint (for
example, `4.1 h` can resolve to `4.095 h`). This is a narrow, provenance-bearing
data-selection exception to the usual visual-only editor boundary: it does not
alter raw data, Transform results, canonical outputs, or global configuration.
Instead, an explicit saved iteration records the resolved `bar_timepoint` and
the current Transform fingerprint in its sidecar. Other data-selection changes
still belong in a configured pipeline rerun.

When conditions are removed from an editable bar plot, the remaining category
bars are repacked into consecutive slots, widened to 80% of each slot, and the
automatic x-range follows those slots. This keeps a sparse selection legible
without changing bar values, condition identities, or grouping.

Bar recipes replay bars before their error bars and individual observations,
preserve Matplotlib error-bar caps, and place grids below bar patches. This
keeps an interactive preview visually consistent with the canonical Seaborn
Bar figure while still allowing condition filtering and snapshot selection.

## Stage 4 recipe adapter

`functions/main_hub/plot_recipe_adapter.py` is the renderer boundary between
a stored recipe and a future Run Hub editor. It has no filesystem writes,
Marimo imports, registry imports, or hidden state. Its public contract is:

- `normalize_plot_recipe_overrides(recipe, overrides)` rejects unknown or
  data-changing fields and returns a JSON-safe version of the user-supplied
  changes only;
- `render_plot_recipe(recipe, overrides)` returns a fresh in-memory
  Matplotlib figure; and
- `render_plot_recipe_svg(recipe, overrides)` returns standalone SVG text,
  the normalized overrides, and renderer provenance ready for an explicit
  `save_plot_iteration(...)` call.

The initial safe override surface is intentionally limited to title and axis
labels, x-label rotation, x/y scale and limits, grid, independent tick/label/legend
font sizes, legend visibility/location/label fields, figure size,
mark-appropriate visibility/color/alpha/line/marker/bar style changes, and
explicitly recorded producer condition IDs. A condition selection is visual only:
it does not alter raw data, analysis, canonical PDFs, or `master_config.yaml`.
It removes each linked line, confidence band, bar, error-bar segment,
individual point, and legend entry from the rebuilt figure.

**Use Gradient** exposes **Gradient by** (Parameter 1 or Parameter 2), Blue,
Green, Red and Custom palettes, and editable light/low and dark/high six-digit
HEX endpoints. Colors interpolate by numeric parameter value across all recorded
conditions, including hidden ones within the active role group; equal values share a color and a
single distinct value uses the light endpoint. Missing or nonnumeric values use
the standard categorical color. With experimental conditions visible, controls
share a separate gradient whose endpoints are the former negative/positive
control colors; when no experimental conditions are displayed, controls use
the selected palette's endpoints. The choice of control gradient versus selected
palette follows the displayed conditions, while interpolation within each group
continues to include hidden conditions so filtering does not change its scale.
Switching palettes or toggling off/on retains endpoint edits during the session;
saved edits and copied overrides retain the selected parameter and endpoints.
Old gradient payloads without a parameter preserve their producer-order behavior,
also available as **Original condition order**. Off uses the standard Matplotlib
categorical color cycle across all linked conditions. The condition editor starts
with those exact cycle HEX values for both lines and bars.

**Apply gradient** removes existing individual main-color overrides and
condition-owned advanced line/bar color overrides for displayed conditions with
known roles and populates their individual color fields with the resolved
gradient HEX values. These displayed automatic colors do not become individual
overrides; later individual edits still take precedence. It leaves hidden conditions, line/marker styles, uncertainty
colors and bar replicate points untouched. A control-only selection switches
legacy control coloring to automatic so the chosen palette is visible. The
proposal is validated and committed to normal editor controls as one Undo/Redo
action. Later individual condition color edits take precedence again. Settings
continue to update the live preview as they are changed; Apply resolves prior
color overrides rather than creating a persistent mask.

The control gradient endpoints are editable and initially seeded from the
captured negative/positive colors. Existing saved gradient payloads retain their
original fixed control colors; **Control colors** can switch them to the automatic
gradient. With gradients off controls participate in the standard cycle. Roles
come from explicit control metadata, never names or colors; unknown roles do not
receive gradients. Individual condition HEX edits take precedence. Marker/line-style-only
changes do not freeze a baseline color over the gradient. Bar-only condition rows
expose HEX editing; grouped legend entries split into condition swatches when
colors differ, and bar swatches follow bar faces rather than replicate points.

On bar plots, palette/control/condition colors apply to bars and linked lines/legend handles, **not replicate-point faces**. Per-point face-color arrays survive rendering and condition filtering. On non-bar plots, linked points/line markers can follow condition colors. Bands, spans, and unlinked or ambiguously shared artists are not recolored. **Black data-point borders** toggles a black edge independently of face colors; it covers scatter points and line markers without erasing error-bar caps. The controls remain available even when condition filtering is unavailable. `gradient`, `condition_colors`, and `point_borders` round-trip through immutable saves, reload/recreation, and Master Visual Override JSON without changing data or canonical artifacts. New editor payloads omit `flat`; explicit historical flat payloads remain supported for replay, and immutable saved SVGs/sidecars are never rewritten.

Normalization, aggregation, controls, fitting, data filtering, and other
scientific transformations are rejected rather than being misrepresented as a
visual `vN` edit. The adapter preserves recipe defaults when a field is not
supplied, so an iteration sidecar records only the visual decision a user made.

The following are not cosmetic overrides and require an explicit recipe-aware
recomputation workflow in a later stage: normalization basis, aggregation or
error model, controls/reference selection, fitted model, raw-data inclusion,
or transformation parameters. The UI must label those changes as data-changing
and must not save them as a simple visual `vN` iteration.

The editor preserves canonical limits by default. With a non-default condition
selection, **Auto-fit remaining conditions** opts into the remaining artists'
extent. The selected IDs and this choice are recorded in the immutable
sidecar's `overrides`. Recipes without explicit condition provenance retain all
other editor controls but require a normal Plotting rerun before filtering.

## Lifecycle rules

1. `master_main.py` registers every valid `plot_index.json` entry as `v0`
   immediately after a successful Plotting stage. No SVG is created solely by
   this registration. Legacy or malformed indexed output logs that registration
   is unavailable but does not turn an otherwise successful pipeline run into a
   failure.
2. Existing one-graph SVG download still materializes the canonical indexed
   SVG. The registry updates `svg_materialized` and does not create a new
   iteration.
3. Opening a plot editor starts from the current canonical baseline. Unsaved
   controls are session-local and leave no files behind.
4. **Save iteration** validates the allowed overrides, renders one SVG, writes
   its sidecar and hash, atomically updates `index.json`, and makes that
   iteration active by default.
5. Selecting an older iteration as active changes only the pointer in
   `index.json`; no SVG is copied, renamed, or deleted.
6. A new baseline resets each affected plot's active selection to its new
   canonical `v0`. Older edited iterations remain historical and are marked
   stale relative to the new baseline.
7. A stale iteration may be viewed, compared, downloaded, or cited as old
   evidence. Reusing its overrides on a new baseline must be an explicit new
   save, never an automatic carry-forward.
8. Stage 2 does not delete iterations. A future retention policy, if needed,
   must be explicit and recoverable.

## Stage 7 global-rerun behavior

Plotting is the global boundary: after its output and stage state have been
successfully written, `master_main.py` calls
`register_plot_iteration_baseline(...)`. The baseline ID includes the full
`master_config.yaml` hash, transformed-data fingerprint, and plot-index
fingerprints. If any of those inputs changed, the registry appends a new
baseline, assigns its canonical figures `v0`, resets their active pointers to
that `v0`, and labels every older edited `v1+` as stale. It never deletes,
rewrites, or promotes an old artifact.

The **Edit a plot** tab lists verified stale edits for the selected current
recipe. Selecting one renders its old immutable SVG beside a live preview made
from the new canonical recipe and its saved visual overrides. That selection
does not write anything. A scientist must still review the preview and confirm
**Save plot iteration**; only then is a fresh `vN` saved under the current
baseline. If a prior condition filter refers to conditions absent from the new
recipe, the Hub leaves the old edit viewable but blocks automatic replay and
requires manual reconciliation. Curated `F0X` snapshots remain independent of
the active pointer and therefore keep citing their exact historical figure.

## Evidence rule

When an iteration is curated as `F0X`, the evidence manifest must record:

- run ID, output stem, plot key, baseline ID, and `vN` iteration;
- immutable SVG snapshot path and SHA-256;
- sidecar SHA-256; and
- canonical source-data/configuration fingerprints from the sidecar.

This preserves the existing immutable evidence-copy model. Switching the
active iteration later cannot alter a previously curated `F0X` figure.

Stage 6 implements this contract through
`functions.experiment_records.manual_evidence`. The Experiment record source
picker offers only verified saved `v1+` artifacts: it reads each sidecar,
requires its SVG and three source fingerprints to be present, and rejects an
artifact or sidecar whose hash no longer matches. Curation copies the SVG to
`evidence/F0X.svg`, persists the complete source mapping in the manifest, and
adds a compact human-readable iteration/provenance block beneath the embedded
figure. The source SVG and sidecar are checked again immediately before the
atomic write, so a conclusion's `F0X` citation cannot silently drift to a
different iteration.

## Legacy and compatibility behavior

Existing runs are read without renaming artifacts. When no iteration registry
exists, Stage 2 derives an in-memory `v0` inventory from visible
`plot_index.json` files and existing SVGs. It writes `index.json` only when a
user saves an iteration, changes an active selection, or an implementation
explicitly registers a new plotting baseline.

Unindexed legacy PDFs remain browsable through the existing report but cannot
be edited or assigned an iteration until a producer-specific adapter can give
them a stable plot identity. Existing `evidence/FNN.svg` snapshots remain
unchanged.

## Implementation boundaries

| Boundary | Owns | Inputs | Outputs / side effects | Must not depend on |
| --- | --- | --- | --- | --- |
| `functions/main_hub/plot_iterations.py` | Typed records, validation, baseline/staleness and next-version rules, registry/sidecar parsing, atomic writes, and hashes | Run path, indexes, rendered SVG bytes, and explicit metadata | `results/plot_iterations/` files and immutable catalog values | Marimo widgets or plotting-module imports |
| `functions/plotting/plot_recipes.py` | Capture a portable recipe from canonical Matplotlib artists | Fully rendered figure and optional producer context | JSON-safe axes, series, style, and source metadata | Marimo widgets, registry mutation, or raw-data writes |
| `functions/main_hub/plot_recipe_adapter.py` | Reconstruct one recipe with safe visual overrides | Recipe and explicit overrides | In-memory figure or SVG text plus renderer metadata | Registry mutation, UI state, or file writes |
| `functions/main_hub/plot_gradients.py` | Palette validation, interpolation, and provenance-linked color precedence | Recipe, gradient, individual colors | Recolored recipe copy; no I/O | Marimo, notebook state, or iteration registry |
| Run Hub editor | Controls, preview, selection, save confirmation | Explicit plot/iteration view model | Calls services; renders feedback | Direct file mutation or hidden widget reads |
| Evidence curator | Immutable `F0X` snapshot and manifest linkage | Chosen materialized iteration | Canonical evidence update | Plot rendering |

The dependency direction is:

```text
Marimo Run Hub → iteration service → domain rules
                         ↓
                 repository and plot adapters
```

## Stage 2 acceptance checks

- A registry derived from an existing `plot_index.json` exposes every indexed
  graph as `v0` without generating SVGs.
- An edited `v1` has a unique path, valid sidecar, hashes, and parent `v0`.
- Saving `v2` never mutates `v1`; concurrent or repeated saves cannot reuse an
  existing iteration number.
- Activating an older iteration does not modify artifacts or `master_config.yaml`.
- Registering a changed plotting baseline retains old iterations, resets active
  plots to new `v0`, and reports staleness accurately.
- A malformed or out-of-run path is rejected before any write.
- Existing global `.plot_versions/` restore behavior and canonical on-demand
  SVG downloads remain unchanged.

## Stage 2 public service

The implemented service keeps all mutable filesystem behavior behind a narrow,
Marimo-free API:

- `inspect_plot_iterations(run)` derives a read-only `v0` inventory without
  writing a registry or generating SVGs.
- `register_plot_iteration_baseline(run)` explicitly persists the current
  baseline and resets affected plots to canonical `v0`.
- `mark_canonical_svg_materialized(run, output_stem, plot_key)` records an
  already-created on-demand SVG; it never renders the graph itself.
- `save_plot_iteration(...)` accepts one validated rendered SVG plus explicit
  overrides and renderer metadata, allocates the next `vN` under a local file
  lock, records the selected current-baseline parent (or an explicit valid
  parent), writes immutable SVG and sidecar files, and activates the new
  version.
- `activate_plot_iteration(...)` only changes the active pointer, while
  `compare_plot_iterations(...)` resolves active and selected records for a
  later side-by-side view.

The Stage 2 tests cover legacy `v0` discovery, materialization bookkeeping,
immutable incrementing saves, active-pointer restoration, stale-baseline reset,
and invalid input rejection. The service does not yet provide a plot renderer,
interactive control, F0X curation link, or Run Hub panel.

## Stage 4 acceptance checks

- A captured canonical recipe rebuilds its lines, points, bars, error bars,
  filled bands, axes, category labels, and legend in a new figure.
- A valid visual override changes only the requested property and produces
  valid standalone SVG text plus renderer provenance.
- Unsupported or data-changing parameters, invalid scale/limit combinations,
  unknown series IDs, and mark-inapplicable styles fail before rendering.
- The adapter itself creates no run artifacts; Stage 2 remains the only owner
  of immutable `vN` files and active pointers.

## Stage 5 Run Hub editor

Run Hub now includes an **Edit a plot** tab alongside the existing report,
record, global rerun, and rollback tabs. The tab is intentionally additive:
the canonical report remains the normal browsing surface, while the editor
offers one recipe-backed plot at a time.

functions/main_hub/plot_editor.py owns the repository-facing workflow:

1. discovers only current, valid recipe entries from visible
   results/svg/**/plot_index.json files;
2. exposes editor defaults reflecting the selected canonical figure;
3. turns the typed editor fields and optional series-style JSON into only
   visual decisions that differ from v0;
4. renders a live in-memory SVG preview through the Stage 4 adapter; and
5. rechecks the selected plot-index hash before an explicit save calls the
   Stage 2 immutable-iteration service.

The Marimo shell owns widgets, selection, confirmation, and feedback only;
functions/main_hub/views/plot_editor.py is stateless presentation. The save
button remains disabled until the preview has a visual change and the user
confirms it. A save creates v1 or the next immutable version, never alters
the canonical PDF/configuration, and refuses a preview if its canonical recipe
changed after it was built.

Older indexed PDF runs without a recipe remain fully browsable and eligible
for the existing on-demand SVG download. They become editable after a normal
Plotting run has generated a new recipe-bearing index; Stage 5 does not rerun
or bulk-export legacy figures merely to enable the editor.

Stage 7 extends this editor with a **Compare or recreate a stale saved edit**
selector. It exposes only hash-verified stale SVG/sidecar pairs for the chosen
plot. The old artifact is shown beside the current-baseline preview; selecting
it loads compatible saved visual overrides but never writes or activates an
iteration. A confirmed save produces a distinct new current-baseline `vN`.

Version dropdowns show the version number and that version's saved plot title,
such as `v2 · Signal over time`. Historical options include their baseline's
sequence number so repeated version numbers remain distinguishable.

### Stage 5 acceptance checks

- The tab lists only valid, recipe-backed canonical plots for the selected run.
- Changing an allowed control refreshes an in-memory preview without touching
  a run artifact.
- Saving requires explicit confirmation and writes exactly one vN SVG and
  sidecar through the Stage 2 service.
- A stale preview is rejected if the recipe-bearing index changes before save.
- The existing Run Hub report, SVG-download action, global rerun controls, and
  complete-run rollback behavior remain unchanged.

## Stage 10 validation and rollout

### Paired sliders and exact numbers

The existing quantitative-widget boundary also provides paired slider/number
controls for **Line width (pt; blank = original)** under Appearance → Plot
defaults, light-schedule **Opacity**, and **X-label rotation (degrees)** under
Axes. Slider ranges/steps are 0.1–30 pt / 0.1 pt, 0–1 / 0.01, and −360–360° / 1°.
These are convenient adjustment steps; typed values retain full precision even
between steps. The slider thumb's display position never changes a typed value.

A drag changes only the local numeric display until release, then commits one
value. Arrow/Home/End keys update the pair locally and commit on key release.
Numbers commit on change/blur, suppressing duplicate commits. The line-width
**Original** button clears the value, as does a blank number, retaining all
captured per-series widths. The initial thumb position for a blank width is a
starting point for adjustment, not an applied width. Other blank numbers remain
incomplete and use the established preview warning/save gate. Out-of-range
entries remain visible for correction and are validated by the adapter; they are
never silently clamped to a slider endpoint.

`RangeInput(kind="number")` uses the same local `.mjs` renderer as range inputs.
The notebook reads and decodes the widget trait into the existing numeric
`line_width`, `light_schedule_alpha`, and `x_tick_rotation` fields. Navigation does
not recreate these controls; Undo/Redo, saved versions and JSON Apply restore
both halves together without changing the saved schema or scientific data.

### Structured axis limits and light intervals

The Axes section replaces range text syntax with an independent **Auto / Manual**
selector and numeric minimum/maximum fields for each axis. Manual values are
authoritative, including values equal to the canonical baseline; Auto explicitly
requests rescaling. Full-precision numbers are preserved. The last manual pair
is retained locally while switching Auto/Manual; an initially automatic axis
uses its captured canonical range as the manual seed.

The Light schedule section puts the unit before all time inputs and uses a
stable **Explicit intervals / Duty cycle** selector. Explicit intervals expose
numbered Start/End rows, **Add interval**, and per-row **Remove**. New rows begin
at the preceding row's end and span one selected time unit. Removing a row
preserves other values and renumbers the remaining rows. An empty list is an
explicit schedule with no light periods. **Advanced: interval JSON** is a second
view of the same underlying value, with no Apply/masking layer. Invalid raw JSON
is retained, opens the advanced editor, and disables Add until corrected.

Each range widget commits its complete string on change/blur, with duplicate
commit suppression. Blank numeric endpoints serialize as `null` and reach the
normal warning/last-valid-preview/save gate instead of becoming zero or Auto.
Existing adapter rules still reject invalid, nonfinite, unordered or
scale-incompatible active ranges. Disabled schedules keep their draft values.
Changing the unit or schedule type updates presentation without recreating the
interval widget or converting the numbers; units are converted only for drawing.

`views/plot_range_controls.py` owns the AnyWidget contract, and its local
`plot_range_controls.mjs` owns native input/row rendering. The notebook explicitly
reads each widget's `value` trait into the established `xlim`, `ylim`, and
`light_schedule_intervals` string fields. Existing immutable revisions, portable
JSON Apply and bounded delta history require no schema migration. Widgets are
recreated from restored fields on Undo/Redo or loading a saved edit; adding or
removing an interval restores the corresponding full row list.

### Session Undo/Redo and condition presets

The **Editor section** selector displays one task group at a time: Conditions,
Appearance, Axes, Title & legend, Light schedule, Figure, or Transfer & advanced.
The preview, Undo/Redo toolbar and explicit save controls remain outside section
navigation. Individual fonts sit with their axes/title/legend/data labels.
Bar timepoint, bar-label fields and bar-value labels are shown only for bar plots.

The compact Conditions list retains visibility checkboxes and thin gray
separators, adds appearance swatches, and opens the corresponding Appearance
inspector through **Edit appearance**. The inspector keeps the full condition
identity visible and wraps long text. It exposes separate main color picker/HEX,
illustrated line-style and marker-symbol choices, and an independent StdE
color picker/HEX. Plot-wide appearance controls are grouped in a collapsed
**Plot defaults** accordion above the inspector. Bars disable line/marker fields; shared artists remain under
advanced series JSON. Invalid HEX is retained for correction and uses the
existing last-valid-preview/save-blocking gate. Color gestures commit on
change/blur; duplicate commits do not create duplicate changes.

`views/plot_style_controls.py` owns the input widgets and lossless translation to
the existing condition-style strings used by history, saved iterations and JSON
Apply. The notebook reads live child values explicitly because AnyWidget's
initial composite wire values are model references. Inspector selection has a
separate state-reader cell from its callbacks, so navigation updates immediately
without resetting appearance widgets or recording visual history. Condition IDs
and plot/index context bound the inspector selection; changing plot context
selects the first available condition rather than reusing an unrelated ID.

The **Line width (pt; blank = original)** input lives in Appearance beside
palette, marker and standard-error visibility controls.
Enter 0.1–30 points to set connecting data-line widths, including their legend
swatches; bars, error caps/segments and grid lines are unaffected. Blank keeps
existing per-series widths. Plots without connecting data lines disable the
control. Width changes participate in Undo/Redo, saved edits and JSON Apply.

**Show markers**, immediately above **Black data-point borders**, is a master
visibility gate for line markers and replicate/scatter points. Off preserves
connecting lines and error-bar caps; On restores each condition's chosen marker
(it does not replace a deliberately selected `none` with a new symbol).

**Show standard error**, in Appearance, controls existing captured
uncertainty bands, bars and caps without changing their calculations. Each
independently owned condition exposes **StdE color**, separate from its
main series color and gradients. The HEX remains editable while errors are
hidden. Invalid input gives the normal recoverable preview warning.

Applying visual options places independently owned line colors, markers, and
line styles into the individual condition controls, including lines whose owner
is stored as a one-item list. Other series properties remain in advanced JSON;
series color takes precedence over a condition color, matching the renderer.
Captured errorbar roles and explicit condition ownership distinguish uncertainty
from data points. Legacy condition-linked bands/segments and their matching caps
are supported; unowned/unaligned geometry is not assigned a guessed condition.
Grouped uncertainty artists are split only along recorded condition alignment
for display, leaving source coordinates and canonical recipes untouched.

Normalized time-series recipes with a captured 0.5 reference line expose
**Show 0.5 reference line** under Appearance. The line uses axis-relative
horizontal coordinates so it spans the plot after x-limit changes. Its visibility
is saved with plot edits and supported for existing recipes.

`plot_artist_controls.py` owns pure artist classification/display preparation;
the adapter owns validation/rendering, the editor owns field/reload conversion,
and the notebook/view own controls/history. `markers_visible`,
`standard_error_visible` and `standard_error_colors` persist through saved edits
and portable JSON; error colors transfer by exact condition ID, with unmatched
or non-editable target uncertainty reported instead of misapplied.

Legend identity fields compose selected parameter components as
`440nm blue light (100%)`. Parameter values and units concatenate; standalone
names or values have no parentheses. Other identities remain pipe-separated.

**Undo** and **Redo** sit left of the Conditions editor width slider. They
restore the editable plot parameters and condition selections/styles, including
light schedule text, typography, colors, and cached Bar timepoint choices.
History is session-local and resets when the run, plot, canonical index, or
loaded saved-edit context changes. A new edit after Undo clears the Redo branch.
The width slider is workspace layout, not a plot parameter, and is not undone.
Undo/Redo never changes an already saved iteration or writes scientific files.

`plot_edit_history.py` keeps one current value set and up to 100 reversible
change transactions. Each entry stores only changed leaf paths with before/after
values and presence flags, not a complete parameter snapshot. Changed selection
lists and raw JSON/style text are atomic values; nested palette/condition maps
use leaf changes. Initial widget seeds and the latest restore seed are constant
session overhead, not per-edit snapshots. An explicit restoration acknowledgment
prevents intermediate widget rebuilds from being recorded as edits or clearing
Redo. Cleared numeric values remain cleared during restoration.

Choose a **Preset metadata field**, then one or more **Condition presets** values
for that field. Switching fields preserves earlier selections. A summary lists
all selected field/value groups and the total condition count before Apply.
Numeric values sort numerically. The builder uses recorded metadata-value sets
(for example `parameter_2_value = 100`). Click **Apply presets**. The selected
sets are combined by union and always include every positive and negative
control. Available fields come from captured condition/legend metadata, not
guesses from names, colors, or artist order. Numeric values such as `100` and
`100.0` share a preset. The result is a one-time selection: individual conditions,
including controls, can then be added, removed, or restyled independently.
Preset application and later checkbox/style edits are themselves undoable.
Selection-widget rebuilds do not reset the independently owned style fields.
Numeric X/Y limits take precedence over condition auto-fit, even when they
exactly match the canonical limits. Use `auto` for each axis that should rescale.
Reloading an auto-fit saved edit with omitted axis limits selects **Auto**, while
explicit saved numeric bounds are retained. Existing immutable edits are not
rewritten by this display/override correction.
Selected preset labels wrap within the editor pane rather than forcing a wide
single-line bar. `views/plot_editor.css`, loaded by the notebook's `css_file`,
scopes these rules to the preset multiselect's shadow root; other dropdowns
retain their normal styling.
The **Master Visual Override** JSON editor also soft-wraps within the pane.
Light-schedule values stay in their declared hours/minutes throughout validation,
saved-edit reload, JSON copying, and Apply. Schedule validation is idempotent;
only patch drawing converts times to the plot's hour-based axis. This includes
explicit intervals and duty-cycle start/end/light/dark durations. Recopy from
the source edit after updating if an older copied payload mixed converted values
with a minutes label; ambiguous already-corrupted payloads are not guessed or
automatically rewritten.
Wrapping is display-only: copied and submitted JSON retains its original
contents, including a single logical line when pasted as one line.
Paste JSON and click **Apply visual options** to populate editor controls.
Pasting alone has no effect on preview or saving. Apply validates compatibility
and rendering before changing any controls, leaves unspecified fields unchanged,
and is one Undo/Redo operation. Subsequent edits always drive the graph normally;
the remaining JSON is just a reusable paste buffer, not a precedence layer.
Invalid/incompatible Apply gives a warning and leaves controls untouched.
Cross-experiment transfer accepts the same producer and artist kinds even when
the number/order of conditions, lines and bands differs. Newly copied JSON
includes `source_layout` ownership metadata (no measurements or file paths).
General settings transfer normally. Series styles map by **exact condition ID
and artist kind**, never local `line-N` numbers. Missing, unowned or ambiguous
styles/conditions are skipped with an Apply warning; unmatched target styles
are left alone. Condition selection intersects source IDs with the target in
target order; if a nonempty source selection has no matches, target selection
and auto-fit settings are kept rather than blanking the graph.
Legacy version-1 JSON without ownership can transfer general settings and
explicit condition-ID settings, but numbered series styles are skipped with a
request to copy fresh JSON. Different producers or artist kinds remain blocked.
`visual_override_transfer.py` owns matching without UI/state/I/O; `plot_editor.py`
owns export, validation and field conversion; the notebook commits the single
undoable application and displays any skipped-item warnings.
The Apply button is created independently of field/history updates so a
paste cannot replace its UI identity and discard an immediate click. The action
consumes each click counter once before restoring controls, preventing reactive
state updates from applying it repeatedly. It reads current fields after the
click; a pending restoration gives an
explicit retry warning instead of silently ignoring it.
Palette endpoints, condition styles/selections, legend identities, font sizes,
dimensions, and schedules are translated to their existing controls. Advanced
series properties remain visible in the series JSON field. Legacy single light
intervals are translated to explicit schedules; Bar times snap to measured data.
**Review visual overrides** uses the same soft-wrapping for its read-only JSON.
Both actual pane wrappers have `min-width: 0`, so expanding the review cannot
force the preview wider and proportionally enlarge the graph. This changes
screen layout only, not figure dimensions or exported artifacts.

Responsibilities: `condition_presets.py` owns matching and control inclusion;
`plot_edit_history.py` owns reversible changes; the notebook owns state and
widget replay; `views/plot_editor.py` owns toolbar/preset presentation and
restorable numeric controls. The pure services have no UI or filesystem effects.

### Recoverable manual-input validation

`plot_edit_changes.py` assigns each editable field to its UI section, compares
current fields with the values initially opened, and returns immutable scoped
reset proposals. JSON whitespace and list/tuple representation do not create
false change indicators. A single starting snapshot is captured per run/plot/
baseline/loaded-iteration context; it does not move when Undo/Redo or reset runs.
This snapshot is separate from the bounded delta history, not repeated per edit.

The UI lists edited sections, offers active-section and inspected-condition
appearance resets, and shows a compact escaped starting/current summary before
saving. Palette endpoint memory belongs to Appearance; automatic axis fitting
belongs to Axes. Condition reset changes only that identity's main style and
StdE color. Reset callbacks record one history action and use the existing
pending-restoration acknowledgment. They preserve unrelated invalid drafts and
do not require a valid preview first; normal preview/save validation still applies.

Appearance's **Batch appearance** panel selects styling targets independently
of visibility. Main color, line style, marker and StdE color each have an explicit
change checkbox, draft input, current/mixed summary and supported-target count.
Unchecked properties are preserved. Only condition-owned data lines accept line
or marker edits; shared artists remain on the advanced path. Controls require
explicit selection and global marker visibility still applies.

`condition_batch.py` creates an immutable proposal and skip warnings. The notebook
consumes each Apply event once, validates the full proposal with the normal
preview path, and restores ordinary controls as a single history action. Invalid
proposals change nothing; no-op applications add no history. These ordinary
fields participate in saving, reloading and portable override JSON.

Invalid or unfinished manual values produce a warning inside the Plot Editor,
not a fatal panel replacement. This covers light interval/duty-cycle input,
limits, colors, typography, dimensions, advanced series JSON,
typed Bar timepoints, and text that Matplotlib cannot render. Master Visual
Override JSON is validated separately on Apply and never masks local controls.
Controls remain available so the input can be corrected without reloading.
The last valid preview is retained only for the same run, plot, and canonical
index hash. The warning explicitly identifies it as the last valid version;
confirmation and Save are disabled, and the save handler also rejects a
forced click until validation succeeds. No invalid input writes an iteration.

The service converts expected input/conversion and renderer errors into
`PlotEditorError`; unrelated programming/I/O errors are not silently swallowed.
The adapter rejects non-finite numbers and duty cycles that cannot advance
time or would create more than 10000 intervals. The notebook owns cache/state
and save gates; the view distinguishes recoverable input warnings from fatal
recipe-loading errors. Correcting the value resumes the normal preview path.

Stage 10 verifies the complete workflow without changing experiment artifacts.
The focused validation suite covers:

| Concern | Coverage |
| --- | --- |
| Plot fidelity | `test_plot_recipe_adapter.py`, `test_lum_graph_plots.py`, `test_line_graph_plots.py`, and `test_bar_graph_axes.py` rebuild supported marks, preserve Bar layering/caps, and verify canonical producer recipes. |
| Iteration persistence and stale baselines | `test_plot_iterations.py` and `test_plot_editor.py` verify immutable `vN` files, active-pointer changes, stale marking, and explicit recreation. |
| Curated F0X evidence | `test_experiment_record_editor.py` verifies an iteration SVG and its exact sidecar provenance become an immutable `FNN` snapshot and conclusion link. |
| Historical compatibility | `test_plot_workspace.py` verifies indexed and unindexed legacy SVGs remain browsable and downloadable; legacy PDFs remain read-only until a normal Plotting rerun creates a recipe. |
| On-demand export | `test_plot_workspace.py` and `test_bar_graph_axes.py` verify exporting one indexed graph suppresses PDF output and does not bulk-export its plot set. |

### Operational workflow

Use **Edit a plot** when the required change is local to one graph: labels,
scales, limits, legend, visual styling, condition inclusion, or a recorded
cache-backed Bar timepoint. Review the live preview, then save the result as a
new immutable `vN`; curate that exact saved SVG as `FNN` only after review.

Use **Recompute data** or **Rerun graphs** when a requested change changes the
scientific result or applies broadly: normalization, aggregation, fit model,
control/reference choice, transformed data, or the shared plotting
configuration. A successful Plotting rerun creates new canonical `v0`
baselines. Earlier iterations and evidence stay immutable and are clearly
stale when their baseline no longer matches.

For historical runs, download existing indexed or legacy SVGs normally. If a
plot has no recipe, it is not editable yet; rerun Plotting only when it is
appropriate to establish a new recipe-backed canonical baseline. No rollout
step bulk-exports SVGs merely to make old plots editable.
