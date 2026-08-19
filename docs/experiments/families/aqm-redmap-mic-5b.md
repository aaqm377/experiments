---
type: experiment-family-synthesis
family_id: aqm-redmap-mic-5b
record_role: generated-source-ledger
---

# AQM Redmap Mic 5B — Family synthesis

> Stage 9 generated source ledger. It assembles existing run-level records and makes no new cross-run scientific claim. Use the preserved curated interpretation block for reviewed family-level reasoning.

## Scope

- **Family ID:** `aqm-redmap-mic-5b`
- **Canonical records:** 3
- **Source rule:** Every statement below is copied from a linked canonical record.

## Run progression

### 2025-10-16 — [251016_aqm_redmap_mic_5b_r1](../../../experiment_data/251016_aqm_redmap_mic_5b_r1/251016_aqm_redmap_mic_5b_r1.md)

- **Record title:** 251016 OptoCre-REDMAP MIC Trial – Jafarbeglou et al., 2024 Fig 5b (Rep1)
- **Goal:** Replicate Figure 5b from Jafarbeglou et al., 2024; get some experience running MIC assays. Jafarbeglou et al., 2024 Figure 5 Chloramphenicol concentrations (µg/mL): 300, 150, 75, 37.5, 18.75, 9.375, 4.6875, 0
- **Rationale:** Replicating figure to get experience running MIC assays and get data for creating MIC plot script.
- **H01 — REDMAP activation shifts the chloramphenicol dose response:** OptoCre-REDMAP activation will produce a reproducible shift in growth across chloramphenicol concentrations consistent with Jafarbeglou et al. Figure 5b.
- **Prediction:** Activated and control conditions will form distinguishable chloramphenicol dose-response curves rather than one overlapping curve.
- **Weakening result:** The dose-response curves overlap across activation states or do not show a coherent antibiotic-concentration response.

### 2025-10-23 — [251023_aqm_redmap_mic_5b_r2](../../../experiment_data/251023_aqm_redmap_mic_5b_r2/251023_aqm_redmap_mic_5b_r2.md)

- **Record title:** 251023 OptoCre-REDMAP MIC Trial – Jafarbeglou et al., 2024 Fig 5b
- **Goal:** Replicate Figure 5b from Jafarbeglou et al., 2024; running experiment again using Optoplate 96 to see if data can look better. Jafarbeglou et al., 2024 Figure 5 Chloramphenicol concentrations (µg/mL): 300, 150, 75, 37.5, 18.75, 9.375, 4.6875, 0
- **Rationale:** Data did not properly replicate known data, trying again under Fereshteh to see if we can more closely replicate her data.
- **H01 — OptoPlate 96 improves REDMAP MIC replication:** Running the REDMAP MIC assay on the OptoPlate 96 will yield an activation-dependent chloramphenicol response closer to the published Figure 5b pattern than the 251016 setup.
- **Prediction:** The activated and control dose-response curves will separate more consistently across chloramphenicol concentrations than in the prior run.
- **Weakening result:** The OptoPlate 96 run remains inconsistent with the reference or offers no clearer activation-dependent separation than 251016.

### 2025-10-30 — [251030_aqm_redmap_mic_5b_r3](../../../experiment_data/251030_aqm_redmap_mic_5b_r3/251030_aqm_redmap_mic_5b_r3.md)

- **Record title:** 251030 OptoCre-REDMAP MIC Trial – Jafarbeglou et al., 2024 Fig 5b
- **Goal:** Replicate Figure 5b from Jafarbeglou et al., 2024; running experiment again using original plasmid (confirmed PCB) as well as additional strains. Jafarbeglou et al., 2024 Figure 5 Chloramphenicol concentrations (µg/mL): 300, 150, 75, 37.5, 18.75, 9.375, 4.6875, 0
- **Rationale:** Data did not properly replicate known data, trying again under Fereshteh to see if we can more closely replicate her data.
- **H01 — Confirmed PCB plasmid restores the REDMAP MIC phenotype:** Using the original confirmed-PCB plasmid will recover the expected activation-dependent chloramphenicol response, while the additional strains will reveal whether the response is construct-specific.
- **Prediction:** The confirmed-PCB strain will show the clearest separation between activated and control MIC curves; strains lacking the functional system will not reproduce that separation.
- **Weakening result:** The confirmed-PCB plasmid does not restore the response or all strains change similarly regardless of REDMAP configuration.

## Source-linked conclusions

### C01 — Reviewed Stage 8 conclusion S01 ([251016_aqm_redmap_mic_5b_r1](../../../experiment_data/251016_aqm_redmap_mic_5b_r1/251016_aqm_redmap_mic_5b_r1.md))

- **Status:** accepted
- **Claim:** General trend for controls seemed to work, but REDMAP system showed no effect on antibiotic resistance.
- **Evidence:** [F01](../../../experiment_data/251016_aqm_redmap_mic_5b_r1/evidence/F01.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S01

### C01 — Reviewed Stage 8 conclusion S01 ([251023_aqm_redmap_mic_5b_r2](../../../experiment_data/251023_aqm_redmap_mic_5b_r2/251023_aqm_redmap_mic_5b_r2.md))

- **Status:** accepted
- **Claim:** Removal of antibiotic selection (amp, kan) lowered the overall OD600 for all conditions.
- **Evidence:** [F01](../../../experiment_data/251023_aqm_redmap_mic_5b_r2/evidence/F01.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S01

### C02 — Reviewed Stage 8 conclusion S02 ([251023_aqm_redmap_mic_5b_r2](../../../experiment_data/251023_aqm_redmap_mic_5b_r2/251023_aqm_redmap_mic_5b_r2.md))

- **Status:** accepted
- **Claim:** pBbS5a-Cre still generating higher abx resistance than expected even at 20µM induction (from 100µM).
- **Evidence:** [F01](../../../experiment_data/251023_aqm_redmap_mic_5b_r2/evidence/F01.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S02

### C03 — Reviewed Stage 8 conclusion S03 ([251023_aqm_redmap_mic_5b_r2](../../../experiment_data/251023_aqm_redmap_mic_5b_r2/251023_aqm_redmap_mic_5b_r2.md))

- **Status:** accepted
- **Claim:** REDMAP system still not activating in the presence of red light even using Optoplate 96.
- **Evidence:** [F01](../../../experiment_data/251023_aqm_redmap_mic_5b_r2/evidence/F01.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S03

### C01 — Reviewed Stage 8 conclusion S01 ([251030_aqm_redmap_mic_5b_r3](../../../experiment_data/251030_aqm_redmap_mic_5b_r3/251030_aqm_redmap_mic_5b_r3.md))

- **Status:** accepted
- **Claim:** Experimental conditions showed expected results.
- **Evidence:** [F01](../../../experiment_data/251030_aqm_redmap_mic_5b_r3/evidence/F01.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S01

## Recorded observations

_None recorded across this family._

## Proposed next experiments

### X01 — Reviewed Stage 8 next experiment S06 ([251016_aqm_redmap_mic_5b_r1](../../../experiment_data/251016_aqm_redmap_mic_5b_r1/251016_aqm_redmap_mic_5b_r1.md))

- **Status:** proposed
- **Question:** Repeating experiment using Optoplate 96 to make sure there isn't an issue with the light acivation between the OptoWELL 24 and the Optoplate 96
- **Source review:** conclusion-review:S06

### X01 — Reviewed Stage 8 next experiment S04 ([251023_aqm_redmap_mic_5b_r2](../../../experiment_data/251023_aqm_redmap_mic_5b_r2/251023_aqm_redmap_mic_5b_r2.md))

- **Status:** proposed
- **Question:** Sequencing plasmids to see if there's an issue with the plasmids I have; repeating experiment with Fereshteh's plasmid to make sure system works
- **Source review:** conclusion-review:S04

## Recorded knowledge gaps

_None recorded across this family._

## Recorded decisions

_None recorded across this family._

## Recorded ideas

### I01 — Reviewed Stage 8 interpretation S02 ([251016_aqm_redmap_mic_5b_r1](../../../experiment_data/251016_aqm_redmap_mic_5b_r1/251016_aqm_redmap_mic_5b_r1.md))

- **Status:** reviewed-interpretation
- **Idea:** Assuming issue with chloramphenicol.
- **Rationale:** Seems like there could have been an issue with chloramphenicol concentrations as 25µg/mL is the working concentration but we don't see a substantial effect on MG unless above 50µg/mL
- **Connection:** Evidence figures: [F01](../../../experiment_data/251016_aqm_redmap_mic_5b_r1/evidence/F01.svg).
- **Source review:** conclusion-review:S02

### I02 — Reviewed Stage 8 interpretation S03 ([251016_aqm_redmap_mic_5b_r1](../../../experiment_data/251016_aqm_redmap_mic_5b_r1/251016_aqm_redmap_mic_5b_r1.md))

- **Status:** reviewed-interpretation
- **Idea:** Relative to known data from Fereshteh's paper figure 5b.
- **Rationale:** Positiv control seemed to be VERY efficient at inducing antibiotic resistance, but resistance should not work at the higher concentrations
- **Connection:** Evidence figures: [F01](../../../experiment_data/251016_aqm_redmap_mic_5b_r1/evidence/F01.svg).
- **Source review:** conclusion-review:S03

### I03 — Reviewed Stage 8 interpretation S05 ([251016_aqm_redmap_mic_5b_r1](../../../experiment_data/251016_aqm_redmap_mic_5b_r1/251016_aqm_redmap_mic_5b_r1.md))

- **Status:** reviewed-interpretation
- **Idea:** Potential technical error.
- **Rationale:** Big deviation due to some wells not receiving as much or any colonies from pipetting errors using multichannel pipette
- **Connection:** Evidence figures: [F01](../../../experiment_data/251016_aqm_redmap_mic_5b_r1/evidence/F01.svg).
- **Source review:** conclusion-review:S05

### I01 — Reviewed Stage 8 interpretation S02 ([251030_aqm_redmap_mic_5b_r3](../../../experiment_data/251030_aqm_redmap_mic_5b_r3/251030_aqm_redmap_mic_5b_r3.md))

- **Status:** reviewed-interpretation
- **Idea:** Positive control does not behave as published.
- **Rationale:** There seems to be additional leakage from the reporter plasmid, since there's uninduced cmR at lower cm concentrations for all conditions with the reporter and higher resistance even at the higher concentrations in the induced strains
- **Connection:** Evidence figures: [F01](../../../experiment_data/251030_aqm_redmap_mic_5b_r3/evidence/F01.svg).
- **Source review:** conclusion-review:S02

## Run-level limitations

### [251016_aqm_redmap_mic_5b_r1](../../../experiment_data/251016_aqm_redmap_mic_5b_r1/251016_aqm_redmap_mic_5b_r1.md)

### L01 — Reviewed Stage 8 limitation S04

- **Limitation:** Fereshteh commented.
- **Source statement:** Ferestheh used 20µM IPTG instead of 100µM IPTG due to pBbS5a-Cre being leaky with current promoter
- **Evidence figures:** [F01](../../../experiment_data/251016_aqm_redmap_mic_5b_r1/evidence/F01.svg)
- **Status:** reviewed
- **Source review:** conclusion-review:S04

## Curated family interpretation

<!-- family-synthesis:curated-interpretation:start -->

### FC01 — REDMAP MIC assay was properly emulated.

  - **Claim:*** Managed to reproduce figure 5b from Jafarbeglou et al., 2024.
  - **Supports:** 251030:C01
  - **Evidence:** 251030:F01
  - **Scope:** Comparing OD600 upon chloramphenicol addition using MIC assay.
  - ***Limitations:*** None.
  - **Confidence:** high

<!-- family-synthesis:curated-interpretation:end -->
