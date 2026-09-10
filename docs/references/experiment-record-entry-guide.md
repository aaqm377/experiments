# How to Fill Out an Experiment Record

Use this guide when writing `experiment_data/<run_id>/<run_id>.md` directly
or through Main Hub's **Experiment record** editor. It covers every structured
entry type currently supported by the run record, plus figures and the sections
that use ordinary prose.

The examples below form one **fictional experiment** about an induced reporter.
Their numbers, thresholds, sources, and results are illustrations, not findings
from an actual run or recommended experimental settings.

## Choose the Right Entry

| ID | Section | What belongs here | Question it answers |
|---|---|---|---|
| `H01`, `H02`, … | Hypothesis / Alternative hypotheses | A testable explanation and its predictions | What might explain the behavior? |
| `S01`, `S02`, … | Sources | A paper, protocol, dataset, prior experiment, or communication | What outside information informs this run? |
| `O01`, `O02`, … | Results | A direct measurement or observation with its context | What did we actually observe? |
| `C01`, `C02`, … | Conclusions | An interpretation supported by identified evidence | What can we reasonably conclude? |
| `G01`, `G02`, … | Knowledge gaps | An unresolved question that blocks a decision | What do we still need to know? |
| `D01`, `D02`, … | Decisions | A choice made and its rationale | What did we decide to do? |
| `X01`, `X02`, … | Next experiments | A proposed test with a comparison and decision rule | What experiment should resolve the next question? |
| `I01`, `I02`, … | Ideas | An early possibility worth retaining | What might be useful to explore later? |
| `F01`, `F02`, … | Curated evidence within Results | A registered figure snapshot and caption | Which exact figure supports a conclusion? |

`S0X` is shorthand for numbered source entries; write an actual ID such as
`S01`. The supported structured-entry prefixes are H, S, O, C, G, D, X, and I.
Figures use a separate curation workflow described below.

## Formatting, Numbering, and Status

- Put each entry beneath its matching `## Section` heading. Use
  `### S01 — Short descriptive title` for the entry heading, including the em dash.
- Keep the exact field labels shown in the examples, formatted as
  `- **Reference:** ...`. Main Hub expects the template fields plus `Status`.
- Keep each field value on one physical line. Longer explanations can follow
  as ordinary paragraphs below the field list; Main Hub's entry model also
  supports notes. Keep the essential extractable information in the fields.
- Number each prefix independently. H entries share one sequence across
  **Hypothesis** and **Alternative hypotheses**: if H01 is the primary
  hypothesis, the first alternative can be H02. Never duplicate an ID, even
  in a placeholder. Keep IDs stable once other entries cite them.
- Fill the existing template entry or copy it and assign the next unused ID.
  Leave genuinely empty scaffolds at `Status: template`; entity extraction
  skips them. Change the status when an entry becomes real content.
- Status labels below are suggested writing conventions, not an enforced
  vocabulary. Apart from the special handling of `template`, status is text;
  labels such as `superseded` do not automatically exclude an entry from extraction.
- Record unknowns explicitly as `_Not recorded._` or explain what is unknown.
  Do not invent evidence to complete a field. Date later additions when it
  matters whether a prediction or decision preceded the results.

IDs identify entries within their run record. To cite another run's O01 or C01,
include that run ID and a link to its note. Plain ID references help readers
trace the reasoning; they do not automatically register a figure or verify a claim.

## H0X — Hypotheses and Alternatives

Use one entry per testable explanation. An alternative uses the same fields
under `## Alternative hypotheses` and should explain the same observation in
a way that could be distinguished experimentally.

| Field | How to fill it out |
|---|---|
| **Statement** | State the proposed relationship or explanation, scoped to the system and conditions. |
| **Prediction** | Describe the measurable result expected if the statement is correct. Include the comparison, readout, and timing where known. |
| **Weakening result** | Describe a result that would count against this hypothesis. Avoid a hypothesis that can accommodate every possible outcome. |
| **Status** | Suggested: `proposed`, `under-test`, `supported`, `weakened`, or `unresolved`. Explain the strength of evidence in a conclusion. |

```markdown
### H01 — Induction increases reporter output per unit biomass

- **Statement:** Under the planned assay conditions, induction increases reporter output beyond an effect on biomass alone.
- **Prediction:** Induced wells have higher background-corrected reporter signal divided by OD600 at the predefined endpoint than uninduced wells.
- **Weakening result:** The raw signal difference disappears after background correction and biomass normalization, with both channels in their usable measurement ranges.
- **Status:** proposed
```

Under **Alternative hypotheses**:

```markdown
### H02 — Biomass differences explain the raw signal increase

- **Statement:** Higher raw reporter signal in induced wells is explained by greater biomass at measurement.
- **Prediction:** Induced wells have higher OD600, while reporter signal divided by OD600 is similar across conditions.
- **Weakening result:** The reporter difference persists when comparing conditions with similar OD600 and after normalization.
- **Status:** proposed
```

Write predictions before inspecting results when possible. If a hypothesis arose
afterward, say so in a note rather than presenting it as a prior prediction.

## S0X — Sources

Sources can include journal papers, preprints, protocols, datasets, manufacturer
manuals, previous run records, analysis documentation, and personal communications.
Use one entry per identifiable source and explain its relevance.

| Field | How to fill it out |
|---|---|
| **Type** | Name the source category, such as paper, protocol, previous experiment, or personal communication. |
| **Reference** | Give enough detail to retrieve it: citation and DOI/URL; file path and version; run ID and note link; or person, date, and conversation context. |
| **Supports** | State the specific hypothesis, method choice, or interpretation the source informs, with entry IDs where useful. Explain the connection. |
| **Limits** | Record differences in strain, reporter, conditions, measurement, or evidence quality that restrict transfer to this run. |
| **Status** | Suggested: `to-read`, `reviewed`, or `needs-verification`. |

```markdown
### S01 — Prior assay protocol informing the measurement plan

- **Type:** Internal protocol
- **Reference:** [Insert the actual protocol link, title, version, and date.]
- **Supports:** Informs the blank controls and paired reporter/OD600 measurements used to evaluate H01 and H02.
- **Limits:** The protocol used a different reporter; its detector settings and useful signal range require separate verification here.
- **Status:** needs-verification
```

`Supports` can document a method choice; the source need not prove the hypothesis.
If quoting, distinguish the quotation from your own interpretation and record a
page, section, or other locator. A conversation should be labeled as such.

## O0X — Observations

Record what was measured or seen, including unexpected or negative results.
Separate the observation from an explanation of why it happened.

| Field | How to fill it out |
|---|---|
| **Observation** | Describe the pattern or measurement, including values and units when available. State what was actually compared. |
| **Source** | Identify the workbook and sheet, figure, image, instrument log, or dated bench note. Cite a registered F entry when applicable. |
| **Context** | Include conditions, timing, normalization, replicate count and type, exclusions, and relevant uncertainty or deviations. |
| **Status** | Suggested: `recorded`, `checked`, or `needs-verification`. |

```markdown
### O01 — Higher normalized signal in induced technical replicates

- **Observation:** At the predefined endpoint, mean background-corrected reporter signal divided by OD600 was 2.1 times the uninduced mean.
- **Source:** [Insert the actual workbook path, sheet, endpoint, and columns used for this comparison.]
- **Context:** Three technical wells per condition in one biological run; no excluded wells. Between-run variability has not been measured.
- **Status:** recorded
```

Add dispersion or uncertainty when available, naming the quantity (SD, SEM, or
confidence interval). If no estimate is available, state that instead of implying
precision. A technical replicate count does not establish biological reproducibility.

## C0X — Conclusions

A conclusion interprets observations and answers part of the research question.
Keep each claim narrow enough that a reader can assess its supporting evidence.

| Field | How to fill it out |
|---|---|
| **Claim** | State the inference and its scope: which system, comparison, and conditions it applies to. |
| **Evidence** | Cite the relevant O entries, registered F figures, and other sources. Explain how they support the claim and acknowledge conflicting evidence. |
| **Confidence** | Give a qualitative assessment and its basis, including replication, uncertainty, controls, and unresolved alternatives. |
| **Status** | Suggested: `provisional`, `reviewed`, `revised`, or `superseded`. |

```markdown
### C01 — Initial evidence is consistent with H01

- **Claim:** This run is consistent with induction increasing reporter signal per unit OD600 under the tested conditions; it does not establish reproducibility across biological runs.
- **Evidence:** O01 reports a 2.1-fold difference after normalization. H02 remains incompletely assessed because OD600 may not capture every relevant change in cell state.
- **Confidence:** Limited: one biological run with technical replication; an independent repeat and measurement-range checks remain necessary.
- **Status:** provisional
```

When a supporting figure has been curated, select its actual F ID in Main Hub's
Evidence checklist. The editor checks that cited F IDs exist and synchronizes
their manifest links to conclusions. Do not add a fictional F01 to a real note.
Changing a claim does not require renumbering it; preserve a dated explanation
of a substantial revision or create a separately identified new claim.

## G0X — Knowledge Gaps

Use a gap entry for an unresolved question whose answer would change a decision.
General caveats about the present run also belong in **Limitations**.

| Field | How to fill it out |
|---|---|
| **Unknown** | Name the specific missing information. |
| **Blocked decision** | Explain what cannot yet be chosen or concluded because of that uncertainty. |
| **Resolution method** | Identify a measurement, control, analysis, literature check, or proposed X entry that could resolve it. |
| **Priority** | Suggested: high, medium, or low, with the reason or dependency. |
| **Status** | Suggested: `open`, `in-progress`, or `resolved`. For resolved gaps, cite the resolving evidence. |

```markdown
### G01 — Reproducibility across independent cultures

- **Unknown:** Whether the normalized induction effect persists across independently grown cultures.
- **Blocked decision:** Whether to use the observed effect size as the basis for the next optimization study.
- **Resolution method:** X01: repeat the induced/uninduced comparison using independent cultures and summarize effects by biological replicate.
- **Priority:** High; this determines whether optimization is justified.
- **Status:** open
```

## D0X — Decisions

Record an actual scientific or operational choice, including a decision to pause,
repeat, exclude data, change a method, or stop pursuing an explanation. State the
reason at the time of the decision.

| Field | How to fill it out |
|---|---|
| **Decision** | Specify the action or choice and its scope. |
| **Basis** | Cite observations, conclusions, sources, gaps, constraints, or prior success criteria that motivated the choice. |
| **Date** | Use the date the decision was made, preferably `YYYY-MM-DD`. |
| **Status** | Suggested: `decided`, `implemented`, or `superseded`. |

```markdown
### D01 — Repeat before expanding the condition matrix

- **Decision:** Run an independent repeat before adding more inducer concentrations.
- **Basis:** C01 is provisional and G01 leaves biological reproducibility unresolved; X01 addresses that gap.
- **Date:** 2026-09-10
- **Status:** decided
```

For exclusions, identify the affected wells or files and the exclusion rule,
including whether it was predefined. A D entry documents a choice; it does not
itself change pipeline settings or remove data.

## X0X — Next Experiments

Use an X entry once an idea has a question, a comparison, a measurement, and a
rule for deciding what the result means. It is a proposed design; creating an
entry does not create or schedule a run.

| Field | How to fill it out |
|---|---|
| **Question** | State the uncertainty or competing hypotheses the experiment should distinguish. |
| **Comparison** | Specify conditions, controls, the variable being changed, and the planned replicate structure. |
| **Measurement** | Name the readout, timing, normalization, and analysis needed to answer the question. |
| **Decision criterion** | State how different possible outcomes will change the next decision, including an ambiguous result. |
| **Status** | Suggested: `proposed`, `planned`, `running`, `completed`, or `cancelled`. |

```markdown
### X01 — Independently repeat the induction comparison

- **Question:** Does the normalized induction effect recur across independent cultures, resolving G01?
- **Comparison:** Induced and uninduced conditions across three independently grown cultures, each with paired technical wells and matched blank controls.
- **Measurement:** Reporter signal and OD600 at the predefined endpoint; calculate corrected ratios within each culture and report all biological-replicate effects.
- **Decision criterion:** For this illustrative design, proceed to optimization only if every biological replicate exceeds a predefined 1.5-fold effect and passes assay checks; investigate assay performance or variability if results disagree.
- **Status:** proposed
```

Choose real thresholds and replicate counts for the scientific question before
the run. The numbers above illustrate specificity, not a validated study design.
When completed, link the actual run and its O/C entries rather than replacing
the original plan with a retrospective description.

## I0X — Ideas

Use an I entry to retain possibilities that are not yet concrete experiments or
testable hypotheses. An idea may concern biology, controls, analysis, or workflow.

| Field | How to fill it out |
|---|---|
| **Idea** | Describe the possibility clearly enough to revisit later. |
| **Rationale** | Explain why it might be useful or what prompted it. |
| **Connection** | Link it to a hypothesis, observation, gap, source, decision, or broader study objective. |
| **Status** | Suggested: `idea`, `exploring`, `promoted`, or `parked`. |

```markdown
### I01 — Compare endpoint and time-integrated reporter responses

- **Idea:** Explore whether a time-integrated reporter summary reveals behavior missed by the endpoint measurement.
- **Rationale:** Conditions with similar endpoints could have different response timing; the required sampling and analysis have not yet been designed.
- **Connection:** Extends H01 and could motivate a separate X entry after G01 is addressed.
- **Status:** idea
```

When an idea becomes a hypothesis or proposed experiment, create the appropriate
H or X entry and cross-reference it. Retain the original I ID to preserve context.

## F0X — Curated Figures

F entries are registered evidence artifacts, not manually authored H/S/O/C/G/D/X/I
blocks. Use Main Hub's evidence-curation controls to select an eligible saved
SVG, supply a caption, and create the next immutable `evidence/FNN.svg` snapshot.
The workflow maintains `evidence/manifest.yaml` and the generated gallery.

| Information | How to supply it |
|---|---|
| Figure source | Select the exact eligible exported plot or saved derivative you intend to cite. |
| Caption | Describe the comparison, readout and units, timepoint, normalization, biological/technical replication, and meaning of error bars as applicable. |
| Supporting conclusions | Select the registered F ID in the relevant C entry's Evidence checklist. |
| Identity and provenance | Let the curation workflow assign the F ID and record paths, hashes, and applicable plot-version information. |

A useful caption would describe “induced versus uninduced reporter signal divided
by OD600 at the endpoint,” then specify the actual units, replicate structure,
and error-bar definition. Claims about mechanism belong in a C entry.

`IFNN` identifies a saved interactive fit, and `vN` identifies a saved plot
iteration. Neither is another structured Markdown entry type. Curate an eligible
export into an F snapshot when using it as figure evidence for a conclusion.

## Sections Without Numbered Entries

These sections complement the typed entries. Preserve the existing required
section headings and their order when editing the note.

| Section | What to write |
|---|---|
| **Study intent** | Fill **Plain-language objective**, **Primary research question**, **Decision this experiment should inform**, and **Expected contribution**. Explain why the experiment exists. |
| **Goal** | State the concrete deliverable for this run, such as a usable comparison or a validated measurement range. |
| **Rationale** | Explain why this design, system, controls, and timing address the question; cite S and H entries where useful. |
| **Success criteria** | Fill **Primary outcome**, **Success threshold**, **Failure or stop criterion**, and **Decision after an ambiguous result**. Distinguish assay validity from support for the favored hypothesis. |
| **Protocols** | Link the exact protocol/version and record enough execution detail to reproduce the work, including relevant settings and materials. |
| **Protocol deviations** | Record departures from the planned procedure, their timing and reasons, affected samples, and likely consequences. State explicitly when none occurred. |
| **Condition plan** (optional) | Use the planning table for intended conditions, reporter, selection, inducers/concentrations, and notes. It does not assign actual plate wells. |
| **Plate setup** | Review the generated plate summary; change the authoritative layout through setup editing. Keep personal commentary outside its generated markers. |
| **Limitations** | Explain constraints on interpretation: controls, measurement range, confounding, missing observations, replication, or generalization. Link actionable unresolved questions to G entries. |
| **Notes** | Keep dated bench context, reminders, and other useful details that do not yet fit a structured entry. Promote important observations or decisions to O/D entries when ready. |
| **Provenance** | Retain the record's origin and processing/source history. Main Hub treats this section as protected; use the appropriate workflow for provenance changes. |

## Connecting the Entries

In the fictional example, S01 informs the design used to test H01 and H02.
O01 records the measured difference. C01 interprets it with limited confidence.
G01 names the remaining uncertainty, D01 records the decision to repeat, and X01
specifies the repeat. I01 preserves a possible later direction.

Useful distinctions when choosing where to write:

- “The normalized mean was 2.1-fold higher” is an **observation** (O).
- “The result is consistent with H01 within this run” is a **conclusion** (C).
- “We do not know whether the effect replicates” is a **knowledge gap** (G).
- “Repeat before optimization” is a **decision** (D).
- “Compare independent cultures using a predefined readout and decision rule”
  is a **next experiment** (X).

## Preserving Authored Content

Write scientific text in the author-owned sections or outside generated blocks.
Plate-layout saves refresh the plate summary and its metadata. A submitted
nonempty condition plan refreshes its generated table, and figure curation
refreshes the curated-evidence gallery. Personal text inside those regions can
be replaced:

```text
<!-- generated:plate-setup:start --> … <!-- generated:plate-setup:end -->
<!-- condition-plan:start --> … <!-- condition-plan:end -->
<!-- generated:curated-evidence:start --> … <!-- generated:curated-evidence:end -->
```

The setup-save backup currently covers the setup files, not the experiment
Markdown note. Make a separate copy of a populated note before a layout edit
when you need a recoverable snapshot.

## Implementation References

- [Experiment-record contract](../engineering/experiment-records.md): section order, evidence registration, and record lifecycle.
- [Entry templates and extraction](../../functions/experiment_records/research_records.py): supported prefixes, exact field names, and template handling.
- [Main Hub record editor](../../functions/experiment_records/record_editor.py): required fields, unique IDs, single-line field values, and conclusion/figure links.
- [Main Hub workflow](../engineering/main-hub.md): setup editing and experiment-record curation.
