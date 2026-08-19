---
type: experiment-family-synthesis
family_id: nbit-test
record_role: generated-source-ledger
---

# NanoBiT Test — Family synthesis

> Stage 9 generated source ledger. It assembles existing run-level records and makes no new cross-run scientific claim. Use the preserved curated interpretation block for reviewed family-level reasoning.

## Scope

- **Family ID:** `nbit-test`
- **Canonical records:** 5
- **Source rule:** Every statement below is copied from a linked canonical record.

## Run progression

### 2026-06-09 — [260609_nbit_test_r1](../../../experiment_data/260609_nbit_test_r1/260609_nbit_test_r1.md)

- **Record title:** 260609 NanoBiT Readout Testing (Rep1)
- **Goal:** Verify PPI between pBbA106k-LgBiT-PRKAR2A and pBbE106a-SmBiT-PRKACA relative to NanoLuc system.
- **Rationale:** Now that the plate reader protocol has been optimized for the NanoLuc system, we can use this protocol to test the behavior of the NanoBiT system with LgBiT on the lower copy plasmid to minimize background luminescence signal.
- **H01 — PKA interaction drives NanoBiT complementation:** Co-expression of LgBiT-PRKAR2A and SmBiT-PRKACA will produce FFz-dependent luminescence above split-fragment/background controls, consistent with PKA protein interaction.
- **Prediction:** The paired PKA NanoBiT condition will separate from controls while the lower-copy LgBiT configuration limits background relative to a fully active NanoLuc reference.
- **Weakening result:** The paired condition does not exceed controls or control/background signal is too large to attribute separation to complementation.

### 2026-06-10 — [260610_nbit_test_r2](../../../experiment_data/260610_nbit_test_r2/260610_nbit_test_r2.md)

- **Record title:** 260610 NanoBiT Readout Testing (Rep2)
- **Goal:** Verify PPI between pBbA106k-LgBiT-PRKAR2A and pBbE106a-SmBiT-PRKACA relative to NanoLuc system.
- **Rationale:** Rerun 260609 without the optofilm to verify whether limiting oxygen exchange in wells impacts FFz catalysis and therefore readout.
- **H01 — Removing the Optofilm improves NanoBiT FFz kinetics:** Removing the Optofilm will improve oxygen exchange and thereby increase or prolong the NanoBiT/FFz luminescence response relative to 260609.
- **Prediction:** Uncovered wells will show higher early signal, slower signal loss, or more consistent trajectories than the film-covered prior run.
- **Weakening result:** Removing the film does not improve the signal trajectory or changes all conditions in a way unrelated to NanoBiT/FFz activity.

### 2026-06-17 — [260617_nbit_test_r3](../../../experiment_data/260617_nbit_test_r3/260617_nbit_test_r3.md)

- **Record title:** 260617 NanoBiT Readout Testing (Rep3)
- **Goal:** Verify PPI between pBbA106k-LgBiT-PRKAR2A and pBbE106a-SmBiT-PRKACA relative to NanoLuc system.
- **Rationale:** Rerun 260610 after waiting for 30min for FFz reaction to equilibrate before readout. Read for 4h since long-term data points are irrelevant.
- **H01 — FFz equilibration stabilizes the NanoBiT readout:** Waiting 30 minutes after FFz addition will reduce the early transient and yield more stable, interpretable NanoBiT trajectories over four hours.
- **Prediction:** The first measured points will be less variable and subsequent paired-PKA and control trajectories will separate consistently.
- **Weakening result:** The equilibration delay does not reduce early variability or causes loss of the informative signal before measurement begins.

### 2026-06-30 — [260630_nbit_test_r4](../../../experiment_data/260630_nbit_test_r4/260630_nbit_test_r4.md)

- **Record title:** 260630 NanoBiT Readout Testing (Rep4)
- **Goal:** Verify PPI between pBbA114k-LgBiT-PRKAR2A and pBbE114a-SmBiT-PRKACA relative to NanoLuc system.
- **Rationale:** Rerun the previous experimental protocol and read immediately after FFz addition to compare how promoter activity affects the initial enzymatic reaction. Read for 4h since long-term data points are irrelevant.
- **H01 — Promoter activity changes initial NanoBiT kinetics:** Changing both NanoBiT fusion constructs to the J23114 promoter will alter the initial FFz luminescence trajectory relative to the previous promoter configuration.
- **Prediction:** Immediate four-hour readout will reveal promoter-dependent differences in initial amplitude or decay between paired-PKA and control conditions.
- **Weakening result:** The J23114 trajectories are indistinguishable from the previous promoter configuration or remain dominated by background.

### 2026-07-03 — [260703_nbit_test_r5](../../../experiment_data/260703_nbit_test_r5/260703_nbit_test_r5.md)

- **Record title:** 260703 NanoBiT Readout Testing (Rep5)
- **Goal:** Verify PPI between pBbA114k-LgBiT-PRKAR2A and pBbE114a-SmBiT-PRKACA relative to NanoLuc system.
- **Rationale:** Rerun the previous experimental protocol and read immediately after FFz addition to compare how promoter activity affects the initial enzymatic reaction. Read for 4h since long-term data points are irrelevant. Compare different initial OD600 values and compare between promoters to verify which set of conditions gives the cleanest dynamics.
- **H01 — Promoter and starting density define cleaner NanoBiT dynamics:** NanoBiT trajectories will depend on promoter configuration and starting OD600, with at least one combination improving paired-PKA separation from controls without obscuring the early kinetics.
- **Prediction:** The promoter-by-OD600 conditions will produce distinguishable signal-to-background and time-course behavior, allowing one condition set to be identified as the cleanest readout.
- **Weakening result:** All promoter and OD600 combinations overlap, or apparent improvement is driven only by nonspecific background or saturation.

## Source-linked conclusions

### C01 — NanoLuc decay depends on FFz concentration ([260609_nbit_test_r1](../../../experiment_data/260609_nbit_test_r1/260609_nbit_test_r1.md))

- **Status:** accepted
- **Claim:** NanoLuc signal decays more sharply at 20 µM FFz than at 2 µM FFz.
- **Evidence:** [F03](../../../experiment_data/260609_nbit_test_r1/evidence/F03.svg)
- **Confidence:** moderate

### C02 — LgBiT alone produces a decaying basal signal ([260609_nbit_test_r1](../../../experiment_data/260609_nbit_test_r1/260609_nbit_test_r1.md))

- **Status:** accepted
- **Claim:** The LgBiT-only condition produces basal luminescence that decays over time.
- **Evidence:** [F01](../../../experiment_data/260609_nbit_test_r1/evidence/F01.svg)
- **Confidence:** moderate

### C03 — NanoBiT decays more slowly than NanoLuc ([260609_nbit_test_r1](../../../experiment_data/260609_nbit_test_r1/260609_nbit_test_r1.md))

- **Status:** accepted
- **Claim:** NanoBiT signal decays more slowly than NanoLuc, and its normalized trajectories at 2 and 20 µM FFz are similar.
- **Evidence:** [F02](../../../experiment_data/260609_nbit_test_r1/evidence/F02.svg), [F03](../../../experiment_data/260609_nbit_test_r1/evidence/F03.svg)
- **Confidence:** moderate

### C04 — NanoBiT signal exceeds LgBiT-only signal after substrate addition ([260609_nbit_test_r1](../../../experiment_data/260609_nbit_test_r1/260609_nbit_test_r1.md))

- **Status:** accepted
- **Claim:** At the 0.00-hour snapshot, NanoBiT produces approximately 26-fold more signal than LgBiT alone at both 2 and 20 µM FFz.
- **Evidence:** [F04](../../../experiment_data/260609_nbit_test_r1/evidence/F04.svg)
- **Confidence:** moderate

### C05 — Reviewed Stage 8 conclusion S01 ([260609_nbit_test_r1](../../../experiment_data/260609_nbit_test_r1/260609_nbit_test_r1.md))

- **Status:** accepted
- **Claim:** NanoLuc signal decays more sharply at 20 µM FFz than at 2 µM FFz.
- **Evidence:** [F03](../../../experiment_data/260609_nbit_test_r1/evidence/F03.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S01

### C06 — Reviewed Stage 8 conclusion S02 ([260609_nbit_test_r1](../../../experiment_data/260609_nbit_test_r1/260609_nbit_test_r1.md))

- **Status:** accepted
- **Claim:** The LgBiT-only condition produces basal luminescence that decays over time.
- **Evidence:** [F01](../../../experiment_data/260609_nbit_test_r1/evidence/F01.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S02

### C07 — Reviewed Stage 8 conclusion S03 ([260609_nbit_test_r1](../../../experiment_data/260609_nbit_test_r1/260609_nbit_test_r1.md))

- **Status:** accepted
- **Claim:** NanoBiT signal decays more slowly than NanoLuc, and its normalized trajectories at 2 and 20 µM FFz are similar.
- **Evidence:** [F02](../../../experiment_data/260609_nbit_test_r1/evidence/F02.svg), [F03](../../../experiment_data/260609_nbit_test_r1/evidence/F03.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S03

### C08 — Reviewed Stage 8 conclusion S04 ([260609_nbit_test_r1](../../../experiment_data/260609_nbit_test_r1/260609_nbit_test_r1.md))

- **Status:** accepted
- **Claim:** At the 0.00-hour snapshot, NanoBiT produces approximately 26-fold more signal than LgBiT alone at both 2 and 20 µM FFz.
- **Evidence:** [F04](../../../experiment_data/260609_nbit_test_r1/evidence/F04.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S04

### C01 — NanoLuc trajectories are non-monotonic at both FFz concentrations ([260610_nbit_test_r2](../../../experiment_data/260610_nbit_test_r2/260610_nbit_test_r2.md))

- **Status:** accepted
- **Claim:** After the initial decrease, the 2 µM FFz NanoLuc trajectory partially rebounds near 1 hour before resuming its decline, whereas the 20 µM trajectory begins recovering after approximately 5 hours and ends at about 0.66 of its initial signal.
- **Evidence:** [F03](../../../experiment_data/260610_nbit_test_r2/evidence/F03.svg)
- **Confidence:** moderate

### C02 — Higher FFz sustains NanoBiT signal after the initial decay ([260610_nbit_test_r2](../../../experiment_data/260610_nbit_test_r2/260610_nbit_test_r2.md))

- **Status:** accepted
- **Claim:** NanoBiT signal at both 2 and 20 µM FFz falls to approximately 44–45% of its initial value by 0.5 hours; by 8 hours, the 2 µM condition falls to approximately 0.02 while the 20 µM condition retains approximately 0.26 of its initial signal.
- **Evidence:** [F02](../../../experiment_data/260610_nbit_test_r2/evidence/F02.svg)
- **Confidence:** moderate

### C03 — LgBiT-only signal decays under both substrate concentrations ([260610_nbit_test_r2](../../../experiment_data/260610_nbit_test_r2/260610_nbit_test_r2.md))

- **Status:** accepted
- **Claim:** The 2 and 20 µM FFz LgBiT-only conditions both decline over time, with the 20 µM condition retaining more normalized signal after the initial decay.
- **Evidence:** [F01](../../../experiment_data/260610_nbit_test_r2/evidence/F01.svg)
- **Confidence:** moderate

### C04 — Reviewed Stage 8 conclusion S01 ([260610_nbit_test_r2](../../../experiment_data/260610_nbit_test_r2/260610_nbit_test_r2.md))

- **Status:** accepted
- **Claim:** After the initial decrease, the 2 µM FFz NanoLuc trajectory partially rebounds near 1 hour before resuming its decline, whereas the 20 µM trajectory begins recovering after approximately 5 hours and ends at about 0.66 of its initial signal.
- **Evidence:** [F03](../../../experiment_data/260610_nbit_test_r2/evidence/F03.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S01

### C05 — Reviewed Stage 8 conclusion S02 ([260610_nbit_test_r2](../../../experiment_data/260610_nbit_test_r2/260610_nbit_test_r2.md))

- **Status:** accepted
- **Claim:** NanoBiT signal at both 2 and 20 µM FFz falls to approximately 44–45% of its initial value by 0.5 hours; by 8 hours, the 2 µM condition falls to approximately 0.02 while the 20 µM condition retains approximately 0.26 of its initial signal.
- **Evidence:** [F02](../../../experiment_data/260610_nbit_test_r2/evidence/F02.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S02

### C06 — Reviewed Stage 8 conclusion S03 ([260610_nbit_test_r2](../../../experiment_data/260610_nbit_test_r2/260610_nbit_test_r2.md))

- **Status:** accepted
- **Claim:** The 2 and 20 µM FFz LgBiT-only conditions both decline over time, with the 20 µM condition retaining more normalized signal after the initial decay.
- **Evidence:** [F01](../../../experiment_data/260610_nbit_test_r2/evidence/F01.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S03

### C01 — Reviewed Stage 8 conclusion S01 ([260630_nbit_test_r4](../../../experiment_data/260630_nbit_test_r4/260630_nbit_test_r4.md))

- **Status:** accepted
- **Claim:** With decreased production of NanoBiT due to a weaker promoter, it seems there was room for an increase in NanoBiT system production with cell growth in the initial hour of readout before falling into an exponential regime that does show a signal half-life of ~2h.
- **Evidence:** [F01](../../../experiment_data/260630_nbit_test_r4/evidence/F01.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S01

### C01 — NanoBiT_114 dynamics vary with starting density ([260703_nbit_test_r5](../../../experiment_data/260703_nbit_test_r5/260703_nbit_test_r5.md))

- **Status:** accepted
- **Claim:** At 20 µM FFz, the NanoBiT_114 condition starting at 2 AU OD600 remains near its initial normalized signal through approximately 1 hour before declining, whereas the 0.5 and 1 AU trajectories are non-monotonic.
- **Evidence:** [F07](../../../experiment_data/260703_nbit_test_r5/evidence/F07.svg), [F08](../../../experiment_data/260703_nbit_test_r5/evidence/F08.svg)
- **Confidence:** moderate

### C02 — Lower starting density delays NanoBiT_106 decay onset ([260703_nbit_test_r5](../../../experiment_data/260703_nbit_test_r5/260703_nbit_test_r5.md))

- **Status:** accepted
- **Claim:** At 20 µM FFz, NanoBiT_106 starting at 0.5 AU OD600 rises above its initial signal and peaks near 1 hour before declining, whereas the 1 and 2 AU conditions begin declining immediately.
- **Evidence:** [F03](../../../experiment_data/260703_nbit_test_r5/evidence/F03.svg), [F04](../../../experiment_data/260703_nbit_test_r5/evidence/F04.svg)
- **Confidence:** moderate

### C03 — The 2 AU NanoBiT_106 condition has a strong, rapid exponential-decay fit ([260703_nbit_test_r5](../../../experiment_data/260703_nbit_test_r5/260703_nbit_test_r5.md))

- **Status:** accepted
- **Claim:** At 20 µM FFz and 2 AU OD600, the NanoBiT_106 trajectory has a single-exponential fit with R² = 0.982, k = 0.751 h⁻¹, and a fitted half-life of 0.922 hours.
- **Evidence:** [F02](../../../experiment_data/260703_nbit_test_r5/evidence/F02.svg), [F04](../../../experiment_data/260703_nbit_test_r5/evidence/F04.svg)
- **Confidence:** moderate

### C04 — Fit quality at 1 AU differs between promoter conditions ([260703_nbit_test_r5](../../../experiment_data/260703_nbit_test_r5/260703_nbit_test_r5.md))

- **Status:** accepted
- **Claim:** At 20 µM FFz and 1 AU OD600, the NanoBiT_106 fit remains strong (R² = 0.946), whereas the NanoBiT_114 fit is poor (R² = 0.476); the 1 AU fits therefore are not uniformly poor across promoters.
- **Evidence:** [F01](../../../experiment_data/260703_nbit_test_r5/evidence/F01.svg), [F05](../../../experiment_data/260703_nbit_test_r5/evidence/F05.svg)
- **Confidence:** moderate

### C05 — Increasing starting density to 2 AU improves fit quality across promoters ([260703_nbit_test_r5](../../../experiment_data/260703_nbit_test_r5/260703_nbit_test_r5.md))

- **Status:** accepted
- **Claim:** At 20 µM FFz, the 2 AU fits improve to R² = 0.982 for NanoBiT_106 and R² = 0.916 for NanoBiT_114; NanoBiT_106 also decays faster, with k = 0.751 h⁻¹ and a 0.922-hour half-life versus k = 0.246 h⁻¹ and a 2.823-hour half-life for NanoBiT_114.
- **Evidence:** [F02](../../../experiment_data/260703_nbit_test_r5/evidence/F02.svg), [F06](../../../experiment_data/260703_nbit_test_r5/evidence/F06.svg)
- **Confidence:** moderate

### C06 — Reviewed Stage 8 conclusion S01 ([260703_nbit_test_r5](../../../experiment_data/260703_nbit_test_r5/260703_nbit_test_r5.md))

- **Status:** accepted
- **Claim:** At 20 µM FFz, the NanoBiT_114 condition starting at 2 AU OD600 remains near its initial normalized signal through approximately 1 hour before declining, whereas the 0.5 and 1 AU trajectories are non-monotonic.
- **Evidence:** [F07](../../../experiment_data/260703_nbit_test_r5/evidence/F07.svg), [F08](../../../experiment_data/260703_nbit_test_r5/evidence/F08.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S01

### C07 — Reviewed Stage 8 conclusion S02 ([260703_nbit_test_r5](../../../experiment_data/260703_nbit_test_r5/260703_nbit_test_r5.md))

- **Status:** accepted
- **Claim:** At 20 µM FFz, NanoBiT_106 starting at 0.5 AU OD600 rises above its initial signal and peaks near 1 hour before declining, whereas the 1 and 2 AU conditions begin declining immediately.
- **Evidence:** [F03](../../../experiment_data/260703_nbit_test_r5/evidence/F03.svg), [F04](../../../experiment_data/260703_nbit_test_r5/evidence/F04.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S02

### C08 — Reviewed Stage 8 conclusion S03 ([260703_nbit_test_r5](../../../experiment_data/260703_nbit_test_r5/260703_nbit_test_r5.md))

- **Status:** accepted
- **Claim:** At 20 µM FFz and 2 AU OD600, the NanoBiT_106 trajectory has a single-exponential fit with R² = 0.982, k = 0.751 h⁻¹, and a fitted half-life of 0.922 hours.
- **Evidence:** [F02](../../../experiment_data/260703_nbit_test_r5/evidence/F02.svg), [F04](../../../experiment_data/260703_nbit_test_r5/evidence/F04.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S03

### C09 — Reviewed Stage 8 conclusion S04 ([260703_nbit_test_r5](../../../experiment_data/260703_nbit_test_r5/260703_nbit_test_r5.md))

- **Status:** accepted
- **Claim:** At 20 µM FFz and 1 AU OD600, the NanoBiT_106 fit remains strong (R² = 0.946), whereas the NanoBiT_114 fit is poor (R² = 0.476); the 1 AU fits therefore are not uniformly poor across promoters.
- **Evidence:** [F01](../../../experiment_data/260703_nbit_test_r5/evidence/F01.svg), [F05](../../../experiment_data/260703_nbit_test_r5/evidence/F05.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S04

### C10 — Reviewed Stage 8 conclusion S05 ([260703_nbit_test_r5](../../../experiment_data/260703_nbit_test_r5/260703_nbit_test_r5.md))

- **Status:** accepted
- **Claim:** At 20 µM FFz, the 2 AU fits improve to R² = 0.982 for NanoBiT_106 and R² = 0.916 for NanoBiT_114; NanoBiT_106 also decays faster, with k = 0.751 h⁻¹ and a 0.922-hour half-life versus k = 0.246 h⁻¹ and a 2.823-hour half-life for NanoBiT_114.
- **Evidence:** [F02](../../../experiment_data/260703_nbit_test_r5/evidence/F02.svg), [F06](../../../experiment_data/260703_nbit_test_r5/evidence/F06.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S05

## Recorded observations

_None recorded across this family._

## Proposed next experiments

### X01 — Standardize the plate-reader starting density ([260609_nbit_test_r1](../../../experiment_data/260609_nbit_test_r1/260609_nbit_test_r1.md))

- **Status:** proposed
- **Objective:** Standardize every condition to 0.20 OD600 in the plate reader.
- **Rationale:** Remove starting-density differences as a source of signal and decay variation.

### X02 — Permit oxygen exchange during luminescence acquisition ([260609_nbit_test_r1](../../../experiment_data/260609_nbit_test_r1/260609_nbit_test_r1.md))

- **Status:** proposed
- **Objective:** Run the plate-reader protocol without Optofilm.
- **Rationale:** Avoid restricting oxygen required for NanoLuc activity.

### X03 — Reviewed Stage 8 next experiment S09 ([260609_nbit_test_r1](../../../experiment_data/260609_nbit_test_r1/260609_nbit_test_r1.md))

- **Status:** proposed
- **Question:** —
- **Source review:** conclusion-review:S09

### X04 — Reviewed Stage 8 next experiment S10 ([260609_nbit_test_r1](../../../experiment_data/260609_nbit_test_r1/260609_nbit_test_r1.md))

- **Status:** proposed
- **Question:** —
- **Source review:** conclusion-review:S10

### X01 — Delay acquisition after substrate addition ([260610_nbit_test_r2](../../../experiment_data/260610_nbit_test_r2/260610_nbit_test_r2.md))

- **Status:** proposed
- **Objective:** Wait 30 minutes after FFz addition before beginning the luminescence readout.
- **Rationale:** Exclude the immediate post-addition transient and assess the subsequent decay behavior.

### X02 — Reviewed Stage 8 next experiment S04 ([260610_nbit_test_r2](../../../experiment_data/260610_nbit_test_r2/260610_nbit_test_r2.md))

- **Status:** proposed
- **Question:** —
- **Source review:** conclusion-review:S04

### X01 — Reviewed Stage 8 next experiment S04 ([260617_nbit_test_r3](../../../experiment_data/260617_nbit_test_r3/260617_nbit_test_r3.md))

- **Status:** proposed
- **Question:** Differences in promoter activity would impact protein production and saturation.
- **Source review:** conclusion-review:S04

## Recorded knowledge gaps

_None recorded across this family._

## Recorded decisions

_None recorded across this family._

## Recorded ideas

### I01 — Reviewed Stage 8 interpretation S01 ([260617_nbit_test_r3](../../../experiment_data/260617_nbit_test_r3/260617_nbit_test_r3.md))

- **Status:** reviewed-interpretation
- **Idea:** Signals are a lot cleaner, potentially from 30min incubation allowed for enzymatic activity stabilization
- **Rationale:** Signals are a lot cleaner, potentially from 30min incubation allowed for enzymatic activity stabilization
- **Connection:** Evidence figures: —.
- **Source review:** conclusion-review:S01

### I01 — Reviewed Stage 8 interpretation S06 ([260703_nbit_test_r5](../../../experiment_data/260703_nbit_test_r5/260703_nbit_test_r5.md))

- **Status:** reviewed-interpretation
- **Idea:** —
- **Rationale:** Running readout at room temperature (25C) shifts to slower dynamics.
- **Connection:** Evidence figures: —.
- **Source review:** conclusion-review:S06

### I02 — Reviewed Stage 8 interpretation S07 ([260703_nbit_test_r5](../../../experiment_data/260703_nbit_test_r5/260703_nbit_test_r5.md))

- **Status:** reviewed-interpretation
- **Idea:** —
- **Rationale:** Ensuring cells are in stationary phase allows for measuring enzyme activity without the impact of cell growth or enzyme production affecting activity.
- **Connection:** Evidence figures: —.
- **Source review:** conclusion-review:S07

## Run-level limitations

### [260609_nbit_test_r1](../../../experiment_data/260609_nbit_test_r1/260609_nbit_test_r1.md)

- Experimental conditions were diluted 2:1 rather than 1:1, producing a final OD600 of approximately 1.3, and were not standardized across conditions.
- Luminescence acquisition began immediately after FFz addition.
- The plate was covered with Optofilm even though NanoLuc activity requires oxygen.
- The NanoLuc manual reports that reading immediately after FFz addition can produce an excessively rapid apparent decay.

### L01 — Reviewed Stage 8 limitation S05

- **Limitation:** —
- **Source statement:** OD600 values for experimental conditions were diluted to 2:1 instead of 1:1 for a final OD600 ~1.3, but not standardized across conditions.
- **Evidence figures:** —
- **Status:** reviewed
- **Source review:** conclusion-review:S05

### L02 — Reviewed Stage 8 limitation S06

- **Limitation:** —
- **Source statement:** Luminescence was read immediately upon FFz addition.
- **Evidence figures:** —
- **Status:** reviewed
- **Source review:** conclusion-review:S06

### L03 — Reviewed Stage 8 limitation S07

- **Limitation:** —
- **Source statement:** Luminescence was read using Optofilm to cover the plate, but NanoLuc activity requires oxygen.
- **Evidence figures:** —
- **Status:** reviewed
- **Source review:** conclusion-review:S07

### L04 — Reviewed Stage 8 limitation S08

- **Limitation:** —
- **Source statement:** NanoLuc manual says that too fast of a decay can happen if luminescence is read immediately after addition of FFz.
- **Evidence figures:** —
- **Status:** reviewed
- **Source review:** conclusion-review:S08

### [260617_nbit_test_r3](../../../experiment_data/260617_nbit_test_r3/260617_nbit_test_r3.md)

### L01 — Reviewed Stage 8 limitation S02

- **Limitation:** THe 30min window is crucial for measuring initial dissociation dynamics of photodimers.
- **Source statement:** The issue with waiting 30min before reading is that, once we start using light exposure to measure the kinetics of photodimers, the 30min window is crucial to measure initial dissociation dynamics
- **Evidence figures:** —
- **Status:** reviewed
- **Source review:** conclusion-review:S02

### [260703_nbit_test_r5](../../../experiment_data/260703_nbit_test_r5/260703_nbit_test_r5.md)

- No Mag-system comparator with established dynamics was included, so the fitted decay metrics and half-lives cannot yet be benchmarked against a known response system.

### L01 — Reviewed Stage 8 limitation S08

- **Limitation:** —
- **Source statement:** Curve-fit analysis shows expected values for signal half-life, but we need Mag systems for proper comparison of fitting metrics against known system.
- **Evidence figures:** —
- **Status:** reviewed
- **Source review:** conclusion-review:S08

## Curated family interpretation

<!-- family-synthesis:curated-interpretation:start -->
### FC01 — NanoBiT system shows enzymatic activity upon addition of substrate.

  - **Claim:*** Similar to NanoLuciferase activity, NanoBiT produces luminescence across several concentrations of substrate.
  - **Supports:** 260609:C03
  - **Evidence:** 260609:F02
  - **Scope:** Measuring luminescence using FFz as substrate using the plate reader protocol.
  - ***Limitations:*** Temperature and enzyme density can impact the signal and need to be normalized in order to properly compare across conditions.
  - **Confidence:** high

### FC02 — NanoBiT system shows enzymatic activity with mono-exponential decay behavior.

  - **Claim:*** Similar to NanoLuciferase activity, NanoBiT decays in a mono-exponential fashion across several concentrations of substrate.
  - **Supports:** 260703:C04, 260703:C05
  - **Evidence:** 260703:F01, 260703:F02, 260703:F05, 260703:F06
  - **Scope:** Measuring luminescence using FFz as substrate using the plate reader protocol.
  - ***Limitations:*** Temperature and enzyme density can impact the decay parameters and need to be normalized in order to properly compare across conditions. Different promoter strengths led to different decay behaviors.
  - **Confidence:** high

<!-- family-synthesis:curated-interpretation:end -->
