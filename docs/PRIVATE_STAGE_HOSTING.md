# Private fictional staging

## Private verification status

**The private fictional rehearsal passed.** The operator confirmed both the final browser result and PostgreSQL cleanup. The Windows staging processes and listeners were closed and the WSL distribution was stopped after the run.

- Chrome selected the current client certificate and loaded the private application. The earlier ERR_EMPTY_RESPONSE is resolved. Separate HTTPS checks rejected the retired client and a connection without a client certificate.
- Two newly registered fictional accounts received encrypted verification messages, signed in and showed their own names and empty initial dashboards. The second account could not see the first account's entries.
- The run created, displayed, edited and deleted a diary entry. It checked wellness and early symptom presets, calendar entries, descriptive counts, refresh and persistence after restarting the WSL application.
- Logout and password recovery invalidated the previous sessions. The browser deleted both accounts. A read-only PostgreSQL check confirmed removal of their accounts, verification and reset codes, sessions, diary entries, wellness records and early symptoms. Encrypted envelopes and shared rate counters have separate retention.
- After rotating only the restricted runtime password, the operator confirmed that the new login succeeded, no other runtime backends were present and the retired login was explicitly rejected.

The isolated publication checkout passed 84 backend tests, dependency checks, TypeScript, the staging build and verification of 15 allowlisted release files. The live run used a temporary local controller to automate the restart. The instructions below cover the same checks with a manual restart. The controller and all private material stay outside Git.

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
python -B -m pytest -q --noconftest tests/test_stage_host.py tests/test_private_rotation.py tests/test_personal_stage.py tests/test_stage_routine.py tests/test_supabase_stage.py
Pop-Location
python -B scripts/stage_bundle.py
~~~

The final command verifies the allowlist without creating an archive. See [the private rehearsal notes](PERSONAL_STAGING.md) for the separate disposable PostgreSQL test prerequisites and [the provisioning review](SUPABASE_STAGE_PROVISIONING.md) for the database security model.

## Existing private workstation

Use Windows PowerShell, installed Chrome, OpenSSL, Node, Python with Tk and the staging dependencies, and the existing Ubuntu-22.04 distribution. Windows loopback 443 forwards encrypted bytes to WSL loopback 8443. The dedicated Chrome profile trusts the private server CA without a Windows-wide trust change. Client certificates use Windows Current User Personal. Never bypass validation. Keep operator files outside Git.

The scripts assume the previously configured WSL home with protected .migramind-stage, .mm-venv, stage-release and operator-installed .mm21/configure and .mm21/start. These two local executables and all trust material remain external prerequisites. Do not run identity generation or replacement as part of normal verification.

Set $python to the full Windows staging interpreter path and $ca to the previously pinned pooler certificate path. For an authorized runtime password change, keep staging stopped. Never paste a plaintext password into the SQL Editor. The private dashboard procedure uses a locally generated SCRAM verifier for mm_stage_runtime and disconnects only that role's other PostgreSQL sessions. Protect the verifier as sensitive material, including dashboard history. The one-time clipboard handoff is outside the repository.

Allow the session pooler to refresh its cached credentials. Verify the new login followed by explicit rejection of the retired password in masked dialogs.

~~~powershell
& $python -I -B .\scripts\rotate_runtime.py $ca verify
~~~

A network failure or timeout does not establish rejection. If authentication is uncertain, keep staging stopped. Do not repeat a password change to test it. Review provider activity separately for suspicious use. Successful rotation cannot establish that no prior access occurred.

Use an exclusive rehearsal window with no other registrations. In terminal one run the following and enter the restricted runtime password in the masked Windows dialog only. Never type credentials at a shell prompt. The launcher uses a private pipe and checks that echo is off on the isolated Linux terminal before forwarding input. It discards child terminal output.

~~~powershell
python -B .\scripts\stage_wsl.py
~~~

In terminal two run the following from the same repository.

~~~powershell
& $python -I -B .\scripts\check_private.py $ca
~~~

Enter the fictional mailbox passphrase first, then the restricted runtime password for read-only checks. Leave the Chrome picker untouched. When prompted, stop terminal one's launcher with Ctrl+C and run it again. Wait for startup before selecting OK. Require both browser success and the PostgreSQL cleanup result. The check reserves no global namespace. It checks two unused addresses, consumes only fresh matching deliveries and uses application deletion for accounts it created. On interruption, review residual test IDs before retrying. Encrypted deliveries and shared abuse counters have separate retention.

The mailbox key was replaced independently of the TLS identities. The browser check verifies the WSL public files and the encrypted mailbox key pair, then relies on the installed Windows client and mandatory mutual TLS. It never needs to unlock the client archive. The older encrypted messages and corresponding mailbox key files are archived outside Git under `mailbox-before23` in the respective WSL and Windows private directories. They require their previous passphrase. The new mailbox passphrase cannot unlock the original client archive. Keep the installed client in place.

The personal-staging workflow only runs manual offline checks. It has no hosting or provisioning job. Keep public deployments unchanged.
