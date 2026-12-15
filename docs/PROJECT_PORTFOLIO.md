# MigraMind: portfolio and interview summary

[Existing fictional static demonstration](https://migra-mind.vercel.app/) · [System architecture](SYSTEM_ARCHITECTURE.md) · [Research overview](../ml/README.md) · [Validation](FINAL_VALIDATION_INDEX.md)

## Overview

MigraMind is an independent diary and support prototype with a separate ML research program. It records episodes and wellness information, presents descriptive history and preserves unknown values. No validated migraine forecasting probability is served. The existing demo is fictional; its deployed revision was not verified against this branch.

## Technical description

The React/TypeScript interface talks to a FastAPI application backed by SQLAlchemy and SQLite in local development, with Alembic migrations. Account-scoped access, opaque sessions, CSRF/origin controls and mode boundaries support a prototype privacy posture. Daily check-in revisions preserve a narrower audit trail than ordinary episode records. A static portfolio mode uses fictional fixtures without personal API access in tested flows. Attack Mode provides user-controlled support actions, not an emergency dispatch guarantee.

The separate research workspace progresses from bundled Wine classification and fictional temporal exercises to one-household appliance-energy prediction. It uses temporal splits, preprocessing fitted on training only, bounded tuning, classical and neural models, paired block-bootstrap uncertainty and a frozen later test. The preselected ANN ensemble attained 23.3554 Wh MAE versus persistence 26.7466 Wh, a 12.68% improvement; the forest had lower RMSE. These results do not establish clinical migraine accuracy.

## Resume-ready points

- Built a React/TypeScript and FastAPI diary prototype with account-scoped records, session/CSRF boundaries, descriptive analytics and explicitly fictional demonstration modes.
- Developed a 28-notebook research sequence spanning classification, temporal leakage control, model calibration, classical forecasting, recurrent networks, attention and explainability.
- Evaluated a preselected appliance-energy ensemble on a later held-out period, reporting paired temporal bootstrap uncertainty and measurement-delay sensitivity alongside baselines.
- Validated synthetic application workflows with backend, frontend, build and security tests, documenting platform skips and unresolved browser/accessibility limits rather than claiming certification.

## Interview talking points

**ML:** explain point-in-time cutoffs, target timestamps, purged boundaries and why ordinary random K-fold can leak future context; compare MAE and RMSE, persistence, three-seed ensemble metrics, serially dependent block bootstrap, and why attention/importance is not causality. Explain the distinction between energy results and the proposed 24-hour migraine-onset target.

**Software engineering:** discuss layered API ownership enforcement, HttpOnly session cookies, CSRF/origin checks, revision history, null versus zero, synthetic fixtures and independent application modes. Describe local SQLite and process-local throttling as prototype constraints, not production guarantees.

**Decisions and lessons:** freezing a protocol before test scoring limits test-driven selection; recording measurement-availability assumptions can materially change results; bootstrap and multiple seeds answer different uncertainty questions; tests with mocks are not browser integration; password hashing is not database encryption.

## Limitations

No user-adoption, clinical outcome, diagnosis or production-readiness claim is made. Browser full-stack, assistive technology, POSIX-specific contract checks, PostgreSQL execution and production operations have outstanding verification gaps. Real longitudinal migraine research requires authorized collection, point-in-time revisions, outcome coverage, participant/time-separated validation, clinical evaluation and privacy governance. Recovery, encryption at rest, account recovery and durable rate limiting remain future requirements.
