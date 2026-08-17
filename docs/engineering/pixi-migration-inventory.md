# Pixi Migration Inventory

Status: Stages 1 and 2 complete; runtime validation pending.
Date: 2026-08-17

This document records the reproducibility baseline for replacing the two
mutable Conda environments used by this repository with repository-local Pixi
environments. It deliberately does not create a Pixi environment, alter
Conda, or change the runtime workflow.

## Migration Boundary

The repository manages one scientific-processing framework. Experiment folders
remain data and configuration artifacts, not separate Python projects. The
Pixi manifest and lockfile will live at the repository root and version the
framework runtime only.

The repository now contains committed `pixi.toml` and `pixi.lock` files, with
installed environments left under ignored `.pixi/`. Run-local output and
experiment data remain outside dependency management. See
`docs/engineering/pixi.md` for the staged user workflow and reusable
new-repository checklist.

## Current Conda Baseline

The existing environments were inspected on macOS arm64. These versions are a
behavioral baseline for the first Pixi resolution, not a requirement to copy
every package or build exactly.

| Current environment | Python | Direct runtime purpose | Relevant observed packages |
| --- | --- | --- | --- |
| `DunlopLab` | 3.10.14 | Processing, reporting, and Main Hub | `numpy 1.26.4`, `pandas 2.2.2`, `scipy 1.13.1`, `matplotlib 3.7.2`, `openpyxl 3.1.5`, `pyyaml 6.0.1`, `jsonschema 4.19.2`, `marimo 0.23.14`, `anywidget 0.11.0`, `pyqt 5.15.10`, `qtpy 2.4.1` |
| `DunlopLab_GUI` | 3.11.14 | Legacy desktop template designer | `pyside6 6.10.1`, plus `pandas`, `openpyxl`, and `pyyaml` used by `gen_template.py` |

`DunlopLab` supplies the `Qt5Agg` Matplotlib backend selected by
`master_main.py`; its Pixi replacement must retain a compatible Qt binding
until the runner no longer selects that backend. `gen_template.py` imports
PySide6 directly and must remain in a separate Python 3.11 GUI environment
during the initial migration.

The current environments contain editor, documentation, and transitive
packages (for example Spyder, Sphinx, and Conda runtime libraries). They are
not direct project requirements and must not be copied into the Pixi manifest.
In particular, Spyder is a user editor choice, not a runtime dependency.

## Direct Requirements Found in Source

| Area | Direct Python requirements |
| --- | --- |
| Core pipeline and reports | `numpy`, `pandas`, `scipy`, `matplotlib`, `openpyxl`, `pyyaml`, `jsonschema` |
| Main Hub | Core requirements plus `marimo` and `anywidget` |
| Legacy GUI | Python 3.11, `pandas`, `openpyxl`, `pyyaml`, and `pyside6` |
| Tests | Python standard-library `unittest`; the complete suite also imports Main Hub dependencies |

The existing `requirements-main-hub.txt` correctly pins only the three
Main-Hub-specific packages. It is not a complete environment specification.

## Proposed Pixi Environments

| Pixi environment | Python | Contents | Intended commands |
| --- | --- | --- | --- |
| `core` | 3.10 | Core scientific, plotting, reporting, and Qt5-compatible runner dependencies | processing and report generation |
| `hub` | 3.10 | `core` plus pinned Marimo and AnyWidget dependencies | Main Hub and full test suite |
| `gui` | 3.11 | Template-workbook dependencies plus PySide6 | legacy `gen_template.py` designer |

The first manifest should use Pixi features to share core dependencies rather
than duplicating them. Package channel selection is a Stage 2 decision: the
current environments use Conda defaults, while Pixi normally uses
conda-forge. Any change in package source or version is a validation target,
not an automatic compatibility assumption. Keep each direct package in one
ecosystem where possible; use PyPI only where the selected Conda channel does
not provide a suitable package.

## User Command Mapping

Current shell helpers depend on globally named Conda environments. The Pixi
replacement should be repository tasks or thin shell helpers that do not
activate Conda:

| Current helper | Current environment | Target task/environment |
| --- | --- | --- |
| `data-run` | `DunlopLab` | `core` pipeline task |
| `experiment-hub` | `DunlopLab` | `core` reporting task |
| `main-hub` | `DunlopLab` | `hub` Main Hub task |
| `genplate` | `DunlopLab_GUI` | `gui` template-designer task |

The desired daily experience is `pixi run <task>` from the repository root;
an interactive `pixi shell` should be exceptional rather than required.

## Stage 2 Inputs and Acceptance Criteria

Stage 2 added the manifest, lockfile, ignored `.pixi/`, and named tasks while
preserving both existing Conda environments. The manifest resolves on macOS
arm64 and its task commands have been dry-run checked. The following runtime
checks remain before shell helpers and SOPs switch to Pixi:

1. Import every direct dependency in its designated environment.
2. Run the existing `unittest` suite in the `hub` environment.
3. Process a copied representative experiment run and compare tables, key
   values within numerical tolerance, and expected report/plot artifacts.
4. Start the Main Hub headlessly and generate its expected HTML output.
5. Manually launch `gen_template.py`, create a small template, and verify both
   generated workbooks and `master_config.yaml`.

Only after these checks pass should shell helpers and SOPs switch to Pixi. The
Conda environments are retained until successful real-world Pixi runs confirm
that no active workflow depends on them.
