# Experiment Readout SOP

This document is the Markdown version of the experiment readout workflow.

## Current Workflow

1. Create a new folder from the template folder.
2. Add raw data to `raw_data/`.
3. Create `plate_setup.xlsx` and `template.xlsx`.
4. Update `master_config.yaml` for the setup.
5. Run the main processing script.

## Purpose

This SOP should describe the minimum steps needed to turn a raw experiment into a processed run folder.

## Template Folder

The template folder is the starting point for new experiments. It should contain the scaffold needed to create a run folder without reconstructing the layout from memory.

## Run Folder Contents

Each experiment run should be organized around a single run ID such as `YYMMDD_ExperimentName`.

- `raw_data/`
- `results/`
- `plate_setup.xlsx`
- `template.xlsx`
- `master_config.yaml`
- `gen_template_info.yaml`

## Naming Pattern

Use a run ID that is explicit about the date and experiment family.

- Example: `250701_aqm_optowell_trial`
- Example: `250903_aqm_optowell_trial_4e`

## Checklist

- Confirm the folder was created from the correct template.
- Confirm the raw data file was copied into `raw_data/`.
- Confirm the setup spreadsheets match the intended run.
- Confirm `gen_template_info.yaml` matches the intended well order and plate map, especially after any manual layout shift.
- Confirm `master_config.yaml` matches the readout and plot configuration.
- Confirm the main processing script runs without needing manual intervention.

## Next Revision

- Add exact field definitions for `master_config.yaml`.
- Add a checklist for folder contents before running the pipeline.
