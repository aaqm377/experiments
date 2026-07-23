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

The same Set Up panel can build the selected run's `master_config.yaml` without cloning an earlier run. Its module selectors are populated from the canonical YAMLs under:

```text
functions/data_import/
functions/df_transform/
functions/data_analysis/
functions/plotting/
```

The generated preview keeps the pipeline order:

1. Data import
2. Dataframe transformation
3. Optional ordered data analysis
4. Plotting
5. Existing reporting settings

An empty analysis selection writes `data_analysis.enabled: false`; selected analysis modules are written to `data_analysis.scripts` in selection order. The builder recognizes documented alternatives even when a copy-template YAML comments out the inactive choice, and it verifies that every selected function exists in the corresponding Python file.

The builder also:

- Sets `data_file` to `<run-folder-name>.xlsx`.
- Applies the plate format from the run's `gen_template_info.yaml` when the importer uses plate dimensions.
- Checks the required `master_main.py` keys.
- Rejects incompatible mixed import/transform/plotting combinations.
- Preserves the run's existing reporting mapping.
- Opens the complete generated YAML as an editable draft before writing.
- Revalidates parameter edits after a short pause, including YAML syntax, duplicate keys, required key types, stage order, run workbook naming, and Python module/function references.
- Keeps file/function choices synchronized with the module selectors while allowing nested parameters such as limits, fonts, colors, booleans, labels, and analysis settings to be edited directly.
- Requires explicit confirmation and stores the previous file as `master_config.before-main-hub.yaml`.

Choose all modules before editing because changing a selector regenerates the draft. A successful write preserves the draft text exactly, including any comments or formatting added in the editor.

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
- `functions/main_hub/config_builder.py` owns step-template discovery, config assembly, validation, rendering, and atomic replacement.
- `tests/test_main_hub.py` tests the controller and config builder without launching the GUI or processing real experiments.

Commands are constructed as argument vectors rather than shell strings. The controller accepts only explicitly selected run folders and known repository entry points.

## Current Limits

- The template designer remains a separate desktop window.
- The setup YAML editor creates or replaces the original run configuration. Reusing it to modify an existing run, launch a selective plotting rerun, and refresh the result hub remains a later workflow.
- Field-level schema forms with dedicated boolean, numeric, color, font, and path controls—as well as inline descriptions and permitted values—remain a later layer over the raw YAML editor.
- Pipeline work runs synchronously in the active Marimo session; the full captured log appears when the command completes.
- The experiment list must be refreshed after an external GUI creates a folder or after a pipeline changes a run.
- Selective stage reruns, background queues, and cancellation remain later iterations.
