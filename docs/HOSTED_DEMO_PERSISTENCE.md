# Hosted fictional sandbox: persistence foundation

## Status and isolation

This is a separately constructed FastAPI application factory in `backend/app/hosted_sandbox.py`; it is **not mounted in the personal application**. The existing `app.render_serve` remains fail-closed. There is no hosted service, frontend integration, real communication, research export or clinical prediction endpoint. No cloud or PostgreSQL connection was made. Tests use newly created synthetic SQLite files. The existing personal application's migrations, accounts, records and modes are not used.

The factory requires an explicitly supplied SQLAlchemy engine and exact HTTPS origin. Before connecting, it rejects ordinary SQLite filenames and PostgreSQL targets unless the latter use `postgresql+psycopg`, an explicitly named `_sandbox_synthetic_demo` database and `sslmode=verify-full`. It then rejects databases containing non-sandbox tables. A synthetic name and absence of other tables are guardrails, **not proof** of ownership, provider identity, valid CA, permissions or safety; independent target verification is mandatory. In-memory SQLite is permitted for isolated tests. Do not point any initializer or factory at a personal database.

## Storage and session lifecycle

Two tables use separate `MetaData`: a singleton `hosted_sandbox_quota` with fixed-minute global request and session-creation counters, and `hosted_sandbox_sessions` with a SHA-256 digest of a cryptographically random cookie token, CSRF-token digest, epoch expiration, revocation flag, version, action count and bounded JSON of server-generated record identifiers and allowlisted preset keys. It stores no names, email, passwords, user-supplied notes, medications, contacts, location or health text. The token is issued as an HttpOnly, Secure, host-only `__Host-` cookie, SameSite=Strict, one-hour maximum age. A separate random CSRF value is returned in the session response and must accompany reads and mutations in `X-Sandbox-CSRF`; the factory checks exact HTTPS origin and host. CSRF is held by the client: session recovery across a page refresh is not implemented. Expired/revoked sessions are rejected; revoke also expires the cookie. Revocation remains available at the per-session action limit, subject to the global request limit.

At most **six records** and **24 accepted actions** per session are permitted. Create, update, delete and reset each consume one action; reset never resets the action counter. Session creation is capped at **20 per fixed minute**, retained sessions at **1,000**, and requests at **600 per fixed minute** globally; request bodies are limited to 256 bytes, including chunked requests. Session creation prunes rows expired by the server clock; revoked rows remain until expiration. No scheduler or continuous cleanup runs: an idle expired row can remain until the next session creation, but the hard retained-row bound limits storage. Repeated new sessions are still possible within global limits; these global shared counters can be exhausted by an attacker and are not per-IP abuse protection. No claim is made that they are sufficient for internet exposure.

The singleton quota row and each session row are locked by transactional updates before the associated check and write. This serializes SQLite writers and is designed to acquire PostgreSQL row locks. The per-session JSON record count is checked in the locked application transaction by the existing preset transition layer; it is not a database JSON-length constraint. Action and global-count check constraints provide additional bounds. Direct database writers can bypass application checks; runtime rights and trusted code remain essential. SQLite concurrency tests establish only tested SQLite behavior; PostgreSQL isolation, pooling, locks and privilege separation remain unverified.

## API contract

All requests require the configured exact `Origin` and HTTPS host. Mutating requests use `application/json`, the session cookie and `X-Sandbox-CSRF` except initial session creation, which requires `{}` and the exact origin. JSON duplicate keys, extra fields, non-string values, unknown presets and oversized requests are rejected. Responses use `Cache-Control: no-store`.

| Method and path | JSON body | Result |
| --- | --- | --- |
| `POST /sandbox/session` | `{}` | Starts one isolated session, returns CSRF token, lifetime and fictional label. An active cookie cannot start another session. |
| `GET /sandbox/records` | None | Returns only that visitor's server-owned fictional labels, identifiers and action count. |
| `POST /sandbox/records` | `{"preset":"episode_example"}` | Adds a server-owned preset. Also permits `wellness_example`, `checkin_example`. |
| `PUT /sandbox/records` | `{"id":"<record-id>","preset":"wellness_example"}` | Replaces an owned record's preset. |
| `DELETE /sandbox/records` | `{"id":"<record-id>"}` | Deletes an owned record; foreign IDs return not found. |
| `POST /sandbox/reset` | `{}` | Clears records and consumes an action; session/action budget is retained. |
| `POST /sandbox/revoke` | `{}` | Revokes the session and clears its cookie. |

Status codes distinguish unauthorized (401), forbidden origin (403), missing record (404), active-session conflict (409), invalid body/preset (422), size (413), and exhausted budgets (429). Browser-supplied strings are never used as labels or stored as content. Exact-origin and HTTPS checks do **not** establish safe Render/Vercel proxy trust; the app is intentionally inaccessible through the blocked hosted launcher.

## Migration and future Neon validation

`backend/hosted_sandbox_migrations` is a dedicated Alembic migration chain with its own `hosted_sandbox_alembic_version` table. The personal migration chain is unchanged. Its `env.py` refuses to run without an explicitly injected SQLAlchemy connection and applies target and table guards. `initialize_synthetic_schema` is a test helper using `create_all`; it is not an approved production migration or automatic startup action. The dedicated migration was exercised on a new synthetic SQLite file only.

For a later separately authorized Neon test: create a new dedicated free synthetic project/database ending `_sandbox_synthetic_demo`, confirm project and database identity out of band, establish network isolation and cost limits, supply a `postgresql+psycopg` URL with verified CA/hostname and `sslmode=verify-full` privately, and create a migration role distinct from a least-privilege runtime role. In a reviewed isolated operator/CI environment, construct an Alembic `Config`, set `script_location` to `backend/hosted_sandbox_migrations`, inject the **verified synthetic connection** in `config.attributes['connection']`, and call `alembic.command.upgrade(config, 'head')` once. Check the version and quota row, grant only required runtime table access, remove migration credentials from the service, and test rollback on an explicitly new target. No command should print the URL or run automatically on startup. Render Free has no shell/one-off job; this process requires a separately reviewed operator path. Never point it at a personal database.

After those prerequisites and separate authorization, the exact migration invocation from repository root would be the following Python program, with `SANDBOX_DATABASE_URL` supplied privately to the isolated operator process. It was **not run against Neon or any PostgreSQL database**:

```python
import os
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine

engine = create_engine(os.environ['SANDBOX_DATABASE_URL'], pool_pre_ping=True)
config = Config()
config.set_main_option('script_location', 'backend/hosted_sandbox_migrations')
with engine.begin() as connection:
    config.attributes['connection'] = connection
    command.upgrade(config, 'head')
engine.dispose()
```

The operator must also place `backend` on `PYTHONPATH` and verify the selected host/database/role independently before invoking this program. The target-name guard is necessary but insufficient; it does not identify a Neon project or prove a target is disposable.

Independently verify PostgreSQL DDL, role privileges, constraints, session row locking, concurrent capacity and quota enforcement, transaction rollback, connection-pool behavior, suspended-compute recovery, cleanup, timestamps and restarts. The existing blocked PostgreSQL harness remains blocked; a future narrow smoke test does not unblock it automatically.

## Verification and limitations

Regression tests cover visitor separation, foreign record IDs, create/update/delete, restart in a new Python process, expiration, revocation, malformed and duplicate JSON, body size, origin and CSRF, per-session limits, reset abuse, global limits, and concurrent SQLite mutations. The separately injected migration and refusal of an ordinary SQLite filename are also tested. With `APP_ENV=development`, `DATA_MODE=local`, `DATABASE_URL=sqlite://`, dotenv disabled and pytest plugin autoload disabled, `python -m pytest -q -ra -p no:cacheprovider tests/test_hosted_sandbox.py tests/test_hosted_demo_preparation.py tests/test_security.py tests/test_deployment.py` passed **81 tests** with one existing Starlette/httpx deprecation warning. No frontend files, dependencies, research artifacts or deployment configuration changed.

Outstanding before hosting: provider-specific trusted proxy/Host/scheme handling, actual browser cookie and CSRF behavior, bounded transport and request limits at ingress, stronger abuse protection and fairness, session recovery UX, production-grade logging/recovery and data-retention review, verified database privileges and PostgreSQL concurrency, migration/initializer isolation, frontend fictional mode and disabled communication actions, free-tier budget controls and explicit authorization. The shared global fixed-window limiter can deny service to all visitors and cannot by itself prevent distributed abuse; secure cookies do not replace reviewed ingress. This foundation is not production, clinical or deployment approval.
