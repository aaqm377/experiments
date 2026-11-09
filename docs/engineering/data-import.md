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

Choose the importer from the Results layout, not the workbook's acquisition
clock time. An endpoint export with interleaved OD600/Luminescence plate rows
uses `platereader_snap.extract_2_wavelengths_snap_data` with the plate geometry
(`row_num`, `col_num`, `index_num`), even though its metadata contains a Time
cell. Feeding that layout to the time-series importer can misinterpret a
plate-header tuple as a timestamp and raise `Unsupported time format`.
Before rerunning, verify both readout counts and their well mappings against
the raw Results grid. If correcting an acquisition-label typo in a run-local
copy, retain the original export/backup and preserve measurements and styles.

For the snapshot workflow, the importer now prints a numbered list of files from the experiment's `raw_data/` folder and asks the user to choose the OD/reference file first and the second wavelength file second. This keeps the two-file merge workflow aligned with the run folder contents instead of relying on arbitrary filesystem paths, typed names, or GUI selection.

For the timeseries workflow, there are now two entry points:

- `extract_2_wavelengths_timeseries_data(...)` for the existing single-source import path.
- `extract_wavelength_2_source_timeseries_data(...)` for the new two-source workflow, which prompts for two files in `raw_data/`, requires one wavelength per file, and merges the outputs on `position` and `time`.

The matching template file is `functions/data_import/platereader_timeseries.yaml`. It now documents both timeseries entry points so the run-specific `master_config.yaml` can be built against the correct helper without changing the import contract later.

The time-series importer skips an unacquired Gen5 placeholder sheet only when
its Date, Time and Reading Type are all `???`, its recognized well columns are
empty, and its Results section contains only empty scaffolding. A sheet with
measurements or unexpected snapshot content is never skipped this way; an
invalid acquisition time stops import with the sheet name. An all-placeholder
workbook also fails. The first acquired sheet supplies the shared time origin.

For a multi-sheet `template.xlsx`, the importer's explicit `Plate Number`
metadata selects the matching `SheetN` (Plate 1 → Sheet1, Plate 2 → Sheet2).
Missing or unmatched plate metadata stops import instead of silently using
another plate's conditions. Single-sheet templates retain their previous
behavior. This addresses attempt `20261109-144843-616f095a`, where an empty
placeholder preceded two acquired plates with distinct template layouts.

For mixed OD600/luminescence workflows, `functions/data_import/platereader_mix.py`
prompts for one snapshot workbook and one timeseries workbook, parses them in
parallel, and returns a bundle with separate `snap` and `time` entries. This is
used when the OD600 data lives in a multi-sheet snapshot workbook and the
luminescence data lives in a separate timeseries workbook. The corresponding
template file is `functions/data_import/platereader_mix.yaml`.

## Notes

### Single-wavelength endpoint plates

Use `platereader_single_wavelength.py` with
`extract_single_wavelength_snap_data` for Gen5 endpoint Results grids such as
the OD600 standard plate in `260929_pbs_standard_r1`. Copy the import block
from `functions/data_import/platereader_single_wavelength.yaml`.
`wavelength` selects the readout name (`OD600`) or exact grid label
(`OD600:600`); omission is allowed only for an unambiguous single readout.
Plate dimensions default to 96 wells and can be configured with `row_num`,
`col_num`, and `index_num`. Multiple source sheets require explicit
`sheet_name` selection; `template_sheet` defaults to `Sheet1`.

The importer reads the Results grid after the sample Layout, uses the actual
row labels, preserves blank readings as NaN, and rejects missing/duplicate
rows, ambiguous readouts, nonnumeric reader errors, and missing template wells.
It returns `(position_indexed_dataframe, [readout])`, including template metadata
and endpoint `time=0` in hours, for the existing `df_transform_data` function.
The single-readout transform produces per-well values and grouped statistics;
no second measurement or OD ratio is invented.

For import/transform verification without running analysis or plotting:

```sh
python master_main.py --folder experiment_data/260929_pbs_standard_r1 --stages data_import df_transform
```

Attempt `20260929-143209-daf8007f` failed because the time-series importer
interpreted endpoint row labels as time values (`('B', 'OD600:600')`).
Use the endpoint importer for this format, not the time-series parser.

- Keep readout names explicit when possible.
- Keep wavelength handling consistent across import, transform, and plotting.
- The import layer should stay focused on extraction and normalization of raw inputs, not figure logic.
