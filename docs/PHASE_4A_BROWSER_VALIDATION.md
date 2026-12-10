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
The Phase 4A.2 component suite with VITE_DATA_MODE=synthetic had 28 failures and 117 passes because it also exercises writable personal-mode flows. The normal-mode suite passed 145 tests. Phase 4A.4 classifies all 28 below and adds a separate synthetic component suite. A synthetic production build alone does not resolve those failures.


## Phase 4A.4 synthetic-mode failure classification

The 28 failures below were reproduced with the original entire component suite and a synthetic build setting. Their fixtures assert personal-mode behavior. They remain active in the separately pinned personal-mode suite; synthetic-specific behavior is exercised by the dedicated suite. No assertion was removed.

### api.test.ts - 1

Classification: incorrect test configuration; Personal-mode fixture omits synthetic-backend attestation.

- discard stale bootstrap tokens after a new session starts

### AttackMode.test.tsx - 2

Classification: incorrect test configuration; Personal-mode attack-session mutation is blocked by the synthetic API boundary.

- starts and ends only through explicit action and reloads session status
- makes a newly started session available to the diary without reloading

### Authentication.test.tsx - 9

Classification: incorrect test configuration; Personal-mode authentication fixture or account operation conflicts with demo attestation/read-only policy.

- confirmed global logout clears workspace and returns to fresh anonymous sign-in
- global logout failure does not clear authenticated state or claim success
- sign-in keeps health screens gated and emergency calling directly accessible
- registration uses an explicit detailed entry flow
- hide mounted health screens at the server session deadline
- account deletion requires password and typed confirmation; consent requires explicit confirmation
- blocked cross-tab messaging does not blank an authenticated workspace
- logout waits for a fresh anonymous CSRF session before showing sign-in
- reconnect clears stale errors and gates the form until a fresh session arrives

### IdleSession.test.tsx - 13

Classification: incorrect test configuration; Personal-mode session fixture lacks demo attestation; synthetic deployments also disallow idle-session mode.

- disabled mode shows no warning or activity requests even during passive events
- warning appears at 25 minutes without taking focus or treating typing as activity
- explicit acknowledged extension preserves drafts, sends exact precondition and restores focus
- rejected extension 403 never dismisses or automatically retries
- rejected extension 409 never dismisses or automatically retries
- rejected extension 500 never dismisses or automatically retries
- network error keeps the last deadline and does not persist or restore unsaved content
- 401 from activity removes content and a still-valid bootstrap cannot reopen it
- late successful response cannot unlock expired private content
- stale tab checks server state explicitly without automatic retry or changing account
- status check closes a stale workspace after account changes
- status check closes a stale workspace after binding changes
- fixed absolute expiry is not extended even by successful activity

### support.test.tsx - 3

Classification: incorrect test configuration; Personal-mode preference, session or feedback mutation is blocked by the synthetic API boundary.

- saves support choices and explicitly resets them without sending profile details
- does not ask for feedback during an active session and asks only after an explicit end
- allows optional feedback saving, reviewing and deletion for an ended session
