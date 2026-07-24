# Experiment Main Hub

`main_hub.py` is the local interactive entry point for beginning or resuming an experiment workflow. Its integrated setup reproduces the core data model and workbook output of `gen_template.py`; the desktop designer remains available as a fallback. Processing still runs through `master_main.py`, and results remain in portable run-local HTML hubs.

## Launch

The shell helper starts Marimo in the `DunlopLab` environment:

```shell
main-hub
```

The equivalent repository command is:

```shell
conda run --no-capture-output -n DunlopLab marimo run main_hub.py
```

The main hub is pinned to Marimo `0.23.14` and AnyWidget `0.11.0`. If the environment needs to be prepared again, use:

```shell
conda run --no-capture-output -n DunlopLab \
  python -m pip install -r requirements-main-hub.txt
```

The optional legacy `gen_template.py` designer continues to run in `DunlopLab_GUI`, where PySide6 is installed.

## Initial Workflows

### Set Up a New Run

The integrated setup supports two starting points:

- Start a new family by entering a `YYMMDD` run date, family name, plate format, plate count, and default plate type.
- Clone any discovered run that has `gen_template_info.yaml`; the new draft inherits its plate format, plate types, complete well layout, and `master_config.yaml`.

Both paths inspect all discovered run names for the selected family and automatically assign the next replicate number, even when the earlier replicates use different dates or suffixes.

After creating a draft, click one well or drag across a rectangular region in the plate grid. Control-click or Command-click adds another region to the current selection. Selecting one well loads its current values into the editor; selecting multiple wells loads values shared by every selected well and leaves mixed fields blank. Each field has its own **Apply** checkbox, so unchecked fields remain unchanged.

Condition, reporter, selection, two parameter/value/unit sets, within-plate replicate, control, and reference fields are available. The blank preset matches the desktop designer's standard blank-well values. Plate type can be changed independently for every plate. Selection values also color the live grid.

The editor has an internal clipboard modeled on `gen_template.py`:

- Copying one well and selecting several destinations pastes the same complete well record into every destination.
- Copying several wells preserves their relative row and column offsets. Select one destination anchor to paste the block.
- A block paste is rejected before changing the draft when it would extend outside the plate.

The preview action materializes the current draft using the same reference workbooks as `gen_template.py`, then reads the generated `plate_setup.xlsx` back into worksheet tables. Preview cell colors are read from the actual generated workbook fills, so the hub mirrors the saved `.xlsx` without needing a PNG or SVG conversion. Saving is blocked until that exact draft fingerprint has been previewed and explicitly confirmed. A successful save atomically creates:

```text
experiment_data/<YYMMDD_family_rN>/
├── raw_data/
├── template.xlsx
├── plate_setup.xlsx
├── master_config.yaml
└── gen_template_info.yaml
```

New families begin with the reference master configuration. Cloned families inherit the source configuration, with `data_file` updated to the new run workbook name. The original desktop designer remains under the Set Up panel's legacy accordion for behavior comparison and workflows not yet moved into the hub.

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
- `functions/main_hub/integrated_setup.py` owns setup naming, replicate selection, immutable well-layout updates, cloning, workbook generation and preview parsing, and atomic run-folder creation.
- `functions/main_hub/plate_widget.py`, `plate_widget.js`, and `plate_widget.css` implement the color-aware pointer-drag well selector and synchronize its selection with Marimo.
- `functions/main_hub/config_builder.py` owns step-template discovery, config assembly, validation, rendering, and atomic replacement.
- `tests/test_integrated_setup.py` tests naming, cloning, well editing, single/block clipboard behavior, workbook preview contents and styles, and safe folder creation.
- `tests/test_main_hub.py` tests the controller, config builder, and stable presence of the integrated UI controls without launching the GUI or processing real experiments.

Commands are constructed as argument vectors rather than shell strings. The controller accepts only explicitly selected run folders and known repository entry points.

## Current Limits

- The setup YAML editor creates or replaces the original run configuration. Reusing it to modify an existing run, launch a selective plotting rerun, and refresh the result hub remains a later workflow.
- Field-level schema forms with dedicated boolean, numeric, color, font, and path controls—as well as inline descriptions and permitted values—remain a later layer over the raw YAML editor.
- Pipeline work runs synchronously in the active Marimo session; the full captured log appears when the command completes.
- The experiment list must be refreshed after an external GUI creates a folder or after a pipeline changes a run.
- Selective stage reruns, background queues, and cancellation remain later iterations.
