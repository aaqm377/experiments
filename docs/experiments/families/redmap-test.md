---
type: experiment-family-synthesis
family_id: redmap-test
record_role: generated-source-ledger
---

# Redmap Test — Family synthesis

> Stage 9 generated source ledger. It assembles existing run-level records and makes no new cross-run scientific claim. Use the preserved curated interpretation block for reviewed family-level reasoning.

## Scope

- **Family ID:** `redmap-test`
- **Canonical records:** 2
- **Source rule:** Every statement below is copied from a linked canonical record.

## Run progression

### 2026-09-11 — [260911_redmap_test_r1](../../../experiment_data/260911_redmap_test_r1/260911_redmap_test_r1.md)

- **Record title:** 260911 Redmap Test — Replicate 1
- **Goal:** _Verify the functionality and kinetics of the NanoBiT-REDMAP system in various configurations upon red light exposure to compare against NanoBiT-PKA and NanoBiT-Mag systems._
- **Rationale:** _Before the NanoBiT-REDMAP system can be used for time-series experiments, the system needs to be verified against background levels as well as mixed systems containing the REDMAP parts to ensure binding-specific luminescence._
- **H01 — _Both NanoBiT-REDMAP configurations produce a significant signal_:** _Addition of red light will induce REDMAP binding for both configurations, leading both systems to produce similar levels of luminescence above background relative to mixed REDMAP/PKA conditions._
- **Prediction:** _Both NanoBiT-REDMAP systems will be functional and produce similar results above background relative to mixed REDMAP/PKA conditions._
- **Weakening result:** _Either one or both NanoBiT-REDMAP systems will fail to produce a significant signal upon red light exposure above background._

### 2026-09-17 — [260917_redmap_test_r2](../../../experiment_data/260917_redmap_test_r2/260917_redmap_test_r2.md)

- **Record title:** 260917 Redmap Test — Replicate 2
- **Goal:** _Not recorded._
- **Rationale:** _Not recorded._
- **H01 — NanoBiT-REDMAP is responsive to repeated light exposures:** The NanoBiT-REDMAP system shows a response to red light upon repeated exposures during a time course experiment.
- **Prediction:** The NanoBiT-REDMAP system will produce a signal after eacg red light exposure significantly higher than background and the non-exposed conditions.
- **Weakening result:** The NanoBiT-REDMAP system is not differentiable from the dark condition or background.

## Source-linked conclusions

### C01 — Addition of LgBiT-Fhy1-PCB and/or PKA system impacted cell growth ([260911_redmap_test_r1](../../../experiment_data/260911_redmap_test_r1/260911_redmap_test_r1.md))

- **Status:** reviewed
- **Claim:** Strains containing NanoBiT-PKA system had slightly impacted growth, while those containing LgBiT-Fhy1-PCB with either SmBiT-PRKACA or ∆PhyA-SmBiT had an even greater impact
- **Evidence:** [F01](../../../experiment_data/260911_redmap_test_r1/evidence/F01.svg)
- **Confidence:** high

### C02 — LgBiT-FHY1 produces a signal independent of red light exposure ([260911_redmap_test_r1](../../../experiment_data/260911_redmap_test_r1/260911_redmap_test_r1.md))

- **Status:** reviewed
- **Claim:** LgBiT-FHY1-PCB / ∆PhyA-SmBiT NanoBiT-REDMAP configuration produced a signal independent of red light exposure, while ∆PhyA-LgBiT-PCB / SmBiT-FHY1 configuration appears to be nonfunctional
- **Evidence:** [F02](../../../experiment_data/260911_redmap_test_r1/evidence/F02.svg), [F03](../../../experiment_data/260911_redmap_test_r1/evidence/F03.svg); H01 is validated by the production of at least one functional NanoBiT-REDMAP system
- **Confidence:** high

## Recorded observations

_None recorded across this family._

## Proposed next experiments

### X01 — NanoBiT-REDMAP Repeated Light Exposure Assay ([260911_redmap_test_r1](../../../experiment_data/260911_redmap_test_r1/260911_redmap_test_r1.md))

- **Status:** reviewed
- **Question:** Does the working NanoBiT-REDMAP system show differences in activity upon repeated light exposure during a 4-hour period?
- **Comparison:** Compare timeseries signal between dark and 660nm light conditions
- **Measurement:** Luminescence

## Recorded knowledge gaps

_None recorded across this family._

## Recorded decisions

_None recorded across this family._

## Recorded ideas

_None recorded across this family._

## Run-level limitations

_None recorded across this family._

## Curated family interpretation

<!-- family-synthesis:curated-interpretation:start -->

_Add a family-level interpretation here. Cite the supporting run, structured entry, and FNN figure; distinguish evidence from inference._

<!-- family-synthesis:curated-interpretation:end -->
