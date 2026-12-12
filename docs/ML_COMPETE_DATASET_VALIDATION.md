# COMPETE dataset validation

Status: **blocked pending exact input paths and confirmation that applicable institutional and research ethics requirements have been resolved.** No participant-level file has been opened or processed in this phase. User reports the source license as CC0; preserve the exact license evidence and separately verify any applicable ethics and privacy obligations.

Aggregate-only helpers are in `ml/src/compete/validation.py`. They do not open workbooks or extract archives and are tested solely using fictional non-health values. They count repeated non-missing identifier rows and unique identifier overlap without emitting IDs. The target helper counts values 1 and 2, missing, and unexpected values separately; it does not infer meaning for unexpected codes. Column comparison requires an independently reviewed dictionary-variable list; it does not claim to parse an unverified dictionary format.

Workbook sheets, actual row and column counts, schema, target distribution, missingness, identifier overlap, dictionary differences, baseline timing and leakage assessment remain **not examined**. Per-participant information must not be printed or written to Git. Aggregate disclosure and small-cell risks still require review.

Before opening archives: obtain exact paths and the ethics decision; independently establish a private, access-controlled, non-OneDrive, non-Git destination; check identity and ownership, archive member paths/types, limits, CRC and SHA-256, and compare hashes against a trusted source when available. Locally computed hashes alone are integrity baselines, not proof of source authenticity. Do not execute SAS code. No treatment-response task is migraine-onset forecasting.
The user supplied exact input paths but explicitly confirmed institutional ethics requirements remain unresolved and instructed that participant-level data must not be processed. The downloads remain unopened. An in-memory synthetic ZIP validation prototype has been added; it is not an extraction or protected-storage implementation and is not approval to process the dataset.

Phase 7A.6 added fictional in-memory ingestion and aggregate reporting. Actual COMPETE workbooks remain unopened; real ingestion is blocked by unresolved ethics and incomplete protected-storage, extraction and workbook-resource safeguards. See ML_COMPETE_INGESTION.md.

Phase 7A.7 clarification: this is independent personal research, not university-sponsored. No institutional approval or formal exemption is claimed. Applicable privacy and ethics requirements remain to be assessed; actual files remain unopened. See ML_COMPETE_STORAGE_READINESS.md.
