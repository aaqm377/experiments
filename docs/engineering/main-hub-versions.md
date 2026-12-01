# Main Hub app version log

Last reconciled on **2026-11-30** against GitHub, the installed macOS bundle,
saved local bundles, and the [project history](../history.md).

## Current version

| Evidence | Version or revision |
| --- | --- |
| Installed Main Hub | **0.1.0, build 2**. Executable timestamp **2026-12-01 09:56:01 EST**. |
| Installed bundle identifier | `org.dunloplab.mainhub` |
| Installed bundle signature hash | `1afe6e7ccd2b475f2707955c368d50714ab53e92` |
| Published native app source at the audit | [`main-hub` at `8781d09`](https://github.com/aaqm377/experiments/commit/8781d0978cc48313a09dc5f531b9c3d16d49b700). Its app metadata reports **0.1.0, build 1**. |
| Published shared services at the audit | [`main` at `4384d86`](https://github.com/aaqm377/experiments/commit/4384d869e9366dd041ad8d72747148aa9994edd3). |
| GitHub version tags | None listed on 2026-11-30. |

The native checkout had modified and untracked app files when build 2 was
installed. Several installations report the same version and build number.
Use the executable timestamp to distinguish those installations. Use the
GitHub commit links to identify the published source.

## Recent updates

| Date | Update | GitHub status | Local installation evidence |
| --- | --- | --- | --- |
| 2026-12-01 | Conditions cells use six points of horizontal padding to align the values with their headers. | Local native edits | Build 2 at **09:56:01 EST**. Checked alignment and first-click editing from inside the padding in Main Hub Check. |
| 2026-12-01 | Conditions cells start editing on one click. Tab moves through cells and block paste works from an active cell. | Local native edits | Build 2 at **09:52:52 EST**. Verified in the existing Main Hub Check test app using a new setup draft. |
| 2026-11-30 | Run Hub has a Record Completion queue with targeted Markdown editing and a separate list for runs without curated figures. | Shared scanner and record writer on `main`. Native UI installed locally. | Build 2 at **14:58:35 EST**. Checked both queues, focused editing, and the Markdown diff in the installed app. |
| 2026-11-30 | GenBank selections have draggable endpoints and copy actions for DNA and its reverse complement. Primer overhangs align to adjacent bases with orange match and mismatch styling. Annotations support a 3′ arrowhead or no direction. | Local native edits | Build 2 at **14:45:50 EST**. Viewer interactions checked with synthetic linear and circular records in an isolated preview. |
| 2026-11-30 | Phusion highlights the water, buffer, dNTPs, and DMSO batch cells. Taq highlights batch cells for every reagent except template DNA. | Local native edits | Build 2 at **14:28:42 EST**. Both sets of highlights were verified in the installed app. |
| 2026-11-30 | Phusion and Taq use the same large reagent table, with two-decimal per-sample and batch volumes. | Local native edits | Build 2 at **13:46:04 EST**. Both tables and totals were verified in the installed app. |
| 2026-11-30 | Gibson and Golden Gate show larger reagent volume readouts with per-reaction and batch amounts above the fragment table. | Local native edits | Build 2 at **11:56:42 EST**. Both layouts were checked at normal zoom in the preview app. |
| 2026-11-30 | PCR extension times round up to whole seconds. Assembly volumes display two decimal places, and the Golden Gate preset fills missing fragment measurements from the Library. | Local native edits | Build 2 at **11:48:27 EST**. Installed Golden Gate view verified. |
| 2026-11-30 | Eight Library Hub reaction tools added, including workbook notes, editable assembly ratios, insert rows, fragment lookup, and PCR metadata updates. | Local native edits | Build 2 at **11:35:54 EST**. Installed tools verified. |
| 2026-11-30 | Plot version dropdowns show the saved title alongside the version number. | Published on [`main-hub` `8781d09`](https://github.com/aaqm377/experiments/commit/8781d0978cc48313a09dc5f531b9c3d16d49b700) and [`main` `4384d86`](https://github.com/aaqm377/experiments/commit/4384d869e9366dd041ad8d72747148aa9994edd3) | Verified in a native test build. The November 30 installed bundles were built after that change. |
| 2026-11-30 | Analysis plot captions use an `A` prefix. | Shared code published on [`main` `e3340c6`](https://github.com/aaqm377/experiments/commit/e3340c6ef0510d349c7c472871481baa5542b3b0). Native gallery changes are local. | Native caption handling is present in the current installed bundle. |
| 2026-11-30 | Matching typography and legend defaults for new line and bar plots. | Published on [`main` `6ee01fb`](https://github.com/aaqm377/experiments/commit/6ee01fba4d64a275661dffd6f247649ffb5e1466) | Shared plotting templates used when assembling new configurations. |
| By 2026-11-24 | Native plot gallery, GenBank viewer, Google Sheets sync, and primer Tₘ Calculator present in a saved local bundle. | Local native edits | Build 2 at **14:50:52 EST**. The saved bundle establishes their presence by this date. |
| 2026-11-23 | Fold-change bar labels use one decimal place at most. Plot legends support editable titles and deduplicated entries. Manual axis limits refresh the ticks. | Published on [`main` `2574d2d`](https://github.com/aaqm377/experiments/commit/2574d2d2ac76ccc8300103c8528d559b591d84db), [`d8e46e5`](https://github.com/aaqm377/experiments/commit/d8e46e5edb51f7460f3fe34d2e14829db7192658), and [`350a6a7`](https://github.com/aaqm377/experiments/commit/350a6a7722fd0dbb59fb3c4284e7bf096ad5c736) | Shared plot services. |
| 2026-11-22 | Plot editor reconstructs missing legends from recorded condition artists. | Published on [`main` `ca04a87`](https://github.com/aaqm377/experiments/commit/ca04a87dae880df5510fc6de2dfab7f55c69037c) | Shared plot services. |

## Published native app history

All rows below are dated **2026-11-20** and in commit order. See the
[November 20 project history](../history.md#2026-11-20) for the implementation
and verification notes.

| Update | GitHub commit |
| --- | --- |
| Apple Silicon app prototype with a native plot editor, SVG preview, and iteration saves. | [`247936c`](https://github.com/aaqm377/experiments/commit/247936cf15e579e0eca96cd90e0acda08a35b08f) |
| Advanced plot editing with condition presets, appearance controls, undo, redo, and override transfer. | [`cb66810`](https://github.com/aaqm377/experiments/commit/cb668108e0fadc0d6d493935590e12ce49b7a9fb) |
| Study and Plasmid Hub browsers. | [`adf8ab8`](https://github.com/aaqm377/experiments/commit/adf8ab8b2e59e1a25e730ffc297a148dea983d0d) |
| Native new and cloned run setup. | [`bf0dd46`](https://github.com/aaqm377/experiments/commit/bf0dd46e48881af4f0f12730e8f4343f32d30da6) |
| Pipeline job planning, queueing, cancellation, and attempt history. | [`327ba47`](https://github.com/aaqm377/experiments/commit/327ba47729a234ef354381ddd9758321b3f8aaab) |
| Run Hub results browsing and portable report generation. | [`0004a2a`](https://github.com/aaqm377/experiments/commit/0004a2ab01a26444762dc1a045cf26a39ad83ff2) |
| macOS workspace layout with sidebar, toolbar, and collapsible plot inspector. | [`b53266b`](https://github.com/aaqm377/experiments/commit/b53266baedfd9656d037d965de93d5fc58b9c7c5) |
| Integrated Experiment Hub layout, setup tools, and lifecycle navigation. | [`c0405a6`](https://github.com/aaqm377/experiments/commit/c0405a6edd5ed8c4941c41c7e25dff9d81acd041) |
| Home screen and persistent hub navigation. | [`853fd9a`](https://github.com/aaqm377/experiments/commit/853fd9a96b07c6650f3e8df2da1467cfa3f3546a) |
| Native Experiment Record editing and figure curation. | [`7d68800`](https://github.com/aaqm377/experiments/commit/7d688001c40bfdfeaac4c9fea97d95a278fd0400) |
| Live Markdown and plot previews and zoomable plasmid previews. | [`a102a53`](https://github.com/aaqm377/experiments/commit/a102a5328e64bda4bfd771583198615835e578de) |
| Standalone `main-hub` checkout for the app and bridge. | [`main-hub` `5872610`](https://github.com/aaqm377/experiments/commit/58726100aeb6405264be4109206e9ba850744e6d), [`main` `8fe153f`](https://github.com/aaqm377/experiments/commit/8fe153f92c1212210006905f96487faa6e9fb39a) |
| Library Hub freezer records, import review, linked lineage, and clickable roadmaps. | [`main-hub` `90059d3`](https://github.com/aaqm377/experiments/commit/90059d36b60b710bf0e3ad831c6d05c51ada9b81), [`d4b56d2`](https://github.com/aaqm377/experiments/commit/d4b56d204e21aaef16780361f65659d701e3bb8b), [`main` `49b2c41`](https://github.com/aaqm377/experiments/commit/49b2c41e7d7888252b79c43355fcc8138386cb68) |

## Record future updates

1. Add the date and user-visible change to **Recent updates**. Record native
   source on `main-hub` and shared services on `main`, with a commit link
   for each published part. Mark working-tree changes as local.
2. When installing a bundle, record the version, build, and executable
   timestamp from the installed copy. Note whether verification used the
   installed app or a preview.
3. After pushing an update, replace its local status with the GitHub commit
   link once the commit is reachable from the remote branch.
