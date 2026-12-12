# COMPETE acquisition and research readiness

No participant data has been downloaded. Dataset: [Dryad COMPETE record](https://datadryad.org/dataset/doi:10.5061/dryad.2rbnzs84m); publication: [BMJ trial](https://www.bmj.com/content/394/bmj-2026-100103). Follow [data governance](ML_DATA_GOVERNANCE.md). Acquisition requires separate authorization.

## Checklist before acquisition

- [ ] Verify the dataset-specific license and any additional custodian terms; retain a dated source.
- [ ] Confirm research use, consent scope, permitted users, purposes and institution; obtain any DUA and local ethics review or documented exemption.
- [ ] Confirm account and access conditions; establish whether proposed commercial or future product uses require additional permission.
- [ ] Record exact dataset version, provenance and release date.
- [ ] Record the original inventory and dictionary; verify hashes from a trusted source where available. If none is published, compute hashes after authorized acquisition as a local integrity baseline, not independent authenticity proof.
- [ ] Set up separately approved, encrypted, access-controlled storage outside all worktrees; restrict access and manage keys independently.
- [ ] Record retention, revocation, deletion, backups and incident requirements. Do not attempt participant reidentification or link records.
- [ ] Obtain explicit permission before distributing model weights, derived records, examples, metrics or other artifacts.
- [ ] Obtain separate approval before downloading any participant-level files.

## Independent research track

Question: **Can baseline information predict the recorded 12-week treatment-response outcome in the COMPETE study population?** The repository describes a >=50% reduction in monthly migraine days or attacks, but confirm the exact outcome, denominators, missing values and available fields against the publication, dictionary and released version before implementation.

Predicting an observed outcome from baseline covariates is distinct from prediction conditional on assigned treatment. Neither establishes individual treatment benefit, a causal comparison for an individual, nor a treatment recommendation. The trial involves a selected PFO population and assigned treatments; it does not represent all people with migraine. Avoid follow-up leakage and do not use a research model as a clinical decision tool. This track does not answer next-day migraine onset forecasting, which requires a separately appropriate longitudinal dataset.
Phase 7A.4: User reports CC0 and pre-downloaded files. Exact local paths and applicable ethics resolution are pending; neither files nor independent license evidence were inspected. See ML_COMPETE_DATASET_VALIDATION.md.
