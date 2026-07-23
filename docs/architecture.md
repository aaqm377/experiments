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
- `functions/main_hub/controller.py` contains the filesystem and subprocess controller used by the interactive main hub.
- `functions/main_hub/integrated_setup.py` owns experiment-family naming, replicate selection, canonical plate-layout state, workbook preview generation, cloning, and atomic setup-folder creation.
- `functions/main_hub/config_builder.py` catalogs canonical step YAML modules, assembles and validates the four processing stages, and safely writes run-local master configurations.

## Data Layout

- `experiment_data/` stores one directory per experiment run.
- Each run folder should contain raw data, configuration, templates, and results.
- Analysis outputs, when enabled, are written to `results/analysis.xlsx` alongside the plotting artifacts.
- Reporting writes `results/experiment_hub.html` and `results/run_manifest.json` after plotting.
- Main-hub pipeline and report actions write their captured console output to `results/main_hub_pipeline.log` and `results/main_hub_report.log`.
- General SOPs and repo knowledge should not live inside run folders.

## Documentation Layout

- `docs/` is the system of record for reusable knowledge.
- `AGENTS.md` is a short map into the documentation.
- Markdown is the preferred format for durable instructions.
