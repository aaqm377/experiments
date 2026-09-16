---
type: experiment-family-synthesis
family_id: mcherry-rep-test
record_role: generated-source-ledger
---

# Mcherry Rep Test — Family synthesis

> Stage 9 generated source ledger. It assembles existing run-level records and makes no new cross-run scientific claim. Use the preserved curated interpretation block for reviewed family-level reasoning.

## Scope

- **Family ID:** `mcherry-rep-test`
- **Canonical records:** 1
- **Source rule:** Every statement below is copied from a linked canonical record.

## Run progression

### 2026-04-16 — [260416_mCherry_rep_test_r1](../../../experiment_data/260416_mCherry_rep_test_r1/260416_mCherry_rep_test_r1.md)

- **Record title:** 260416 pBbAW4k-loxP_mCherry Reporter Test (Rep1)
- **Goal:** Perform an inducer dose response assay with the new mCherry cut reporter to compare against the previous cut reporter made by Fereshteh (includes PCB).
- **Rationale:** New cut reporter was made by removing the additional loxP and double terminator from the cut RFP reporter and the uncut mCherry reporter, before using in experiments we have to make sure it's a comparable positive control to the previous cut mCherry reporter that was obtained by cutting the uncut mCherry reporter containing PCB using Cre recombinase.
- **H01 — The simplified cut mCherry reporter is a comparable control:** The newly simplified cut mCherry reporter will provide a positive-control response comparable to the prior PCB-containing cut reporter across the inducer dose assay.
- **Prediction:** The new and prior cut reporters will show the same qualitative dose-response ordering and similar separation from uncut controls.
- **Weakening result:** The simplified reporter loses the expected positive-control response or behaves qualitatively differently from the prior reporter.

## Source-linked conclusions

### C01 — pBbAW4k-loxP_mCherry construct produces RFP signal as expected. ([260416_mCherry_rep_test_r1](../../../experiment_data/260416_mCherry_rep_test_r1/260416_mCherry_rep_test_r1.md))

- **Status:** accepted
- **Claim:** Construct produced higher signal than standard cut reporter condition.
- **Evidence:** [F01](../../../experiment_data/260416_mCherry_rep_test_r1/evidence/F01.svg)
- **Confidence:** high

## Recorded observations

_None recorded across this family._

## Proposed next experiments

_None recorded across this family._

## Recorded knowledge gaps

_None recorded across this family._

## Recorded decisions

_None recorded across this family._

## Recorded ideas

### I01 — Reviewed Stage 8 interpretation S01 ([260416_mCherry_rep_test_r1](../../../experiment_data/260416_mCherry_rep_test_r1/260416_mCherry_rep_test_r1.md))

- **Status:** reviewed-interpretation
- **Idea:** Assumption regarding the PCB production.
- **Rationale:** Conditions: MG, pBbAW4k-loxP_TT_loxP_mCherry, pBbAW4k-loxP_mCherry, pBbAW4k-loxP_mCherry_PCB New cut reporter has a stronger signal that the PCB variant, likely due to minimized strained from lack of PCB production
- **Connection:** Evidence figures: [F01](../../../experiment_data/260416_mCherry_rep_test_r1/evidence/F01.svg).
- **Source review:** conclusion-review:S01

## Run-level limitations

_None recorded across this family._

## Curated family interpretation

<!-- family-synthesis:curated-interpretation:start -->

### FC01 — pBbAW4k-loxP_mCherry construct produces RFP signal as expected.

- **Claim:** Construct produced higher signal than standard cut reporter condition.
- **Supports:** 260416:C01
- **Evidence:** 260416:F01
- **Scope:** Comparing mCherry production between the previous cut reporter and the newly made construct in the plate reader.
- ***Limitations:*** The previous construct contains PCB, which could impact the mCherry production in the strain.
- **Confidence:** high


<!-- family-synthesis:curated-interpretation:end -->
