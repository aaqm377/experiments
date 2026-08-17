# Data Processing SOP

This document should explain how to prepare a run for processing.

## Topics To Cover

- Raw file naming.
- `raw_data/` placement.
- Template and plate setup files.
- Configuration fields that must be set before processing.
- What outputs should appear in `results/`.

## Status

The current workflow is:

1. Create a new folder for the experiment from the template folder.
2. Add the raw data file to `raw_data/`.
3. Create `plate_setup.xlsx` and `template.xlsx`.
4. Edit `master_config.yaml` to match the experimental setup.
5. Run the locked Pixi pipeline task: `pixi run -e core --locked pipeline`.

## Configuration Fields To Document

These are the fields called out in the current operating notes and should be described in the YAML reference:

- File name.
- Parameters.
- Plate format.
- Type of readout.
- Plot type.
- Gradient palette.
- Gradient count.
- Plotting label.
- Graph parameters.

## Processing Notes

- Keep the raw import logic separate from transformation logic.
- Prefer explicit readout names such as `OD600`, `RFP`, `CFP`, or `YFP` instead of generic labels like `Read 1`.
- Keep each run self-contained so processing can be repeated without hunting for extra context.
- When using `scripts/run_data_pipeline.py`, expect the helper to always prompt if multiple source files or experiment folders share the same date prefix.
- From the repository root, use `pixi run -e core --locked pipeline -- --folder <run_id>` for a specific run. Omit `-- --folder <run_id>` to use the pipeline's interactive run selection.
- For the snapshot importer, `data-run` now prints a numbered list so the user chooses which source files to copy into `raw_data/`, and the importer then prints its own numbered list over that `raw_data/` folder to choose the OD/reference file and the second wavelength file.
