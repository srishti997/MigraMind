# Actual migraine research readiness

Review: 12 December 2026. Independent personal project in India, not university-sponsored. The user states local-only exploratory use, no reidentification, raw redistribution or clinical treatment recommendations. No formal institutional approval or exemption is claimed. This review did not open, hash, copy or inspect downloaded clinical files or access the protected research directory.

## Decisions: keep three outcomes distinct

| Objective | Previously researched candidate and status | Required evidence before use |
|---|---|---|
| A. New migraine onset in the next 24 **elapsed** hours | [Zutsu Note](https://zutsu-note.com/en-us/for-researcher) was described as longitudinal, with daily headache records and explicitly recorded headache-free days. It is the strongest identified lead, but migraine-specific onset, complete coverage, access and suitability for exact 24-hour onset are not established. Previously reported counts, access conditions, fees and provider policy require re-verification. | Verify individual-linked onset/end and time zone, recorded vs missing negatives, continuous horizon coverage, known ongoing events, observation/availability/revision timestamps, participant-separated and forward-time evaluation, independent-researcher eligibility, terms, retention and downstream permissions. |
| B. Migraine occurrence on the next **calendar day** | [Nerivio study](https://www.neurology.org/doi/10.1212/WN9.0000000000000144) reported longitudinal daily diary data and next-day migraine occurrence; prior review reported 53,065 users and request-based access. Those claims, access window and current provider terms must be re-verified. Next-day occurrence is not necessarily a new onset or a rolling 24-hour outcome. | Verify day boundary/time zone, explicit no-event versus missing days, entity linkage, availability/revision times, selection and missingness, requester eligibility and permitted research/product uses. Evaluate future time and participant-held-out settings separately. |
| C. COMPETE 12-week treatment response | [Dryad COMPETE](https://datadryad.org/dataset/doi:10.5061/dryad.2rbnzs84m) describes participant-level trial summaries for a selected migraine plus patent-foramen-ovale population. The user reports files downloaded and CC0 verified; this review did not independently inspect the files or license evidence. This is not a daily forecasting dataset. | Verify the actual dictionary and release, baseline cutoff, participant IDs, group coding and `rrydl` 1=responder/2=non-responder/missing=unknown. Confirm the publication's >=50% reduction definition and time window against the files. Assess participant-level missingness and eligibility without treating post-baseline flags as baseline features. |

Prior BioCer metadata indicated its minimum dataset was neither public nor available on request; BE-HOME files were restricted and reported outcome aggregates were monthly. Re-check access and terms before relying on these older findings. No provider was contacted. Zutsu and Nerivio drafts are in [ML_DATA_ACCESS_REQUESTS.md](ML_DATA_ACCESS_REQUESTS.md); independent-researcher eligibility and any needed ethics pathway are unresolved.

## Track A: longitudinal forecasting

**Status: no authorized, verified suitable longitudinal dataset.** Explicit time-aware example code exists, but simulated outcomes and coverage are not evidence that a real source observes negatives or has trustworthy as-of timestamps. Determine whether the research question is A or B first. If the user chooses A, request metadata or access for Zutsu only with separate authorization; if B, evaluate the Nerivio request. Obtain a dictionary and permission terms before acquiring participant data. Reject any source that cannot establish the relevant target, coverage and timestamps instead of treating missing diary days as negative observations.

Before training, define an as-of prediction cutoff, label horizon, event and ongoing-event rules, availability and revisions, coverage, eligibility, participant-separated/temporal validation, feature provenance and leakage audit. Run inference only as a research experiment, with no application integration.

## Track B: COMPETE

**Status: source files reported downloaded; real inspection remains blocked.** A fictional legacy XLS workbook was successfully generated with xlwt and read with xlrd in a prior test. Existing documentation elsewhere saying legacy parsing was never tested is historical and superseded for that synthetic test only. The actual release, workbook sheets, dictionary and schema remain unexamined. The user reports a protected local directory, owner/SYSTEM/Administrators access, removed sandbox-group grant, inheritance protection and active BitLocker; none was independently inspected in this review. Automatic backup coverage is still unknown.

`ml/src/compete/local_ingestion.py` has `EXECUTION_BLOCKED=True` and unconditionally refuses CLI execution without opening supplied paths. The fictional-only in-memory helper checks a narrowly assumed two-file inventory, but no enforceable Windows parser memory/time sandbox, actual-source identity, full dictionary validation or comprehensive output-disclosure review is implemented. ZIP byte checks alone do not make workbook parsing safe. The separate small-cell helper is not automatically applied to all aggregate outputs and cannot prevent differencing between reports. Keep the block enabled.

Candidate baseline features are age, sex, BMI category, migraine duration and aura, baseline migraine days/attacks and MSQ scores, shunt grade, medical history and prior treatment; assigned treatment is a separate conditional-prediction configuration. Exact names, availability and timing are provisional. Exclude participant identifiers, follow-up outcomes, target-derived fields, adverse events and post-baseline population flags from predictors; determine the cohort and missing target policy independently. Prediction of observed response, prediction conditional on assigned treatment, estimation of individual treatment benefit and treatment recommendation are different tasks.

## User actions and minimal sequence

1. **Decide the immediate question:** COMPETE response research can proceed independently of migraine-onset forecasting; choose it only if the trial-specific outcome is useful.
2. **Resolve privacy and ethics for the actual independent Indian use:** check the dataset's published license/consent scope, identifiability and applicable requirements; obtain professional or repository clarification where needed. Do not claim university affiliation, approval or exemption. User reports CC0 and consent; preserve that as user-reported until the relevant evidence is verified.
3. **Check backup coverage:** inspect Windows Backup, File History, OneDrive and other configured sync/backup applications for both Downloads and the research location. Decide retention and protected handling. Do not infer no backup from a missing running process.
4. **Authorize a narrowly scoped next step:** if the above are resolved and the user wants COMPETE, separately authorize implementation and review of the smallest bounded local ingestion path. Confirm resource limits, source/member verification, dictionary handling and aggregate disclosure; do not enable the existing blocked CLI merely by assertion.
5. **Authorize inspection separately:** after the path is reviewed, explicitly authorize local validation of the named files; report only appropriately disclosed aggregates. Do not execute supplied SAS code or upload records.
6. **Before modeling:** verify actual row-level schema and target, timing, cohort and outcome coverage; predefine analysis and train/validation/test or appropriate CV partitions. Exclude leakage and preserve unknowns. Obtain separate authorization to train.

For longitudinal research, prepare a provider access request only after the user chooses the objective and authorizes contact. Provider permission, data dictionary and actual temporal suitability are gates, not assumed facts.

## Reusable components and required adaptation

| Component | Present assumption or limit | Required work before real data |
|---|---|---|
| Schema/target validation | Fictional DataFrames and provisional names; legacy XLS tested only with fictional workbook | Confirm actual schema, codes, workbook/dictionary version, types and cohort; review safe parser limits. |
| Missingness and preprocessing | Training-fitted imputation examples; unknown categories ignored | Characterize real missingness, retain masks and unknown labels, fit transforms within each training fold, validate clinically sensible representations. |
| Allowlists and participant separation | Synthetic names and IDs; separate conditional-treatment option | Verify baseline availability and ID joins; exclude target, post-baseline flags and outcomes; enforce disjoint participants where appropriate. |
| As-of and temporal target | Fictional UTC records and oracle coverage; revisions simplified | Establish actual event/availability/revision times, time zones, coverage and ongoing-event semantics; avoid assuming daily absence is negative. |
| Temporal validation and sequences | Purged educational folds and UTC daily masked slots | Adapt to dataset observation intervals, label availability, censoring and entity/time splits; independently test no future leakage. |
| Classical/recurrent models | Wine and synthetic-only examples, very small datasets | Use a prespecified protocol, appropriate baselines, nested selection, independent evaluation, calibrated reporting and realistic sample-size checks. |
| Calibration and thresholds | Wine OOF examples; recurrent example reuses a small validation set | Fit exclusively inside training-derived folds; set application-specific objectives before evaluation and assess uncertainty. |
| Explainability and uncertainty | Illustrative feature importance/PDP and fixed-prediction bootstrap | Address correlations, leakage, participant-level/temporal resampling, calibration and external validation; avoid causal claims. |

## Before application integration

Research performance alone is insufficient. Require legitimate intended use and data/model rights, independent privacy/security review, appropriate external and prospective validation, calibration and subgroup/uncertainty analysis, clinical and regulatory assessment where applicable, and explicit product approval. No real patient prediction or treatment recommendation is authorized by this readiness report.