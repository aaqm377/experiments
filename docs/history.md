# Documentation History

This file records notable documentation and workflow changes made during Codex sessions.

## Entry Format

Each session entry should include:

- Session date.
- Files changed.
- Summary of what changed.
- Follow-up items, if any.

## 2026-12-08

### Keep the strain review queue focused on unresolved conditions

- Updated the [Record Completion workflow](engineering/main-hub.md#record-completion-and-search)
  to describe the pending-only strain review queue and the run-local
  association records.

### Complete the saved-strain crosswalk

- Updated [Main Hub's association workflow](engineering/main-hub.md#catalog-and-matching-order)
  to use freezer storage dates for external plasmids with no experiment use
  and recognize host-only strains.
- Recorded reviewed condition-to-strain links in run-local files after
  checking workbook-text and structured layouts. Record Completion shows
  confirmed links, blanks, and proposals that need review.

## 2026-12-07

### Start association work with the plasmid catalog

- Document plasmid IDs, aliases, and sources before matching strain
  records. Use the reviewed catalog and strain memberships to match
  conditions from Plate Setup. Candidate external plasmids come from the strain
  catalog and Plate Setup labels. The first inventory and source review
  is stored in the local Main Hub audits folder.

- Recorded provisional external plasmid IDs in the local catalog. The
  numbering rule uses earliest documented experimental use.

- Defined strain-only condition links in `docs/engineering/main-hub.md`.
  Conditions reference a saved strain or an experiment-local unregistered
  strain. Plasmid usage is derived from the strain's composition.

- Updated the association workflow to use `pAQMXXXE` for external plasmids
  and `sAQMXXXU` for unsaved strains held locally in Main Hub.

- Defined separate first-use sequences for external plasmids and unsaved
  strains. Undated records have no chronological position, and existing
  saved strain IDs remain in place.

## 2026-12-03

### Map reader acquisitions to Readout layouts

- Integrated setup and the legacy designer write a Plate map in
  `template.xlsx`. Reader plate numbers follow Readout order even when
  Exposure and Readout layouts are interleaved.
- Snapshot, endpoint, time-series, and mixed imports use the readout mapping.
  Per-well transformation and two-source merging preserve reader plate
  identity. The import cache tracks saved setup roles and the mapping change.

### Transfer formatting to fold-change plots

- Master Visual Override uses the main chart type to check compatibility.
  Raw and normalized signal bars can share condition formatting and data
  labels with fold-change bars. Series styles still follow matching artists.

### Audit readiness for experiment–Library links

- Compared normalized plate layouts and saved plan coverage with the current
  Library graph. Recorded identity review needs, external plasmid support,
  and a proposed condition-level review task under Record Completion in
  [Main Hub engineering notes](engineering/main-hub.md#experimentlibrary-association-feasibility).

### Preflight historical output refresh

- Defined Plate Setup as the source for condition groups and recorded the
  strain-first review and external `pAQMXXXE` naming requirement. Documented
  output-only refresh safeguards and audited current runs without changing
  their source files, records, or figures.

### Infer Readout when a run has one layout

- The importer uses a single layout as the Readout even if an older setup
  saved it as Exposure. Refreshed the local reprocessing audit. The change
  preserves explicit reader plate matching and leaves saved setups intact.

## 2026-12-01

### Make Conditions cells editable on one click

- The native table uses AppKit text fields for immediate editing and Tab
  navigation. Verified typing, block paste, and the saved Condition plan
  reference in the existing Main Hub Check test app.
- Use `build-check.sh` in the native checkout to refresh the existing signed
  test bundle in place for desktop checks and keep its macOS approvals.
- Aligned Conditions text with its column headers using a six-point inset.
  The padding remains part of each cell's click target.

### Reconcile release versions and assign build numbers

- Reconstructed the Main Hub release ledger from GitHub, saved app bundles,
  and the project history. The ledger records patch and minor versions
  alongside the labels that historical bundles actually carried.
- Installed release 0.20.2 as build 4 for Main Hub and build 3 for Main Hub
  Check. The native packaging script now assigns each packaged app the next
  number from a shared local counter. Recorded the release workflow in both
  checkouts.

### Publish the standalone Main Hub app repository

- Published the native app source and its Git history to
  [Main-Hub-app](https://github.com/aaqm377/Main-Hub-app). The app release
  ledger and portable setup guide now live there.
- Updated the Experiments README, documentation index, setup guide, and
  repository instructions to link to the new app repository. The legacy
  `main-hub` branch remains available for historical links.

## 2026-11-30

### Match the plotting templates to the reference style

- Updated the bar, line, luminescence, and MIC YAML templates and their
  renderers to use the typography and legend placement of plot 3 in
  `261111_mag_test_r10`. Recorded the defaults in
  `docs/engineering/plotting.md`.

### Prefix analysis plot numbers

- Analysis captions use `(A1)` and subsequent page numbers in the report,
  editor, and plot browser. The label comes from the producer stage or
  analysis folder in `plot_labels.py`, `html_report.py`, `plot_editor.py`, and
  `plot_workspace.py`. Indexed artifact names stay stable.

### Show plot titles in version dropdowns

- Updated `plot_iterations.py` and `plot_editor.py` to label choices with the
  version and saved plot title. Historical options include the baseline's
  sequence number.

### Record Main Hub versions and installations

- Added `docs/engineering/main-hub-versions.md` and linked it from
  `docs/index.md`. Reconciled the published branch history with build 2 and
  recorded the locally installed reaction tool updates.

### Document portable Main Hub setup

- Published the [portable setup README](https://github.com/aaqm377/experiments/blob/5084e5b890c3c99ca17c6604154a27112df54bd2/docs/portable-setup/README.md)
  on `main-hub`. It documents the app capabilities, user-data mapping,
  canonical run and research-record formats, and sample-workflow review.
  Linked the guide from both repository documentation entry points.

### Match the master-mix tables

- Phusion and Taq use the shared reaction-volume table with large per-sample
  and batch amounts. Recorded the installed and verified build in
  `docs/engineering/main-hub-versions.md`.
- The Batch column highlights only the reagents used to prepare each master
  mix. The native app reads the highlighted cells from `reaction_tables.json`
  and renders them in `ReactionTools.swift`.

### Extend GenBank selection and annotation controls

- Added draggable selection ends on the map and sequence and right-click copy
  for the selected DNA or its reverse complement. The native GenBank views
  align primer overhangs and draw 3′ arrowheads for directional annotations.
- Named sequence annotations and translation annotations can choose either
  direction or none. `genbank_viewer.py` and `library_engine.py` save the
  selected direction with the existing workspace annotations.

### Add the Run Hub Record Completion queue

- Added a live scan of canonical record gaps using the September checklist.
  The native tab links directly to the corresponding fields and keeps
  uncurated runs in a separate queue. Companion runs share their canonical
  work item.
- Added the shared scanner in `functions/experiment_records/record_completion.py`
  and preserved historical freeform prose when saving structured entries in
  `record_editor.py`. Documented the workflow in the record engineering guide
  and verified it in the installed Main Hub.

## 2026-11-23

### Shorten fold-change bar labels

- Generated fold-change bars and plot editor previews show data labels rounded
  to at most one decimal place. The underlying bar heights retain full precision.

### Add editable legend titles

- Title & legend includes a Legend Title field preset to Experimental Conditions.
  Custom and blank titles persist in saved edits and portable visual overrides.

### Update plot legends and manual axis ticks

- The plot recipe adapter lists identical condition labels and swatches once
  and draws dark borders around legend samples. Regression tests cover shared
  parameter combinations, distinct reporters and styles, and unchanged data
  artists.
- Manual axis limits use the selected scale's tick locator across the edited
  range. Category bar labels remain tied to the bars.

## 2026-11-22

### Reconstruct missing plot legends from recorded artists

- The plot recipe adapter can build a legend from condition-linked bars or
  lines when the original plot omitted its legend. Existing recipes can
  use their recorded condition metadata for legend labels.
- The shared plot editor reports automatic preview colors for the native
  condition inspector. Regression tests cover palette changes, reversed
  endpoints, individual color overrides, and generated legend swatches.

## 2026-11-20

### Add the native Library Hub

- Added freezer catalog import review, record editing, typed library links,
  lineage roadmaps, and Excel-compatible exports on the `main-hub` branch.
- Library Hub reuses the indexed SVGs and keeps its workbook data and local
  edits in a Git-ignored SQLite database in the experiments workspace.

### Move the native Main Hub into its own checkout

- Moved the Swift app, Python bridge, build script, and desktop regression
  tests to the sibling `main-hub/` checkout. Published the app's history on the
  `main-hub` branch and documented the new build and test paths.
- The app opens the experiments checkout for run data, shared Python services,
  and its locked Pixi environment.

### Make native previews live and resizable

- Added a live, formatted Markdown preview beside Experiment Record and
  reused the viewer in Study Hub. Draft rendering reads the same Markdown
  composition as save review and displays local curated figure snapshots.
- Plot previews redraw after edits, including Undo and Redo, and retain the
  last valid image while a field is incomplete. Plasmid previews use the full
  detail pane with zoom and Fit controls.

### Port Experiment Record to the native Run Hub

- Added the native narrative editor, structured research entry forms, and
  curated figure browser and source picker. Added review and confirmation
  for Markdown changes, with canonical note and manifest revision checks.
- Routed the SwiftUI editor through the shared record and evidence services
  in `desktop/record_engine.py` and covered review, curation, and conclusion
  links in `tests/test_desktop_experiment_record.py`.

### Add native Home and hub navigation

- Added a Home page with large buttons for the four hubs and a persistent
  sidebar for switching hubs and returning Home. The global experiment
  selection and in-progress setup draft carry across navigation.

### Match the notebook layout and complete the native Experiment Hub

- Put workspace search and the shared experiment selector above the four hub
  tabs. Experiment Hub shows the setup-to-review lifecycle and keeps setup
  stage controls on the left. Plot settings and preview follow the notebook's
  left-to-right order.
- Ported in-place setup edits and run renames, plate management, drag selection
  and block clipboard, condition plan exports, standalone YAML writes,
  workbook preview fills, and the legacy designer command.
- Added source role defaults, pipeline readiness, attempt filters, and the
  save-to-process and review-to-results handoffs. Added desktop regression
  coverage for setup persistence and processing preflight in an isolated
  workspace.

### Redesign the native Main Hub workspace

- Added a macOS sidebar and unified toolbar, a collapsible plot inspector with
  pinned editing actions, and updated setup, processing, and catalog layouts.
- Built the app and checked sidebar navigation, plot display, and the inspector
  toggle in a running validation copy.

### Add native Run Hub results browsing

- Added run summaries, paged workbook and settings tables, plate previews,
  artifact opening, and portable report generation.
- Verified the artifact and table replies against an existing run.

### Add native pipeline processing

- Added plan review, source selection, queue submission, cancellation, and
  attempt history using the existing pipeline scheduler and job records.
- Verified queue and cancellation in a temporary workspace with scheduling disabled.

### Port new and cloned run setup to the native app

- Added five setup stages with condition planning, plate editing, ordered
  analysis modules, YAML validation, workbook preview, and confirmed save.
- Verified the native setup bridge by saving a cloned run in a temporary workspace.

### Add native Study and Plasmid browsers

- Added searchable native catalog views for family dossiers, syntheses, and
  plasmid maps, with links to source files and runs.

### Port advanced plot editing to the native app

- Exposed the shared editor fields in Swift and connected condition presets,
  appearance actions, scoped resets, undo and redo, and visual override transfer.
- Verified drawing, applying appearance changes, transferring overrides, and
  saving and reopening an iteration on a temporary run copy.

### Start the native Main Hub plot editor

- Added an Apple Silicon app bundle build, native Swift plot controls, an SVG
  preview, and a Python bridge for previewing and reopening saved iterations.
- Verified the build and saved-iteration round trip on a temporary run copy.

## 2026-11-19

### Open diagrams and resources from Plasmid Hub

- Plasmid cards open the full SVG in a browser tab and expose the resource links
  listed on each card in the Plasmid Map Index.

### Add Plasmid Hub

- Added a searchable, category-filtered gallery that follows the plasmid-map
  index and reads its existing SVGs from the Diagrams project.
- Files: `main_hub.py`, `functions/main_hub/workspace.py`,
  `functions/main_hub/plasmid_browser.py`, `functions/main_hub/views/plasmids.py`,
  `tests/test_plasmid_browser.py`, `tests/test_main_hub.py`,
  `tests/test_main_hub_workspace.py`, `docs/engineering/main-hub.md`, `docs/history.md`.

### Show saved conditions while arranging plates

- Added a condition-plan save action and a read-only reference table on the
  Plate layout stage; the full setup save retains the plan in the run record.
- Files: `main_hub.py`, `functions/main_hub/views/setup.py`,
  `tests/test_main_hub_setup_views.py`, `docs/engineering/main-hub.md`, `docs/history.md`.

### Keep setup stages available while scrolling

- Replaced the setup-stage dropdown with sticky left-side buttons and an
  active-stage highlight, retaining the same draft and stage behavior.
- Files: `main_hub.py`, `functions/main_hub/views/setup.py`,
  `functions/main_hub/views/setup_stage.py`, `tests/test_main_hub_setup_views.py`,
  `docs/engineering/main-hub.md`, `docs/history.md`.

## 2026-11-13

### Show applied gradient colors in condition controls

- Populate displayed conditions with resolved gradient HEX values on Apply,
  retaining gradient behavior and independent color edits. Verified the existing
  X-axis Auto selector rescales and survives visual override transfer.
- Files: `main_hub.py`, `functions/main_hub/plot_editor.py`, `functions/main_hub/plot_gradients.py`, `functions/main_hub/plot_edit_changes.py`,
  `tests/test_plot_editor.py`, `docs/engineering/interactive-plot-iterations.md`, `docs/history.md`.

### Restore condition appearance from visual overrides

- Transfer editable line colors and styles into individual condition controls
  even when series include advanced properties or single-item owner lists.
  Preserve advanced properties and renderer color precedence.
- Files: `main_hub.py`, `functions/main_hub/plot_editor.py`,
  `tests/test_plot_editor.py`, `tests/test_plot_editor_controls.py`,
  `docs/engineering/interactive-plot-iterations.md`, `docs/history.md`.

## 2026-11-12

### Add normalized-plot reference line control

- Added a saved visibility control for the 0.5 reference line and restored its
  axis-relative width when rendering existing normalized time-series recipes.
- Files: `main_hub.py`, `functions/main_hub/plot_editor.py`,
  `functions/main_hub/plot_recipe_adapter.py`, `functions/main_hub/plot_edit_changes.py`,
  `functions/main_hub/views/plot_editor.py`, `tests/test_plot_recipe_adapter.py`, `tests/test_plot_editor.py`,
  `docs/engineering/interactive-plot-iterations.md`, `docs/history.md`.

## 2026-11-11

### Rename Mag test run

- Renamed `261110_mag_test_r10` to `261111_mag_test_r10`, updated its current
  metadata and refreshed its family dossier. Historical paths forward to the
  renamed run and the original metadata has a transaction backup.
- Files: `docs/experiments/families/mag-test.md`,
  `docs/experiments/family-synthesis-index.md`, `docs/history.md`.

### Make run rename accessible while editing

- Show saved-run rename controls directly in the Start stage after loading an
  existing run, preserving the existing preview and metadata safeguards.
- Validated setup-view and run-rename tests and the Marimo notebook check.
- Files: `main_hub.py`, `functions/main_hub/views/setup_rename.py`,
  `tests/test_main_hub_setup_views.py`, `docs/engineering/main-hub.md`, `docs/history.md`.

## 2026-11-09

### Repair time-series import for 261109 multi-plate workbook

- The failed attempt encountered `???` acquisition time on an unacquired,
  empty placeholder sheet. The importer now skips only recognized empty
  placeholders and errors on invalid acquisition times with measurements or
  unexpected snapshot content. Multi-plate template sheets are selected using
  explicit reader Plate Number metadata; unmatched mappings fail closed.
- Validation: five importer regression tests and template compatibility tests;
  the complete 261109 pipeline succeeded on a temporary copy. The 172 invalid
  OD-normalization rows were all blank controls. The original run was not rerun.
- Files: `functions/data_import/platereader_timeseries.py`,
  `tests/test_platereader_timeseries.py`, `docs/engineering/data-import.md`, `docs/history.md`.

### Apply gradient over prior condition colors

- Added Apply gradient to replace displayed conditions' explicit main-color
  choices while preserving hidden colors, line styles, markers, uncertainty
  colors and bar replicate points. A control-only legacy selection switches to
  automatic coloring; later individual edits override the gradient again.
- Validated with editor/controller/adapter tests, Marimo check and HTML export.
  Browser and in-memory checks of `261104_mag_test_r8` Plot (3) v1 showed green
  lines after Apply and one-step Undo; its saved v1 and StdE colors were unchanged.
- Files: `main_hub.py`, `functions/main_hub/plot_editor.py`, `functions/main_hub/views/plot_editor.py`,
  `tests/test_plot_editor{,_controls}.py`, `docs/engineering/{main-hub,interactive-plot-iterations}.md`, `docs/history.md`.

### Context-sensitive control gradients

- Reused the existing negative/positive control colors as editable endpoints of
  one control gradient when experimental conditions are visible. Control-only
  plots use the selected palette; individual overrides and stable per-group
  interpolation remain intact. Saved payloads lacking the new mode keep their
  original fixed control colors and can opt into automatic gradients.
- Validation: parameter-gradient, editor and renderer tests, Marimo check and
  HTML export. The control gradient combines negative and positive conditions;
  this was the stated working assumption while awaiting the user's preference.
- Files: `main_hub.py`, `functions/main_hub/{plot_gradients,plot_recipe_adapter,plot_editor,plot_edit_changes}.py`,
  `tests/test_parameter_gradients.py`, `tests/test_plot_editor{,_controls}.py`,
  `tests/test_plot_recipe_adapter.py`, `docs/engineering/{main-hub,interactive-plot-iterations}.md`, `docs/history.md`.

### Inspect only displayed conditions

- Restricted the appearance inspector to displayed conditions, with a safe
  fallback when the inspected condition is hidden or the selection is empty.
  Hidden condition rows retain their visibility checkbox and disable appearance
  editing until included again.
- Validation: 55 focused editor tests, Marimo check and HTML export.
- Files: `main_hub.py`, `functions/main_hub/views/plot_editor.py`,
  `tests/test_plot_editor_controls.py`, `docs/engineering/main-hub.md`, `docs/history.md`.

### Parameter-based plot gradients

- Added a Parameter 1 / Parameter 2 gradient selector with numeric interpolation
  between editable light/dark HEX endpoints. Equal values match, missing values
  use standard colors, and controls and individual overrides remain independent.
  Existing order-based saved gradients retain their original interpretation.
- Validation: parameter-gradient, plot editor, history and recipe-adapter tests;
  Marimo check and HTML export. Chrome automation could not create an isolated
  browser tab, so the new selector was not verified interactively.
- Files: `main_hub.py`, `functions/main_hub/{plot_gradients,plot_editor,plot_edit_changes}.py`,
  `tests/test_parameter_gradients.py`, `tests/test_plot_editor{,_controls}.py`,
  `tests/test_plot_recipe_adapter.py`, `docs/engineering/{main-hub,interactive-plot-iterations}.md`,
  `docs/history.md`.

## 2026-11-04

### Additional setup tools

- Grouped the legacy designer and saved-run rename controls under Additional
  tools below the staged setup workspace.
- Validation: Marimo check and HTML export.
- Files: `main_hub.py`, `docs/engineering/main-hub.md`, `docs/history.md`.

### Compact processing workspace

- Moved source selection alongside the execution plan, grouped execution
  options and readiness details, and collapsed attempt filters/history while
  retaining selected-attempt status and cancellation controls.
- Validation: five process view tests.
- Files: `functions/main_hub/views/process.py`, `docs/engineering/main-hub.md`,
  `docs/history.md`.

### Setup review checklist

- Added a pre-save checklist for the draft, matching workbook preview, review
  confirmation and applicable configuration and overwrite-name requirements.
  A stale preview is shown as needing regeneration; saving still revalidates.
- Validation: setup view and save-path tests, Marimo check and HTML export;
  browser verification confirmed the checklist reacts to review confirmation.
- Files: `main_hub.py`, `functions/main_hub/views/setup.py`,
  `tests/test_main_hub_setup_views.py`, `docs/engineering/main-hub.md`, `docs/history.md`.

### Compact configuration stage

- Grouped the generated YAML editor and selected-module details in expandable
  panels while keeping pipeline selectors and validation visible. Updated the
  save guidance for the staged setup flow.
- Validation: configuration view tests.
- Files: `functions/main_hub/views/config.py`, `tests/test_main_hub_config_views.py`,
  `docs/engineering/main-hub.md`, `docs/history.md`.

### Compact condition planning and plate controls

- Marked the condition plan optional and shortened its introduction. Grouped
  add/remove plate actions and selection/clipboard instructions in expandable
  panels while keeping the current plate selector and type visible.
- Validation: setup view tests and Marimo check; browser verification confirmed
  the plate management actions open in their expandable panel.
- Files: `functions/main_hub/views/setup.py`, `docs/engineering/main-hub.md`,
  `docs/history.md`.

### Experiment Hub setup navigation and lifecycle

- Organized setup into Start, Conditions, Plate layout, Configuration and
  Review & save, with a stable stage selector, progress and draft/preview/error
  notices. Configuration precedes preview and final save; controls retain their
  existing state and validation. Replaced the lifecycle table with wrapping
  status cards and expandable details.
- Validation: setup/lifecycle view tests, save and configuration tests, Marimo
  check and HTML export. A subsequent native Chrome check verified the lifecycle
  strip, unsaved draft creation, stage navigation, retention of a typed condition
  and its checkbox, configuration, and review controls. Well assignment and
  final saving were not verified in that browser check; no run was saved.
- Files: `main_hub.py`, `functions/main_hub/views/{setup,lifecycle}.py`,
  `tests/test_main_hub_setup_views.py`, `docs/engineering/main-hub.md`,
  `docs/history.md`.

## 2026-11-03

### Readable plot change summary

- Replaced the narrow four-column table with a wrapped list grouped by section;
  condition changes identify the condition and each changed appearance value.
- Validated with 21 focused change-summary and view tests and Marimo check.
- Files: `functions/main_hub/{plot_edit_changes.py,views/plot_editor.py}`,
  `tests/test_plot_edit_changes.py`, `docs/engineering/main-hub.md`, `docs/history.md`.

### Plot editor change tracking and scoped resets

- Added edited-section indicators, Reset section, Reset condition appearance,
  and an escaped starting/current summary immediately before saving. The
  reference is the canonical or saved version opened in the editor, captured
  once per context. Each reset uses one Undo/Redo action, preserves other
  sections/conditions and can recover invalid drafts. Palette endpoint memory
  resets with Appearance; pasted override drafts are identified separately.
- Validation: 86 focused change/history/editor/view tests, Marimo check and
  HTML export, plus browser checks for clean initial state, cross-section
  tracking, section/condition reset and Undo/Redo, pre-save review, and a
  1,000-pixel viewport without horizontal overflow. No experiment artifacts saved.
- Files: `functions/main_hub/plot_edit_changes.py`,
  `functions/main_hub/views/plot_editor.py`, `main_hub.py`,
  `tests/test_plot_edit_changes.py`, `tests/test_plot_editor{,_controls}.py`,
  `docs/architecture.md`, `docs/engineering/{main-hub,interactive-plot-iterations}.md`,
  `docs/history.md`.

### Batch condition appearance editing

- Added Appearance → Batch appearance with an independent styling selection,
  displayed-condition shortcut, explicit per-property change checkboxes,
  mixed-setting summaries and supported-target counts. Full-proposal validation
  precedes a single Undo/Redo action; visibility and unchecked properties stay
  unchanged, with warnings for unsupported targets.
- Validation: 107 focused batch/editor/history/view/adapter tests, Marimo check
  and HTML export. Browser checks covered combined color/marker Apply, one-step
  Undo/Redo and a 1,000-pixel viewport without horizontal overflow. No run
  artifacts saved. Fixed conditional color-widget mounting and read checkbox
  children directly to keep all enabled properties in the batch.
  A final narrow-pane screenshot also prompted vertically stacking the styling
  shortcuts to prevent their labels overlapping the target count.
- Files: `main_hub.py`, `functions/main_hub/condition_batch.py`,
  `functions/main_hub/views/plot_editor.{py,css}`, three editor/view test files
  plus `tests/test_condition_batch.py`, `docs/architecture.md`,
  `docs/engineering/{main-hub,interactive-plot-iterations}.md`, `docs/history.md`.

### Metadata-field condition preset builder

- Replaced the flat preset list with metadata-field and value selectors, retained
  choices across fields, numeric value ordering, and a combined selection/count
  preview. Apply preserves OR semantics, automatic control inclusion, source
  condition order, later manual edits and Undo/Redo. Choosing groups is UI-only.
- Validation: 30 focused history/preset/control tests, Marimo check and HTML
  export; browser verification of retained choices, 8→6 conditions including
  controls, and Undo back to all eight. No experiment artifacts saved.
- Files: `main_hub.py`, `functions/main_hub/condition_presets.py`,
  `functions/main_hub/views/plot_editor.py`, `tests/test_plot_edit_history.py`,
  `docs/engineering/{main-hub,interactive-plot-iterations}.md`, `docs/history.md`.

## 2026-11-02

### Paired plot sliders and exact numeric entry

- Added slider/number pairs for line width, light-schedule opacity and X-label
  rotation. Drags update locally and commit on release, preserving typed
  precision and existing validation, history, saved versions and JSON Apply.
- Blank width or **Original** retains per-series widths. Other blank or invalid
  entries remain recoverable instead of being silently reset or clamped.
- Validation: 73 focused editor/adapter tests, Marimo check and HTML export.
  Browser checks covered a whole drag reversed by one Undo, exact numeric
  precision, Original reset, invalid-width recovery, numeric stepping, JSON
  Apply and a 1,000-pixel viewport without page overflow. No run artifacts saved.
- Files: `main_hub.py`, `functions/main_hub/views/plot_range_controls.{py,mjs}`,
  `tests/test_plot_editor{,_controls}.py`, `docs/architecture.md`,
  `docs/engineering/{main-hub,interactive-plot-iterations}.md`, `docs/history.md`.

### Structured axis limits and light schedule intervals

- Replaced X/Y range strings with independent Auto/Manual selectors and precise
  minimum/maximum fields. Explicit light schedules now use editable Start/End
  rows with Add/Remove, the selected unit above all time inputs, and advanced
  JSON editing of the same value. Duty cycle remains available.
- Retained the saved-field contract, atomic edit history, copied-override Apply,
  and recoverable invalid-input behavior. Unit changes retain numbers; blank
  endpoints remain incomplete instead of becoming zero or Auto.
- Validation: 71 focused editor/adapter tests, Marimo check and HTML export;
  browser checks covered full-precision limits, short-range tick regeneration,
  Auto/Manual switching, interval Add/Remove, Undo, schedule-mode retention and
  malformed-JSON recovery, JSON Apply and a 1,000-pixel viewport without page
  overflow. No experiment artifacts were saved during UI checks.
- Files: `main_hub.py`, `functions/main_hub/views/plot_editor.py`,
  `functions/main_hub/views/plot_range_controls.{py,mjs}`,
  `tests/test_plot_editor{,_controls}.py`, `docs/architecture.md`,
  `docs/engineering/{main-hub,interactive-plot-iterations}.md`, `docs/history.md`.

### Plot editor sections and condition appearance inspector

- Replaced the long control panel with seven task sections, keeping preview,
  Undo/Redo and saving accessible outside section scrolling. Fonts now sit with
  the objects they affect, and bar-only controls are omitted from line plots.
- Conditions uses compact visibility/swatch rows and opens a single appearance
  inspector with independent main/StdE color pickers and HEX fields, illustrated
  line/marker choices, and a full wrapped identity. Navigation preserves edits
  without adding history; existing save/reload/JSON contracts are retained,
  including vertical-line markers whose token is the legacy field separator.
- Validation: 69 focused editor/adapter tests, Marimo check and HTML export;
  browser checks covered condition navigation, independent colors, invalid HEX
  recovery, Undo/Redo, JSON Apply and a 1,000-pixel viewport without horizontal
  overflow. Browser testing did not save any experiment artifacts.
- Files: `main_hub.py`, `functions/main_hub/plot_editor.py`,
  `functions/main_hub/views/{plot_editor,plot_style_controls}.py`,
  `tests/test_plot_editor{,_controls}.py`, `docs/architecture.md`,
  `docs/engineering/{main-hub,interactive-plot-iterations}.md`, `docs/history.md`.

### Line-width control and separated condition properties

- Added a point-based line-width input directly below the condition table.
  Blank preserves existing widths; numeric values set data-line widths and
  legend swatches without changing bars, uncertainty, axes or grid styling.
  Validation, reload, JSON Apply and history include the new setting.
- Added responsive condition rows/property grids with bold left-side `Properties:`
  and `StdE:` labels, removed the stacked standard-error label, and separated
  adjacent conditions with thin gray rules. Long names wrap in their own column;
  narrow panes put the fields below the name to keep inputs readable. The
  control pane can shrink without overlapping the preview. No experimental
  artifacts changed.
- Added rendering, validation, blank restoration, save/reload/Apply and layout
  regressions; updated the interactive plot workflow.
- All 109 focused tests, Marimo check and HTML export passed. Browser checks
  verified reactive inline fields, 3.5pt rendered strokes/JSON, width Undo/Redo,
  separators, and readable wrapping without horizontal overflow at 1000px.

### Independent data-marker and standard-error display controls

- Added Show markers above Black data-point borders and Show standard error
  immediately before condition presets, plus a Standard error HEX input in each
  independently owned condition's properties. Values participate in history,
  immutable reload, JSON Apply and identity-based cross-experiment transfers.
- Added pure `plot_artist_controls.py` for visibility and error coloring. Marker
  hiding preserves means and error caps; error hiding preserves bars and data
  points. Condition-aligned caps/segments/bands are styled independently without
  recoloring main data or recalculating uncertainty. Unowned/unaligned shapes
  are not guessed. New errorbar captures record uncertainty roles explicitly;
  condition-linked legacy bands/segments/caps remain supported.
- Updated adapter validation, editor conversion, notebook/view wiring and
  transfer filtering. Added capture, render, non-mutation, malformed input,
  reload/copy/Apply, UI ordering and restoration regressions.
- Fixed Apply/Undo restoration comparing producer-visible legend fields to
  a larger normalized catalog, which could leave Undo pending after JSON Apply.
  Unavailable selected target legend fields are now reported rather than hidden.
- Verified 105 focused formatter/capture/artist/editor/control/adapter/transfer/
  history/iteration/view tests, Marimo check and HTML export. Browser QA covered
  readable legends, marker/error toggles, independent error color, invalid HEX
  warning/recovery, combined JSON Apply and Undo/Redo. Scientific data and saved
  experiment artifacts were not changed.

### Readable parameter components in edited legends

- Updated `legend_labels.py` to compose selected parameter names and value/unit
  components as `name (valueunit)`, keeping other identities separated by pipes.
  Names or values alone have no parentheses; missing/unselected parts stay absent.
- Added formatter regressions and updated the interactive plot workflow.

## 2026-10-26

### Transfer visual options across related experiment layouts

- Added pure `visual_override_transfer.py`: compatibility checks producer and
  artist kinds rather than counts/order, and maps per-series styles by exact
  condition ownership and kind. New one-line JSON includes source ownership.
  Unmatched/ambiguous specifics are skipped with warnings; a completely
  unmatched source selection cannot blank the target plot. Legacy JSON retains
  general/condition-ID transfer but cannot guess numbered styles.
- Wired export/Apply in `plot_editor.py` and warning feedback in `main_hub.py`;
  preserved atomic validation and one-step history. Added pure mapping, field
  conversion/render and UI-feedback regressions; updated architecture/workflow.
- Verified 85 focused transfer/editor/control/adapter/iteration/history tests,
  Marimo check and HTML export. Actual 261024/261012 Plot (3) browser QA covered
  both directions, `line-5` to `line-9` NanoBiT identity mapping, unchanged
  unrelated target styles, skipped PBS settings/warnings, and Undo/Redo.
  No saved plot or experimental artifact was modified during QA.

### Preserve light-cycle value/unit pairs across copied visual options

- Fixed schedule normalization in `plot_recipe_adapter.py` converting interval
  values to hours while retaining `unit: minutes`, notably during saved-edit
  reload. Validation now keeps times in the declared unit and is idempotent;
  conversion to hours occurs only at the patch-drawing boundary.
- Added hour/minute explicit-interval and duty-cycle regressions covering
  repeated normalization and save/reload/copy/Apply/recopy, checking both fields
  and rendered positions. Updated editor comments and workflow documentation.
  Existing saved artifacts are not rewritten or heuristically repaired.
- All 66 focused editor, adapter, controls and iteration tests passed, along
  with Marimo check and whitespace validation.

## 2026-10-23

### Preserve the Inkscape SVG comparison report

- Added the user's follow-up that drag-start buffering occurs only for older
  SVGs. Clarified that export timings do not measure this interaction, retained
  the current compact exporter, and documented regeneration through a new plot
  iteration rather than reuse of an existing old download.
- Moved the requested benchmark report from `/tmp` to repository-root
  `inkscape-svg-comparison.md`, retaining the measured timings, native UI
  observations, limitations and export-policy recommendation.


### Reduce SVG object count and bake scientific data layers

- Centralized canonical/on-demand, recipe preview/iteration and interactive-fit
  SVG output in `functions/plotting/svg_export.py`. Scientific marks and derived
  data annotations become embedded 300-dpi PNG layers, including inset axes;
  titles, axis/tick labels, legends, axes and grids stay editable.
- Removed only inert automatic SVG wrappers; retained custom/semantic groups,
  referenced IDs, transforms, opacity, clipping and node order. Restore all
  raster flags/styles after export (including failures); source data, PDF/PNG
  behavior and existing immutable artifacts are preserved. Iteration renderer
  metadata now records the export policy and DPI.
- Added compact-export regressions and updated editable-text coverage; updated
  the plotting guide to explain raster resolution and object-count/byte-size
  tradeoffs. The 261016 example fell from 556 to 132 XML elements, 248 to 4 groups,
  with 49 editable text elements and two image layers. Bytes increased from
  56,189 to 107,658. Visually checked the result in Inkscape using `/tmp` outputs.
- All 73 focused SVG, recipe, editor, workspace and fit-export tests passed,
  as did Marimo check. Inkscape renders before/after group cleanup were
  pixel-identical; a 2,000-point scatter becomes one data image. Existing
  experiment artifacts were not rewritten.


### Export SVG labels as editable text

- Scoped `svg.fonttype: none` to shared canonical/on-demand SVG exports, recipe
  previews/iterations, and interactive-fit SVG exports. All data geometry stays
  vector; PDF/PNG rendering and global styles are unchanged. Existing saved
  artifacts are retained.
- Updated `plotting_functions.py`, `plot_recipe_adapter.py`,
  `interactive_fit_evidence.py`, the plotting engineering guide, and SVG/export
  tests. Verified title/axis/legend text, MathText spans, global-setting reset,
  PDF isolation, and interactive-fit export integrity.
- Re-rendered the 261016 intensity plot in `/tmp`: 1,493 → 556 XML elements,
  113,824 → 56,189 bytes, and 0 → 49 SVG text elements. Visually checked both
  versions through Inkscape. No experiment artifacts were changed.
- All 67 focused SVG-text, recipe-adapter, plot-workspace, plot-editor, and
  interactive-fit evidence tests passed.


### Prevent repeated setup saves and bound backup history

- Reproduced the catalog-refresh/save feedback loop in the installed Marimo
  runtime, then replaced the setup Save run-button with a stable click counter.
  Clicks are consumed before validation/writing; saved feedback persists and the
  navigation/catalog handoff runs only for a newly consumed click.
- Skip unchanged saves using workbook-content comparison that ignores ZIP and
  created/modified timestamps, exact YAML text, and normalized condition plans.
  Retain at most 10 distinct complete backups, including the prior condition
  plan; preserve incomplete or unrecognized history and rollback on file-write
  failure.
- Updated `main_hub.py`, `integrated_setup.py`, new `setup_persistence.py`, the
  setup review/view controls, and `docs/engineering/main-hub.md`. Added service
  persistence/retention and real Marimo-kernel reactivity regressions; adjusted
  control-factory coverage for the stable Save button.
- Verification uses temporary runs and mocked writes in the Marimo kernel;
  scientific run data and outputs remain untouched. Restart an already-running
  Main Hub to load these notebook/control changes.
- All 35 focused setup/configuration tests and Marimo check passed. Broader
  hub checks passed 92 of 96 tests; all four remaining failures were reproduced
  unchanged from `HEAD` in an isolated baseline (workspace-tab count, source
  selector default, and two plot-editor mock fixtures).

## 2026-10-14

### Honor exact canonical ranges during condition auto-fit

- Fixed `plot_editor.py` dropping numeric X/Y limits equal to the canonical
  baseline when auto-fit is enabled. Numeric bounds now remain explicit; `auto`
  requests autoscaling. Recreated/imported auto-fit edits with omitted bounds
  show `auto` rather than misleading canonical numeric fields.
- Added exact-range/render and saved-edit regressions in `test_plot_editor.py`,
  editor guidance, and workflow documentation. Verified the actual 261012
  plot (1) v4 renders exactly `[0.17497694316787282, 1.215724839009335]`.
  Existing v3/v4 artifacts are untouched.
- All 47 focused editor/adapter tests and Marimo check passed. Browser QA loaded
  v4, entered the exact range, and confirmed it in the review JSON and preview
  without saving a new iteration.

## 2026-10-13

### Stabilize Apply after a paste

- Confirmed typing/pasting recreated Apply's UI instance. Separated a stable
  click-counter button from the reactive action and feedback in `main_hub.py`, so an
  immediate click uses current values rather than a replaced callback widget.
  Pending restoration now gives an explicit retry warning instead of a no-op.
  Each click is consumed before restoration to prevent repeated application.
- Updated action/button regressions in `tests/test_plot_editor_controls.py`
  and the interactive plot workflow.
- Verified immediate paste/one-click Apply with unchanged button identity,
  Undo/Redo, editable settings, invalid input warning, and retry in the browser.
  All 42 focused control/editor/history tests, Marimo check and HTML export
  passed; no saved plot was changed.

### Apply portable visual options to editable controls

- Removed pasted-JSON precedence from the preview builder. Added explicit
  Apply visual options: validates compatibility/rendering, translates supplied
  settings into visible controls, preserves unspecified values, and records one
  undoable change. Invalid Apply leaves controls/history unchanged.
- Reused the pure saved-edit field adapter in `plot_editor.py`, fixing grid
  replay and preserving independent styles/auto-fit during partial application.
  Synchronized palette endpoint state and measured Bar-time snapping.
- Updated `main_hub.py`, the editor view, workflow/architecture docs, and service
  and callback regressions. Existing saved artifacts are untouched.
- Verified 64 focused service/adapter/control/history tests, Marimo check,
  and HTML export. Browser QA covered inert paste, populated controls, invalid
  Apply/recovery, editing after Apply, and one-step Undo/Redo. No plot was saved.

### Keep override review from enlarging the graph

- Reproduced review expansion: unwrapped read-only JSON forced a flex item's
  intrinsic width from 1344px to 4473px, tripling the preview's height.
- Soft-wrapped the review output and bounded actual pane wrappers in
  `views/plot_editor.py` and `views/plot_editor.css`. Scientific figure sizes
  and saved artifacts are untouched. Added layout regression coverage and
  updated the workflow documentation.
- Browser QA confirmed identical preview dimensions before/after opening review,
  applying valid JSON, and reviewing again; bottom save controls remained
  reachable. All 29 focused control/editor tests and Marimo check passed.

### Soft-wrapped Master Visual Override

- Extended `views/plot_editor.css` to soft-wrap the Master Visual Override
  CodeMirror input while retaining its original JSON contents. Other code
  editors are unchanged. Updated the scoped-style regression and workflow docs.
- Browser QA verified a valid long payload stays one logical line, wraps
  visually, and has no horizontal editor overflow. All 28 focused control/editor
  tests and Marimo check passed; no plot iteration was saved during QA.

### Responsive Condition presets bar

- Added `functions/main_hub/views/plot_editor.css` and registered it in
  `main_hub.py`. Preset labels wrap, and the selector grows vertically while
  staying bounded by the editor pane; unrelated dropdowns are untouched.
- Added a scoped-CSS/loading regression in `tests/test_plot_editor_controls.py`
  and updated the interactive plot workflow. Browser QA confirmed long and
  multiple selected labels wrap with no page overflow at 900px and 1100px,
  and verified preset application. All 17 focused control/history tests,
  Marimo check and HTML export passed.

### Delta-based Plot Editor Undo/Redo and editable condition presets

- Added Undo/Redo left of the pane-width slider, restoring plot fields,
  palette endpoints, selections and styles through session-local history.
  `plot_edit_history.py` stores bounded reversible leaf changes rather than
  full snapshots per edit; context changes and new branches are handled safely.
  A restoration acknowledgment prevents replay from destroying Redo.
- Added `condition_presets.py` and the Condition presets multiselect/Apply
  action. Presets group recorded metadata values, combine by union, and include
  all positive/negative controls. Subsequent checkbox/style edits are independent
  and undoable; style widgets no longer reset on selection changes.
- Updated `main_hub.py`, the editor view, architecture and workflow docs;
  added history, restoration, nullable-input, context, and preset regressions.
  Browser QA verified title Undo/Redo, parameter_2_value=100 plus all controls,
  retained custom colors, independent control removal, and selection replay.
  No saved plot, config, data, or evidence file was changed during QA.
- Verified 68 focused history/preset/editor/adapter/iteration/view tests,
  Marimo check and HTML export. History records invalid raw text and cleared
  numeric fields without forcing a full parameter snapshot per step.

### Restore standard unique colors with Gradient Off

- Removed the flat HEX control/default from the Plot Editor. Shared color
  rules in `plot_gradients.py` now map all linked conditions to the standard
  categorical cycle when gradients are disabled, with stable full-condition
  ordering across filtering and individual HEX override precedence.
- Aligned line/bar condition-field defaults and marker-only reload behavior
  in `plot_editor.py` with the renderer. Gradient-on control colors remain
  independently configurable. Updated `main_hub.py` labels and guidance.
- Split differently colored grouped legend entries into condition swatches
  and made bar swatches prefer bar faces over replicate-point colors in the
  recipe adapter. Scientific data and existing immutable artifacts are untouched;
  explicit legacy flat payloads remain replayable.
- Updated workflow documentation and editor/control/adapter regressions;
  verified 57 focused tests, Marimo check and HTML export.

### Keep all manual Plot Editor input failures recoverable

- Separated preview-input warnings from fatal recipe-load errors in
  `main_hub.py` and `views/plot_editor.py`. Invalid input preserves visible
  controls and the last valid preview for the same canonical index; all save
  paths remain blocked until correction, including a forced button action.
- Hardened input conversion/render error boundaries in `plot_editor.py`,
  finite-number and bounded duty-cycle validation in `plot_recipe_adapter.py`,
  and the typed Bar-time callback. No plots, configs, evidence, or run data
  are changed by these validation paths.
- Added regressions spanning incomplete/malformed JSON, limits, palette/control
  HEX fields, all font-size fields, dimensions, invalid rendered text,
  light-schedule fields, typed times, cache identity, recovery, and save guards.
  Updated `docs/engineering/interactive-plot-iterations.md`.
- Verified 27 editor/control tests and 21 adapter tests, Marimo check and HTML
  export. The broader view suite retains two pre-existing mock errors caused
  by preview fixtures without recipe metadata; the new warning-view check
  passes.

## 2026-10-07

### Keep invalid condition edits local to the Plot Editor

- Added per-condition style validation before preview rendering. Invalid style
  cells are outlined and annotated in the Conditions table, with a corrective
  error callout below the table.
- The Plot Editor retains the last valid live preview while a condition cell is
  invalid, disables the invalid preview/save path, and no longer replaces the
  full editor with a reload-triggering error state.
- Verified 20 focused editor tests, Marimo check, and HTML export. Existing
  local SVG deletions and untracked notes were not changed.

### Keep custom bar colors and grouped legend swatches in sync

- Aligned experimental bar condition cells with the gradient-off flat color
  that the plot preview actually renders, so a displayed HEX value cannot be
  silently replaced by the flat fallback. A custom HEX entry now remains an
  explicit, reliable per-condition choice even when it matches a bar's former
  canonical color.
- Updated grouped patch legends to resolve their swatch from the rendered
  linked bar style, including per-bar condition colors, rather than retaining
  a stale captured facecolor. Added editor and adapter regressions for both
  behaviors.
- Verified 41 focused plot-editor and recipe-adapter tests. Existing local
  SVG deletions and untracked notes were not changed.

## 2026-10-06

### Correct redmap r4 endpoint import and process the run

- Diagnosed failed attempt `20261006-142526-549ce609`: the time-series
  importer was selected for an endpoint OD600/Luminescence Results grid.
- Changed `261006_redmap_test_r4/master_config.yaml` to the snapshot importer
  with 96-well geometry. Corrected the run-local raw workbook's B4 experiment
  label from r5 to r4, retaining a byte-original source backup under
  `.source_metadata_backups/20261006-143116/`; the Drive export is unchanged.
  The XML correction changes one shared-string value only, preserving every
  other workbook component, measurement, style, and merged range.
- Verified 102 readout/well mappings and completed Import, Transform,
  Plotting, and Reporting successfully in 4.71 seconds. The record validates
  cleanly. Blank controls B1/D1 have non-positive blank-corrected OD600, so
  their OD-normalized values remain unavailable rather than dividing by zero.
- Added importer-selection and source-preservation guidance to
  `docs/engineering/data-import.md`. Run data/config/results remain local and
  ignored; no reusable importer code was changed.

## 2026-10-05

### Confirmed run renaming from Edit Run

- Added the saved-run rename section, metadata preview, typed-name/checkbox
  confirmation, and editor/catalog/Study Hub handoff in `main_hub.py` and
  `views/setup_rename.py`; source selection follows the selected renamed run.
- Added `run_rename.py` for preflight, metadata backups, atomic replacements,
  family dossier refresh, managed historical links, and rollback. Added
  `run_identity.py` and discovery guards to prevent duplicate alias runs and
  retain exact-hash IF provenance without rewriting historical artifacts.
- Added 14 rename regressions covering identity/CSV hashes, custom titles,
  canonical/companion links, collisions, confirmation, active jobs/fit locks,
  stale previews, injected failures, family interpretation, and immutable
  IF/plot preservation. Updated architecture and Main Hub workflow docs.
- Verified 153 focused rename/setup/record/family/fit/plot tests, Marimo check,
  and HTML export. Broader suites retain two unrelated failures: a mocked-chart
  widget lacks `.value`, and an old tab-count assertion expects three instead
  of four. The relevant chart and tab-definition cells are unchanged.
  No real experiment run was renamed during feature development.

### Build new-run YAML before the final setup save

- Moved the new-draft configuration builder ahead of the final setup-save
  controls in `main_hub.py` and the setup/config views. It uses the draft's
  name and geometry, not an existing selected run; standalone writes are
  unavailable for unsaved drafts.
- Extended `config_builder.py` with a draft geometry override and
  `setup_session.py` with validated new-run YAML save requirements. The
  existing atomic setup save now includes that YAML before the processing
  handoff. Clone/edit behavior and overwrite safeguards remain unchanged.
- Added `tests/test_new_setup_config.py` and setup-session/view regressions;
  documented the workflow in `docs/engineering/main-hub.md`. Verified 43
  focused tests, Marimo check, and HTML export.

### Independent gradient and per-condition plot colors

- Added the Use Gradient checkbox, Blue/Green/Red/Custom selectors, and editable
  HEX endpoints in `main_hub.py` and `views/plot_editor.py`; switching palettes
  or toggling does not reset endpoint or condition-style widgets.
- Added pure palette/provenance/color rules in `plot_gradients.py`, adapter
  validation/rendering, and editor save/reload/Master Override support. Individual
  colors override gradients; marker-only edits leave palette colors active.
  Bar condition colors are now editable without changing other bars.
- Extended editor, adapter, and widget tests; updated architecture and
  `docs/engineering/interactive-plot-iterations.md`. Scientific data, canonical
  outputs, and unrelated working-tree changes are preserved.
- Verified 48 focused editor/widget/renderer/iteration tests, Marimo check,
  and HTML export. Pure palette rules are isolated from reactive controls and
  persistence rather than embedded in the notebook.

### Experimental-only gradients, control HEX colors, and point borders

- Updated `plot_gradients.py` to classify conditions from producer metadata,
  exclude negative/positive controls from gradient interpolation, and support
  explicit flat experimental and independent control-class colors.
- Updated `plot_editor.py`, its view, and `main_hub.py` with editable flat,
  negative, and positive HEX fields plus a black data-point border checkbox.
  Individual condition colors retain precedence; bar replicate faces and bands
  no longer receive palette colors.
- Extended `plot_recipe_adapter.py` with validated/reloadable point borders,
  per-point scatter-color preservation under filtering, and an error-bar cap
  safeguard. Updated renderer/editor/widget tests and added
  `tests/test_plot_control_colors.py` for mixed-role, point, border, and cap
  regressions. Documented contracts in the interactive plot-iterations guide.
- Verified 54 focused tests, Marimo check, and HTML export; preserved scientific
  data, canonical artifacts, existing saved SVGs, and unrelated local changes.

### Redmap r4 date correction

- Renamed local run `261005_redmap_test_r4` to `261006_redmap_test_r4`
  and its canonical Markdown file. Updated the experiment date/IDs, active
  config input filename, setup metadata, empty evidence-manifest ID, and
  normalized layout run IDs plus the corresponding recorded CSV hashes.
- Confirmed clean experiment-note validation, 96 layout rows, and successful
  Hub discovery/edit loading. Both XLSX workbooks and all scientific settings
  remain unchanged; the historical `master_config.before-main-hub.yaml` backup
  is preserved. Run artifacts remain local/Git-ignored; no processing was run.

## 2026-10-02

### Editable bar values and retained uncertainty bars

- Added a Show data values on bars toggle and a Data-value font size control to
  the plot editor's font-size dictionary; both persist with visual iterations.
- Kept error-bar segments and caps aligned to their repacked bar positions
  whenever the condition selection changes.
- Added a 50%-alpha white background behind bar-value labels for contrast over
  error bars.

### Responsive widths for filtered bar plots

- Repacked selected editable-bar categories into consecutive positions and
  expanded each to the normal 80% category width, so filtered previews no
  longer leave skinny bars separated by stale empty slots.

### Plot-editor title font size

- Added a title-size control to the plot editor's Font sizes list. It starts
  from the captured title style and persists through preview, saved iteration,
  recreation, and Master Visual Override flows.

### Legacy plot legend identity editing

- Enabled the plot-editor identity checklist for legacy recipes that retain
  condition `label_metadata`: parameter names, values, and units are derived
  from their recorded labels without changing condition grouping.
- When an old recipe's legend lacks links, it now uses an unambiguous recorded
  leading condition name to restore those links. Recipes with genuinely absent
  or ambiguous metadata still request a plotting rerun.

### Interactive curve-fit chart labels and fit legend

- Added editable Title, X-label, and Y-label controls to the Interactive Curve
  Fit view. They update both live Plotly charts and are saved with approved IF
  records, then restored when a saved fit is re-edited.
- Live fit legends now include the fitted equation, diagnostics, and parameter
  estimates at Plotly's stable upper-right best-equivalent location. Static
  SVG/PNG exports continue to use Matplotlib's literal `loc="best"` legend.
- Added chart-label/legend coverage to the parameter-response interactive-fit
  test.

## 2026-09-30

### Plot-editor legend fields and independent typography

- Added a Legend label fields multiselect matching the bar-label choices, and
  five independent point-size controls for ticks, axis labels, and legends.
- Kept rendering/validation in the plot adapter, defaults and persistence in
  the editor service, and presentation/reactive wiring in the view/notebook.
- Preserved baseline styles, scientific identities, filtered/grouped legend
  provenance, saved iterations, recreation, and Master Visual Override copying.
- Added renderer, editor round-trip, and view coverage; documented the override
  contract in `docs/engineering/interactive-plot-iterations.md`.
- Changed `main_hub.py`, `functions/main_hub/plot_editor.py`,
  `functions/main_hub/plot_recipe_adapter.py`, its plot-editor view, and the
  corresponding renderer/editor/view/notebook-controls tests.
- Verified plot suites and reactive widget wiring, Marimo check, and HTML
  export. Two pre-existing preview-view fixture failures still need recipe
  metadata in their mocks; both reproduce using the committed view.

### Legend dropdown follows producer identities

- Corrected the dropdown to use each plot's actual legend identity components,
  including separate parameter names/values/units and control status, rather
  than the bar x-label field list. Parameter-response curves expose their
  selection/reference identity components instead.
- Added pure field/formatting rules in `functions/plotting/legend_labels.py`;
  captured raw components and producer catalogs in plot recipes, Lum contexts,
  shared legend construction, and MIC curves. Added explicit MIC legend links.
- Updated `main_hub.py`, the editor/adapter services, plotting producers,
  renderer/editor/widget tests, `tests/test_legend_labels.py`, and
  `tests/test_parameter_response.py`. Font controls remain unchanged; existing
  `legend_label_fields` sidecars retain their old rendering/recreation behavior.
- Documented `legend_identity_fields` and the legacy-rerun requirement in
  `docs/engineering/interactive-plot-iterations.md`.
- Verified 86 focused plot/legend/parameter-response/producer tests, Marimo
  check, and HTML export. Left experiment artifacts and unrelated work untouched.

### Reload and revise Interactive Curve Fits

- Added a saved-IF selector/reload action, restored model/source/X/rationale
  inputs and compatible calculations, and editable numeric X endpoints in
  `main_hub.py` and its interactive-fit view. Rationale no longer resets when
  the range/readiness changes.
- Added `functions/main_hub/interactive_fit_reload.py`; extended
  `interactive_fit_records.py` with locked, optimistic-concurrency-checked
  revision saves under the same IF ID and save-time data validation.
- Extended `functions/experiment_records/interactive_fit_evidence.py` to
  validate/discover revisions and export each exact revision independently.
  Original fit records, derivatives, and curated evidence are preserved.
- Added record/reload/conflict/data-change/evidence/widget tests, plus
  parameter-response and view coverage. Updated `docs/architecture.md` and
  `docs/engineering/interactive-curve-fit.md`; verified focused tests and
  Marimo check/export without changing user experiment artifacts.
- Verified 33 focused tests and read-only reload compatibility for six existing
  IF records. Historical-data mismatches require recalculation; a separate
  saved-snapshot preview remains available without reading current observations.

### Within-plate replicate labels

- Updated `functions/main_hub/integrated_setup.py` so editable Plate Layout
  cells end with `RepX` from each well's replicate field, without changing
  saved workbook labels or scientific layout data.
- Added final-line, unassigned-well, integral-float, and non-mutation coverage
  in `tests/test_integrated_setup.py` and widget payload coverage in
  `tests/test_main_hub_control_factories.py`; documented behavior in
  `docs/engineering/main-hub.md`. Setup suites pass; the unrelated process
  source-selector factory test still fails because its initial value is empty.

## 2026-09-29

### Historical run-record consolidation and completion checklist

- Consolidated existing narrative content in 15 canonical run notes dated
  260515 onward, retaining schema headings and scientific wording. Left two
  template-only 260929 records and five companion mirrors unchanged.
- Preserved duplicate conclusion/direction IDs as explicit references,
  separated review state from scientific confidence, and normalized existing
  decision/observation content without inventing missing fields.
- Added `docs/experiments/run-record-completion-260515-onward.md` and linked it
  from the experiment index; documented compatibility conventions in
  `docs/engineering/experiment-records.md`.
- Run-note changes and pre-edit backups remain local/Git-ignored. Generated
  blocks and evidence/plate artifacts were preserved; candidate validation
  introduced no new issues. Existing missing-source warnings are tracked in
  the checklist.

### Responsive curated-evidence inputs

- Bounded the Evidence source dropdown and caption in a responsive grid that
  stacks on narrow panels, preventing long source labels from overlapping the
  caption without changing source paths or figure IDs.
- Updated `functions/main_hub/views/record_editor.py`,
  `tests/test_main_hub_record_editor_view.py`, and
  `docs/engineering/main-hub.md`.

### Plate layout bulk field deselection

- Added **Uncheck All** beside **Check All** in the Experiment Hub plate-layout
  value editor, clearing only field checkboxes without changing values or wells.
- Updated `main_hub.py`, `functions/main_hub/views/setup.py`,
  `tests/test_main_hub.py`, `tests/test_main_hub_setup_views.py`, and
  `docs/engineering/main-hub.md`; covered bulk callbacks and rendered controls.

### Parameter-response plots and interactive fitting

- Generalized `functions/plotting/MIC_graph.py` and its YAML defaults to draw
  every wavelength against numeric Parameter 1, derive axis names/units, keep
  measurement times separate, and generate per-wavelength bars using the
  existing `bar_graph.py` renderer and configuration.
- Added `functions/parameter_series.py` for shared fixed-condition grouping;
  extended the interactive fit catalog, view, saved-record provenance, and
  `main_hub.py` with an Elapsed time / Parameter 1 X-variable selector.
- Added parameter-fit, immutable save/export, time-mode compatibility, and
  multi-wavelength plotting coverage in `tests/test_parameter_response.py`.
- Updated `docs/engineering/interactive-curve-fit.md` with the grouping,
  configuration, and compatibility contracts. Verified the local
  `260929_pbs_standard_r1` curves and bars, eight-point OD600 parameter fits,
  and automatic line X limits in its Git-ignored configuration.

### Single-wavelength endpoint import

- Added `functions/data_import/platereader_single_wavelength.py` and its YAML
  configuration block, plus regression tests in
  `tests/test_platereader_single_wavelength.py`.
- Documented the endpoint input contract in `docs/engineering/data-import.md`.
- Updated the local, Git-ignored `260929_pbs_standard_r1/master_config.yaml`
  to select OD600 from its endpoint workbook after the failed time-series
  attempt `20260929-143209-daf8007f`.
- Verified Import → Transform on the real workbook and checked all 96 saved
  OD600 values against the raw grid. Analysis and plotting remain for follow-up.

### Files Changed

- `experiment_data/260929_mag_test_r5/` (local run data; Git-ignored)
- `docs/history.md`

### Summary

- Renamed local run `260929_pbs_lum_test_r1` to `260929_mag_test_r5`, updated
  its run-local metadata, record identity, evidence manifest, and normalized
  plate-layout run ID, and set its active `master_config.yaml` to the
  `260811_mag_test_r4` configuration with the new run workbook filename.

## 2026-09-28

### Files Changed

- `main_hub.py`
- `functions/experiment_records/record_editor.py`
- `tests/test_experiment_record_editor.py`
- `experiment_data/260922_redmap_test_r3/260922_redmap_test_r3.md`
- `docs/engineering/main-hub.md`
- `docs/history.md`

### Summary

- Changed Run Hub Experiment Record narrative editing to a fixed-height,
  responsive multiline field. Long prose wraps at the current panel width and
  scrolls vertically rather than forcing horizontal scrolling or widening as
  text is entered.
- Fixed Experiment Record Results editing to ignore generated `FNN` headings
  in the Curated evidence gallery. Those figures are no longer misclassified
  as `ONN` Results entries when saving an observation.
- Repaired the `260922_redmap_test_r3` record's duplicated empty Curated
  evidence gallery markers, restoring safe evidence curation for its first
  `F01` snapshot.

## 2026-09-23

### Files Changed

- `functions/main_hub/plot_editor.py`
- `functions/main_hub/views/plot_editor.py`
- `main_hub.py`
- `tests/test_plot_editor.py`
- `docs/engineering/main-hub.md`
- `docs/history.md`

### Summary

- Fixed Plot Editor explicit light intervals in minutes being converted twice
  before preview rendering. Saved edits now retain the entered schedule units,
  while rendering converts them to the hour-based time axis exactly once.
- Added one-line, copy-pasteable Master Visual Overrides. A reviewed visual
  treatment can now be applied to a plot with the same producer and series
  layout; incompatible plot types are rejected before preview or save.

## 2026-09-18

### Files Changed

- `functions/main_hub/plot_editor.py`
- `tests/test_plot_editor.py`
- `docs/history.md`

### Summary

- Made the Plot Editor saved-edit selector include verified current-baseline
  versions as well as stale versions, with their baseline status displayed.
- Fixed Plot Editor previews for point-only condition plots: disabled shared-
  artist table placeholders are now ignored instead of being treated as line
  style edits.
- Made per-replicate line plots condition-editable: one condition-table style
  now updates every replicate line for that condition. New Lum plots persist
  explicit links; safely structured historical replicate recipes upgrade those
  links in memory for immediate editing.
- Changed stale-iteration comparison to show the live preview first, with the
  previous stale graph directly below in a collapsed section.
- Restored saved per-condition line colors, line styles, and markers into the
  Plot Editor condition-table cells when replaying a stale iteration. Advanced
  JSON now retains only series properties that the table cannot represent.
- Added a regression test covering a stale iteration with a saved condition
  style, including a live re-render from the restored table fields.

## 2026-09-22

### Files Changed

- `functions/main_hub/plot_recipe_adapter.py`
- `tests/test_plot_recipe_adapter.py`
- `docs/engineering/main-hub.md`
- `docs/history.md`

### Summary

- Made Plot Editor regenerate continuous linear time-series x-axis ticks and
  labels after an explicit x-limit edit, so short ranges retain useful
  sub-hour labels instead of replaying the canonical plot’s stale tick grid.

## 2026-09-16

### Files Changed

- `main_hub.py`
- `functions/main_hub/family_browser.py`
- `functions/main_hub/synthesis_browser.py`
- `functions/main_hub/views/study.py`
- `tests/test_main_hub_family_browser.py`
- `tests/test_main_hub_synthesis_browser.py`
- `docs/engineering/main-hub.md`
- `docs/experiments/syntheses/redmap-test/v1.md`
- `docs/experiments/syntheses/nluc-test/v1.md`
- `docs/experiments/syntheses/nbit-test/v1.md`
- `docs/experiments/syntheses/mag-test/v1.md`
- `docs/history.md`

### Summary

- Added chronological `FaNN` indexes to Study Hub families, based on each
  family’s first canonical run, and a multi-select scope control for choosing
  one or more families for a future synthesis.
- Added a read-only Family Syntheses section that discovers immutable
  scope/version Markdown snapshots, displays their provenance, and opens a
  selected synthesis without modifying it.
- Smoke-tested the Family Synthesis workflow with `redmap-test` `v1`, an
  immutable two-run snapshot that links its recorded hypotheses, conclusions,
  figures, next experiment, and evidence-bounded synthesis notes.
- Created `nluc-test` `v1` from its three canonical runs, preserving all 15
  curated figure links and the distinction between accepted conclusions,
  reviewed interpretations, and the unresolved 18-hour follow-up.
- Created `nbit-test` `v1` from five canonical runs, preserving all 19
  curated figure links and separating condition-specific kinetic findings
  from unresolved protocol and mechanism confounders.
- Created `mag-test` `v1` from four canonical runs, preserving all nine
  curated figure links and distinguishing the repeated-light response from
  unresolved plate, feedback, growth, and normalization confounders.

## 2026-09-15

### Files Changed

- `main_hub.py`
- `master_main.py`
- `functions/data_import/platereader_mix.py`
- `functions/data_import/platereader_mix.yaml`
- `docs/engineering/main-hub.md`
- `docs/experiments/families/*.md`
- `docs/experiments/family-synthesis-index.md`
- `docs/history.md`

### Summary

- Made the Set Up Experimental condition plan durable. Non-empty plans reload
  from the canonical experiment note when a run is cloned or edited, and the
  table is padded back to its editable six-row minimum. Markdown and CSV
  downloads are now shown only after at least one condition row is filled.
- Fixed condition-plan reload for runs with more than six rows; these retain
  all existing rows rather than trying to create an invalid zero-row pad.
- Made the Conclusions evidence selector resilient to stale `FNN` references.
  It now initializes from the selector's display keys and ignores figures no
  longer present in the curated manifest, rather than crashing Main Hub.
- Added the verified plotting-label migration and rerun roadmap. It names the
  code boundaries, all dated runs from `260515` onward, raw-input readiness,
  source-pairing gates, and per-run regeneration checks.
- Added the first Step 4 label seam: plotting can now compose bar x labels
  from canonical metadata while retaining transformed labels as a fallback for
  historical configurations and artifacts.
- Extended the same compatibility path to Lum graph bar pages and their
  recipe metadata, preserving current output while enabling plot-local labels.
- Added the Run Hub Plot Editor x-label checklist. It saves a plot-local,
  immutable visual override and remains compatible with recipes created before
  label metadata was captured.
- Made the mixed snap/timeseries importer accept optional `snap_source_file`
  and `time_source_file` configuration keys. Pinned source files are validated
  against `raw_data/`; the snap source must resolve to OD600 or OD700. Omitted
  keys retain the existing interactive selection flow.
- Corrected the pipeline dispatcher to preserve mixed import bundles instead
  of treating them as the single-source `(dataframe, wavelength_list)` tuple.
- Migrated and reran all 18 experiment folders dated `260515` through `260911`.
  Each completed its enabled Import, Transform, Analysis, Plotting, and
  Reporting stages using its new plot-label selection and regenerated results.
- Migrated the same plot-label mapping into 36 dated run-local configurations
  from `250701` through `260416`. Those older configurations were validated
  but intentionally not rerun.
- Backfilled non-empty generated condition-plan blocks into the 16 run-local
  experiment notes from `260515` through `260811` that did not already have
  one. Each table was deduplicated from its persisted nonblank plate-layout
  conditions; the authored plans in `260804` and `260911` were preserved.
- Regenerated the Stage 9 family dossiers from the current canonical records.
  Study Hub now includes the new `redmap-test` family (runs `260911` and
  `260917`) and the fourth `mag-test` run (`260811`), with existing dossier
  source links synchronized to their canonical records.

## 2026-09-11

### Files Changed

- `master_main.py`
- `docs/engineering/data-flow.md`
- `docs/history.md`
- `functions/readouts.py`
- `functions/df_transform/data_transform.py`
- `functions/data_analysis/curve_fit.py`
- `functions/plotting/bar_graph.py`
- `functions/plotting/line_graph.py`
- `functions/plotting/CFU_graph.py`
- `functions/plotting/MIC_graph.py`
- `functions/plotting/lum_graph.py`
- `functions/plotting/zzlegacy/bar_graph.py`
- `tests/test_readouts.py`

### Summary

- Fixed background Main Hub pipeline runs aborting during Data Analysis when
  Matplotlib tried to start the unavailable macOS Qt GUI backend. Pipeline runs
  now default to the headless `Agg` backend, while honoring an explicit
  `MPLBACKEND` override.
- Reran `260911_redmap_test_r1`; Import, Transform, Analysis, Plotting, and
  Reporting all completed successfully.
- Made OD600/OD700 selection independent of plate-reader read order. Reporter
  ratios now use OD600 when present, otherwise OD700, across the transform and
  graph modules. Implicit curve fitting now prefers a non-OD measurement when
  several numeric readouts are available.
- Made two-source OD normalization reproducible and safe: source filenames are
  retained by Main Hub, importers reject a non-OD reference source, configs can
  pin both source roles, and ratios with missing/non-positive blank-corrected
  OD are recorded as missing rather than infinite.
- Fixed automatic bar-chart limits to leave label headroom above bars. The
  auto range remains data-faithful; log scaling is appropriate for genuine
  multi-order-of-magnitude reporter ranges.
- Fixed Main Hub plot-editor auto-fit to regenerate y-axis tick labels and
  horizontal grid lines instead of replaying the canonical plot's stale grid.

## 2026-09-10

### Files Changed

- `main_hub.py`
- `docs/engineering/main-hub.md`
- `docs/references/experiment-record-entry-guide.md`
- `docs/engineering/experiment-records.md`
- `docs/index.md`
- `docs/history.md`

### Summary

- Fixed the plot editor's empty condition table raising `Column 'Condition ID'
  not found in table` and blocking dependent Hub cells. Column-specific
  visibility, width, and wrapping settings now apply only to populated tables.
- Added a linked authoring guide for every structured research-record entry,
  including exact fields, fictional examples, numbering/status conventions,
  curated figures, prose sections, and generated-content boundaries.

## 2026-08-25

### Files Changed

- `README.md`
- `docs/history.md`

### Summary

- Added a root README that summarizes the experiment-processing pipeline,
  local Main Hub, run layout, Pixi commands, documentation entry points, and
  version-control boundary for generated experiment data.

## 2026-08-21

### Files Changed

- `functions/main_hub/interactive_curve_fit.py`
- `functions/main_hub/interactive_fit_records.py`
- `functions/experiment_records/interactive_fit_evidence.py`
- `functions/experiment_records/manual_evidence.py`
- `functions/main_hub/views/interactive_curve_fit.py`
- `functions/main_hub/views/results.py`
- `main_hub.py`
- `pixi.toml`
- `pixi.lock`
- `requirements-main-hub.txt`
- `tests/test_interactive_curve_fit.py`
- `tests/test_interactive_fit_records.py`
- `tests/test_interactive_fit_evidence.py`
- `tests/test_main_hub_views.py`
- `docs/engineering/interactive-curve-fit.md`
- `docs/engineering/main-hub.md`
- `docs/architecture.md`
- `docs/history.md`

### Summary

- Completed Stage 3 of the Interactive Curve Fit workflow. The new read-only
  Run Hub catalog discovers only finalized time-series data, lists full
  `unique_label` base conditions and labeled raw/normalized mean outputs with
  their exact columns, pairs replicate and SD data, and reports model/range
  compatibility before fitting. It does not add UI or write artifacts.
- Completed Stage 4 of the Interactive Curve Fit workflow. Run Hub now offers
  complete-condition, finalized-output, and model selection beside a Plotly
  time-series chart of replicate points and aggregate mean/SD. Its horizontal
  brush snaps inclusively to persisted timepoints and updates readiness
  feedback without fitting, saving, or changing any pipeline artifact.
- Completed Stage 5 of the Interactive Curve Fit workflow. **Calculate fit**
  now explicitly fits only the snapped aggregate range through the shared
  pipeline fit core, retaining standard deviations for display. The resulting
  chart colors selected versus excluded observations, limits the overlay to the
  fitted range, and reports the model equation, parameter uncertainty, RMSE,
  MASE, R², point count, and applicable derived metrics. Results remain
  in-memory and never change pipeline artifacts.
- Corrected the Interactive Curve Fit Markdown summary so model, equation, and
  fitted-range fields render as separate lines rather than displaying literal
  `\\n` text.
- Completed Stage 6 of the Interactive Curve Fit workflow. The existing
  readiness gate now names the selected model assumption and keeps fitting
  unavailable for too-short or domain-invalid ranges. Convergence and model
  suitability failures receive actionable messages, and the optional
  selected-range rationale is displayed with its in-memory fit but is not yet
  persisted.
- Completed Stage 7 of the Interactive Curve Fit workflow. A successful fit
  now requires explicit review before it can be saved as a new immutable
  run-local `results/interactive_fits/IFNN.json` record. Each artifact locks
  its identifier and atomically records the exact selected input values and
  fingerprint, source columns/workbook, model/parameters/diagnostics/curve,
  chart settings, rationale, timestamp, and configuration/code revisions.
  It never writes raw data, finalized workbooks, canonical figures, existing
  results, or `master_config.yaml`.
- Completed Stage 8 of the Interactive Curve Fit workflow. Approved `IFNN`
  records can now be explicitly exported to SVG or PNG from their own saved
  payload, with an immutable derivative sidecar. A verified `IFNN.svg` can be
  selected in Experiment record and promoted to the next `F0X` snapshot; the
  evidence manifest/gallery preserve its fit, export, model, and source-data
  provenance. This does not alter a canonical pipeline curve-fit
  configuration.
- Updated interactive-fit SVG/PNG exports so the legend title retains the
  saved model equation, available fit diagnostics, and fitted parameter
  estimates with standard errors, consistent with the configured curve-fit
  diagnostic convention.
- Completed Stage 9 validation and rollout for Interactive Curve Fit. The
  focused suite now compares each registered interactive model family against
  the configured pipeline fit on the same grouped-mean data, and verifies
  actionable failures for legacy workbook layouts, incomplete finalized data,
  missing compatible outputs, and replicate-display incompatibility. Existing
  tests retain coverage for selection snapping, invalid ranges, persistence,
  stale derivative rejection, export integrity, and evidence promotion.

## 2026-08-19

### Files Changed

- `main_hub.py`
- `functions/main_hub/views/run_artifacts.py`
- `functions/main_hub/plot_workspace.py`
- `functions/main_hub/run_artifacts.py`
- `tests/test_main_hub.py`
- `tests/test_main_hub_views.py`
- `tests/test_run_artifacts.py`
- `tests/test_plot_workspace.py`
- `docs/engineering/main-hub.md`
- `docs/engineering/interactive-plot-iterations.md`
- `functions/main_hub/plot_editor.py`
- `functions/main_hub/plot_recipe_adapter.py`
- `functions/main_hub/views/plot_editor.py`
- `functions/plotting/plot_recipes.py`
- `functions/plotting/lum_graph.py`
- `functions/plotting/lum_graph.yaml`
- `functions/plotting/line_graph.py`
- `functions/plotting/line_graph.yaml`
- `functions/plotting/bar_graph.py`
- `functions/plotting/bar_graph.yaml`
- `tests/test_plot_editor.py`
- `tests/test_plot_recipe_adapter.py`
- `tests/test_lum_graph_plots.py`
- `tests/test_plotting_order.py`
- `tests/test_line_graph_plots.py`
- `tests/test_plot_iterations.py`
- `tests/test_experiment_record_editor.py`
- `tests/test_plot_workspace.py`
- `docs/engineering/plotting.md`
- `docs/engineering/master-main-modularization-audit.md`
- `docs/engineering/interactive-curve-fit.md`
- `functions/data_analysis/fit_core.py`
- `functions/data_analysis/curve_fit.py`
- `tests/test_fit_core.py`
- `docs/index.md`
- `docs/architecture.md`
- `docs/history.md`

### Summary

- Fixed stale Run Hub plot metadata after a background Plotting run. Successful
  Plotting jobs now refresh the canonical plot index used by the gallery and
  the editable-plot selector, preventing retired subset keys or old titles
  from being paired with pages from a replacement PDF. Added **Reload current
  plots** for manual/external reruns.
- Added Bar editor controls for x-label rotation and for selecting any valid
  Lum Transform-cache timepoint. The slider steps through measured values and
  typed values snap to the nearest one; the resolved selection is recorded in
  the immutable iteration sidecar without changing canonical output or
  `master_config.yaml`. Bar recipe replay now preserves cap markers and paints
  bars below their error bars/points and above the grid.
- Retired duplicate final-timepoint Lum condition-Bar pages. `lum_graph.py`
  now emits only the initial measurement (`0.00 h` when present) as each
  all-condition canonical Bar baseline; later measurements remain available
  through the Run Hub timepoint editor as immutable, provenance-bearing
  iterations.
- Extended the same initial-baseline model to `line_graph.py`. Its canonical
  condition-Bar pages now carry Lum-compatible source/encoding provenance, so
  Run Hub can save a later measured cache timepoint as an immutable iteration.
  Static `bar_graph.py` remains one all-condition page per readout and now uses
  the same explicit categorical condition order; it has no alternate timepoint
  output to duplicate.
- Completed Stage 10 validation of plot fidelity, immutable iteration and
  stale-baseline behavior, exact F0X evidence provenance, historical-run
  compatibility, and single-plot exports. Documented when to save a local
  visual iteration versus running a data/global plotting rerun.
- Removed the retired direct condition-subset API, inactive Bar control and
  reporter-specific page generators, and the tests that covered only those
  unreachable paths. Canonical all-condition plots plus Run Hub iterations are
  now the sole subset-view workflow.
- Updated Run Hub's read-only Plate Setup section to render the actual
  worksheet grid, including full Selection colors, contrast-safe annotations,
  and the same well dimensions as the portable HTML report.
- Added generator-specific Canonical Plot identifiers (`F`, `L`, `Li`, `B`,
  `M`, `C`, or fallback `P`) and made each thumbnail open its individual plot
  in a separate browser tab without exporting an SVG or moving the gallery.
- Defined the Stage 1 contract for a separate Interactive Curve Fit Run Hub
  workspace: `unique_label` condition identity, exposure of all compatible
  finalized raw and normalized outputs with exact source-column names,
  aggregate-mean fitting with replicate/SD interpretation, snapped contiguous
  time selection, and immutable interactive-fit provenance separate from
  canonical plots and visual iterations.
- Extracted the Stage 2 framework-free shared fit core. The configured
  `curve_fit.py` pipeline adapter and future Run Hub now share the same five
  fit families, aliases, validation, optimizer behavior, diagnostics, and
  smooth-curve generation; direct core tests characterize that contract.

## 2026-08-18

### Files Changed

- `main_hub.py`
- `master_main.py`
- `functions/main_hub/plot_editor.py`
- `functions/main_hub/views/plot_editor.py`
- `tests/test_plot_editor.py`
- `tests/test_main_hub_views.py`
- `tests/test_config_aliases.py`
- `functions/experiment_records/manual_evidence.py`
- `functions/experiment_records/schemas/evidence-manifest.schema.json`
- `functions/main_hub/views/record_editor.py`
- `functions/main_hub/plot_recompute.py`
- `functions/main_hub/job_manager.py`
- `functions/main_hub/views/results.py`
- `functions/plotting/plot_recipes.py`
- `functions/plotting/plotting_functions.py`
- `functions/plotting/bar_graph.py`
- `functions/plotting/line_graph.py`
- `functions/plotting/MIC_graph.py`
- `functions/plotting/CFU_graph.py`
- `functions/plotting/lum_graph.py`
- `functions/data_analysis/curve_fit.py`
- `tests/test_experiment_record_editor.py`
- `tests/test_plot_recompute.py`
- `tests/test_lum_graph_plots.py`
- `docs/engineering/experiment-records.md`
- `docs/engineering/main-hub.md`
- `docs/engineering/reporting.md`
- `docs/engineering/interactive-plot-iterations.md`
- `docs/engineering/plotting.md`
- `docs/architecture.md`
- `docs/history.md`
- `functions/main_hub/run_artifacts.py`
- `functions/main_hub/views/run_artifacts.py`
- `functions/main_hub/plot_workspace.py`
- `functions/main_hub/views/results.py`
- `functions/main_hub/run_hub_widget.py` (removed)
- `functions/main_hub/run_hub_widget.js` (removed)
- `functions/main_hub/views/embedded_report.py` (removed)
- `tests/test_run_artifacts.py`
- `tests/test_main_hub.py`
- `tests/test_main_hub_views.py`
- `tests/test_plot_workspace.py`
- `tests/test_main_hub_embedded_report.py` (removed)
- `tests/test_run_hub_widget.py` (removed)
- `functions/main_hub/plot_previews.py`
- `tests/test_run_artifacts.py`

### Summary

- Changed the Run Hub condition-filter table to display the full stable Lum
  `unique_label`, rather than an abbreviated plotting label, so every
  condition's parameters remain visible and distinguishable.
- Completed Stage 6 evidence/reproducibility integration: the Experiment
  record can curate a verified saved `v1+` plot iteration, not only a generic
  downloaded SVG. Each resulting immutable `F0X` snapshot records exact plot
  identity, baseline, iteration, source-data/configuration fingerprints,
  sidecar hash, and saved visual overrides, while the generated record gallery
  displays the reviewed iteration details beside the figure.
- Completed Stage 7 global-rerun rules. Successful Plotting stages now register
  canonical per-plot baselines; changed data/configuration/index fingerprints
  retain old edits immutably, mark them stale, and reset current plots to v0.
  Run Hub can compare a verified stale SVG beside a current-baseline preview
  and only recreates it as a new version after explicit review and save.
- Completed Stage 8 plot-family coverage. Line, MIC, CFU, and curve-fit
  diagnostic indexes now carry recipe/editor context and explicit full-condition
  links on their lines, bands, bars, error bars, points, and legends. The new **Recompute data** Run Hub
  tab keeps normalization, aggregation, and fit-model changes out of visual
  `vN` iterations: it validates and shows the exact configuration diff, queues
  the responsible stage plus downstream outputs, and preserves the reviewed
  control/stage/diff in the attempt record.
- Adopted all-condition canonical plot generation across the active Lum, bar,
  line, MIC, and CFU producers. Retired producer-side control-only,
  experimental-only, and condition/reporter-only duplicate pages; the Run Hub
  Conditions editor now recreates those views as immutable, provenance-bearing
  plot iterations. Distinct readouts, normalizations, timepoints, scales, and
  mean/replicate views remain canonical pages. Lum and MIC all-condition
  pages retain their individual observations so a filtered iteration is a
  complete visual subset rather than a simplified redraw.
- Completed Stage 9 by retiring the embedded-report iframe. Run Hub now reads
  persisted summary, canonical plot, plate, workbook, configuration, manifest,
  and artifact data into native searchable Marimo components. A selected plot
  can be rendered and downloaded individually as SVG, while
  `results/experiment_hub.html` remains an explicit portable export/open
  action. Removed the embed-only widget, asset-rewrite adapter, and their
  obsolete tests; canonical plot revisions now track plot artifacts directly.
- Restored HTML-style plot browsing in the native Run Hub with a responsive
  three-column gallery, title/key filter, and per-card SVG download. The gallery
  reuses existing SVGs or hidden JPEG PDF-page previews; an explicit build
  action creates only disposable thumbnails, never a bulk SVG export.
- Matched the native gallery's filters to the portable HTML report: text search,
  Plot set, Condition scope, Plot type, Data display, Y-axis scale, and Temporal
  normalization now combine without changing persisted data, canonical outputs,
  or SVG-generation scope. Preview building follows the active gallery filters.

## 2026-08-17

### Files Changed

- `docs/engineering/interactive-plot-iterations.md`
- `docs/engineering/plotting.md`
- `docs/index.md`
- `docs/engineering/main-hub.md`
- `docs/architecture.md`
- `functions/main_hub/plot_iterations.py`
- `tests/test_plot_iterations.py`
- `functions/plotting/plot_recipes.py`
- `functions/plotting/plotting_functions.py`
- `functions/plotting/lum_graph.py`
- `functions/main_hub/plot_recipe_adapter.py`
- `functions/main_hub/plot_editor.py`
- `functions/main_hub/views/plot_editor.py`
- `functions/main_hub/views/results.py`
- `main_hub.py`
- `tests/test_plot_recipes.py`
- `tests/test_plot_recipe_adapter.py`
- `tests/test_plot_editor.py`
- `tests/test_main_hub.py`
- `tests/test_main_hub_views.py`
- `tests/test_lum_graph_plots.py`
- `tests/test_bar_graph_axes.py`
- `docs/engineering/pixi-migration-inventory.md`
- `docs/engineering/pixi.md`
- `docs/engineering/reporting.md`
- `docs/engineering/experiment-records.md`
- `docs/sops/data-processing.md`
- `pixi.toml`
- `functions/main_hub/controller.py`
- `~/.zshrc` (user-level helper definitions)
- `docs/history.md`

### Summary

- Reorganized the editable-plot workspace into a 30/70 control-and-preview
  layout: controls scroll independently on the left while the preview stays
  visible on the right.
- Rendered the editable plot preview as an explicit inline SVG data image;
  Marimo's raster-oriented image element had displayed only the SVG alt text.
- Extended plot recipes and their renderer to preserve canonical text sizing,
  legend styling, and light-exposure spans, so the editable preview starts from
  the configured graph rather than a visually simplified reconstruction.
- Separated the editable-plot save confirmation from its dependent button to
  satisfy Marimo's reactive UI ownership rule, and made log-scale previews
  fall back to autoscaled limits when a canonical linear bound is non-positive.
- Defined the Stage 1 contract for native, per-plot Run Hub editing: canonical
  `v0` baselines, immutable `v1+` SVG iterations, a run-local registry and
  sidecars, active/stale baseline rules, evidence provenance, legacy behavior,
  and clear module boundaries for implementation.
- Completed Stage 2 with a framework-free, file-locked iteration service that
  derives legacy canonical `v0` records without bulk SVG export, persists
  explicit per-plot SVG iterations and sidecars atomically, supports active
  iteration restoration and comparison, and marks old edits stale after a new
  plotting baseline.
- Completed Stage 3's reusable plot-recipe boundary. New canonical Lum and
  shared-helper plot-index entries preserve the exact rendered Matplotlib
  series, axes, and styles without changing the PDF-first/on-demand-SVG
  workflow. Lum recipes additionally retain grouped/individual source
  summaries, encodings, and aggregation semantics for the future plot editor.
- Completed Stage 4's framework-free recipe adapter. It faithfully rebuilds
  stored canonical marks, bands, error bars, axes, category labels, and
  legends while allowing only validated plot-local visual overrides. It returns
  in-memory figures/SVG text and explicit renderer provenance; the iteration
  registry remains the sole owner of persistent `vN` artifacts.
- Completed Stage 5's visible Run Hub editor. The new **Edit a plot** tab
  discovers recipe-backed canonical figures, previews only validated visual
  changes in memory, and saves a confirmed, index-fresh SVG as an immutable
  per-plot iteration without changing the pipeline baseline or existing report
  and download workflows.
- Completed Stage 5.5 condition filtering for regenerated Lum line and bar
  recipes. Producers record stable `unique_label` IDs on lines, confidence
  bands, bars, error bars, individual points, and custom legend entries; the
  adapter filters only those explicit links, never colors or artist order. The
  left-side editor now has an all-selected checklist plus Select all, Clear
  all, and optional auto-fit controls. Saved v1+ sidecars record the selected
  IDs as visual overrides, while legacy recipes retain other controls and
  explicitly request a normal Plotting rerun for filtering support. Re-ran
  Plotting → Reporting for `260811_mag_test_r4` to regenerate its recipes.
- Isolated the two-second background-job poll from catalog discovery so it no
  longer reconstructs the selected run and Run Hub controls on every tick.
- Started the Conda-to-Pixi migration with a non-mutating inventory of the
  current Python 3.10 processing/Main-Hub environment and Python 3.11 legacy
  PySide6 designer environment.
- Defined the direct runtime dependency boundary, proposed `core`, `hub`, and
  `gui` Pixi targets, mapped existing shell helpers to future tasks, and
  recorded validation gates before any environment or workflow switch.
- Added a locked Pixi workspace with macOS Apple Silicon `core`, `hub`,
  `test`, and `gui` environments, named task entry points, and a reusable
  new-repository workflow guide. The existing Conda helpers remain the active
  fallback until runtime validation is complete.
- Completed automated Pixi validation: the locked environments passed 263
  tests, regenerated a copied representative run including its HTML report,
  exported the Main Hub to HTML, and passed GUI CLI/offscreen-Qt smoke checks.
  The only remaining pre-cutover item is a visible template-generation check
  in the legacy GUI.
- Began Stage 4 cutover: default shell helpers and the Main Hub desktop
  designer now invoke locked Pixi tasks; explicit `*-conda` helpers retain the
  legacy path during the GUI acceptance period. Added a `records` task and
  updated processing, reporting, and record-validation instructions.
- Added Stage 4.5 fallback auditing: each explicit Conda helper records only
  its timestamp and name in a user-local log, and `pixi-fallback-status`
  provides the evidence needed for the Stage 5 retirement decision.

## 2026-08-14

### Files Changed

- `main_hub.py`
- `functions/main_hub/search.py`
- `functions/main_hub/views/search.py`
- `tests/test_main_hub.py`
- `tests/test_main_hub_search.py`
- `tests/test_main_hub_search_view.py`
- `docs/architecture.md`
- `docs/engineering/main-hub.md`
- `docs/history.md`

### Summary

- Started Stage 7 with a global, read-only Main Hub search across experiment
  run metadata, Stage 9 dossier text, and existing family-study text. Results
  route explicitly into the active Run or Study Hub instead of opening another
  application or changing data.
- Search results label family-study provenance as source-current or
  source-stale. Further Stage 7 provenance and richer metadata indexing remain
  pending.

## 2026-08-13

### Files Changed

- `main_hub.py`
- `functions/main_hub/lifecycle.py`
- `functions/main_hub/views/lifecycle.py`
- `functions/main_hub/family_browser.py`
- `functions/main_hub/views/study.py`
- `functions/experiment_records/study_records.py`
- `functions/main_hub/views/study_editor.py`
- `tests/test_main_hub.py`
- `tests/test_main_hub_lifecycle.py`
- `tests/test_main_hub_lifecycle_view.py`
- `tests/test_main_hub_family_browser.py`
- `tests/test_main_hub_study_view.py`
- `tests/test_family_study_records.py`
- `tests/test_main_hub_study_editor_view.py`
- `docs/architecture.md`
- `docs/engineering/main-hub.md`
- `docs/history.md`

### Summary

- Completed Stage 4 by formalizing Experiment Hub as a controlled setup → source
  data → process → review loop. A successful setup save refreshes and selects
  its run, then hands the user directly to Process without automatically
  queuing pipeline work.
- Added a pure lifecycle model and stateless lifecycle view that show artifact
  readiness, raw-workbook requirements, the ready pipeline plan, and report
  availability. Completed runs offer an explicit return path to their selected
  Run Hub results.
- Completed Stage 5 by adding a read-only Study Hub that discovers the 13
  existing Stage 9 family dossiers, validates their source-ledger structure,
  summarizes linked runs and structured entries, renders the selected source
  ledger in the shared Marimo workspace, and hands a selected source run to
  Run Hub without launching a separate application.
- Added `family_browser.py` for framework-free dossier parsing and
  `views/study.py` for stateless Study Hub presentation, with focused tests for
  both boundaries. Study Hub does not regenerate dossier content, edit curated
  family interpretations, or create studies; those remain Stage 6 work.
- Hardened Run Hub handoffs so a plot-version cache from the prior run cannot
  be compared or restored while a newly selected run is loading. A snapshot
  removed outside Main Hub now produces an inline reload message instead of
  crashing the workspace.
- Completed Stage 6 by adding on-demand, family-scoped study records to Study
  Hub. New records are machine-readable Markdown templates under
  `docs/experiments/studies/`, separate from their Stage 9 source dossier.
  They support guarded, diff-reviewed curator edits and source-hash freshness
  checks; refreshing provenance updates only the generated source block.

## 2026-08-12

### Files Changed

- `main_hub.py`
- `functions/main_hub/workspace.py`
- `functions/experiment_records/record_editor.py`
- `functions/experiment_records/manual_evidence.py`
- `functions/experiment_records/validation.py`
- `functions/main_hub/views/record_editor.py`
- `tests/test_main_hub.py`
- `tests/test_main_hub_workspace.py`
- `tests/test_experiment_record_editor.py`
- `tests/test_main_hub_record_editor_view.py`
- `docs/architecture.md`
- `docs/engineering/main-hub.md`
- `docs/engineering/experiment-records.md`
- `docs/history.md`

### Summary

- Began the multi-hub workspace plan by replacing the former workflow-level
  navigation with Experiment Hub, Run Hub, and a clearly scoped Study Hub
  placeholder. Existing setup, processing, and result workflows remain in the
  same Marimo application.
- Added a framework-free `WorkspaceRoute` contract for future explicit
  run/family/study/figure navigation and documented the intended dependency
  boundary.
- Added the Stage 2 canonical-record editing service: it resolves mirrors,
  exposes typed user-owned record data and curated figures, validates and diffs
  changes in memory, protects generated sections, detects concurrent Obsidian
  edits, and atomically saves only preflighted updates. Pre-existing validation
  warnings remain visible without blocking unrelated maintenance.
- Completed Stage 3 by adding the Run Hub **Experiment record** tab. It exposes
  controlled narrative and H/S/O/C/G/D/X/I entry editing, approved evidence,
  live candidate validation and diffs, explicit save confirmation, reload, and
  conflict-safe atomic persistence without exposing generator-owned blocks.
- Extended that Run Hub record workflow with direct SVG evidence curation and
  conclusion evidence links: downloaded plot SVGs can become immutable `FNN`
  snapshots with manifest provenance, and conclusion checklists synchronize
  their `FNN` citations with manifest `supports` links.

## 2026-08-07

### Files Changed

- `functions/experiment_records/hypothesis_reviews.py`
- `tests/test_experiment_record_hypothesis_reviews.py`
- `functions/experiment_records/conclusion_reviews.py`
- `tests/test_experiment_record_conclusion_reviews.py`
- `docs/engineering/experiment-records.md`
- `docs/experiments/hypothesis-review-index.md`
- `functions/experiment_records/family_synthesis.py`
- `tests/test_experiment_record_family_synthesis.py`
- `docs/experiments/families/*.md`
- `docs/experiments/family-synthesis-index.md`
- `docs/experiments/index.md`
- `docs/architecture.md`
- `experiment_data/<41 canonical runs>/<run_id>.md`
- `experiment_data/<40 reviewed runs>/evidence/manifest.yaml`

### Summary

- Promoted the 41 approved Stage 8 H01 reviewer decisions into the matching
  canonical experiment records; 40 legacy empty Hypothesis placeholders were
  replaced and the already-identical 260804 H01 was preserved.
- Added an approval-gated `--promote-approved` H01 promotion path that
  preflights the whole review batch, requires complete Final fields, and
  refuses to overwrite non-empty or conflicting canonical H01 content.
- Regenerated the hypothesis review index to report 41 approved proposals and
  zero remaining reviews, and documented the repeatable handoff command.
- Started Stage 9 with 13 generated, source-linked family dossiers across 41
  canonical records. The dossiers preserve an editor-owned family
  interpretation block and do not introduce cross-run scientific claims.
- Promoted all non-rejected Stage 8 decisions across 40 reviewed records into
  canonical conclusions, interpretations, limitations, and next experiments;
  direct conclusion-to-figure support was recorded in each evidence manifest
  before regenerating the Stage 9 dossiers.

## 2026-08-05

### Files Changed

- `functions/plotting/lum_graph.py`
- `functions/plotting/plotting_functions.py`
- `functions/plotting/bar_graph.py`
- `functions/plotting/line_graph.py`
- `functions/plotting/MIC_graph.py`
- `functions/plotting/CFU_graph.py`
- `functions/main_hub/plot_workspace.py`
- `functions/data_analysis/curve_fit.py`
- `functions/data_analysis/curve_fit.yaml`
- `functions/plotting/lum_graph.yaml`
- `functions/main_hub/run_hub_widget.py`
- `functions/main_hub/run_hub_widget.js`
- `functions/main_hub/views/results.py`
- `functions/reporting/html_report.py`
- `functions/reporting/templates/experiment_hub.html.j2`
- `main_hub.py`
- `tests/test_lum_graph_plots.py`
- `tests/test_bar_graph_axes.py`
- `tests/test_plot_workspace.py`
- `tests/test_curve_fit_plots.py`
- `tests/test_html_report.py`
- `tests/test_main_hub.py`
- `tests/test_main_hub_views.py`
- `tests/test_run_hub_widget.py`
- `experiment_data/260804_mag_test_r3/260804_mag_test_r3.md`
- `experiment_data/260804_mag_test_r3/plate_layout.csv`
- `experiment_data/260804_mag_test_r3/evidence/F01.svg`
- `experiment_data/260804_mag_test_r3/evidence/F02.svg`
- `experiment_data/260804_mag_test_r3/evidence/F03.svg`
- `experiment_data/260804_mag_test_r3/evidence/manifest.yaml`
- `experiment_data/260804_mag_test_r3/master_config.yaml`
- `experiment_data/260804_mag_test_r3/results/`
- `functions/experiment_records/research_records.py`
- `functions/experiment_records/evidence_curation.py`
- `tests/test_experiment_record_research_records.py`
- `docs/engineering/main-hub.md`
- `docs/engineering/reporting.md`
- `docs/engineering/plotting.md`
- `docs/engineering/data-analysis.md`
- `docs/engineering/experiment-records.md`
- `docs/history.md`

### Summary

- Prefixed Run Hub plot-card captions and SVG export choices with their
  matching `(n)` plot number while leaving the title drawn inside each plot
  unchanged.
- Preserved stable `NN_<slug>.svg` filenames and assigned deterministic browse
  numbers to older SVGs that do not have a numeric filename prefix.
- Versioned embedded-report rendering and normalized older unnumbered card
  captions at embed time so running Main Hub sessions discard stale card HTML.
- Replaced the Run Hub's graph-download dropdown with a **Download SVG** action
  across from **Open full size** on every eligible plot card, including
  persisted analysis SVGs outside the standard indexed plotting folders.
- Kept plot search, filters, density, collapsed sections, and scroll position
  intact after downloads by returning the requested SVG through a widget trait
  without rebuilding the embedded report iframe.
- Added the current empty, curation-bounded FNN evidence template to the 260804
  Results section without changing its existing experimental record content.
- Disabled routine bulk SVG output for luminescence and curve-fit diagnostics,
  while retaining explicit opt-in bulk export through their YAML settings.
- Added producer-aware curve-fit plot indexes and a persisted `plot_input`
  sheet so Main Hub can render PDF-backed cards and generate only the selected
  analysis SVG on demand.
- Generalized the PDF-first index to bar, line, MIC, and CFU plotters through
  the shared figure helper; their Main Hub downloads rerun without rewriting
  the PDF and save only the requested stable SVG key.
- Reran 260804 Analysis, Plotting, and Reporting with explicit PDF-only export;
  its 99 Run Hub cards now use two multipage PDFs and indexes with zero initial
  SVG files.
- Replaced embedded PDF viewers with hidden, cached JPEG renditions of each
  indexed page, so both the plot card and **Open full size** show only one graph;
  the gallery-level PDF link retains access to the complete source document.
- Regenerated 260804 with 99 image-backed cards and no PDF objects. Its first
  preview build took about 14 seconds and a cache-backed regeneration about two
  seconds; reporting did not create any additional SVGs.
- Updated new experiment records to format version 3 and seeded Results with an
  empty, curation-owned `### Curated evidence` gallery without inventing an
  `F01` before its SVG snapshot and manifest provenance exist.
- Promoted 260804's approved, reviewer-revised H01 into its canonical note and
  generated its one-plate summary from `plate_setup.xlsx`: 96 normalized wells,
  45 occupied wells, and fully structured semantic reconciliation.
- Cleaned 260804's scientist-authored formatting without changing its scientific
  content: O01-O04, C01, and I01 now use machine-readable entry fields, requested
  F01-F03 mappings are visibly grouped, and no Results or Conclusions were added.
- Curated 260804 F01, F02, and F03 from luminescence SVGs 01, 16, and 30,
  respectively, with immutable evidence snapshots, provenance hashes, and the
  standard embedded-SVG gallery; F02 records the pre-existing C01 support.

## 2026-08-04

### Files Changed

- `functions/experiment_records/hypothesis_reviews.py`
- `functions/experiment_records/hypothesis_catalog.py`
- `functions/experiment_records/research_records.py`
- `tests/test_experiment_record_hypothesis_reviews.py`
- `tests/test_experiment_record_research_records.py`
- `experiment_data/<41 canonical runs>/evidence/hypothesis-review.md`
- `docs/experiments/hypothesis-review-index.md`
- `docs/experiments/index.md`
- `docs/architecture.md`
- `docs/engineering/experiment-records.md`
- `docs/history.md`

### Summary

- Added a pre-Stage 9 H01 review workflow that uses each canonical record's
  family-level Goal and experiment-specific Rationale while excluding Results
  and Conclusions to avoid hindsight bias.
- Generated one falsifiable proposal for all 41 canonical experiments, with a
  prediction, weakening result, interpretation risk, editable Final fields,
  and an explicit pending reviewer disposition.
- Added an Obsidian-accessible consolidated queue and made forced regeneration
  preserve reviewer-authored decisions and revisions.
- Updated new experiment Markdown generation to seed copy-ready H01, H02, S01,
  O01, C01, G01, D01, X01, and I01 blocks with every type-specific field.
- Marked empty scaffolds with `Status: template` and excluded them from entity
  extraction while retaining duplicate-ID validation, preventing placeholders
  from entering machine synthesis.

### Follow-up

- Review every row in `docs/experiments/hypothesis-review-index.md`; set each
  disposition to `accept` or revise its Final fields and use
  `accept-revised` before promoting H01 entries into canonical notes.

## 2026-08-03

### Files Changed

- `main_hub.py`
- `functions/main_hub/condition_planning.py`
- `functions/main_hub/integrated_setup.py`
- `functions/main_hub/views/setup.py`
- `functions/experiment_records/plate_layouts.py`
- `experiment_data/260804_mag_test_r3/260804_mag_test_r3.md`
- `experiment_data/260804_mag_test_r3/plate_layout.csv`
- `tests/test_main_hub_condition_planning.py`
- `tests/test_integrated_setup.py`
- `tests/test_main_hub.py`
- `tests/test_main_hub_setup_views.py`
- `docs/engineering/main-hub.md`
- `experiment_data/260515_nluc_test_r1_od600_0h/master_config.yaml`
- `experiment_data/260515_nluc_test_r1_od600_0h/results/`
- `experiment_data/260515_nluc_test_r1_lum_0h_135gain/master_config.yaml`
- `experiment_data/260515_nluc_test_r1_lum_0h_135gain/results/`
- `experiment_data/260515_nluc_test_r1_lum_1h_135gain/master_config.yaml`
- `experiment_data/260515_nluc_test_r1_lum_1h_135gain/results/`
- `experiment_data/260515_nluc_test_r1_lum_1h_200gain/master_config.yaml`
- `experiment_data/260515_nluc_test_r1_lum_1h_200gain/results/`
- `experiment_data/260515_nluc_test_r1/evidence/`
- `experiment_data/260528_nluc_test_r2/master_config.yaml`
- `experiment_data/260528_nluc_test_r2/results/`
- `experiment_data/260528_nluc_test_r2/evidence/`
- `experiment_data/260528_nluc_test_r2/260528_nluc_test_r2.md`
- `experiment_data/260602_nluc_test_r3/evidence/`
- `experiment_data/260602_nluc_test_r3/260602_nluc_test_r3.md`
- `experiment_data/260602_nluc_test_r3/master_config.yaml`
- `experiment_data/260602_nluc_test_r3/results/`
- `experiment_data/260609_nbit_test_r1/260609_nbit_test_r1.md`
- `experiment_data/260609_nbit_test_r1/evidence/`
- `experiment_data/260610_nbit_test_r2/260610_nbit_test_r2.md`
- `experiment_data/260610_nbit_test_r2/evidence/`
- `experiment_data/260617_nbit_test_r3/master_config.yaml`
- `experiment_data/260617_nbit_test_r3/results/`
- `experiment_data/260617_nbit_test_r3/evidence/`
- `experiment_data/260703_nbit_test_r5/results/`
- `experiment_data/260703_nbit_test_r5/evidence/`
- `experiment_data/260703_nbit_test_r5/260703_nbit_test_r5.md`
- `experiment_data/260715_mag_test_r1_opaque/evidence/`
- `experiment_data/260721_mag_test_r2/evidence/`
- `docs/experiments/conclusion-review-index.md`
- `functions/experiment_records/conclusion_reviews.py`
- `functions/experiment_records/evidence_curation.py`
- `functions/experiment_records/mapping_reviews.py`
- `tests/test_experiment_record_conclusion_reviews.py`
- `tests/test_experiment_record_evidence_curation.py`
- `docs/engineering/experiment-records.md`
- `docs/history.md`

### Summary

- Added an editable eight-column experimental-condition brainstorming table to
  the main hub's new-run setup, with Markdown and CSV downloads.
- Kept the condition plan explicitly separate from the well-level Plate layout
  and every generated/downstream plate artifact.
- Persisted non-empty plans into the canonical Obsidian experiment note under
  an optional, marker-managed `Condition plan` section before `Plate setup`.
- Verified the complete workflow with the experiment-note validator, a
  successful headless Marimo export, and all 205 repository tests.
- Connected integrated setup saves to normalized plate-layout generation so
  new and edited runs immediately receive `plate_layout.csv`, synchronized
  hashes, and a generated Plate setup summary in their Obsidian note.
- Made normalization respect the configured plate geometry rather than unused
  cells retained in the 96-well reference sheet, and generated the missing
  260804 summary locally from its authoritative workbook and setup metadata.
- Preserved `260515_nluc_test_r1` as the canonical documentation container and
  reran its four acquisition-specific subexperiments independently.
- Removed the fixed 40,000 bar-plot y-limit from every subexperiment while
  retaining the configured linear y-axis.
- Regenerated 70 SVGs across the four runs (1, 23, 23, and 23), with matching
  PDF page counts and complete experiment-hub references.
- Refreshed canonical evidence F01-F05 plus the legacy candidate hashes and
  confirmed that each curated snapshot exactly matches its regenerated source.
- Validated the canonical record and all four mirror notes; the deterministic
  Stage 7 curation plan reproduces the current manifest and canonical note with
  no unresolved evidence decisions.
- Removed the fixed 10,000 y-limits from both the 260528 line and bar plots
  while preserving their configured linear scales.
- Reran the complete 260528 pipeline from the two source-verified workbooks,
  then regenerated plotting and reporting after the bar change; the final set
  contains 18 SVGs, a matching 18-page PDF, and a synchronized experiment hub.
- Refreshed 260528 evidence F01-F04 and its legacy mapping review against the
  current SVG paths and hashes; the experiment-note validator and deterministic
  Stage 7 curation check both pass with no unresolved decisions.
- Added explicit accepted captions to mapping-review decisions and made Stage 7
  reject silently truncated captions with unbalanced delimiters.
- Restored the complete eight captions across 260528 and 260602, refreshed both
  evidence galleries and Stage 8 ledgers, and corrected 260602 F04 to the
  condition-specific 0.4 OD600 source SVG.
- Passed all 201 repository tests and verified that the repository-wide curated
  evidence inventory contains no unbalanced captions.
- Cleared every active 260602 y-limit control (curve-fit, ordinary line,
  normalized line, and bar) while preserving the configured linear axes.
- Reran the full 260602 pipeline from source-verified workbooks, regenerating
  36 active plot SVGs and 44 curve-fit SVGs; the preserved 24-plot legacy set,
  three matching PDFs, and the 104-plot experiment hub were all verified.
- Refreshed 260602 evidence F01-F06 plus the mapping and conclusion review
  surfaces; the note validator and deterministic curation plan pass with no
  unresolved decisions.
- Parsed the user-authored 260609 Cleaned Results into four accepted `CNN`
  conclusions, four limitations, and three proposed `XNN` next experiments,
  and marked the canonical record reviewed.
- Added SVG 019 as 260609 F04, linked the four curated conclusions through
  manifest support relationships, and verified all source/snapshot hashes.
- Documented the repeatable workflow for turning user-authored Cleaned Results
  in no-narrative records into stable Stage 8 decisions and canonical entries.
- Corrected the 260609 OD600 limitation to record the 2:1 dilution, approximate
  final OD600 of 1.3, and lack of condition standardization; withdrew its
  30-minute-delay next step and retained that proposal under the 260610 follow-up.
- Promoted three evidence-backed 260610 conclusions covering non-monotonic
  NanoLuc trajectories, concentration-dependent NanoBiT persistence, and LgBiT
  decay under substrate, with figure support links and time-series values.
- Removed the fixed 10,000 line-plot y-limit from 260617, reran its complete
  pipeline, and refreshed F01-F03 against the active configured log-axis SVGs;
  F01 now autoscales through the observed range instead of clipping at 10,000.
- Reran the complete 260703 pipeline and replaced the truncated F01, F02, F05,
  and F06 captions with explicit `NanoBiT_* (OD600 1/2 AU)` labels.
- Regenerated both runs' Stage 5 candidate maps after active SVG renumbering,
  preserved all reviewer decisions, and verified deterministic Stage 7 output,
  source/snapshot hash equality, and experiment-record validation.
- Parsed the user-authored 260703 Cleaned Results into five accepted
  conclusions, two interpretations, and one limitation, then linked F01-F08
  to the conclusions they directly support.
- Corrected the 2 AU NanoBiT_106 fitted half-life to 0.922 hours, separated the
  promoter-specific 1 AU fit results, and retained the claimed 25°C slowdown
  as interpretation because no matched-temperature comparison is curated.
- Completed the Stage 8 conclusion audit for all 40 canonical records and all
  153 statements; finalized 260721 S01 as an interpretation and rejected S02
  as a duplicate, leaving no pending dispositions in the review index.
- Fixed forced conclusion-review regeneration so scientist-authored Cleaned
  Results and statements for 260609, 260610, and 260703 are preserved, and made
  the index derive each `Done?` status from the recorded dispositions.
- Refreshed the current SVG paths, hashes, and curated snapshots for 260715 and
  260721 after plot regeneration and renumbering; all 51 experiment notes pass
  the repository evidence validator, and all 202 tests pass in the DunlopLab
  environment.

## 2026-07-31

### Files Changed

- `experiment_data/250812_aqm_BglBrick_replication_r2_reader/evidence/mapping-review.md`
- `experiment_data/250812_aqm_BglBrick_replication_r2_reader/evidence/manifest.yaml`
- `experiment_data/250812_aqm_BglBrick_replication_r2_reader/evidence/F03.svg`
- `experiment_data/250812_aqm_BglBrick_replication_r2_reader/evidence/F04.svg`
- `experiment_data/250812_aqm_BglBrick_replication_r2_reader/evidence/F05.svg`
- `experiment_data/250812_aqm_BglBrick_replication_r2_reader/evidence/F06.svg`
- `experiment_data/250812_aqm_BglBrick_replication_r2_reader/evidence/conclusion-review.md`
- `experiment_data/250812_aqm_BglBrick_replication_r2_reader/250812_aqm_BglBrick_replication_r2_reader.md`
- `experiment_data/250812_aqm_BglBrick_replication_r2_shaker/250812_aqm_BglBrick_replication_r2_shaker.md`
- `experiment_data/250903_aqm_optowell_trial_4e_r1/evidence/manifest.yaml`
- `experiment_data/250903_aqm_optowell_trial_4e_r1/evidence/F02.svg`
- `experiment_data/250903_aqm_optowell_trial_4e_r1/evidence/conclusion-review.md`
- `experiment_data/250903_aqm_optowell_trial_4e_r1/250903_aqm_optowell_trial_4e_r1.md`
- `experiment_data/251113_aqm_redmap_replication_r4/master_config.yaml`
- `experiment_data/251113_aqm_redmap_replication_r4/results/bar_plot.pdf`
- `experiment_data/251113_aqm_redmap_replication_r4/results/svg/bar_plot/`
- `experiment_data/251113_aqm_redmap_replication_r4/evidence/legacy-map.yaml`
- `experiment_data/251113_aqm_redmap_replication_r4/evidence/mapping-review.md`
- `experiment_data/251113_aqm_redmap_replication_r4/evidence/manifest.yaml`
- `experiment_data/251113_aqm_redmap_replication_r4/evidence/F01.svg`
- `experiment_data/251204_aqm_redmap_replication_r5/master_config.yaml`
- `experiment_data/251204_aqm_redmap_replication_r5/results/bar_plot.pdf`
- `experiment_data/251204_aqm_redmap_replication_r5/results/svg/bar_plot/`
- `experiment_data/251204_aqm_redmap_replication_r5/results/experiment_hub.html`
- `experiment_data/251204_aqm_redmap_replication_r5/evidence/legacy-map.yaml`
- `experiment_data/251204_aqm_redmap_replication_r5/evidence/mapping-review.md`
- `experiment_data/251204_aqm_redmap_replication_r5/evidence/manifest.yaml`
- `experiment_data/251204_aqm_redmap_replication_r5/evidence/F01.svg`
- `experiment_data/260416_mCherry_rep_test_r1/master_config.yaml`
- `experiment_data/260416_mCherry_rep_test_r1/results/bar_plot.pdf`
- `experiment_data/260416_mCherry_rep_test_r1/results/svg/bar_plot/`
- `experiment_data/260416_mCherry_rep_test_r1/results/experiment_hub.html`
- `experiment_data/260416_mCherry_rep_test_r1/evidence/legacy-map.yaml`
- `experiment_data/260416_mCherry_rep_test_r1/evidence/mapping-review.md`
- `experiment_data/260416_mCherry_rep_test_r1/evidence/manifest.yaml`
- `experiment_data/260416_mCherry_rep_test_r1/evidence/F01.svg`
- `experiment_data/251118_aqm_cre_control_e8a_r2/master_config.yaml`
- `experiment_data/251118_aqm_cre_control_e8a_r2/results/`
- `experiment_data/251118_aqm_cre_control_e8a_r2/evidence/`
- `experiment_data/251125_aqm_cre_control_e8a_r3/master_config.yaml`
- `experiment_data/251125_aqm_cre_control_e8a_r3/results/`
- `experiment_data/251125_aqm_cre_control_e8a_r3/evidence/`
- `experiment_data/251210_aqm_cre_control_e8a_r4/master_config.yaml`
- `experiment_data/251210_aqm_cre_control_e8a_r4/results/`
- `experiment_data/251210_aqm_cre_control_e8a_r4/evidence/`
- `experiment_data/251210_aqm_cre_control_e8a_r4_90gain/master_config.yaml`
- `experiment_data/251210_aqm_cre_control_e8a_r4_90gain/results/`
- `experiment_data/260408_aqm_cre_control_e8a_r12/master_config.yaml`
- `experiment_data/260408_aqm_cre_control_e8a_r12/results/`
- `experiment_data/260408_aqm_cre_control_e8a_r12/evidence/`
- `functions/experiment_records/evidence_curation.py`
- `tests/test_experiment_record_evidence_curation.py`
- `docs/engineering/experiment-records.md`
- `docs/history.md`

### Summary

- Corrected the user-reviewed 250812 evidence mapping so F03 uses shaker SVG
  22 and F04 uses shaker SVG 34, both at the 0.00-hour endpoint.
- Replaced the two curated snapshots, updated their source paths, plot IDs, and
  SHA-256 values, and recorded the correction in the durable mapping-review
  decision blocks.
- Confirmed the corrected curation plan reproduces the manifest exactly and
  validated both 250812 run-local experiment notes.
- Added reader SVG 23 as F05, a pBbS5a-RFP mean OD600 time series selected to
  support the Stage 8 S03 review, and exposed it in both run-note galleries and
  the conclusion-review evidence ledger.
- Extended Stage 7 regeneration to validate and preserve supplemental figures
  selected during conclusion review, preventing a forced legacy-map curation
  pass from dropping F05 or similar future evidence.
- Passed all 199 repository tests after adding supplemental-evidence
  preservation coverage.
- Added reader SVG 11 as F06, the pBbA5k-RFP mean OD600 time series selected
  for the Stage 8 S05 review, and exposed it in both run-note galleries and the
  conclusion-review evidence ledger.
- Added 250903 SVG 02 as F02, the 14.41-hour OD600 endpoint selected for the
  Stage 8 S01 review, and exposed it in the run-note gallery and
  conclusion-review evidence ledger.
- Removed the configured 10,000 y-axis ceiling from 251113 and completed two
  full verification reruns, regenerating 20 bar-plot SVGs, the combined PDF,
  and the run hub with independently autoscaled y-axes.
- Refreshed 251113 F01 from SVG 07 after the latest rerun and synchronized its
  current SHA-256 across the curated snapshot, manifest, legacy candidate map,
  and mapping-review audit surface.
- Moved nine stale SVGs left by the previous numbering scheme to a recoverable
  temporary backup, updated the affected mapping candidates to current SVGs 15
  and 17, and rebuilt the run hub from the clean 20-SVG output set.
- Removed the configured 10,000 bar-plot y-axis ceiling from 251204 and reran
  its full pipeline from a clean SVG directory, regenerating 20 autoscaled
  SVGs, the 20-page combined PDF, and the run hub.
- Refreshed 251204 F01 from the new SVG 07 and synchronized all regenerated
  candidate hashes across the manifest, legacy candidate map, and
  mapping-review audit surface.
- Reran 260416 from a clean SVG directory with automatic bar-plot y-limits,
  visible x tick labels and the `Conditions` x-axis title, and automatic
  best-position legend placement.
- Regenerated 20 SVGs, the 20-page combined PDF, and the run hub; refreshed F01
  from SVG 07 and synchronized all regenerated evidence-candidate hashes.
- Changed 251118, 251125, and both registered 251210 bar-plot configurations
  to logarithmic y-axes with automatic limits, then completed four clean full
  pipeline reruns.
- Regenerated 23 SVG/PDF pages each for 251118 and 251125 and 29 each for the
  standard-gain and 90gain 251210 runs, with matching run-hub graph counts.
- Refreshed all six F01/F02 evidence snapshots and synchronized their manifests,
  legacy candidate maps, and mapping-review hashes; validated all four notes
  and all three canonical Stage 7 curation plans.
- Enabled category tick labels and the `Conditions` x-axis title for 260408,
  then completed a clean full pipeline rerun from its verified 80-gain source.
- Regenerated 20 SVGs, the 20-page combined PDF, and the run hub; refreshed F01
  from SVG 07 and synchronized all three evidence-candidate hashes.

## 2026-07-30

### Files Changed

- `AGENTS.md`
- `.gitignore`
- `docs/engineering/change-log.md`
- `docs/history.md`
- `functions/plotting/lum_graph.py`
- `functions/plotting/lum_graph.yaml`
- `tests/test_lum_graph_plots.py`
- `experiment_data/260721_mag_test_r2/results/` (regenerated locally)

### Summary

- Changed the repository publication workflow so each completed logical code
  or documentation change is documented when applicable, committed as a
  focused change, and pushed to GitHub before the next change begins.
- Replaced the previous end-of-session batching convention with immediate
  publication after validation.
- Excluded local `.obsidian/` application and workspace state from version
  control.
- Updated luminescence condition-specific line plots so every experimental
  condition includes all available negative and positive controls in the
  grouped-mean and per-replicate raw and normalized variants.
- Added regression coverage for control-inclusive experimental subsets while
  preserving the existing control-specific plot behavior.
- Reran all five pipeline stages for `260721_mag_test_r2`; the run completed
  successfully, and targeted SVG exports for both experimental conditions
  contained their negative controls, positive controls, and experimental
  traces.
- Restored routine per-plot SVG export for `lum_graph.py` while retaining the
  combined PDF, and updated the reusable YAML segment so new run configs
  request both formats.
- Reran the cached Plotting and Reporting stages for `260721_mag_test_r2`,
  producing 69 luminescence SVGs. Browser verification confirmed that the
  “Lum Graphs” filter displays 69 independent SVG cards and no embedded
  multipage-PDF cards.

## 2026-07-29

### Files Changed

- `functions/experiment_records/legacy_evidence.py`
- `functions/experiment_records/legacy_replot.py`
- `functions/experiment_records/mapping_reviews.py`
- `functions/experiment_records/evidence_curation.py`
- `functions/experiment_records/conclusion_reviews.py`
- `functions/experiment_records/research_records.py`
- `functions/experiment_records/migrate_obsidian.py`
- `functions/experiment_records/schemas/legacy-evidence-map.schema.json`
- `functions/experiment_records/schemas/experiment-note.schema.json`
- `functions/experiment_records/plate_contract.py`
- `functions/experiment_records/plate_layouts.py`
- `functions/experiment_records/mirror_notes.py`
- `functions/experiment_records/validation.py`
- `functions/data_import/template_compat.py`
- `functions/data_import/platereader_snap.py`
- `functions/data_import/platereader_timeseries.py`
- `functions/df_transform/data_transform.py`
- `functions/plotting/config_compat.py`
- `functions/plotting/plotting_functions.py`
- `functions/plotting/bar_graph.py`
- `functions/plotting/line_graph.py`
- `functions/plotting/MIC_graph.py`
- `functions/main_hub/integrated_setup.py`
- `gen_template.py`
- `master_main.py`
- `tests/test_experiment_record_legacy_evidence.py`
- `tests/test_experiment_record_legacy_replot.py`
- `tests/test_experiment_record_plate_layouts.py`
- `tests/test_experiment_record_evidence_curation.py`
- `tests/test_experiment_record_conclusion_reviews.py`
- `tests/test_experiment_record_research_records.py`
- `tests/test_experiment_record_mirrors.py`
- `tests/test_experiment_record_validation.py`
- `tests/test_integrated_setup.py`
- `tests/test_bar_graph_axes.py`
- `tests/test_plotting_config_compat.py`
- `tests/test_template_compat.py`
- `docs/experiments/evidence-mapping-review-index.md`
- `docs/experiments/conclusion-review-index.md`
- `docs/experiments/250701_aqm_optowell_trial.md` (removed)
- `docs/experiments/250715_aqm_optowell_trial.md` (removed)
- `docs/experiments/250722_aqm_optowell_trial.md` (removed)
- `docs/experiments/250805_aqm_BglBrick_replication.md` (removed)
- `docs/experiments/250812_aqm_BglBrick_replication_reader.md` (removed)
- `docs/experiments/250812_aqm_BglBrick_replication_shaker.md` (removed)
- `docs/experiments/250903_aqm_optowell_trial_4e.md` (removed)
- `docs/index.md`
- `docs/engineering/experiment-records.md`
- `docs/engineering/gen-template.md`
- `docs/engineering/master-main-modularization-audit.md`
- `docs/architecture.md`
- `docs/history.md`
- `experiment_data/<40 canonical runs>/evidence/legacy-map.yaml`
- `experiment_data/<47 runs>/plate_layout.csv`
- `experiment_data/<51 runs>/<run_id>.md`
- `experiment_data/260515_nluc_test_r1/evidence/mapping-review.pre-split.md`
- `experiment_data/260515_nluc_test_r1_<acquisition>/`
- `experiment_data/<39 canonical runs>/evidence/FNN.svg`
- `experiment_data/<39 canonical runs>/evidence/manifest.yaml`
- `experiment_data/<40 canonical runs>/evidence/conclusion-review.md`

### Summary

- Added a dry-run-first Stage 4 generator for deterministic one-row-per-well
  plate CSV files and local Markdown plate summaries.
- Parsed both legacy side-by-side workbook plate blocks and current
  one-plate-per-sheet workbooks, producing 47 layouts with 64 physical plates,
  4,632 well rows, and 2,311 occupied wells.
- Reconciled semantic metadata against the authoritative workbook: 2,118 rows
  matched structured metadata, 90 rows were corrected from workbook text, and
  2,424 rows retained conservative workbook-text semantics.
- Preserved exact cell text, fill colors, and ambiguous legacy lines without
  inventing condition or reporter assignments.
- Extended validation to cover the normalized CSV contract, plate geometry,
  run identity, unique wells, hashes, links, and summary-to-CSV hash markers.
- Updated mirror regeneration to preserve each companion run's local normalized
  plate metadata and generated summary.
- Validated all 47 canonical and mirror notes after Stage 4.
- Added a dry-run-first Stage 5 mapper that audits every legacy PNG name against
  existing pipeline SVGs without changing curated evidence manifests.
- Routed multi-run references using explicit run names, gain/protocol/plate
  qualifiers, and recorded Results context, and preferred the configured
  bar-plot axis when historical linear/log variants coexist.
- Generated 40 schema-validated candidate maps covering all 83 legacy PNG
  references: 25 deterministic matches, 19 human-review ambiguities, and 39
  explicit Stage 6 regeneration gaps across 28 target runs.
- Added canonical and mirror pointers to the shared map, plus validation for
  inventory coverage, run ownership, summary consistency, candidate paths, and
  SVG hashes.
- Confirmed all 40 curated evidence manifests remain empty after Stage 5.
- Added a static-audit and temporary-copy Stage 6 re-plot workflow for the 30
  documented runs that lacked SVG output.
- Verified every historical config, plate setup, configured raw file, and
  pipeline entry point before writing; no run-local configuration or setup
  needed editing.
- Added shared compatibility handling for legacy template headers, optional
  metadata/style settings, legend aliases, and reference-free plot suites.
- Generated 648 SVGs using each run's configured axis scale (27 linear and 3
  log), preserving all prior PDFs and recording per-run input hashes,
  provenance, and logs.
- Reran Stage 5 after re-plotting: 40 mappings are deterministic, 37 are
  ambiguous, 6 are unmatched, and none still require plot regeneration.
- Generated 40 `evidence/mapping-review.md` documents with candidate previews
  and durable reviewer-decision blocks, plus a consolidated review index with
  17 required-review and 23 confirmation-only records.
- Re-verified the 16 required-review records other than 260515 after manual
  adjudication: all 40 decision blocks are accepted, correctly formatted, and
  point to existing SVG files.
- Split the four independent 260515 acquisitions into OD600 0 h, luminescence
  0 h/gain 135, luminescence 1 h/gain 135, and luminescence 1 h/gain 200
  sibling run folders without modifying the preserved source configuration,
  raw workbooks, or prior result artifacts.
- Added deterministic two-source workbook selection and single-wavelength bar
  plotting support, then processed all four configurations into distinct final
  datasets, four PDFs, and 70 valid SVG files.
- Added hashed `subexperiment.yaml` provenance records, generated four run-local
  experiment-note mirrors, linked the processed outputs from the canonical
  note, and rerouted all five 260515 legacy references to their acquisition
  folders.
- Preserved the obsolete 260515 review decisions in
  `mapping-review.pre-split.md` and reset the live five decisions to pending
  against the new candidates.
- Validated all 51 canonical and mirror notes, checked every split input/output
  hash and SVG document, and passed all 183 repository tests.
- Re-verified all 40 deterministic matches after the 250903 acceptance: all
  reviewed SVGs have the correct run, plot identity, axis variant, and hash.
- Added a dry-run-first Stage 7 curator that consumes accepted decision blocks,
  enforces registered source runs, validates SVGs, creates stable `FNN`
  identities, and refuses to overwrite changed immutable snapshots.
- Curated 78 accepted SVGs into 39 canonical evidence manifests and generated
  evidence galleries in canonical notes and all companion mirrors. The five
  pending 260515 entries remain uncurated.
- Preserved `supports: []` because the migrated Conclusions sections have not
  yet been separated into reviewed `CNN` claims; no scientific support
  relationship was inferred from freeform Results prose.
- Updated mirror regeneration to tolerate only the expected gallery drift that
  occurs after a canonical manifest gains evidence, while retaining identity
  and unrelated validation guards.
- Verified that all 78 snapshots are byte-identical to their recorded sources
  and that all 51 experiment notes pass full file-integrity validation.
- Passed all 188 repository tests after adding Stage 7 curation and mirror
  regeneration coverage.
- Confirmed from Obsidian's live registry that the repository root is the
  active vault and documented that `docs/` and `experiment_data/` share that
  vault.
- Curated the five accepted acquisition-specific 260515 figures, completing
  Stage 7 with all 83 reviewed snapshots across all 40 canonical manifests.
- Added a dry-run-first Stage 8 source-audit generator that removes migrated
  visual-label noise, separates source statements, classifies reported
  evidence versus interpretation and unknown/action content, suggests related
  figures for review, and preserves decision blocks across regeneration.
- Generated 40 `evidence/conclusion-review.md` documents and a consolidated
  queue containing 130 statements: 74 reported observations, 34
  interpretations, and 22 unknowns/actions.
- Explicitly recorded that 260609, 260610, and 260703 have curated figures but
  no narrative interpretation; no conclusions were inferred from the figures
  alone.
- Re-ran the complete repository suite after the Stage 8 additions; all 192
  tests pass.
- Made `<run_id>.md` the generated, durable experiment research record for both
  setup paths and as a pre-processing safeguard in `master_main.py`.
- Removed seven obsolete placeholder summaries under `docs/experiments/` after
  their run-local research records became the canonical experiment documents.
- Added stable spaces for study intent, alternative hypotheses, sources,
  success criteria, knowledge gaps, decisions, and ideas to all 51 existing
  notes without replacing their authored narrative, figures, or conclusions.
- Defined extractable `HNN`, `SNN`, `ONN`, `CNN`, `GNN`, `DNN`, `XNN`, and
  `INN` entries so future Codex workflows can synthesize records without
  guessing entity types from freeform prose.
- Changed legacy setup regeneration to preserve existing Markdown, raw data,
  results, and evidence instead of deleting the entire run folder.
- Passed all 196 repository tests after adding research-record generation,
  extraction, migration, validation, and setup integration coverage.
- Audited the complete `master_main.py` execution path, all runtime and dynamic
  imports, every active plotting function, all 51 run configurations, relevant
  main-hub callers, and current test seams.
- Proposed a staged migration to typed pipeline contracts, checked stage
  adapters, independently callable plot renderers, composable plot recipes,
  authoritative artifact results, and backward-compatible configuration.

### Follow-up

- Review the 40 Stage 8 conclusion documents, supplying exact claim wording and
  direct `FNN` support only for statements promoted to `CNN` conclusions.
- Decide whether 260609, 260610, and 260703 require source-backed narrative
  additions or should remain figure-only records.
- Decide which run-local Markdown, CSV, manifest, and evidence artifacts should
  be selectively tracked before removing any Obsidian rollback sources.

## 2026-07-28

### Files Changed

- `main_hub.py`
- `functions/main_hub/views/__init__.py`
- `functions/main_hub/views/common.py`
- `functions/main_hub/views/config.py`
- `functions/main_hub/views/embedded_report.py`
- `functions/main_hub/views/process.py`
- `functions/main_hub/views/process_controls.py`
- `functions/main_hub/views/results.py`
- `functions/main_hub/views/setup.py`
- `functions/main_hub/views/setup_fields.py`
- `functions/main_hub/views/setup_plate.py`
- `functions/main_hub/views/setup_review.py`
- `functions/main_hub/views/setup_start.py`
- `functions/main_hub/integrated_setup.py`
- `functions/main_hub/pipeline_submission.py`
- `functions/main_hub/plot_workspace.py`
- `functions/main_hub/setup_actions.py`
- `functions/main_hub/setup_session.py`
- `tests/test_main_hub.py`
- `tests/test_main_hub_config_views.py`
- `tests/test_main_hub_control_factories.py`
- `tests/test_main_hub_embedded_report.py`
- `tests/test_main_hub_process_views.py`
- `tests/test_main_hub_setup_fields.py`
- `tests/test_main_hub_setup_views.py`
- `tests/test_integrated_setup.py`
- `tests/test_setup_actions.py`
- `tests/test_setup_session.py`
- `tests/test_pipeline_submission.py`
- `tests/test_main_hub_views.py`
- `functions/experiment_records/__init__.py`
- `functions/experiment_records/__main__.py`
- `functions/experiment_records/migrate_obsidian.py`
- `functions/experiment_records/mirror_notes.py`
- `functions/experiment_records/validation.py`
- `functions/experiment_records/schemas/experiment-note.schema.json`
- `functions/experiment_records/schemas/evidence-manifest.schema.json`
- `tests/test_experiment_record_validation.py`
- `tests/test_experiment_record_migration.py`
- `tests/test_experiment_record_mirrors.py`
- `experiment_data/<40 canonical runs>/<run_id>.md`
- `experiment_data/<40 canonical runs>/evidence/manifest.yaml`
- `experiment_data/<7 companion runs>/<run_id>.md`
- `requirements-main-hub.txt`
- `docs/engineering/experiment-records.md`
- `docs/index.md`
- `docs/architecture.md`
- `docs/engineering/main-hub.md`
- `docs/history.md`

### Summary

- Split the main Marimo page's 741-line, 77-dependency composition cell into explicit setup, pipeline, job-management, results, and final page cells while keeping widget and state ownership visible in the notebook DAG.
- Added a narrow eight-dependency final page boundary and regression coverage for the three workflow panels.
- Extracted stateless Run hub, SVG-download, plotting-rerun, version-comparison, run-list, and results-workspace presentation into typed helpers under `functions/main_hub/views/`.
- Kept report polling, tab values, downloads, job callbacks, plot restoration, and other side effects in `main_hub.py`.
- Added behavioral renderer tests for success, error, empty, changed-draft, queued-job, and active-tab views.
- Extracted pipeline readiness, source context, queue feedback, background-job details, and Process-workspace presentation into `views/process.py`.
- Kept execution-plan inputs, source widgets, enqueue/cancel actions, polling, selected-job state, and log reads explicit in the notebook.
- Added behavioral process-view tests and moved Process presentation assertions out of the notebook source-coupling test.
- Extracted the 516-line integrated Plate Setup renderer into typed identity, layout, and review/save presentation boundaries under `views/setup.py`.
- Replaced the former 46-dependency renderer with small reactive state/control adapter cells and a seven-dependency composition cell while retaining setup mutations, previews, validation, and saves in the notebook/service layer.
- Added behavioral setup-view coverage and moved layout, workbook-style, clone/edit, and save-feedback assertions away from notebook source text.
- Replaced the 178-line selected-well editor cell with a canonical selection-preparation function and two small reactive adapter cells.
- Moved the cohesive twelve-field widget schema into `views/setup_fields.py`, reduced the cell's public outputs from seventeen names to the four objects actually consumed, and retained widget values and action triggers in the notebook DAG.
- Added domain and widget-factory tests for missing drafts, invalid well IDs, current values, custom dropdown entries, replicate fallback, and disabled controls.
- Extracted the 118-line Master Configuration presentation cell into `views/config.py`, with separate immutable state and control adapters plus a three-dependency renderer cell.
- Kept module selectors, YAML editing, draft parsing, confirmation, and atomic writes in the notebook/service layer, and added behavioral view tests for validation and write-result states.
- Replaced the 86-line mixed plate-layout mutation cell with a typed request-construction cell and a six-dependency execution cell backed by `setup_actions.py`.
- Centralized plate-type, clear-well, and apply-values validation and immutable draft updates while leaving button values, widget reads, and Marimo state setters visible in the notebook DAG.
- Added action tests covering validation order, blank/custom values, replicate conversion, selection retention, and result messages.
- Extracted pipeline-submission validation, setup initialization/resizing/save preparation, and keyboard clipboard operations into typed service modules while leaving state setters, spinners, and enqueue calls in Marimo cells.
- Moved process-source, selected-job, setup-start, plate-selector/grid, setup-review, and Master Configuration widget groups into focused factories with behavioral tests.
- Moved embedded-report image virtualization, plot-version revision signatures, one-graph comparison rendering, and the legacy setup launcher out of notebook cells.
- Reduced `main_hub.py` from 5,264 lines at the start of the staged refactor to 2,339 lines while preserving 99 explicit reactive cells. The remaining highest-pressure cells are the cohesive import registry, typed layout-request adapter, and notebook-owned state synchronization boundaries.
- Defined version 1 JSON Schemas for run-local experiment-note frontmatter and curated SVG evidence manifests.
- Added a command-line validator for canonical/mirror relationships, required Markdown structure, plate and evidence hashes, portable embeds, and conclusion-to-evidence links.
- Documented deterministic run-note naming, generated plate-summary boundaries, immutable evidence snapshots, and the staged migration boundary.
- Added focused coverage for valid canonical and mirrored bundles plus missing files, stale hashes, PNG evidence, and undefined conclusions.
- Added a dry-run-first Obsidian migration tool that preflights complete batches, refuses accidental overwrites, and transforms the legacy section layout into the version 1 canonical note contract without inferring missing scientific claims.
- Copied 40 canonical experiment notes into their primary run folders, representing 47 related run directories, and created 40 empty evidence manifests for later SVG curation.
- Preserved all 83 former PNG embed filenames as non-embedded migration inventory, linked each note to its plate workbook and original Markdown/PDF provenance, and left the Obsidian sources and image files unchanged.
- Validated all 40 migrated bundles against the note/evidence schemas, plate hashes, canonical relationships, Markdown structure, and file references.
- Added a dry-run-first companion-mirror generator that rebases source and evidence links, uses each companion run's plate workbook, keeps evidence owned by the canonical run, and refuses accidental mirror overwrites.
- Strengthened mirror validation so deterministic canonical paths, shared record metadata, canonical roles, and canonical evidence-manifest ownership are checked directly.
- Generated seven companion-run mirrors for five multi-run records and updated their canonical provenance statuses, producing one discoverable note in each of the 47 resolved run folders.
- Validated all 47 canonical and mirrored records, including local plate hashes and rebased source-document links.

### Follow-up

- Decide which run-local Markdown, plate-layout, manifest, and evidence files should be selectively tracked before removing any Obsidian rollback sources.

## 2026-07-27

### Files Changed

- `main_hub.py`
- `master_main.py`
- `functions/main_hub/plot_workspace.py`
- `functions/plotting/lum_graph.py`
- `functions/plotting/lum_graph.yaml`
- `functions/plotting/plotting_functions.py`
- `functions/reporting/html_report.py`
- `functions/reporting/templates/experiment_hub.html.j2`
- `tests/test_html_report.py`
- `tests/test_lum_graph_plots.py`
- `tests/test_main_hub.py`
- `tests/test_plot_workspace.py`
- `docs/engineering/main-hub.md`
- `docs/engineering/plotting.md`
- `docs/engineering/reporting.md`
- `docs/references/yaml-schema.md`
- `docs/history.md`

### Summary

- Changed luminescence line, selected-timepoint bar, and mixed snapshot OD600 plots to honor their configured `yaxis` value instead of unconditionally generating both linear and log pages.
- Made bulk SVG output configurable and disabled it by default while retaining the multipage PDF.
- Added a durable plot index that maps stable graph keys to PDF pages and intended SVG paths.
- Added a Run-hub graph selector with a lazy one-click download that renders only the selected graph, saves it under `results/svg/<output_stem>/`, and returns that SVG to the browser.
- Added a legacy fallback that populates the selector directly from existing SVGs when a run predates `plot_index.json`, so historical runs do not require reprocessing before download.
- Preserved offline plot browsing by rendering indexed PDF pages when their optional SVG has not been generated.
- Made the run hub's Plate Setup section collapsed by default while preserving its workbook link, plate count, colored well tables, and anchor expansion.
- Reworked the run hub's Master configuration and Run manifest sources into hierarchical Category, Group, Component, Setting, and deeper detail columns that follow each dot-notation path, with the complete path retained beside the value and independent search filters for every column.
- Reprofiled `260721_mag_test_r2`: the representative plotting call fell from 30.50 seconds and 138 pages to 8.27 seconds and 69 pages; one indexed SVG took 0.29 seconds to generate.
- Verified the plotting, reporting, workspace, and main-hub changes with the full 89-test suite and a successful Marimo HTML export.

## 2026-07-25

### Files Changed

- `main_hub.py`
- `functions/main_hub/plot_workspace.py`
- `tests/test_main_hub.py`
- `tests/test_plot_workspace.py`
- `docs/engineering/main-hub.md`
- `docs/history.md`

### Summary

- Corrected embedded run-hub plot URLs so Marimo-managed assets render at their full size instead of resolving to duplicated `/@file/@file/...` paths and appearing missing.
- Diagnosed the reported `260721_mag_test_r2` plotting-rerun error as a post-run Marimo UI failure; retained job records confirmed that both Plotting → Reporting attempts had completed successfully.
- Separated the graph-version restore confirmation from its dependent queue button to prevent a UI element from being read in the same cell that creates it.
- Made the saved-version and graph selectors direct reactive inputs so the comparison title and both Current/Previous images refresh whenever either selection changes.
- Verified the fixes with 24 automated tests, a full Marimo HTML export, and a live browser click-through of the `260721_mag_test_r2` run hub, rerun editor, comparison workspace, and run list.

## 2026-07-24

### Files Changed

- `.gitignore`
- `main_hub.py`
- `master_main.py`
- `functions/pipeline_stages.py`
- `functions/main_hub/job_manager.py`
- `functions/main_hub/job_worker.py`
- `functions/main_hub/plot_workspace.py`
- `functions/main_hub/integrated_setup.py`
- `functions/main_hub/plate_widget.py`
- `functions/main_hub/plate_widget.js`
- `functions/main_hub/plate_widget.css`
- `requirements-main-hub.txt`
- `tests/test_integrated_setup.py`
- `tests/test_main_hub.py`
- `tests/test_job_manager.py`
- `tests/test_pipeline_stages.py`
- `tests/test_plot_workspace.py`
- `docs/architecture.md`
- `docs/engineering/data-flow.md`
- `docs/engineering/main-hub.md`
- `docs/engineering/reporting.md`
- `docs/history.md`

### Summary

- Audited and consolidated the documentation for the July 23 experiment workflow work, covering the offline results hub, expanded plotting and filtering, stable Marimo navigation, schema-driven YAML configuration, and integrated new-family/clone setup.
- Confirmed the engineering guides already describe automatic replicate selection, multi-well plate editing, generated-workbook preview validation, atomic setup-folder creation, and the legacy desktop designer fallback.
- Corrected the July 23 file inventory to include the plotting engineering guide changed during that session.
- Replaced the setup plate table with a color-aware AnyWidget grid that supports rectangular mouse dragging plus Control/Command additive selection.
- Changed field targeting from a multi-select control to an **Apply** checkbox beside every field and populated the editor from the selected well's current values.
- Added single-well-to-many and relative block copy/paste behavior matching the desktop template designer, including plate-boundary validation.
- Read Selection fill colors back from the generated `plate_setup.xlsx` and applied them directly to the workbook preview tables, avoiding a lossy image conversion.
- Pinned the Marimo/AnyWidget runtime dependencies and added regression coverage for well-selection adapters, clipboards, generated fill colors, and the new hub controls.
- Hardened mouse dragging with window-level mouse tracking and cell-bound hit testing so a held click continues selecting across well boundaries.
- Moved the value editor beside the plate, placed unlabeled field checkboxes flush against their inputs, and added a **Check All** action.
- Replaced the copy/paste buttons with Control/Command+C and Control/Command+V shortcuts scoped to the focused plate grid.
- Gave the field editor priority on narrow screens, kept **Check All** on its own full-width row, and added plate-only scrollbar and mouse-wheel horizontal navigation.
- Added mouseover-based drag continuation and a persistent drag cursor as fallbacks for held selection across the widget boundary.
- Added plate-count editing to active setup drafts: append a blank typed plate or remove the selected plate while preserving and renumbering all retained plate records.
- Added an **Edit a current run** starting point that loads both `gen_template_info.yaml` and `master_config.yaml` into the integrated editor.
- Guarded in-place saves with a fresh workbook preview, explicit review confirmation, exact run-name entry, and YAML validation.
- Limited existing-run replacement to the four setup files, preserved raw data and generated outputs, and retained the previous setup files in a timestamped `setup_backups/` folder.
- Verified the edit loader against `260721_mag_test_r2`, exported the Marimo app successfully, and added regression coverage for resizing and artifact-preserving overwrite behavior.
- Added selective Import, Transform, Analysis, Plotting, and Reporting execution through `master_main.py --stages`.
- Added persisted Import/Transform runtime caches and stage-state fingerprints so successful upstream work can be reused and configuration/input changes automatically mark only real downstream consumers stale.
- Added Process-panel modes for the recommended rerun, a selected stage plus downstream stages, or exactly one selected stage; blocked plans now identify missing or stale upstream artifacts and disable execution.
- Smoke-tested a full run on a temporary copy of `260416_mCherry_rep_test_r1`, changed one plotting parameter, confirmed the recommendation narrowed to Plotting → Reporting, and verified the Import and Transform completion timestamps remained unchanged.
- Replaced synchronous Process execution with a persistent two-worker background queue that serializes attempts for the same run and survives hub restarts.
- Deferred source-file preparation to worker startup so queued imports preserve their ordered source selections without overwriting an active same-run attempt.
- Added stage-level progress events, queue filtering, full-text attempt/log search, selected-attempt inspection, and process-group cancellation.
- Retained one immutable log and JSON record for every queued attempt, reconciled workers that exit unexpectedly, and added optional macOS notifications for jobs lasting at least 60 seconds.
- Smoke-tested a detached Reporting job through the real scheduler and verified it reached Succeeded with 100% progress after the enqueue process returned.
- Added an internal Browse Results workspace that embeds the current run hub, edits and validates `plotting.params`, queues complete Plotting → Reporting reruns, and refreshes the report after success.
- Added transactional graph versions under `results/.plot_versions/`, including automatic rollback on failure or cancellation, stage-owned artifact cleanup, searchable side-by-side SVG comparison, and guarded background restoration.

### Follow-Ups

- Perform a manual browser click-through of pointer dragging, additive selection, and field hydration in the interactive main-hub setup workflow.

## 2026-07-23

### Files Changed

- `master_main.py`
- `functions/gen_template/master_config_REF.yaml`
- `functions/reporting/__init__.py`
- `functions/reporting/html_report.py`
- `functions/reporting/templates/experiment_hub.html.j2`
- `functions/plotting/lum_graph.py`
- `functions/plotting/lum_graph.yaml`
- `tests/test_html_report.py`
- `tests/test_lum_graph_plots.py`
- `docs/index.md`
- `docs/architecture.md`
- `docs/engineering/data-flow.md`
- `docs/engineering/plotting.md`
- `docs/engineering/reporting.md`
- `docs/history.md`
- User shell configuration `~/.zshrc`
- `main_hub.py`
- `functions/main_hub/__init__.py`
- `functions/main_hub/controller.py`
- `functions/main_hub/config_builder.py`
- `functions/main_hub/integrated_setup.py`
- `tests/test_main_hub.py`
- `tests/test_integrated_setup.py`
- `docs/engineering/main-hub.md`
- `AGENTS.md`
- `.gitignore`
- Reusable Codex skill `~/.codex/skills/master-config/`

### Summary

- Added an artifact-driven reporting stage that writes a self-contained, run-local experiment hub and JSON run manifest after plotting.
- Added offline plot galleries, PDF fallbacks, searchable/sortable/paginated workbook tables, native artifact links, pipeline metadata, and runtime timing/dataframe summaries.
- Added a standalone CLI that accepts an absolute path, exact experiment name, or unique date/name prefix, plus an `experiment-hub` zsh helper that activates the `DunlopLab` environment before invoking it.
- Enabled reporting by default for older configurations and added an explicit reporting block to new experiment templates.
- Added discovery, rendering, repeatability, custom-output, and run-prefix regression coverage.
- Generated and structurally validated hubs for representative historical runs, then verified the automatic hook on one-source `260416_mCherry_rep_test_r1` and mixed-source `260703_nbit_test_r5`.
- Replaced collapsed plot galleries with always-visible inline figures and combined dropdown filters for plot set, condition scope, and plot type; condition classification uses finalized run metadata rather than a fixed list of strain names.
- Made the raw, finalized, and analysis sections collapsible and added mouse-drag panning to every wide table.
- Added collapsible, flattened path/value tables for reading the master configuration and run manifest without opening their source files.
- Regenerated the `250909`, `260416`, `260703`, and `260721` hubs and expanded report tests to cover categorization, inline plots, collapsible sections, draggable tables, and run-detail tables.
- Removed the fixed 16:9 plot preview frame so SVG figures render at their complete natural aspect ratio, and added a one/two/three-plots-per-row display-density selector with a single-column mobile fallback.
- Changed `lum_graph.py` to always generate linear- and log-Y versions, plus initial- and peak-normalized line versions calculated per replicate; stable title and filename tags make every variant searchable and filterable.
- Added explicit Y-axis-scale and temporal-normalization filters to the experiment hub, while preserving condition-first names for condition-specific plots.
- Reprocessed one-source `260721_mag_test_r2` and mixed-source `260703_nbit_test_r5`, then confirmed the generated hubs classify the new variants correctly.
- Added a data-display filter that separates grouped mean plots from per-replicate plots, with an `Other` fallback for curve-fit diagnostics.
- Added a plate-setup section that mirrors the generated workbook's worksheets, coordinates, multiline well contents, and selection colors, with a direct link to the source workbook.
- Made the complete Plots section collapsible by default; navigating to its section link expands it automatically.
- Added the first Marimo experiment-main-hub scaffold with setup, processing, and browsing menus over the existing pipeline entry points.
- Added a testable controller for run discovery, Drive source matching and copying, two-source importer prompt input, run-local locking/logging, report regeneration, template-GUI launching, and local artifact opening.
- Installed Marimo in the `DunlopLab` environment and added a `main-hub` shell helper; the plate-layout GUI continues to launch through `DunlopLab_GUI`.
- Replaced rebuildable main-hub tabs with a stable navigation control so reactive field changes no longer return Process or Browse users to the initial Setup tab.
- Updated the reusable `$master-config` skill and its format reference for the optional ordered `data_analysis` stage between transformation and plotting.
- Added a Set Up configuration builder that discovers canonical import, transform, analysis, and plotting modules; previews a complete four-stage config; inherits generated plate format and reporting settings; validates module functions and mixed-workflow compatibility; and atomically writes `master_config.yaml` while retaining the prior file.
- Made the generated setup config an editable YAML draft with live syntax, duplicate-key, stage-order, filename, module/function, and compatibility validation; confirmed writes now use the edited text exactly, while module selectors remain authoritative. Existing-run editing, plotting reruns, and hub refresh are reserved for the later rerun workflow.
- Added integrated experiment setup to the main hub: start a new family or clone a prior run, automatically choose the next family replicate, edit multi-selected plate wells in batches, preview the actual generated `plate_setup.xlsx`, and atomically save the complete starter run only after preview confirmation.
- Kept the original desktop `gen_template.py` interface available in a legacy accordion while moving reusable naming, plate-state, workbook, and cloning operations into a GUI-independent setup module with regression coverage.

### Follow-Ups

- Perform a manual browser visual pass on a generated hub; the in-app browser backend was unavailable during this session.

## 2026-07-21

### Files Changed

- `functions/plotting/lum_graph.py`
- `functions/plotting/lum_graph.yaml`
- `tests/test_lum_graph_plots.py`
- `docs/engineering/plotting.md`
- `docs/history.md`
- Ignored run config `experiment_data/260721_mag_test_r2/master_config.yaml`

### Summary

- Generalized `lum_graph.py` so it accepts both standard one-source transform DataFrames and source-keyed mixed transform bundles.
- Added plots for transform-provided reference-normalized readouts such as `RFP/OD600`, covering the full time course, condition-specific means, per-replicate traces, and selected-timepoint bars; mixed snapshot data receives normalized bar pages when available.
- Kept raw-wavelength labels configurable while giving normalized readouts accurate fallback axis labels.
- Configured `260721_mag_test_r2` to import one plate-reader time-series workbook and plot it with `lum_graph.py`.
- Added regression coverage for both mixed two-source and standard one-source plotting inputs, and smoke-tested the mixed path against the transformed `260703` data.

### Follow-Ups

- Process `260721_mag_test_r2` after its raw workbook is available.

## 2026-07-15

### Files Changed

- `functions/plotting/bar_graph.py`
- `tests/test_bar_graph_axes.py`
- `docs/history.md`

### Summary

- Fixed the initial all-condition `bar_graph.py` pages so non-OD readout pages apply `bar_plot.yaxis` and `bar_plot.ylim`, while the OD600/OD700 page keeps its own autoscaled y-axis.
- Added a regression test that verifies the configured bar-plot y-limits are applied to the initial non-OD all-condition bar pages.
- Reran `260715_mag_test_r1_opaque` and `260715_mag_test_r1_optoplate`; both regenerated bar plots and analysis outputs successfully.

### Follow-Ups

- None.

## 2026-07-14

### Files Changed

- `gen_template.py`
- `functions/plotting/lum_graph.py`
- `functions/plotting/lum_graph.yaml`
- `functions/data_import/platereader_snap.py`
- `functions/df_transform/data_transform.py`
- `functions/df_transform/data_transform.yaml`
- `tests/test_gen_template_clipboard.py`
- `tests/test_lum_graph_plots.py`
- `tests/test_platereader_snap.py`
- `tests/test_transform_mix_export.py`
- `docs/engineering/gen-template.md`
- `docs/engineering/plotting.md`
- `docs/engineering/df-transform.md`
- `docs/history.md`

### Summary

- Added an OD600 per-condition bar plot to `lum_graph.py` that uses the snapshot side of the mixed import/transform bundle.
- Added optional `od600_bar_plot` settings to the luminescence plotting YAML for visibility, y-axis scale/limits, label text, and value label formatting.
- Changed mixed transforms to export one `results/final_data.xlsx` workbook with source-specific snap/time sheets instead of separate snap/time workbooks.
- Fixed snapshot plate-reader import so Excel column labels like `1.0` normalize to well IDs like `B1`, allowing OD600 values to merge with template metadata.
- Added block copy/paste support to `gen_template.py` so a selected source block can be pasted from one destination anchor well while preserving relative well offsets.
- Added `normalization.method` to `data_transform.py`/`data_transform.yaml` so normalized columns can divide by either the initial value (`init`) or each series maximum (`max`).
- Generalized normalized luminescence plot titles and y-axis labels so they no longer describe every normalized series as time-zero normalized.
- Added regression tests that verify the mixed luminescence PDF/SVG bundle includes the OD600 snapshot bar page, the mixed transform workbook preserves OD600 and luminescence in the appropriate source sheets, snapshot column labels drop Excel float artifacts, template block clipboards paste with spreadsheet-style anchoring, and transform normalization supports both `init` and `max`.

### Follow-Ups

- Consider whether active mixed-run `master_config.yaml` files should set explicit `od600_bar_plot.ylim` values for consistent OD600 scale across runs.

## 2026-07-08

### Files Changed

- `functions/data_analysis/curve_fit.py`
- `functions/data_analysis/curve_fit.yaml`
- `tests/test_curve_fit_plots.py`
- `docs/engineering/data-analysis.md`
- `docs/references/yaml-schema.md`
- `docs/history.md`
- Ignored run configs under `experiment_data/260515_nluc_test_r1/`, `experiment_data/260528_nluc_test_r2/`, `experiment_data/260602_nluc_test_r3/`, `experiment_data/260609_nbit_test_r1/`, `experiment_data/260610_nbit_test_r2/`, `experiment_data/260617_nbit_test_r3/`, `experiment_data/260630_nbit_test_r4/`, and `experiment_data/260703_nbit_test_r5/`

### Summary

- Added MASE to curve-fit results so every successful fit exports the scaled error metric alongside R^2 and RMSE.
- Included MASE in the curve-fit diagnostics legend title beneath the model equation.
- Expanded curve-fit analysis so `analysis_target` can be a list, giving mean and normalized data their own result rows and diagnostics pages in one analysis run.
- Added standard-deviation support to curve-fit diagnostics so available input SD columns are exported and plotted as error bars.
- Constrained the single-exponential decay baseline to `C >= 0` so half-life estimates cannot be driven by nonphysical negative asymptotes.
- Moved curve-fit-owned files into `results/analysis/` and added per-page SVG export for curve-fit diagnostics.
- Added nested `fit_plot` configuration for curve-fit diagnostic plot output names, axes, points, error bars, fit lines, and legends.
- Updated active NLuc/NanoBiT run configs from `260515` through `260703` so curve fitting targets both raw and time-zero-normalized luminescence with the current diagnostics plot settings.
- Reran `260528`, `260602`, `260609`, `260610`, `260617`, and `260630` after the config update; each produced curve-fit workbooks, PDFs, and matching SVG diagnostics under `results/analysis/`.
- Added regression tests for the MASE formula, legend text, nonnegative exponential baselines, standard-deviation plotting, SVG output, nested plotting config, and multi-target result/plot generation.

### Follow-Ups

- Decide whether future diagnostics should flag MASE thresholds directly in the plot when a fit is poor.

## 2026-07-07

### Files Changed

- `functions/data_analysis/curve_fit.py`
- `functions/data_analysis/curve_fit.yaml`
- `functions/df_transform/data_transform.py`
- `tests/test_curve_fit_plots.py`
- `tests/test_transform_parameter_only.py`
- `docs/engineering/df-transform.md`
- `docs/engineering/data-analysis.md`
- `docs/history.md`

### Summary

- Fixed transform label construction so `unique_label` and `plotting_label` use populated canonical `parameter_*` metadata, including values and units from legacy alias columns when canonical cells are empty.
- Added curve-fit diagnostics plotting so each fitted series writes a PDF page with the fit input data, fitted curve, and R^2/parameter summary.
- Refactored curve fitting around a fit-family registry and added callable model support for linear, logarithmic, Hill, and sinusoidal fits alongside single-exponential decay.
- Added config knobs for enabling diagnostics, naming the diagnostics PDF, and setting the smooth fitted-curve resolution.
- Added regression tests for fit-curve generation, per-group diagnostics PDF creation, opt-out behavior, failed-fit data-only diagnostic pages, registered fit families, and logarithmic x-value validation.
- Updated the data-analysis engineering notes with the new curve-fit diagnostics artifact.
- Collapsed curve-fit diagnostics to a single combined legend so the fit statistics and input/fit entries no longer render as separate boxes.
- Changed the combined diagnostics legend title to show the model equation before the fitted values, so parameter names are readable in context.

### Follow-Ups

- Consider adding multi-panel fit diagnostics if runs begin producing enough fit groups that one page per series becomes cumbersome.

## 2026-07-01

### Files Changed

- `functions/df_transform/data_transform.py`
- `functions/data_analysis/curve_fit.py`
- `functions/plotting/lum_graph.py`
- `docs/engineering/df-transform.md`
- `docs/engineering/plotting.md`
- `docs/history.md`
- `experiment_data/260602_nluc_test_r3/results/analysis.xlsx`
- `experiment_data/260602_nluc_test_r3/results/curve_fit_results.xlsx`
- `experiment_data/260602_nluc_test_r3/results/lum_graphs.pdf`
- `experiment_data/260602_nluc_test_r3/results/snap/final_data.xlsx`
- `experiment_data/260602_nluc_test_r3/results/time/final_data.xlsx`
- `experiment_data/260630_nbit_test_r4/results/analysis.xlsx`
- `experiment_data/260630_nbit_test_r4/results/curve_fit_results.xlsx`
- `experiment_data/260630_nbit_test_r4/results/lum_graphs.pdf`
- `experiment_data/260630_nbit_test_r4/results/snap/final_data.xlsx`
- `experiment_data/260630_nbit_test_r4/results/time/final_data.xlsx`

### Summary

- Consolidated the remaining metadata compatibility handling in `data_transform.py` into a single canonicalization helper so downstream transform logic now operates on `parameter_*` only.
- Kept the legacy `inducer_*` and `*_concentration` bridge only at the transform input boundary, which preserves older template workbook continuity while still exporting parameter-only DataFrames.
- Removed stale `inducer_*` exclusions from `curve_fit.py` because transformed analysis inputs are now canonical parameter-only outputs.
- Re-ran `260630_nbit_test_r4` to confirm that a run with legacy template workbook headers still completes successfully and still exports parameter-only transform outputs after the cleanup.
- Fixed `lum_graph.py` so mixed luminescence plots now apply `line_plot.xlim` on raw and normalized line pages and `line_plot.ylim` on the raw line pages.
- Stabilized mixed-transform Excel exports by serializing the `snap` and `time` writes and saving each workbook through a temp file before replacing the target output.
- Re-ran `260602_nluc_test_r3` successfully end to end after the export fix and regenerated the luminescence plot outputs with the corrected x-axis handling.

### Follow-Ups

- Move legacy template-column canonicalization upstream into the data-import path when you are ready to stop carrying that bridge inside `data_transform.py`.
- After import-time canonicalization exists, remove the remaining legacy alias map from `data_transform.py`.
- Continue reducing `inducer_*` compatibility in `master_main.py` and `gen_template.py` once older active runs no longer need it.

## 2026-06-30

### Files Changed

- `master_main.py`
- `gen_template.py`
- `functions/df_transform/data_transform.py`
- `functions/data_analysis/curve_fit.py`
- `functions/plotting/bar_graph.yaml`
- `functions/plotting/line_graph.yaml`
- `functions/plotting/MIC_graph.yaml`
- `functions/df_transform/data_transform.yaml`
- `functions/plotting/plotting_functions.py`
- `functions/plotting/MIC_graph.py`
- `functions/plotting/zzlegacy/251029_plotting_functions.py`
- `functions/df_transform/legacy/251017_data_transform.py`
- `tests/test_plotting_order.py`
- `tests/test_config_aliases.py`
- `docs/history.md`
- `docs/engineering/df-transform.md`
- `docs/engineering/plotting.md`
- `docs/references/yaml-schema.md`
- `experiment_data/`
- `functions/gen_template/template_REF.xlsx`

### Summary

- Renamed the concentration suffix from `_concentration` to `_value` across the active code paths, generator/template sources, tests, and the main engineering docs.
- Continued the `inducer_*` to `parameter_*` migration so `parameter_*` is now the canonical runtime vocabulary in `master_main.py`, plotting helpers, MIC graphs, data transform output, and the template generator.
- Updated the generator source and the copied template workbook so new experiment folders now start with `parameter_*` column names instead of `inducer_*`.
- Preserved legacy `inducer_*` names only as compatibility aliases for loading older configs, layouts, and transformed data.
- Added regression tests to verify config alias normalization and plotting order under the new `parameter_*` schema.
- Updated the existing text-based run artifacts under `experiment_data/` to use the `_value` suffix where applicable.
- Migrated all current `experiment_data/**/master_config.yaml` files from `inducer_*` keys to `parameter_*` keys so maintained run folders now match the canonical config schema.
- Updated the data-processing SOP and the shared `data_transform.yaml` reference to use "parameters" terminology instead of "inducers".
- Made `CFU_graph.py` accept `parameter_*` gradient config names while still tolerating older unit-key aliases.
- Changed `gen_template.py` and `data_transform.py` so new-run layout metadata and transformed outputs are now canonicalized to `parameter_*` only; legacy `inducer_*` inputs are still accepted on load, but they are no longer re-emitted in new transform exports.
- Added a regression test to verify that legacy template metadata is transformed into parameter-only DataFrame outputs.

### Follow-Ups

- Decide whether archived reference folders should remain frozen with `inducer_*` names or be rewritten for terminology consistency.
- Rewrite the remaining user-facing docs and historical outputs that still describe the old inducer naming.
- Remove or simplify compatibility aliases only after the active experiment set has fully transitioned and no older runs need to be opened with the current tools.

## 2026-06-11

### Files Changed

- `master_main.py`
- `functions/plotting/plotting_functions.py`
- `functions/plotting/lum_graph.py`
- `functions/plotting/lum_graph.yaml`
- `experiment_data/260610_nbit_test_r2/master_config.yaml`
- `.gitignore`
- `docs/references/archived_runs/README.txt`
- `experiment_data/LOCAL_DATA_NOTE.txt`
- `docs/engineering/change-log.md`
- `docs/engineering/data-flow.md`
- `docs/engineering/plotting.md`
- `docs/references/yaml-schema.md`
- `docs/history.md`

### Summary

- Added a terminal-only experiment-folder picker that shows the 10 newest dated run folders and accepts a `0-9` selection when `master_main.py` is launched from an interactive shell without `--folder`.
- Added a `--folder` override so non-interactive runs can skip the picker and process a specific experiment folder directly.
- Updated the engineering docs to describe the new folder-selection contract and the command-line override.
- Added an optional `line_plot.normalized_ylim` setting for `lum_graph.py` so time-zero-normalized luminescence plots can clamp the y-axis when a run needs a tighter view.
- Scoped control-only legend entries to the plotted subset so figure legends no longer pick up conditions from outside the current figure.
- Published the framework-only GitHub repository snapshot while keeping generated experiment contents out of version control and recording the local-data marker convention with small note files.
- Reordered `docs/history.md` into strict newest-date-first order and updated the `document` skill so future history entries follow the same top-first convention.

### Follow-Ups

- Keep the `data-run` helper and any related docs aligned if the folder-selection flow changes again.

## 2026-06-03

### Files Changed

- `docs/history.md`
- `experiment_data/260602_nluc_test_r3/master_config.yaml`
- `experiment_data/260602_nluc_test_r3/raw_data/260602_nluc_test_r3.xlsx`
- `experiment_data/260602_nluc_test_r3/raw_data/260602_nluc_test_r3_lum.xlsx`
- `experiment_data/260602_nluc_test_r3/results/analysis.xlsx`
- `experiment_data/260602_nluc_test_r3/results/curve_fit_results.xlsx`
- `experiment_data/260602_nluc_test_r3/results/lum_graphs.pdf`

### Summary

- Processed the `260602_nluc_test_r3` experiment folder with the mixed import workflow and curve-fit analysis enabled.
- Added the `data_analysis` block to the run config so `single_exponential_decay` fits run before plotting.
- Generated the analysis workbook, curve-fit workbook, and luminescence plot outputs for the run.

### Follow-Ups

- Continue the `t_half` analysis next session by confirming whether the reported half-life should stay relative to the fitted baseline or be reframed for a raw-signal comparison.

## 2026-06-02

### Files Changed

- `docs/engineering/data-analysis.md`
- `docs/history.md`
- `docs/references/yaml-schema.md`
- `experiment_data/260528_nluc_test_r2/master_config.yaml`
- `functions/data_analysis/curve_fit.py`

### Summary

- Replaced the `curve_fit` analysis placeholder with a real dispatcher for fit families, starting with `single_exponential_decay`.
- Documented the curve-fit config contract, including `fit_family`, `analysis_target` / `fit_target`, `x_column`, and `group_by`.
- Recorded the new fit workbook export and initial-guess convention in the engineering docs and YAML schema reference.
- Updated the decay fit to use a positive `k` convention with bounds so `A * exp(-k * t) + C` decays toward `C` as intended.
- Added `t_half` plus supporting half-value fields to the curve-fit analysis output so the half-life is included in `analysis.xlsx`.

### Follow-Ups

- Add the next fit family behind the same dispatcher pattern when needed.
- Continue the `t_half` analysis next session by checking whether it should be reported as fitted half-life relative to baseline or relative to the raw initial signal for each series.

## 2026-06-01

### Files Changed

- `docs/architecture.md`
- `docs/engineering/data-analysis.md`
- `docs/engineering/data-flow.md`
- `docs/engineering/df-transform.md`
- `docs/engineering/plotting.md`
- `docs/history.md`
- `docs/references/yaml-schema.md`
- `functions/data_analysis/__init__.py`
- `functions/data_analysis/curve_fit.py`
- `functions/data_analysis/curve_fit.yaml`
- `functions/data_analysis/stats.py`
- `functions/data_analysis/stats.yaml`
- `functions/df_transform/data_transform.py`
- `functions/gen_template/master_config_REF.yaml`
- `master_main.py`
- `functions/plotting/lum_graph.py`

### Summary

- Moved time-zero normalization into the dataframe transform layer so the final grouped and combined outputs export `*_norm0` columns directly.
- Updated the mixed transform path to carry the same exported normalization contract for both snap and timeseries bundles.
- Updated `lum_graph.py` to read the exported normalized columns instead of recomputing normalization during plotting.
- Added a new `functions/data_analysis/` package scaffold for future post-transform analysis scripts.
- Added a `curve_fit` analysis module placeholder and matching YAML template so the new step follows the same repo organization pattern as import, transform, and plotting.
- Added a `stats` analysis module placeholder and matching YAML template so multi-analysis runs have a second concrete example.
- Mocked a `data_analysis` block in the generated master-config template with an enable flag and ordered script list.
- Wired `master_main.py` to read the `data_analysis` block, execute every configured script in order before plotting, and export their outputs to `results/analysis.xlsx`.
- Updated the engineering docs and YAML schema notes so both the normalization contract and the new analysis step are visible in the repo guidance.

### Follow-Ups

- Keep future normalization changes documented in `docs/engineering/df-transform.md` and `docs/engineering/plotting.md` so the data contract stays visible.
- Keep future analysis modules aligned with the shared call signature used by `master_main.py`.

## 2026-05-29

### Layout Shift

#### Files Changed

- `docs/engineering/gen-template.md`
- `docs/references/template-folder-structure.md`
- `docs/sops/experiment-readout.md`
- `docs/history.md`
- `experiment_data/260602_nluc_test_r3/gen_template_info.yaml`

#### Summary

- Documented `gen_template_info.yaml` as the saved layout record for a run.
- Clarified that run folders should include `gen_template_info.yaml` alongside the other starter files.
- Added a check in the readout SOP to verify the layout metadata after any manual well-order shift.
- Recorded the `260602_nluc_test_r3` plate-map adjustment where the layout was shifted left so the MG and blank controls occupy the first column.

### Lum Graph

#### Files Changed

- `functions/plotting/lum_graph.py`
- `functions/plotting/lum_graph.yaml`
- `functions/df_transform/data_transform.py`
- `master_main.py`
- `experiment_data/260528_nluc_test_r2/master_config.yaml`

#### Summary

- Added the mixed-workflow `lum_graph.py` plotter to consume the timeseries output from the mixed transform bundle.
- Added luminescence line plots, condition-specific plots, normalized-to-time-zero plots, per-replicate normalized plots, and first/last timepoint bar plots.
- Added the dashed red `y = 0.5` reference line to the normalized graphs to mark the half-value threshold.
- Updated the mixed-transform return contract and `master_main.py` dispatch so the new plotter receives the mixed bundle.
- Updated the run-specific config for `260528_nluc_test_r2` so the mixed workflow uses the new luminescence plotter.
- Created the `document` skill to provide a quick-save workflow for updating `docs/engineering/` and consolidating `docs/history.md` during a session.
- Added a change-log note describing the `document` skill as the quick-save workflow for documentation passes.

### Follow-Ups

- Keep future plate-map edits synchronized between the generated layout file and the run documentation.
- Keep future plot-module additions logged here when they introduce new plot families or new dispatch paths.
- Use the `document` skill for future documentation passes so same-date history entries stay consolidated.
- Next session: connect the GitHub account to Codex so repo changes can also be uploaded and documented there.

## 2026-05-27

### Files Changed

- `docs/history.md`
- `docs/engineering/data-import.md`
- `docs/engineering/df-transform.md`
- `docs/engineering/change-log.md`
- `functions/data_import/platereader_mix.py`
- `functions/data_import/platereader_mix.yaml`
- `functions/data_import/platereader_timeseries.yaml`
- `functions/df_transform/data_transform.py`
- `functions/df_transform/data_transform.yaml`
- `master_main.py`

### Summary

- Added a mixed import path that prompts for separate snap and timeseries workbooks and parses them in parallel.
- Added a mixed transform entry point inside `functions/df_transform/data_transform.py` that runs the existing single-source transform independently on each input bundle.
- Updated `master_main.py` to dispatch the mixed transform path without forcing the two datasets through the existing single-source plotting contract.
- Updated the engineering notes and change log to describe the new mixed workflow and the corresponding importer templates.
- Updated the timeseries step template to include the new two-source helper alongside the existing single-source entry point.

### Follow-Ups

- Keep future data-import workflow changes reflected in `docs/engineering/data-import.md` and logged here before ending the session.
- Add a mix-aware plotting layer that decides when and how to combine OD600 snapshots and luminescence time series at plot time.

## 2026-05-19

### Files Changed

- `docs/history.md`
- `docs/sops/data-processing.md`
- `docs/engineering/data-import.md`
- `data-run` skill docs and runner script
- `functions/data_import/platereader_snap.py`

### Summary

- Clarified that same-date ambiguity should always prompt for source-file selection instead of auto-selecting.
- Clarified that the snapshot importer should always prompt for OD/reference and second wavelength selection from `raw_data/`.
- Updated the documentation to describe the terminal-based selection flow instead of the temporary GUI workflow.

### Follow-Ups

- Keep future Codex-session changes dated and formatted using the entry template at the top of this file.

## 2026-05-18

### Files Changed

- `AGENTS.md`
- `docs/index.md`
- `docs/architecture.md`
- `docs/history.md`
- `docs/sops/experiment-readout.md`
- `docs/sops/data-processing.md`
- `docs/engineering/data-flow.md`
- `docs/engineering/data-import.md`
- `docs/engineering/df-transform.md`
- `docs/engineering/plotting.md`
- `docs/engineering/gen-template.md`
- `docs/engineering/plotting-conventions.md`
- `docs/engineering/change-log.md`
- `docs/experiments/index.md`
- `docs/experiments/*.md`
- `docs/references/template-folder-structure.md`
- `docs/references/yaml-schema.md`
- `data-run` skill docs and runner script

### Summary

- Added a docs-first repository structure with `docs/` as the durable knowledge base.
- Added `AGENTS.md` as a short repo map.
- Clarified that `docs/engineering/` is the home for scripts, pipeline rules, and implementation conventions.
- Clarified that `docs/history.md` is the log for general and documentation-related changes.
- Added first-pass engineering docs for data import, dataframe transform, plotting, and template generation.
- Clarified that the step YAML files in `functions/` are the source templates for the corresponding sections in `master_config.yaml`.
- Clarified in the `master-config` skill that each selected YAML block must correspond to the `.py` module used for that step.
- Migrated the experiment readout workflow, data-processing notes, and experiment summaries into Markdown docs.
- Added engineering references for data flow, plotting conventions, YAML schema notes, and change tracking.
- Updated the `data-run` helper so ambiguous date matches prompt for a source file and experiment folder instead of guessing.
- Updated documentation to describe the new prompt-and-confirm data-run flow.

### Follow-Ups

- Keep appending future documentation changes here at the end of each Codex session.
- Fixed recipe capture for luminescence plots with shaded overlays: only
  rectangular bar artists are collected as bars, preventing `axvspan` polygons
  from aborting a plotting rerun.
- Corrected the Run Hub editable-plot dropdown initial value to use Marimo's
  display key while returning the internal recipe ID for selection.
