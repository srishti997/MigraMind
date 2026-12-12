# Candidate features and application mapping

These are hypotheses for a future approved dataset, not an implementation, causal claim or medical recommendation. Start with a fixed prediction cutoff t and an immutable as-of snapshot strictly before t. Record observation time, receipt time, update time and provenance separately where possible; a date or current editable snapshot alone cannot prove a value was available at t. All transformations and imputations must be fit within training folds.

| Candidate | Existing fields / source | Pre-cutoff and missingness constraints |
|---|---|---|
| Previous episode counts / rate | `Episode.started_at`, `date`, `ended_at`, `timezone_name`; `backend/research/dataset.py` | Compare 3, 7, 14 and 30 elapsed-day histories. Use observed onset counts and coverage denominators; do not convert missing days to zeros. Merge overlapping events by protocol. Date-only observations cannot establish exact onset. |
| Time since prior onset | `Episode.started_at` | Only known pre-t onset available in snapshot; absent prior records is unknown, not time infinity. Unknown ends can make at-risk state unresolved. |
| Historical severity | `Episode.severity` | Prior values only if recorded and available before t, with available/missing counts. Zero is recorded zero, not missing; do not use eventual severity of the target event. |
| Rolling sleep | `Wellness.sleep_hours`, `sleep_quality`, `date`, `recorded_at`, `timezone_name` | Review 3/7/14/30-day windows; ensure measurements and revisions were available before t. Report missing and age; a daily aggregate is not an exact exposure timestamp. |
| Rolling stress / wellness | `Wellness.stress`, `hydration_ml`, `screen_hours`, `missed_meals` | Same cutoff, provenance and window rules. No causal trigger attribution. |
| Early symptoms | `EarlySymptom.symptom`, `onset_at`, `recorded_at` | Include only observations recorded and available before t. Symptoms do not establish a prodrome, and may overlap an ongoing episode. |
| Daily status and coverage | `DailyCheckin.values`, date/timezone, revisions and `Wellness.episode_observation` | Distinguish explicit no_migraine/no_episode from unknown, missing, incomplete, conflicting and retrospective reports. Preserve historical versions and confirmation timing. |
| Medication, duration and notes | `Episode.medications`, `duration`, `ended_at`, notes | Consider prior-event values only if known before t; exclude target-event treatment, eventual duration, future notes and revisions. Free text/location are sensitive and out of initial scope. |

Existing `backend/research/dataset.py` is already a prototype with 7/30-day counts, prior wellness, stress mean and early-symptom counts; it excludes date-only or unresolved episode history for point-in-time preparation. Its `build_dataset` uses a fixed elapsed 24-hour horizon and requires explicit coverage. `backend/research/account_foundation.py` explicitly says a current snapshot cannot reconstruct historical knowledge. `backend/app/research_quality.py` flags incomplete/conflicting days and reports no verified outcomes. These do not establish production readiness or a usable research cohort.

Dataset review must define timezone, timestamp granularity, missingness, observability, label lag, same-event overlap, data revisions/deletions, units, per-participant grouping and train/test cutoff before mapping. 3/7/14/30-day choices are research candidates, not claims that each is present or sufficient.
