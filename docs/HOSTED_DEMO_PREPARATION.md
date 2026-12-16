# Hosted fictional demo preparation

## Current status

Phase 12B began at `6012d90` on `feature/final-application-validation` with the untracked [Phase 12A plan](FULL_STACK_DEPLOYMENT_PLAN.md) preserved. The requested local branch `deployment/free-fullstack-demo` was created at that checkpoint. Whether the documentation PR has merged remotely remains unverified; locally cached `origin/main` did not contain the commit. No hosted resources, PostgreSQL connections, personal database, participant records or research experiments were used.

**Hosted startup is deliberately blocked.** The independently testable preparation does not make an interactive, persistent or deployable service. `backend/app/render_serve.py` exits before importing app configuration or a database. `backend/app/hosted_demo_presets.py` implements a disconnected immutable transition for a small fixed server-owned fictional catalogue: only `add`/`remove` and allowed preset identifiers, exact command keys, six records and 24 accepted actions per state. Unknown, nested, extra and free-text values are rejected. This is a pure building block; it has no routes, identity, database, session, transport-size limit, concurrency protection, expiration or persistence. It cannot by itself enforce a public sandbox. Existing application modes and security guards are untouched.

## Proposed sandbox and outstanding design decisions

The future system must create isolated visitor sessions rather than reuse the existing fixed synthetic account. A candidate design is an opaque, expiring visitor token associated server-side with a synthetic-only row, a bounded action counter, a version for atomic compare-and-swap, and preset identifiers only. Apply transition limits under a database transaction/row lock, enforce request-body size before parsing, per-session and global storage quotas, expiration and safe cleanup. Server-owned mappings alone generate displayed fictional records; reject unknown fields, free text, contact details, location, research exports and uploads before storage. Prevent replay/double submit and cross-visitor identifiers; enforce both per-visitor and aggregate rate limits. Expiry/cleanup behavior and durable abuse controls require design and testing. In-memory immutable states in this branch demonstrate only independent objects, not isolation across HTTP visitors or processes.

Exact visitor lifetime, maximum concurrent visitors, quotas, account/token lifecycle, cleanup authority, database schema and denial-of-service policy remain architectural decisions. No schema or endpoint is included here. Existing `DemoBoundary` rejects mutation bodies and the fixed demonstration account is shared; neither guard should be relaxed or bypassed. A future sandbox must have a distinct explicit mode and backend enforcement, preserve the existing local, synthetic, static portfolio and read-only boundaries, and reject any actual health data by construction. Fixed labels and UI warnings do not prove a user has not entered private data unless the server enforces the narrow input language.

## Render startup and security

Existing `app.serve` accepts `PORT` but binds `127.0.0.1`, runs one worker and validates existing synthetic readiness. Render requires `0.0.0.0` and a platform port. The production ASGI boundary requires HTTPS scheme; Render terminates TLS before forwarding, and current proxy handling trusts only a loopback proxy. A direct public Render origin, Vercel rewrite, forwarded scheme/host/IP, trusted proxy ranges and header overwrite behavior have not been established. Do not use wildcard trusted proxies, disable HTTPS/origin/host preflight or substitute direct Uvicorn binding to make startup pass. A future entry point must validate `PORT`, production mode, synthetic marker, exact hosts and origins, safe trusted-proxy identity, TLS, session cookies and readiness; handle startup/shutdown and connection cleanup; and retain sanitized logs and one-worker limits. Health/liveness and readiness must be separately tested against waking database and failure conditions.

The proposed `python -m app.render_serve` currently **always exits unsuccessfully**. It must remain blocked until a specific provider trust boundary and direct-origin spoofing protections are reviewed and validated. The existence of the placeholder is not a deployment command. No secret or provider URL is embedded in this branch.

## PostgreSQL preparation and Phase 12C prerequisites

The locked backend includes `psycopg[binary]`; production settings require a synthetic database name and `sslmode=verify-full`. `postgresql+psycopg` must be used deliberately, with a verified CA and hostname. Existing engine settings use `pool_pre_ping` and connection timeouts but do not establish Neon-specific connection budgeting, wake-up/retry safety or transaction-pool compatibility. A future bounded pool needs tests and must preserve SQLite behavior.

`alembic/env.py` has SQLite-specific PRAGMA handling; batch migrations, JSON/boolean defaults, unique/check and foreign-key constraints, transaction behavior, concurrency and schema revision 010 need actual PostgreSQL validation. The models frequently store ISO timestamps as strings; ordering and UTC/timezone assumptions require explicit tests. Runtime and migration/provisioning credentials must be separate, with least privileges; startup must never auto-migrate or auto-seed. Render Free has no shell/one-off job or free pre-deploy command as documented in Phase 12A, so a separately authorized one-time isolated initializer is needed.

The existing [PostgreSQL harness](SHARED_AUTH_THROTTLING_PLAN.md) remains blocked and was not run. Before any Phase 12C connection: independently review a new disposable synthetic-only target and roles, prove exact host/database identity and TLS, define non-owner privileges, network/credential isolation, cleanup and cost ceilings, and obtain authorization for the specific external database. A separate narrow synthetic smoke suite can then cover migrations, rollback, constraints, two-visitor isolation, race conditions, session expiry, wake-up and restart. It would not automatically validate or unblock the existing harness.

## Frontend and routing design

No frontend files or existing Vercel project were changed. A separate hosted-fictional mode and project must explicitly label all records fictional, disable real calling, SMS, location, clipboard/native sharing and research export, and avoid unrestricted health-data fields. `VITE_API_URL` can remain empty if a separately reviewed Vercel rewrite maps same-origin `/api` to Render. Vercel Hobby/Render proxy Host, Origin, forwarded scheme, Secure `__Host-` cookie, SameSite, CSRF and direct-origin requests require real controlled-browser and provider verification; a rewrite does not make the Render hostname private. Do not rely on third-party cookies for cross-site fetch.

The current API client has no dedicated cold-start timeout or wake-up UX. A future mode should offer a bounded accessible loading state and explicit retry of safe reads; never automatically replay a mutation after an uncertain response. Test duplicate submissions and stale sessions, including cold Render and suspended Neon. Preserve no-store semantics, the unavailable/unvalidated forecasting state and the existing static portfolio's lack of personal API calls.

## Verification and remaining blockers

Both runs used the existing backend Python environment, `APP_ENV=development`, `DATA_MODE=local`, `DATABASE_URL=sqlite://`, `PYTHON_DOTENV_DISABLED=1` and `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`. Existing test fixtures use synthetic in-memory or temporary SQLite data:

- `python -m pytest -q -ra -p no:cacheprovider tests/test_hosted_demo_preparation.py tests/test_deployment.py tests/test_security.py`: **71 passed**, including 18 new preparation cases; one Starlette/httpx TestClient deprecation warning.
- `python -m pytest -q -ra -p no:cacheprovider tests/test_api.py tests/test_auth.py`: **59 passed**, same warning. These test existing personal API and authentication behavior; they do not test a hosted implementation.

No frontend changes were made, so TypeScript, frontend mode tests and builds were not rerun. Neither new module is imported by the application, and the source diff leaves the existing mode paths unchanged; that is not a new browser-based verification of static portfolio behavior. Phase 10A/10B component/build results remain prior evidence.

Blocking evidence: (1) approved visitor and persistence architecture with bounded storage/lifetime; (2) trusted provider ingress and direct-origin security; (3) reviewed Render preflight and launcher; (4) isolated PostgreSQL migration/runtime-role/transaction validation, without using the blocked harness; (5) safe one-time initialization and cost safeguards; (6) separately implemented frontend mode, communication blocks and controlled browser contract tests; and (7) verification of current free-tier account eligibility and zero-cost behavior. Do not deploy or store real data while these remain unresolved.

## Files

Phase 12B adds `backend/app/hosted_demo_presets.py`, `backend/app/render_serve.py`, `backend/tests/test_hosted_demo_preparation.py`, and this report. The existing untracked `docs/FULL_STACK_DEPLOYMENT_PLAN.md` is preserved. No lockfile, research notebook, existing mode or deployment configuration changed.
