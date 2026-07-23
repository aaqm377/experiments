# Repo Map

This repository is for experiment pipelines, run artifacts, and the documentation that explains how they fit together.

## Where Things Live

- `master_main.py` is the main entry point for processing a run.
- `main_hub.py` is the local Marimo menu for setup, processing, and browsing.
- `gen_template.py` builds new experiment folders and starter files.
- `functions/` contains data import, transform, and plotting code.
- `experiment_data/` contains one folder per experiment run, including raw input and outputs.
- `docs/` contains the durable documentation for how the repo works.

## How To Navigate

- Start with `docs/index.md` for the overview.
- Use `docs/architecture.md` for repo structure and code responsibilities.
- Use `docs/history.md` for the documentation change log.
- Use `docs/sops/` for workflow instructions.
- Use `docs/engineering/` for scripts, pipeline rules, and implementation conventions.
- Use `docs/experiments/` for experiment-specific writeups and summaries.

## Working Rules

- Keep run-specific material inside `experiment_data/<run_id>/`.
- Keep reusable knowledge in Markdown under `docs/`.
- Prefer short, linkable documents over long freeform notes.
- Record general and documentation-related changes in `docs/history.md` before finishing any Codex session that changes docs.
- If a rule matters for repeated use, document it here or in `docs/` instead of leaving it in chat.
