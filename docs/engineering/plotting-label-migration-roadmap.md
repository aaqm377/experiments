# Plotting-label migration roadmap

## Goal

Make x-axis label composition a Step 4 plotting concern. `unique_label`
remains the transform-owned experimental identity; selecting the visible
condition/reporter/parameter parts becomes a plot-local visual choice in Run
Hub > Edit a Plot.

## Code migration

1. Add a pure label formatter under `functions/plotting/` that accepts the
   canonical condition, reporter, and `parameter_*` metadata and a field
   selection. Its output is newline-separated text suitable for x ticks.
2. Keep `unique_label` and metadata canonicalization in
   `functions/df_transform/data_transform.py`, but remove `plotting_label`
   from transform grouping keys. Retain a legacy exported `plotting_label`
   column temporarily so historical workbooks remain readable.
3. Add `plotting.params.bar_plot.x_label_fields` to plotting configuration.
   Bar-producing modules (`bar_graph.py`, `lum_graph.py`, `line_graph.py`,
   `CFU_graph.py`, and legacy bar compatibility) build displayed labels from
   metadata at plot time, with the legacy transform setting as a fallback.
4. Capture per-condition label metadata in `plot_recipes.py`. Extend the
   plot-recipe adapter and Plot Editor with a checklist that stores an
   `x_label_fields` visual override and rebuilds only the x ticks/labels.
5. Remove `plotting_label` from curve-fit grouping/default metadata where it
   is redundant, update config-builder validation and transform templates, and
   update behavior tests and docs.

The migration must preserve every run's existing visible labels by copying its
current `df_transform.params.plotting_label` mapping into its new Step 4
`bar_plot.x_label_fields` mapping before the old setting is removed.

## Completed first migration pass (2026-09-15)

- Added the same `bar_plot.x_label_fields` compatibility mapping to all 36
  dated run-local configurations before `260515` (from `250701` through
  `260416`). Those historical runs were configuration-validated only and were
  deliberately not rerun.
- Added `plotting.params.bar_plot.x_label_fields` to all 18 dated run-local
  configurations from `260515` onward. It mirrors each run's legacy
  `df_transform.params.plotting_label` choice, so its canonical plot baseline
  remains visually stable.
- Preserved `df_transform.params.plotting_label` as the compatibility fallback.
  Removing it from the transform contract remains a later, separately tested
  cleanup rather than part of this regeneration.
- Pinned the seven mixed snap/time runs to their verified OD snapshot and
  luminescence timeseries workbooks. The three-folder candidates in the
  `260617` and `260703` raw-data directories were intentionally not selected;
  the explicit `_od600.xlsx` and `_lum.xlsx` files completed successfully.
- Reran all 18 listed `260515`-and-later runs through every enabled pipeline stage. Each completed
  with regenerated `final_data.xlsx`, plot output/baseline, and
  `experiment_hub.html`.

## Run-configuration migration and rerun order

All listed runs have `template.xlsx` and at least one raw workbook. Each
`master_config.yaml` needs its current transform label mapping moved to
`plotting.params.bar_plot.x_label_fields`; the canonical rerun is then Import
→ Transform → Analysis (when enabled) → Plotting → Reporting.

| Run | Import shape | Raw-input readiness | Required run-local change |
|---|---|---|---|
| `260515_nluc_test_r1` | two-source snapshot | OD600 plus three Lum files | Pin OD600 + the baseline Lum export before rerun; retain the other Lum exports in their dedicated sibling runs. |
| `260515_nluc_test_r1_lum_0h_135gain` | two-source snapshot | OD600 + Lum | Pin `od600` and `lum`. |
| `260515_nluc_test_r1_lum_1h_135gain` | two-source snapshot | OD600 + Lum | Pin `od600` and `lum_1h`. |
| `260515_nluc_test_r1_lum_1h_200gain` | two-source snapshot | OD600 + Lum | Pin `od600` and `lum_1h_200gain`. |
| `260515_nluc_test_r1_od600_0h` | one-source snapshot | OD600 | Move label setting only. |
| `260528_nluc_test_r2` | mixed snap/time | two workbooks | Move label setting only. |
| `260602_nluc_test_r3` | mixed snap/time | two workbooks | Verify which generic workbook is OD versus Lum before unattended rerun. |
| `260609_nbit_test_r1` | mixed snap/time | Lum + OD600 | Move label setting only. |
| `260610_nbit_test_r2` | mixed snap/time | Lum + OD600 | Move label setting only. |
| `260617_nbit_test_r3` | mixed snap/time | generic + Lum + OD600 | Verify whether the generic workbook belongs to this mixed pair before rerun. |
| `260630_nbit_test_r4` | mixed snap/time | Lum + OD600 | Move label setting only. |
| `260703_nbit_test_r5` | mixed snap/time | generic + Lum + OD600 | Verify whether the generic workbook belongs to this mixed pair before rerun. |
| `260715_mag_test_r1_opaque` | two-source snapshot | OD600 + opaque Lum | Source roles already pinned; move label setting only. |
| `260715_mag_test_r1_optoplate` | two-source snapshot | OD600 + optoplate Lum | Source roles already pinned; move label setting only. |
| `260721_mag_test_r2` | one-source time series | one workbook | Move label setting only. |
| `260804_mag_test_r3` | one-source time series | one workbook | Move label setting only. |
| `260811_mag_test_r4` | one-source time series | one workbook | Move label setting only. |
| `260911_redmap_test_r1` | one-source snapshot | one workbook | Move label setting only. |

## Validation gates

1. Unit tests prove label formatting, legacy fallback, recipe capture, editor
   overrides, and no transform grouping dependence on visual labels.
2. Export Main Hub headlessly to validate the Marimo reactive graph.
3. Rerun the four 260515 two-source snapshots first and inspect their source
   provenance and transformed columns.
4. Rerun the remaining runs in date order. Stop on a source/import ambiguity;
   record it rather than guessing a scientific pairing.
5. For every completed run, confirm `results/final_data.xlsx`, graph PDF/SVG
   index, and `results/experiment_hub.html` were regenerated.
