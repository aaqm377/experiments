# Template Generation

This document describes the GUI-based folder generation flow in `gen_template.py`.

## Scope

- Create the starter folder for a new experiment run.
- Generate `template.xlsx`, `plate_setup.xlsx`, `master_config.yaml`,
  `gen_template_info.yaml`, `<run_id>.md`, and an empty
  `evidence/manifest.yaml`.
- Preserve the canonical folder structure for later processing.

## Main Files

- `gen_template.py`
- `functions/gen_template/master_config_REF.yaml`
- `functions/gen_template/template_REF.xlsx`
- `functions/gen_template/plate_setup_REF.xlsx`

## Current Shape

The generator uses a GUI-backed workflow to define experiment layouts and write the starter files for a run. The run folder is the anchor for later data processing and should be self-contained once generation is complete.

The generated Markdown is the experiment's durable research record and is
immediately visible in Obsidian because the repository root is the active
vault. It includes stable spaces for study intent, hypotheses and alternatives,
sources, success criteria, results, conclusions, knowledge gaps, decisions,
next experiments, and ideas. See
`docs/engineering/experiment-records.md` for its machine-readable entry
conventions.

Regeneration never replaces an existing research record. The legacy GUI now
updates setup artifacts in place so existing Markdown, raw data, results, and
evidence are preserved. The integrated main-hub setup likewise creates the
record for a new run and only adds missing standard sections when editing an
existing run.

The plate grid supports block copy/paste with the internal clipboard shortcuts. `Ctrl+Shift+C` copies the selected well or selected block. A single copied well can still be pasted into any selected wells with `Ctrl+Shift+V`. A copied block is pasted by selecting exactly one destination anchor well, which recreates the copied relative pattern from that anchor and refuses pastes that would run outside the plate bounds.

## Notes

- Keep the generated folder format aligned with `experiment_data/`.
- Keep the template generation output predictable so `data-run` and `master_main.py` can operate without extra manual repair.
- Treat the step `.yaml` files in `functions/` as the source templates used to build `master_config.yaml`; for example, if a run will use `platereader_snap.py` for data import, the matching `platereader_snap.yaml` should populate `STEP 1: DATA IMPORT` in the run config.
- The generated `gen_template_info.yaml` is the layout record for the run. If a plate map needs to be shifted or reflowed after generation, update that file so the saved layout stays aligned with the intended well order.
- Any future changes to the generated file set should be documented here and in the change log.
