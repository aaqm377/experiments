# Architecture

The repository is organized around a small set of stable responsibilities.

## Code Entry Points

- `master_main.py` executes the processing pipeline for a prepared experiment
  folder and registers a per-plot canonical baseline only after Plotting
  succeeds; unavailable legacy plot indexes do not fail the pipeline.
- `main_hub.py` provides one local Marimo workspace containing the Experiment,
  Run, and future Study hubs. It owns visible navigation and reactive widget
  wiring, while feature services remain ordinary Python modules.
- `gen_template.py` generates or refreshes the folder scaffold used to start a new run.
- `functions/data_import/` handles raw input parsing and import logic.
- `functions/df_transform/` handles normalization and transformation steps.
- `functions/data_analysis/` handles reusable post-transform analysis steps.
- `functions/data_analysis/fit_core.py` owns framework-free curve-fit models,
  family validation, diagnostics, and smooth-curve generation. The configured
  pipeline adapter in `curve_fit.py` and the Interactive Curve Fit workspace
  share that core. `functions/main_hub/interactive_curve_fit.py` owns its
  read-only finalized time-series catalog, per-selection replicate/aggregate
  series loading, model-readiness checks, exact-timepoint brush snapping, and
  explicit in-memory fits over the selected aggregate mean. It also owns the
  pre-fit domain/point-count gate, model-assumption text, and the transient
  range rationale. `functions/main_hub/interactive_fit_records.py` owns the
  locked, atomic creation of approved `results/interactive_fits/IFNN.json`
  artifacts, including selected-data, configuration, code, and chart
  provenance, and conflict-safe immutable revisions under an existing IF ID.
  `functions/main_hub/interactive_fit_reload.py` restores saved settings and
  compatible computations without running an optimizer, checking current-data
  identity before reuse. `functions/experiment_records/interactive_fit_evidence.py`
  renders exact IF payloads into separately tracked SVG/PNG derivatives and
  verifies their sidecars before an SVG can be promoted through the standard
  F0X evidence transaction. Its Plotly view separates selected/excluded
  observations and displays fitted diagnostics. Interactive-fit artifacts
  remain separate from visual `plot_iterations/` and canonical pipeline
  outputs.
  See `docs/engineering/interactive-curve-fit.md`.
- `functions/plotting/` handles figure generation and plot-specific conventions.
- `functions/plotting/plot_recipes.py` captures portable, JSON-safe recipes
  from canonical Matplotlib figures for future per-plot interactive editing,
  including producer-supplied condition-to-artist and legend provenance when
  available.
- `functions/reporting/` discovers persisted run artifacts and builds the offline experiment hub.
- `functions/experiment_records/` creates and extends run-local scientific
  records, extracts typed research entries for synthesis, migrates legacy
  Obsidian breakdowns, and validates canonical/mirror relationships, plate
  provenance, and curated SVG evidence.
- `functions/experiment_records/record_editor.py` provides the validated,
  conflict-safe canonical-record edit service used by the Run Hub; it does not
  depend on Marimo or write generated evidence/plate data.
- `functions/experiment_records/manual_evidence.py` owns direct Run Hub
  evidence curation. It copies an ordinary downloaded SVG or a verified saved
  plot iteration into an immutable `F0X` snapshot, persists exact source and
  iteration provenance in the evidence manifest, and refreshes only the
  generated curated-evidence gallery.
- `functions/main_hub/controller.py` contains the filesystem and subprocess controller used by the interactive main hub.
- `functions/main_hub/workspace.py` defines framework-free hub names and
  explicit run/family/study/figure navigation targets shared by Main Hub
  features.
- `functions/main_hub/job_manager.py` contains persistent queue records, job discovery/search, enqueue/cancel operations, and scheduler startup.
- `functions/main_hub/job_worker.py` runs the background scheduler and worker lifecycle, consumes stage progress events, and sends completion notifications.
- `functions/main_hub/plot_workspace.py` builds plotting-only configuration drafts, tracks canonical graph artifacts, and manages restorable graph versions.
- `functions/main_hub/run_artifacts.py` reads persisted workbook sheets, plate layout,
  configuration, manifest, and visible artifacts for the native Run Hub without
  generating or embedding a portable report; `views/run_artifacts.py` renders
  those read-only components.
- `functions/main_hub/plot_previews.py` provides the native Run Hub's reusable
  SVG/JPEG gallery sources and explicitly requested, hidden PDF-page thumbnail
  cache without creating canonical SVG outputs.
- `functions/main_hub/plot_iterations.py` manages canonical plot baselines and
  immutable per-plot SVG iterations independently from Marimo and the global
  Plotting → Reporting rollback snapshots.
- `functions/main_hub/plot_recipe_adapter.py` reconstructs a canonical recipe
  with safe visual-only overrides, including explicitly recorded Lum condition
  filtering, returning an in-memory figure or SVG without mutating iteration
  records or pipeline output.
- `functions/main_hub/plot_artist_controls.py` identifies condition-linked
  uncertainty and prepares independent marker visibility, uncertainty visibility,
  per-condition error colors, and data-line widths. It is pure and never
  recalculates errors or writes recipes; only explicitly aligned grouped error geometry is split for
  display. Captured roles keep errorbar caps distinct from data markers.
- `functions/main_hub/plot_editor.py` discovers current recipe-backed plots,
  delegates pure palette/condition-color rules to `plot_gradients.py`,
  prepares/staleness-checks previews, lists verified stale iterations for
  explicit comparison/recreation, and explicitly joins a confirmed SVG to the
  immutable iteration service. Its portable-JSON adapter converts pasted visual
  options into editable fields; the notebook commits Apply as one history change,
  rather than layering a persistent override over the controls.
  `visual_override_transfer.py` owns pure compatibility and condition/artist
  ownership mapping across experiment layouts. It has no UI, state or I/O;
  the editor validates the mapped options, and the notebook presents warnings.
  `views/plot_editor.py` renders the corresponding
  stateless Run Hub tab and task-based editor sections.
  `views/plot_style_controls.py` owns the native color-picker/HEX widget,
  illustrated style catalogs and lossless saved-field conversion. The notebook
  owns live widget reads and separate navigation state for its condition
  inspector; changing navigation does not enter visual history.
  `views/plot_range_controls.py` and its local `.mjs` renderer provide atomic
  Auto/Manual axis-limit and editable interval-row inputs. They retain existing
  string fields for history/reload/JSON transfer; scientific range and schedule
  validation remains in the editor/adapter.
  The same widget boundary pairs bounded sliders with exact numeric entry for
  line width, light opacity and X-label rotation; the notebook decodes their
  values back to existing scalar fields before validation/history.
- `functions/main_hub/plot_recompute.py` defines the narrow, data-affecting
  configuration draft boundary for normalization, aggregation, and curve-fit
  model changes. The Run Hub queues its required downstream stages and stores
  its reviewed control/stage/diff in the job record rather than treating it as
  a cosmetic plot iteration.
- `functions/main_hub/plot_edit_history.py` owns bounded, reversible leaf-delta
  histories without UI or I/O. `condition_presets.py` builds metadata-value
  condition sets with control inclusion. The notebook owns context boundaries,
  recording/restoration acknowledgment, and one-time preset application;
  `views/plot_editor.py` presents these controls without persistence effects.
- `functions/main_hub/condition_batch.py` plans selected-condition appearance
  changes and reports mixed values/capability counts without UI or I/O. The
  notebook validates proposals before atomically restoring controls and history;
  styling targets are independent of displayed-condition selection.
- `functions/main_hub/plot_edit_changes.py` owns section field membership,
  change descriptions and scoped resets against an editor's loaded starting
  settings. It has no UI or I/O. The notebook captures one reference per editing
  context and uses the existing delta history/restore protocol for reset actions;
  the view renders indicators and an escaped pre-save summary.
- `functions/main_hub/integrated_setup.py` owns experiment-family naming, replicate selection, canonical plate-layout state, workbook preview generation, cloning, and atomic setup-folder creation.
- `functions/main_hub/run_rename.py` owns saved-run rename planning and the
  backed-up, rollback-capable identity/reference and family-ledger transaction.
  `functions/experiment_records/run_identity.py` reads managed forwarding-link
  history and verifies unchanged historical IF identities by exact hash.
  `views/setup_rename.py` creates/presents controls; `main_hub.py` alone owns
  their values, explicit action trigger, catalog refresh, and editor reload.
  Immutable scientific artifacts and synthesis versions retain provenance.
- `functions/main_hub/setup_session.py`, `setup_actions.py`, and `pipeline_submission.py` provide typed setup/session mutations and pipeline-submission validation without depending on Marimo widgets or notebook state.
- `functions/main_hub/config_builder.py` catalogs canonical step YAML modules, assembles and validates the four processing stages, and safely writes run-local master configurations.
- `functions/main_hub/lifecycle.py` derives a pure Experiment Hub
  setup-to-review status from selected run artifacts and pipeline readiness;
  `views/lifecycle.py` renders it while `main_hub.py` owns the handoff state.
- `functions/main_hub/family_browser.py` validates and summarizes the existing
  Stage 9 family source ledgers for Study Hub without writing dossiers or
  introducing new scientific claims. `functions/experiment_records/study_records.py`
  owns separate family-study Markdown creation and conflict-safe edits;
  `views/study.py` and `views/study_editor.py` render explicit source and
  editor state while `main_hub.py` owns selections and save triggers.
- `functions/main_hub/search.py` builds a read-only normalized index over
  `RunRecord` metadata, Stage 9 dossiers, and existing family-study records.
  `views/search.py` presents those results; `main_hub.py` alone maps an
  explicit selected result back to Run Hub or Study Hub state.
- `functions/main_hub/views/` contains stateless Marimo presentation helpers; notebook cells retain widget values, state ownership, callbacks, and service calls.
- `functions/pipeline_stages.py` defines selective-stage dependencies, persisted runtime caches, change fingerprints, readiness checks, and recommended rerun plans shared by `master_main.py` and the main hub.

## Data Layout

- `experiment_data/` stores one directory per experiment run.
- Each run folder should contain raw data, configuration, templates, and results.
- Analysis outputs, when enabled, are written to `results/analysis.xlsx` alongside the plotting artifacts.
- Reporting writes `results/experiment_hub.html` and `results/run_manifest.json` after plotting. The HTML file is a portable export; the interactive Run Hub reads the persisted inputs directly.
- Main-hub pipeline and report actions write their captured console output to `results/main_hub_pipeline.log` and `results/main_hub_report.log`.
- Selective execution writes hidden `results/.pipeline_state.json` and `results/.pipeline_cache/` files so successful Import and Transform results can be reused without exposing runtime caches in the offline results hub.
- Background attempts are stored under ignored `.main_hub_jobs/` JSON and log files. The scheduler allows two different run folders concurrently while serializing attempts that target the same run.
- Interactive graph snapshots are stored inside each run under hidden `results/.plot_versions/`; normal report discovery ignores this folder.
- Per-plot edited SVG iterations are stored under visible
  `results/plot_iterations/`. Their mutable index only records active pointers;
  iteration SVGs and provenance sidecars are immutable. The service creates no
  entries until explicitly asked and does not bulk-export canonical SVGs.
- A successful Plotting stage registers the current indexed PDF/recipe output as
  the baseline. A changed config/data/index fingerprint appends a baseline,
  resets current plot pointers to `v0`, and marks older edits stale without
  changing their artifacts or any curated evidence snapshot.
- Canonical indexed figures may store an optional reusable plot recipe beside
  their PDF-page metadata in `results/svg/<output_stem>/plot_index.json`.
- General SOPs and repo knowledge should not live inside run folders.
- Versioned run-specific scientific records may live inside run folders; reusable workflow guidance remains under `docs/`.
- Every newly generated run receives an Obsidian-visible `<run_id>.md` research
  record. Record generation is additive and preserves all user-authored
  sections when setup or processing is rerun. New records seed visible,
  copy-ready `Status: template` entries for every structured entity section;
  template entries are excluded from entity extraction until activated.
- A migrated record is editable only in its canonical run folder. Related run folders contain generated mirrors that point to the canonical evidence manifest and are deduplicated by `experiment_id`.
- Each run-local record hashes `plate_setup.xlsx` and its generated one-row-per-well `plate_layout.csv`; Markdown plate summaries are derived views tied to the CSV hash.
- Each canonical record owns `evidence/legacy-map.yaml`, a non-curatorial audit that maps former PNG names to hashed SVG candidates or explicit regeneration gaps; mirrors point to the same map.
- Each canonical record also owns `evidence/mapping-review.md`, the human review surface generated from the candidate map; `docs/experiments/evidence-mapping-review-index.md` is the cross-experiment review queue.
- Legacy SVG regeneration executes in temporary run copies and copies back only `results/svg/`, `results/stage6_replot.yaml`, and `results/stage6_replot.log`; run configurations, plate setups, raw inputs, and prior PDFs remain unchanged.
- A documented run with several independently acquired raw files may be represented by acquisition-specific sibling run folders. Each sibling owns its inputs, configuration, processed data, and SVG tree, and records its parent, acquisition metadata, input hashes, and output inventory in `subexperiment.yaml`.
- Candidate maps remain separate from `evidence/manifest.yaml`, which contains only reviewed immutable SVG snapshots.
- Stage 7 curation copies accepted sources to canonical `evidence/FNN.svg` snapshots, records source and snapshot hashes in the manifest, and generates canonical and mirror evidence galleries. Pending decisions remain uncurated, and figure-to-conclusion links remain empty until reviewed `CNN` claims exist.
- Stage 8 writes `evidence/conclusion-review.md` source-audit surfaces that separate reported observations, interpretations, and unknowns/actions. Approved decisions are promoted into canonical `CNN`, `INN`, limitation, or `XNN` records; direct `CNN` evidence is recorded in the cited figure manifest's `supports` list.
- The pre-Stage 9 `evidence/hypothesis-review.md` pairs each canonical record's
  family-level Goal with its experiment-specific Rationale and proposes one
  falsifiable H01 for explicit human approval; accepted Final fields are then
  promoted into canonical Hypothesis sections.
- Stage 9 groups canonical records by `family_id` into source-linked Markdown
  ledgers under `docs/experiments/families/`. Each ledger preserves a bounded
  curator-owned interpretation block while generated content remains limited to
  linked run-level fields and does not introduce new cross-run claims.
- Stage 5 Study Hub reads those Stage 9 ledgers in place, summarizes their
  source coverage, and can hand a linked source run to Run Hub. Stage 6 adds
  one separately stored, curator-owned `docs/experiments/studies/<family_id>.md`
  record per family on demand. Its source hash exposes when the family ledger
  changed; source refresh updates only generated provenance and never overwrites
  the study's curated synthesis.
- The initial Stage 7 workspace search spans run metadata, dossier text, and
  study text without creating an additional search database. Family-study
  results surface their dossier-hash freshness so cross-hub navigation does not
  hide provenance state.

## Documentation Layout

- `docs/` is the system of record for reusable knowledge.
- The repository root is an Obsidian vault, so `docs/` and run-local Markdown are available through the same vault without duplicating files.
- `AGENTS.md` is a short map into the documentation.
- Markdown is the preferred format for durable instructions.
