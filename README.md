# MigraMind

**A full-stack migraine diary that distinguishes a day without an episode from a day without a record.**

[**Try the interactive diary ↗**](https://migramind-fullstack.vercel.app/) · [**Explore the read-only portfolio ↗**](https://migra-mind.vercel.app/) · [View the ML research](ml/README.md)

![React 19](https://img.shields.io/badge/React-19-183642?logo=react&logoColor=61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-087F73?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-336791?logo=postgresql&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-07405E?logo=sqlite&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-AD3720?logo=pytorch&logoColor=white)

MigraMind pairs an episode diary with wellness check-ins, a calendar and descriptive reports. A person reviewing a difficult week can see two episodes on the same day, compare them with sleep and stress logs, and spot gaps in the record. A separate research project explores how to evaluate time-series models without leaking future information.

> **Portfolio status** · Two public demos are available. Private account workflows passed end-to-end verification with fictional records. Use fictional data only. MigraMind provides no diagnosis, clinical forecast or emergency response.

![MigraMind’s Warm Day dashboard with fictional user Alex, diary navigation and daily check-in options](docs/screenshots/dashboard.png)

## Try the diary

| Experience | What to try | Where the data goes |
| --- | --- | --- |
| [Interactive full-stack demo](https://migramind-fullstack.vercel.app/) | Select **Explore Demo**, add an episode, then open **View diary**. Change its preset to Wellness and check the counts in **Insights**. Refresh, then delete the entry. | A temporary SQLite session holds up to 6 entries and allows 24 changes. It expires after one hour and can end sooner on server restart. |
| [Read-only portfolio](https://migra-mind.vercel.app/) | Select **Explore Demo → Show example calendar**. Compare two episodes on January 2 with that day’s wellness check-in. Switch from Warm Day to Gentle Dark. | The browser reads fixed fictional examples. No account or backend is required. |

The interactive calendar marks **when a preset was added**. Its counts and percentages come from your current session. Historical charts are labeled illustrations. The read-only calendar shows **fictional episode dates**.

In the read-only tour, open **Early symptoms** to inspect a timed observation or **Insights** to review the reporting window and observation coverage. **Attack Mode** simplifies the interface. Both public demos disable calls, messaging and location sharing.

| Calendar and wellness · Gentle Dark | Attack Mode · mobile |
| --- | --- |
| ![January 2 selected with two fictional episodes and a wellness check-in alongside the month grid](docs/screenshots/selected-day.png) | ![Mobile Attack Mode showing the exit control and disabled emergency and tracking actions](docs/screenshots/attack-mobile.png) |

*All three screenshots were captured in Chrome from this repository’s static portfolio build using fictional fixtures.*

## Engineering decisions

| Challenge | Implementation |
| --- | --- |
| Avoid misleading patterns in an incomplete diary | [Pattern reports](frontend/src/PatternReport.tsx) distinguish unknown days, explicit episode-free reports and conflicting observations. Date-only entries stay separate from precisely timed onsets. |
| Let visitors edit records without collecting health details | The [sandbox](backend/app/hosted_sandbox.py) accepts predefined examples. The [Vercel relay](frontend/api/sandbox.mjs) allowlists operations, caps request bodies and keeps its upstream key out of browser code. |
| Keep temporary and persistent records apart | The [Render entry point](backend/app/render_sqlite.py) creates a fresh SQLite file, rejects a supplied database URL and runs only sandbox migrations. [Private staging](backend/app/personal_stage.py) verifies the PostgreSQL identity, schema revision and permissions before serving requests. |
| Recover an account without leaving old sessions active | [Verification and recovery](backend/app/staging_auth.py) use single-use codes that expire after 15 minutes. An encrypted test mailbox replaces outbound email. A password reset revokes previous sessions. |

## System architecture

```mermaid
flowchart LR
    UI["React + TypeScript"] --> Mode{"Application mode"}
    Mode -->|Static| Fixtures["Fictional fixtures"]
    Mode -->|Public diary| Sandbox["FastAPI visitor sessions"]
    Mode -->|Private staging| Accounts["FastAPI account sessions"]
    Sandbox --> Temp[("Temporary SQLite")]
    Accounts --> ORM["Owner-scoped SQLAlchemy queries"]
    ORM --> PG[("PostgreSQL")]
    Accounts --> Mail["Encrypted test mailbox"]
```

**Authentication and isolation.** The [private application](backend/app/auth.py) uses Argon2id password hashes, opaque session identifiers in Secure, HttpOnly cookies, origin and CSRF checks, idle expiry and shared PostgreSQL rate limits. The restricted runtime role connects over verified TLS. A [separate migration role](docs/SUPABASE_STAGE_PROVISIONING.md) manages the staging schema.

### Deployment topology

```mermaid
flowchart TB
    Visitor["Public browser"] --> Static["Vercel · static portfolio"]
    Visitor --> Web["Vercel · interactive diary"]
    Web -->|Same origin| Relay["Vercel function"]
    Relay -->|Authenticated HTTPS| API["Render · FastAPI + SQLite"]
    Operator["Private Chrome profile"] --> Bridge["Windows loopback · 443"]
    Bridge -->|Mutual TLS| Host["WSL2 · UI and API on 8443"]
    Host -->|TLS verify-full| Pool["Supabase session pooler · PostgreSQL"]
```

The private application serves its frontend and API from one origin. The Windows bridge forwards encrypted traffic to WSL2. Neither public demo connects to the private account database.

[System architecture](docs/SYSTEM_ARCHITECTURE.md) · [Authentication and privacy](docs/authentication-privacy.md) · [Public sandbox](docs/FREE_SQLITE_DEMO.md) · [Private verification](docs/PRIVATE_STAGE_HOSTING.md)

## Machine learning research

**Which observations were actually available at prediction time?** The [28 notebooks](ml/README.md) progress from Wine classification and fictional temporal experiments to a real forecasting task using appliance energy consumption **10 minutes ahead**.

The [frozen evaluation protocol](ml/reports/27_energy_evaluation_protocol.md) split one household’s observations chronologically into 13,796 training, 2,959 validation and 2,960 test examples. Expanding-window cross-validation fitted preprocessing within each fold. Validation guided model selection and early stopping before held-out scoring.

| Model | Test MAE ↓ | Test RMSE ↓ | Errors over 300 Wh ↓ |
| --- | ---: | ---: | ---: |
| Persistence (repeat the latest reading) | 26.75 Wh | 66.85 Wh | 38 |
| Tuned random forest | 25.43 Wh | **58.78 Wh** | **26** |
| Three-seed neural network ensemble | **23.36 Wh** | 60.20 Wh | 31 |

The neural ensemble reduced mean absolute error by **12.68%** relative to persistence. The forest made fewer large errors. Delaying the latest reading by just 10 minutes raised the ensemble’s validation MAE from 22.91 to 29.86 Wh, illustrating how much the result depends on timely inputs.

These results cover one household and one later test period. They establish no migraine prediction accuracy. The app serves no research model. Clinical forecasting would require consented longitudinal data, reliable observation timing and independent clinical validation.

[Full benchmark and error analysis](ml/reports/27_energy_final_model_evaluation.md) · [Transfer to migraine research](ml/reports/28_migraine_research_transferability.md) · [UCI Appliances Energy Prediction, Candanedo (2017), CC BY 4.0](https://doi.org/10.24432/C5VC8G)

## Testing and verification

- **[GitHub Actions](https://github.com/srishti997/MigraMind/actions/runs/50513532800)** passed all four jobs covering backend and offline ML tests, frontend tests and builds, isolated Chromium integration and the static portfolio.
- **[Private staging](docs/PRIVATE_STAGE_HOSTING.md)** passed 84 focused backend tests in an isolated checkout. A separate Chrome run verified two fictional accounts, registration, encrypted code delivery, personalized empty dashboards, diary edits, wellness, early symptoms, calendar and insights.
- **Persistence and cleanup** were checked across browser refresh and application restart. The second account could not see the first account’s records. Logout and recovery invalidated old sessions. PostgreSQL checks confirmed removal of both test accounts, codes, sessions and associated records.

See the [validation index](docs/FINAL_VALIDATION_INDEX.md) for earlier test counts, platform skips and accessibility review scope. These checks do not establish clinical safety, production security certification or WCAG conformance.

## Run locally

### Static portfolio · Node.js 22

From the root of a fresh checkout, use a PowerShell terminal with no other `VITE_*` or `MIGRAMIND_API_PROXY` settings. This path needs no credentials or database.

```powershell
cd frontend
npm ci
$env:VITE_PORTFOLIO_MODE = 'true'
npm run build
node node_modules/vite/bin/vite.js preview --host 127.0.0.1 --port 5185 --strictPort
```

Open [http://127.0.0.1:5185](http://127.0.0.1:5185) and choose **Explore Demo**. Stop the preview with Ctrl+C.

<details>
<summary><strong>Full-stack synthetic setup and isolated backend tests</strong></summary>

Use Python 3.13 and Node.js 22. Start in the repository root in a separate PowerShell terminal. Stop on any error.

```powershell
if (Test-Path backend/.venv) { throw 'Use a fresh checkout' }
py -3.13 -m venv backend/.venv
./backend/.venv/Scripts/python -m pip install -r backend/requirements-ml.lock.txt -r backend/requirements-stage.txt
./backend/.venv/Scripts/python -m pip check
```

For the synthetic application, follow the [two-terminal quickstart](docs/LOCAL_SETUP.md) beginning at `cd backend` after environment creation. It creates a disposable SQLite target, runs Alembic migrations, provisions a fictional account and configures the Vite proxy. Never point these commands at a personal database. Local SQLite records lack application-level encryption.

For isolated backend tests, use a fresh terminal at the repository root with the environment above installed.

```powershell
cd backend
$env:APP_ENV = 'development'
$env:DATA_MODE = 'local'
$env:DATABASE_URL = 'sqlite://'
$env:PYTHON_DOTENV_DISABLED = '1'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
./.venv/Scripts/python -m pytest -q -ra -p no:cacheprovider
```

[Frontend test commands and platform notes](docs/FINAL_APPLICATION_VALIDATION.md) · [Static build guide](frontend/PORTFOLIO_DEPLOYMENT.md)

</details>

<details>
<summary><strong>Reproduce the offline research</strong></summary>

Use the [ML environment guide](ml/README.md) to create a separate Python 3.12.10 environment with the pinned dependencies, CPU PyTorch and Jupyter. Download the UCI archive outside the repository and set `ENERGY_DATASET_ZIP` to its path. The guide documents data provenance, notebook order and reproduction limits.

</details>

## Repository guide

[Frontend](frontend/) · [Backend](backend/) · [Research](ml/) · [Technical documentation](docs/) · [Experimental prototypes](prototypes/) · [Portfolio and interview notes](docs/PROJECT_PORTFOLIO.md)
