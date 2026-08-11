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

The integrated setup supports three starting points:

- Start a new family by entering a `YYMMDD` run date, family name, plate format, plate count, and default plate type.
- Clone any discovered run that has `gen_template_info.yaml`; the new draft inherits its plate format, plate types, complete well layout, and `master_config.yaml`.
- Edit a current run that has both `gen_template_info.yaml` and `master_config.yaml`; the saved layout and configuration are loaded into one in-place editing draft.

The new-family and clone paths inspect all discovered run names for the selected family and automatically assign the next replicate number, even when the earlier replicates use different dates or suffixes.

Before assigning wells, the setup workspace provides an editable **Experimental condition plan** with these columns: Condition, Reporter, Selection, Inducer 1, Inducer 1 Concentration, Inducer 2, Inducer 2 Concentration, and Note. This table is a brainstorming surface and visual reference only. It does not populate or replace the well-level Plate layout, `plate_setup.xlsx`, `plate_layout.csv`, or any downstream processing input.

The draft can be downloaded as Markdown or CSV at any time. When a non-empty plan is present at save time, the hub also records it in the run's canonical Obsidian note under `## Condition plan`, immediately before `## Plate setup`. The generated block can be updated by saving the setup again without disturbing user-authored text outside its markers. An empty plan leaves the note unchanged.

Every successful new or edited setup save also normalizes the authoritative `plate_setup.xlsx` into `plate_layout.csv`, records both file hashes in the note frontmatter, and refreshes the generated Markdown summary between the Plate setup markers. The normalizer honors the configured 6-, 12-, 24-, 48-, or 96-well geometry even though the reference workbook contains a 96-well grid. This generated summary remains independent of the brainstorming Condition plan.

After creating a draft, click one well or hold the mouse button while dragging across a rectangular region in the plate grid. Window-level mouse tracking keeps the selection active while crossing well boundaries. Control-click or Command-click adds another region to the current selection. Selecting one well loads its current values into the editor; selecting multiple wells loads values shared by every selected well and leaves mixed fields blank.

The value editor remains to the right of the horizontally scrollable plate, so the fields stay visible while moving across wells. On narrower screens the editor keeps a protected width while the plate contracts into its own horizontal scrolling region. The plate can be moved with its scrollbar or by using the mouse wheel while hovering over it. Every field has an unlabeled checkbox flush against its input, and the full-width **Check All** control selects every field at once. Unchecked fields remain unchanged.

Condition, reporter, selection, two parameter/value/unit sets, within-plate replicate, control, and reference fields are available. The blank preset matches the desktop designer's standard blank-well values. Plate type can be changed independently for every plate. Selection values also color the live grid.

Plates can be added to or removed from any active draft:

- **Add plate** appends a blank plate using the selected plate type, up to eight total plates.
- **Remove selected plate** deletes the active plate and its unsaved layout data; later plates are renumbered while their plate types and well records are preserved.
- The plate selector moves to the newly added plate or the nearest retained plate after removal.

The editor has an internal clipboard modeled on `gen_template.py`:

- Copying one well and selecting several destinations pastes the same complete well record into every destination.
- Copying several wells preserves their relative row and column offsets. Select one destination anchor to paste the block.
- A block paste is rejected before changing the draft when it would extend outside the plate.
- Copy and paste are invoked with Control/Command+C and Control/Command+V while focus is in the plate grid; separate clipboard buttons are not required.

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

Edit mode loads the current `master_config.yaml` into a YAML editor and validates syntax, stage order, workbook naming, parameter types, and referenced Python modules/functions before saving. An in-place save requires a current workbook preview, the review checkbox, and the exact run name typed into the overwrite field. Only `template.xlsx`, `plate_setup.xlsx`, `master_config.yaml`, and `gen_template_info.yaml` are replaced. The hub preserves `raw_data/`, `results/`, plots, reports, analysis artifacts, and every other run-local file. Previous setup files are copied to a timestamped `setup_backups/` folder before replacement.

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

The match uses the run's leading `YYMMDD` date. The selected primary file is copied to `raw_data/<run-folder-name>.xlsx`; a selected secondary file keeps its original filename. Existing same-named raw files are replaced only after the confirmation control is checked and the queued worker begins its attempt.

When Import is in the selected plan, a selected date-matched Drive workbook counts as a pending raw input during Main Hub preflight. This lets a run such as `260811_mag_test_r4` queue Import without a workbook already present in `raw_data/`; the worker copies the selected Drive workbook immediately before `master_main.py` starts and the pipeline then performs its normal on-disk validation.

For importers that prompt for two source roles, the hub converts the selected primary and secondary files into the numbered terminal responses expected by the importer. It then calls:

```shell
python master_main.py --folder <selected-run>
```

The Process panel also supports dependency-aware selective execution:

- **Recommended rerun** compares the current configuration and raw/template file signatures with the last successful stage state, then selects only stale stages and their real downstream consumers.
- **Selected stage + downstream** starts at the chosen changed stage. Import changes rerun everything; transform changes rerun transform, analysis, plotting, and reporting; analysis changes rerun analysis and reporting; plotting changes rerun plotting and reporting.
- **Selected stage only** runs exactly Import, Transform, Analysis, Plotting, or Reporting.

Import and Transform persist their successful in-memory payloads under `results/.pipeline_cache/`. Their stage fingerprints, completion signatures, and artifact lists are stored in `results/.pipeline_state.json`. Both paths are hidden from the results hub. Transform requires a current Import cache; Analysis and Plotting require a current Transform cache. A blocked plan explains the missing or stale prerequisite and disables its run button. Reporting remains artifact-driven and can be run by itself.

The equivalent selective command is:

```shell
python master_main.py --folder <selected-run> \
  --stages plotting reporting
```

Changing only plotting parameters therefore recommends Plotting → Reporting and leaves the successful Import and Transform completion records and caches unchanged.

Submitting a plan creates a persistent background job instead of blocking the Marimo session. Job records and immutable attempt logs live under the ignored repository-local `.main_hub_jobs/` folder. The scheduler:

- Runs up to two different experiment runs concurrently.
- Keeps extra attempts queued.
- Serializes attempts for the same run so they cannot compete for one run folder.
- Defers Drive-source copying until the owning worker starts, preserving each attempt's selected source roles without letting a later queued import overwrite an active attempt's inputs.
- Restarts automatically when a new job is queued and reconciles workers that exit without writing a terminal state.
- Keeps the queue, attempt status, stage events, and logs available after the hub closes or restarts.

`master_main.py` writes machine-readable `pipeline_started`, `stage_started`, `stage_completed`, and `pipeline_completed` events alongside normal console output. The worker uses these events to update the queue's current stage, completed stages, and percentage. The Process panel refreshes the queue automatically, can filter by status, and searches attempt metadata plus complete console logs.

Queued jobs can be canceled immediately. Running jobs receive a process-group termination signal so both the worker and active pipeline child stop; the run lock is released during worker cleanup. Every attempt keeps its own log regardless of success, failure, or cancellation. `results/main_hub_pipeline.log` remains the latest per-run pipeline log, while `.main_hub_jobs/<attempt>.log` is the durable attempt history.

When enabled, jobs lasting at least 60 seconds send a macOS notification after success, failure, or cancellation. Notification failure does not change the pipeline result.

### Browse Results

The hub discovers run status, raw workbook count, importer, plate setup, and report availability across `experiment_data/`. Browse Results is an interactive workspace with stable sub-tabs for the current run hub, graph reruns, version comparison/restoration, and the experiment list. A selected run can:

- Open `results/experiment_hub.html`.
- Reveal its experiment folder.
- Regenerate only the artifact-driven report.

Report-only output is written to `results/main_hub_report.log`.

The **Run hub** tab reads the existing `experiment_hub.html` and displays it inside Marimo. Local image and indexed PDF-page references are converted to Marimo-managed asset URLs while the standalone file keeps its original relative links. Embedded asset rewriting accepts both `./@file/...` and `/@file/...` forms so plot URLs are not accidentally prefixed twice and shown as missing. During embedding, older unnumbered plot-card captions are normalized from their numeric plot key to `(n) Title`; the embedded-report format version participates in the revision key so a UI-format correction invalidates stale cached HTML even when the report file itself has not changed. The embedded report is otherwise rebuilt only when its file revision changes, so the two-second background-job poll does not reset its filters or scroll position. A successful Reporting stage updates the revision and refreshes the displayed report automatically.

The Run hub lists both stable graph identities recorded in `results/**/plot_index.json` and existing SVGs from older runs that predate an index. Every plot card starts with its visible plot number in `(n)` form. Indexed plots use their PDF page, numbered legacy filenames reuse their prefix, and unnumbered legacy SVGs receive the next available browsing number. Reporting extracts each indexed page into a low-resolution JPEG under a hidden `.plot_previews/` cache. Both the card and **Open full size** use that single-plot image, while the gallery-level PDF link opens the complete source document. Each card places **Download SVG** across from **Open full size**. The button returns an existing file immediately; for an indexed page that has no SVG yet, it routes the request to the index's producer and saves only the requested file under that index's SVG folder. Luminescence export uses its targeted renderer, curve-fit export uses the persisted `plot_input` and `fit_results` sheets, and bar, line, MIC, and CFU modules use the shared indexed plotting helper with PDF output suppressed during the requested SVG rerender. Existing analysis SVGs outside indexed folders remain downloadable from their corresponding cards as well. Download responses do not rebuild the embedded report, so its plot search, filters, density, collapsed sections, and scroll position remain unchanged. Routine plotting therefore needs only compact multipage PDFs plus plot indexes and disposable preview images, while legacy runs remain downloadable without a rerun.

The **Rerun graphs** tab exposes only the selected run's `plotting.params` mapping. The draft must preserve `plotting.file` and `plotting.params.module_type`; the resulting full configuration is validated and shown as a diff. A rerun is enabled only when the Transform cache needed by selective Plotting is current. The rerun plan refreshes with the background job queue, so a Transform cache produced during the same Main Hub session immediately unblocks Plotting → Reporting. Submitting the draft queues Plotting → Reporting, regenerating the complete graph set while preserving Import and Transform.

Interactive plotting changes are transactional:

1. The worker snapshots the current `master_config.yaml`, complete visible PDF/PNG/SVG set, plot index, report, manifest, and pipeline state under `results/.plot_versions/before-<job-id>/`.
2. Artifacts recorded as owned by the previous successful Plotting stage are removed, preventing an old output stem or obsolete graph from remaining in the refreshed report.
3. The worker applies the queued configuration atomically and runs Plotting → Reporting.
4. Failure or cancellation restores the snapshot automatically. Success retains the snapshot as the previous version.

The **Compare & restore** tab matches current and historical SVGs by filename after removing the numeric page prefix. It labels graphs as Added, Removed, Changed, or Unchanged and displays the selected pair side by side. The saved-version and graph dropdown values are consumed in downstream reactive cells, so changing either selector refreshes the title and both Current/Previous images together. Restoring a version is also a background job: the current state is snapshotted first, the selected configuration and exact graph set are restored, Reporting is regenerated, and the internal run hub refreshes. The restore confirmation and queue button live in separate reactive cells so the button can safely depend on the checkbox value. A failed restore rolls back to the pre-restore snapshot.

The workflow tabs are created as a stable navigation control independently from the reactive panel contents. The selected tab owns its value while Process or Browse panels rebuild beneath it, so changing run selectors, source roles, confirmations, table controls, or other fields does not return the user to Setup.

## Code Boundary

- `main_hub.py` contains Marimo components and reactive presentation state.
- `functions/main_hub/controller.py` owns filesystem discovery, source copying, command construction, process execution, locks, logs, and local file opening.
- `functions/main_hub/job_manager.py` owns durable job records, enqueue/search/cancel operations, scheduler launch, and dead-worker reconciliation.
- `functions/main_hub/job_worker.py` owns the two-worker scheduler, same-run serialization, stage-event consumption, process-group cancellation cleanup, and completion notifications.
- `functions/main_hub/plot_workspace.py` owns plotting-only drafts, embedded-report asset rewriting, indexed one-graph SVG generation, graph snapshots, comparison matching, and restoration.
- `functions/pipeline_stages.py` owns stage dependencies, fingerprints, cache/state persistence, readiness inspection, recommended reruns, and execution-plan validation.
- `functions/main_hub/integrated_setup.py` owns setup naming, replicate selection, immutable well-layout and plate-count updates, canonical selected-well editor data, cloning/edit loading, workbook generation and preview parsing, atomic run-folder creation, and guarded in-place setup replacement.
- `functions/main_hub/setup_actions.py` defines typed plate-type, clear-well, and apply-values requests and applies one request to an immutable setup draft. It returns the updated draft, retained selection, and user-facing result message without reading widgets or mutating notebook state.
- `functions/main_hub/setup_actions.py` also owns keyboard clipboard validation and copy/paste results; nonce tracking and Marimo state setters remain in the notebook.
- `functions/main_hub/setup_session.py` validates and prepares setup initialization, plate-count changes, and save specifications. It does not own notebook state setters, spinners, or filesystem writes.
- `functions/main_hub/pipeline_submission.py` validates the selected run, confirmation, pipeline readiness, source roles, and Drive-versus-raw copy policy before a job is enqueued.
- `functions/main_hub/plate_widget.py`, `plate_widget.js`, and `plate_widget.css` implement the color-aware pointer-drag well selector and synchronize its selection with Marimo.
- `functions/main_hub/run_hub_widget.py` and `run_hub_widget.js` embed the run report, add one SVG-download action to each eligible plot card, and bridge an on-demand file response back to that card without replacing the report iframe.
- `functions/main_hub/config_builder.py` owns step-template discovery, config assembly, validation, rendering, and atomic replacement.
- `functions/main_hub/views/config.py` renders Master Configuration module selections, YAML validation issues, selected-module tables, and write feedback from explicit immutable state/control objects. Selector values, draft parsing, confirmation state, and atomic writes remain notebook and service responsibilities.
- `functions/main_hub/views/setup.py` renders setup identity, plate-layout editing, workbook previews, configuration validation, and save feedback from three immutable state/control groups. Draft creation, plate and well mutations, preview generation, configuration parsing, and filesystem writes remain explicit notebook and service responsibilities.
- `functions/main_hub/views/setup_fields.py` creates the cohesive selected-well preset, twelve field inputs, and apply/clear controls from canonical values and configured dropdown options. The notebook exposes the resulting widget mapping and action buttons as explicit reactive outputs.
- `functions/main_hub/views/setup_start.py`, `setup_plate.py`, and `setup_review.py` create cohesive widget groups for setup-source selection, plate selection/editing, and guarded preview/save controls.
- `functions/main_hub/views/process.py` renders pipeline readiness, source-selection context, queue feedback, background-job tables, selected-attempt details, and Process-workspace composition from explicit immutable state/control objects. Enqueue, cancel, refresh, and selection state remain notebook responsibilities.
- `functions/main_hub/views/process_controls.py` creates source-role, execution-scope, and selected-job controls while accepting notebook-owned callbacks explicitly.
- `functions/main_hub/views/results.py` renders the run hub, plotting rerun, version comparison, run list, and results-workspace composition from explicit immutable state/control objects. It performs no filesystem, process, job, or notebook-state mutations.
- `functions/main_hub/views/embedded_report.py` virtualizes run-report image URLs and returns the cached report state consumed by the notebook.
- `functions/main_hub/views/common.py` contains shared stateless presentation helpers such as captured-command feedback.
- `tests/test_integrated_setup.py` tests naming, cloning, edit loading, plate resizing, well editing, single/block clipboard behavior, workbook preview contents and styles, safe folder creation, and artifact-preserving in-place replacement.
- `tests/test_setup_actions.py` tests typed layout-action validation, blank/custom field application, replicate conversion, plate-type changes, clearing, selected-well retention, and missing draft/selection errors.
- `tests/test_setup_session.py` tests new/clone/edit initialization, plate resizing, and guarded save specifications.
- `tests/test_pipeline_submission.py` tests stage/source validation and Drive-versus-existing-raw copy behavior.
- `tests/test_main_hub.py` tests the controller, config builder, stable presence of the integrated UI controls, narrow workflow-panel composition, and reactive comparison-selector wiring without launching the GUI or processing real experiments.
- `tests/test_main_hub_config_views.py` tests Master Configuration presentation, including missing and invalid drafts, error precedence, selected modules, successful writes with backups, unchanged writes, and write failures.
- `tests/test_main_hub_setup_views.py` tests setup presentation through its public state/control interface, including new, clone, edit, plate selection, clipboard, invalid-configuration, workbook-preview, save-result, and preview-cell-style states.
- `tests/test_main_hub_setup_fields.py` tests selected-well widget initialization, custom dropdown-value preservation, replicate normalization, and disabled states without a draft.
- `tests/test_main_hub_control_factories.py` tests process, selected-job, setup-start, plate-selector, plate-grid, and setup-review widget factories.
- `tests/test_main_hub_embedded_report.py` tests image virtualization, retained Marimo assets, and error-state conversion.
- `tests/test_main_hub_process_views.py` tests pipeline and job renderers through their public state/control interfaces, including missing plans, import sources, queued attempts, empty queues, cancellation errors, stage labels, and workspace composition.
- `tests/test_main_hub_views.py` tests results renderers through their public state/control interfaces, including error, empty, changed-draft, queued-attempt, and active-tab states.
- `tests/test_plot_workspace.py` tests plotting-only configuration edits, report embedding and asset-path normalization, stage-owned artifact cleanup, version comparison, and exact restoration.

Commands are constructed as argument vectors rather than shell strings. The controller accepts only explicitly selected run folders and known repository entry points.

## Current Limits

- Edit mode updates an existing run's layout and configuration, but saving does not yet automatically switch to Process, launch the recommended selective rerun, or refresh the result hub.
- Field-level schema forms with dedicated boolean, numeric, color, font, and path controls—as well as inline descriptions and permitted values—remain a later layer over the raw YAML editor.
- The experiment list must be refreshed after an external GUI creates a folder or after a pipeline changes a run.
- The queue currently allows two concurrent runs and does not yet expose a user-adjustable worker limit or job priority ordering.
- Plot versions copy the complete visible graph set for reliable rollback. Large graph collections therefore consume additional run-local disk space on every interactive rerun.
- The comparison view matches semantic SVG filenames that have actually been exported; PDF-indexed pages without an SVG are not yet rendered side by side or compared at the pixel level.
