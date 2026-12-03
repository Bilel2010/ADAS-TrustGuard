# ADAS TrustGuard

**Academic automotive Safety & Security simulation | Python 3.11 | Virtual CAN | Isolation Forest | Streamlit**

An experimental supervisor for automatic emergency braking (AEB) with deterministic protection and advisory anomaly detection. Software-only, isolated VirtualBus. Not certified, not suitable for real vehicles.

[![Regression](https://github.com/Bilel2010/ADAS-TrustGuard/actions/workflows/ci.yml/badge.svg)](https://github.com/Bilel2010/ADAS-TrustGuard/actions/workflows/ci.yml)

## Architecture

```mermaid
flowchart LR
  V[Vehicle dynamics] --> S[Virtual radar / camera]
  S --> F[Synthetic anomalies]
  F --> CAN[Virtual CAN / DBC]
  CAN --> A[AEB and perception fusion]
  CAN --> M[Deterministic supervision]
  CAN --> I[39 features / Isolation Forest]
  I --> W[Advisory alerts]
  A --> M
  M --> B[Brake ECU]
  B --> V
  M --> UI[Telemetry / Streamlit]
  W --> UI
```

Modes: A = baseline AEB; B = deterministic TrustGuard; C = B + advisory Isolation Forest. AI does not authorize braking. Ground truth and labels are restricted to evaluation. All identifiers and observations are synthetic.

## Install (Windows / PowerShell)

Clone your authorized repository and use Python 3.11 via Conda.

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\setup.ps1
```

The setup installs the dependencies and runs checks. For a fresh clone, generated datasets, reports and model are intentionally absent. Reproduce them using the scripts below. Preserve existing evidence; use a new clone or new run name rather than overwriting.

```powershell
conda run --no-capture-output -n adas-trustguard-py311 python -u scripts/run_j08.py
conda run --no-capture-output -n adas-trustguard-py311 python -u scripts/verify_j08.py
conda run --no-capture-output -n adas-trustguard-py311 python -u scripts/run_j09.py
conda run --no-capture-output -n adas-trustguard-py311 python -m streamlit run dashboard/app.py --server.address 127.0.0.1
```

Open http://127.0.0.1:8501. Select a scenario and modes A/B/C. Replay calculated trajectories, inspect perception/CAN, score and supervisor state, and export. Never load an untrusted joblib artifact. See `docs/j14/user_manual.md`.

## Validation

```powershell
conda run --no-capture-output -n adas-trustguard-py311 python -u -m pytest -v -s
```

J12 Windows benchmark: 141 runs across 47 cases; collisions A/B/C = 11/9/9. Five avoided, three introduced; on fresh cases 3/5/5. These results do not establish general safety or superiority of AI. The J15 target is 547 passing tests; confirm using actual CI and local logs. The J14 safety case records 13 requirements and eight open risks. See `docs/j14/` and `docs/validation/`. The package metadata stays at 0.1.0 to preserve J01 regression contracts; v1.0.0 is a Git academic release tag, not a PyPI version.

## Repository

- `src/trustguard/`: reusable simulation, CAN, AI, safety, service and evaluation modules
- `configs/`, `scenarios/`: reproducible experiments
- `dashboard/`: Streamlit control center
- `scripts/`, `tests/`: execution and regression
- `docs/`: engineering analyses, evidence and guides

No physical bus, public deployment or real-time guarantee. The repository may remain private; invite authorized evaluators if required. No license is granted by this README; choose one only with all contributors' agreement.
