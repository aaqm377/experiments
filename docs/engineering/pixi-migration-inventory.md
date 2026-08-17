# Pixi Migration Inventory

Status: Stage 4 Pixi cutover in progress; visible GUI acceptance pending.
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
| Core pipeline and reports | `numpy`, `pandas`, `scipy`, `seaborn`, `matplotlib`, `openpyxl`, `pyyaml`, `jsonschema`, `jinja2` |
| Main Hub | Core requirements plus `marimo` and `anywidget` |
| Legacy GUI | Python 3.11, `pandas`, `openpyxl`, `pyyaml`, `jsonschema`, and `pyside6` |
| Tests | Python standard-library `unittest`, `beautifulsoup4`, and Main Hub dependencies |

The existing `requirements-main-hub.txt` correctly pins only the three
Main-Hub-specific packages. It is not a complete environment specification.

## Proposed Pixi Environments

| Pixi environment | Python | Contents | Intended commands |
| --- | --- | --- | --- |
| `core` | 3.10 | Core scientific, plotting, reporting, and Qt5-compatible runner dependencies | processing and report generation |
| `hub` | 3.10 | `core` plus pinned Marimo and AnyWidget dependencies | Main Hub |
| `test` | 3.10 | `hub` plus test-only BeautifulSoup dependency | full test suite |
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

## Validation Evidence and Remaining Acceptance

Stages 2 and 3 added the manifest, lockfile, ignored `.pixi/`, and named tasks
while preserving both existing Conda environments. The following automated
checks passed on macOS arm64 using the locked Pixi environments:

1. Direct imports succeeded in the `core`, `hub`, and `gui` environments,
   including an offscreen Qt application startup.
2. The full test suite passed: 263 tests.
3. A copied `260416_mCherry_rep_test_r1` run completed import, transform,
   plotting, and reporting. Its regenerated `final_data.xlsx` retained the
   two prior sheets and their 6- and 16-row counts; the expected PDF and HTML
   report artifacts were produced in the copy.
4. `main_hub.py` exported successfully to a 595,439-byte HTML file through
   the locked `hub` environment.
5. `genplate -- --help` and its offscreen Qt startup succeeded in the locked
   `gui` environment.

The following one-time, user-visible acceptance check remains before shell
helpers and SOPs switch to Pixi:

1. Manually launch `pixi run -e gui genplate`, create a small template, and
   verify both generated workbooks and `master_config.yaml`.

Stage 4 makes Pixi the default repository workflow and retains explicit
`*-conda` helpers as a reversible fallback. The Conda environments remain
available until the visible check and successful real-world Pixi runs confirm
that no active workflow depends on them.

Stage 4.5 records every fallback invocation in the local
`~/.dunlop-pixi-fallback.log`. Before Stage 5, run `pixi-fallback-status`; no
entries since this audit began is the required evidence that the fallback was
not needed.
