# Run-Local Experiment Records

Run-local experiment records connect scientific reasoning and conclusions to the
raw inputs, plate definition, processing configuration, and curated evidence for
one experiment. The contract is versioned so local tools, Codex, and a future
experiment hub can extract the same fields without guessing from prose.

## Bundle Shape

Each run folder will use its run ID as the Markdown filename:

```text
experiment_data/<run_id>/
├── <run_id>.md
├── plate_setup.xlsx
├── plate_layout.csv
├── evidence/
│   ├── manifest.yaml
│   ├── legacy-map.yaml
│   └── F01.svg
└── results/
    └── svg/
```

`plate_setup.xlsx` remains the editable plate source. `plate_layout.csv` and the
plate table inside the note are generated views. Plot result folders contain
multipage PDFs and indexes, plus only SVGs explicitly exported in Main Hub or by
an enabled bulk-export setting. `evidence/` contains immutable SVG snapshots
selected to support recorded conclusions.

## Direct Run Hub Evidence Curation

The Run Hub can curate a plot without a legacy mapping-review step. In
**Experiment record**, choose either a plot card's already-downloaded SVG
under `results/svg/` or an explicitly saved `v1+` plot iteration under
`results/plot_iterations/`, then supply the figure caption.

For an ordinary downloaded SVG, the hub validates its run-local location,
copies it to the next immutable `evidence/FNN.svg` filename, records the
source run/path/hash and plot ID in `evidence/manifest.yaml`, and refreshes
the generated Curated evidence gallery. For a saved iteration, it additionally
requires that the immutable SVG and its JSON sidecar still match their hashes.
The manifest then records the output stem, plot key, baseline ID, `vN`, source
data fingerprint, configuration and plot-index fingerprints, exact override
mapping, and sidecar path/hash. The generated gallery displays the iteration
identity, source-data fingerprint, and saved visual overrides below the
embedded `FNN.svg` snapshot.

When a `CNN` conclusion is edited, its Evidence checklist selects registered
`FNN` figures. The Markdown Evidence field stores those stable IDs (while
retaining any non-figure context such as observations), and the corresponding
manifest `supports` lists are synchronized. A conclusion cannot cite an `FNN`
that is not present in the curated manifest. This keeps the extraction chain
explicit: source SVG or saved iteration → immutable FNN snapshot → CNN
conclusion. Later changes to an active plot iteration never alter a curated
snapshot or its recorded provenance.

Stage 1 defines and validates this contract. Stage 2 copies the current
Obsidian notes into their canonical run folders and creates empty evidence
manifests. It does not generate companion-run mirrors or plate CSV files,
select SVG evidence, remove PNG files, or modify the Obsidian sources.

## Note Frontmatter

The formal Draft 2020-12 schema is
`functions/experiment_records/schemas/experiment-note.schema.json`.

Required identity and relationship fields are:

```yaml
schema_version: 1
type: experiment
experiment_id: 260715-mag-test-r1
title: Mag System Readout Testing — Replicate 1
project: AQM
family_id: mag-test
experiment_date: 2026-07-15
replicate: 1
note_role: canonical
local_run: 260715_mag_test_r1_opaque
canonical_run: 260715_mag_test_r1_opaque
run_ids:
  - 260715_mag_test_r1_opaque
  - 260715_mag_test_r1_optoplate
plate_setup:
  source: plate_setup.xlsx
  source_sha256: <64 lowercase hexadecimal characters>
  normalized: plate_layout.csv
  normalized_sha256: <64 lowercase hexadecimal characters>
evidence_manifest: evidence/manifest.yaml
legacy_evidence_map: evidence/legacy-map.yaml
review_status: needs-review
tags:
  - experiment
  - aqm
```

`experiment_id` identifies the scientific record and is shared by every related
run. `local_run` identifies the folder containing this copy. `canonical_run`
selects the editable source note. A generated mirror additionally declares
`note_role: mirror` and a relative `canonical_note` path. Extraction must
deduplicate mirrors by `experiment_id`.

`legacy_evidence_map` points to the Stage 5 candidate audit owned by the
canonical run. Mirrors use a rebased relative path to that same file. The map
is deliberately separate from `evidence_manifest`: a candidate match is not a
scientific evidence selection.

When a normalized plate file exists, `plate_setup.normalized` and
`plate_setup.normalized_sha256` are both required. Optional source-document
records retain migrated PDF page provenance without making the PDF part of the
experiment identity.

## Markdown Sections

For author-facing field explanations and examples for every entry type, see
[How to Fill Out an Experiment Record](../references/experiment-record-entry-guide.md).

Every note contains one H1 equal to `frontmatter.title` and these H2 sections
exactly once in this order:

1. Study intent
2. Hypothesis
3. Alternative hypotheses
4. Goal
5. Rationale
6. Sources
7. Success criteria
8. Protocols
9. Protocol deviations
10. Plate setup
11. Results
12. Conclusions
13. Limitations
14. Knowledge gaps
15. Decisions
16. Next experiments
17. Ideas
18. Notes
19. Provenance

Unknown content is recorded explicitly, for example `_Not recorded._`, rather
than omitting a section. Additional H2 sections are allowed as long as they do
not replace or reorder the required sections.

New-run setup may add an optional `## Condition plan` immediately before
`## Plate setup`. It is an editable planning aid with the columns Condition,
Reporter, Selection, Inducer 1, Inducer 1 Concentration, Inducer 2, Inducer 2
Concentration, and Note. The main hub maintains the generated table between
`<!-- condition-plan:start -->` and `<!-- condition-plan:end -->` markers.
This plan documents intended conditions for a person or later extractor; it is
not a source for `plate_setup.xlsx`, `plate_layout.csv`, or pipeline execution.

The run-local note is the durable, user-editable scientific record. It is the
place to document what the experiment was intended to resolve, hypotheses and
alternatives, sources, observations, conclusions, uncertainty, decisions, and
ideas. `evidence/conclusion-review.md` is only a staging surface for reviewing
migrated prose; it is not the final experiment record.

Sections that can contain more than one item use stable typed headings:

| Prefix | Record type | Section |
|---|---|---|
| `HNN` | favored or alternative hypothesis | Hypothesis / Alternative hypotheses |
| `SNN` | paper, protocol, dataset, or other source | Sources |
| `ONN` | direct observation | Results |
| `CNN` | reviewed conclusion | Conclusions |
| `GNN` | unresolved knowledge gap | Knowledge gaps |
| `DNN` | scientific or operational decision | Decisions |
| `XNN` | proposed next experiment | Next experiments |
| `INN` | idea not yet promoted to a hypothesis or experiment | Ideas |

Each entry uses `### ID — Short name` followed by bold field bullets. For
example:

```markdown
### H01 — Higher gain expands usable NanoLuc dynamic range

- **Statement:** Gain 200 produces a wider usable range than gain 135.
- **Prediction:** The induced-to-uninduced ratio is larger at gain 200.
- **Weakening result:** The ratios overlap within measurement uncertainty.
- **Status:** proposed
```

`functions.experiment_records.research_records.extract_record_entities`
extracts these entries into typed Python records for future family-level
synthesis. Freeform narrative remains valid, so the scientist can write
naturally before promoting an item into a stable entry.

Format-version 2 introduced one visible, copy-ready entry in every structured
section:

| Section | Seed entry |
|---|---|
| Hypothesis | `H01` |
| Alternative hypotheses | `H02` |
| Sources | `S01` |
| Results | `O01` |
| Conclusions | `C01` |
| Knowledge gaps | `G01` |
| Decisions | `D01` |
| Next experiments | `X01` |
| Ideas | `I01` |

Each seed includes all fields expected for that record type and ends with
`Status: template`. Copy the complete block, advance its identifier, replace
the placeholders, and change the status when activating it. Entity extraction
ignores `template` entries, so blank scaffolds cannot enter later synthesis;
duplicate identifiers are still rejected. Existing populated sections are not
rewritten or backfilled; normal additive extension still creates any missing
required section using the current template.

New format-version 3 records additionally seed an empty `### Curated evidence`
gallery at the end of Results using the same
`generated:curated-evidence:start/end` boundaries as reviewed records such as
260721. The gallery does not invent an `F01`: a figure appears only after its
SVG snapshot and `evidence/manifest.yaml` entry have been registered. Evidence
curation can replace the bounded empty region without modifying `ONN`
observations or any scientist-authored content outside the markers. Existing
Results sections are not backfilled automatically.

## Automatic Research-Record Generation

Both setup paths—`gen_template.py` and the integrated main-hub setup—create
`<run_id>.md` and an empty `evidence/manifest.yaml` with the rest of a new run.
`master_main.py` performs the same check before processing, covering run
folders created by another route.

The integrated main-hub setup additionally generates `plate_layout.csv` and
the Markdown Plate setup summary before reporting a successful save. Editing a
setup refreshes the normalized layout, source and normalized hashes, and
generated summary from the newly saved workbook while preserving content
outside the generated markers. The desktop designer and `master_main.py` still
perform only additive record initialization; their layouts can be normalized
with the `plate_layouts` command below.

Generation is additive:

- a missing record and manifest are created;
- newly required sections are inserted around existing sections;
- existing section text and structured entries are never replaced; and
- rerunning the generator against a current record is a no-op.

Preflight a repository-wide update:

```shell
python -m functions.experiment_records.research_records \
  --experiment-root experiment_data
```

Apply the preflighted additions:

```shell
python -m functions.experiment_records.research_records \
  --experiment-root experiment_data \
  --write
```

The initial adoption added seven research sections to all 51 canonical and
mirror notes without changing their existing narrative, conclusions, plate
summaries, or curated evidence.

The plate section links to the source workbook with portable Markdown:

```markdown
[Open the source plate workbook](plate_setup.xlsx)

<!-- generated:plate-setup:start -->

<!-- normalized:plate-layout-sha256:<matching CSV SHA-256> -->

[Open the normalized one-row-per-well plate layout](plate_layout.csv)

Generated collapsed plate tables.

<!-- generated:plate-setup:end -->
```

Only the text between these markers may be replaced by plate-summary tooling.

## Evidence Manifest

The formal evidence schema is
`functions/experiment_records/schemas/evidence-manifest.schema.json`. Each
figure receives a stable `FNN` identifier and lists the `CNN` conclusions it
supports:

```yaml
schema_version: 1
experiment_id: 260715-mag-test-r1
figures:
  - id: F01
    caption: Mean luminescence by condition
    snapshot: F01.svg
    sha256: <snapshot SHA-256>
    source:
      run_id: 260715_mag_test_r1_opaque
      path: ../results/svg/bar_plot/06_luminescence_per_condition.svg
      sha256: <source SHA-256>
      plot_id: luminescence-per-condition
    plot:
      plot_set: bar_plot
      plot_type: luminescence
      y_axis_scale: linear
    supports:
      - C01
```

Manifest paths are relative to `evidence/manifest.yaml`. The note embeds the
curated snapshot with portable Markdown relative to the note:

```markdown
### F01 — Mean luminescence by condition

![Mean luminescence by condition](evidence/F01.svg)
```

Conclusion headings use the corresponding stable IDs:

```markdown
### C01 — Opaque plates retain substantially more luminescence signal
```

PNG embeds and Obsidian-only SVG wiki embeds are invalid in the final contract.
An empty `figures` list is valid while an older run is waiting for SVG
regeneration.

## Validation

Validate one note, a run folder, or a directory of run folders with:

```shell
pixi run -e core --locked records -- experiment_data/<run_id>
```

Use `--no-files` to validate only YAML and Markdown structure before artifacts
have been staged.

The validator checks:

- both JSON Schemas and ISO date/date-time formats;
- deterministic folder and filename conventions;
- canonical and mirror relationships;
- required Markdown sections, order, title, plate markers, workbook and CSV links;
- plate, normalized-layout, source-SVG, and evidence-SVG SHA-256 values;
- normalized CSV columns, run identity, unique wells, plate geometry, booleans,
  semantic-source labels, raw-text preservation, and summary hash marker;
- evidence IDs, source run membership, registered embeds, and conclusion links;
- exact legacy-inventory coverage, candidate run membership, map summaries, and
  candidate SVG hashes;
- portable SVG embeds and the absence of PNG evidence.

## Stage 2 Migration

`functions.experiment_records.migrate_obsidian` performs a deterministic,
copy-only migration of the legacy experiment breakdowns. It discovers Markdown
files one directory below folders named `AQM Experiment Breakdown*`, validates
every source before writing, and uses the first `run_paths` entry as the
canonical run.

Run the preflight first:

```shell
python -m functions.experiment_records.migrate_obsidian \
  --vault ../Obsidian \
  --experiment-root experiment_data
```

Add `--write` only after reviewing the complete mapping. The writer refuses to
replace an existing note or manifest unless `--force` is also supplied.

For each source record, Stage 2:

- creates `experiment_data/<canonical_run>/<canonical_run>.md`;
- creates `experiment_data/<canonical_run>/evidence/manifest.yaml` with an
  empty `figures` list;
- records every resolved related run in `run_ids`, without creating mirrors;
- hashes and links the canonical run's existing `plate_setup.xlsx`;
- preserves the original goal, reasoning, protocols, plate table, analysis,
  notes, and provenance under the version 1 section contract;
- inventories the former PNG embed filenames as plain text for later SVG
  matching, without copying or embedding the PNGs;
- links back to the original Markdown and PDF using relative paths; and
- marks missing hypothesis, deviation, conclusion, limitation, and next-step
  structure explicitly instead of inferring scientific claims.

After writing, validate the complete migrated set:

```shell
python -m functions.experiment_records experiment_data
```

The original Obsidian notes and their images remain the rollback source until
the later normalized-plate and curated-SVG stages have been reviewed.

## Stage 3 Companion Mirrors

`functions.experiment_records.mirror_notes` generates one derived Markdown
record in every non-canonical run listed by a canonical note. Mirrors make the
scientific record discoverable from each related run without introducing
multiple editable copies.

Dry-run the complete relationship set:

```shell
python -m functions.experiment_records.mirror_notes \
  --experiment-root experiment_data
```

Write the mirrors after reviewing the mapping:

```shell
python -m functions.experiment_records.mirror_notes \
  --experiment-root experiment_data \
  --write
```

The command preflights every group before writing and refuses existing mirror
targets unless `--force` is supplied. For each companion run it:

- writes `<companion_run>/<companion_run>.md` with `note_role: mirror`;
- adds a prominent generated-file notice and portable link to the canonical
  note;
- preserves the shared `experiment_id`, title, family, run list, review status,
  and scientific content;
- hashes and links the companion run's own `plate_setup.xlsx`;
- points `evidence_manifest` to the canonical run instead of copying evidence;
- rebases `legacy_evidence_map` to the canonical Stage 5 audit when present;
- rebases source Markdown, source PDF, and curated SVG links relative to the
  companion folder; and
- updates the canonical provenance status with its generated mirror count.

Mirrors are generated views and should not be edited manually. Change the
canonical note, then regenerate mirrors with `--write --force`. Validation
checks that a mirror points to the deterministic canonical path, shares the
canonical identity fields, and uses the canonical evidence manifest.

Stage 3 produced seven mirrors for five multi-run records, bringing the local
record set to 47 notes: one discoverable note for every resolved run folder.

## Stage 4 Normalized Plate Layouts

`functions.experiment_records.plate_layouts` treats `plate_setup.xlsx` as the
authoritative plate source and generates a deterministic `plate_layout.csv`
plus a compact Markdown summary for every run-local note.

Dry-run all records:

```shell
python -m functions.experiment_records.plate_layouts \
  --experiment-root experiment_data
```

Write the CSV files and replace only the generated plate-summary regions:

```shell
python -m functions.experiment_records.plate_layouts \
  --experiment-root experiment_data \
  --write
```

The command refuses existing CSV targets unless `--force` is supplied. It
supports both workbook generations found in the repository:

- legacy workbooks with several physical plate blocks arranged side-by-side on
  one worksheet; and
- current workbooks with one physical plate per worksheet and optional
  `gen_template_info.yaml` semantic metadata.

Every CSV row represents one physical well, including empty wells. Version 1
columns capture:

- run, physical plate, sheet/block, well, row, column, and occupancy identity;
- condition, reporter, selection, two parameter triplets, replicate, control,
  and reference when supported by the source;
- exact workbook cell text and fill color;
- JSON-encoded lines that cannot be assigned safely to a semantic field; and
- `semantic_source`, which is `structured`, `reconciled`, or `workbook-text`.

The workbook always wins when structured metadata differs. Matching structured
fields are retained; differing rendered fields are reparsed from the exact
workbook text; ambiguous legacy lines remain in `unparsed_lines_json` instead
of being guessed.

The note frontmatter stores hashes for both `plate_setup.xlsx` and
`plate_layout.csv`. The generated Markdown region embeds the CSV hash, so the
validator can detect stale prose even when the CSV itself still exists. Each
note summarizes only its local run's physical plates. Regenerating a Stage 3
mirror preserves its local normalized plate metadata and summary while
refreshing canonical scientific content.

Stage 4 generated 47 CSV files describing 64 physical plates, 4,632 wells, and
2,311 occupied wells. Of the normalized rows, 2,118 use matching structured
metadata, 90 reconcile structured metadata to authoritative workbook text, and
2,424 retain the conservative legacy workbook-text representation.

## Stage 5 Legacy Evidence Mapping

`functions.experiment_records.legacy_evidence` turns each canonical note's
plain-text PNG inventory into a deterministic SVG candidate audit at
`evidence/legacy-map.yaml`. This stage does not copy SVG files, embed graphs,
assign `FNN` identifiers, connect figures to conclusions, or modify the empty
`evidence/manifest.yaml`.

Dry-run all canonical records:

```shell
python -m functions.experiment_records.legacy_evidence \
  --experiment-root experiment_data
```

Write the maps and add canonical/mirror frontmatter pointers:

```shell
python -m functions.experiment_records.legacy_evidence \
  --experiment-root experiment_data \
  --write
```

The command refuses existing maps unless `--force` is supplied. Use
`--write --force` after Stage 6 regenerates missing plot outputs to recompute
the audit against the new SVG inventory.

The formal map schema is
`functions/experiment_records/schemas/legacy-evidence-map.schema.json`. Each
legacy entry records:

- the original PNG filename and normalized plot query;
- the related run selected from an exact run prefix, acquisition/plate
  qualifier, Results context, or canonical fallback;
- the run's configured bar-plot axis scale;
- up to three ranked SVG candidates, each with a repository-relative path,
  SHA-256 value, similarity score, and detected axis scale; and
- one of `matched`, `ambiguous`, `unmatched`, or `needs-regeneration`.

When explicit linear and log SVG variants coexist, ranking retains only the
configured axis variant. An unmarked historical directory remains eligible
only when no explicit configured variant exists. Ties and underspecified legacy
names stay ambiguous; the tool never resolves them by silently choosing the
first file.

Before Stage 6, Stage 5 mapped all 83 legacy PNG references across 40
canonical records:

- 25 have deterministic SVG candidates;
- 19 remain ambiguous across four canonical records and require human review;
  and
- 39 references across 28 target runs need Stage 6 plotting regeneration
  because their target runs contain no SVG output.

All 40 curated manifests remain empty. Stage 7 will copy reviewed SVGs into
immutable `FNN.svg` snapshots and connect those figures to structured
conclusions.

## Stage 6 Legacy Re-plotting and Mapping Review

Re-plot the 30 documented runs that currently lack SVG output. Since these
runs have a different/legacy setup for their run, first verify what needs to
be updated in their file configuration and setup before changing anything to
avoid these plots being generated differently than they were before.

`functions.experiment_records.legacy_replot` implements that requirement as a
static audit followed by a runtime probe. The audit verifies each run-local
note, `master_config.yaml`, `plate_setup.xlsx`, `template.xlsx`, configured raw
file, pipeline module/function, configured axis scale, output stem, and existing
PDF inventory. The runtime probe copies those inputs to a temporary directory
and executes import, transform, and plotting without writing to the source run.

The audit found that none of the 30 source configurations or plate setups
needed editing. Shared compatibility handling was required for:

- display-style headers in early template workbooks;
- missing optional legacy metadata and plot-label settings;
- old legend locations and missing legend-mode/style defaults; and
- the 250701 run's intentionally absent reference sample, for which
  reference-fold pages remain omitted just as they were in the preserved
  legacy workbook and output.

Dry-run the file/configuration audit:

```shell
python -m functions.experiment_records.legacy_replot \
  --experiment-root experiment_data
```

Execute all targets in disposable workspaces without copying output:

```shell
python -m functions.experiment_records.legacy_replot \
  --experiment-root experiment_data \
  --probe
```

After every target passes, copy back only the new SVG tree and provenance:

```shell
python -m functions.experiment_records.legacy_replot \
  --experiment-root experiment_data \
  --write
```

Each completed run receives `results/stage6_replot.yaml` and
`results/stage6_replot.log`. The YAML record includes input hashes, configured
axis scale, invoked pipeline stages, preserved PDF names, generated SVG count,
and explicit false flags for config/setup changes and prior-result overwrite.
Stage 6 generated 648 SVGs across the 30 runs: 27 used their configured linear
axis and 3 used their configured log axis.

After copy-back, rerun Stage 5 with `--write --force`. The resulting map has 40
matched, 37 ambiguous, 6 unmatched, and 0 regeneration-required references.

Generate the human review surfaces:

```shell
python -m functions.experiment_records.mapping_reviews \
  --experiment-root experiment_data \
  --index docs/experiments/evidence-mapping-review-index.md \
  --write
```

Every canonical record then owns `evidence/mapping-review.md`. Each review
embeds the ranked SVG candidates, links the source note/PDF and experiment
record, and provides a stable manual decision block that survives
regeneration. Start with
`docs/experiments/evidence-mapping-review-index.md`: 17 documents require
adjudication and 23 deterministic matches require confirmation before Stage 7.

### 260515 acquisition split

The `260515_nluc_test_r1` source record contains four independently acquired
workbooks rather than one combined pipeline input. It is processed as four
acquisition-specific sibling runs:

- `260515_nluc_test_r1_od600_0h`;
- `260515_nluc_test_r1_lum_0h_135gain`;
- `260515_nluc_test_r1_lum_1h_135gain`; and
- `260515_nluc_test_r1_lum_1h_200gain`.

The three luminescence runs pair their own measurement workbook with the shared
OD600 workbook for normalization. Deterministic `od_reference_file` and
`second_source_file` importer settings preserve those identities without an
interactive file-selection prompt. The OD600-only run uses the same bar-plot
suite but stops after its single available wavelength instead of attempting
reporter-normalized pages.

Each sibling owns a `subexperiment.yaml` record containing the parent run,
measurement/time/gain identity, raw-input roles and hashes, config and plate
hashes, final-data hash, PDF path, SVG directory, and SVG count. The split
produced 1 OD600 SVG and 23 SVGs for each luminescence acquisition, for 70 new
SVGs total. The canonical note links all four processed datasets and graph
folders, while generated mirrors place the experiment record in every sibling
folder.

After processing, rerun Stage 5 and regenerate the review surfaces. The five
260515 legacy references then route to the acquisition-specific run folders.
The prior rejected review blocks are preserved in
`evidence/mapping-review.pre-split.md`; the live review starts those five
decisions at `pending` against the new SVG candidates.

## Stage 7 Reviewed Evidence Curation

`functions.experiment_records.evidence_curation` consumes the durable decision
blocks in each canonical `evidence/mapping-review.md`. Only entries marked
`accepted` are curated. Pending and rejected entries remain absent from the
manifest.

Preflight every review and source SVG without writing:

```shell
python -m functions.experiment_records.evidence_curation \
  --experiment-root experiment_data
```

Copy accepted sources and update the manifests and canonical galleries:

```shell
python -m functions.experiment_records.evidence_curation \
  --experiment-root experiment_data \
  --write
```

Use `--require-complete` when the batch must refuse any pending or rejected
decision. Re-running against populated manifests requires `--force`, but even
forced runs refuse to replace an existing `FNN.svg` whose hash differs. This
keeps snapshots immutable after selection.

Figure IDs preserve legacy entry identity: `L01` becomes `F01`, `L02` becomes
`F02`, and so on. Each manifest entry records the snapshot hash, reviewed
source run and relative path, source hash, source plot stem, and
`selected_by: mapping-review`. The canonical Results section receives a
generated `### Curated evidence` gallery, and Stage 3 mirror regeneration
rebases those embeds to the canonical snapshots.

The reviewer decision block also supports an explicit **Accepted caption**.
Use it whenever a legacy attachment filename was truncated or sanitized, or
when the source SVG needs a clearer human-facing label. Caption text is stored
independently from the source filename and survives mapping-review
regeneration. If no override is supplied, Stage 7 falls back to the normalized
legacy query, but refuses an accepted caption with unbalanced parentheses,
brackets, or braces so decimal-containing labels cannot be silently shortened.
The malformed legacy filename remains unchanged in the inventory as provenance.

Additional figures may be selected while reviewing a conclusion even when no
legacy `LNN` entry exists. These use the next available `FNN` identifier and a
specific selector such as `selected_by: conclusion-review:S03`. Stage 7
regeneration validates and preserves these supplemental source/snapshot hashes,
manifest entries, supports lists, and gallery embeds instead of rebuilding the
manifest solely from legacy mapping decisions.

The migrated Conclusions sections are still placeholders rather than reviewed
`CNN` claims. Stage 7 therefore writes `supports: []`; it does not infer
scientific support relationships from Results prose. Populate `supports` only
after the prose has been separated into explicit, reviewed conclusion
headings.

The first Stage 7 pass curated 78 accepted figures into 39 canonical manifests.
After the five acquisition-specific 260515 decisions were accepted, the
complete pass curated all 83 figures across all 40 canonical manifests. All
snapshots are byte-identical to their reviewed sources, and all 51 canonical
and mirror notes pass the evidence validator.

## Stage 8 Structured Conclusion Review

`functions.experiment_records.conclusion_reviews` creates a source-audit
surface at `evidence/conclusion-review.md` for every canonical experiment. It
does not edit the Conclusions section or manifest `supports` lists.

The generator:

- removes migrated plot-title and plate-layout noise from Results while
  retaining the source narrative;
- splits the narrative into stable `SNN` source statements;
- labels each draft `[E]` for directly reported evidence, `[I]` for
  interpretation or causal explanation, or `[U]` for an unknown, plan, or next
  step;
- records the proposed disposition as a candidate conclusion, interpretation,
  or gap/next step; and
- suggests lexically related `FNN` figures for review without asserting that
  they support the statement.

Preflight the complete queue:

```shell
python -m functions.experiment_records.conclusion_reviews \
  --experiment-root experiment_data \
  --index docs/experiments/conclusion-review-index.md
```

Write the reviews and consolidated index:

```shell
python -m functions.experiment_records.conclusion_reviews \
  --experiment-root experiment_data \
  --index docs/experiments/conclusion-review-index.md \
  --write
```

Regenerate with `--write --force`; stable decision blocks survive. Review
documents that were manually expanded from an empty Results narrative also
retain their scientist-authored Cleaned Results source and statement-review
audit trail. For every statement, set `Disposition` to `promote`,
`interpretation`, `limitation`, `next-experiment`, or `reject`. A promoted
statement should use exact `Final claim` wording and a reviewed list of
directly supporting figures. If an already-approved legacy decision retains the
review template, promotion preserves its non-template reviewer notes or, if
none are present, the approved source statement and records that wording
provenance. Leave unsupported claims with
`Evidence figures: —`. The consolidated index derives its `Done?` value from
the dispositions instead of relying on a manually maintained status cell.

The initial queue contains 130 statements across 40 canonical records: 74
reported observations, 34 interpretations, and 22 unknowns/actions. The 260609,
260610, and 260703 records contain curated figures but no narrative
interpretation, so their review documents explicitly contain no claim drafts.
No `CNN` claims or figure-support relationships are created until these review
decisions are complete.

The completed Stage 8 queue contains 153 statements across all 40 canonical
records: 86 directly reported observations, 36 interpretations, and 31
unknowns/actions. Every statement has a reviewed disposition. The additional
23 statements came from scientist-authored Cleaned Results for 260609, 260610,
and 260703 and remain preserved during forced regeneration.

For these no-narrative records, the scientist can write observations,
interpretations, limitations, and next steps directly under **Cleaned Results
source**. Preserve that text as the review audit trail, convert each item into a
stable `SNN` decision block, and then promote accepted material into `CNN`,
Limitations, or `XNN` entries in the canonical note. Evidence added during this
review uses the next `FNN` identifier with a selector such as
`selected_by: conclusion-review:S04`, and every promoted conclusion is listed
in the supporting figures' manifest `supports` fields.

Promote every completed review batch without regenerating review documents:

```shell
python -m functions.experiment_records.conclusion_reviews \
  --experiment-root experiment_data \
  --index docs/experiments/conclusion-review-index.md \
  --write --promote-reviewed
```

The promotion is source-guarded and idempotent. `promote` creates an accepted
`CNN` and its manifest support links; `interpretation` creates a labeled `INN`;
`limitation` creates a numbered limitation ledger entry; and `next-experiment`
creates a proposed `XNN`. Rejected statements remain solely in the audit.

## Pre-Stage 9 H01 Review

`functions.experiment_records.hypothesis_reviews` creates one
`evidence/hypothesis-review.md` surface for every canonical experiment and a
consolidated `docs/experiments/hypothesis-review-index.md`. It does not edit the
canonical Hypothesis section.

Each proposal is inferred only from the canonical note's Goal and Rationale:

- Goal supplies the experiment-family objective;
- Rationale supplies the run-specific comparison or reason for repeating the
  family;
- Results and Conclusions are excluded to avoid hindsight bias; and
- every H01 includes a falsifiable statement, prediction, weakening result,
  and interpretation risk.

Generate the complete review queue with:

```shell
python -m functions.experiment_records.hypothesis_reviews \
  --experiment-root experiment_data \
  --index docs/experiments/hypothesis-review-index.md \
  --write
```

For each experiment, set **Disposition** to `accept` when the proposal is
correct, or edit the Final title, statement, prediction, and weakening result
and set it to `accept-revised`. A `reject` disposition means a replacement H01
is still required and does not mark the record approved. Regeneration with
`--write --force` preserves the complete reviewer decision block.

The initial queue contains 41 pending H01 proposals across all current
canonical records, including `260804_mag_test_r3`. After every row is approved,
promote the reviewed Final fields into stable `### H01 — ...` entries without
reinterpreting Results or Conclusions:

```shell
python -m functions.experiment_records.hypothesis_reviews \
  --experiment-root experiment_data \
  --index docs/experiments/hypothesis-review-index.md \
  --write --force --promote-approved
```

Promotion is approval-gated and preflighted as a complete batch. It replaces
only the known legacy empty Hypothesis placeholder, leaves an already-identical
H01 unchanged, and stops rather than overwriting non-empty or conflicting
canonical H01 content. The command also regenerates the index so its approval
totals match the review decisions.

## Stage 9 Family Syntheses

`functions.experiment_records.family_synthesis` groups canonical run records
by `family_id` and writes an Obsidian-readable dossier for each family under
`docs/experiments/families/`, plus
`docs/experiments/family-synthesis-index.md`. A dossier is a source ledger, not
a new scientific conclusion: it copies linked run progression, approved H01
entries, structured observations and conclusions, proposed next experiments,
knowledge gaps, decisions, and recorded limitations without inferring a
cross-run result.

Generate the Stage 9 dossiers with:

```shell
python -m functions.experiment_records.family_synthesis \
  --experiment-root experiment_data \
  --output-directory docs/experiments/families \
  --index docs/experiments/family-synthesis-index.md \
  --write
```

Every dossier ends in a bounded `Curated family interpretation` block. This is
the place for an editor to add reviewed synthesis: cite the originating run,
structured record ID, and `FNN` figure, and distinguish direct evidence from
inference. Regeneration preserves this block. It refuses to replace an
unrecognized pre-existing dossier unless `--force` is supplied after review.

## Run-Hub Record Editing Service

`functions.experiment_records.record_editor` is the non-UI service behind
**Experiment Record** in both the Mac app and the Marimo Run Hub.
It loads a selected run-local note,
resolves a mirror note to its canonical scientific record, and exposes typed
sections, structured H/S/O/C/G/D/X/I entries (including visible templates),
and approved `FNN` figures from the canonical evidence manifest.

The service plans every edit in memory before writing. It permits only
author-owned narrative sections and structured entries; `Plate setup`,
`Provenance`, the generated plate summary, and the generated curated-evidence
gallery remain protected. A plan includes a unified Markdown diff and
candidate validation. It atomically saves only a valid plan whose canonical
source hash has not changed since loading, preventing an in-Hub save from
silently replacing an Obsidian edit.

Existing record warnings are retained and shown to the caller. They do not
block an unrelated edit unless the proposed text introduces a new validation
issue. This keeps legacy evidence/embed inconsistencies visible while allowing
scientists to maintain other valid portions of the record.

### Consolidated historical narrative content

The 2026-09-29 consolidation of populated canonical records dated 260515 onward
keeps schema-required H2 headings intact. Existing purpose/rationale content is
collected under `Goal`; populated `Study intent` and `Rationale` sections point
to that block. Populated protocol deviations are collected under `Protocols`.
Notes that already state a choice, correction, limitation, or observation are
relocated without inferring missing scientific fields.

Exact duplicate CNN/XNN entries retain their IDs, headings, evidence and
provenance but use an explicit `Consolidated into` field and a reference to the
primary entry. They are compatibility references, not independent findings.
Scientific `Confidence` is kept separate from workflow `Review state`.
Generated blocks, evidence manifests/snapshots, original sources, and immutable
family syntheses are not rewritten by this narrative-only pass.

See [the run-specific completion checklist](../experiments/run-record-completion-260515-onward.md)
for unresolved fields and inherited source-file warnings. Blank optional
sections remain placeholders; later author edits should populate the primary
content location rather than reintroducing duplicate prose.

### Record Completion queue

**Run Hub → Record Completion** in the native app scans canonical Markdown
and uses the evidence manifest to count curated figures. **Needs information**
shows records with figures and detected gaps. **No figures yet** provides
a separate queue with a shortcut to the curated-evidence editor. Companion
runs appear with their canonical record and share its edit target.

`functions/experiment_records/record_completion.py` checks the minimum
fields from the September checklist, along with started optional entries.
Blank templates and consolidated duplicate entries do not add independent
gaps. The earlier run-specific notes are available alongside the live results
for qualitative review. The scan checks documentation coverage. Scientific
interpretations still require author review.

**Fill In…** opens the corresponding narrative section or structured entry
in the existing editor. Saves use its Markdown diff and revision checks.
Editing structured entries retains historical prose above the first entry
and preserves the generated evidence gallery. The queue refreshes after a
save or figure curation.
