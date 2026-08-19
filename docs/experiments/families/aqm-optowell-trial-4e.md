---
type: experiment-family-synthesis
family_id: aqm-optowell-trial-4e
record_role: generated-source-ledger
---

# AQM Optowell Trial 4E — Family synthesis

> Stage 9 generated source ledger. It assembles existing run-level records and makes no new cross-run scientific claim. Use the preserved curated interpretation block for reviewed family-level reasoning.

## Scope

- **Family ID:** `aqm-optowell-trial-4e`
- **Canonical records:** 1
- **Source rule:** Every statement below is copied from a linked canonical record.

## Run progression

### 2025-09-03 — [250903_aqm_optowell_trial_4e_r1](../../../experiment_data/250903_aqm_optowell_trial_4e_r1/250903_aqm_optowell_trial_4e_r1.md)

- **Record title:** 250903 Optowell Trial – Sheets et al., 2020 Fig 4e (Rep1)
- **Goal:** Replicate Figure 4e from Sheets et al., 2020.
- **Rationale:** Go back to the OptoCreVvd2 system and get exposure to time series experiments with optogenetic systems.
- **H01 — OptoCreVvd2 reproduces the Figure 4e time-series response:** OptoCreVvd2 will produce a time-dependent, light-regulated reporter trajectory with the qualitative behavior reported in Sheets et al. Figure 4e.
- **Prediction:** Illuminated and control trajectories will diverge over time in the reference direction rather than remaining overlapping.
- **Weakening result:** The trajectories do not reproducibly separate over time or separate in the opposite direction.

## Source-linked conclusions

_None recorded across this family._

## Recorded observations

_None recorded across this family._

## Proposed next experiments

### X01 — Reviewed Stage 8 next experiment S02 ([250903_aqm_optowell_trial_4e_r1](../../../experiment_data/250903_aqm_optowell_trial_4e_r1/250903_aqm_optowell_trial_4e_r1.md))

- **Status:** proposed
- **Question:** Apollo is a different system than the one Michael Sheets was using for his experiments, I should do a light dose response curve to figure out whether intensity is affecting the cell viability (and therefore dose response) via temperature any differently than the system he was using
- **Source review:** conclusion-review:S02

### X02 — Reviewed Stage 8 next experiment S03 ([250903_aqm_optowell_trial_4e_r1](../../../experiment_data/250903_aqm_optowell_trial_4e_r1/250903_aqm_optowell_trial_4e_r1.md))

- **Status:** proposed
- **Question:** Test out for 3 conditions (experimental, negative, positive): 0%, 25%, 50%, 75%, 100%
- **Source review:** conclusion-review:S03

### X03 — Reviewed Stage 8 next experiment S04 ([250903_aqm_optowell_trial_4e_r1](../../../experiment_data/250903_aqm_optowell_trial_4e_r1/250903_aqm_optowell_trial_4e_r1.md))

- **Status:** proposed
- **Question:** Use the Breathe-Easy film when the plate is in the Apollo/Artemis to make sure that there is no greenhouse effect in each well during light exposure, then switch to OptoClear film during readout
- **Source review:** conclusion-review:S04

### X04 — Reviewed Stage 8 next experiment S07 ([250903_aqm_optowell_trial_4e_r1](../../../experiment_data/250903_aqm_optowell_trial_4e_r1/250903_aqm_optowell_trial_4e_r1.md))

- **Status:** proposed
- **Question:** Next experiment will use 0%, 10%, 25%, 50%, 100%
- **Source review:** conclusion-review:S07

## Recorded knowledge gaps

_None recorded across this family._

## Recorded decisions

_None recorded across this family._

## Recorded ideas

_None recorded across this family._

## Run-level limitations

### [250903_aqm_optowell_trial_4e_r1](../../../experiment_data/250903_aqm_optowell_trial_4e_r1/250903_aqm_optowell_trial_4e_r1.md)

### L01 — Reviewed Stage 8 limitation S01

- **Limitation:** OD600 for top row of plate grew fine, but not the second or third rows
- **Source statement:** OD600 for top row of plate grew fine, but not the second or third rows
- **Evidence figures:** [F01](../../../experiment_data/250903_aqm_optowell_trial_4e_r1/evidence/F01.svg), [F02](../../../experiment_data/250903_aqm_optowell_trial_4e_r1/evidence/F02.svg)
- **Status:** reviewed
- **Source review:** conclusion-review:S01

### L02 — Reviewed Stage 8 limitation S05

- **Limitation:** Michael used 120µW/cm2 for his exposure conditions, meanwhile Apollo and Artemis at 100% can reach 8 mW/cm2
- **Source statement:** Michael used 120µW/cm2 for his exposure conditions, meanwhile Apollo and Artemis at 100% can reach 8 mW/cm2
- **Evidence figures:** —
- **Status:** reviewed
- **Source review:** conclusion-review:S05

## Curated family interpretation

<!-- family-synthesis:curated-interpretation:start -->

### FC01 — OptoCreVvd system time-series could not be replicated due to poor-quality data.

  - **Claim:*** Experimental data gathered had noticeable differences between biological replicates and could not be used to conclude anything.
  - **Supports:** 250903:L01
  - **Evidence:** 250903:F01, 250903:F02
  - **Scope:** Tested OptoCreVvd construct and plate-reader protocol only.
  - ***Limitations:*** Experiment ran once using 3 biological replicates, with 2/3 replicates not growing.
  - **Confidence:** high

<!-- family-synthesis:curated-interpretation:end -->
