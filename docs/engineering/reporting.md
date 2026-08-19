# Experiment Hub Reporting

The reporting stage builds a run-local, offline HTML index from files already persisted in an experiment folder.

## Outputs

After a successful `master_main.py` run, reporting writes:

- `results/experiment_hub.html`: the browser-readable run hub.
- `results/run_manifest.json`: a machine-readable summary of pipeline stages, artifact counts, warnings, timings, and in-memory dataframe shapes when available.

The hub includes:

- A collapsed-by-default plate-layout section reconstructed from `plate_setup.xlsx`, including generated worksheet names, well coordinates, multiline well annotations, and selection-color fills.
- Collapsible indexed plot galleries with one-, two-, or three-column display density, combined plot-set/condition-scope/plot-type/data-display/Y-axis-scale/temporal-normalization/text filters, existing SVG previews, and cached single-page image previews when an SVG has not been exported.
- Collapsible, searchable, sortable, paginated views of raw, finalized, and analysis workbook sheets.
- Mouse-drag panning on wide tables, so horizontal navigation works from any visible row.
- Collapsible hierarchical tables for `master_config.yaml` and `run_manifest.json` that split each dot-notation path across Category, Group, Component, Setting, and deeper detail columns, retain the complete path beside its value, and provide independent filters for every column.
- Links to the original workbooks, PDFs, configuration, and other run artifacts.

All table values, styling, and table interaction code are embedded in the HTML. Plot and file links remain relative, so keep the entire experiment folder together when moving or archiving the hub.

## Pipeline Configuration

New templates include this optional block:

```yaml
reporting:
    enabled:             true
    output_file:         experiment_hub.html
    rows_per_page:       50
    include_raw_data:    true
    include_final_data:  true
    include_analysis:    true
```

Reporting defaults to enabled even for older run configurations that do not contain the block. Set `enabled: false` to skip automatic generation. `output_file` must be a filename inside `results/`.

## Standalone Regeneration

Use the shell helper to rebuild a hub without rerunning import, transform, analysis, or plotting:

```shell
experiment-hub 260721
```

The argument can be an absolute run-folder path, an exact folder name, or a unique folder prefix. Ambiguous prefixes are rejected with the matching folder names.

The equivalent repository command is:

```shell
pixi run -e core --locked report -- 260721
```

Optional CLI flags are `--output-file` and `--rows-per-page`.

## Artifact Discovery

The generator reads artifacts rather than depending on pipeline-only variables:

- Plate setup: the run-level `plate_setup.xlsx`, read as a coordinate grid while preserving solid well fills.
- Raw workbooks: `raw_data/*.xlsx`, read without assuming a header row.
- Finalized data: `results/final_data.xlsx`, with `final_data_legacy.xlsx` as a compatibility fallback.
- Analysis data: `results/analysis.xlsx`, workbooks under `results/analysis/`, and legacy root-level analysis or fit-result workbooks when no canonical copy exists.
- Plots: all SVG and PDF files below `results/`, plus each `plot_index.json` emitted beside an on-demand SVG collection.

Hidden files, Excel lock files such as `~$*.xlsx`, the generated hub, and the run manifest are excluded from discovery. Regeneration is repeatable and replaces both report files atomically.

## Plot Classification

Plot filters are generated from the artifacts available in each run:

- **Plot set** comes from the SVG output folder or plot index, such as `Lum Graphs`, `Bar Plot`, or `Analysis · Curve Fit Plots`.
- **Condition scope** uses `condition_reporter` and `control` metadata from finalized workbook sheets to separate all-condition, experimental-condition, control, and fallback condition plots.
- **Plot type** is inferred from the plot filename, with categories for intensity, normalized intensity, wavelength, normalized wavelength, wavelength/OD ratios, normalized wavelength/OD ratios, fold change, curve fitting, and uncategorized plots.
- **Data display** separates grouped mean plots from filenames tagged `Per Replicate`; curve-fit diagnostics use the `Other` fallback.
- **Y-axis scale** recognizes the stable `Linear Y` and `Log Y` tags emitted by `lum_graph.py`; older plots without either tag remain available as `Unspecified`.
- **Temporal normalization** recognizes `Initial Normalized` and `Peak Normalized` tags. Raw plots and plots without temporal normalization use `None`.

The dropdowns combine with one another and with the text search. Leaving a dropdown on its `All …` option means that dimension does not restrict the results.

The display-density dropdown changes only the number of plots per row. Plot images retain their natural aspect ratio at every density, and narrow screens always fall back to one plot per row.

An indexed plot without an SVG is rendered from its recorded PDF page into a low-resolution JPEG under the plot index's hidden `.plot_previews/` cache. Both the card and **Open full size** use that single-page image; the plot-group PDF link remains available for opening the complete source document. **Download SVG** remains the only action that creates an analysis-quality SVG. Reporting reuses previews while the source PDF is unchanged, so the first generation performs the page extraction and later regenerations read the cache. Preview extraction uses the local Ghostscript `gs` command; if it is unavailable or a PDF cannot be rendered, the card shows an explicit unavailable message rather than an empty PDF viewer.

## Design Boundary

`master_main.py` passes only a small runtime manifest into reporting. The visible tables and plots are always rediscovered from disk. This keeps standalone regeneration equivalent to automatic generation and makes historical runs usable without recreating their internal Python objects.

Run Hub does not embed this HTML. It reads the same persisted workbooks, plate
setup, configuration, manifest, canonical plot index, and visible files into
native Marimo components. Its plot gallery reuses the hidden JPEG preview cache
when available, or explicitly rebuilds only the requested disposable thumbnails
with the same Ghostscript source-PDF rules. The native gallery also implements
the report's text, plot-set, condition-scope, plot-type, data-display, Y-scale,
and temporal-normalization filters against the same persisted plot metadata.
The HTML remains an optional portable/export artifact for browser sharing and
archiving; regenerating it never changes the native Run Hub's data model.
