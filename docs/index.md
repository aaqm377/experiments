# Documentation Index

This repository separates code, run artifacts, and durable knowledge.

The repository root is also the active Obsidian vault. Its `.obsidian/`
configuration makes both reusable documentation under `docs/` and run-local
records under `experiment_data/` directly navigable in Obsidian.

## Start Here

- `docs/architecture.md` explains the repo layout and the role of the main code paths.
- `docs/history.md` records the documentation change log.
- `docs/sops/experiment-readout.md` describes the experiment folder workflow.
- `docs/engineering/data-flow.md` documents how data moves through import, transform, and plotting.
- `docs/engineering/data-import.md` describes the import layer.
- `docs/engineering/df-transform.md` describes the dataframe transform layer.
- `docs/engineering/plotting.md` describes the plotting layer.
- `docs/engineering/interactive-plot-iterations.md` defines the planned
  provenance and versioning contract for per-plot Run Hub edits.
- `docs/engineering/interactive-curve-fit.md` defines the separate
  data-selection, fitting, and provenance contract for the planned Run Hub
  interactive curve-fit workspace.
- `docs/engineering/master-main-modularization-audit.md` maps the current
  `master_main.py` pipeline and proposes a staged, composable plotting and
  pipeline architecture.
- `docs/engineering/reporting.md` describes the offline experiment hub and standalone regeneration command.
- `docs/engineering/experiment-records.md` defines the versioned, user-editable
  run-local research record, its machine-readable entries, and the
  curated-evidence contract.
- `docs/references/experiment-record-entry-guide.md` explains how to fill every
  research-record entry type, with field definitions and worked examples.
- `docs/engineering/main-hub.md` describes the local interactive workflow launcher.
- [Portable Main Hub setup](https://github.com/aaqm377/Main-Hub-app/blob/main/docs/portable-setup/README.md) explains how to build the app and adapt it to a new user's data system.
- [Main Hub release ledger](https://github.com/aaqm377/Main-Hub-app/blob/main/docs/release-history.md) tracks app releases and local macOS builds.
- `docs/engineering/gen-template.md` describes folder generation.
- `docs/experiments/index.md` tracks experiment-level summaries.

## Maintenance

- When docs change during a Codex session, log the session summary in `docs/history.md` before finishing.

## Document Types

- `docs/sops/` is for step-by-step operational guidance.
- `docs/engineering/` is for scripts, code, and pipeline behavior.
- `docs/experiments/` is for experiment narratives and analysis notes.
- `docs/references/` is for reusable schemas, folder templates, and canonical shapes.
- `docs/history.md` is for general and documentation-related session changes.
