# Fictional temporal learning

This exercise uses synthetic generic entities and measurements only. It is not migraine data, a clinical forecast or a production-ready feature pipeline.

## Generation and point-in-time features

Seed 42 generates six entities over 100 UTC days. Each daily fictional measurement combines a weekly sine wave, a small upward trend and Gaussian noise. Events are sampled with a probability influenced by the same-day synthetic signal; this is a toy generating assumption, not a causal or clinical claim. A measurement may be missing, delayed 30 hours, or revised 48 hours after availability. Outcome observation coverage is independently omitted on some days. The dataset contains 588 observation-version rows, 83 fictional events and 600 candidate cutoffs for the default seed.

For prediction at t, records require observed_at < t, available_at <= t and revised_at <= t. For each observation timestamp, only its latest revision available by t is used. Entity histories never cross. Windows [t−3d,t), [t−7d,t), [t−14d,t), [t−30d,t) produce means, sample standard deviations, min/max, recorded-event sums and distinct observed-day coverage. The latest-observation lag and EWM are observation-count based; expanding mean uses all available history. Time since an observed event is unknown when none exists. UTC weekday sine/cosine are cyclic features. Missing historical event counts are not filled as negatives.

## Target and evaluation

Target 1 means a new onset in (t,t+24 elapsed hours], provided the fictional outcome-coverage intervals completely cover the horizon. An event ongoing at t is ineligible; incomplete horizon coverage is unknown and excluded, never treated as negative. The synthetic generator provides a complete event/coverage oracle to construct labels; real-world event ascertainment, event-time uncertainty, availability and missing coverage need independent validation. Elapsed 24 hours differs from local calendar days and daylight-saving boundaries.

For seed 42, 543 of 600 cutoffs were eligible, 57 unknown and zero ongoing; label-coverage fraction was 90.5%. Four entities form a known-entity chronological train/validation/future-test split (232/57/75 eligible periods); two different entities supply 35 later future periods for unseen-entity evaluation. Target intervals ending beyond a split boundary are purged. Expanding and rolling fold generators support walk-forward refitting; caller must actually refit per fold. Model candidates are selected by earlier chronological validation Brier score, with imputation/scaling fitted only on training, then refit on train+validation before later tests. No random row-level validation, calibration or threshold search is used.

### Fictional held-out results

| Model | Known future accuracy / recall / ROC-AUC / Brier / false alarms per period | Unseen future accuracy / recall / ROC-AUC / Brier / false alarms per period |
|---|---|---|
| Prevalence | .853 / 0 / .500 / .126 / 0 | .886 / 0 / .500 / .101 / 0 |
| Recent recorded frequency | .840 / 0 / .602 / .136 / .013 | .886 / 0 / .460 / .118 / 0 |
| Logistic | .853 / 0 / .518 / .128 / 0 | .886 / 0 / .758 / .095 / 0 |
| Forest | .853 / 0 / .540 / .127 / 0 | .886 / 0 / .500 / .105 / 0 |
| Boosting | .853 / 0 / .542 / .126 / 0 | .886 / 0 / .581 / .106 / 0 |

Precision and F1 are also zero for all five at the fixed .5 threshold in these fictional evaluations; see the command output for full metrics including average precision. Accuracy alone hides failure to predict any positives. Small evaluation samples and a contrived generator do not support a real-world performance inference.

## Sequence preparation and limitations

Seven-slot UTC daily histories are shaped samples × timesteps × features; the first 12 eligible examples yield (12,7,1), with a same-shaped boolean observation mask. IDs and cutoff timestamps remain available internally. Each sequence uses as-of versions for one entity; missing slots are zero placeholders accompanied by false masks. No neural sequence model is implemented.

The code is pedagogical: it has not been audited for concurrent use, heterogeneous time zones, large datasets, uncertain onsets, observation-version conflicts beyond its explicit checks, informative missingness or real-world censoring. The fictional signal and labels are intentionally simplified. Real MigraMind work needs approved data, trustworthy historical versions and availability times, validated coverage and outcomes, participant/time-separated external evaluation, privacy review and independent clinical assessment.

Reproduce:

    cd <repository-root>\ml
    .\.venv\Scripts\python.exe -m src.learning.temporal

Open the three executed 12–14 notebooks in an installed notebook viewer. They were executed with local kernels, not a Jupyter server; kernel communication warned it was unencrypted and contained only fictional data.