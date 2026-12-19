# Private fictional account rehearsal

The revision 010 project passed the [private WSL2 and Chrome rehearsal](PRIVATE_STAGE_HOSTING.md), including restart persistence, account isolation and PostgreSQL cleanup. Keep this environment restricted to fictional data. Skip the original provisioning instructions below.

Keep the two public demos, the personal database and all research separate. Only use an empty, independently identified staging database, synthetic presets and assigned tester-00@example.test through tester-99@example.test identities. Use random test passwords. No real mail, medical information, contacts, location, clinical estimates or external communication. Assignment and mailbox custody are external operator responsibilities. Anybody with the mailbox private key can reset any tester account.

## Reproduce locally

From frontend with the locked dependencies installed run `npx --no-install tsc --noEmit` and `npx --no-install vite build --config vite.stage.config.ts`. Use a clean build environment without VITE variables. Ship only personal-stage/dist as frontend assets, alongside the backend with the same relative paths.

From backend in a clean Python 3.13 environment install `python -m pip install -r requirements-stage.txt`. Run `python -m pytest tests/test_personal_stage.py` and `python -m stage_check`. The latter requires Windows, PostgreSQL 17 tools at their standard path, Node, the built bundle and Chrome. It starts a temporary SCRAM cluster on loopback, applies the personal migration chain, tests independent clients, a separate restore database and Chrome, then stops and removes the cluster. It ignores external database configuration. The temporary database certificate is trusted explicitly by the app driver. Chrome accepts a self-signed loopback certificate for this test only. The browser receives a disposable proxy key and test codes over pipes. This does not test a public proxy or a hosted provider.

## Provision only after authorization

For the dedicated fictional Supabase project use [the Phase 19C helper](SUPABASE_STAGE_PROVISIONING.md) instead of manually running steps 1–3. The helper supplies the migration connection. For the application use the runtime settings in steps 3–5. Never configure a personal or production service with these staging credentials.

1. Use a dedicated, empty project. Confirm project ID, host, database and CA independently. Disable the Data API or exclude migramind_stage from all exposed schemas. No browser database credentials. Check default grants to provider and API roles. In a private admin console create two login roles with distinct random SCRAM passwords via protected password prompts. Give neither role memberships, superuser, CREATEDB, CREATEROLE, replication or BYPASSRLS. Use NOINHERIT. Grant CONNECT to the staging database. Provision as follows with a suitably authorized administrator.

```sql
CREATE SCHEMA migramind_stage AUTHORIZATION mm_stage_migrator;
ALTER ROLE mm_stage_migrator SET search_path = pg_catalog, migramind_stage, pg_temp;
ALTER ROLE mm_stage_runtime SET search_path = pg_catalog, migramind_stage, pg_temp;
```

2. For other staging targets the runtime must lack database CREATE, schema CREATE and TEMP. Do not change shared privileges to satisfy a check. The only inherited TEMP exception is the specific fictional Supabase project documented above.
3. Inject environment through a protected supervisor with no dotenv, DATABASE_URL or PG-prefixed variables. Use APP_ENV=personal-staging, STAGE_ACK=private-fictional-only, STAGE_ORIGIN equal to the exact lowercase HTTPS origin without slash or port, STAGE_DB_HOST equal to the provider hostname, STAGE_DB_NAME equal to migramind_personal_staging or postgres, STAGE_DB_CA equal to an absolute trusted CA file, STAGE_DB_USER and STAGE_DB_PASSWORD for the specific role. From backend run `python -m app.stage_migrate` once as mm_stage_migrator. It requires an empty owned schema, injects an explicit connection into Alembic through revision 010 and installs staging tables, constraints and grants atomically. Never use the default migration CLI. Remove migrator access from the service.
4. Switch to mm_stage_runtime. Supply STAGE_PROXY_KEY as 32 random bytes encoded in lowercase hex, STAGE_MAIL_DIR as a dedicated service-owned Linux directory mode 0700 outside all served paths and STAGE_MAIL_PUBLIC_KEY as a read-only PEM RSA public key file of at least 3072 bits. Keep the private key offline. Run one worker from backend.

```sh
python -m uvicorn app.personal_stage:create_app --factory --host 127.0.0.1 --port 8018 --workers 1 --proxy-headers --forwarded-allow-ips 127.0.0.1 --no-access-log --log-level critical
```

5. Require an authenticated private HTTPS gateway on the same machine. Only the gateway may reach the loopback listener. Deny unapproved users before serving any route. Overwrite Host with the canonical hostname and X-Forwarded-Proto with https. Remove Forwarded, X-Forwarded-For and all incoming stage headers. Inject X-Stage-Key and X-Stage-Client from the protected secret and verified client IP. Never forward user-supplied IPs. Preserve cookies, Origin, Content-Type and X-CSRF-Token. No caching, cross-origin access, request tracing, cookie/header/body logs, SQL parameter logs or error reporting with local variables. Bound connections, header sizes, rates and timeouts at the gateway. Verify direct-origin denial, spoofed headers, invalid TLS, cookie flags, idle expiry and account isolation before admitting testers. No public fallback.
6. Assign a reserved address per operator-approved tester. Decrypt a new .mail file offline via RSA-OAEP SHA-256 with MGF1 SHA-256 and empty label. The payload is address, purpose and code separated by spaces. Deliver only to the assigned tester through a private channel after identity checks. Never paste codes into logs, URLs, tickets or shell arguments. Delete envelopes after delivery or 15 minutes. Unknown and ineligible requests receive an indistinguishable response and decoy envelope. A later request replaces the prior code. This rehearses possession of a code, without proving real email ownership.

## Security and recovery

Sessions use Secure HttpOnly host cookies, SameSite=Lax, CSRF tokens and exact write origins. Idle expiry is 30 minutes with explicit renewal and a four-hour hard cap. PostgreSQL enforces fixed 15-minute authentication budgets of 15 per address, 60 per IP and 300 total. The hash semaphore permits two Argon2id operations per process. Budget denial can temporarily affect other users. Do not scale workers without reviewing memory and aggregate limits. Daily as a maintenance owner purge expired migramind_stage.stage_codes, expired migramind_stage.login_sessions and migramind_stage.stage_limits whose period is older than 96 quarter-hour intervals. Treat hashed IPs as potentially identifiable. Monitor disk and failures without recording payloads.

For small fictional databases use a private backup job with verified TLS, a dedicated read-only identity and credentials provided by a protected service file. Use matching pg_dump tools and a fresh connection with verified identity. Keep the schema filter and qualified exclusions. Restore into an isolated empty target using a fresh session. Use schema-qualified deletion and verification queries with pg_catalog first and pg_temp explicitly last. Capture custom binary stdout directly in memory. Never create plaintext dump files. Use the following options.

```sh
pg_dump -Fc --no-owner --no-acl -n migramind_stage --exclude-table-data=migramind_stage.login_sessions --exclude-table-data=migramind_stage.stage_codes --exclude-table-data=migramind_stage.stage_limits
```

Use app.stage_backup.seal with a new 32-byte key per dump. Persist only ciphertext, store the wrapped key separately with restricted recovery access and record snapshot time and deletion ledger position. Test unseal and abort on authentication failure. Pipe authenticated bytes to `pg_restore --no-owner --no-acl --single-transaction --exit-on-error` in a fresh isolated database as the migration owner. Check revision, marker, constraints, row counts and empty excluded tables. Reapply the REVOKE and GRANT section of app/stage_migrate.py. Never rerun initialization over restored data.

Before reconnecting any client, replay deletions recorded since the snapshot by immutable user ID in the same database lineage, child rows first as in auth.py. Verify no orphaned rows or revived sessions and repeat isolation tests. If the deletion history is incomplete, discard the restore. For this rehearsal expire snapshots and keys within seven days, remove test accounts when done and destroy obsolete copies. The automated rehearsal covers one deletion with a surviving second account. Scheduled backups, durable deletion ledger, retention enforcement, key rotation and disaster recovery are operator work still required.

## Supabase Free assessment

[Direct PostgreSQL](https://supabase.com/docs/guides/database/connecting-to-postgres) on port 5432 generally needs IPv6. Prefer direct for migrations. For IPv4 try the session pooler on port 5432 with role.projectref as username, only if the backend sees the expected database role, search path and privileges. Avoid transaction pooling on 6543. Verify the endpoint certificate against the correct CA and exact hostname with sslmode=verify-full. Enable [SSL enforcement](https://supabase.com/docs/guides/database/ssl-enforcement). Neither a dashboard key nor the postgres admin role belongs in the application. Test provider-specific grants, schema ownership, session state, connection limits and private schema isolation before accepting compatibility.

[Free plan](https://supabase.com/pricing) includes 500 MB per database, 5 GB egress, two active projects and pausing after a week of inactivity. Automatic backups and point-in-time recovery are excluded. Check current account availability. Database cost could be ₹0 within those limits. A private gateway, application host and secure backup storage are separate dependencies. No hosted compatibility or cost guarantee.

Keep real records blocked pending verified provider controls, legal and privacy review for the intended jurisdictions, consent, retention and deletion guarantees, incident response, restore exercises, independent security testing, production email ownership and recovery protections, and review of access by administrators. Ownership is enforced in application queries. There is no independent per-account database row policy.
