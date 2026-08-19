---
type: experiment-family-synthesis
family_id: aqm-optowell-trial
record_role: generated-source-ledger
---

# AQM Optowell Trial — Family synthesis

> Stage 9 generated source ledger. It assembles existing run-level records and makes no new cross-run scientific claim. Use the preserved curated interpretation block for reviewed family-level reasoning.

## Scope

- **Family ID:** `aqm-optowell-trial`
- **Canonical records:** 3
- **Source rule:** Every statement below is copied from a linked canonical record.

## Run progression

### 2025-07-01 — [250701_aqm_optowell_trial_r1](../../../experiment_data/250701_aqm_optowell_trial_r1/250701_aqm_optowell_trial_r1.md)

- **Record title:** 250701 Optowell Trial – Sheets et al., 2020 Fig 1c (Rep1)
- **Goal:** Replicate Figure 1c from Sheets et al., 2020. Sheets et al., 2020 Fig 1C
- **Rationale:** Allows me to learn how to use OptoWell equipment while producing data that has already been published.
- **H01 — OptoCreVvd2 reproduces reference light inactivation:** The OptoCreVvd2 system will show a light-dependent reporter response with the same qualitative inactivation pattern reported in Sheets et al. Figure 1c.
- **Prediction:** Illuminated and non-illuminated OptoCreVvd2 conditions will separate in the direction expected from the reference figure.
- **Weakening result:** The light and dark conditions do not reproducibly separate, or their difference is opposite to the reference pattern.

### 2025-07-15 — [250715_aqm_optowell_trial_r2](../../../experiment_data/250715_aqm_optowell_trial_r2/250715_aqm_optowell_trial_r2.md)

- **Record title:** 250715 Optowell Trial – Sheets et al., 2020 Fig 1c (Rep2)
- **Goal:** Replicate Figure 1c from Sheets et al., 2020; improve upon 250701 experimental setup. Sheets et al., 2020 Fig 1C
- **Rationale:** Adding additional controls for better experimental setup to see if I can get the light inactivation as efficient as the reference figure: pBbSa-rfp is an IPTG-inducible RFP plasmid as a positive control, and pBbS5a-Cre is an IPTG-inducible Cre system as a Cre-cutting control.
- **H01 — Added controls isolate OptoCre light inactivation:** OptoCreVvd2 will retain the reference light-inactivation response when the IPTG-inducible RFP and constitutive Cre-cutting controls behave as expected.
- **Prediction:** The RFP control will respond to IPTG, the Cre control will demonstrate reporter cutting, and the OptoCreVvd2 conditions will show a distinct light-dependent response.
- **Weakening result:** The controls work but OptoCreVvd2 has no light-dependent separation, or failed controls leave the light effect uninterpretable.

### 2025-07-22 — [250722_aqm_optowell_trial_r3](../../../experiment_data/250722_aqm_optowell_trial_r3/250722_aqm_optowell_trial_r3.md)

- **Record title:** 250722 Optowell Trial – Sheets et al., 2020 Fig 1c (Rep3)
- **Goal:** Replicate Figure 1c from Sheets et al., 2020; improve upon 250701 experimental setup. Sheets et al., 2020 Fig 1C
- **Rationale:** Previous iteration had issues with the inducible RFP control, rerunning to see if it's a protocol issue or strain issue.
- **H01 — The inducible RFP control recovers on rerun:** The prior inducible-RFP control failure was run-specific rather than an intrinsic inability of the strain to respond to IPTG.
- **Prediction:** The rerun will restore a reproducible IPTG-dependent RFP increase, making the OptoCreVvd2 light comparison interpretable.
- **Weakening result:** The RFP control again fails to respond despite an otherwise successful run, favoring an inducer-, strain- or construct-specific problem.

## Source-linked conclusions

### C01 — Reviewed Stage 8 conclusion S01 ([250715_aqm_optowell_trial_r2](../../../experiment_data/250715_aqm_optowell_trial_r2/250715_aqm_optowell_trial_r2.md))

- **Status:** accepted
- **Claim:** Negative controls have higher background than uninduced pBbS5a-RFP condition.
- **Evidence:** [F01](../../../experiment_data/250715_aqm_optowell_trial_r2/evidence/F01.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S01

### C02 — Reviewed Stage 8 conclusion S02 ([250715_aqm_optowell_trial_r2](../../../experiment_data/250715_aqm_optowell_trial_r2/250715_aqm_optowell_trial_r2.md))

- **Status:** accepted
- **Claim:** pBbS5a-RFP reporter did not produced RFP as expected.
- **Evidence:** [F01](../../../experiment_data/250715_aqm_optowell_trial_r2/evidence/F01.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S02

### C01 — Reviewed Stage 8 conclusion S04 ([250722_aqm_optowell_trial_r3](../../../experiment_data/250722_aqm_optowell_trial_r3/250722_aqm_optowell_trial_r3.md))

- **Status:** accepted
- **Claim:** Differences in ORI between reporter and pBbS5a-RFP lead to differences in dynamic ranges between conditions.
- **Evidence:** [F01](../../../experiment_data/250722_aqm_optowell_trial_r3/evidence/F01.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S04

## Recorded observations

_None recorded across this family._

## Proposed next experiments

### X01 — Reviewed Stage 8 next experiment S02 ([250701_aqm_optowell_trial_r1](../../../experiment_data/250701_aqm_optowell_trial_r1/250701_aqm_optowell_trial_r1.md))

- **Status:** proposed
- **Question:** Needs improvement, but good for first run
- **Source review:** conclusion-review:S02

## Recorded knowledge gaps

_None recorded across this family._

## Recorded decisions

_None recorded across this family._

## Recorded ideas

### I01 — Reviewed Stage 8 interpretation S03 ([250715_aqm_optowell_trial_r2](../../../experiment_data/250715_aqm_optowell_trial_r2/250715_aqm_optowell_trial_r2.md))

- **Status:** reviewed-interpretation
- **Idea:** Shared IPTG stock might have been an issue, need to make my own stock.
- **Rationale:** IPTG stock used was shared stock, I should make my own stock for following experiments
- **Connection:** Evidence figures: —.
- **Source review:** conclusion-review:S03

### I01 — Reviewed Stage 8 interpretation S01 ([250722_aqm_optowell_trial_r3](../../../experiment_data/250722_aqm_optowell_trial_r3/250722_aqm_optowell_trial_r3.md))

- **Status:** reviewed-interpretation
- **Idea:** Noted through comparison with 250715 run.
- **Rationale:** Data looks the same as previous run, there seems to be an issue with the pBbS5a-rfp condition
- **Connection:** Evidence figures: [F01](../../../experiment_data/250722_aqm_optowell_trial_r3/evidence/F01.svg).
- **Source review:** conclusion-review:S01

## Run-level limitations

### [250722_aqm_optowell_trial_r3](../../../experiment_data/250722_aqm_optowell_trial_r3/250722_aqm_optowell_trial_r3.md)

### L01 — Reviewed Stage 8 limitation S02

- **Limitation:** Issue with experimental protocol led to improper condition preparation.
- **Source statement:** When conditions get diluted 1:100 for overnight growth, there is a dilution of the condition's RFP as well as no re- inoculation with IPTG for induction, essentially converting this into a 1µM condition
- **Evidence figures:** [F01](../../../experiment_data/250722_aqm_optowell_trial_r3/evidence/F01.svg)
- **Status:** reviewed
- **Source review:** conclusion-review:S02

### L02 — Reviewed Stage 8 limitation S03

- **Limitation:** Explains a difference between RFP expression between plasmids and thus why the raw value should not be directly compared.
- **Source statement:** The pBbS5a-rfp plasmid has a different origin of replication compared to our reporter (SC101 (~5 copies) v p15A
- **Evidence figures:** [F01](../../../experiment_data/250722_aqm_optowell_trial_r3/evidence/F01.svg)
- **Status:** reviewed
- **Source review:** conclusion-review:S03

## Curated family interpretation

<!-- family-synthesis:curated-interpretation:start -->

### FC01 — OptoCreVvd system was successfully induced using IPTG and showed a comparable difference between no-light and light-exposed conditions.

  - **Claim:*** Across the tested OptoCreVvd conditions, 100µM IPTG and blue light exposure showed a sizable difference in reporter cutting activity, thus showing the system was successfully used.
  - **Supports:** 250715:C01; 250715:C02; 250722:C01
  - **Evidence:** 250715:F01; 250722:F01
  - **Scope:** Tested OptoCreVvd construct and plate-reader protocol only.
  - ***Limitations:*** pBbS5a-RFP control could not be induced as an additional positive control for the experiments.
  - **Confidence:** high

<!-- family-synthesis:curated-interpretation:end -->
