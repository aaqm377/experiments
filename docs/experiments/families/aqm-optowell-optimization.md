---
type: experiment-family-synthesis
family_id: aqm-optowell-optimization
record_role: generated-source-ledger
---

# AQM Optowell Optimization — Family synthesis

> Stage 9 generated source ledger. It assembles existing run-level records and makes no new cross-run scientific claim. Use the preserved curated interpretation block for reviewed family-level reasoning.

## Scope

- **Family ID:** `aqm-optowell-optimization`
- **Canonical records:** 1
- **Source rule:** Every statement below is copied from a linked canonical record.

## Run progression

### 2025-09-09 — [250909_aqm_optowell_optimization_r1](../../../experiment_data/250909_aqm_optowell_optimization_r1/250909_aqm_optowell_optimization_r1.md)

- **Record title:** 250909 Optowell Trial – Optomization of Light Exposure Conditions
- **Goal:** Perform a dose response with light intensity with the OptoCreVvd2 system using the OptoWELL - Apollo system and compare Michael Sheets' data.
- **Rationale:** Sheets, et al. 202 and 2023 use an old optoWELL system with a standard intensity of 120µW/cm2 . The new OptoWELL systems (Apollo and Artemis) can go up to 100% intensity of 8 and 10 mW/cm2, respectively. This difference could potentially impact cell viability and, therefore system output effect.
- **H01 — OptoCre output has a usable light-intensity window:** The Apollo OptoWell light-intensity response will contain a usable range that drives OptoCreVvd2 output without the growth impairment expected at substantially higher intensity than the published system.
- **Prediction:** Reporter response will vary with intensity, while the highest tested intensities may reduce OD600 or fail to improve system output relative to lower intensities.
- **Weakening result:** Reporter output and growth are indistinguishable across intensities, or all intensities that alter output also compromise growth.

## Source-linked conclusions

_None recorded across this family._

## Recorded observations

_None recorded across this family._

## Proposed next experiments

_None recorded across this family._

## Recorded knowledge gaps

_None recorded across this family._

## Recorded decisions

_None recorded across this family._

## Recorded ideas

### I01 — Reviewed Stage 8 interpretation S02 ([250909_aqm_optowell_optimization_r1](../../../experiment_data/250909_aqm_optowell_optimization_r1/250909_aqm_optowell_optimization_r1.md))

- **Status:** reviewed-interpretation
- **Idea:** Can't conclude due to technical issues with readout.
- **Rationale:** Seems like 25% of blue light is enough for "full" induction (similar to 50% and 100%), but this level of induction seems to be between 0.3-0.5 of the positive control, a pattern that keeps showing up for the OptoCreVvd2 system
- **Connection:** Evidence figures: [F01](../../../experiment_data/250909_aqm_optowell_optimization_r1/evidence/F01.svg).
- **Source review:** conclusion-review:S02

## Run-level limitations

### [250909_aqm_optowell_optimization_r1](../../../experiment_data/250909_aqm_optowell_optimization_r1/250909_aqm_optowell_optimization_r1.md)

### L01 — Reviewed Stage 8 limitation S01

- **Limitation:** Some technical replicates show big deviations between the other ones for different conditions across the board
- **Source statement:** Some technical replicates show big deviations between the other ones for different conditions across the board
- **Evidence figures:** [F01](../../../experiment_data/250909_aqm_optowell_optimization_r1/evidence/F01.svg)
- **Status:** reviewed
- **Source review:** conclusion-review:S01

## Curated family interpretation

<!-- family-synthesis:curated-interpretation:start -->
### FC01 — OptoCreVvd system time-series could not be replicated due to poor-quality data.

  - **Claim:*** Experimental data gathered had noticeable differences between biological replicates and could not be used to conclude anything.
  - **Supports:** 250909:L01
  - **Evidence:** 250909:F01
  - **Scope:** Tested OptoCreVvd construct and plate-reader protocol only.
  - ***Limitations:*** Experiment ran once using technical replicates and contained massive deviations across conditions.
  - **Confidence:** high

<!-- family-synthesis:curated-interpretation:end -->
