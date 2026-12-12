# Migraine forecasting research plan

Status: documentation-only feasibility, 11 December 2026. No dataset has been accepted, no participant data has been obtained, and no model has been trained or integrated. A proposed forecast is research, not a medical capability, risk score, treatment recommendation or validated patient-facing claim. The existing local product and static portfolio remain unchanged.

## Candidate targets

| Target | Definition and relation to current fields | Feasibility |
|---|---|---|
| New migraine onset within next 24 elapsed hours | At cutoff t, a new distinct migraine onset in [t, t+24h); exclude ongoing or unresolved attacks at t; require known at-risk and full outcome coverage. | Primary research target. `Episode.started_at` and `ended_at` can encode timed events, but date-only records, uncertain ends and revisions cannot establish this target. A closed horizon must have verified ascertainment; missing is not negative. |
| Next local-calendar-day migraine occurrence | Any migraine on next civil day in participant timezone; day length may vary at DST. | Alternate research target when diary has explicit complete days. Not interchangeable with elapsed 24h or new onset; may include persistence. |
| Persistence | Migraine active at cutoff continues into a subsequent period. | Separate conditional task, requiring verified active interval and resolution. Not an onset forecast. |
| Headache occurrence | Any headache in the horizon, potentially non-migraine. | Separate target; existing daily status is migraine/no_migraine/unknown, and should not be relabeled as any-headache status. |
| Severity estimation | Future severity conditional on an episode or interval. | Separate outcome; recorded severity may be missing or post-onset. Define ascertainment and avoid future severity in features. |
| Subtype classification | Classify migraine subtype using appropriate diagnostic criteria. | Separate classification task; current episode fields are not a validated diagnostic label. |

Before analysis write a target protocol specifying clinical case definition, t and boundary inclusivity, attack merging, washout/ongoing-state policy, timezone/DST, label availability lag, negative ascertainment and censoring. Exclude uncertain/partially observed windows rather than turning missing entries into non-migraine observations. Decide which population and clinical decision are actually being studied.

## Acceptance gates and governance

Require a traceable, genuine source and version; data dictionary and collection protocol; named controller and permission for this precise use; legal/ethical approval and participant consent or another valid basis; commercial-use and redistribution terms; a protected workspace; access logging, encryption, minimum access, retention/deletion and incident controls. Do not assume de-identification eliminates re-identification. Do not send participant data to third-party AI or services absent explicit authorization.

Require longitudinal grouped observations, reliable participant pseudonyms and ordering, timestamps appropriate to the target, explicit observed negatives and coverage, pre-cutoff feature availability, missingness/revision semantics, adequate representation, and feasibility of independent participant and forward-time evaluation. Do not download or inspect participant data until a specific dataset and handling plan receive approval. A license for a paper does not grant access to its data.

## Existing code and boundaries

`backend/app/models.py` defines episodes, wellness and early symptoms; `backend/app/prospective_models.py` has check-ins and revisions. `backend/app/analytics.py`, `pattern_insights.py` and `research_quality.py` are descriptive/readiness utilities. `backend/research/dataset.py`, `revision_dataset.py`, `account_foundation.py`, `evaluation.py` and `models.py` are existing research prototypes, not validated live predictions. `docs/FORECASTING_AUDIT.md` and `docs/RESEARCH_READINESS_GATE.md` explain prior constraints. No module was imported in this review and no application database accessed. NumPy and scikit-learn are pinned in `backend/requirements-ml.lock.txt` but were not installed here. The two-record fictional fixture is a software test fixture only.

## Next decision

Assess Zutsu Note and Nerivio documentation first, without requesting or downloading data until separately authorized. Zutsu Note has explicit negative daily records and per-study identifiers, but academic eligibility, company and commercial restrictions, relative dates, timestamp fidelity and cutoff/revision availability need confirmation. Nerivio offers data on reasonable request, subject to terms. If either fails a gate, do not train on it.

Existing synthetic/research regression files include `backend/tests/test_research.py`, `test_baseline_v2.py`, `test_research_quality.py`, `test_prospective.py` and `test_pattern_insights.py`. Their existence is not evidence of real-world validation. They were inspected by filename only in this documentation phase; no tests or model training were run.
