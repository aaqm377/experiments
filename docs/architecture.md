# Architecture

The repository is organized around a small set of stable responsibilities.

## Code Entry Points

- `master_main.py` executes the processing pipeline for a prepared experiment folder.
- `main_hub.py` provides a local Marimo control surface over setup, processing, and run browsing.
- `gen_template.py` generates or refreshes the folder scaffold used to start a new run.
- `functions/data_import/` handles raw input parsing and import logic.
- `functions/df_transform/` handles normalization and transformation steps.
- `functions/data_analysis/` handles reusable post-transform analysis steps.
- `functions/plotting/` handles figure generation and plot-specific conventions.
- `functions/reporting/` discovers persisted run artifacts and builds the offline experiment hub.
- `functions/experiment_records/` creates and extends run-local scientific
  records, extracts typed research entries for synthesis, migrates legacy
  Obsidian breakdowns, and validates canonical/mirror relationships, plate
  provenance, and curated SVG evidence.
- `functions/main_hub/controller.py` contains the filesystem and subprocess controller used by the interactive main hub.
- `functions/main_hub/job_manager.py` contains persistent queue records, job discovery/search, enqueue/cancel operations, and scheduler startup.
- `functions/main_hub/job_worker.py` runs the background scheduler and worker lifecycle, consumes stage progress events, and sends completion notifications.
- `functions/main_hub/plot_workspace.py` builds plotting-only configuration drafts, adapts run hubs for internal display, and manages restorable graph versions.
- `functions/main_hub/integrated_setup.py` owns experiment-family naming, replicate selection, canonical plate-layout state, workbook preview generation, cloning, and atomic setup-folder creation.
- `functions/main_hub/setup_session.py`, `setup_actions.py`, and `pipeline_submission.py` provide typed setup/session mutations and pipeline-submission validation without depending on Marimo widgets or notebook state.
- `functions/main_hub/config_builder.py` catalogs canonical step YAML modules, assembles and validates the four processing stages, and safely writes run-local master configurations.
- `functions/main_hub/views/` contains stateless Marimo presentation helpers; notebook cells retain widget values, state ownership, callbacks, and service calls.
- `functions/pipeline_stages.py` defines selective-stage dependencies, persisted runtime caches, change fingerprints, readiness checks, and recommended rerun plans shared by `master_main.py` and the main hub.

## Data Layout

- `experiment_data/` stores one directory per experiment run.
- Each run folder should contain raw data, configuration, templates, and results.
- Analysis outputs, when enabled, are written to `results/analysis.xlsx` alongside the plotting artifacts.
- Reporting writes `results/experiment_hub.html` and `results/run_manifest.json` after plotting.
- Main-hub pipeline and report actions write their captured console output to `results/main_hub_pipeline.log` and `results/main_hub_report.log`.
- Selective execution writes hidden `results/.pipeline_state.json` and `results/.pipeline_cache/` files so successful Import and Transform results can be reused without exposing runtime caches in the offline results hub.
- Background attempts are stored under ignored `.main_hub_jobs/` JSON and log files. The scheduler allows two different run folders concurrently while serializing attempts that target the same run.
- Interactive graph snapshots are stored inside each run under hidden `results/.plot_versions/`; normal report discovery ignores this folder.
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
- Stage 8 writes `evidence/conclusion-review.md` source-audit surfaces that separate reported observations, interpretations, and unknowns/actions before any Results prose is promoted to a `CNN` claim.
- Before Stage 9, `evidence/hypothesis-review.md` pairs each canonical record's
  family-level Goal with its experiment-specific Rationale and proposes one
  falsifiable H01 for explicit human approval; canonical Hypothesis sections
  remain unchanged until those reviews are accepted.

## Documentation Layout

- `docs/` is the system of record for reusable knowledge.
- The repository root is an Obsidian vault, so `docs/` and run-local Markdown are available through the same vault without duplicating files.
- `AGENTS.md` is a short map into the documentation.
- Markdown is the preferred format for durable instructions.
