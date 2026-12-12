# Migraine ML research workspace

Two independent tracks: COMPETE's observed 12-week treatment-response outcome and future longitudinal migraine forecasting. Neither is a clinical decision tool. No participant-level data has been acquired. Keep all participant data outside Git and follow [data governance](../docs/ML_DATA_GOVERNANCE.md).

## Environment on Windows

From this repository in PowerShell:

```powershell
.\ml\.venv\Scripts\Activate.ps1
python -m pip install --isolated --no-deps --index-url https://download.pytorch.org/whl/cpu --only-binary=:all: torch==2.9.1+cpu
python -m pip install --isolated --index-url https://pypi.org/simple --only-binary=:all: -r ml/requirements-lock.txt
python -m pip check
deactivate
```

The environment is local and ignored, not a substitute for access controls. Recreate it using Python 3.12 and the pinned lock file; platform-specific wheel availability and Python compatibility can change. Do not run the install until the lock file exists. Do not store records, secrets or model artifacts in Git.

## Track organization

| Resource | COMPETE response | Future migraine forecasting |
|---|---|---|
| Data | separately approved secure storage outside the worktree, designated `compete` | separate approved storage designated `forecasting` |
| Notebooks | `ml/notebooks/compete/` when needed | `ml/notebooks/forecasting/` when needed |
| Features and analysis code | `ml/src/compete/` when needed | `ml/src/forecasting/` when needed |
| Models | controlled storage designated `compete` | controlled storage designated `forecasting` |
| Reports | `ml/reports/compete/` when needed, with disclosure review | `ml/reports/forecasting/` when needed, with disclosure review |

Paths describe an organizational convention, not permission to create or share sensitive outputs. Use provider-approved locations and terms; do not fabricate datasets or clinical results. See [COMPETE acquisition readiness](../docs/ML_COMPETE_ACQUISITION.md).
COMPETE aggregate validation helpers and synthetic tests are prepared. Actual dataset inspection remains blocked pending ethics confirmation, exact input paths and verified private storage. See ../docs/ML_COMPETE_DATASET_VALIDATION.md.

Synthetic-only schema, target, feature selection, preprocessing and partition safeguards are documented in ../docs/ML_COMPETE_PREPROCESSING.md. Fit transforms on training data only. Actual COMPETE processing remains blocked pending ethics and independent safe-storage review.

Synthetic-only in-memory ingestion and training-only orchestration are described in ../docs/ML_COMPETE_INGESTION.md. Real workbook ingestion remains blocked.

Independent research context and remaining private-storage and ingestion blockers are recorded in ../docs/ML_COMPETE_STORAGE_READINESS.md. Fictional extraction and workbook checks do not authorize real-data ingestion.
