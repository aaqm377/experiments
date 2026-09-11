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
- When a run includes an OD600 or OD700 readout, transformation and graph
  modules use that readout as the denominator for reporter normalization,
  regardless of the workbook's read order. OD600 takes precedence if a run
  includes both OD600 and OD700.
- Two-source importers require the first source to resolve to OD600 or OD700.
  Pin repeatable source roles with `data_import.params.od_reference_file` and
  `second_source_file`; process distinct reporter plate reads as distinct runs
  sharing the same OD reference. Non-positive OD values after blank correction
  produce missing reporter/OD ratios, never infinity.
- Automatic bar-chart limits reserve proportional headroom for value labels.
  They still span the full data range; use a log y-axis when real values differ
  by several orders of magnitude and low-signal conditions must remain readable.
- In the Main Hub plot editor, an explicit `ylim: auto` also regenerates the
  y-axis tick locator and horizontal grid from the auto-fitted data range; it
  never reuses the canonical plot's stale tick positions.
- Keep the configuration expressive enough that a run can be reproduced from the folder alone.
- Keep reporting artifact-driven so a completed historical run can rebuild its hub without rerunning the scientific pipeline.
- If a date prefix matches multiple runs or source files, the data-run helper should ask for an explicit selection before copying data.
- `master_main.py` accepts `--folder` to skip the picker entirely when the run folder is already known.
- `master_main.py --stages <stage...>` runs only the requested ordered stages. Valid names are `data_import`, `df_transform`, `data_analysis`, `plotting`, and `reporting`.
- Successful Import and Transform stages persist reusable runtime payloads under `results/.pipeline_cache/`; `results/.pipeline_state.json` records stage fingerprints and successful artifacts.
- Configuration or input changes mark the affected stage and only its actual downstream consumers stale. Plotting depends on Transform, not Analysis, so analysis-only changes do not force plotting reruns.
- Selective Transform requires a current Import cache. Selective Analysis or Plotting requires a current Transform cache. Reporting reads persisted artifacts and remains independently runnable.
- Main-hub pipeline submissions are persisted under `.main_hub_jobs/` and executed outside the Marimo process. Two different runs may execute concurrently; jobs for one run remain serialized.
- `master_main.py` selects Matplotlib's headless `Agg` backend by default because
  pipeline stages write plots to files and do not display figures. An explicit
  `MPLBACKEND` value can override this for an interactive workflow; background
  Main Hub jobs should retain the default.
- A queued Import stores its ordered source selection and copies external Drive files only when its worker starts, preventing later queued submissions for the same run from changing an active attempt's raw inputs.
- Each background attempt retains its own JSON state and searchable console log. Stage progress comes from machine-readable events emitted by `master_main.py`.
- Cancellation targets the worker process group so an active pipeline child stops with it. Jobs running for at least 60 seconds may send a macOS completion notification.
- Interactive plot reruns carry a validated plotting-only configuration inside the job record. At worker start, the current config and graph outputs are snapshotted under the run-local hidden `results/.plot_versions/` folder before Plotting → Reporting executes.
- The worker removes only artifacts recorded as owned by the previous Plotting stage. Failed or canceled reruns restore the snapshot; successful reruns retain it for comparison or later restoration.
- A version restore snapshots the current state first, restores the selected full configuration and graph set, and regenerates Reporting without rerunning Import, Transform, Analysis, or Plotting.
- When `master_main.py` is launched from an interactive terminal without `--folder`, it shows the 10 newest dated experiment folders and accepts a `0-9` choice.
- Keep the GitHub repo focused on the framework and documentation; leave generated experiment contents in `experiment_data/` out of version control unless a small note file is intentionally added.
