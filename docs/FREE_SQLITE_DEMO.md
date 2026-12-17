# MigraMind fictional diary · ₹0 hosting

**Prepared locally. Publishing requires separate authorization.** Use only the isolated fictional demo on `deployment/free-fullstack-demo`. Leave the PostgreSQL workflow, owner credentials, personal application and research data out of this deployment. Do not run `app.main`, `app.render_serve`, the personal Alembic chain or a seed script.

## 1. Check the budget and names

Use a personal, noncommercial [Vercel Hobby](https://vercel.com/docs/plans/hobby) project and one [Render Free](https://render.com/docs/free) web service. Check remaining build, transfer, function and shared free instance hours first. Render includes 750 hours per workspace per month. Avoid payment methods, paid add-ons, persistent disks, external databases, automatic deploys and keep-awake jobs. Stop if free capacity or ₹0 operation is uncertain. Other connected CI and preview builds can also consume allowances.

Choose the final production `https://NAME.vercel.app` and direct `https://SERVICE.onrender.com` origins. Use exact lowercase values without paths or trailing slashes. Generate one random 32-byte secret as 64 lowercase hex characters in a password manager. Enter it only as **DEMO_PROXY_KEY** in the two providers' server settings. Never use a VITE_ prefix, commit the value, or log headers, cookies or request bodies. Use a clean reviewed revision and check repository integrations before publishing.

## 2. Render

Create one Python web service, Free, root `backend`, Python 3.13 (set `PYTHON_VERSION` to a supported exact 3.13 patch), health path `/healthz`. No other app settings, DATABASE_URL or mounted storage. Set `DEMO_ORIGIN` to the Vercel production origin and `DEMO_PROXY_KEY` as above. Confirm the provider supplies `RENDER_EXTERNAL_HOSTNAME` matching the direct service host. Explicitly opt in with `DEMO_SQLITE_ENABLED=fictional-only` only after checking these settings.

Build

```sh
python -m pip install --only-binary=:all: -r requirements.lock.txt && python -m pip check
```

Start

```sh
python -m uvicorn app.render_sqlite:create_app --factory --host 0.0.0.0 --port "$PORT" --workers 1 --no-proxy-headers --no-access-log
```

One process owns a newly created private temporary SQLite file. Startup applies only `hosted_sandbox_migrations` and verifies its revision and quota. No startup database path is configurable. Restarts, redeploys and sleep can lose everything. Graceful shutdown removes the directory. Abrupt termination can leave unreachable files until the filesystem is recycled. Never add workers or replicas.

## 3. Vercel

Use root `frontend`, Vite, Node 22, production branch `deployment/free-fullstack-demo`. Use the checked-in `vercel.json` with no dashboard overrides. It runs `npm ci`, `npx tsc --noEmit && npx vite build hosted --config vite.config.ts` and serves only `hosted/dist` plus the [Node function](https://vercel.com/docs/functions/runtimes/node-js) at `/api/sandbox`. The ordinary npm build targets the original application. Do not publish that output. Confirm the free function duration supports 90 seconds.

Set production-only server variables `DEMO_ORIGIN` (same as Render), `DEMO_RENDER_ORIGIN` (direct Render HTTPS origin) and `DEMO_PROXY_KEY`. No other origins, preview secrets or rewrites. If a provider assigns a different name, correct the settings on both sides before enabling the relay. Publish only the reviewed revision. Test the exact production hostname before sharing.

## 4. Verify before sharing

- Check HTTPS redirection and certificates on both hosts. [Render terminates TLS](https://render.com/docs/web-services) and forwards HTTP internally. The launcher ignores forwarded scheme/host and requires the expected Render Host, exact Origin and secret before assigning the public HTTPS identity. Only health is open. A direct POST to Render `/sandbox/session` with a spoofed forwarding header must return 403. Never test with the real key in a shell command.
- Verify Vercel preserves the production HTTPS URL, Host, Origin, Sec-Fetch-Site, request body and two separate Set-Cookie values. The relay accepts same-origin JSON POSTs with a custom header, refuses redirects and forwards only allowlisted operations over verified HTTPS. No cross-origin grants. Check API responses are private/no-store and never cached. Reject alternate hosts, cross-site requests and missing or incorrect CSRF tokens. If a check fails, disable the relay by removing its secret and redeploying, and suspend the service. Do not loosen the checks.
- In a fresh browser create an example, reload, edit, delete and clear. A second private browser must start empty. Check both host-only cookies are Secure, HttpOnly, SameSite=Strict with Path=/ and no Domain. Recovery uses a second cookie to recover CSRF only after an authenticated read. Ordinary operations require the explicit CSRF header. End session, reload and confirm access is gone. A cold start can take about a minute. Refresh after ambiguous failures before repeating a write.
- Only three fixed presets are available. No personal input, accounts, messages, location, exports or predictions. Six entries and 24 actions per one-hour session. The existing 20 new sessions/minute, 600 requests/minute and 1,000 retained sessions are shared limits. Headers do not authenticate humans. Scripts can imitate browser requests, exhaust quotas or consume free usage. Providers can retain network metadata. Monitor usage and suspend on abuse.

## Local verification

Use the locked backend environment and frontend dependencies. From backend with pytest plugin autoload and dotenv disabled, development/local settings and `DATABASE_URL=sqlite://` for regression tests, run `python -m pytest -q tests/test_render_sqlite.py tests/test_hosted_sandbox.py tests/test_hosted_demo_preparation.py tests/test_security.py tests/test_deployment.py`. From frontend run `npm test`, the hosted build above, then `node hosted/check.mjs` with Chrome, OpenSSL and the backend interpreter on PATH (or set PYTHON). The check uses a temporary in-memory test certificate pinned in Chrome, simulated hostnames, a local relay and loopback Uvicorn. It cannot verify provider routing or billing.
