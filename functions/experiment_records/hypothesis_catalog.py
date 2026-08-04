"""Curated, source-grounded H01 proposals by canonical run."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HypothesisDraft:
    """One falsifiable hypothesis inferred from Goal and Rationale."""

    title: str
    statement: str
    prediction: str
    weakening_result: str
    interpretation_risk: str


HYPOTHESIS_DRAFTS: dict[str, HypothesisDraft] = {
    "250701_aqm_optowell_trial_r1": HypothesisDraft(
        title="OptoCreVvd2 reproduces reference light inactivation",
        statement=(
            "The OptoCreVvd2 system will show a light-dependent reporter response "
            "with the same qualitative inactivation pattern reported in Sheets et "
            "al. Figure 1c."
        ),
        prediction=(
            "Illuminated and non-illuminated OptoCreVvd2 conditions will separate "
            "in the direction expected from the reference figure."
        ),
        weakening_result=(
            "The light and dark conditions do not reproducibly separate, or their "
            "difference is opposite to the reference pattern."
        ),
        interpretation_risk=(
            "A failed replication could reflect unfamiliarity with the OptoWell "
            "workflow rather than failure of the biological system."
        ),
    ),
    "250715_aqm_optowell_trial_r2": HypothesisDraft(
        title="Added controls isolate OptoCre light inactivation",
        statement=(
            "OptoCreVvd2 will retain the reference light-inactivation response when "
            "the IPTG-inducible RFP and constitutive Cre-cutting controls behave as "
            "expected."
        ),
        prediction=(
            "The RFP control will respond to IPTG, the Cre control will demonstrate "
            "reporter cutting, and the OptoCreVvd2 conditions will show a distinct "
            "light-dependent response."
        ),
        weakening_result=(
            "The controls work but OptoCreVvd2 has no light-dependent separation, "
            "or failed controls leave the light effect uninterpretable."
        ),
        interpretation_risk=(
            "Control failure would confound light regulation with induction or "
            "reporter-function failure."
        ),
    ),
    "250722_aqm_optowell_trial_r3": HypothesisDraft(
        title="The inducible RFP control recovers on rerun",
        statement=(
            "The prior inducible-RFP control failure was run-specific rather than "
            "an intrinsic inability of the strain to respond to IPTG."
        ),
        prediction=(
            "The rerun will restore a reproducible IPTG-dependent RFP increase, "
            "making the OptoCreVvd2 light comparison interpretable."
        ),
        weakening_result=(
            "The RFP control again fails to respond despite an otherwise successful "
            "run, favoring a strain- or construct-specific problem."
        ),
        interpretation_risk=(
            "A single successful rerun would not by itself identify which protocol "
            "difference caused the earlier failure."
        ),
    ),
    "250805_aqm_BglBrick_replication_r1": HypothesisDraft(
        title="BglBrick RFP constructs reproduce IPTG dose responses",
        statement=(
            "pBbS5a-rfp and pBbA5k-rfp will produce reproducible, IPTG-dependent RFP "
            "dose responses consistent with the qualitative behavior reported by "
            "Lee et al."
        ),
        prediction=(
            "Reporter output will change systematically across IPTG concentrations "
            "for both constructs, with induced conditions separated from baseline."
        ),
        weakening_result=(
            "Neither construct shows a reproducible concentration-dependent response "
            "or the pBbS5a-rfp induction problem persists."
        ),
        interpretation_risk=(
            "Differences from the publication could arise from strain, growth, or "
            "measurement conditions rather than promoter behavior alone."
        ),
    ),
    "250812_aqm_BglBrick_replication_r2_reader": HypothesisDraft(
        title="Single-clone replicates clarify incubation effects",
        statement=(
            "Using one clone with technical replicates will reduce within-condition "
            "variability enough to resolve whether overnight plate-reader versus "
            "shaker incubation changes the BglBrick dose response."
        ),
        prediction=(
            "Technical replicates will cluster within each incubation method, while "
            "any method-dependent difference will be reproducible across the IPTG "
            "dose series."
        ),
        weakening_result=(
            "Replicates remain highly variable or the two incubation methods cannot "
            "be distinguished beyond that variability."
        ),
        interpretation_risk=(
            "One clone improves precision but does not measure biological "
            "clone-to-clone variation."
        ),
    ),
    "250903_aqm_optowell_trial_4e_r1": HypothesisDraft(
        title="OptoCreVvd2 reproduces the Figure 4e time-series response",
        statement=(
            "OptoCreVvd2 will produce a time-dependent, light-regulated reporter "
            "trajectory with the qualitative behavior reported in Sheets et al. "
            "Figure 4e."
        ),
        prediction=(
            "Illuminated and control trajectories will diverge over time in the "
            "reference direction rather than remaining overlapping."
        ),
        weakening_result=(
            "The trajectories do not reproducibly separate over time or separate in "
            "the opposite direction."
        ),
        interpretation_risk=(
            "A time-dependent difference could reflect growth or measurement drift "
            "unless the corresponding controls remain stable."
        ),
    ),
    "250909_aqm_optowell_optimization_r1": HypothesisDraft(
        title="OptoCre output has a usable light-intensity window",
        statement=(
            "The Apollo OptoWell light-intensity response will contain a usable "
            "range that drives OptoCreVvd2 output without the growth impairment "
            "expected at substantially higher intensity than the published system."
        ),
        prediction=(
            "Reporter response will vary with intensity, while the highest tested "
            "intensities may reduce OD600 or fail to improve system output relative "
            "to lower intensities."
        ),
        weakening_result=(
            "Reporter output and growth are indistinguishable across intensities, or "
            "all intensities that alter output also compromise growth."
        ),
        interpretation_risk=(
            "Nominal percent intensity may not translate directly to the irradiance "
            "used in the published OptoWell system."
        ),
    ),
    "250926_aqm_redmap_replication_r1": HypothesisDraft(
        title="OptoCre-REDMAP reproduces light-dependent activation",
        statement=(
            "The OptoCre-REDMAP system will produce a light-dependent reporter "
            "response consistent with Jafarbeglou et al. Figure 2c."
        ),
        prediction=(
            "Activated and non-activated REDMAP conditions will show reproducibly "
            "different reporter outputs in the reference direction."
        ),
        weakening_result=(
            "Light exposure does not separate the REDMAP conditions or produces a "
            "response inconsistent with the reference figure."
        ),
        interpretation_risk=(
            "A first-use failure cannot distinguish construct failure from an "
            "unoptimized OptoCre-REDMAP protocol."
        ),
    ),
    "251002_aqm_redmap_replication_r2_90": HypothesisDraft(
        title="The REDMAP activation response is recoverable on rerun",
        statement=(
            "The failed 250926 induction was run-specific, and a repeated REDMAP "
            "experiment will recover the light-dependent Figure 2c response."
        ),
        prediction=(
            "The rerun will show a reproducible separation between activated and "
            "non-activated REDMAP conditions."
        ),
        weakening_result=(
            "Induction fails again under the repeated setup, favoring a persistent "
            "construct, reagent, or protocol limitation."
        ),
        interpretation_risk=(
            "A successful rerun would establish recoverability but not identify the "
            "cause of the first failure."
        ),
    ),
    "251009_aqm_redmap_replication_r3": HypothesisDraft(
        title="Hellen's RMCre-CTG-PCB plasmid restores REDMAP activation",
        statement=(
            "Replacing the previously unsuccessful plasmid with Hellen's "
            "RMCre-CTG-PCB plasmid will restore a light-dependent REDMAP response."
        ),
        prediction=(
            "Conditions containing the replacement plasmid will show activated versus "
            "non-activated reporter separation absent from the two prior runs."
        ),
        weakening_result=(
            "The replacement plasmid does not produce a reproducible light-dependent "
            "response."
        ),
        interpretation_risk=(
            "Any improvement cannot be assigned solely to the plasmid if other run "
            "conditions also changed."
        ),
    ),
    "251016_aqm_redmap_mic_5b_r1": HypothesisDraft(
        title="REDMAP activation shifts the chloramphenicol dose response",
        statement=(
            "OptoCre-REDMAP activation will produce a reproducible shift in growth "
            "across chloramphenicol concentrations consistent with Jafarbeglou et "
            "al. Figure 5b."
        ),
        prediction=(
            "Activated and control conditions will form distinguishable "
            "chloramphenicol dose-response curves rather than one overlapping curve."
        ),
        weakening_result=(
            "The dose-response curves overlap across activation states or do not show "
            "a coherent antibiotic-concentration response."
        ),
        interpretation_risk=(
            "Growth differences can be confounded by inoculum, plate, and light "
            "effects that are independent of recombination."
        ),
    ),
    "251023_aqm_redmap_mic_5b_r2": HypothesisDraft(
        title="OptoPlate 96 improves REDMAP MIC replication",
        statement=(
            "Running the REDMAP MIC assay on the OptoPlate 96 will yield an "
            "activation-dependent chloramphenicol response closer to the published "
            "Figure 5b pattern than the 251016 setup."
        ),
        prediction=(
            "The activated and control dose-response curves will separate more "
            "consistently across chloramphenicol concentrations than in the prior run."
        ),
        weakening_result=(
            "The OptoPlate 96 run remains inconsistent with the reference or offers "
            "no clearer activation-dependent separation than 251016."
        ),
        interpretation_risk=(
            "Improvement under supervised rerunning would not isolate the plate "
            "platform as the causal change."
        ),
    ),
    "251030_aqm_redmap_mic_5b_r3": HypothesisDraft(
        title="Confirmed PCB plasmid restores the REDMAP MIC phenotype",
        statement=(
            "Using the original confirmed-PCB plasmid will recover the expected "
            "activation-dependent chloramphenicol response, while the additional "
            "strains will reveal whether the response is construct-specific."
        ),
        prediction=(
            "The confirmed-PCB strain will show the clearest separation between "
            "activated and control MIC curves; strains lacking the functional system "
            "will not reproduce that separation."
        ),
        weakening_result=(
            "The confirmed-PCB plasmid does not restore the response or all strains "
            "change similarly regardless of REDMAP configuration."
        ),
        interpretation_risk=(
            "Strain-specific growth differences could mimic changes in antibiotic "
            "susceptibility."
        ),
    ),
    "251112_aqm_cre_control_e8a_r1": HypothesisDraft(
        title="The Cre controller is tight when uninduced",
        statement=(
            "The chemically inducible Cre strain will have low uninduced recombination "
            "and an inducer-dependent increase in reporter switching."
        ),
        prediction=(
            "Uninduced wells will remain near the unswitched baseline, while increasing "
            "inducer will produce a systematic change in the recombination reporter."
        ),
        weakening_result=(
            "Uninduced wells show substantial switching or induced conditions do not "
            "separate reproducibly from baseline."
        ),
        interpretation_risk=(
            "Reporter or strain failure could appear as tight regulation if the system "
            "is incapable of switching."
        ),
    ),
    "251113_aqm_redmap_replication_r4": HypothesisDraft(
        title="The original RMCre-CTG-PCB aliquot restores partial Figure 2c",
        statement=(
            "The 250917 RMCre-CTG-PCB aliquot will produce a light-dependent REDMAP "
            "response in the partial Figure 2c replication."
        ),
        prediction=(
            "Activated and non-activated conditions carrying the original plasmid will "
            "show reproducible reporter separation."
        ),
        weakening_result=(
            "The original plasmid conditions remain indistinguishable across light "
            "states."
        ),
        interpretation_risk=(
            "A partial figure replication may establish activation without testing the "
            "full published condition structure."
        ),
    ),
    "251118_aqm_cre_control_e8a_r2": HypothesisDraft(
        title="Correct inducer pairing resolves the Cre control failure",
        statement=(
            "If the prior plates were mislabeled or switched, each Cre strain will "
            "respond preferentially to its correct inducer when both inducer assignments "
            "are tested."
        ),
        prediction=(
            "A strain-by-inducer interaction will identify one pairing that restores "
            "dose-dependent reporter switching while the flipped pairing does not."
        ),
        weakening_result=(
            "Neither inducer pairing restores a coherent response, or both strains "
            "respond identically to both assignments."
        ),
        interpretation_risk=(
            "A pairing difference could reflect inducer toxicity or reporter behavior "
            "rather than plate identity alone."
        ),
    ),
    "251125_aqm_cre_control_e8a_r3": HypothesisDraft(
        title="Fresh transformants recover tight Cre induction",
        statement=(
            "Newly transformed plates will restore low uninduced activity and a "
            "reproducible inducer-dependent Cre reporter response."
        ),
        prediction=(
            "Fresh transformants will show consistent technical replicates, low basal "
            "switching, and separation of induced from uninduced conditions."
        ),
        weakening_result=(
            "Fresh transformants retain high basal activity or fail to respond to "
            "inducer."
        ),
        interpretation_risk=(
            "Recovery would implicate prior biological material without identifying "
            "whether transformation, storage, or selection was responsible."
        ),
    ),
    "251204_aqm_redmap_replication_r5": HypothesisDraft(
        title="The full REDMAP condition set reproduces Figure 2c",
        statement=(
            "The complete Figure 2c condition set using the 250917 RMCre-CTG-PCB "
            "aliquot and OptoPlate 96 will reproduce the published light-dependent "
            "REDMAP pattern."
        ),
        prediction=(
            "The full panel will show the expected ordering between activated, dark, "
            "and control conditions rather than only an isolated pairwise difference."
        ),
        weakening_result=(
            "The complete condition set does not produce a coherent light-dependent "
            "pattern consistent with Figure 2c."
        ),
        interpretation_risk=(
            "Agreement in ordering does not by itself establish quantitative agreement "
            "with the published effect size."
        ),
    ),
    "251210_aqm_cre_control_e8a_r4": HypothesisDraft(
        title="Fresh plasmids and reagents restore Cre dose response",
        statement=(
            "Newly transformed plasmids and freshly prepared reagents will restore a "
            "tight, inducer-dependent Cre reporter response."
        ),
        prediction=(
            "Uninduced conditions will remain low and induced conditions will separate "
            "systematically across the dose series with reduced replicate failure."
        ),
        weakening_result=(
            "The refreshed materials still produce high basal activity, no dose "
            "response, or inconsistent controls."
        ),
        interpretation_risk=(
            "Changing plasmids and reagents together prevents attribution to one "
            "specific material."
        ),
    ),
    "251216_aqm_cre_control_e8a_r5": HypothesisDraft(
        title="A validated reporter reveals the Cre controller response",
        statement=(
            "Using Fereshteh's known-functional W4-gfp-PCB reporter will reveal the "
            "expected low-basal, inducer-dependent Cre response if prior failures were "
            "reporter-related."
        ),
        prediction=(
            "The validated reporter will show induced versus uninduced separation and "
            "a coherent dose response."
        ),
        weakening_result=(
            "The known-functional reporter also fails to separate induced and uninduced "
            "conditions."
        ),
        interpretation_risk=(
            "A successful reporter does not by itself show that every prior failure was "
            "caused by the earlier reporter."
        ),
    ),
    "251218_aqm_cre_control_e8a_r6": HypothesisDraft(
        title="The validated Cre reporter response is reproducible",
        statement=(
            "Repeating the experiment with Fereshteh's W4-gfp-PCB reporter will "
            "reproduce the low-basal, inducer-dependent Cre response."
        ),
        prediction=(
            "The repeated dose-response ordering and induced-versus-uninduced "
            "separation will agree with the 251216 run."
        ),
        weakening_result=(
            "The response is absent, reverses, or varies enough that the 251216 result "
            "cannot be reproduced."
        ),
        interpretation_risk=(
            "Agreement across two runs improves reproducibility but may remain limited "
            "to the validated reporter and current batch conditions."
        ),
    ),
    "260123_aqm_pAJM715_trial_r1": HypothesisDraft(
        title="PTac-LacIAM reporter expression is IPTG dependent",
        statement=(
            "The pAJM.715 PTac-LacIAM reporter will show low baseline expression and a "
            "reproducible IPTG-dependent increase consistent with Meyer et al. "
            "Supplementary Figure 11."
        ),
        prediction=(
            "Reporter output will increase systematically across IPTG concentrations "
            "relative to the uninduced baseline."
        ),
        weakening_result=(
            "Uninduced expression is high or reporter output does not change "
            "reproducibly with IPTG."
        ),
        interpretation_risk=(
            "Reporter behavior establishes a promoter baseline but does not directly "
            "predict regulation after assembly into pAQM001."
        ),
    ),
    "260130_aqm_cre_control_e8a_r7": HypothesisDraft(
        title="Serviced reader reproduces the Cre control response",
        statement=(
            "After plate-reader servicing, the 251210 Cre control setup will produce a "
            "valid and reproducible low-basal, inducer-dependent response."
        ),
        prediction=(
            "Controls and dose-response ordering will be internally consistent and "
            "will reproduce the interpretable features of the earlier setup."
        ),
        weakening_result=(
            "Control failures or inconsistent dose-response behavior persist after "
            "servicing."
        ),
        interpretation_risk=(
            "A changed result after servicing cannot be assigned to the instrument if "
            "biological materials also differ."
        ),
    ),
    "260203_aqm_cre_control_e8a_r8": HypothesisDraft(
        title="Corrected controls validate the post-service Cre response",
        statement=(
            "Correcting the control issue from 260130 will preserve the "
            "inducer-dependent Cre response while producing controls that behave as "
            "expected."
        ),
        prediction=(
            "The corrected controls will establish a valid baseline and the Cre dose "
            "series will remain reproducibly separated from it."
        ),
        weakening_result=(
            "Controls remain invalid or the apparent Cre response disappears when the "
            "controls are corrected."
        ),
        interpretation_risk=(
            "If several protocol elements changed, improved controls will not identify "
            "the original error source."
        ),
    ),
    "260204_aqm_pAQM001_trial_r1": HypothesisDraft(
        title="PTac-LacIAM tightens Cre regulation",
        statement=(
            "Replacing PLacUV5-LacI with PTac-LacIAM in pAQM001 will reduce uninduced "
            "Cre activity while retaining an IPTG-dependent response relative to "
            "pBbS5a-Cre."
        ),
        prediction=(
            "pAQM001 will have lower basal reporter switching and a clearer induced-to-"
            "uninduced separation than pBbS5a-Cre."
        ),
        weakening_result=(
            "pAQM001 has equal or greater basal activity, or tighter basal regulation "
            "is accompanied by loss of inducibility."
        ),
        interpretation_risk=(
            "Differences could reflect construct context or expression burden in "
            "addition to promoter-regulator identity."
        ),
    ),
    "260220_aqm_cre_control_e8a_r9": HypothesisDraft(
        title="The prior Cre failures originate in the new plasmids",
        statement=(
            "Fereshteh's pBbS5a-Cre and mCherry reporter will produce the expected Cre "
            "response under the same assay in which the newly made plasmids fail."
        ),
        prediction=(
            "The Fereshteh plasmid pair will show valid induced-versus-uninduced "
            "separation, while the test plasmids will retain the prior defect."
        ),
        weakening_result=(
            "Fereshteh's plasmids fail similarly, or the new plasmids perform "
            "comparably under matched conditions."
        ),
        interpretation_risk=(
            "A plasmid-pair difference does not localize the defect to the controller "
            "versus reporter without additional swapping controls."
        ),
    ),
    "260325_aqm_cre_control_e8a_r10": HypothesisDraft(
        title="New Cre and mCherry plasmid preparations restore function",
        statement=(
            "New preparations of pBbS5a-Cre and pBbAW4k-loxP-mCherry will restore a "
            "low-basal, inducer-dependent recombination response."
        ),
        prediction=(
            "The new plasmid preparations will produce consistent controls and "
            "separation between induced and uninduced reporter states."
        ),
        weakening_result=(
            "The new preparations reproduce the prior control or induction failures."
        ),
        interpretation_risk=(
            "Replacing both plasmids together cannot identify which original plasmid "
            "was defective."
        ),
    ),
    "260331_aqm_cre_control_e8a_r11": HypothesisDraft(
        title="pBbAW4k-loxP-mCherry measurements reproduce on rerun",
        statement=(
            "The pBbAW4k-loxP-mCherry values observed in 260325 reflect reproducible "
            "reporter behavior rather than run-specific measurement error."
        ),
        prediction=(
            "Matched reporter conditions will retain the same qualitative ordering and "
            "similar replicate consistency as 260325."
        ),
        weakening_result=(
            "The reporter values reverse, disappear, or vary enough to contradict the "
            "260325 pattern."
        ),
        interpretation_risk=(
            "Agreement in qualitative ordering does not guarantee quantitative "
            "equivalence across batches."
        ),
    ),
    "260408_aqm_cre_control_e8a_r12": HypothesisDraft(
        title="PTac-LacIAM improves basal repression across clones",
        statement=(
            "Both pBbS[Tac]a-LacIAM-RFP clones will show lower uninduced reporter "
            "expression while retaining IPTG inducibility relative to the "
            "PLacUV5-LacI pBbS5a-RFP control."
        ),
        prediction=(
            "The two PTac-LacIAM clones will agree with each other and show improved "
            "induced-to-uninduced separation relative to pBbS5a-RFP."
        ),
        weakening_result=(
            "The PTac-LacIAM clones have no basal-regulation advantage, lose "
            "inducibility, or disagree substantially with each other."
        ),
        interpretation_risk=(
            "Clone differences could reflect assembly or copy-number variation rather "
            "than promoter architecture."
        ),
    ),
    "260416_mCherry_rep_test_r1": HypothesisDraft(
        title="The simplified cut mCherry reporter is a comparable control",
        statement=(
            "The newly simplified cut mCherry reporter will provide a positive-control "
            "response comparable to the prior PCB-containing cut reporter across the "
            "inducer dose assay."
        ),
        prediction=(
            "The new and prior cut reporters will show the same qualitative dose-"
            "response ordering and similar separation from uncut controls."
        ),
        weakening_result=(
            "The simplified reporter loses the expected positive-control response or "
            "behaves qualitatively differently from the prior reporter."
        ),
        interpretation_risk=(
            "Comparable fluorescence does not establish that reporter maturation or "
            "stability is identical."
        ),
    ),
    "260515_nluc_test_r1": HypothesisDraft(
        title="The Synergy H1 resolves NanoLuc luminescence",
        statement=(
            "The Synergy H1 plate reader will distinguish NanoLuc/FFz signal from "
            "background over a usable, non-saturated measurement range in E. coli."
        ),
        prediction=(
            "NanoLuc plus substrate conditions will exceed negative controls, and at "
            "least one tested acquisition setting will preserve separation without "
            "clipping the strongest signal."
        ),
        weakening_result=(
            "Signal cannot be separated from background or every setting is either "
            "insensitive at low signal or saturated at high signal."
        ),
        interpretation_risk=(
            "A usable instrument range does not by itself establish that NanoBiT "
            "complementation will have adequate signal-to-background."
        ),
    ),
    "260528_nluc_test_r2": HypothesisDraft(
        title="NanoLuc activity decays measurably over two hours",
        statement=(
            "NanoLuc/FFz luminescence will decline over a two-hour readout with a "
            "trajectory that permits estimation of an apparent activity half-life."
        ),
        prediction=(
            "Time-series luminescence will show a coherent decay from its early signal "
            "rather than remaining flat or varying without temporal structure."
        ),
        weakening_result=(
            "The signal does not decay over the observation window or variability "
            "prevents a stable decay estimate."
        ),
        interpretation_risk=(
            "The apparent half-life may combine substrate depletion, enzyme activity, "
            "cell physiology, and measurement effects."
        ),
    ),
    "260602_nluc_test_r3": HypothesisDraft(
        title="Enzyme amount changes long-term NanoLuc dynamics",
        statement=(
            "NanoLuc/FFz signal will decay over the 18-hour readout, and enzyme amount "
            "will alter the initial signal or subsequent activity trajectory."
        ),
        prediction=(
            "Conditions with different enzyme amounts will produce distinguishable "
            "time-series amplitudes or decay behavior while retaining coherent "
            "within-condition trajectories."
        ),
        weakening_result=(
            "All enzyme-amount conditions overlap across time or long-term variability "
            "prevents estimation of decay behavior."
        ),
        interpretation_risk=(
            "Long-term trajectories can reflect growth and substrate availability in "
            "addition to enzyme quantity."
        ),
    ),
    "260609_nbit_test_r1": HypothesisDraft(
        title="PKA interaction drives NanoBiT complementation",
        statement=(
            "Co-expression of LgBiT-PRKAR2A and SmBiT-PRKACA will produce FFz-dependent "
            "luminescence above split-fragment/background controls, consistent with "
            "PKA protein interaction."
        ),
        prediction=(
            "The paired PKA NanoBiT condition will separate from controls while the "
            "lower-copy LgBiT configuration limits background relative to a fully "
            "active NanoLuc reference."
        ),
        weakening_result=(
            "The paired condition does not exceed controls or control/background signal "
            "is too large to attribute separation to complementation."
        ),
        interpretation_risk=(
            "Luminescence complementation can reflect fragment proximity or expression "
            "differences without proving the intended interaction mechanism."
        ),
    ),
    "260610_nbit_test_r2": HypothesisDraft(
        title="Removing the Optofilm improves NanoBiT FFz kinetics",
        statement=(
            "Removing the Optofilm will improve oxygen exchange and thereby increase or "
            "prolong the NanoBiT/FFz luminescence response relative to 260609."
        ),
        prediction=(
            "Uncovered wells will show higher early signal, slower signal loss, or more "
            "consistent trajectories than the film-covered prior run."
        ),
        weakening_result=(
            "Removing the film does not improve the signal trajectory or changes all "
            "conditions in a way unrelated to NanoBiT/FFz activity."
        ),
        interpretation_risk=(
            "Cross-run differences could arise from substrate, cell state, or handling "
            "rather than oxygen exchange alone."
        ),
    ),
    "260617_nbit_test_r3": HypothesisDraft(
        title="FFz equilibration stabilizes the NanoBiT readout",
        statement=(
            "Waiting 30 minutes after FFz addition will reduce the early transient and "
            "yield more stable, interpretable NanoBiT trajectories over four hours."
        ),
        prediction=(
            "The first measured points will be less variable and subsequent paired-PKA "
            "and control trajectories will separate consistently."
        ),
        weakening_result=(
            "The equilibration delay does not reduce early variability or causes loss "
            "of the informative signal before measurement begins."
        ),
        interpretation_risk=(
            "Greater stability after waiting may sacrifice information about the true "
            "initial reaction kinetics."
        ),
    ),
    "260630_nbit_test_r4": HypothesisDraft(
        title="Promoter activity changes initial NanoBiT kinetics",
        statement=(
            "Changing both NanoBiT fusion constructs to the J23114 promoter will alter "
            "the initial FFz luminescence trajectory relative to the previous promoter "
            "configuration."
        ),
        prediction=(
            "Immediate four-hour readout will reveal promoter-dependent differences in "
            "initial amplitude or decay between paired-PKA and control conditions."
        ),
        weakening_result=(
            "The J23114 trajectories are indistinguishable from the previous promoter "
            "configuration or remain dominated by background."
        ),
        interpretation_risk=(
            "A promoter-associated signal difference may reflect expression burden or "
            "fragment stoichiometry rather than interaction strength."
        ),
    ),
    "260703_nbit_test_r5": HypothesisDraft(
        title="Promoter and starting density define cleaner NanoBiT dynamics",
        statement=(
            "NanoBiT trajectories will depend on promoter configuration and starting "
            "OD600, with at least one combination improving paired-PKA separation from "
            "controls without obscuring the early kinetics."
        ),
        prediction=(
            "The promoter-by-OD600 conditions will produce distinguishable signal-to-"
            "background and time-course behavior, allowing one condition set to be "
            "identified as the cleanest readout."
        ),
        weakening_result=(
            "All promoter and OD600 combinations overlap, or apparent improvement is "
            "driven only by nonspecific background or saturation."
        ),
        interpretation_risk=(
            "Starting OD600 changes cell number and physiology simultaneously, so it "
            "does not isolate promoter effects."
        ),
    ),
    "260715_mag_test_r1_opaque": HypothesisDraft(
        title="Blue light drives Mag-dependent NanoBiT complementation",
        statement=(
            "At least one LgBiT/SmBiT-pMagFast1/nMagHigh1 orientation will produce a "
            "larger 460-nm-light-dependent luminescence response than its dark control "
            "with a usable kinetic range."
        ),
        prediction=(
            "One fusion orientation will show reproducible light-versus-dark separation "
            "and interpretable time-dependent signal on at least one tested plate type."
        ),
        weakening_result=(
            "Neither orientation separates light from dark, or plate/readout effects "
            "prevent the Mag-dependent response from being resolved."
        ),
        interpretation_risk=(
            "Plate-dependent optical signal can change apparent dynamic range without "
            "changing Mag binding itself."
        ),
    ),
    "260721_mag_test_r2": HypothesisDraft(
        title="Mag NanoBiT activation is resolvable on a black clear-bottom plate",
        statement=(
            "A black clear-bottom 96-well plate will support detection of increased "
            "NanoBiT luminescence after 460-nm illumination of the Mag fusion system "
            "relative to dark controls."
        ),
        prediction=(
            "Illuminated Mag conditions will develop a reproducible time-series "
            "separation from matched non-illuminated conditions."
        ),
        weakening_result=(
            "Light and dark Mag trajectories remain overlapping or plate background "
            "prevents a usable comparison."
        ),
        interpretation_risk=(
            "A light-dependent luminescence difference may include direct optical or "
            "substrate effects in addition to Mag association."
        ),
    ),
    "260804_mag_test_r3": HypothesisDraft(
        title="Post-exposure FFz reveals the true Mag light response",
        statement=(
            "Adding FFz after 460-nm exposure will reduce spurious dark-condition "
            "luminescence attributed to BRET while preserving a larger and more "
            "persistent light-dependent Mag NanoBiT response."
        ),
        prediction=(
            "The post-exposure-substrate workflow will show lower dark/background "
            "signal and clearer separation of illuminated Mag conditions over the "
            "long-term readout."
        ),
        weakening_result=(
            "Dark-condition signal remains high, light-dark separation does not "
            "improve, or delayed substrate addition also removes the illuminated "
            "response."
        ),
        interpretation_risk=(
            "Lower dark signal after delayed FFz could reflect reaction timing rather "
            "than elimination of BRET-mediated Mag binding."
        ),
    ),
}
