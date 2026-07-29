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
│   └── F01.svg
└── results/
    └── svg/
```

`plate_setup.xlsx` remains the editable plate source. `plate_layout.csv` and the
plate table inside the note are generated views. `results/svg/` may contain every
pipeline plot; `evidence/` contains only immutable SVG snapshots selected to
support recorded conclusions.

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
evidence_manifest: evidence/manifest.yaml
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

When a normalized plate file exists, `plate_setup.normalized` and
`plate_setup.normalized_sha256` are both required. Optional source-document
records retain migrated PDF page provenance without making the PDF part of the
experiment identity.

## Markdown Sections

Every note contains one H1 equal to `frontmatter.title` and these H2 sections
exactly once in this order:

1. Hypothesis
2. Goal
3. Rationale
4. Protocols
5. Protocol deviations
6. Plate setup
7. Results
8. Conclusions
9. Limitations
10. Next experiments
11. Notes
12. Provenance

Unknown content is recorded explicitly, for example `_Not recorded._`, rather
than omitting a section. Additional H2 sections are allowed as long as they do
not replace or reorder the required sections.

The plate section links to the source workbook with portable Markdown:

```markdown
[Open the source plate workbook](plate_setup.xlsx)

<!-- generated:plate-setup:start -->

Generated collapsed plate table.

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
conda run --no-capture-output -n DunlopLab \
  python -m functions.experiment_records experiment_data/<run_id>
```

Use `--no-files` to validate only YAML and Markdown structure before artifacts
have been staged.

The validator checks:

- both JSON Schemas and ISO date/date-time formats;
- deterministic folder and filename conventions;
- canonical and mirror relationships;
- required Markdown sections, order, title, plate markers, and workbook link;
- plate, normalized-layout, source-SVG, and evidence-SVG SHA-256 values;
- evidence IDs, source run membership, registered embeds, and conclusion links;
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
- rebases source Markdown, source PDF, and curated SVG links relative to the
  companion folder; and
- updates the canonical provenance status with its generated mirror count.

Mirrors are generated views and should not be edited manually. Change the
canonical note, then regenerate mirrors with `--write --force`. Validation
checks that a mirror points to the deterministic canonical path, shares the
canonical identity fields, and uses the canonical evidence manifest.

Stage 3 produced seven mirrors for five multi-run records, bringing the local
record set to 47 notes: one discoverable note for every resolved run folder.
