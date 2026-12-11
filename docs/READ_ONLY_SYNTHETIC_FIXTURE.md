# Credential-free synthetic fixture (offline only)

`app.read_only_demo_fixture` imports the import-safe ORM declarations, Alembic and existing `analytics.summarize`; it does not import `app.main`, load dotenv or application database settings, connect or create an engine at import time. It accepts no database URL or caller path. There is no API, listener or deployment mode in this phase. The authenticated hosted startup gate remains blocked.

A fixture is created only on POSIX: a new private 0700 temporary directory and an exclusively created 0600 regular file. Process ID, directory and file device/inode, effective UID, file link count, modes and the expected single-file directory are checked. No earlier fixture is discovered or reused. The process, effective UID, temporary parent and filesystem are trusted; another process with the same UID or a privileged actor can race pathname operations. The implementation does not claim hostile-local-process isolation. Windows refuses creation before creating a target; its tests exercise imports and refusal only, not equivalent Windows filesystem protections.

The actual Alembic chain runs to 010 with an explicitly supplied connection and `app.models.Base.metadata`. Fictional rows are inserted using ORM models. The writable session and engine are closed and disposed before a new SQLite URI `mode=ro` connection is opened with `PRAGMA query_only=ON`. Verification checks both guards, identity, revision, table inventory, foreign keys, integrity, bounded counts and a fingerprint of all fixture table rows. The fingerprint is a consistency check, not an authenticated attestation against a privileged or same-UID actor. No raw SQL executor is part of the public fixture interface; underscore-prefixed connection helpers are internal conventions, not a sandbox against trusted Python code.

Reference date: **3 January 2026 UTC**. The deterministic fixture contains one explicitly fictional reserved user with an invalid Argon2 credential representation, no login sessions; two 2 January episodes (severity 4 and 0, durations 60 and unknown); one wellness observation (sleep 0, hydration 0, stress unknown); one early symptom; one daily status and its revision; one fictional support profile; and one fixture marker. All other application tables are empty. The existing authentication verifier rejects the inert credential as an invalid hash. No password is generated or accepted.

The existing analytics function yields two recorded episodes, one headache day, average severity 2 from two values, and average duration 60 minutes from one known value. Recorded zero remains distinct from unknown. These are fictional observations, not clinical advice or predictions.

The database uses SQLite's normal rollback journal during initialization. Journal/sidecar files must be gone before publication; unexpected files or substituted targets cause refusal and are retained. Read-only mode does not use `immutable=1`. There is no automatic cleanup: completed or interrupted temporary directories can accumulate and require a separately reviewed operational policy.

The next dedicated FastAPI application must independently enforce its route allowlist, response and query bounds, no authentication/session routes, no mutation surface, sanitized errors and the still-unresolved hosted HTTPS and resource controls. This fixture alone is not deployment approval.

## Validation evidence

- Ubuntu/WSL with the previously installed isolated dependencies: final fixture suite **18 passed**. An earlier combined run of the then-current fixture suite and existing POSIX hosted-startup suite passed **22 tests**. The WSL launcher reported a user-systemd-session warning; the tests completed.
- Windows: final fixture suite **4 passed, 14 skipped** because fixture creation requires POSIX ownership protections. The broader Windows in-memory/security/model/hosted-initializer selection completed **105 passed, 20 skipped**, with a Starlette/httpx deprecation warning.
- Two existing password-based demo provisioning tests passed separately using new synthetic SQLite test targets; 14 unrelated deployment tests were deselected. These verify compatibility and do not change that provisioner.
- No PostgreSQL, Docker, network listener, existing application database, dependency installation or live migration was used. The POSIX databases were newly created in `/tmp`; targets are retained by design.

Read-only verification now refuses synthetic SQLite files over 2 MiB before opening them, bounding the file size presented to integrity and content checks. This is a resource bound under the documented trusted-filesystem assumptions, not a concurrency or denial-of-service defense.
