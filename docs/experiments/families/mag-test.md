---
type: experiment-family-synthesis
family_id: mag-test
record_role: generated-source-ledger
---

# Mag Test — Family synthesis

> Stage 9 generated source ledger. It assembles existing run-level records and makes no new cross-run scientific claim. Use the preserved curated interpretation block for reviewed family-level reasoning.

## Scope

- **Family ID:** `mag-test`
- **Canonical records:** 10
- **Source rule:** Every statement below is copied from a linked canonical record.

## Run progression

### 2026-07-15 — [260715_mag_test_r1_opaque](../../../experiment_data/260715_mag_test_r1_opaque/260715_mag_test_r1_opaque.md)

- **Record title:** 260715 Mag System Readout Testing (Rep1)
- **Goal:** **Objective (original wording):** Both combinations of LgBiT/SmBiT and pMagFast1/nMagHigh1 under J23106 promoter have been cloned, we have to test which combination works better as well as optimize the light exposure aspect of the protocol when working with the NanoBiT system. **Rationale:** While the NanoLuc and PKA NanoBiT systems were tested in our lab, the protocol for luminescence readout still needs to be optimized for the Mag system since this one requires light exposure before and during the readout process. This means plate choice (white opaque vs black clear-bottom 96w plates) and timing of luminescence readout is crucial to generate as much data as possible regarding the binding kinetics of our POIs.
- **Rationale:** See [Goal](#goal), **Rationale**, for the consolidated purpose and run-specific reasoning.
- **H01 — Blue light drives Mag-dependent NanoBiT complementation:** At least one LgBiT/SmBiT-pMagFast1/nMagHigh1 orientation will produce a larger 460-nm-light-dependent luminescence response than its dark control with a usable kinetic range.
- **Prediction:** One fusion orientation will show reproducible light-versus-dark separation and interpretable time-dependent signal on at least one tested plate type.
- **Weakening result:** Neither orientation separates light from dark, or plate/readout effects prevent the Mag-dependent response from being resolved.

### 2026-07-21 — [260721_mag_test_r2](../../../experiment_data/260721_mag_test_r2/260721_mag_test_r2.md)

- **Record title:** 260721 Mag System Readout Testing (Rep2)
- **Goal:** **Objective (original wording):** Both combinations of LgBiT/SmBiT and pMagFast1/nMagHigh1 under J23106 promoter have been cloned, we have to test which combination works better as well as optimize the light exposure aspect of the protocol when working with the NanoBiT system. **Rationale:** Using a black clear-bottom 96w plate, perform a time-series experiment to test Mag induction using 460nm light.
- **Rationale:** See [Goal](#goal), **Rationale**, for the consolidated purpose and run-specific reasoning.
- **H01 — Mag NanoBiT activation is resolvable on a black clear-bottom plate:** A black clear-bottom 96-well plate will support detection of increased NanoBiT luminescence after 460-nm illumination of the Mag fusion system relative to dark controls.
- **Prediction:** Illuminated Mag conditions will develop a reproducible time-series separation from matched non-illuminated conditions.
- **Weakening result:** Light and dark Mag trajectories remain overlapping, BRET can lead the non-illuminated condition to bind and lead to a positive feedback chain producing signal in the long term, or plate background prevents a usable comparison.

### 2026-08-04 — [260804_mag_test_r3](../../../experiment_data/260804_mag_test_r3/260804_mag_test_r3.md)

- **Record title:** 260804 Mag Test — Replicate 3
- **Goal:** **Objective (original wording):** Both combinations of LgBiT/SmBiT and pMagFast1/nMagHigh1 under J23106 promoter have been cloned, we have to test which combination works better as well as optimize the light exposure aspect of the protocol when working with the NanoBiT system. **Rationale:** Using a black clear-bottom 96w plate, perform a time-series experiment to test Mag induction using 460nm light. By adding FFz after light exposure, we avoid potential BRET in the no-light conditions leading to false Mag binding and thus signal production. This should allow us to see the true effect of blue light on the Mag system as well as BRET after long-term readout.
- **Rationale:** See [Goal](#goal), **Rationale**, for the consolidated purpose and run-specific reasoning.
- **H01 — Post-exposure FFz reveals the true short-term Mag light response:** Adding FFz after 460-nm exposure will reduce spurious dark-condition luminescence attributed to BRET while preserving a larger and more persistent light-dependent Mag NanoBiT response.
- **Prediction:** The post-exposure-substrate workflow will show lower dark/background signal and clearer separation of illuminated Mag conditions immediately after exposure, with BRET leading to both dark and light conditions to achieve similar long-term signal.
- **Weakening result:** Dark-condition signal remains high, light-dark separation does not improve, or delayed substrate addition also removes the illuminated response.

### 2026-08-11 — [260811_mag_test_r4](../../../experiment_data/260811_mag_test_r4/260811_mag_test_r4.md)

- **Record title:** 260811 Mag Test — Replicate 4
- **Goal:** **Objective (original wording):** Verifying whether the NanoBiT-Mag system can be used to quantify the binding kinetics of the Mag system using 460nm light. - **Primary research question:** _Does additional blue light restore enzymatic activity of the NanoBiT-Mag system during a time-series readout?_ **Rationale:** By exposing our conditions to blue light once an hour, we expect to see an uptick in enzymatic activity as the Mag system re-associates and returns to a high level of functional NanoBiT enzymes.
- **Rationale:** See [Goal](#goal), **Rationale**, for the consolidated purpose and run-specific reasoning.
- **H01 — _Intermittent light exposure to NanoBiT-Mag system restores light-induced enzyme activity_:** _Intermittent light exposure to NanoBiT-Mag system restores light-induced enzyme activity relative to no-light condition._
- **Prediction:** _Exposing the NanoBiT-Mag system to blue light during the time-series readout will restore enzymatic activity to a level similar to the nanoBIT-PKA system that is above the long-term signal for the no-light NanoBiT-Mag condition._
- **Weakening result:** _Exposing the NanoBiT-Mag system to additional blue light does not show a sizable difference in enzymatic activity relative to the no-light condition._

### 2026-09-29 — [260929_mag_test_r5](../../../experiment_data/260929_mag_test_r5/260929_mag_test_r5.md)

- **Record title:** 260929 Mag Test — Replicate 5
- **Goal:** _Not recorded._
- **Rationale:** _Not recorded._
- **H01:** _Not recorded._

### 2026-10-12 — [261012_mag_test_r6](../../../experiment_data/261012_mag_test_r6/261012_mag_test_r6.md)

- **Record title:** 261012 Mag Test — Replicate 6
- **Goal:** _Not recorded._
- **Rationale:** _Not recorded._
- **H01:** _Not recorded._

### 2026-10-24 — [261024_mag_test_r7](../../../experiment_data/261024_mag_test_r7/261024_mag_test_r7.md)

- **Record title:** 261024 Mag Test — Replicate 7
- **Goal:** _Not recorded._
- **Rationale:** _Not recorded._
- **H01:** _Not recorded._

### 2026-11-04 — [261104_mag_test_r8](../../../experiment_data/261104_mag_test_r8/261104_mag_test_r8.md)

- **Record title:** 261104 Mag Test — Replicate 8
- **Goal:** _Not recorded._
- **Rationale:** _Not recorded._
- **H01:** _Not recorded._

### 2026-11-09 — [261109_mag_test_r9](../../../experiment_data/261109_mag_test_r9/261109_mag_test_r9.md)

- **Record title:** 261109 Mag Test — Replicate 9
- **Goal:** _Not recorded._
- **Rationale:** _Not recorded._
- **H01:** _Not recorded._

### 2026-11-11 — [261111_mag_test_r10](../../../experiment_data/261111_mag_test_r10/261111_mag_test_r10.md)

- **Record title:** 261111 Mag Test — Replicate 10
- **Goal:** _Not recorded._
- **Rationale:** _Not recorded._
- **H01:** _Not recorded._

## Source-linked conclusions

### C01 — Reviewed Stage 8 conclusion S01 ([260715_mag_test_r1_opaque](../../../experiment_data/260715_mag_test_r1_opaque/260715_mag_test_r1_opaque.md))

- **Status:** accepted
- **Claim:** Comparing the raw luminescence between the two plate readouts, there is a ~80% drop-off in signal when reading luminescence using a black clear-bottom 96w plate due to signal being absorbed by the black material.
- **Evidence:** [F01](../../../experiment_data/260715_mag_test_r1_opaque/evidence/F01.svg), [F02](../../../experiment_data/260715_mag_test_r1_opaque/evidence/F02.svg)
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S01
- **Review state:** reviewed

### C02 — Reviewed Stage 8 conclusion S02 ([260715_mag_test_r1_opaque](../../../experiment_data/260715_mag_test_r1_opaque/260715_mag_test_r1_opaque.md))

- **Status:** accepted
- **Claim:** Signal has a large enough dynamic range when using black optoplate to allow for signal processing.
- **Evidence:** [F01](../../../experiment_data/260715_mag_test_r1_opaque/evidence/F01.svg), [F02](../../../experiment_data/260715_mag_test_r1_opaque/evidence/F02.svg)
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S02
- **Review state:** reviewed

### C03 — Reviewed Stage 8 conclusion S03 ([260715_mag_test_r1_opaque](../../../experiment_data/260715_mag_test_r1_opaque/260715_mag_test_r1_opaque.md))

- **Status:** accepted
- **Claim:** The Mag system in either configuration did not induce a change in luciferase activity when measured as a snapshot.
- **Evidence:** [F01](../../../experiment_data/260715_mag_test_r1_opaque/evidence/F01.svg), [F02](../../../experiment_data/260715_mag_test_r1_opaque/evidence/F02.svg)
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S03
- **Review state:** reviewed

### C01 — Possible NanoBiT-driven false Mag signal ([260804_mag_test_r3](../../../experiment_data/260804_mag_test_r3/260804_mag_test_r3.md))

- **Status:** recorded
- **Claim:** The NanoBiT luminescence seems to affect Mag binding and leading to false signal
- **Evidence:** O02; [F02](../../../experiment_data/260804_mag_test_r3/evidence/F02.svg); ~5x fold between initial Lg-pMag + Sm-nMag (20µM) conditions with and without light

### C01 — NanoBiT-Mag system shows a difference in enzymatic activity upon repetitive light exposure. ([260811_mag_test_r4](../../../experiment_data/260811_mag_test_r4/260811_mag_test_r4.md))

- **Status:** approved
- **Claim:** NanoBiT-Mag system shows a significant difference in activity upon blue light exposure throughout time-series experiment relative to no-light condition.
- **Evidence:** `[F02](../../../experiment_data/260811_mag_test_r4/evidence/F02.svg)`
- **Confidence:** high

### C02 — Blue light exposure impacts enzymatic activity of NanoBiT. ([260811_mag_test_r4](../../../experiment_data/260811_mag_test_r4/260811_mag_test_r4.md))

- **Status:** approved
- **Claim:** NanoBiT-PKA system shows a reduction in activity upon blue light exposure throughout time-series experiment relative to no-light condition.
- **Evidence:** `[F02](../../../experiment_data/260811_mag_test_r4/evidence/F02.svg)`
- **Confidence:** moderate

### C03 — NanoBiT-PKA/Mag system did not show a difference in activity upon blue light exposure. ([260811_mag_test_r4](../../../experiment_data/260811_mag_test_r4/260811_mag_test_r4.md))

- **Status:** approved
- **Claim:** NanoBiT-PKA/Mag system did not show a reduction in activity upon blue light exposure throughout time-series experiment relative to no-light condition.
- **Evidence:** `[F02](../../../experiment_data/260811_mag_test_r4/evidence/F02.svg)`
- **Confidence:** high

## Recorded observations

### O01 — Growth differences among WT, Mag, and NanoBiT-PKA cells ([260804_mag_test_r3](../../../experiment_data/260804_mag_test_r3/260804_mag_test_r3.md))

- **Status:** recorded
- **Observation:** Cells producing full/partial Mag system grow slower than WT, and cells producing full NanoBiT-PKA grow even slower

### O02 — Initial Mag light response converges over time ([260804_mag_test_r3](../../../experiment_data/260804_mag_test_r3/260804_mag_test_r3.md))

- **Status:** recorded
- **Observation:** Mag system has initial on/off state after blue light exposure, but long-term readout leads to signals converging independent of light exposure

### O03 — Initial signal increase with unrelated BiT partners ([260804_mag_test_r3](../../../experiment_data/260804_mag_test_r3/260804_mag_test_r3.md))

- **Status:** recorded
- **Observation:** Having BiT system with two unrelated partner proteins still shows a ~2.6x signal increase after initial light exposure

### O04 — Lower blue-light signal in the BiT-PKA positive control ([260804_mag_test_r3](../../../experiment_data/260804_mag_test_r3/260804_mag_test_r3.md))

- **Status:** recorded
- **Observation:** Positive control (BiT-PKA) system showed slightly lower signal when exposed to blue light

## Proposed next experiments

### X01 — Additional light exposures to 4h time-series readout ([260804_mag_test_r3](../../../experiment_data/260804_mag_test_r3/260804_mag_test_r3.md))

- **Status:** 260811_mag_test_r4 experiment
- **Question:** Does adding intermittent 10min light exposures during the time-series readout recover Mag-associated enzyme activity?
- **Measurement:** luminescence of Mag system with or without 10min light exposures every hour
- **Decision criterion:** perform as mag_test_r4 experimental run

## Recorded knowledge gaps

_None recorded across this family._

## Recorded decisions

### D01 — Selected Mag configuration ([260804_mag_test_r3](../../../experiment_data/260804_mag_test_r3/260804_mag_test_r3.md))

- **Status:** recorded
- **Decision:** Arbitrarily chose LgBiT-pMag / SmBiT-nMag combination.

## Recorded ideas

### I01 — Reviewed Stage 8 interpretation S04 ([260715_mag_test_r1_opaque](../../../experiment_data/260715_mag_test_r1_opaque/260715_mag_test_r1_opaque.md))

- **Status:** reviewed-interpretation
- **Idea:** Ambient light inducing interaction of the Mag system could have impacted activity due to elaborate experimental protocol.
- **Rationale:** Ambient light inducing interaction of the Mag system,
- **Connection:** Evidence figures: [F01](../../../experiment_data/260715_mag_test_r1_opaque/evidence/F01.svg), [F02](../../../experiment_data/260715_mag_test_r1_opaque/evidence/F02.svg).
- **Source review:** conclusion-review:S04

### I02 — Reviewed Stage 8 interpretation S05 ([260715_mag_test_r1_opaque](../../../experiment_data/260715_mag_test_r1_opaque/260715_mag_test_r1_opaque.md))

- **Status:** reviewed-interpretation
- **Idea:** BRET was not directly measured in this experiment.
- **Rationale:** BRET caused by basal pMag/nMag interaction producing 460nm light from NanoBiT activity, which induces pMag/nMag interaction, leading to positive feedback of PPI
- **Connection:** Evidence figures: —.
- **Source review:** conclusion-review:S05

### I01 — Reviewed Stage 8 interpretation S01 ([260721_mag_test_r2](../../../experiment_data/260721_mag_test_r2/260721_mag_test_r2.md))

- **Status:** reviewed-interpretation
- **Idea:** The persistent post-exposure on-state is consistent with a positive-feedback mechanism involving NanoBiT-to-Mag activation, although BRET was not directly measured.
- **Rationale:** Mag system has initial on/off state after blue light exposure, but positive feedback loop due to potential BRET from NanoBiT leads to long-term always-on behavior
- **Connection:** Evidence figures: [F01](../../../experiment_data/260721_mag_test_r2/evidence/F01.svg), [F02](../../../experiment_data/260721_mag_test_r2/evidence/F02.svg).
- **Source review:** conclusion-review:S01

### I01 — Mixed PKA-Mag control ([260804_mag_test_r3](../../../experiment_data/260804_mag_test_r3/260804_mag_test_r3.md))

- **Status:** recorded
- **Idea:** Another control could be LgBiT-PRKAR2A (PKA system) with SmBiT-pMagFast1 (Mag system) to see whether initial response is associated with pMagFast1 or LgBiT
- **Rationale:** pMagFast1 is blue light sensitive, so changing the protein could potentially lead to it being light-independent

## Run-level limitations

### [260804_mag_test_r3](../../../experiment_data/260804_mag_test_r3/260804_mag_test_r3.md)

Removal of the LgBiT-nMag + SmBiT-pMag no longer allows for configuration control, but previous experiment (260721) didn't show a difference between configurations so we're moving forward with this current configuration.

### [260811_mag_test_r4](../../../experiment_data/260811_mag_test_r4/260811_mag_test_r4.md)

### L01 — OD600 readout for last hour impacted by plate shaking

- **Claim:** Before plate was placed inside plate reader, it was shaken to get rid of debris at the bottom of the plate, impacting OD600 readout and thus normalization.
- **Evidence:** `[F01](../../../experiment_data/260811_mag_test_r4/evidence/F01.svg)`
- **Confidence:** moderate
- **Status:** confirmed

## Curated family interpretation

<!-- family-synthesis:curated-interpretation:start -->

_Add a family-level interpretation here. Cite the supporting run, structured entry, and FNN figure; distinguish evidence from inference._

<!-- family-synthesis:curated-interpretation:end -->
