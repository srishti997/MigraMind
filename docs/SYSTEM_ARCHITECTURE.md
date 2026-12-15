# System architecture

## Implemented application

The frontend is React 19, TypeScript and Vite; the backend is FastAPI with SQLAlchemy ORM and Alembic migrations. Local development defaults to SQLite, although the URL is configurable. Exact constraints and pins are in [frontend package manifest](../frontend/package.json), [backend requirements](../backend/requirements.txt) and [backend lock](../backend/requirements.lock.txt). The application is a prototype, not a clinically validated forecasting service.

```mermaid
flowchart LR
 U[User] --> UI[React / TypeScript UI]
 UI --> API[FastAPI routes]
 API --> AUTH[Session and owner checks]
 AUTH --> ORM[SQLAlchemy]
 ORM --> DB[(SQLite local target)]
 MIG[Alembic migrations] -. explicit operator action .-> DB
 R[Offline ML notebooks] -. no model serving .-> API
```

## Authentication and data flow

Passwords use Argon2id; opaque session tokens are represented server-side by digests. Cookies, session expiry, origin/CSRF checks, rate limits and owner-scoped queries are implemented. The limiter is process-local; account recovery and production operational assurance remain unresolved. Production settings require stricter configuration than local development. See [security acceptance](FINAL_SECURITY_AND_ACCEPTANCE.md).

```mermaid
sequenceDiagram
 participant B as Browser
 participant A as FastAPI
 participant S as Session / ownership
 participant D as SQLite
 B->>A: Cookie + CSRF token + request
 A->>S: Validate session, origin, token, owner
 S->>D: Owner-scoped query or mutation
 D-->>A: Authorized records
 A-->>B: Response / sanitized error
```

```mermaid
flowchart LR
 D[Diary, wellness, check-ins] --> V[Validation and owner scope]
 V --> DB[(Application database)]
 DB --> H[History / calendar]
 DB --> I[Descriptive analytics]
 DB --> X[Confirmed research-preparation export]
 X --> N[Not automatically anonymized or enrolled]
```

Daily check-ins have a revision trail; ordinary episode edits do not provide a complete historical as-of audit. Research export is not a clinical training dataset. Missing days are not confirmed migraine-free.

## Modes, testing and deployment

```mermaid
flowchart TD
 UI[Frontend mode selection] --> P[Personal: authenticated prototype API]
 UI --> S[Synthetic: dedicated synthetic backend boundary]
 UI --> F[Static portfolio: fictional fixtures; no personal API]
 UI --> R[Read-only demo: separate bounded demo API]
```

Mode configuration rejects contradictory settings. Tests include in-process FastAPI/SQLite synthetic fixtures, mocked React/Vitest component tests, migrations and separately configured browser/contract suites. Phase 10A/10B evidence and platform-specific exclusions are in the [validation index](FINAL_VALIDATION_INDEX.md). Browser, POSIX and PostgreSQL gaps remain. The existing public link is a static fictional demonstration; its deployed revision and configuration were not independently verified in this phase. Backend deployment templates and reverse-proxy/production designs are documented but not attested as operating services. Encrypted-backup exercises are isolated synthetic prototypes, not integrated recovery.

## Research separation and proposed future system

The independent [ML workspace](../ml/README.md) uses a separate environment. No energy or fictional model is connected to migraine prediction; the forecast endpoint returns no validated probability.

```mermaid
flowchart LR
 C[Proposed consented collection] --> A[Proposed point-in-time features and coverage]
 A --> E[Eligibility and quality checks]
 E --> T[Offline participant/time-aware training]
 T --> V[Independent evaluation and approval]
 V --> M[Versioned model registry]
 M --> P[Proposed calibrated prediction or abstention]
 P --> O[Monitoring and reassessment]
```

Every box in this diagram is proposed for a future authorized system, not an implemented clinical forecasting pipeline. Reliable outcomes, consent, ethics/privacy, independent validation, calibration, security and clinical utility must be established separately.
