# Private fictional staging

## Phase 21 status

**Chrome verification remains blocked by `ERR_EMPTY_RESPONSE`.** The operator previously reached the verification screen. The current cause is unknown. Successful local tests do not establish that Chrome can complete registration, recovery or account isolation through the current private gateway.

The operator confirmed Supabase provisioning through revision 010, both restricted roles, TLS, persistence and cleanup. Skip provisioning and migrations on that project. Keep real health information, personal databases, outbound communication, location sharing and clinical predictions out of this rehearsal. Use fictional tester identities and presets only.

## What this checkout provides

The staging frontend and FastAPI service share one origin. The Linux listener requires client certificates, a protected mailbox directory, an existing operator-managed kit and the restricted runtime login. The runtime checks the pinned pooler CA, hostname, role, schema and revision. The packaging script checks an allowlist of 15 release files. A checkout alone cannot start the operator environment.

### Reproducible local checks

Use a clean checkout, Node 22 and an activated, isolated Python 3.13 environment. Start in the repository root with no provider credentials, PG or VITE variables. Stop on any error. Package installation needs a registry or a populated package cache. No live database is needed.

~~~powershell
python -m pip install -r backend/requirements-stage.txt
python -m pip check
Push-Location frontend
npm ci --no-audit --no-fund
npx --no-install tsc --noEmit
npx --no-install vite build --config vite.stage.config.ts
Pop-Location
Push-Location backend
python -B -m pytest -q --noconftest tests/test_personal_stage.py tests/test_stage_routine.py tests/test_supabase_stage.py
Pop-Location
python -B scripts/stage_bundle.py
~~~

The final command verifies the allowlist without creating an archive. See [the private rehearsal notes](PERSONAL_STAGING.md) for the separate disposable PostgreSQL test prerequisites and [the provisioning review](SUPABASE_STAGE_PROVISIONING.md) for the database security model.

## Pending publication

These workstation files are intentionally absent. They are outside the executable checks above.

- `scripts/stage_identity.py`, `scripts/replace_operator.py` and `scripts/stage_wsl.py` manage local certificates, identity replacement, encrypted mail, Chrome and the Windows loopback bridge. They require portability review. Never commit operator material or assume a replacement was activated.
- `backend/tests/test_stage_host.py` depends on the private identity helper. Its additional coverage includes the client certificate handshake, rejection of missing certificates and forged forwarding headers, cookie and CSRF forwarding, mailbox round trips and malformed envelopes. This coverage is excluded from the published test command.
- `.github/workflows/personal-staging.yml` is a proposed manual validation workflow. It is pending publication. There is no dispatch or deployment step for it in this checkout.

## Investigating the private Chrome failure

On the configured workstation, Windows forwards encrypted traffic from loopback 443 to Ubuntu-22.04 under WSL2 on loopback 8443. The dedicated Chrome profile trusts the server CA. The client identity is stored in Windows Current User Personal. Earlier disposable tests exercised this path.

1. Confirm the active operator kit matches the WSL public files and the browser presents the expected client certificate. Check validity, hostname and issuer. Keep mutual TLS and certificate validation enabled.
2. Check the two listeners separately. Distinguish a TLS failure from a connection closing before HTTP response headers. Require HTTP 200 and the staging HTML marker at `https://stage.localhost/` before requesting a code.
3. After recovery, use fresh fictional codes and verify two-account isolation, preset changes, refresh, recovery, logout and deletion. Record only sanitized status and the failing layer. Keep credentials, mailbox contents, codes, request bodies and network exports private.

Leave the public Render and Vercel deployments and Supabase grants unchanged.
