# Change Log

This file records notable implementation decisions and why they were made.

## Use It For

- Data import changes.
- Transform pipeline changes.
- Plotting behavior changes.
- Any rule that should be visible to future runs.

## Publication Workflow

- Treat each completed logical code or documentation change as a separate
  publication unit.
- Update `docs/history.md` for notable implementation, workflow, and
  documentation changes.
- After validating the change, make a focused commit and push it to GitHub
  before beginning the next change.
- Do not defer completed commits or pushes until the end of a Codex session.
- Keep local Obsidian application and workspace metadata under `.obsidian/`
  out of version control.

## Current Contents

The older notes in `data_import Changes.docx` describe the direction of the import and plotting refactor.

## Import Refactor

- Make `master_main.py`, a YAML config file, and modular code paths the central structure.
- Split the pipeline into input, plate reader handling, transform, and plot responsibilities.
- Keep readout-specific code in dedicated modules rather than one monolithic import script.

## Planned Modules

- Input
- Plate Reader
- Transform
- Plot
- Bar Graph
- Timeline Graph
- MIC
- Flow
- Microscopy

## Planned Behavior

- Use YAML to choose between snapshot and timeseries inputs.
- Use YAML to choose between bar graphs and line graphs.
- Add conditionals so each graph only runs when enabled.
- Add dedicated graph modules such as `MIC_graph.py` and `CFU_graph.py`.
- Generate gradients based on the number of conditions.
- Let the data-run helper resolve ambiguous date matches by prompting for the source file and experiment folder rather than guessing.
- Let `master_main.py` accept an explicit `--folder` override for non-interactive runs.
- When no folder override is supplied in a terminal session, show the 10 newest dated experiment folders and prompt for a `0-9` choice.
- Keep control-only legend handles scoped to the subset actually plotted so unrelated conditions do not leak into the figure legend.
- Keep the GitHub repository framework-only by excluding generated experiment contents while allowing small note files to mark where local data lives.

## Mix Workflow

- Support a mixed import path for experiments that use a snapshot workbook for
  OD600 and a separate timeseries workbook for luminescence.
- Keep the snapshot and timeseries sources separate through import and
  transform.
- Allow the mix workflow to defer any cross-source normalization or merging
  until plotting time, where the relevant plot can decide how to combine the
  two data streams.
- Route the timeseries output through `functions/plotting/lum_graph.py` for
  the first mixed luminescence plots, including time-zero normalization and
  first/last timepoint bar graphs.
- Let the main runner skip folder selection entirely when a folder is supplied on the command line.

## Data Shape Notes

- Track every read wavelength in a single structure.
- Keep table data together rather than splitting every wavelength into separate variables.
- Relate readout names to wavelengths so tables can be populated independently.
- Make inducer concentration handling easier to write and read.

## Plotting Notes

- Let YAML choose the order of conditions when plotting.
- Support controls such as neutrals or gray.
- Include all available negative and positive controls in every
  `lum_graph.py` experimental-condition line plot, for both grouped means and
  individual replicate traces.
- Export both the combined luminescence PDF and one SVG per indexed graph by
  default so `experiment_hub.html` renders independent plot cards instead of
  embedding the full multipage PDF in every card.
- Include data points on graphs.
- Overlay scatter points on top of summary plots.
- Offset replicate points slightly around the x-axis when needed.
- Use the `document` skill as a quick-save pass to record current-session doc and history updates before context is compacted.

## Follow-Up

This file should eventually be split into:

- `docs/engineering/data-flow.md` for pipeline mechanics.
- `docs/engineering/plotting-conventions.md` for figure rules.
- `docs/references/yaml-schema.md` for config fields.
