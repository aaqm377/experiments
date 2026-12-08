# Experiment Main Hub

`main_hub.py` is the local interactive entry point for beginning or resuming an experiment workflow. Its integrated setup reproduces the core data model and workbook output of `gen_template.py`; the desktop designer remains available as a fallback. Processing still runs through `master_main.py`; Run Hub reads persisted artifacts natively, while the run-local HTML report remains an optional portable export.

## Experiment–Library association feasibility

Read-only workspace audit, 2026-12-03. Main Hub can support condition-level
links between runs, plasmids, and strains using the current run and Library
artifacts. The work requires reviewed identity mappings and two changes to
how the app stores and indexes links.

| Current evidence | Audit result |
| --- | --- |
| Experiment records | All 72 documented runs have a normalized plate layout. There are 3,790 occupied well rows. Only 28 of those runs have a saved Conditions plan. The two other directories returned by workspace discovery have no run-local record. |
| Layout provenance | The occupied wells include 2,399 structured rows, 1,301 workbook-text rows, and 90 reconciled rows. Of the total, 1,208 have leftover unparsed text. The saved workbook and layout hashes matched their recorded hashes where present. |
| Condition identity | Grouping occupied wells per run by condition, reporter, selection, parameters, control, and reference gives 766 nonblank groups with a condition or reporter label. A conservative match to exact Library names or IDs found 29 fully matched groups and 7 partial matches. The other 730 had no exact plasmid or strain match. Another 120 occupied groups had neither label and 60 were classified as blanks. Groups combine replicates and retain the source plate and wells for review. |
| Library identity | The Library graph contains 45 plasmids, of which 37 have a pAQM code and an assembly link. The other 8 come from the map index without pAQM codes. Of 81 strains, 53 have a fully resolved, nonempty plasmid set, 21 have unresolved plasmid references, and 7 have no populated plasmid field. |

### Catalog and matching order

1. **Document the plasmid catalog.** Record each plasmid's stable ID,
   canonical name, known aliases, and source evidence. Reconcile unnumbered
   map-index entries with the catalog before adding new records. Discover
   external plasmid candidates from the strain catalog and Plate Setup
   condition and reporter labels. Verify candidate identities against
   source evidence before assigning `pAQMXXXE` codes. Order external codes
   by earliest documented experimental use of the exact plasmid. For
   external plasmids confirmed to have no experimental use, continue the
   existing ID sequence in order of their strain's freezer storage date.
   Use the saved strain code to break ties on the same date. Record the
   date source and keep previously assigned IDs.
   Include an assembly link when
   one exists. Library Hub validates and resolves the `E` suffix and supports
   standalone external plasmid records.
2. **Match strains to cataloged plasmids.** Resolve the plasmid entries on
   each strain against the reviewed catalog and retain the recorded host.
   Treat an explicit `none` in the plasmid field as a host-only strain.
   Flag ambiguous or incomplete matches for review.
3. **Match experiment conditions.** Use **Plate Setup** and its normalized
   well rows. Group the recorded condition, reporter, selection, controls,
   and parameter values and units across replicates. Retain plate roles and
   well coordinates. Use run notes to resolve shorthand, scope aliases to
   the run or family where needed, and flag links for review when the layout
   changes. Link an existing strain when the run identifies the stock or
   the known host and complete plasmid set uniquely match a reviewed
   record. Use `sAQMXXXU` for an unsaved strain with its recorded host and
   full plasmid set. This includes combinations used in experiments as well
   as strains that could not be saved and have no documented use. Keep these
   records in Main Hub with blank Box and Position fields, outside the
   freezer-sheet sync.
4. **Order new unsaved strain IDs.** Assign `sAQMXXXU` in a separate sequence
   by first documented use of the confirmed strain. Use the complete host and
   plasmid set and distinguish stocks when the record supports it. Reuse the
   ID on repeat use. Undated strains have no position in the chronological
   sequence. Preserve existing saved strain IDs.

### Record Completion and search

- Store one strain reference per confirmed condition group, with its wells,
  treatment, and evidence. Use either a stored `sAQMXXX` strain ID or an
  unsaved `sAQMXXXU` strain ID. Persist plasmid membership on the strain.
  Derive plasmid usage and reverse links through strain membership. Match the
  plasmid and treatment within the same condition group for searches such as
  `pBbS5a-RM-Cre; IPTG`. Support numeric filters such as `IPTG > 0` separately.
- Add **Strain associations** to Record Completion as a
  per-condition review task, available even when a run is awaiting curated
  figures. Give reviewers a way to confirm suggested links, flag uncertain
  identities, record an unregistered strain, or mark a blank or other
  well without an applicable strain. Resolve missing external plasmid
  records in the Library when completing the strain's composition.
  Record Completion groups companion notes today. Association review still
  needs the physical run and well provenance behind each condition.

A pilot should cover an older workbook-text run and a newer run with
structured plate data. Verify a single-plasmid condition, an external
plasmid, a multi-plasmid combination, and positive and zero treatment
levels before applying reviewed mappings across all runs.

The historical review stores run-local `strain_associations.json` files
with plate and worksheet coordinates, condition values, and review evidence.
In **Run Hub → Record Completion**, the **Strain associations to review**
filter lists experimental conditions awaiting confirmation. The app checks
the saved workbook and normalized layout hashes before displaying the proposed
associations. Confirmed links and decisions that a well has no strain are
stored in the same run-local files.

### Output refresh before association review

Use the stage fingerprints and current on-disk raw workbooks to determine
which runs need a refresh. Older runs without a successful stage record need
a baseline run. Preflight the current importer as well as the fingerprints.
A run with a single layout uses it as the Readout. Confirm historical
Readout assignments for multi-layout runs and resolve raw plate mismatches
before rerunning. Keep runs awaiting their first raw workbooks out of a historical
refresh.

Run the configured pipeline in isolated run copies before replacing generated
outputs. `master_main.py` invokes research-record maintenance before running
the selected stages, and Plotting regenerates canonical figure files. Check
the output diff and move only pipeline-owned files. Preserve run Markdown,
inputs, curated evidence and its manifests, manually saved figures, and
immutable saved plot versions. Snapshot any canonical figures before replacing
their generated copies. When a record points directly to a generated figure,
keep its referenced version available with its original bytes.

## Launch

Clone the standalone native Mac app into the sibling directory from your
Experiments checkout.

```sh
git clone https://github.com/aaqm377/Main-Hub-app.git ../main-hub
```

Run `bash build.sh` in `../main-hub/` on Apple Silicon with the Xcode tools
installed, then open `.build/Main Hub.app`. Select the experiments workspace
containing its locked Pixi hub environment. Run `bash test.sh` in the
`main-hub` checkout for the native app's bridge tests.

For desktop UI checks, quit the existing test app and run
`bash build-check.sh` in the native checkout. Reopen
`~/Applications/Main Hub Check.app`. The build refreshes that signed bundle
in place, with the same bundle ID and its dedicated test workspace.
The Mac app opens to **Home** with buttons for **Experiment Hub**,
**Run Hub**, **Study Hub**, **Plasmid Hub**, and **Library Hub**. Open a hub to reveal the left
sidebar, which highlights the active hub and links back to Home. Workspace
search and the shared experiment selector stay at the top of the main pane.
Experiment Hub has a lifecycle strip above **Set up a new run** and **Process a
run**. Setup stages stay to the left of their scrollable content. Plot editing
keeps its controls on the left and the preview on the right. The preview header
can hide or show the settings panel. The window toolbar opens workspaces.
Swift provides the plot editor controls, WebKit displays the preview, and a
long-lived Python helper uses the existing plot services without loading
Marimo. The native editor exposes the shared plot settings across Conditions,
Appearance, Axes, Title & legend, Light schedule, Figure, and Transfer &
advanced. It supports condition presets, gradients, batch appearance,
individual condition styles, scoped resets, undo and redo, portable overrides,
and saving and reopening compatible plot iterations. The preview redraws
automatically after edits. Invalid input leaves the last valid image visible
and saving stays unavailable until the current edits render successfully.
The advanced plot controls use native forms
and accept the same style and JSON values as the shared Python service.
The native Study Hub browses dossiers, authored family studies, and family
synthesis snapshots in a formatted Markdown viewer, opens their source files,
and links to their runs.
The native Plasmid Hub browses
the existing map index, fits the diagram to the full preview pane, and offers
zoom controls and links to the original SVG and resources.
Library Hub imports the freezer workbook, tracks catalog records and their
lineage, and exports Excel-ready rows. Its local database lives under
`.main_hub_library/` in the selected experiments workspace.
The native Experiment Hub can create, clone, edit, and rename runs. Its plate
grid supports rectangular and additive selection, block copy and paste, plate
management, and replicate annotations. Condition plans can be saved to the
draft for use as a plate reference and exported as Markdown or CSV. The
configuration tools validate drafts and support a standalone configuration
write for the selected run. Review & save shows the generated workbook, and
successful setup saves select the run and open Process. The Qt plate designer
is available under **Additional tools** when the Pixi GUI environment is
installed.

Process supports recommended and selective pipeline plans, workbook role
selection, stage readiness, confirmed queue submission, searchable and
filterable attempt history, cancellation, and live logs. The lifecycle offers
a handoff to Run Hub when the report becomes available.
Run Hub also browses run summaries, searchable workbook tables, the color-coded
plate setup, configuration, manifests, and run files. It can generate and open
the existing portable report format.

The Mac app's **Run Hub → Experiment Record** edits the selected run's
canonical Markdown. Use **Narrative**, **Research entries**, and **Curated
evidence** to edit prose, add or remove structured entries, and create or
cite immutable `FNN` figures. **Review Changes** shows the Markdown diff and
the record validation results before confirmation. The right pane shows the
formatted record as you type, including tables and curated figures. Figure
curation refreshes the preview without discarding narrative or entry drafts.
Use **Reload Record**
to resolve a conflict with a note or evidence manifest edited outside the app.

Native parity is still in progress. The Marimo version provides the remaining
workflows while the desktop versions are built:

- Run Hub still needs interactive curve fitting, the complete plot gallery
  and export controls, and the graph rerun,
  data recomputation, and version comparison and restore screens.
- Study Hub still needs authored study creation, editing and source refresh.

The Marimo and AnyWidget controls run in the notebook frontend. Their native
counterparts use SwiftUI while calling the same Python services. Python and
the locked Pixi workspace remain runtime dependencies.

The shell helper starts Marimo through the locked Pixi `hub` environment:

```shell
main-hub
```

The equivalent repository command is:

```shell
pixi run -e hub --locked main-hub
```

The main hub is pinned to Marimo `0.23.14` and AnyWidget `0.11.0`. Pixi
creates or refreshes its repository-local environment as needed; `--locked`
ensures it agrees with the committed lockfile. The optional legacy
`gen_template.py` designer is launched by the hub through the locked Pixi
`gui` environment.

```shell
pixi run -e gui --locked genplate
```

## Workspace Navigation

Main Hub is one continuous Marimo workspace, not a launcher for separate
browser applications. It currently has four top-level hubs:

- **Experiment Hub** contains the established run setup and processing tools.
- **Run Hub** contains the established results browser, plot reruns, and plot
  version comparison/restoration tools.
- **Study Hub** browses the existing Stage 9 family dossiers without opening a
  separate application and creates or edits family-scoped study records.
- **Plasmid Hub** browses the SVGs listed in the Plasmid Map Index, grouped by
  its categories, with search, category filtering, and a refresh control. The
  diagram opens at full size in a browser tab. Each card includes its indexed
  assembly record, render report, GenBank source, and official references when available. The
  index and SVGs are read from `../Diagrams/Plasmids/skill-planning/outputs/generated-maps/`;
  the hub creates no persistent duplicate diagrams. The index must be refreshed
  by the plasmid-map workflow when its membership changes.

`functions/main_hub/workspace.py` keeps this navigation framework-free through
typed `HubName` and `WorkspaceRoute` values. The notebook owns the tab widgets
and derives the active route visibly in a reactive cell; later feature-to-
feature navigation will pass these routes instead of importing another hub's
view or widget state.

### Workspace search

The collapsible **Search all workspace records** control sits above the active
hub. It searches run identifiers, dates, statuses, importers, raw-workbook
names, family identifiers, dossier content, and the authored text of existing
family studies. Results are read-only navigation targets: opening a **Run**
selects it in Run Hub, while opening a **Family dossier** or **Family study**
selects its family in Study Hub. Search never starts a pipeline, opens a second
application, or edits records.

Family-study results include whether their recorded Stage 9 source context is
current or stale, so the search result itself preserves an important
provenance signal. The current all-token search is intentionally explicit and
deterministic; richer tag, condition, reporter, and parameter indexing remains
later Stage 7 work.

## Experiment Hub

Experiment Hub is a controlled setup-to-review loop, rather than two unrelated
screens. Its lifecycle strip reflects the selected run's persisted setup
artifacts, raw-workbook count, current dependency-aware processing plan, and
report availability. Saving a new, cloned, or edited setup refreshes the run
catalog, selects that saved run, and moves directly to **Process a run**. The
Process workspace can return to this lifecycle view at any time; once
Reporting succeeds, **Review results in Run Hub** opens the same selected run
without a separate browser application. Background-job status updates change
the lifecycle from Process to Review automatically without rebuilding the
catalog.

### Set Up a New Run

Setup is organized into **Start**, **Conditions**, **Plate layout**,
**Configuration**, and **Review & save** stages. The stage selector is separate
from the draft controls, so navigating keeps the existing draft and entered
values. The lifecycle strip shows each run stage and its status; expandable
details retain the underlying explanation and available navigation actions.
Draft, preview and setup errors remain visible above the active setup stage.
Review & save lists the draft, current-preview fingerprint, review confirmation,
and applicable configuration/overwrite requirements. Save independently
revalidates the actual draft and remains the final authority.

For a new-family draft, the YAML builder is in **Configuration**, before the
workbook preview and final **Save Experiment Setup** in **Review & save**. It
targets the unsaved draft's run name and plate geometry rather than the selected
existing run. Choose modules and edit their YAML parameters before saving;
invalid YAML blocks the save. The final action atomically saves the layout and
validated `master_config.yaml` together, then selects the saved run and opens
**Process a run**. The standalone YAML-write controls are hidden for new drafts;
clone and in-place edit configuration behavior is unchanged.

The integrated setup supports three starting points:

- Start a new family by entering a `YYMMDD` run date, family name, plate format, plate count, and default plate type.
- Clone any discovered run that has `gen_template_info.yaml`; the new draft inherits its plate format, plate types, complete well layout, and `master_config.yaml`.
- Edit a current run that has both `gen_template_info.yaml` and `master_config.yaml`; the saved layout and configuration are loaded into one in-place editing draft.

The new-family and clone paths inspect all discovered run names for the selected family and automatically assign the next replicate number, even when the earlier replicates use different dates or suffixes.

Before assigning wells, the setup workspace provides an editable **Experimental condition plan** with these columns: Condition, Reporter, Selection, Inducer 1, Inducer 1 Concentration, Inducer 2, Inducer 2 Concentration, and Note. **Save condition plan** retains the filled table in the current setup draft and displays it as a reference above the Plate layout. Saving the full setup writes it into the run's Markdown record. The table is a planning reference only; it does not populate or replace the well-level Plate layout, `plate_setup.xlsx`, `plate_layout.csv`, or any downstream processing input.

In the native app, click a Conditions cell to edit it immediately. **Tab**
and **Shift-Tab** move through cells, **Return** finishes editing, and
**Shift-click** selects a range. The clipboard accepts spreadsheet blocks
while a cell is active.

Setup stages appear in a sticky left-hand button navigation, with the active
stage highlighted. The Conditions stage is optional. Plate layout keeps plate selection and the
current type visible; **Manage plates** contains the add/remove controls, and
**How to select and copy wells** contains the selection and clipboard guide.
The legacy desktop designer is available under **Additional tools** below the
setup stage. After loading a saved run for editing, its rename controls appear
directly in the **Start** stage.

Markdown and CSV downloads appear once the plan has at least one filled row. When a non-empty plan is present at save time, the hub also records it in the run's canonical Obsidian note under `## Condition plan`, immediately before `## Plate setup`. Clone and edit initialization reloads that generated block into the table, so the plan is durable alongside the layout. The generated block can be updated by saving the setup again without disturbing user-authored text outside its markers. An empty plan leaves the note unchanged.

Every successful new or edited setup save also normalizes the authoritative `plate_setup.xlsx` into `plate_layout.csv`, records both file hashes in the note frontmatter, and refreshes the generated Markdown summary between the Plate setup markers. The normalizer honors the configured 6-, 12-, 24-, 48-, or 96-well geometry even though the reference workbook contains a 96-well grid. This generated summary remains independent of the brainstorming Condition plan.

After creating a draft, click one well or hold the mouse button while dragging across a rectangular region in the plate grid. Window-level mouse tracking keeps the selection active while crossing well boundaries. Control-click or Command-click adds another region to the current selection. Selecting one well loads its current values into the editor; selecting multiple wells loads values shared by every selected well and leaves mixed fields blank.

The value editor remains to the right of the horizontally scrollable plate, so the fields stay visible while moving across wells. On narrower screens the editor keeps a protected width while the plate contracts into its own horizontal scrolling region. The plate can be moved with its scrollbar or by using the mouse wheel while hovering over it. Every field has an unlabeled checkbox flush against its input. Side-by-side **Check All** and **Uncheck All** controls select or deselect every field checkbox; they do not change field values or selected wells. Both controls are disabled until a draft is available. Unchecked fields remain unchanged.

Condition, reporter, selection, two parameter/value/unit sets, within-plate replicate, control, and reference fields are available. The blank preset matches the desktop designer's standard blank-well values. Plate type can be changed independently for every plate. Selection values also color the live grid.

The editable Plate Layout ends each assigned well's annotation with `RepX`, using its within-plate replicate number (not the run's `_rN` suffix). This applies to new, cloned, and edited drafts. Unassigned replicate fields add no label; the display-only annotation does not modify saved workbook labels or layout data.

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

### Template sheets and reader plates

`template.xlsx` contains a **Plate map** worksheet. It lists each template
worksheet, its layout name in `plate_setup.xlsx`, its role, and its reader
plate number. Reader numbering follows the order of the Readout layouts
and skips Exposure layouts. For example, an Exposure, a Readout, and another
Readout produce this map:

| Template worksheet | Plate layout | Reader plate |
| --- | --- | --- |
| Sheet1 | Exposure #1 | |
| Sheet2 | Readout #1 | 1 |
| Sheet3 | Readout #2 | 2 |

Mark a layout **Readout** if its wells will be measured. The reader importers
use each acquisition's Gen5 `Plate Number` or a numbered worksheet title such
as `Plate 2 - Sheet1`. That number selects the matching Readout layout even if
the reader workbook tabs are reordered. A worksheet with stacked acquisitions
must include a `Plate Number` per acquisition. For custom worksheet names
without a plate number, set `readout_sheet_map` under `data_import.params`
(for example, `{"Export after treatment": 2}`). Exports keep the
`readout_plate` column so wells with the same address stay distinct.

When a setup contains a single layout, the importer treats it as the
Readout even if the saved role is Exposure. Unnumbered acquisitions can use
that layout across multiple worksheets. For setups with multiple layouts,
use the saved roles and mark the measured layouts Readout in Edit Setup.
Explicit raw plate numbers still need a matching readout or an explicit
`readout_sheet_map` entry. Older templates that lack both a Plate map and
recorded roles use the original SheetN convention.

New families begin with the reference master configuration. Cloned families inherit the source configuration, with `data_file` updated to the new run workbook name. The original desktop designer remains under the Set Up panel's legacy accordion for behavior comparison and workflows not yet moved into the hub.

Edit mode loads the current `master_config.yaml` into a YAML editor and validates syntax, stage order, workbook naming, parameter types, and referenced Python modules/functions before saving. An in-place save requires a current workbook preview, the review checkbox, and the exact run name typed into the overwrite field. Only `template.xlsx`, `plate_setup.xlsx`, `master_config.yaml`, and `gen_template_info.yaml` are replaced. The hub preserves `raw_data/`, `results/`, plots, reports, analysis artifacts, and every other run-local file. Previous setup files are copied to a timestamped `setup_backups/` folder before replacement.

Each deliberate **Save experiment setup** click is consumed before validation or
writing. The button remains stable while drafts/configuration change, and the
post-save catalog refresh cannot reuse that click. A later click can retry a
failed validation or save a new edit. Feedback persists across refreshes, while
the navigation/catalog handoff runs only for the newly handled click.

Unchanged saves leave the canonical setup files, note, and plate CSV untouched
and create no backup. Comparison includes all four setup files and any non-empty
condition-plan update. Workbook comparison ignores ZIP packaging and created/
modified timestamps but preserves sheet data, formulas, formatting, and other
workbook content. YAML text changes are retained as real edits. As before, an
empty condition plan does not remove an existing plan.

After a successful edit or unchanged-save check, history keeps the newest **10
distinct complete setup snapshots**. Each new snapshot includes the prior four
setup files and `condition_plan.json` with the prior normalized condition plan.
Older duplicates and versions beyond the limit are removed only after the save
succeeds; replacement failures restore the original setup and retain recovery
history. Incomplete/corrupt snapshots, symlinks, and unrecognized or manually
augmented history directories are preserved for review. New-run creation and
cloning still refuse to overwrite an existing target.


#### Rename a saved run

Load a run in **Edit a current run**, save any pending layout/YAML edits, then
expand **Rename saved run** below the loaded-draft summary. Enter a new
`YYMMDD_<family>_rN` name, review the metadata preview, type the exact current
name, and check the confirmation before clicking **Rename saved run**.
This separate action operates on persisted files, not unsaved editor changes.
It reloads the renamed run in Edit Run without moving to Process.

The rename updates the folder and record filename, current YAML/CSV identity,
CSV provenance hash, canonical record date/family/replicate/experiment ID,
default title, evidence metadata, live result/report/plot indexes, and related
run-record links. Custom titles remain authored; companion runs retain their
canonical scientific identity. Affected Stage 9 family dossiers and their
index are refreshed while preserving curated interpretation, and Study Hub
reloads them. A family with no remaining canonical runs keeps its curated
dossier with an empty source ledger.

Raw acquisition filenames, scientific workbooks, figures, IF records and
exports, plot iteration SVGs/sidecars/baselines, historical logs, backups, and
immutable Study Hub synthesis versions are not rewritten. Old directory and
record paths remain managed forwarding symlinks, excluded from run discovery.
An existing root-level old-name input workbook gets a new-name forwarding
link. Saved IF records remain valid under their old identities only when
their exact hashes match the rename journal. Existing studies/syntheses may
become stale against the refreshed source ledger; they are never silently
re-synthesized or edited.

Name/date/path checks, case-insensitive and internal-file collision checks,
record/evidence validation, queued/active-job checks, fit/iteration locks, and
stale-preview checks run before writes. Original mutable metadata is backed
up under `experiment_data/.run_rename_backups/<transaction>/`; a failed
transaction restores metadata, dossiers, names, and forwarding links. Do not
rename concurrently with manual filesystem edits or external pipeline tools.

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
The generated YAML editor and selected-module details sit in expandable panels;
validation remains visible next to the pipeline selectors.

### Process a Run

The processing workspace leads with the current execution plan and relevant
source files. **Execution options and stage readiness** expands to reveal the
execution mode, stage selector and readiness table. Attempt filters and history
are under **Filter and browse attempts**; the selected attempt's status and
cancellation controls remain visible, with its detailed log expandable.

The selected run is matched to `.xlsx` files in:

```text
/Users/andres/Library/CloudStorage/GoogleDrive-aaqm@bu.edu/My Drive/Dunlop Lab - aaqm/Data
```

The match uses the run's leading `YYMMDD` date. Every selected workbook keeps its original filename in `raw_data/`, so the Main Hub job log and `master_config.yaml` remain auditable. Existing same-named raw files are replaced only after the confirmation control is checked and the queued worker begins its attempt.

When Import is in the selected plan, a selected date-matched Drive workbook counts as a pending raw input during Main Hub preflight. This lets a run such as `260811_mag_test_r4` queue Import without a workbook already present in `raw_data/`; the worker copies the selected Drive workbook immediately before `master_main.py` starts and the pipeline then performs its normal on-disk validation.

For importers that prompt for two source roles, the hub converts the selected primary and secondary files into the numbered terminal responses expected by the importer. A filename explicitly containing `OD600` or `OD700` is preferred as the primary default; otherwise no two-source default is assigned. The primary source must resolve to `OD600` or `OD700`; a non-OD workbook is rejected with an actionable error. For repeatable two-source runs, set `od_reference_file` and `second_source_file` under `data_import.params` to pin the exact filenames and eliminate the prompt. It then calls:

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

The two-second job-status poll is intentionally isolated from the experiment
catalog. It updates queue/progress-dependent controls without rebuilding the
run selector, selected-run object, or Run Hub editor inputs. The catalog
refreshes only when the user requests it or a successful setup save advances
its explicit revision.

`master_main.py` writes machine-readable `pipeline_started`, `stage_started`, `stage_completed`, and `pipeline_completed` events alongside normal console output. The worker uses these events to update the queue's current stage, completed stages, and percentage. The Process panel refreshes the queue automatically, can filter by status, and searches attempt metadata plus complete console logs.

Queued jobs can be canceled immediately. Running jobs receive a process-group termination signal so both the worker and active pipeline child stop; the run lock is released during worker cleanup. Every attempt keeps its own log regardless of success, failure, or cancellation. `results/main_hub_pipeline.log` remains the latest per-run pipeline log, while `.main_hub_jobs/<attempt>.log` is the durable attempt history.

When enabled, jobs lasting at least 60 seconds send a macOS notification after success, failure, or cancellation. Notification failure does not change the pipeline result.

## Run Hub

The hub discovers run status, raw workbook count, importer, plate setup, and report availability across `experiment_data/`. Run Hub is an interactive workspace with stable sub-tabs for the current run, the experiment record, graph reruns, version comparison/restoration, and the experiment list. A selected run can:

- Inspect its summary, canonical plots, plate setup, workbooks, configuration, manifest, and visible files without loading `experiment_hub.html`.
- Reveal its experiment folder.
- Export or open the optional artifact-driven `results/experiment_hub.html` report.

Report-only output is written to `results/main_hub_report.log`.

The **Run hub** tab is a native Marimo view. `functions/main_hub/run_artifacts.py` reads the same persisted workbooks, plate layout, master configuration, manifest, and run-local files used by portable reporting, but does not write HTML or refresh a manifest. The view presents searchable native tables and collapsible sections for each source. Configuration and manifest rows preserve their dot-path hierarchy in named columns. Plate Setup is a read-only, horizontally scrollable worksheet grid rather than a generic data table: it preserves each well's 180×110 layout, coordinate, annotation, Selection fill color, and readable contrasting text color from the authoritative workbook. The workbook can still be opened when needed.

The **Experiment record** tab edits the selected run's canonical research
record in place. A mirror run is transparently redirected to its canonical
record, with that fact shown in the overview. User-owned narrative sections
are edited in a responsive multiline Markdown-prose field: long lines wrap to
the available panel width, the editor does not grow with typed text, and
longer content scrolls vertically. H/S/O/C/G/D/X/I entries are
edited as labeled forms that can create, update, or remove a complete entry.
The tab lists approved `FNN` evidence from the manifest for reliable citation.
The Curated evidence source and caption controls use a bounded responsive
grid: long source labels stay inside their field, and the fields stack when
the panel is too narrow for two columns. Source labels and paths are retained
in full; this changes presentation only.
Choose either a downloaded `results/svg/...` artifact or an immutable saved
`v1+` iteration from `results/plot_iterations/...` to create the next
`evidence/FNN.svg` snapshot. The hub records a normal source's run, path,
hash, and plot ID; for a saved iteration it also records its output stem, plot
key, baseline, `vN`, source-data fingerprint, configuration/index
fingerprints, saved overrides, and sidecar hash. Both source artifact and the
iteration sidecar are revalidated immediately before the atomic evidence
write. The generated gallery exposes this iteration provenance next to the
snapshot, so a conclusion citing `FNN` always points to the exact reviewed
figure. Conclusion forms provide an `FNN` checklist; selected figures are
written into the conclusion's Evidence field while any non-figure evidence
context is retained, and the manifest's `supports` links are synchronized
during the guarded save. Plate setup, provenance, generated plate summaries,
and generated curated evidence remain read-only outside these dedicated
curation actions. Every change is rendered and validated in memory; the user
reviews a unified diff and explicitly confirms the atomic save.
Concurrent changes made through Obsidian are detected and require a reload.
The generated **Curated evidence** gallery lives beneath `Results` but is not
an editable Results entry: its `FNN` headings remain evidence artifacts, while
the structured Results form exposes only `ONN` observations.
Existing validation warnings are retained visibly but do not block unrelated
record maintenance unless the proposed change introduces a new issue.
An `FNN` reference left behind after a figure is removed is shown only as a
validation issue; it is ignored by the checklist until the record is repaired,
so it cannot prevent the editor from loading.

The native **Canonical plots** section is a browse-first, three-column gallery of stable graph identities recorded in `results/**/plot_index.json` and existing SVGs from older runs that predate an index. Every card starts with a generator-specific browse identifier rather than an ambiguous bare page number: `F` for curve fit, `L` for Lum, `Li` for Line, `B` for Bar, `M` for MIC, `C` for CFU, and `P` for an unclassified legacy producer. The number increments within that generator family, while the output stem and original PDF page remain in the label for provenance. Clicking a card's thumbnail opens that one already available SVG or single-page preview in a separate browser tab, preserving the gallery's scroll position and without creating files; downloading remains the explicit action that creates an SVG. The gallery matches the portable HTML report's combined filters: text search, Plot set, Condition scope, Plot type, Data display, Y-axis scale, and Temporal normalization. These classifications are read from the indexed filename/path and persisted final-data condition metadata; filters only change the visible cards and scope **Build gallery previews** to the currently shown plots. The download returns an existing graph immediately or renders only that indexed page into its declared `results/svg/<output_stem>/` folder; it never bulk-exports the run.

Cards reuse an existing SVG or the same hidden low-resolution `.plot_previews/` JPEG cache used by portable reporting. If a run has no cached images, **Build gallery previews** renders only disposable JPEG page thumbnails from the indexed PDFs; it creates no SVGs and does not modify canonical data, configuration, or PDFs. A completed background Plotting job automatically reloads the current run's plot index, gallery, selected-plot choices, and editable-plot choices, so a replacement PDF can never retain old page titles or retired keys in the current session. **Reload current plots** provides the same recovery action after an external/manual pipeline run. The selected-plot inspector remains available below the gallery when a full-size preview is needed. Luminescence export uses its targeted renderer, curve-fit export uses the persisted `plot_input` and `fit_results` sheets, and bar, line, MIC, and CFU modules use the shared indexed plotting helper with PDF output suppressed during the requested SVG rerender. Existing analysis SVGs outside indexed folders remain selectable and downloadable as well. The gallery uses Marimo's built-in image and responsive layout components; AnyWidget is available in the Hub environment for a future virtualized/custom card implementation, but is not required for the current gallery.

`functions/main_hub/plot_iterations.py` derives canonical `v0` records from
an existing plot index without writing or creating SVGs, and atomically stores
explicitly saved edited `v1+` SVGs plus provenance sidecars under
`results/plot_iterations/`. The visible **Edit a plot** Run Hub tab uses this
service without altering `master_config.yaml`, canonical PDFs, or the regular
SVG-download behavior. Saved iterations are also eligible sources for the
Experiment record curation flow described above; see
[`interactive-plot-iterations.md`](interactive-plot-iterations.md).

The plot editor's **Editor section** selector groups controls into Conditions,
Appearance, Axes, Title & legend, Light schedule, Figure, and Transfer & advanced.
Only the active section is displayed, with the preview alongside it and the
Undo/Redo toolbar and save controls outside the section's scroll area.
Axis fonts sit with their axes, title/legend fonts with their text, and bar-value
fonts with Figure. Bar-only controls are omitted for line plots.

Conditions uses compact visibility rows with appearance swatches and an
**Edit appearance** button. This opens the selected condition in Appearance,
where a collapsed **Plot defaults** group separates plot-wide controls from
individual appearance. Separate native color-picker/HEX inputs, illustrated line/marker choices,
and an independent StdE color replace the combined style string. Shared artists
retain the advanced JSON path; bars disable line/marker changes. Switching
sections or inspected conditions preserves edits without adding history entries.
The inspector displays the full wrapped condition identity, and the empty
condition list remains safe to render.

**Inspect condition appearance** lists only conditions currently selected for
display. Hiding the inspected condition selects another displayed condition;
with none displayed the inspector prompts for a selection. A hidden condition's
Edit appearance button becomes available when it is included again.

The Conditions preset builder first selects a **Preset metadata field**, then
its values. Choices are retained across fields and summarized with the resulting
condition count. Groups combine with OR and always include positive/negative
controls. **Apply presets** applies once; later visibility changes remain
independent and undoable. Merely choosing preset groups changes no plot settings.

Appearance → Plot defaults offers **Gradient by** Parameter 1 or Parameter 2,
with editable light/low and dark/high HEX endpoints. Numeric values determine
intermediate colors; missing or nonnumeric values retain standard colors.
The existing negative/positive control colors seed an editable control-gradient
preset when experimental conditions are displayed. When only controls are
displayed, the selected color palette applies to them instead. Existing saved
gradients retain their original fixed control colors and can be switched to the
automatic control gradient using **Control colors**.

**Apply gradient** replaces existing main-color overrides for displayed,
recognized conditions, so the selected palette takes precedence. Subsequent
individual color edits take precedence again. Hidden conditions, line styles,
markers, bar data-point colors and independently edited StdE colors are
preserved. On a control-only plot, Apply also switches a legacy fixed-control
setting to the automatic mode needed for the selected palette. Apply is one
Undo/Redo action; the saved iteration being edited is never changed.

Appearance → **Batch appearance** has a separate **Conditions to style** selection,
with shortcuts to use the displayed conditions or clear the styling selection.
Check only the properties to change: main color, line style, marker, or StdE color.
Each property reports its current individual setting (or **Mixed**) and supported
target count. Draft values do not affect the plot until **Apply batch appearance**.
Apply validates the complete proposal and restores the ordinary controls in one
Undo/Redo step. Unsupported targets are skipped with a warning; controls change
only when explicitly selected. Visibility and unchecked properties stay unchanged.

Below **Editor section**, **Edited sections** lists groups changed from the
settings opened in this editing session: canonical v0 or the loaded saved edit.
**Reset section** restores only the active group's starting settings. Appearance
also offers **Reset condition appearance** for the inspected condition's main
style and StdE color; plot-wide palettes, other conditions and visibility remain
independent. Resets form one Undo/Redo step and can recover unfinished inputs
without requiring unrelated drafts to validate first. Unchanged scopes disable
their reset button. **Changes from starting settings** above saving reviews
starting/current values, including unapplied override drafts. Its wrapped list
groups settings by section and names conditions with changed color, line style,
marker or StdE color. Opening another
plot or saved edit establishes a fresh reference. Navigation and preset/batch
draft choices are not tracked as visual edits.

Axes offers **Auto / Manual** limits independently for X and Y. Manual exposes
separate minimum/maximum numeric fields, preserving full captured precision.
Auto rescales that axis; returning to Manual within the current editor keeps
the last entered pair (or seeds it from the canonical range). Incomplete or
invalid active bounds retain the last valid preview and disable saving.

Light schedule offers **Explicit intervals / Duty cycle** with the time unit
above all time inputs. Explicit intervals use Start/End rows with **Add interval**
and per-row **Remove** buttons. **Advanced: interval JSON** edits the same value,
so valid JSON immediately populates rows and invalid JSON remains correctable.
Changing hours/minutes keeps the entered numbers; values and units still travel
together in saved edits and copied overrides. Add/Remove and completed endpoint
edits participate in Undo/Redo. These controls do not require new dependencies.

Line width (Appearance → Plot defaults), light-schedule opacity, and X-label
rotation (Axes) each pair a slider with an exact numeric input. Dragging updates
the number locally; release refreshes the plot once. Opacity occupies a full-width
row below the light color so its slider remains usable in a narrow editor. Slider arrow keys, Home and End
also work, with a held key committed on release. Numeric entry preserves values
between slider steps. The line-width **Original** button or a blank field keeps
the captured per-series widths. Blank opacity/rotation and out-of-range values
use the existing recoverable warning rather than silently resetting/clamping.

Canonical plots newly generated by `lum_graph.py`, `line_graph.py`, and
shared-helper producers such as `bar_graph.py` carry an optional, JSON-safe
plot recipe in their existing index entry. It captures the final Matplotlib
coordinates, axes, and styles, with cache-backed Lum and Line-graph Bar pages
also recording source/encoding context. Run Hub does not
replace canonical pipeline outputs with these recipes. The framework-free adapter
rebuilds one recipe into a preview/SVG with an explicit visual-only override
mapping, and the Run Hub editor composes that result with the immutable
iteration-save service. This does not alter the current PDF preview or
SVG-download path. Lum and Line-graph condition-Bar plots produce only their
initial measurement as a canonical page; Run Hub additionally selects an
already transformed later snapshot from the run-local cache. The resolved
timepoint is recorded in any saved iteration without changing canonical output
or `master_config.yaml`. Static `bar_graph.py` pages remain one all-condition
page per readout because their input does not contain alternate timepoints.

The new **Edit a plot** Run Hub tab provides this first visible per-plot
workflow. It lists recipe-backed canonical plots only, initializes controls
from the selected v0 figure, and updates an in-memory SVG preview as title,
labels, axes, limits, grid, legend, dimensions, or mark-appropriate styles
change. An optional JSON field exposes advanced per-series visual styles.

When a user sets an explicit x-limit on a continuous linear time-series plot,
the preview regenerates its numeric x-axis locator and labels for the new view
rather than replaying canonical fixed ticks. Category/bar plots retain their
recorded labels, and logarithmic time axes retain their scale-specific locator.
An explicit light schedule keeps the intervals in the unit selected by the
user in its saved edit and converts them once during preview rendering; for
example, a 60–70 minute interval spans 1.0–1.167 hours on the plot.

**Review visual overrides** displays the current editable treatment as one
copy-pasteable JSON line. Paste it into **Transfer & advanced → Master Visual
Override** in another plot editor and click **Apply visual options** to populate
its editable controls. Raw and normalized signal bars can transfer formatting
to a fold-change bar even if their error bars differ. The editor
matches condition IDs and artist kinds when transferring series styles,
reports unmatched settings, and blocks transfers between line and bar plots.

A save requires confirmation, rechecks that the underlying recipe index has not
changed, then stores only the selected plot as immutable v1+ output under
`results/plot_iterations/`. It never changes `master_config.yaml`, the
canonical PDF, or another graph. Indexed legacy plots without recipes remain
downloadable from the native Canonical plots section and become editable after
a normal Plotting rerun produces a recipe-bearing index.

Regenerated Lum line and bar recipes add an **Included conditions** checklist
to the editor's left controls, with **Select all**, **Clear all**, and optional
**Auto-fit remaining conditions**. Every stable `unique_label` is selected at
first, and the table displays that full stable label so every plotted parameter
remains visible when conditions would otherwise have matching short labels.
This is a visual-only
override: the preview and explicitly saved `v1+` sidecar record the selected
IDs, but raw data, analysis, canonical PDFs, and `master_config.yaml` remain
unchanged. Legacy recipe-backed plots retain their existing controls and state
that filtering needs a normal Plotting rerun when explicit provenance is absent.

Newly rerun line, MIC, CFU, and curve-fit recipes also provide the same
checklist when their producer-generated artist provenance is present. Their
condition identity is the full transformed `unique_label` (or the declared
curve-fit group), and the adapter removes only explicitly linked visual
elements and legend entries.

When a normal Plotting run changes the configuration, transformed data, or
plot-index fingerprint, `master_main.py` registers a new canonical baseline
after Plotting succeeds. Its current plots return to `v0`; earlier saved edits
remain immutable and stale. **Edit a plot** offers a per-plot stale-iteration
selector that displays the historical SVG beside a new-baseline live preview.
Selecting it only loads compatible visual overrides into the preview. Saving
after review creates a new `vN` on the current baseline; it never overwrites or
silently reapplies the old edit. If condition identities changed, automatic
replay is blocked and the scientist must reconcile the selection manually.

The **Rerun graphs** tab exposes only the selected run's `plotting.params` mapping. The draft must preserve `plotting.file` and `plotting.params.module_type`; the resulting full configuration is validated and shown as a diff. A rerun is enabled only when the Transform cache needed by selective Plotting is current. The rerun plan refreshes with the background job queue, so a Transform cache produced during the same Main Hub session immediately unblocks Plotting → Reporting. Submitting the draft queues Plotting → Reporting, regenerating the complete graph set while preserving Import and Transform.

The **Recompute data** tab separates scientific changes from visual iteration
controls. It offers configured normalization/aggregation controls from
`df_transform.params` and, when present, the curve-fit model from that
analysis script. Each edited mapping is validated as a full master-config draft
and shown as a diff. The selected control determines the first rerun stage:
Transform for normalization or aggregation, Analysis for the fit model; the
standard downstream stages are then included. The queued attempt persists the
control, responsible stage, and reviewed configuration diff as provenance.

Interactive plotting changes are transactional:

1. The worker snapshots the current `master_config.yaml`, complete visible PDF/PNG/SVG set, plot index, report, manifest, and pipeline state under `results/.plot_versions/before-<job-id>/`.
2. Artifacts recorded as owned by the previous successful Plotting stage are removed, preventing an old output stem or obsolete graph from remaining in the refreshed report.
3. The worker applies the queued configuration atomically and runs Plotting → Reporting. After a successful Plotting stage, `master_main.py` registers the new canonical per-plot baseline before Reporting completes.
4. Failure or cancellation restores the snapshot automatically. Success retains the snapshot as the previous version; stale per-plot iterations and curated F0X snapshots remain immutable.

The **Compare & restore** tab matches current and historical SVGs by filename after removing the numeric page prefix. It labels graphs as Added, Removed, Changed, or Unchanged and displays the selected pair side by side. The saved-version and graph dropdown values are consumed in downstream reactive cells, so changing either selector refreshes the title and both Current/Previous images together. Restoring a version is also a background job: the current state is snapshotted first, the selected configuration and exact graph set are restored, Reporting is regenerated, and the internal run hub refreshes. The restore confirmation and queue button live in separate reactive cells so the button can safely depend on the checkbox value. A failed restore rolls back to the pre-restore snapshot.

The workspace and its nested Experiment/Run tabs are created as stable
navigation controls independently from reactive panel contents. The selected
tab owns its value while setup, Process, or Run Hub panels rebuild beneath it,
so changing run selectors, source roles, confirmations, table controls, or
other fields does not return the user to the initial setup view.

## Study Hub

Study Hub is the family-level, read-only companion to Run Hub. It discovers
the Stage 9 source ledgers in `docs/experiments/families/`, validates their
synthesis frontmatter, and summarizes each family by canonical-run,
source-linked-conclusion, observation, and curated-interpretation counts.
Families receive a chronological `FaNN` index from the date of their first
canonical run. The index is shown in the dossier table and a multi-select
scope control, allowing a single family or a joint set to be chosen without
typing long family IDs.

Selecting a family displays its source ledger inside the shared workspace. The
user can open that Markdown source in its configured local Markdown editor, or
select one linked run and hand it directly to Run Hub. The handoff changes the
existing global run selection and top-level workspace tab; it does not launch
another browser application or regenerate artifacts.

The Stage 5 browser deliberately does not write to any dossier or infer a new
family claim. The curator-owned family-interpretation block remains exactly
where Stage 9 placed it.

### Family Synthesis snapshots

Study Hub also has a read-only **Family Syntheses** section for immutable,
versioned generated summaries. Snapshots live under
`docs/experiments/syntheses/<scope-id>/` and must identify their scope,
version, generation date, included family IDs, and included run IDs in YAML
frontmatter. The viewer lists available scope/version pairs, shows provenance,
and opens the selected Markdown source; it does not generate or overwrite a
snapshot. This keeps future `vN` single-family and joint-family syntheses
separate from the Stage 9 source ledgers and curator-owned study records.

### Family study records

Study Hub can now create one on-demand, curator-owned study record per family
at `docs/experiments/studies/<family_id>.md`. Each new record contains a
generated **Source context** block plus visible, copy-ready Markdown templates
for a study question, synthesized claims (`SC0X`), open questions (`G0X`),
decisions (`D0X`), next experiments (`X0X`), and notes. These templates give
future extraction a predictable structure without inventing a family-level
claim.

The study file is separate from its Stage 9 dossier. Creating it requires a
preview and confirmation. Editing curator-owned sections produces a unified
diff and requires an explicit save confirmation; edits made in Obsidian after
loading are detected and must be reloaded rather than overwritten.

The saved source-dossier hash and run list make freshness visible. When a
family grows and its Stage 9 ledger is regenerated, Study Hub flags the study
as stale. The user may include **Refresh generated source context** in a
reviewed save; that updates only the bounded provenance block and frontmatter,
preserving all curator-authored question, claim, gap, decision, next-step, and
notes content. Stage 6 remains family-scoped: it neither combines families nor
automatically promotes interpretations into scientific conclusions.

## Code Boundary

- `main_hub.py` contains Marimo components and reactive presentation state.
- `functions/main_hub/controller.py` owns filesystem discovery, source copying, command construction, process execution, locks, logs, and local file opening.
- `functions/main_hub/workspace.py` owns only typed hub names, tab-label
  resolution, and explicit workspace navigation targets; it has no Marimo or
  filesystem dependency.
- `functions/main_hub/lifecycle.py` interprets a discovered run and an
  existing selective-pipeline plan as a pure Setup → Add data → Process →
  Review lifecycle. It performs no I/O, mutation, or scheduling.
- `functions/main_hub/family_browser.py` reads and validates existing Stage 9
  family dossiers, assigns chronological `FaNN` family indexes, and produces a
  small immutable summary without changing the source Markdown or making
  scientific inferences.
- `functions/main_hub/synthesis_browser.py` reads and validates immutable
  versioned Family Synthesis snapshots without generating or modifying them.
- `functions/main_hub/search.py` owns normalized all-token search indexing and
  result ranking for run metadata, family source ledgers, and family-study
  content. It does not depend on Marimo or mutate any source record.
- `functions/experiment_records/study_records.py` owns source-linked family
  study creation, Markdown update planning, freshness comparison, external
  edit conflict detection, and atomic writes. It has no Marimo dependency and
  never writes back to a dossier or run-level record.
- `functions/experiment_records/record_editor.py` owns canonical-record
  parsing, in-memory update planning, candidate validation, conflict detection,
  synchronized conclusion-to-evidence manifest links, and atomic saving for
  the Run Hub record editor. It protects generated plate/evidence content and
  has no Marimo dependency.
- `functions/experiment_records/manual_evidence.py` owns direct Run Hub SVG
  curation: it lists only existing `results/svg/` files, verifies a selected
  source and its declared run, creates a new immutable `FNN.svg` snapshot,
  and atomically replaces the manifest and generated gallery after conflict
  checks. It has no Marimo dependency.
- `functions/main_hub/job_manager.py` owns durable job records, enqueue/search/cancel operations, scheduler launch, and dead-worker reconciliation.
- `functions/main_hub/job_worker.py` owns the two-worker scheduler, same-run serialization, stage-event consumption, process-group cancellation cleanup, and completion notifications.
- `functions/main_hub/plot_workspace.py` owns plotting-only drafts, indexed one-graph SVG generation, canonical-artifact revision tracking, graph snapshots, comparison matching, and restoration.
- `functions/main_hub/run_artifacts.py` reads persisted summary, workbook-sheet, plate-layout, configuration, manifest, and visible-file data for native Run Hub components without writing a report or manifest.
- `functions/main_hub/plot_previews.py` discovers reusable SVG/JPEG gallery sources and explicitly renders hidden, disposable PDF-page JPEG previews with Ghostscript when requested. It never creates an SVG.
- `functions/main_hub/plot_iterations.py` owns framework-free canonical-baseline
  discovery plus immutable per-plot iteration registry, SVG-sidecar, active
  pointer, stale-baseline, and comparison behavior. It does not render plots,
  mutate global plotting configuration, or import Marimo.
- `functions/pipeline_stages.py` owns stage dependencies, fingerprints, cache/state persistence, readiness inspection, recommended reruns, and execution-plan validation.
- `functions/main_hub/integrated_setup.py` owns setup naming, replicate selection, immutable well-layout and plate-count updates, canonical selected-well editor data, cloning/edit loading, workbook generation and preview parsing, atomic run-folder creation, and guarded in-place setup replacement.
- `functions/main_hub/setup_actions.py` defines typed plate-type, clear-well, and apply-values requests and applies one request to an immutable setup draft. It returns the updated draft, retained selection, and user-facing result message without reading widgets or mutating notebook state.
- `functions/main_hub/setup_actions.py` also owns keyboard clipboard validation and copy/paste results; nonce tracking and Marimo state setters remain in the notebook.
- `functions/main_hub/setup_session.py` validates and prepares setup initialization, plate-count changes, and save specifications. It does not own notebook state setters, spinners, or filesystem writes.
- `functions/main_hub/run_rename.py` owns rename preflight, backed-up metadata
  updates, affected family-ledger refresh, forwarding links, and rollback.
  `functions/experiment_records/run_identity.py` reads the journal for managed
  alias discovery and exact-hash historical IF identity validation.
  `views/setup_rename.py` owns only rename controls/presentation; notebook cells
  own confirmation values, the explicit action, and editor/catalog handoff.
- `functions/main_hub/pipeline_submission.py` validates the selected run, confirmation, pipeline readiness, source roles, and Drive-versus-raw copy policy before a job is enqueued.
- `functions/main_hub/plate_widget.py`, `plate_widget.js`, and `plate_widget.css` implement the color-aware pointer-drag well selector and synchronize its selection with Marimo.
- `functions/main_hub/config_builder.py` owns step-template discovery, config assembly, validation, rendering, and atomic replacement.
- `functions/main_hub/views/config.py` renders Master Configuration module selections, YAML validation issues, selected-module tables, and write feedback from explicit immutable state/control objects. Selector values, draft parsing, confirmation state, and atomic writes remain notebook and service responsibilities.
- `functions/main_hub/views/setup.py` renders setup identity, plate-layout editing, workbook previews, configuration validation, and save feedback from three immutable state/control groups. Draft creation, plate and well mutations, preview generation, configuration parsing, and filesystem writes remain explicit notebook and service responsibilities.
- `functions/main_hub/views/setup_fields.py` creates the cohesive selected-well preset, twelve field inputs, and apply/clear controls from canonical values and configured dropdown options. The notebook exposes the resulting widget mapping and action buttons as explicit reactive outputs.
- `functions/main_hub/views/setup_start.py`, `setup_plate.py`, and `setup_review.py` create cohesive widget groups for setup-source selection, plate selection/editing, and guarded preview/save controls.
- `functions/main_hub/views/process.py` renders pipeline readiness, source-selection context, queue feedback, background-job tables, selected-attempt details, and Process-workspace composition from explicit immutable state/control objects. Enqueue, cancel, refresh, and selection state remain notebook responsibilities.
- `functions/main_hub/views/process_controls.py` creates source-role, execution-scope, and selected-job controls while accepting notebook-owned callbacks explicitly.
- `functions/main_hub/views/run_artifacts.py` renders native Run Hub summary, canonical plot, plate, workbook, source-table, and artifact sections from explicit read-only state and controls.
- `functions/main_hub/interactive_curve_fit.py` reads selected-run finalized
  time-series data into a framework-free condition/output catalog, loads the
  corresponding replicate and aggregate series, and snaps horizontal brush
  intervals to persisted timepoints. It calculates an in-memory fit through the
  shared `fit_core` only when the user clicks **Calculate fit**; no UI change
  implicitly runs an optimizer. `views/interactive_curve_fit.py` renders the
  input and selected/excluded-result Plotly views with diagnostics and
  parameter uncertainty. Its readiness gate blocks too-short/domain-invalid
  ranges and states each model assumption, while an optional range-rationale
  note is carried in the current calculation. The separate
  `interactive_fit_records.py` service saves only explicitly approved fits as
  immutable, run-local `results/interactive_fits/IFNN.json` records with
  selected-data, model, diagnostic, chart, code, and configuration provenance.
  It never changes canonical pipeline artifacts. Saved fits can be explicitly
  rendered as verified `IFNN.svg` or `IFNN.png` derivatives; only the SVG can
  then be explicitly curated as an `F0X` evidence snapshot in Experiment
  record. Canonical pipeline curve-fit configuration is not modified by either
  action.
- `functions/main_hub/views/results.py` renders results-workspace composition, plotting reruns, version comparison, and the run list from explicit immutable state/control objects. It performs no filesystem, process, job, or notebook-state mutations.
- `functions/main_hub/views/record_editor.py` renders the Run Hub record
  overview, controlled narrative/entry editing interface, evidence inventory,
  validation feedback, diff, and guarded-save status from explicit state and
  controls. It performs no filesystem or notebook-state mutation.
- `functions/main_hub/views/lifecycle.py` renders the Experiment Hub lifecycle
  table and receives only explicit navigation controls; notebook state changes
  remain in `main_hub.py`.
- `functions/main_hub/views/study.py` renders the Study Hub dossier catalog,
  selected-ledger summary, and explicit source-dossier/run controls. It does
  not read files or mutate Marimo state.
- `functions/main_hub/views/search.py` renders the global search field, result
  table, and explicit result-opening controls from a precomputed result set.
- `functions/main_hub/views/study_editor.py` renders the on-demand family
  study preview, source-freshness feedback, raw Markdown section editor, diff,
  and confirmation controls from explicit immutable state.
- `functions/main_hub/views/common.py` contains shared stateless presentation helpers such as captured-command feedback.
- `tests/test_integrated_setup.py` tests naming, cloning, edit loading, plate resizing, well editing, single/block clipboard behavior, workbook preview contents and styles, safe folder creation, and artifact-preserving in-place replacement.
- `tests/test_setup_actions.py` tests typed layout-action validation, blank/custom field application, replicate conversion, plate-type changes, clearing, selected-well retention, and missing draft/selection errors.
- `tests/test_setup_session.py` tests new/clone/edit initialization, plate resizing, and guarded save specifications.
- `tests/test_pipeline_submission.py` tests stage/source validation and Drive-versus-existing-raw copy behavior.
- `tests/test_main_hub.py` tests the controller, config builder, stable presence of the integrated UI controls, narrow workflow-panel composition, and reactive comparison-selector wiring without launching the GUI or processing real experiments.
- `tests/test_main_hub_workspace.py` tests framework-free workspace route and
  tab-label behavior.
- `tests/test_main_hub_lifecycle.py` and
  `tests/test_main_hub_lifecycle_view.py` test lifecycle state derivation and
  its stateless presentation without Marimo notebook state or filesystem I/O.
- `tests/test_main_hub_family_browser.py` and
  `tests/test_main_hub_study_view.py` test Stage 9 dossier discovery,
  validation, summary extraction, and Study Hub presentation without launching
  the notebook.
- `tests/test_family_study_records.py` and
  `tests/test_main_hub_study_editor_view.py` test family-study creation,
  source refresh preservation, external-edit conflict handling, and editor
  presentation without loading the notebook.
- `tests/test_main_hub_search.py` and `tests/test_main_hub_search_view.py`
  test deterministic cross-hub search and its stateless result presentation.
- `tests/test_experiment_record_editor.py` tests canonical/mirror resolution,
  structured and narrative edit planning, generated-block protection,
  validation, conflict detection, atomic saves, SVG-to-`FNN` curation, and
  conclusion evidence-link synchronization.
- `tests/test_main_hub_record_editor_view.py` tests Run Hub record-editor
  presentation in unavailable-record and blocking-validation states.
- `tests/test_main_hub_config_views.py` tests Master Configuration presentation, including missing and invalid drafts, error precedence, selected modules, successful writes with backups, unchanged writes, and write failures.
- `tests/test_main_hub_setup_views.py` tests setup presentation through its public state/control interface, including new, clone, edit, plate selection, clipboard, invalid-configuration, workbook-preview, save-result, and preview-cell-style states.
- `tests/test_main_hub_setup_fields.py` tests selected-well widget initialization, custom dropdown-value preservation, replicate normalization, and disabled states without a draft.
- `tests/test_main_hub_control_factories.py` tests process, selected-job, setup-start, plate-selector, plate-grid, and setup-review widget factories.
- `tests/test_main_hub_process_views.py` tests pipeline and job renderers through their public state/control interfaces, including missing plans, import sources, queued attempts, empty queues, cancellation errors, stage labels, and workspace composition.
- `tests/test_main_hub_views.py` tests results renderers through their public state/control interfaces, including error, empty, changed-draft, queued-attempt, and active-tab states.
- `tests/test_run_artifacts.py` tests native persisted-artifact discovery without a portable report export.
- `tests/test_plot_workspace.py` tests plotting-only configuration edits, canonical-artifact revision tracking, stage-owned artifact cleanup, version comparison, and exact restoration.

Commands are constructed as argument vectors rather than shell strings. The controller accepts only explicitly selected run folders and known repository entry points.

## Current Limits

- Study Hub creates and edits only one family-scoped study record at a time. It
  does not yet synthesize across families or edit dossier interpretation blocks.
- Saving a setup moves to Process but deliberately does not queue work. Source
  selection and the explicit processing confirmation remain required so an
  incomplete or newly created run cannot start a pipeline unexpectedly.
- Field-level schema forms with dedicated boolean, numeric, color, font, and path controls—as well as inline descriptions and permitted values—remain a later layer over the raw YAML editor.
- The experiment list must be refreshed after an external GUI creates a folder or after a pipeline changes a run.
- The queue currently allows two concurrent runs and does not yet expose a user-adjustable worker limit or job priority ordering.
- Plot versions copy the complete visible graph set for reliable rollback. Large graph collections therefore consume additional run-local disk space on every interactive rerun.
- The comparison view matches semantic SVG filenames that have actually been exported; PDF-indexed pages without an SVG are not yet rendered side by side or compared at the pixel level.
