# MigraMind

MigraMind is an independent migraine diary and support prototype, paired with a reproducible machine-learning research program. It explores how people can record episodes and wellness information while keeping missing observations, privacy boundaries and the limits of prediction visible.

**[Explore the fictional portfolio demonstration](https://migra-mind.vercel.app/)** — an existing static demonstration using fictional records. Its deployed revision has not been independently compared with this branch. Do not enter real health information. The application does not diagnose, treat or prevent migraine, and no clinically validated migraine forecast is available.

## Problem and objectives

Longitudinal health diaries can be difficult to interpret: entries may be incomplete, timestamps may be retrospective and a blank day is not evidence of a migraine-free day. MigraMind provides recording and descriptive tools while researching the engineering needed for responsible temporal forecasting. The portfolio project prioritizes explicit uncertainty, account isolation, reproducible experiments and honest limits over unsupported clinical claims.

## Application features

- Episode diary with symptom, medication and severity records; wellness, sleep, stress, early symptoms and daily check-ins.
- Calendar history, dashboard and descriptive analytics that distinguish missing information from observed values.
- User-initiated Attack Mode, support information and trusted contacts. Calls, messaging and sharing require user action; this is not a verified emergency-response service.
- Authentication, account-scoped data and session controls. Research-preparation export requires explicit confirmation and is not automatically anonymized or clinical research enrollment.
- Separate personal, synthetic demonstration, static fictional portfolio and read-only demonstration modes. Forecasting remains unavailable; descriptive insights are not predictions.

## Architecture and stack

React 19 and TypeScript power the Vite frontend. FastAPI, SQLAlchemy and Alembic provide API routes, persistence and migrations; local development uses SQLite. Opaque cookie sessions, owner-scoped queries, CSRF/origin checks and input validation form part of the prototype boundary. [System architecture](docs/SYSTEM_ARCHITECTURE.md) documents the implementation, modes and limitations.

```mermaid
flowchart LR
  U[User] --> F[React + TypeScript frontend]
  F -->|authenticated API| A[FastAPI]
  A --> O[SQLAlchemy + owner checks]
  O --> D[(SQLite: local development)]
  M[Offline research notebooks] -. separate .-> F
  P[Fictional static portfolio] -. no personal API .-> F
```

## Machine-learning research

The [research guide](ml/README.md) indexes all 28 notebooks: bundled Wine classification, fictional temporal experiments, and actual appliance-energy forecasting. The energy experiments reproduce a next-10-minute objective with chronological partitions, training-only preprocessing, temporal cross-validation, classical and neural models, explainability diagnostics and a frozen held-out evaluation.

On one household's later energy test period, the preselected ANN ensemble achieved **23.3554 Wh MAE**, versus **26.7466 Wh** for persistence and **25.4285 Wh** for a tuned random forest: a **12.68%** MAE improvement over persistence. The forest had lower RMSE and fewer errors above 300 Wh. These are energy results, not migraine prediction performance. See the [full comparison](ml/reports/27_energy_final_model_evaluation.md) and [frozen protocol](ml/reports/27_energy_evaluation_protocol.md).

## Validation and limitations

The [validation index](docs/FINAL_VALIDATION_INDEX.md) links the application, UI and security reviews. Recorded checks include **360 backend tests passed / 27 platform-specific skips**, **199 frontend component tests passed** across four modes, **89 focused security tests passed** (overlapping the backend suite), TypeScript checking, four production builds and synthetic SQLite persistence across a process restart.

Browser-based full-stack integration, rendered responsive layouts, screen-reader testing and POSIX-specific contract checks remain unverified in the reviewed Windows environment; PostgreSQL execution remains blocked. This is not WCAG conformance, comprehensive security certification, production health software or clinical validation. Local records are not application-encrypted at rest; account recovery and operational backup integration are not established. Do not use actual health data in an unvalidated prototype.

## Repository map

| Path | Contents |
| --- | --- |
| [frontend](frontend/) | React application, mode-specific fixtures and component tests |
| [backend](backend/) | FastAPI routes, authentication, models, migrations and tests |
| [ml](ml/) | Independent notebooks, locked research environment and reports |
| [docs](docs/) | Architecture, privacy, validation and project documentation |
| [prototypes](prototypes/) | Explicitly experimental synthetic exercises; not application features |

## Local setup and reproducibility

The following are documented setup instructions, not a new installation verification. Use a fresh checkout, Python 3.13 for the backend and Node.js 22; dependency locks and platform wheels determine reproducibility. Do not target a pre-existing database. The [local synthetic quickstart](docs/LOCAL_SETUP.md) includes full backend startup, a separately created disposable SQLite target, synthetic provisioning and frontend configuration. The [static mode instructions](frontend/PORTFOLIO_DEPLOYMENT.md) describe its isolated build; do not deploy without separate authorization.

```powershell
# Fresh checkout; stop rather than overwrite an existing environment.
if (Test-Path backend/.venv) { throw 'Use a fresh checkout' }
python -m venv backend/.venv
./backend/.venv/Scripts/python -m pip install -r backend/requirements-ml.lock.txt
cd frontend
npm ci
```

For isolated tests, set `APP_ENV=development`, `DATA_MODE=local` and `DATABASE_URL=sqlite://` before importing the backend, then run `python -m pytest -q` from `backend`; see [safe test details](docs/FINAL_APPLICATION_VALIDATION.md). Frontend mode-specific commands and limitations are in the same report. The [ML guide](ml/README.md) covers the separate Python 3.12 research environment, Jupyter and the external UCI archive. Never run migrations against an existing personal database without a separately reviewed backup and target plan.

## Security, future direction and attribution

The current local database is not application-encrypted at rest; exports can contain private data. Production ingress, durable rate limiting, backup and recovery, account recovery, privacy review and operational monitoring remain unresolved. A clinically useful forecasting system would also require consented longitudinal data, reliable point-in-time availability and revisions, observed outcome coverage, independent participant/time validation and clinical evaluation. These are future requirements, not evidence of current predictions.

Actual energy research uses Candanedo (2017), [UCI Appliances Energy Prediction](https://doi.org/10.24432/C5VC8G), **CC BY 4.0**. Wine is a bundled nonclinical benchmark; fictional experiments are explicitly labelled. See the [portfolio and interview summary](docs/PROJECT_PORTFOLIO.md) and [research transferability report](ml/reports/28_migraine_research_transferability.md).
