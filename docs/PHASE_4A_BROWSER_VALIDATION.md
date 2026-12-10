# Phase 4A browser validation: remaining work

The validation worktree starts at merge commit 3035095. Browser tests have not been executed as part of this preparation. The existing GitHub Actions workflow runs the isolated Chromium job for pull requests and pushes to main; it has no workflow_dispatch trigger and a push to validation/full-stack alone does not trigger it.

Before local MVP acceptance:

- Execute the existing browser suite on the disposable hosted CI runner and investigate failures. The two real idle-session cases require their explicit synthetic fixture.
- Run and review the new isolated real-API browser journey for episode create, history, edit and delete; the existing tracking scenario mocks its API. Validate wellness and early-symptom persistence and error recovery against the disposable backend as well.
- Validate a synthetic backend process restart using verified disposable resources. Reopening SQLite in-process is not a process restart.
- Perform physical-device, keyboard, screen-reader and rendered-contrast reviews, including mobile and desktop layouts. Existing automated checks do not replace those reviews.
- Review the synthetic migration/model comparison for wellness sleep_hours and screen_hours (SQLite FLOAT versus model DOUBLE).
- Resolve deletion reconciliation before activating restored older backups: an old backup can reintroduce deleted records. Backup recovery remains synthetic-only.

Do not use the Windows browser harness, a real database, existing accounts or health records for these checks. Preserve the PostgreSQL execution block and all synthetic PostgreSQL tests.
The Phase 4A.2 component suite with VITE_DATA_MODE=synthetic had 28 failures and 117 passes because it also exercises writable personal-mode flows. The normal-mode suite passed 145 tests. Investigate synthetic-mode component coverage separately; a synthetic production build does not resolve those failures.
