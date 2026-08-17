# Pixi Workflow

Status: Stage 4 cutover in progress. Pixi is the default repository runtime;
explicit Conda fallback helpers remain available until the visible GUI
acceptance check in `pixi-migration-inventory.md` passes.

## Repository Contract

`pixi.toml` defines this repository's direct dependencies, named environments,
and task entry points. `pixi.lock` records the exact macOS Apple Silicon
resolution and must be committed whenever the manifest changes. `.pixi/`
contains installed environments and is intentionally ignored.

This initial manifest supports only `osx-arm64`, the platform that has been
resolved and will be validated. Additional platforms must be added and
validated deliberately before they are claimed as supported.

## Environments and Tasks

| Environment | Purpose | Tasks |
| --- | --- | --- |
| `core` | Python 3.10 scientific pipeline, reports, and Qt5-compatible Matplotlib runner | `pipeline`, `report`, `records` |
| `hub` | `core` plus the pinned Marimo/AnyWidget UI runtime | `main-hub` |
| `test` | `hub` plus test-only BeautifulSoup dependency | `test` |
| `gui` | Python 3.11 legacy PySide6 template designer | `genplate` |

During validation, run the tasks explicitly in their intended environment:

```shell
pixi run -e core pipeline -- --folder <run_id>
pixi run -e core report -- --folder <run_id>
pixi run -e hub main-hub
pixi run -e test test
pixi run -e gui genplate
```

`pixi run` creates or updates the selected local environment as needed. Use
`--locked` for a reproducible run that must refuse an out-of-date lockfile.
The Stage 4 shell helpers use these exact locked tasks. Their explicit
`*-conda` counterparts retain the prior route temporarily; do not use Conda
for new routine work.

| Default helper | Locked Pixi command | Temporary fallback |
| --- | --- | --- |
| `data-run` | `pixi run -e core --locked pipeline` | `data-run-conda` |
| `experiment-hub` | `pixi run -e core --locked report` | `experiment-hub-conda` |
| `main-hub` | `pixi run -e hub --locked main-hub` | `main-hub-conda` |
| `genplate` | `pixi run -e gui --locked genplate` | `genplate-conda` |

## Conda Fallback Audit

Every `*-conda` helper appends only its timestamp and helper name to the local,
user-owned `~/.dunlop-pixi-fallback.log`; command arguments and experiment data
are not recorded. Run the following after normal Pixi use or immediately
before the Stage 5 retirement decision:

```shell
pixi-fallback-status
```

An empty result means no fallback has been used since Stage 4.5 auditing began.
Any recorded entry is evidence to investigate the Pixi failure before removing
the Conda helpers. Set `DUNLOP_PIXI_FALLBACK_LOG` only when an isolated audit
log is needed for testing.

## Updating Dependencies

1. Change only direct requirements in `pixi.toml` (or use `pixi add`).
2. Regenerate and inspect the lockfile with `pixi lock`.
3. Run the appropriate locked task, beginning with `pixi run -e test --locked test`.
4. Re-run the representative-run and GUI checks when a relevant dependency
   changes.
5. Commit the manifest and lockfile together in a focused change.

Prefer conda-forge for the numerical and Qt5 runtime. The Main Hub and
PySide6 are currently declared as PyPI dependencies because their existing
runtime versions are already pinned from PyPI. Avoid declaring a direct
package in both ecosystems unless a documented compatibility need requires it.

## Applying This to a New Repository

The Pixi workflow is reusable, but this manifest and lockfile are not. A new
repository must repeat the project-specific parts:

1. Inventory its direct imports, command-line tools, required Python version,
   native libraries, and operating systems.
2. Decide whether it needs one environment or distinct runtime, UI, test, and
   GUI environments.
3. Create that repository's `pixi.toml`, tasks, and supported-platform list.
4. Generate and commit its own `pixi.lock`.
5. Validate its own representative workload before replacing its existing
   environment manager.

The reusable template is the discipline: declare direct requirements, keep the
lockfile under version control, ignore installed environments, expose stable
tasks, and test before switching users. Dependency versions, package sources,
tasks, Python versions, and acceptance criteria are necessarily repository
specific.
