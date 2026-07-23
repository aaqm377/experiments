# Data Flow

The pipeline is intended to follow a simple sequence.

## Expected Flow

1. Create or copy an experiment folder.
2. Place raw data into `raw_data/`.
3. Prepare `template.xlsx` and `plate_setup.xlsx` if needed.
4. Update `master_config.yaml` for the run.
5. Execute `master_main.py`.
6. Optionally run any configured analysis scripts in the `data_analysis` stage.
7. Generate `results/experiment_hub.html` and `results/run_manifest.json` from the persisted artifacts.
8. Review the plots and tables through the run-local hub or open the native files in `results/`.

## Design Goal

The goal is to make each stage legible and easy to validate in isolation.

## Notes

- Keep import logic separate from transform logic.
- Keep analysis logic separate from both transform and plotting logic.
- Keep plot selection and plot formatting explicit in configuration where possible.
- Prefer run-local artifacts over hidden assumptions.
- Treat each wavelength/readout as part of the same run-level dataset, not as unrelated special cases.
- Keep the configuration expressive enough that a run can be reproduced from the folder alone.
- Keep reporting artifact-driven so a completed historical run can rebuild its hub without rerunning the scientific pipeline.
- If a date prefix matches multiple runs or source files, the data-run helper should ask for an explicit selection before copying data.
- `master_main.py` accepts `--folder` to skip the picker entirely when the run folder is already known.
- When `master_main.py` is launched from an interactive terminal without `--folder`, it shows the 10 newest dated experiment folders and accepts a `0-9` choice.
- Keep the GitHub repo focused on the framework and documentation; leave generated experiment contents in `experiment_data/` out of version control unless a small note file is intentionally added.
