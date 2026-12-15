# Local setup and reproducibility

These PowerShell instructions describe a fresh Windows checkout; they were not rerun during the documentation phase. Phase 10A verified tests and builds using existing environments, and earlier documentation records a synthetic quickstart rehearsal. Other operating systems, current package-index availability and fresh installations are not verified here. Use Python 3.13 for the backend, Node.js 22 and a separate Python 3.12.10 research environment. Never enter real health information into this unvalidated prototype.

## Backend and a new synthetic database

From the repository root, create a new environment only if none exists:

```powershell
if (Test-Path backend/.venv) { throw 'Preserve the existing environment; use a fresh checkout.' }
python -m venv backend/.venv
./backend/.venv/Scripts/python -m pip install -r backend/requirements-ml.lock.txt
cd backend
$demoRoot = Join-Path ([IO.Path]::GetTempPath()) ('migramind-demo-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $demoRoot | Out-Null
$env:APP_ENV='development'
$env:DATA_MODE='synthetic'
$env:DEMO_ACKNOWLEDGEMENT='synthetic-only-no-real-health-data'
$env:DATABASE_URL='sqlite:///' + (Join-Path $demoRoot 'migramind-synthetic-demo.sqlite').Replace('\','/')
$env:CORS_ORIGINS='http://127.0.0.1:5185'
$env:ALLOWED_HOSTS='127.0.0.1,localhost'
$env:PORT='8015'
./.venv/Scripts/python -m alembic upgrade head
./.venv/Scripts/python -m app.demo provision
./.venv/Scripts/python -m app.serve
```

Provisioning asks for a fresh demo-only password and refuses a nonempty target. Confirm each command succeeds before proceeding. The base `backend/requirements.lock.txt` is sufficient for runtime; the ML lock includes offline test dependencies. **Never point migrations or provisioning at an existing personal database.** Preserve an existing database and use a separately approved backup/target plan for any future real migration. The application default is a local SQLite path; explicitly set `DATABASE_URL` to avoid accidentally selecting it.

In a second terminal from the repository root:

```powershell
cd frontend
npm ci
$env:VITE_API_URL=''
$env:VITE_DATA_MODE='synthetic'
$env:MIGRAMIND_API_PROXY='http://127.0.0.1:8015'
npm run build
node node_modules/vite/bin/vite.js preview --host 127.0.0.1 --port 5185 --strictPort
```

Open `http://127.0.0.1:5185`; sign in with the synthetic demo account documented by the provisioning workflow and the password just supplied. Stop both processes when done. The fixed demo fixtures are fictional; do not send real messages or location. Vite preview is a local rehearsal, not production hosting. See the [operations runbook](OPERATIONS_RUNBOOK.md).

## Personal and static modes

Editable local mode is a prototype. In a fresh terminal, use `APP_ENV=development`, `DATA_MODE=local` and an explicitly chosen **new disposable** `DATABASE_URL`, then start `python -m app.serve` from `backend`; initialize only that new target after reviewing migration steps. For frontend development run `npm run dev` from `frontend` with `VITE_DATA_MODE=local` and a matching local proxy. These are setup instructions, not permission to use real records.

For a static fictional portfolio build, unset `VITE_DATA_MODE`, `VITE_API_URL`, `VITE_HOSTED_DEMO`, `VITE_READ_ONLY_DEMO_MODE` and `MIGRAMIND_API_PROXY`, set `VITE_PORTFOLIO_MODE=true`, then run `npm run build` from `frontend`. The [static mode guide](../frontend/PORTFOLIO_DEPLOYMENT.md) explains its separate deployment boundary; this document does not authorize a deployment. Read-only demo mode has a distinct backend and platform requirements.

## Tests and research

From `backend`, set `APP_ENV=development`, `DATA_MODE=local`, and `DATABASE_URL=sqlite://` before `python -m pytest -q`; use only the isolated synthetic fixtures. The [validation report](FINAL_APPLICATION_VALIDATION.md) records the exact commands and Windows limitations. From `frontend`, `npm run test` and the mode-specific Vitest commands in that report exercise mocked components; browser full-stack tests require a separately verified disposable environment and the blocked Windows harness must not be used.

The [research guide](../ml/README.md) documents creation of `ml/.venv`, the separate PyTorch CPU wheel, the pinned requirements and Jupyter. The energy ZIP is external, not in Git; acquire it directly from the [UCI source](https://doi.org/10.24432/C5VC8G), place it outside the repository, and set `ENERGY_DATASET_ZIP` to the archive. The historical ZIP was not authenticated against a publisher checksum. Notebook kernels and working-directory assumptions require review before reproduction; do not use participant data or rescore the frozen test for documentation work.
