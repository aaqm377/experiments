# Template Folder Structure

This reference describes the expected layout for a single experiment run.

## Expected Shape

- `raw_data/` for source files.
- `results/` for generated outputs.
- `plate_setup.xlsx` for plate layout.
- `template.xlsx` for the run template.
- `master_config.yaml` for pipeline settings.
- `gen_template_info.yaml` for the saved layout metadata used by the GUI generator.

## Rule

Run folders should be self-contained and easy to process without hunting for external context.
