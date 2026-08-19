---
type: experiment-family-synthesis
family_id: nluc-test
record_role: generated-source-ledger
---

# NanoLuc Test — Family synthesis

> Stage 9 generated source ledger. It assembles existing run-level records and makes no new cross-run scientific claim. Use the preserved curated interpretation block for reviewed family-level reasoning.

## Scope

- **Family ID:** `nluc-test`
- **Canonical records:** 3
- **Source rule:** Every statement below is copied from a linked canonical record.

## Run progression

### 2026-05-15 — [260515_nluc_test_r1](../../../experiment_data/260515_nluc_test_r1/260515_nluc_test_r1.md)

- **Record title:** 260515 NanoLuc Readout Testing (Rep1)
- **Goal:** reader.
- **Rationale:** Before we work with NanoBiT system, we need to ensure that the Synergy H1 plate reader is able to read luminescence with a good dynamic range in our E. coli systems as well as optimize the experimental conditions for future experiments.
- **H01 — The Synergy H1 resolves NanoLuc luminescence:** The Synergy H1 plate reader will distinguish NanoLuc/FFz signal from background over a usable, non-saturated measurement range in E. coli.
- **Prediction:** NanoLuc plus substrate conditions will exceed negative controls, and at least one tested acquisition setting will preserve separation without clipping the strongest signal.
- **Weakening result:** Signal cannot be separated from background or every setting is either insensitive at low signal or saturated at high signal.

### 2026-05-28 — [260528_nluc_test_r2](../../../experiment_data/260528_nluc_test_r2/260528_nluc_test_r2.md)

- **Record title:** 260528 NanoLuc Readout Testing (Rep2)
- **Goal:** reader. Performing a 2-hour readout on our substrate (FFz).
- **Rationale:** Running a 2h time-course experiment allows for quantifying the half-life of our enzyme activity.
- **H01 — NanoLuc activity decays measurably over two hours:** NanoLuc/FFz luminescence will decline over a two-hour readout with a trajectory that permits estimation of an apparent activity half-life.
- **Prediction:** Time-series luminescence will show a coherent decay from its early signal rather than remaining flat or varying without temporal structure.
- **Weakening result:** The signal does not decay over the observation window or variability prevents a stable decay estimate.

### 2026-06-02 — [260602_nluc_test_r3](../../../experiment_data/260602_nluc_test_r3/260602_nluc_test_r3.md)

- **Record title:** 260602 NanoLuc Readout Testing (Rep3)
- **Goal:** reader. Performing an 18-hour readout on our substrate (FFz).
- **Rationale:** Running an 18h time-course experiment allows for quantifying the half-life of our enzyme activity, as well as seeing the effect of enzyme amount on activity.
- **H01 — Enzyme amount changes long-term NanoLuc dynamics:** NanoLuc/FFz signal will decay over the 18-hour readout, and enzyme amount will alter the initial signal or subsequent activity trajectory.
- **Prediction:** Conditions with different enzyme amounts will produce distinguishable time-series amplitudes or decay behavior while retaining coherent within-condition trajectories.
- **Weakening result:** All enzyme-amount conditions overlap across time or long-term variability prevents estimation of decay behavior.

## Source-linked conclusions

### C01 — Reviewed Stage 8 conclusion S01 ([260515_nluc_test_r1](../../../experiment_data/260515_nluc_test_r1/260515_nluc_test_r1.md))

- **Status:** accepted
- **Claim:** FFz concentration impacts luminescence readout with concentration; the system wasn't saturated at the highest concentration.
- **Evidence:** [F01](../../../experiment_data/260515_nluc_test_r1/evidence/F01.svg), [F02](../../../experiment_data/260515_nluc_test_r1/evidence/F02.svg), [F03](../../../experiment_data/260515_nluc_test_r1/evidence/F03.svg), [F04](../../../experiment_data/260515_nluc_test_r1/evidence/F04.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S01

### C02 — Reviewed Stage 8 conclusion S02 ([260515_nluc_test_r1](../../../experiment_data/260515_nluc_test_r1/260515_nluc_test_r1.md))

- **Status:** accepted
- **Claim:** OD600 concentration also impacts luminescence readout, but normalizing to OD600 skews the dynamic range as lower OD blows up raw luminescence values
- **Evidence:** [F01](../../../experiment_data/260515_nluc_test_r1/evidence/F01.svg), [F02](../../../experiment_data/260515_nluc_test_r1/evidence/F02.svg), [F03](../../../experiment_data/260515_nluc_test_r1/evidence/F03.svg), [F04](../../../experiment_data/260515_nluc_test_r1/evidence/F04.svg), [F05](../../../experiment_data/260515_nluc_test_r1/evidence/F05.svg)
- **Confidence:** reviewed
- **Claim wording:** approved source statement
- **Source review:** conclusion-review:S02

### C03 — Reviewed Stage 8 conclusion S03 ([260515_nluc_test_r1](../../../experiment_data/260515_nluc_test_r1/260515_nluc_test_r1.md))

- **Status:** accepted
- **Claim:** An hour after FFz addition (at RT), luminescence readout decreases as the substrate half-time is reported to be ~2h.
- **Evidence:** [F01](../../../experiment_data/260515_nluc_test_r1/evidence/F01.svg), [F02](../../../experiment_data/260515_nluc_test_r1/evidence/F02.svg), [F03](../../../experiment_data/260515_nluc_test_r1/evidence/F03.svg), [F04](../../../experiment_data/260515_nluc_test_r1/evidence/F04.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S03

### C04 — Reviewed Stage 8 conclusion S04 ([260515_nluc_test_r1](../../../experiment_data/260515_nluc_test_r1/260515_nluc_test_r1.md))

- **Status:** accepted
- **Claim:** Changing the gain from 135 to 200 in the plate reader protocol vastly increased the dynamic range of the readout, with the fold change from fully induced NanoLuc (20µM FFz) to uninduced (0µM FFz) going from 885x to 1134x, respectively.
- **Evidence:** [F01](../../../experiment_data/260515_nluc_test_r1/evidence/F01.svg), [F02](../../../experiment_data/260515_nluc_test_r1/evidence/F02.svg), [F03](../../../experiment_data/260515_nluc_test_r1/evidence/F03.svg), [F04](../../../experiment_data/260515_nluc_test_r1/evidence/F04.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S04

### C01 — Reviewed Stage 8 conclusion S01 ([260528_nluc_test_r2](../../../experiment_data/260528_nluc_test_r2/260528_nluc_test_r2.md))

- **Status:** accepted
- **Claim:** Different concentrations of FFz provide different levels of signal, but all decay in a monoexponential fashion at different rates.
- **Evidence:** [F03](../../../experiment_data/260528_nluc_test_r2/evidence/F03.svg), [F04](../../../experiment_data/260528_nluc_test_r2/evidence/F04.svg)
- **Confidence:** reviewed
- **Claim wording:** reviewer final claim
- **Source review:** conclusion-review:S01

### C02 — Reviewed Stage 8 conclusion S03 ([260528_nluc_test_r2](../../../experiment_data/260528_nluc_test_r2/260528_nluc_test_r2.md))

- **Status:** accepted
- **Claim:** Concentrations under 0.2µM regain faster decay rates
- **Evidence:** —
- **Confidence:** reviewed
- **Claim wording:** approved source statement
- **Source review:** conclusion-review:S03

## Recorded observations

_None recorded across this family._

## Proposed next experiments

### X01 — Reviewed Stage 8 next experiment S07 ([260602_nluc_test_r3](../../../experiment_data/260602_nluc_test_r3/260602_nluc_test_r3.md))

- **Status:** proposed
- **Question:** Something to be tested given a known high substrate concentration.
- **Source review:** conclusion-review:S07

### X02 — Reviewed Stage 8 next experiment S08 ([260602_nluc_test_r3](../../../experiment_data/260602_nluc_test_r3/260602_nluc_test_r3.md))

- **Status:** proposed
- **Question:** Setting protocol for follow-up experiments.
- **Source review:** conclusion-review:S08

### X03 — Reviewed Stage 8 next experiment S09 ([260602_nluc_test_r3](../../../experiment_data/260602_nluc_test_r3/260602_nluc_test_r3.md))

- **Status:** proposed
- **Question:** Part of bigger discussion regarding Michaelis-Menten applications.
- **Source review:** conclusion-review:S09

### X04 — Reviewed Stage 8 next experiment S10 ([260602_nluc_test_r3](../../../experiment_data/260602_nluc_test_r3/260602_nluc_test_r3.md))

- **Status:** proposed
- **Question:** Part of bigger discussion regarding Michaelis-Menten applications.
- **Source review:** conclusion-review:S10

### X05 — Reviewed Stage 8 next experiment S11 ([260602_nluc_test_r3](../../../experiment_data/260602_nluc_test_r3/260602_nluc_test_r3.md))

- **Status:** proposed
- **Question:** Part of bigger discussion regarding Michaelis-Menten applications.
- **Source review:** conclusion-review:S11

### X06 — Reviewed Stage 8 next experiment S12 ([260602_nluc_test_r3](../../../experiment_data/260602_nluc_test_r3/260602_nluc_test_r3.md))

- **Status:** proposed
- **Question:** Part of bigger discussion regarding Michaelis-Menten applications.
- **Source review:** conclusion-review:S12

## Recorded knowledge gaps

_None recorded across this family._

## Recorded decisions

_None recorded across this family._

## Recorded ideas

### I01 — Reviewed Stage 8 interpretation S02 ([260528_nluc_test_r2](../../../experiment_data/260528_nluc_test_r2/260528_nluc_test_r2.md))

- **Status:** reviewed-interpretation
- **Idea:** Need further experiments to both quantify change of decay and elucidate reason for change in decay.
- **Rationale:** As FFz concentration decreases, the speed of decay also decreases due to either substrate exhaustion or enzyme activity saturation
- **Connection:** Evidence figures: —.
- **Source review:** conclusion-review:S02

### I01 — Reviewed Stage 8 interpretation S01 ([260602_nluc_test_r3](../../../experiment_data/260602_nluc_test_r3/260602_nluc_test_r3.md))

- **Status:** reviewed-interpretation
- **Idea:** Need to quantify intracellular NanoLuc concentrations to back this conclusion.
- **Rationale:** Stationary phase conditions (higher OD600) have the maximum amount of NanoLuc and thus react with the substrate without needing to factor a change in concentration of enzyme
- **Connection:** Evidence figures: [F01](../../../experiment_data/260602_nluc_test_r3/evidence/F01.svg), [F02](../../../experiment_data/260602_nluc_test_r3/evidence/F02.svg), [F05](../../../experiment_data/260602_nluc_test_r3/evidence/F05.svg), [F06](../../../experiment_data/260602_nluc_test_r3/evidence/F06.svg).
- **Source review:** conclusion-review:S01

### I02 — Reviewed Stage 8 interpretation S02 ([260602_nluc_test_r3](../../../experiment_data/260602_nluc_test_r3/260602_nluc_test_r3.md))

- **Status:** reviewed-interpretation
- **Idea:** Need to quantify intracellular NanoLuc concentrations to back this conclusion.
- **Rationale:** Log phase conditions (lower OD600) react with the substrate with the current amount of enzyme, but the exponential growth of these conditions increase the amount of enzyme and thus changes the dynamic of how the substrate is consumed
- **Connection:** Evidence figures: [F01](../../../experiment_data/260602_nluc_test_r3/evidence/F01.svg), [F02](../../../experiment_data/260602_nluc_test_r3/evidence/F02.svg), [F03](../../../experiment_data/260602_nluc_test_r3/evidence/F03.svg), [F04](../../../experiment_data/260602_nluc_test_r3/evidence/F04.svg).
- **Source review:** conclusion-review:S02

### I03 — Reviewed Stage 8 interpretation S03 ([260602_nluc_test_r3](../../../experiment_data/260602_nluc_test_r3/260602_nluc_test_r3.md))

- **Status:** reviewed-interpretation
- **Idea:** Assuming it's physiological stress.
- **Rationale:** After ~12h, behavior of cells seems erratic as they become physiologically stressed, leading to biphasic decay
- **Connection:** Evidence figures: —.
- **Source review:** conclusion-review:S03

### I04 — Reviewed Stage 8 interpretation S04 ([260602_nluc_test_r3](../../../experiment_data/260602_nluc_test_r3/260602_nluc_test_r3.md))

- **Status:** reviewed-interpretation
- **Idea:** Assumption, would need to test differences in sealed vs oxygenated conditions.
- **Rationale:** Potentially due to lack of oxygenation in plate reader?
- **Connection:** Evidence figures: —.
- **Source review:** conclusion-review:S04

### I05 — Reviewed Stage 8 interpretation S05 ([260602_nluc_test_r3](../../../experiment_data/260602_nluc_test_r3/260602_nluc_test_r3.md))

- **Status:** reviewed-interpretation
- **Idea:** Could potentially be from enzyme activity increase due to OD600.
- **Rationale:** Seems like with enough time we get substrate exhaustion as conditions reach ~0x faster with higher OD600 and with lower substrate concentrations
- **Connection:** Evidence figures: [F03](../../../experiment_data/260602_nluc_test_r3/evidence/F03.svg), [F04](../../../experiment_data/260602_nluc_test_r3/evidence/F04.svg), [F05](../../../experiment_data/260602_nluc_test_r3/evidence/F05.svg), [F06](../../../experiment_data/260602_nluc_test_r3/evidence/F06.svg).
- **Source review:** conclusion-review:S05

## Run-level limitations

_None recorded across this family._

## Curated family interpretation

<!-- family-synthesis:curated-interpretation:start -->
### FC01 — NanoLuciferase activity with fluorofurimazine as substrate can be measured in the plate reader using Luminescence readout.

  - **Claim:*** NanoLuciferase activity can be measured in a dose-dependent fashion using fluorofurimazine as substrate.
  - **Supports:** 260515:C01
  - **Evidence:** 260515:F01
  - **Scope:** Measuring luminescence using FFz as substrate using the plate reader protocol (135% gain and 200% gain).
  - ***Limitations:*** A linear curve was not ran to establish the linear range capacity of the plate reader, so higher values could be non-linear.
  - **Confidence:** high

### FC02 — NanoLuciferase activity shows mono-exponential decay.

  - **Claim:*** NanoLuciferase activity decays in a mono-exponential fashion across several concentrations of substrate.
  - **Supports:** 260528:C01
  - **Evidence:** 260528:F04
  - **Scope:** Measuring luminescence using FFz as substrate using the plate reader protocol.
  - ***Limitations:*** Temperature and enzyme density can impact the decay parameters and need to be normalized in order to properly compare across conditions.
  - **Confidence:** high

<!-- family-synthesis:curated-interpretation:end -->
