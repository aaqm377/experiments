# Data Import

This document describes the data import layer in `functions/data_import/`.

## Scope

- Parse raw plate-reader output into a canonical dataframe shape.
- Support both snapshot-style and timeseries-style inputs.
- Keep import behavior controlled by the run-specific YAML configuration.

## Main Files

- `functions/data_import/platereader_snap.py`
- `functions/data_import/platereader_timeseries.py`
- `functions/data_import/platereader_mix.py`
- `functions/data_import/platereader_snap.yaml`
- `functions/data_import/platereader_timeseries.yaml`
- `functions/data_import/platereader_mix.yaml`

## Current Shape

The codebase currently supports two importer families:

- Snapshot import for reads taken at a single timepoint.
- Timeseries import for repeated reads across time.
- Mixed import for workflows that need separate snapshot and timeseries
  sources processed in parallel without combining them up front.

The YAML files describe the importer module to use and the plate format metadata needed for extraction. In practice, the run-specific `master_config.yaml` uses the matching importer YAML as the source block for `STEP 1: DATA IMPORT`, so the selected `.py` module and its settings stay aligned.

For the snapshot workflow, the importer now prints a numbered list of files from the experiment's `raw_data/` folder and asks the user to choose the OD/reference file first and the second wavelength file second. This keeps the two-file merge workflow aligned with the run folder contents instead of relying on arbitrary filesystem paths, typed names, or GUI selection.

For the timeseries workflow, there are now two entry points:

- `extract_2_wavelengths_timeseries_data(...)` for the existing single-source import path.
- `extract_wavelength_2_source_timeseries_data(...)` for the new two-source workflow, which prompts for two files in `raw_data/`, requires one wavelength per file, and merges the outputs on `position` and `time`.

The matching template file is `functions/data_import/platereader_timeseries.yaml`. It now documents both timeseries entry points so the run-specific `master_config.yaml` can be built against the correct helper without changing the import contract later.

For mixed OD600/luminescence workflows, `functions/data_import/platereader_mix.py`
prompts for one snapshot workbook and one timeseries workbook, parses them in
parallel, and returns a bundle with separate `snap` and `time` entries. This is
used when the OD600 data lives in a multi-sheet snapshot workbook and the
luminescence data lives in a separate timeseries workbook. The corresponding
template file is `functions/data_import/platereader_mix.yaml`.

## Notes

- Keep readout names explicit when possible.
- Keep wavelength handling consistent across import, transform, and plotting.
- The import layer should stay focused on extraction and normalization of raw inputs, not figure logic.
