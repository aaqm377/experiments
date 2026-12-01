# Dunlop Lab Experiments

Tools and documentation for creating, processing, reviewing, and recording
plate-reader experiment runs. The repository contains the reusable pipeline and
workflow documentation; generated run data and results remain local under
`experiment_data/` and are intentionally excluded from version control.

## What it does

- Creates a self-contained experiment-run folder with workbook templates,
  plate setup, configuration, and a research record.
- Imports raw plate-reader data, transforms it, optionally performs reusable
  analyses, generates plots, and produces a portable results hub.
- Provides the local **Main Hub** for experiment setup, queued processing,
  result review, plot iteration, interactive curve fitting, and experiment
  family/study browsing.
- Maintains run-local scientific records and source-linked family summaries.

## Repository layout

| Path | Purpose |
| --- | --- |
| `master_main.py` | Configurable processing pipeline for an experiment run. |
| `main_hub.py` | Local Marimo workspace for setup, processing, results, and studies. |
| `../main-hub/` | Native macOS app source and build from [Main-Hub-app](https://github.com/aaqm377/Main-Hub-app). |
| `gen_template.py` | Desktop designer for creating an experiment-run scaffold. |
| `functions/` | Import, transform, analysis, plotting, reporting, hub, and record services. |
| `experiment_data/` | Local run folders, raw data, and generated outputs (ignored by Git). |
| `docs/` | Architecture, operating procedures, engineering contracts, and experiment summaries. |
| `tests/` | Automated regression tests. |

## Quick start

Install the locked Pixi environments from the repository root:

```sh
pixi install --locked
```

Create a new run with the desktop template designer:

```sh
pixi run -e gui --locked genplate
```

Or open the integrated Main Hub:

```sh
pixi run -e hub --locked main-hub
```

To process a known run, place its source workbook(s) in
`experiment_data/<run_id>/raw_data/`, review its `master_config.yaml`, then
run:

```sh
pixi run -e core --locked pipeline -- --folder <run_id>
```

Run the test suite with:

```sh
pixi run -e test --locked test
```

## Processing flow

1. Create or clone a run folder.
2. Add raw data and confirm the run's `template.xlsx`, `plate_setup.xlsx`, and
   `master_config.yaml`.
3. Run the pipeline stages: data import, dataframe transformation, optional
   data analysis, plotting, and reporting.
4. Review persisted artifacts in the Main Hub or the run's
   `results/experiment_hub.html` report.

Each run is designed to be reproducible from its own folder. Selective stage
execution reuses validated import and transform caches where appropriate.

## Documentation

- [Documentation index](docs/index.md)
- [Architecture](docs/architecture.md)
- [Data-processing SOP](docs/sops/data-processing.md)
- [Main Hub guide](docs/engineering/main-hub.md)
- [Experiment-record conventions](docs/engineering/experiment-records.md)
- [Project history](docs/history.md)

## Data and version control

Do not commit raw experimental data or generated run outputs by default.
`experiment_data/` is ignored except for its local-data note. Commit reusable
code, configuration templates, tests, and durable documentation instead.
