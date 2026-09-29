# Run record completion checklist — 260515 onward

Audit/consolidation date: 2026-09-29. This is a working checklist, not a scientific verdict or an assertion that every run is complete.

## Scope and completed consolidation

Reviewed 17 canonical experiment records and 5 companion mirrors dated 260515 onward. Consolidated populated content in 15 canonical notes; left the two template-only 260929 notes and all mirrors unchanged. Supporting review files, original source documents, plate/configuration artifacts, evidence manifests/SVGs, and immutable family syntheses were not rewritten.

- Existing Goal, Rationale and populated Study intent content now share one purpose block under Goal; Rationale and populated Study intent sections point to it. Original wording is preserved, including incomplete source fragments that still need repair.
- Populated deviations now sit within Protocols. Operational corrections and explicit choices were moved out of Notes into Protocols, Limitations, or Decisions as appropriate.
- The 260911 growth note became O02; refresh timing moved to Protocols. No figure support was guessed.
- Duplicate limitation summaries in 260609 and 260703 were folded into their existing LNN records, retaining source statements and review provenance.
- Exact repeated conclusions are references to primary claims: 260609 C05–C08 → C01–C04; 260610 C04–C06 → C01–C03; 260703 C06–C10 → C01–C05. IDs, headings, evidence choices and statuses remain. These references must not be counted as independent findings.
- Exact repeated next-direction entries are references: 260602 X04–X06 → X03; 260609 X04 → X03. Different source-review identifiers remain available for checking whether genuinely distinct designs need to be recovered.
- `Confidence: reviewed` was separated into `Review state: reviewed`; primary scientific confidence remains unrecorded, while duplicate references point to the primary entry's confidence.
- Normalized 260804 X01 field labels without supplying its missing comparison. Removed only the redundant H01 template inside 260922's populated Hypothesis section.

Existing H2 headings are intentionally retained for Run Hub/schema compatibility. The Narrative Section dropdown itself has not been redesigned; consolidated sections use references rather than duplicate scientific prose. Empty optional templates remain untouched.

## Minimum information to complete a run

Fill these once in the indicated existing section. Do not repeat the same prose in Study intent, Goal, Rationale and Notes.

| Information | Existing location | What to supply |
| --- | --- | --- |
| Purpose and rationale | Goal | Question/objective, why this run was needed, what changed from a previous run, and the decision it should inform |
| Testable expectation | Hypothesis HNN | Statement, expected observation, and a result that weakens it; exploratory characterization can be explicitly labeled rather than assigned a fabricated hypothesis |
| Evaluation criteria | Success criteria | Primary measurement/comparison and time window; a defensible success criterion; failure/inconclusive interpretation and next decision |
| Execution | Protocols | Protocol link/version, acquisition/exposure settings, actual dilution/normalization, replicate design, planned changes and unexpected deviations |
| Observations | Results ONN | Direct observation, figure/data source, conditions and measurement context; distinguish observations from interpretation |
| Interpretation | Conclusions CNN | Bounded claim, evidence, confidence with justification, and relationship to HNN; an inconclusive run can have a conclusion about assessability |
| Data quality | Limitations | Confounds/exclusions, affected evidence or time window, impact on interpretation; explicitly distinguish unknown assessment from no identified limitation |
| Action, when applicable | Decisions DNN / Next experiments XNN | Decision and basis/date; proposed question, comparison, measurement and decision criterion |

Do not invent missing values. For historical runs, distinguish criteria documented before the experiment from retrospectively supplied interpretation rules. Words such as “sizeable” or “significant” need an operational definition; do not assume a statistical test was performed.

Alternative hypotheses, Sources, Knowledge gaps and Ideas are conditional—not compulsory filler. Add alternative explanations when they affect interpretation, sources when a claim/protocol depends on them, and gaps or ideas when they affect the next decision.

## Highest-priority corrections

- [ ] Recover the incomplete NanoLuc objectives for 260515, 260528 and 260602 from primary records or author confirmation. Their linked legacy Markdown contains the same fragments; no missing text was reconstructed from guesswork.
- [ ] Document an evidence-linked takeaway for 260602, 260617, 260721 and 260917. Do not turn an inconclusive/failed run into a biological negative result.
- [ ] Define evaluation criteria for historical runs where absent, labeling retrospective additions honestly; replace vague criteria where already populated.
- [ ] Supply scientific confidence for primary claims that formerly contained only `reviewed`; retain workflow review state separately.
- [ ] Complete the 260917/260922 rerun decision and experiment fields; clarify completed work versus genuinely future work.
- [ ] Resolve missing historical source-SVG references listed by the validator, without replacing immutable curated snapshots. The snapshots and manifests were preserved.
- [ ] For 260929 runs, document actual purpose and execution instead of assuming that a cloned configuration proves an identical protocol.

The current 260917 and 260922 Protocols already state **660 nm**. The previous 460-nm discrepancy is not an open correction in this snapshot. This is consistency of documentation, not independent verification of the physical exposure.

## Run-specific fields to complete or verify

### 260515_nluc_test_r1

[Open run record](../../experiment_data/260515_nluc_test_r1/260515_nluc_test_r1.md)

- [ ] Recover the full objective; the retained source wording is only `reader.`.
- [ ] For D01, confirm the basis and actual decision date for choosing gain 200; do not assume the run date is the decision date.
- [ ] Success criteria: fill Primary outcome, Success threshold, Failure or stop criterion, Decision after an ambiguous result; document provenance/timing of any retrospective criteria.
- [ ] Limitations: assess data quality/confounds and record limits, or explicitly confirm none identified; the placeholder is not an assessment.
- [ ] Conclusions C01: fill Confidence.
- [ ] Conclusions C02: fill Confidence.
- [ ] Conclusions C03: fill Confidence.
- [ ] Conclusions C04: fill Confidence.
- [ ] Decisions D01: fill Basis, Date.

### 260528_nluc_test_r2

[Open run record](../../experiment_data/260528_nluc_test_r2/260528_nluc_test_r2.md)

- [ ] Recover the missing beginning of the objective; preserve the documented two-hour FFz readout.
- [ ] Verify that the gain-150 correction and the overflow description agree with the actual acquisition settings.
- [ ] Success criteria: fill Primary outcome, Success threshold, Failure or stop criterion, Decision after an ambiguous result; document provenance/timing of any retrospective criteria.
- [ ] Limitations: assess data quality/confounds and record limits, or explicitly confirm none identified; the placeholder is not an assessment.
- [ ] Conclusions C01: fill Confidence.
- [ ] Conclusions C02: fill Evidence, Confidence.

### 260602_nluc_test_r3

[Open run record](../../experiment_data/260602_nluc_test_r3/260602_nluc_test_r3.md)

- [ ] Recover the missing beginning of the objective; preserve the documented 18-hour FFz readout.
- [ ] Resolve the documented 18-hour plan versus references to a 20-hour timepoint using the acquisition record.
- [ ] Turn X03 into an actionable Michaelis–Menten direction; X04–X06 retain the original review provenance as references, not extra experiments.
- [ ] Confirm whether the oxygen/Optofilm concern was a suspected confound or demonstrated in this run.
- [ ] Success criteria: fill Primary outcome, Success threshold, Failure or stop criterion, Decision after an ambiguous result; document provenance/timing of any retrospective criteria.
- [ ] Conclusions: supply an evidence-linked CNN after review, or explicitly record an inconclusive/not-yet-analyzed outcome; do not fabricate a claim.
- [ ] Next experiments X01: fill Comparison, Measurement, Decision criterion.
- [ ] Next experiments X02: fill Comparison, Measurement, Decision criterion.
- [ ] Next experiments X03: fill Comparison, Measurement, Decision criterion.

### 260609_nbit_test_r1

[Open run record](../../experiment_data/260609_nbit_test_r1/260609_nbit_test_r1.md)

- [ ] Reconcile the originally specified 1.0 OD600 with the recorded actual 2:1 dilution / approximately 1.3 OD600; do not erase the actual correction.
- [ ] Assess how unequal starting density, immediate FFz readout and Optofilm affect the supported claims.
- [ ] Check X03/X04 source-review statements before deciding whether the repeated text hides distinct proposed comparisons.
- [ ] Success criteria: fill Primary outcome, Success threshold, Failure or stop criterion, Decision after an ambiguous result; document provenance/timing of any retrospective criteria.
- [ ] Next experiments X01: fill Question, Comparison, Measurement, Decision criterion.
- [ ] Next experiments X02: fill Question, Comparison, Measurement, Decision criterion.
- [ ] Next experiments X03: fill Question, Comparison, Measurement, Decision criterion.

### 260610_nbit_test_r2

[Open run record](../../experiment_data/260610_nbit_test_r2/260610_nbit_test_r2.md)

- [ ] Document the run-specific result of removing Optofilm, without treating the change itself as proof of an oxygen effect.
- [ ] Success criteria: fill Primary outcome, Success threshold, Failure or stop criterion, Decision after an ambiguous result; document provenance/timing of any retrospective criteria.
- [ ] Limitations: assess data quality/confounds and record limits, or explicitly confirm none identified; the placeholder is not an assessment.
- [ ] Next experiments X01: fill Question, Comparison, Measurement, Decision criterion.
- [ ] Next experiments X02: fill Question, Comparison, Measurement, Decision criterion.

### 260617_nbit_test_r3

[Open run record](../../experiment_data/260617_nbit_test_r3/260617_nbit_test_r3.md)

- [ ] Document the outcome of the 30-minute equilibration and its impact on studying early dissociation dynamics.
- [ ] Complete X01 with an explicit promoter comparison, measurement and interpretation criterion.
- [ ] Success criteria: fill Primary outcome, Success threshold, Failure or stop criterion, Decision after an ambiguous result; document provenance/timing of any retrospective criteria.
- [ ] Conclusions: supply an evidence-linked CNN after review, or explicitly record an inconclusive/not-yet-analyzed outcome; do not fabricate a claim.
- [ ] Next experiments X01: fill Comparison, Measurement, Decision criterion.

### 260630_nbit_test_r4

[Open run record](../../experiment_data/260630_nbit_test_r4/260630_nbit_test_r4.md)

- [ ] Verify the immediate-FFz readout timing and describe how this promoter comparison should be judged.
- [ ] Success criteria: fill Primary outcome, Success threshold, Failure or stop criterion, Decision after an ambiguous result; document provenance/timing of any retrospective criteria.
- [ ] Limitations: assess data quality/confounds and record limits, or explicitly confirm none identified; the placeholder is not an assessment.
- [ ] Conclusions C01: fill Confidence.

### 260703_nbit_test_r5

[Open run record](../../experiment_data/260703_nbit_test_r5/260703_nbit_test_r5.md)

- [ ] Reconcile “immediately after FFz addition” in the rationale with “5min incubation prior to reading” in Protocols.
- [ ] Treat C06–C10 as references to C01–C05, not independent conclusions or replicate evidence.
- [ ] Clarify which claims remain bounded by the missing established Mag-system comparator.
- [ ] Success criteria: fill Primary outcome, Success threshold, Failure or stop criterion, Decision after an ambiguous result; document provenance/timing of any retrospective criteria.

### 260715_mag_test_r1_opaque

[Open run record](../../experiment_data/260715_mag_test_r1_opaque/260715_mag_test_r1_opaque.md)

- [ ] State the decision from the white opaque versus black clear-bottom comparison and specify which acquisition supports it; retain the companion-run provenance.
- [ ] Success criteria: fill Primary outcome, Success threshold, Failure or stop criterion, Decision after an ambiguous result; document provenance/timing of any retrospective criteria.
- [ ] Limitations: assess data quality/confounds and record limits, or explicitly confirm none identified; the placeholder is not an assessment.
- [ ] Conclusions C01: fill Confidence.
- [ ] Conclusions C02: fill Confidence.
- [ ] Conclusions C03: fill Confidence.

### 260721_mag_test_r2

[Open run record](../../experiment_data/260721_mag_test_r2/260721_mag_test_r2.md)

- [ ] Record a bounded conclusion about configuration comparison and the light-response time series; cite the relevant evidence.
- [ ] Success criteria: fill Primary outcome, Success threshold, Failure or stop criterion, Decision after an ambiguous result; document provenance/timing of any retrospective criteria.
- [ ] Conclusions: supply an evidence-linked CNN after review, or explicitly record an inconclusive/not-yet-analyzed outcome; do not fabricate a claim.
- [ ] Limitations: assess data quality/confounds and record limits, or explicitly confirm none identified; the placeholder is not an assessment.

### 260804_mag_test_r3

[Open run record](../../experiment_data/260804_mag_test_r3/260804_mag_test_r3.md)

- [ ] Supply C01 scientific confidence and clarify whether the BRET explanation is a hypothesis or a supported mechanism.
- [ ] For D01, confirm the recorded arbitrary configuration choice, its basis and actual date without converting it into an evidence-based selection.
- [ ] Replace X01’s run-name “Decision criterion” with the result that would inform a decision; keep the 260811 follow-up link/status.
- [ ] Verify the intended figure support for O01–O04; no new FNN links were assigned.
- [ ] Success criteria: fill Primary outcome, Success threshold, Failure or stop criterion, Decision after an ambiguous result; document provenance/timing of any retrospective criteria.
- [ ] Results O01: fill Source, Context.
- [ ] Results O02: fill Source, Context.
- [ ] Results O03: fill Source, Context.
- [ ] Results O04: fill Source, Context.
- [ ] Conclusions C01: fill Confidence.
- [ ] Decisions D01: fill Basis, Date.
- [ ] Next experiments X01: fill Comparison.

### 260811_mag_test_r4

[Open run record](../../experiment_data/260811_mag_test_r4/260811_mag_test_r4.md)

- [ ] Replace “Sizeable difference” with an operational comparison/window/criterion, or explicitly label the assessment qualitative.
- [ ] Specify how the last-hour OD600/shaking issue affects F02 normalization and the confidence/usable window of C01–C03.
- [ ] Complete the partially named alternative H02 only if useful; its Statement/Prediction/Weakening result remain a template, not an established hypothesis.
- [ ] Success criteria: fill Decision after an ambiguous result; document provenance/timing of any retrospective criteria.

### 260911_redmap_test_r1

[Open run record](../../experiment_data/260911_redmap_test_r1/260911_redmap_test_r1.md)

- [ ] For O02, supply the growth measurement source and context (strain identities, elapsed time, and OD600 instrument/scale).
- [ ] Clarify the light-independent signal versus light-responsive-functionality distinction when assessing H01.
- [ ] Specify the next-experiment decision criterion for X01; the comparison and measurement are already recorded.
- [ ] Limitations: assess data quality/confounds and record limits, or explicitly confirm none identified; the placeholder is not an assessment.
- [ ] Results O02: fill Source, Context.
- [ ] Next experiments X01: fill Decision criterion.

### 260917_redmap_test_r2

[Open run record](../../experiment_data/260917_redmap_test_r2/260917_redmap_test_r2.md)

- [ ] Identify affected replicates/conditions and the reproducibility criterion behind O01; retain its F03 citation.
- [ ] Supply a bounded inconclusive takeaway rather than implying the system failed biologically.
- [ ] For D01/X01, record the reason for rerunning and what was changed in 260922.
- [ ] Conclusions: supply an evidence-linked CNN after review, or explicitly record an inconclusive/not-yet-analyzed outcome; do not fabricate a claim.
- [ ] Limitations: assess data quality/confounds and record limits, or explicitly confirm none identified; the placeholder is not an assessment.
- [ ] Results O01: fill Context.
- [ ] Decisions D01: fill Decision, Basis.
- [ ] Next experiments X01: fill Question, Comparison, Measurement, Decision criterion.

### 260922_redmap_test_r3

[Open run record](../../experiment_data/260922_redmap_test_r3/260922_redmap_test_r3.md)

- [ ] For G01, supply the blocked decision and identify the specific missing configuration/comparison.
- [ ] Clarify D01/X01 as historical rerun planning versus future work: X01 currently names this same 260922 run.
- [ ] Specify the observation/comparison supporting the reported lack of light response and justify C01 confidence; avoid interpreting absent detectability as proof of no response.
- [ ] Limitations: assess data quality/confounds and record limits, or explicitly confirm none identified; the placeholder is not an assessment.
- [ ] Decisions D01: fill Decision, Basis.
- [ ] Next experiments X01: fill Question, Comparison, Measurement, Decision criterion.
- [ ] Knowledge gaps G01: fill Blocked decision.

### 260929_mag_test_r5

[Open run record](../../experiment_data/260929_mag_test_r5/260929_mag_test_r5.md)

- [ ] Confirm the purpose and actual run-specific differences from 260811; inherited master_config values are not a scientist-authored execution record.
- [ ] Document the current data-processing status and curate evidence/write results only when reviewed; do not copy prior conclusions.
- [ ] Success criteria: fill Primary outcome, Success threshold, Failure or stop criterion, Decision after an ambiguous result; document provenance/timing of any retrospective criteria.
- [ ] Goal: supply purpose, rationale, run-specific question and intended decision.
- [ ] Protocols: supply protocol reference/version and actual run execution/settings.
- [ ] Hypothesis: complete a testable HNN or explicitly document exploratory characterization; do not treat the blank template as a hypothesis.
- [ ] Conclusions: supply an evidence-linked CNN after review, or explicitly record an inconclusive/not-yet-analyzed outcome; do not fabricate a claim.
- [ ] Limitations: assess data quality/confounds and record limits, or explicitly confirm none identified; the placeholder is not an assessment.

### 260929_pbs_standard_r1

[Open run record](../../experiment_data/260929_pbs_standard_r1/260929_pbs_standard_r1.md)

- [ ] Document the actual purpose of the OD600/Parameter-1 series, preparation of its standards/dilutions, blank correction, measurement wavelength and replicate design.
- [ ] Define the calibration/parameter-response comparison and fit acceptance criterion; processed plots alone are not a scientific conclusion.
- [ ] Success criteria: fill Primary outcome, Success threshold, Failure or stop criterion, Decision after an ambiguous result; document provenance/timing of any retrospective criteria.
- [ ] Goal: supply purpose, rationale, run-specific question and intended decision.
- [ ] Protocols: supply protocol reference/version and actual run execution/settings.
- [ ] Hypothesis: complete a testable HNN or explicitly document exploratory characterization; do not treat the blank template as a hypothesis.
- [ ] Conclusions: supply an evidence-linked CNN after review, or explicitly record an inconclusive/not-yet-analyzed outcome; do not fabricate a claim.
- [ ] Limitations: assess data quality/confounds and record limits, or explicitly confirm none identified; the placeholder is not an assessment.

## Companion mirrors and downstream documents

Edit the canonical record only for the four 260515 companion acquisitions and the 260715 optoplate companion. Their mirror Markdown was not regenerated during this pass. Refresh mirrors/dossiers through the established workflow when appropriate; existing versioned family syntheses remain immutable and may describe the older record state.

## Verification and recovery

- All changed candidates passed structured entity extraction and introduced no new experiment-record validation issues.
- Inherited missing-source/legacy-map warnings remain; they are tracked below rather than silently repaired or hidden.
- Frontmatter, H2 section order, generated Plate setup, Condition plan and Curated evidence blocks are unchanged.
- Evidence manifests, curated SVGs, plate workbooks and normalized layouts are unchanged; hashes are checked separately after applying the consolidation.
- Pre-edit copies of all 22 run notes are retained at `experiment_data/.record_backups/20260929-consolidation/` (Git-ignored). Original Obsidian sources are also untouched. Restore only a specific note after checking for newer edits.
- No missing scientific observation, hypothesis, numerical threshold, confidence estimate or figure support was invented.

### Existing validation warnings

These are provenance/source-file availability issues, not claims that the curated snapshots are missing or scientifically invalid. Use the affected run's `evidence/manifest.yaml` and `evidence/legacy-map.yaml` to inspect exact paths. Confirm any replacement against the original source/hash; do not relink by filename similarity alone.

- [ ] `260515_nluc_test_r1`: missing-legacy-map-source × 13; missing-evidence-source × 5.
- [ ] `260528_nluc_test_r2`: missing-legacy-map-source × 12; missing-evidence-source × 4.
- [ ] `260602_nluc_test_r3`: missing-legacy-map-source × 18; missing-evidence-source × 6.
- [ ] `260609_nbit_test_r1`: missing-legacy-map-source × 9; missing-evidence-source × 4.
- [ ] `260617_nbit_test_r3`: missing-evidence-source × 3.
- [ ] `260630_nbit_test_r4`: missing-evidence-source × 1.
- [ ] `260703_nbit_test_r5`: missing-legacy-map-source × 24; missing-evidence-source × 8.
- [ ] `260715_mag_test_r1_opaque`: missing-legacy-map-source × 6; missing-evidence-source × 2.
- [ ] `260721_mag_test_r2`: missing-legacy-map-source × 6; missing-evidence-source × 2.
- [ ] `260804_mag_test_r3`: missing-evidence-source × 3.
- [ ] `260811_mag_test_r4`: missing-evidence-source × 2.

