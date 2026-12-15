# Phase 10C: final security and acceptance review

## Scope and recommendation

2026-12-15; branch `feature/final-application-validation`, starting HEAD `4a2c901`. The two uncommitted Phase 10A/10B reports were reviewed and preserved. This is a scoped source review and synthetic-test assessment, not an independent penetration test, production certification or clinical assessment.

**Static portfolio demonstration:** conditionally suitable for a clearly fictional, nonclinical portfolio presentation based on source and component/build evidence, subject to an owner reviewing the repository path-disclosure finding and completing the outstanding browser/accessibility checks appropriate to their release. This is not a new deployment authorization or an attestation of any existing hosted instance. **Local personal-use prototype:** implemented, but private health-data storage, recovery, access controls and operational suitability have not been independently verified; do not equate prototype behavior with a secure personal health service. **Production health application:** not ready; deployment, independent security/privacy review, resilient operations and protected data lifecycle remain open. **Clinical forecasting:** not implemented or validated; no migraine risk probability is available.

## Authentication and authorization

Source in `backend/app/auth.py` uses Argon2id password hashing, random opaque session tokens with SHA-256 token digests stored server-side, HttpOnly SameSite=Lax cookies, absolute expiration and server-side revocation. Production uses Secure `__Host-` cookies; local development is not equivalent to HTTPS production. Session endpoints rotate/revoke state, logout-all requires password confirmation, and invalid/expired sessions are rejected. Mutations enforce a CSRF token and an exact allowed Origin; CORS and trusted hosts are explicitly configured in `security.py`/`main.py`, with production HTTPS and synthetic-demo restrictions. The SPA keeps CSRF state in memory. Authentication checks use process-local sliding-window throttles for IP/account; counters are not durable or shared among workers and reset on restart. Email verification and password recovery are unavailable; the frontend says so. Recovery and distributed throttling require separately reviewed designs before production.

Owner-filtered queries and route dependencies cover episodes (including embedded medication), wellness, early symptoms, contacts, check-ins, analytics and account exports. Check-in revision and research-preparation endpoints are account scoped. Identifier-manipulation and cross-account access are exercised by synthetic tests; no formal proof or real-account test is claimed. Research export explicitly states it is **not automatically de-identified**, has no research enrollment, lacks verified outcome provenance and is not training eligible. User confirmation is not ethics approval.

## Privacy, logging and deletion

Ordinary SQLAlchemy SQLite storage is not application-level encrypted at rest; password hashing does not encrypt records. `.gitignore` excludes common private databases, datasets, environment files, credentials, backups, model artifacts, caches and builds, but ignore rules do not retroactively erase tracked files, downloads or history. Settings and error middleware avoid echoing URL credentials, request bodies and raw database exceptions; no-store responses and restricted operation-event logging exist. Deployment logs, browser profiles, extensions, clipboard, downloads, OS backups and actual infrastructure were not inspected. Exports and user-initiated sharing may create plaintext copies. Account deletion removes current owned records and sessions in the application path, but cannot guarantee removal of previously downloaded, shared, synced or backed-up copies. Recovery, retention, withdrawal and deletion reconciliation remain unresolved; old snapshots can resurrect deleted records.

## Backup and recovery

Existing [synthetic backup prototype](../prototypes/synthetic_encrypted_backup/README.md) documents consistent SQLite snapshots, authenticated AES-GCM/scrypt experiments, integrity/foreign-key checks, fixture-specific restore validation, and allowlisted version 009-to-010 migration in isolated staging. It documents synthetic tests, not a production backup service. A synthetic deletion-after-backup exercise showed that restoring an old snapshot can resurrect a deleted account. Synthetic sessions are removed in the prototype, but general deletion reconciliation, trusted key custody/rotation, encrypted staging, crash durability, real-schema/version coverage, off-host recovery, retention and measured recovery objectives are not established. No live backup, restore, key generation or application integration was performed in this review.

## Mode and deployment safety

The personal mode supports account-owned records; synthetic demonstration has an explicit synthetic-only boundary; static portfolio uses fixed fictional fixtures and component tests assert no personal API fetches or real communication links in covered flows; the read-only demo has separate mode and API contracts. Tests do not attest every deployed configuration or hosted content. Middleware supplies no-store and security headers; actual production ingress, TLS, trusted proxy chain, distributed throttling, runtime identity/permissions, monitoring and incident response were not independently verified. Neither a hosted diagnostic service nor a deployment was modified. Attack Mode uses explicit user actions and mock-tested consent safeguards; it is not an emergency dispatch service.

## Repository and dependencies

Bounded tracked-filename inspection found no database, raw CSV/spreadsheet, common serialized-model/key or build-output filename matching the reviewed extensions. `.env.example` templates and dependency lockfiles are intentionally tracked. A bounded pattern scan of tracked text/notebooks found no private-key header; credential-like matches were in synthetic test/prototype contexts, with values not printed. This is not an exhaustive secrets, personal-data, history or vulnerability scan. Existing **machine-specific absolute paths** occur in four historical documentation files and a stored output in `ml/notebooks/14_temporal_validation_and_forecasting.ipynb`; they can disclose local filesystem/user context. Research preservation restrictions precluded changing them here. The repository owner should review whether those already-tracked paths are acceptable before public distribution; deleting a current occurrence would not by itself remove Git history. No actual database or unrelated user directory was opened.

Current installed backend and ML Python environments both passed `pip check`. Frontend manifest dependency specifications matched the root package-lock entries. Phase 10A restored locked frontend packages offline and ran four builds; no package installation or lockfile change occurred in Phase 10C. These checks do not check current advisories or prove a complete dependency vulnerability assessment.

## Medical and research safeguards

`backend/app/forecasting.py` returns no probability and does not deserialize a model. The frontend labels forecasting in development/unvalidated; descriptive insights distinguish observations from predictions and state that missing entries do not establish migraine-free periods. Fictional and public energy research are not evidence of migraine accuracy. Notebook 28 describes future work and its clinical/governance gates, not a validated clinical system. Static portfolio communication actions are disabled in the covered tests. No research model was trained or test partition rescored.

## Acceptance matrix

Statuses reflect the actual evidence, not certification. Portfolio limitations below are conditional on the described fictional static scope; production limitations are blockers to production use.

| Area | Evidence / actual verification | Status | Remaining limitation and release significance |
| --- | --- | --- | --- |
| Authentication and sessions | Phase 10A tests; Phase 10C focused synthetic security suite; source | Passed executed checks | Process-local throttling, no account recovery; production deployment and independent audit required. |
| Authorization and ownership | Synthetic cross-account API tests; owner-scoped source | Passed executed checks | No live multi-user or hostile infrastructure validation; production audit required. |
| Diary and medication | Synthetic in-process CRUD and forms | Passed executed checks | No browser-to-server real-device journey; manual portfolio check remains. |
| Wellness and early symptoms | Synthetic API/component and restart checks | Passed executed checks | No real-record or browser integration; production data protection required. |
| Daily check-ins | In-process and component tests; revision source | Passed executed checks | Observation is not a validated onset or complete surveillance. |
| Calendar | Component/API date tests and CSS inspection | Partially verified | No actual rendered viewport/cross-browser test; portfolio manual acceptance remains. |
| Dashboard and analytics | Mocked component and synthetic API tests | Passed executed checks | Descriptive only; browser integration and clinical use unverified. |
| Attack Mode and contacts | Synthetic/mocked component and API tests | Partially verified | No actual call, location, device or emergency-response validation; manual fictional demo review remains. |
| Forecasting safeguards | Endpoint/component tests and source | Passed executed checks | Forecast itself **not implemented**; clinical accuracy not established. |
| Synthetic persistence | Phase 10A disposable two-process SQLite test | Passed executed checks | Not proof of recovery from crashes, backup or production database. |
| Frontend/backend contracts | In-process API and mocked frontend tests | Partially verified | POSIX-only generated cross-language fixture and browser full-stack run not completed on this host. |
| Four application modes | Phase 10A builds and Phase 10B component tests | Passed executed checks | Rendered/browser and hosted behavior unverified; POSIX read-only backend tests skipped on Windows. |
| Responsive design | CSS review and component tests | Partially verified | 320–1440 px layouts not rendered in Phase 10B; manual portfolio acceptance remains. |
| Accessibility | CSS/semantics review, component assertions and nominal contrast calculations | Partially verified | No assistive-technology, complete keyboard, real-device or composited contrast audit; no WCAG conformance claim. |
| Data protection | Source, `.gitignore` and synthetic security tests | Partially verified | No app-level database encryption; real storage, retention and independent security review block production. |
| Backup/recovery | Prior synthetic prototype documentation reviewed; no new drill | Partially verified | Not application-integrated; key custody, deletion reconciliation and live recovery remain production blockers. |
| Deployment safety | Mode/config source and prior local builds | Partially verified | Real ingress, proxy, monitoring and hosting unverified; no production readiness. |
| Research reproducibility | Prior executed notebook/report and frozen protocol review | Passed executed checks | Energy results are not clinical; no new model execution or test rescoring. |
| PostgreSQL harness | Existing documented block preserved | Unverified | Not run; required database/permission safety evidence remains unresolved for production. |
| Live backup, real communications and real patient data | Deliberately excluded | Not applicable | No inference about actual operational behavior or private records. |

## Verification results and next actions

Previously recorded, not rerun in full: Phase 10A backend **360 passed, 27 skipped**, frontend four-mode **199 passed**, TypeScript and four builds passed, synthetic SQLite process-restart test passed; Phase 10B repeated **199 frontend tests** and recorded source-only responsive/accessibility findings. Phase 10C newly ran, from `backend` with `APP_ENV=development`, `DATA_MODE=local`, `DATABASE_URL=sqlite://`, `PYTHON_DOTENV_DISABLED=1` and pytest plugin autoload disabled: `python -m pytest -q -ra -p no:cacheprovider tests/test_security.py tests/test_auth.py tests/test_auth_guard_order.py tests/test_support.py` — **89 passed**, one Starlette/httpx deprecation warning. No test accessed personal data. Two `pip check` commands and frontend lock-root consistency passed; no vulnerability service was contacted. `git diff --check` passed.

For portfolio acceptance, review the historical absolute-path disclosure and complete proportionate manual browser, keyboard, screen-reader and responsive checks on an approved isolated runner; the Windows-blocked browser harness must remain blocked. POSIX fixture/contract and PostgreSQL execution remain unverified and must not be represented as passed. Production additionally needs independently reviewed security, verified ingress and proxy policy, resilient throttling and monitoring, protected storage, backup/key custody, deletion/retention and recovery drills. Clinical deployment would additionally need authorized longitudinal data, ethics/governance, reliable outcomes, independent and prospective validation, and demonstrated clinical usefulness. These are readiness limitations, not a proposal to add another research notebook.

Exact Phase 10C change: `docs/FINAL_SECURITY_AND_ACCEPTANCE.md`. Existing untracked `docs/FINAL_APPLICATION_VALIDATION.md` and `docs/FINAL_UI_ACCESSIBILITY_VALIDATION.md` were preserved. No application, dependency, research, database or deployment file was changed.

## Final portfolio acceptance update

The project owner reports completing ten desktop checks against the existing hosted static demonstration: application loading; dashboard cards and charts; navigation; fictional diary records; calendar; wellness and pattern insights; Attack Mode activation and dismissal; disabled real communication actions; unavailable or unvalidated forecasting; and fictional-demo labeling. These are **owner-reported manual results**, not independently reproduced in this review. The hosted revision was not compared with the current repository. The owner chose to omit screenshots; they are not a publication blocker.

Phase 11A sanitized the identified personal absolute paths in the current tree without rewriting history. The portfolio project is complete within its documented scope, subject to the remaining limitations in this report. Responsive viewport, keyboard, screen-reader, rendered-contrast and real-device checks, browser full-stack integration, POSIX-specific checks and PostgreSQL execution remain unverified or blocked. Data recovery and production security are not established; clinical forecasting remains unavailable and unvalidated. This acceptance does not imply production or clinical readiness.
