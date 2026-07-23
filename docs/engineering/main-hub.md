# Experiment Main Hub

`main_hub.py` is the local interactive entry point for beginning or resuming an experiment workflow. It orchestrates the existing scripts; it does not replace `gen_template.py`, `master_main.py`, or the portable run-local HTML hubs.

## Launch

The shell helper starts Marimo in the `DunlopLab` environment:

```shell
main-hub
```

The equivalent repository command is:

```shell
conda run --no-capture-output -n DunlopLab marimo run main_hub.py
```

The initial scaffold is pinned to Marimo `0.23.14`. If the environment needs to be prepared again, use:

```shell
conda run --no-capture-output -n DunlopLab \
  python -m pip install marimo==0.23.14
```

`gen_template.py` continues to run in `DunlopLab_GUI`, where PySide6 is installed.

## Initial Workflows

### Set Up a New Run

The hub accepts an experiment name and plate format, writes a temporary `gen_template_info.yaml` seed, and launches the existing desktop plate-layout designer through `DunlopLab_GUI`. After the GUI creates the run folder, refresh the experiment list to continue.

### Process a Run

The selected run is matched to `.xlsx` files in:

```text
/Users/andres/Library/CloudStorage/GoogleDrive-aaqm@bu.edu/My Drive/Dunlop Lab - aaqm/Data
```

The match uses the run's leading `YYMMDD` date. The selected primary file is copied to `raw_data/<run-folder-name>.xlsx`; a selected secondary file keeps its original filename. Existing same-named raw files are replaced only after the confirmation control is checked.

For importers that prompt for two source roles, the hub converts the selected primary and secondary files into the numbered terminal responses expected by the importer. It then calls:

```shell
python master_main.py --folder <selected-run>
```

Only one pipeline action per run can hold the run-local lock. The captured command output is written to `results/main_hub_pipeline.log`.

### Browse Results

The hub discovers run status, raw workbook count, importer, plate setup, and report availability across `experiment_data/`. A selected run can:

- Open `results/experiment_hub.html`.
- Reveal its experiment folder.
- Regenerate only the artifact-driven report.

Report-only output is written to `results/main_hub_report.log`.

The workflow tabs are created as a stable navigation control independently from the reactive panel contents. The selected tab owns its value while Process or Browse panels rebuild beneath it, so changing run selectors, source roles, confirmations, table controls, or other fields does not return the user to Setup.

## Code Boundary

- `main_hub.py` contains Marimo components and reactive presentation state.
- `functions/main_hub/controller.py` owns filesystem discovery, source copying, command construction, process execution, locks, logs, and local file opening.
- `tests/test_main_hub.py` tests the controller without launching the GUI or processing real experiments.

Commands are constructed as argument vectors rather than shell strings. The controller accepts only explicitly selected run folders and known repository entry points.

## Current Limits

- The template designer remains a separate desktop window.
- `master_config.yaml` is still edited in the user's normal editor.
- Pipeline work runs synchronously in the active Marimo session; the full captured log appears when the command completes.
- The experiment list must be refreshed after an external GUI creates a folder or after a pipeline changes a run.
- Selective stage reruns, background queues, cancellation, and structured YAML editing remain later iterations.
