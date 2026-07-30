# `master_main.py` Pipeline Modularization Audit

Date: 2026-07-29

Mode: audit hotspots and plan a migration. This report describes the current
working tree and proposes boundaries; it does not change runtime code.

## Executive Summary

`master_main.py` is currently both the command-line entry point and the owner of
most pipeline coordination. Its 327-line `main()` function selects a run,
creates its research record, loads and normalizes configuration, resolves
plugins, checks selective-stage readiness, manages cached payloads, executes
five stages, discovers plot artifacts, records state, emits job events, and
builds reporting metadata.

The stage order itself is already modular. `functions/pipeline_stages.py` owns a
coherent dependency, cache, fingerprint, and readiness model. The main
opportunity is to move execution details out of `master_main.py` while keeping
that existing state model.

Plotting has a second, larger concentration problem. A run selects exactly one
plotting module and one function. That function then hard-codes an entire
ordered suite of plot pages. The active entry points range from 341 to 1,294
lines, mix data selection with rendering and file output, mutate global
Matplotlib state, and usually communicate their artifacts only through the
filesystem.

The recommended target has two related parts:

1. A thin CLI calling a typed `PipelineRunner`, with stage handlers that adapt
   the existing importer, transformer, analyzer, plotter, and reporter
   functions to explicit inputs and results.
2. A plotting API in which recipes plan a list of `PlotRequest` objects,
   independently callable renderers turn one request into one `Figure`, and one
   output owner writes PDFs, SVGs, indexes, and artifact metadata.

Historical `master_config.yaml` files should remain valid during migration.
Their current `plotting.file` and `plotting.params.module_type` pair can map to
named legacy-compatible recipes until runs are deliberately moved to a
composable `plotting.plots` list.

## Evidence and Scope

The code mapper and source inspection produced the following snapshot.

| Area                    |        Size |                       Largest block |                           Concentration |
| ----------------------- | ----------: | ----------------------------------: | --------------------------------------: |
| `master_main.py`        |   853 lines |                 `main()`, 327 lines | Top two functions are 48.8% of the file |
| `line_graph.py`         | 1,349 lines |    `plot_line_graph()`, 1,294 lines |                                   96.9% |
| `lum_graph.py`          | 1,213 lines |       `plot_lum_graph()`, 445 lines |                                   44.3% |
| `bar_graph.py`          | 1,151 lines |       `plot_bar_graph()`, 957 lines |                                   89.1% |
| `plotting_functions.py` |   954 lines | `build_legend_handles()`, 159 lines |                                   29.4% |
| `CFU_graph.py`          |   742 lines |       `plot_CFU_graph()`, 699 lines |                                   95.8% |
| `MIC_graph.py`          |   378 lines |       `plot_mic_graph()`, 341 lines |                                   90.2% |

The change-local working set for a pipeline refactor is:

- `master_main.py`
- `functions/pipeline_stages.py`
- `functions/data_import/`
- `functions/df_transform/`
- `functions/data_analysis/`
- `functions/plotting/`
- `functions/reporting/html_report.py`
- `functions/main_hub/controller.py`
- `functions/main_hub/job_worker.py`
- `functions/main_hub/config_builder.py`
- `functions/main_hub/plot_workspace.py`
- The pipeline, plotting, report, configuration, and main-hub tests

The audit parsed all 51 current run configurations successfully. Their
configured functions are summarized below.

| Stage | Configured function | Runs |
|---|---|---:|
| Import | `platereader_snap.extract_2_wavelengths_snap_data` | 33 |
| Import | `platereader_mix.extract_mix_data` | 7 |
| Import | `platereader_snap.extract_wavelength_2_source_snap_data` | 6 |
| Import | `platereader_timeseries.extract_2_wavelengths_timeseries_data` | 5 |
| Transform | `data_transform.df_transform_data` | 44 |
| Transform | `data_transform.df_transform_mix_data` | 7 |
| Analysis | `curve_fit.analyze_curve_fit` | 11 configured scripts |
| Plotting | `bar_graph.plot_bar_graph` | 35 |
| Plotting | `lum_graph.plot_lum_graph` | 8 |
| Plotting | `line_graph.plot_line_graph` | 5 |
| Plotting | `MIC_graph.plot_mic_graph` | 3 |
| Reporting | Implicitly enabled by default | 51 |

`extract_wavelength_2_source_timeseries_data`, `analyze_stats`, and
`plot_CFU_graph` exist but are not selected by a current run.

## Current Pipeline

```mermaid
flowchart LR
    CLI[CLI or folder picker] --> Record[Ensure research record]
    Record --> Config[Load and normalize YAML]
    Config --> Plan[Inspect and validate stages]
    Plan --> Import[Dynamic importer]
    Import --> ImportCache[(Import cache)]
    ImportCache --> Transform[Dynamic transformer]
    Transform --> TransformCache[(Transform cache)]
    TransformCache --> Analysis[Ordered dynamic analyses]
    TransformCache --> Plotting[One dynamic plotting suite]
    Analysis --> AnalysisFiles[(Analysis artifacts)]
    Plotting --> PlotFiles[(PDF/SVG/index artifacts)]
    AnalysisFiles --> Reporting[Artifact-driven reporting]
    PlotFiles --> Reporting
    Reporting --> Hub[(HTML hub and manifest)]
```

### Composition-root behavior

Before any scientific stage runs, importing or executing `master_main.py` can:

- append the repository root to `sys.path`;
- select the `Qt5Agg` Matplotlib backend;
- scan the repository root and print package-shadowing warnings.

`main()` then:

1. Parses `--folder` and `--stages`.
2. Resolves the run through an explicit path or terminal/AppleScript/Qt/Tk
   picker.
3. Ensures the run-local research record exists.
4. Loads `master_config.yaml` twice: once through legacy/canonical alias
   normalization and once as the raw pipeline configuration.
5. Extracts module and function names for import, transform, analysis, and
   plotting.
6. Creates `results/`, interprets reporting settings, inspects stage state, and
   validates the requested plan.
7. Executes the selected stages while loading or saving cached payloads.
8. Emits machine-readable progress events consumed by the main-hub worker.
9. Records successful stage fingerprints and artifact paths.

### Stage contracts as implemented

| Stage | Current inputs | Current call and result | Side effects |
|---|---|---|---|
| Import | Raw workbook path and import parameters | A dynamically selected importer returns either `(DataFrame, wavelengths)` or a mixed source dictionary | Reads workbooks; some two-source importers prompt on stdin |
| Transform | Import payload, results path, transform parameters | Standard transform returns `(grouped, final, norm_strings)`; mixed transform returns `(grouped_bundle, final_bundle, norm_bundle, wavelength_bundle)` | Writes `results/final_data.xlsx` |
| Analysis | Grouped/final payloads, results path, wavelength and normalization payloads, merged transform/analysis parameters | Each configured six-argument analyzer returns an arbitrary object; `run_data_analysis()` stores results by script file name | May write module-specific artifacts; runner writes `results/analysis.xlsx` |
| Plotting | Grouped/final payloads, run path, wavelength and normalization payloads, merged transform/plot parameters | Exactly one dynamically selected six-argument plot function returns `None` | Writes PDF/SVG/index files and changes Matplotlib state |
| Reporting | Run path, reporting settings, runtime manifest | `generate_experiment_hub()` returns the report path | Rediscovers artifacts and writes the offline hub and run manifest |

The transform stage contains a hard-coded dispatch branch for
`df_transform_mix_data`. The import readiness check contains a separate
hard-coded set of import function names that require two raw workbooks.
Plotting receives either DataFrames or dictionaries through the same positional
signature.

### Existing stage model worth preserving

`functions/pipeline_stages.py` already owns:

- the ordered five-stage vocabulary;
- execution dependencies and downstream invalidation;
- persisted Import and Transform caches;
- input fingerprints and completion signatures;
- stage readiness inspection;
- selective execution validation and recommendations.

This file is cohesive despite its size. It should remain the state/dependency
authority and receive typed payload metadata only where needed.

## Complete `master_main.py` Import Map

The table includes runtime import statements. Commented debugging imports near
the top of the file are not executable and are intentionally excluded.

| Import | Current use | Recommended owner |
|---|---|---|
| `argparse` | `--folder` and `--stages` parsing | `functions/pipeline/cli.py` |
| `datetime.datetime` | Event and report timestamps | Event reporter and run-manifest builder |
| `importlib` | Resolve config-selected functions | `functions/pipeline/plugins.py` |
| `json` | Serialize main-hub progress events | `functions/pipeline/events.py` |
| `os` | Paths, directories, environment checks, dialogs | Replace pipeline paths with `Path`; retain OS integration in CLI |
| `pandas` | Analysis result coercion and export | `functions/pipeline/analysis_runner.py` |
| `pathlib.Path` | Plot artifact discovery | Plot output/result contract |
| `re` | Parse dated run folder names | CLI run selector |
| `sys` | Path mutation, TTY/platform checks | CLI/bootstrap only |
| `time` | Stage and total durations | `PipelineRunner` |
| `yaml` | Load the master config | `functions/pipeline/config.py` |
| `matplotlib` | Select `Qt5Agg` during module import | Explicit CLI bootstrap; not library import time |
| `functions.pipeline_stages.PIPELINE_STAGES` | CLI choices and ordering | CLI and runner |
| `functions.pipeline_stages.STAGE_LABELS` | Human-readable plan output | Runner or event reporter |
| `inspect_pipeline_stages` | Compute readiness/staleness | Runner |
| `load_pipeline_state` | Load successful-stage state | Runner |
| `load_stage_cache` | Restore Import/Transform payloads | Stage handlers |
| `normalize_stages` | Resolve requested/enabled stages | Runner |
| `record_stage_success` | Persist completion and artifact state | Runner |
| `save_stage_cache` | Persist Import/Transform payloads | Stage handlers |
| `validate_execution_plan` | Reject missing/stale prerequisites | Runner |
| Local `os`, `sys`, `subprocess` in `select_experiment_folder()` | Duplicate imports for picker implementation | CLI run selector |
| `IPython.get_ipython` | Detect Spyder | CLI run selector |
| `qtpy.QtWidgets` | Qt folder picker | CLI run selector |
| `tkinter` and `tkinter.filedialog` | Final folder-picker fallback | CLI run selector |
| `functions.experiment_records.research_records.ensure_research_record` | Pre-processing safeguard | A run-preparation hook called by the runner |
| `functions.plotting.config_compat.normalize_plotting_config` | Legacy plotting parameter normalization | Plot configuration adapter |
| `functions.reporting.html_report.generate_experiment_hub` | Reporting stage | Reporting stage handler |

Moving these imports is not just cosmetic. It prevents importing configuration
helpers in tests from also selecting a graphical backend, changing `sys.path`,
or printing shadow warnings.

## Complete Dynamic Function Map

All dynamic functions use a `file` plus `module_type` pair from YAML.
`dynamic_import()` imports `functions.<stage>.<file>` and retrieves the named
attribute without checking a protocol or return type.

### Import functions

| Function | Availability | Current return shape observed by the runner |
|---|---|---|
| `platereader_snap.extract_2_wavelengths_snap_data` | Active | `(dataframe, wavelength_list)` |
| `platereader_snap.extract_wavelength_2_source_snap_data` | Active | `(dataframe, wavelength_list)` |
| `platereader_timeseries.extract_2_wavelengths_timeseries_data` | Active | `(dataframe, wavelength_list)` |
| `platereader_timeseries.extract_wavelength_2_source_timeseries_data` | Available, unused by current configs | `(dataframe, wavelength_list)` |
| `platereader_mix.extract_mix_data` | Active | Source-keyed import bundle |

### Transform functions

| Function | Availability | Current return shape |
|---|---|---|
| `data_transform.df_transform_data` | Active | `grouped`, `final`, normalization strings; the runner supplies wavelengths separately |
| `data_transform.df_transform_mix_data` | Active | Source-keyed grouped/final, normalization, and wavelength bundles |

The standard and mixed call signatures differ. The runner knows the selected
function name and branches around that difference.

### Analysis functions

| Function | Availability | Contract |
|---|---|---|
| `curve_fit.analyze_curve_fit` | Active | Six positional pipeline values plus merged parameters; returns a DataFrame |
| `stats.analyze_stats` | Available, unused by current configs | Same six-argument convention; returns a DataFrame |

Analysis is already composable as an ordered list, but output keys use the
script file name. Configuring two functions from one file would overwrite the
first result in memory and reuse the same Excel sheet base name.

### Plotting functions

| Function | Availability | Contract |
|---|---|---|
| `bar_graph.plot_bar_graph` | Active | Six positional values; writes artifacts; returns `None` |
| `line_graph.plot_line_graph` | Active | Six positional values; writes artifacts; returns `None` |
| `lum_graph.plot_lum_graph` | Active | Same apparent signature, but accepts standard DataFrames or mixed dictionaries |
| `MIC_graph.plot_mic_graph` | Active | Six positional values; writes artifacts; returns `None` |
| `CFU_graph.plot_CFU_graph` | Available, unused by current configs | Six positional values; writes artifacts; returns `None` |
| `lum_graph.export_plot_svg` | Called by the main-hub plot workspace, not `master_main.py` | Adds `plot_key`; renders one indexed SVG and returns its path |

### Reporting function

`html_report.generate_experiment_hub` is imported lazily rather than through
`dynamic_import()`. Reporting is deliberately artifact-driven and has the
cleanest current stage boundary.

## Ranked Hotspots

| Rank | Hotspot | Evidence | Recommended seam |
|---:|---|---|---|
| 1 | Plot suite entry points | Four active functions between 341 and 1,294 lines combine selection, calculation, rendering, ordering, and output | Extract plot requests, pure data preparation, independent renderers, and one artifact writer |
| 2 | `master_main.main()` | 327 lines and broad dependencies across CLI, records, YAML, plugins, caching, events, five stages, and artifact discovery | Introduce `PipelineRunner` and stage handlers; leave a thin CLI |
| 3 | `plotting_functions.py` | 954-line shared module combines color conversion, ordering, control selection, labels, palettes, legends, and saving | Split by stable responsibility, not by arbitrary helper size |
| 4 | Heterogeneous payload contract | Identical positional signatures carry DataFrames for standard runs and dictionaries for mixed runs | Add typed `TransformPayload` with named source datasets |
| 5 | Filesystem-only plot results | Most plotters return `None`; `master_main.py` diffs the output tree before and after plotting | Return `PlotRunResult` with explicit artifact metadata |
| 6 | Config/runtime duplication | Main loads YAML twice; main hub independently discovers functions and validates compatibility rules | Share config parsing, plugin references, and validation |
| 7 | Import-time side effects | Backend selection, `sys.path` mutation, and warning output occur when importing `master_main` | Move them to explicit CLI/bootstrap functions |

## Plotting Audit

### Why plot types are not independently callable now

A run can select only one `plotting.file` and one
`plotting.params.module_type`. The selected entry point decides every page that
will be produced. A caller cannot ask for just a grouped line, just one
condition bar, or one fold-change view without invoking or reproducing the
whole suite.

The plot entry points also:

- choose and filter data;
- infer readouts and normalization columns;
- calculate derived temporal normalizations;
- build palettes and legends;
- mutate global `plt.rcParams` and call `plt.close("all")`;
- create and close figures;
- own `PdfPages`;
- choose page order, titles, and filenames;
- save artifacts and print status.

Only `lum_graph.py` has a stable plot registry and generic-looking internal
render helpers. Its `export_plot_svg()` still reruns the full planner and uses a
private target key to suppress unrelated output.

### Plotting module dependencies

| Module | Direct external dependencies | Internal dependencies |
|---|---|---|
| `bar_graph.py` | `os`, pandas, Matplotlib, Seaborn, `PdfPages` | Nine helpers from `plotting_functions.py` |
| `line_graph.py` | `os`, pandas, Matplotlib, Seaborn, `PdfPages` | Eight helpers from `plotting_functions.py` |
| `lum_graph.py` | `json`, `os`, `re`, `shutil`, `tempfile`, `nullcontext`, `Path`, pandas, Matplotlib, Seaborn, `PdfPages` | Seven helpers from `plotting_functions.py` |
| `MIC_graph.py` | `os`, pandas, Matplotlib, Seaborn, `PdfPages` | Eight helpers from `plotting_functions.py` |
| `CFU_graph.py` | `os`, NumPy, pandas, Matplotlib, Seaborn, `PdfPages`, patches | Saving and control-order helpers |
| `plotting_functions.py` | `os`, `re`, `math`, `OrderedDict`, pandas, Matplotlib patches/lines/pyplot | None |
| `config_compat.py` | `deepcopy`, `typing.Any` | None |

`plotting_functions.py` imports `OrderedDict` twice. More importantly, it has
become a shared dependency for unrelated data-selection, presentation, and
file-output concerns. `curve_fit.py` also imports its
`save_figure_pdf_and_svg()`, creating an analysis-to-plotting dependency for a
generic figure-output operation.

### Complete active function inventory

This inventory includes every function defined directly in the active
`functions/plotting/` Python files.

#### Configuration compatibility

- `normalize_plotting_config()` — recursively converts legacy sentinel strings
  and adds plot-family compatibility defaults.

#### Shared plotting functions

- `hex_to_rgb()`, `rgb_to_hex()`, `linear_gradient()` — color math.
- `save_figure_pdf_and_svg()` — saves the active global figure to a PDF and
  per-page SVG.
- `_value_column_name()`, `_row_value()` — resolve canonical versus legacy
  parameter-value columns.
- `sort_controls_first()`, `resolve_control_subsets()`,
  `sort_control_comparison_rows()` — dataframe preparation and ordering.
- `experimental_series_name()`, `_isnum()`, `_optional_text()`,
  `_format_label_barline()`, `_format_label_mic()` — label construction.
- `add_bar_data_labels()` — draw labels on bars.
- `make_color_key()`, `build_color_mapping()`, `normalize_to_color_key()`,
  `resolve_color()` — color-key and palette rules.
- `build_bar_style_dict()`, `bar_palette_from_styles()` — translate style
  mappings for Seaborn.
- `build_legend_handles()` — derive and attach plot-specific legend handles.

Recommended ownership:

- Move dataframe selection and ordering to `plotting/data.py`.
- Move color, label, palette, and legend policy to `plotting/style.py`.
- Move generic figure persistence to a neutral `functions/figures/output.py`
  used by both plotting and analysis.
- Let renderers attach bar labels and legends; do not make one broad replacement
  utility module.

#### Bar graph functions

- `_resolve_host_condition()`
- `_plot_legend()`
- `_apply_x_axis_labels()`
- `_apply_bar_axes()`
- `_plot_fold_reference_page()`
- `plot_bar_graph()`

The suite hard-codes:

1. All-condition raw wavelength-one bars.
2. Control-comparison bars for wavelength one, wavelength two, normalized
   wavelength two, and optional reference fold change.
3. All-condition wavelength-two, normalized, and optional fold-change bars.
4. Per-condition raw reference, raw reporter, and normalized reporter bars,
   combined with negative and positive controls.

Most branches assume a two-wavelength run and use `wavelength_list[1]` and
`norm_string[0]`. A recent early return handles one-wavelength runs, but page
composition is still embedded in the renderer.

#### Line graph functions

- `_wavelength_ylabel()`
- `plot_line_graph()`

The suite hard-codes:

1. All-condition grouped lines for reference and reporter readouts.
2. All-condition normalized and reference-fold reporter lines.
3. All-condition snapshot bars at configured timepoints.
4. Per-condition grouped raw lines.
5. Per-condition raw lines per replicate.
6. Per-condition normalized and reference-fold lines.
7. Per-condition snapshot bars.

Time slicing, grouped versus replicate selection, rendering, legends, and
artifact output are repeated across these page families.

#### Luminescence graph functions

- `_slice_subset_to_range()`
- `_infer_wavelength_list()`
- `_as_list()`
- `_normalize_lum_inputs()`
- `_infer_reference_normalized_readouts()`
- `_infer_snap_wavelength_list()`
- `_resolve_snapshot_times()`
- `_subset_at_time()`
- `_normalization_denominator()`
- `_add_temporal_normalization_variants()`
- `_axis_variants()`
- `_variant_title()`
- `_plot_slug()`
- `_register_plot()`
- `_save_registered_figure()`
- `_write_plot_index()`
- `_add_half_value_line()`
- `_set_ylim_for_scale()`
- `_apply_normalized_ylim()`
- `_apply_line_axes()`
- `_apply_bar_axes()`
- `_display_wavelength_label()`
- `_is_od600_readout()`
- `_resolve_readout_ylabel()`
- `_plot_condition_bar()`
- `_plot_mean_line()`
- `_plot_replicate_line()`
- `plot_lum_graph()`
- `export_plot_svg()`

The suite has four clearly marked planning sections:

1. Overall raw and initial/peak-normalized mean lines.
2. Condition-specific raw mean, raw replicate, normalized mean, and normalized
   replicate lines.
3. Snapshot-side OD/reference bars for mixed-source runs.
4. Raw readout bars at configured first/last timepoints.

This is the best first family for extracting a common planner/renderer
contract because it already separates mean-line, replicate-line, and bar
rendering and already assigns stable plot keys.

#### MIC and CFU graph functions

- `MIC_graph.plot_mic_graph()` — hard-coded all-condition and
  condition-specific MIC-style line pages across parameter labels.
- `CFU_graph._resolve_display_column()` — canonical/legacy display-column
  compatibility.
- `CFU_graph.plot_CFU_graph()` — hard-coded condition-specific reference,
  reporter, normalized, fold-change, and snapshot pages.

MIC has three current consumers; CFU has none. CFU should be characterized
before migration and can then either become a supported recipe or be moved to
the legacy archive.

### Legacy plotting inventory

`functions/plotting/zzlegacy/` is not included in current module discovery or
selected by a current run. It contains:

- `251029_plotting_functions.py`: `hex_to_rgb()`, `rgb_to_hex()`,
  `linear_gradient()`, `gradient_units_from_config()`,
  `experimental_series_name()`, `resolve_color()`, `_isnum()`,
  `_format_label_barline()`, `_format_label_mic()`,
  `build_color_mapping()`, `build_bar_style_dict()`,
  `bar_palette_from_styles()`, and `build_legend_handles()`.
- `bar_graph.py`: `plot_bar_graph()`.

These files should remain archival during the refactor. Copying their behavior
back into the active design would reintroduce duplicate ownership.

## Target Architecture

### Pipeline boundaries

| Boundary | Owns | Inputs | Outputs | Side effects | Depends on |
|---|---|---|---|---|---|
| CLI/bootstrap | Argument parsing, backend bootstrap, run selection | `argv`, terminal/UI environment | `RunRequest` | Optional dialogs and console output | Pipeline contracts only |
| Config loader | One YAML read, alias normalization, structural validation | Run path | `PipelineConfig` | Reads one file | YAML and compatibility rules |
| Plugin resolver | Allowed module/function resolution and signature checks | `PluginRef`, expected protocol | Callable adapter | Imports configured modules | `importlib` |
| Pipeline runner | Stage order, timing, events, state transitions | `RunRequest`, `PipelineConfig` | `PipelineRunResult` | Coordinates handlers and records state | `pipeline_stages`, stage handlers |
| Stage handlers | Translate typed payloads to existing plugin calls | `PipelineContext`, upstream result | `StageResult` | Stage-specific I/O through selected plugin | Domain modules and contracts |
| Analysis runner | Ordered analysis execution and workbook export | `TransformPayload`, analysis specs | Named analysis results and artifacts | Writes analysis workbook | Analyzer plugins, pandas |
| Plot stage | Plan and execute requested plots | `TransformPayload`, plotting config | `PlotRunResult` | Writes declared plot artifacts | Plotting public API |
| Event reporter | Machine-readable and human-readable progress | Pipeline events | Serialized lines | Writes stdout/callback | JSON and clock |

Suggested files:

```text
master_main.py                         # parse request, call runner, map errors to exit
functions/pipeline/
    __init__.py                        # deliberately small public API
    contracts.py                       # RunRequest, RunPaths, TransformPayload,
                                      # StageResult, PipelineRunResult
    cli.py                             # argparse and terminal/GUI folder selection
    config.py                          # one load/normalize/validate path
    plugins.py                         # PluginRef and checked resolution
    events.py                          # progress-event protocol and emitters
    runner.py                          # orchestration and state transitions
    stage_handlers.py                  # Import, Transform, Plotting, Reporting adapters
    analysis_runner.py                 # ordered scripts and Excel export
```

`stage_handlers.py` can contain several handlers because they share one reason
to change: adapting legacy stage functions to the pipeline contract. If a
handler later develops its own substantial policy, it can earn a separate
module then.

### Typed payloads

The critical contract is the Transform output. It should make source
heterogeneity explicit rather than overloading positional parameters:

```python
@dataclass(frozen=True)
class DatasetPair:
    grouped: pd.DataFrame
    final: pd.DataFrame
    readouts: tuple[str, ...]
    normalized_readouts: tuple[str, ...]


@dataclass(frozen=True)
class TransformPayload:
    sources: Mapping[str, DatasetPair]
    primary_source: str

    @property
    def primary(self) -> DatasetPair:
        return self.sources[self.primary_source]
```

A standard run can use `sources={"primary": ...}`. A mixed run can use
`sources={"snap": ..., "time": ...}`. Plot recipes can declare which source
they need, and analysis plugins can receive a compatibility view until their
signatures are migrated.

Each stage should return a result rather than relying on external discovery:

```python
@dataclass(frozen=True)
class StageResult:
    payload: object | None
    artifacts: tuple[Path, ...]
    metadata: Mapping[str, object]
```

### Plotting boundaries

| Boundary | Owns | Inputs | Outputs | Side effects | Depends on |
|---|---|---|---|---|---|
| Plot data preparation | Blank filtering, control subsets, time slices, temporal normalization | `TransformPayload`, selection spec | Immutable/copied plot data | None | pandas and plot contracts |
| Style policy | Colors, labels, legends, axes defaults | Data rows and style config | `PlotStyle` and legend handles/specs | None until applied by renderer | Matplotlib value objects |
| Recipe planner | Which plots exist and their order | Data catalog and recipe config | Ordered `PlotRequest` list | None | Contracts and preparation |
| Renderer registry | Map plot type to a renderer | `PlotRequest` | Matplotlib `Figure` plus metadata | Creates a figure only | Renderer modules |
| Output writer | PDF pages, SVGs, stable keys, index, atomic replacement | Figures and plot metadata | `PlotRunResult` | Filesystem writes | Neutral figure-output service |
| Public plotting API | Independent one-plot and suite calls | Payload/config or one request | Figure or `PlotRunResult` | Delegates explicitly | Planner, registry, writer |

Suggested files:

```text
functions/figures/
    output.py                    # generic Figure -> PDF/SVG persistence
functions/plotting/
    api.py                       # render_plot(), plan_plots(), run_plot_suite()
    contracts.py                 # PlotRequest, PlotMetadata, PlotArtifact,
                                 # PlotRunResult and typed plot specs
    data.py                      # readout discovery, subsets, ordering, normalization
    style.py                     # color, palette, labels, legends and axes policy
    registry.py                  # plot-type and recipe registries
    recipes.py                   # bar, line, lum, MIC and optional CFU planners
    renderers/
        summary.py               # grouped/replicate lines and condition/fold bars
        assays.py                # MIC/CFU-specific renderers
```

The goal is not one module per page. Grouped and replicate lines belong
together because they share time-series rendering policy. Condition and
fold-change bars belong together because they share summary/bar semantics.

### Independently callable plot functions

The public renderer layer should operate on one explicit request and return a
figure without saving it:

```python
def render_grouped_line(
    data: GroupedLineData,
    spec: GroupedLineSpec,
    style: PlotStyle,
) -> Figure: ...


def render_replicate_line(
    data: ReplicateLineData,
    spec: ReplicateLineSpec,
    style: PlotStyle,
) -> Figure: ...


def render_condition_bar(
    data: ConditionBarData,
    spec: ConditionBarSpec,
    style: PlotStyle,
) -> Figure: ...


def render_mic(
    data: MicPlotData,
    spec: MicPlotSpec,
    style: PlotStyle,
) -> Figure: ...
```

That makes a single plot usable in a test, notebook, main-hub preview, or batch
suite. File writing becomes an explicit second operation. Renderers should use
the object-oriented Matplotlib API and should not call `plt.close("all")`,
change global `rcParams`, create `PdfPages`, or choose output names.

### Plot requests and artifacts

Every requested plot needs stable metadata before rendering:

```python
@dataclass(frozen=True)
class PlotRequest:
    key: str
    plot_type: str
    source: str
    readout: str
    scope: str
    title: str
    spec: object
    tags: Mapping[str, str]


@dataclass(frozen=True)
class PlotArtifact:
    key: str
    title: str
    page: int | None
    paths: tuple[Path, ...]
    tags: Mapping[str, str]
```

The reporting hub can consume tags such as condition scope, plot type, data
display, Y scale, and temporal normalization directly. Filename inference can
remain as a backward-compatible fallback.

`PlotRunResult.artifacts` should be passed directly to
`record_stage_success()`. This removes the before/after recursive filesystem
scan in `master_main.py` and gives cleanup/versioning code an authoritative
artifact list.

### Recipe and renderer registries

Two registries separate selection from implementation:

```python
PLOT_RENDERERS = {
    "grouped_line": render_grouped_line,
    "replicate_line": render_replicate_line,
    "condition_bar": render_condition_bar,
    "mic": render_mic,
}

PLOT_RECIPES = {
    "legacy_bar": plan_legacy_bar_suite,
    "legacy_line": plan_legacy_line_suite,
    "luminescence": plan_luminescence_suite,
    "mic": plan_mic_suite,
}
```

Adding a renderer should not require editing the pipeline runner. Adding a
recipe should compose registered renderers and data selectors without copying
rendering code.

### Configuration migration

The current form remains accepted:

```yaml
plotting:
  file: bar_graph
  params:
    module_type: plot_bar_graph
    output_stem: bar_plot
```

A compatibility adapter maps it to a recipe:

```text
bar_graph.plot_bar_graph   -> legacy_bar
line_graph.plot_line_graph -> legacy_line
lum_graph.plot_lum_graph   -> luminescence
MIC_graph.plot_mic_graph   -> mic
CFU_graph.plot_CFU_graph   -> cfu
```

The composable form can then be introduced without breaking the 51 existing
configs:

```yaml
plotting:
  recipe: custom
  output:
    stem: selected_plots
    pdf: true
    svg: false
  plots:
    - type: grouped_line
      source: time
      readouts: [Luminescence]
      scope: all
      temporal_normalization: raw
    - type: replicate_line
      source: time
      readouts: [Luminescence]
      scope: each_condition
      temporal_normalization: peak
    - type: condition_bar
      source: snap
      readouts: [OD600]
      scope: all
      snapshot_time: first
```

The main-hub config builder currently discovers selectable functions from YAML
templates and validates that the named function exists in the corresponding
Python file. It will need to understand recipe and renderer registry keys
before the new form becomes editable there. Until then, it should continue
emitting the legacy-compatible form.

## Dependency Direction

```mermaid
flowchart TD
    CLI[CLI/bootstrap] --> Runner[PipelineRunner]
    Runner --> State[pipeline_stages]
    Runner --> Handlers[Stage handlers]
    Handlers --> Plugins[Checked plugin adapters]
    Handlers --> PlotAPI[Plotting API]
    PlotAPI --> Recipes[Recipe planners]
    Recipes --> Contracts[Plot contracts]
    Recipes --> Data[Pure data preparation]
    PlotAPI --> Renderers[Independent renderers]
    Renderers --> Style[Style policy]
    PlotAPI --> Output[Figure output]
    Plugins --> Domain[Import/transform/analysis/reporting modules]
```

Stable contracts must not import the CLI, main hub, concrete plugins, or
global application state. The main hub should call the same config and plotting
public APIs rather than reimplementing them.

## Migration Sequence

### Phase 0: Characterize current behavior

Before moving code:

1. Select representative run fixtures for:
   - single-wavelength bar;
   - two-wavelength bar with controls and fold-reference data;
   - standard line;
   - standard luminescence;
   - mixed snapshot/time luminescence;
   - MIC;
   - CFU, if it remains supported.
2. Record page order, titles, stable SVG keys, artifact paths, axis scales,
   dataframe selection, and error behavior.
3. Add a subprocess-level `master_main.py --folder ... --stages ...` test using
   small plugin doubles or fixtures.
4. Preserve the main-hub event line contract and stage cache schema.

Checkpoint: the baseline tests fail if a page disappears, changes order, uses
the wrong source/readout, or produces an incompatible artifact name.

### Phase 1: Add pipeline contracts without changing plugins

1. Introduce `RunRequest`, `RunPaths`, `PluginRef`, `DatasetPair`,
   `TransformPayload`, `StageResult`, and `PipelineRunResult`.
2. Adapt current standard and mixed importer/transformer return values into the
   typed payload after the plugin call.
3. Keep the existing cache serialization shape until compatibility tests cover
   a versioned replacement.

Checkpoint: all existing plugins still run through adapters; selective stages
can load existing caches.

### Phase 2: Extract CLI, config, events, and analysis runner

1. Move folder resolution and dialog logic to the CLI boundary.
2. Move backend selection and shadow warnings behind explicit bootstrap calls.
3. Read and normalize YAML once through a shared config loader.
4. Move dynamic resolution to a checked plugin resolver.
5. Extract event serialization and ordered analysis/export behavior.

Checkpoint: importing pipeline/config helpers has no GUI, path, warning, or
backend side effects. Config alias and main-hub command tests remain green.

### Phase 3: Give plotting an explicit result contract

1. Introduce `PlotArtifact` and `PlotRunResult`.
2. Extract generic PDF/SVG saving from `plotting_functions.py` into the neutral
   figure-output service.
3. Wrap existing suite entry points so they return their declared artifacts.
4. Replace `master_main.py` plot-tree diffing with the returned artifacts.
5. Keep current filenames and `plot_index.json` structure.

Checkpoint: stage state, plot cleanup, version snapshots, report discovery, and
on-demand SVG downloads behave identically.

### Phase 4: Extract shared pure plotting policy

1. Move control ordering/subsets and readout/time selection to `data.py`.
2. Move colors, labels, palettes, legends, and axis settings to `style.py`.
3. Remove duplicate and commented legacy implementations only after active
   callers migrate.
4. Keep legacy parameter aliases at the compatibility boundary.

Checkpoint: plotting-order, config-compatibility, label, palette, legend, and
axis tests exercise public seams rather than source layout.

### Phase 5: Extract renderers and planners one family at a time

Recommended order:

1. Luminescence, because it already has render helpers and stable plot keys.
2. Bar, starting with the existing fold-reference helper and a generic
   condition-bar renderer.
3. Line, replacing repeated grouped/replicate/snapshot blocks with requests.
4. MIC.
5. CFU after a keep/archive decision.

For each family:

1. Planner emits requests in the current page order.
2. One renderer produces one figure.
3. Existing suite function becomes a compatibility wrapper.
4. Golden/behavioral tests compare requests and artifacts.
5. Old branches are removed only after all callers move.

Checkpoint: the family can render one selected plot without executing its full
suite, and its legacy recipe still reproduces the old suite.

### Phase 6: Introduce composable plotting configuration

1. Add registry-aware config validation.
2. Teach the main-hub config builder and plot workspace about recipe and plot
   keys.
3. Keep the legacy adapter for historical configs.
4. Migrate templates first; migrate individual run configs only when edited or
   deliberately upgraded.

Checkpoint: old and new config forms generate equivalent requests for a
legacy recipe. The main hub can preview or export any indexed plot through the
generic plotting API.

### Phase 7: Make `master_main.py` a thin entry point

The final file should do only this:

1. Bootstrap the CLI environment.
2. Parse a `RunRequest`.
3. Build shared services.
4. Call `PipelineRunner.run()`.
5. Render a concise success/error result and choose an exit code.

Checkpoint: stage implementation changes no longer require opening or editing
`master_main.py`.

## Test Plan

### Existing coverage to retain

- `test_config_aliases.py`: config normalization.
- `test_pipeline_stages.py`: invalidation, cache prerequisites, and selective
  execution.
- `test_plotting_order.py`: control and condition ordering.
- `test_plotting_config_compat.py`: legacy plot settings and label fallbacks.
- `test_bar_graph_axes.py`: single-wavelength behavior and axis limits.
- `test_lum_graph_plots.py`: axis variants, temporal normalization, mixed
  sources, page indexes, and targeted SVG output.
- `test_curve_fit_plots.py`: analysis diagnostics and generic figure output.
- `test_plot_workspace.py`: plot versions, cleanup, indexes, and SVG download.
- `test_html_report.py`: artifact discovery and plot-index previews.
- `test_main_hub.py`: command construction, module catalog, config validation,
  and workflow integration.

### Missing characterization tests

- One subprocess-level pipeline success path covering all stage events.
- Failure-path tests proving that a failed stage is not recorded as successful.
- Plugin protocol tests for invalid signatures and invalid return shapes.
- A two-wavelength bar golden page plan.
- A standard line golden page plan.
- MIC artifact/page characterization.
- CFU characterization or an explicit archival decision.
- Tests proving renderers do not change global Matplotlib state.
- Tests proving two analysis functions from the same file receive distinct
  result keys and sheet names.
- A direct assertion that returned plot artifacts equal the stage-state
  artifact list.

Prefer behavioral request/artifact assertions over image pixel snapshots for
most tests. Use a small number of SVG/PDF golden checks only for conventions
that metadata cannot capture.

## Do-Not-Split Warnings

- Do not split `functions/pipeline_stages.py` merely because it is 526 lines.
  Its state, fingerprints, dependencies, and readiness rules form one lifecycle
  model.
- Do not create a module for every individual page. Extract renderers around
  stable plot semantics and let recipes express page combinations.
- Do not replace global state with one large `PipelineManager` or
  `PlotManager`. Use small immutable contracts and explicit owners.
- Do not let both a recipe and an output writer mutate the plot registry. One
  component must own page numbering and artifact recording.
- Do not make renderers read `master_config.yaml`, create run directories, or
  discover transform caches.
- Do not change plot titles, output stems, page ordering, stable keys, or report
  classification while first extracting structure.
- Do not migrate archived `zzlegacy` code into the active package without a
  demonstrated behavior missing from active implementations.
- Do not remove the old YAML form until historical runs and the main-hub config
  editor have a supported migration path.

## Completion Criteria

The migration is complete when:

- `master_main.py` is a thin CLI with no stage-specific dispatch branches.
- Importing pipeline libraries has no graphical or console side effects.
- Every stage accepts and returns an explicit contract.
- Standard and mixed data use one typed Transform payload.
- Plotting returns authoritative artifact metadata.
- A grouped line, replicate line, condition bar, MIC plot, or other registered
  type can be rendered independently.
- Legacy recipes reproduce current page order and artifact names.
- A new plot type requires a renderer, registry entry, recipe/config selection,
  and focused tests, but no change to the pipeline runner.
- The main hub uses the same config, registry, artifact, and on-demand render
  interfaces as the CLI pipeline.
- The common working set for a plotting change is the renderer, its recipe,
  contracts/style as applicable, and focused tests—not an entire 1,000-line
  suite plus `master_main.py`.

## Recommended First Implementation Slice

The safest useful slice is:

1. Add typed `TransformPayload`, `PlotArtifact`, and `PlotRunResult` contracts.
2. Wrap current transform and plotting results without changing scientific
   behavior.
3. Extract the neutral figure-output service.
4. Convert the three existing luminescence render helpers to return `Figure`
   objects.
5. Make the luminescence planner produce explicit requests and use the same
   request for full-suite and one-SVG rendering.

That slice removes a real duplication—the special on-demand SVG path—while
establishing contracts that the bar, line, MIC, and pipeline migrations can
reuse.
