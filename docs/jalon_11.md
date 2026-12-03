# J11 — System Integration

## Goal
Consolidate the validated J10 loop behind a reusable application service. No control algorithm, CAN identifier, anomaly fixture, model or threshold is changed. The system is software-only; no physical CAN interface is supported by the CLI.

## API contract
- `SimulationRequest(scenario, modes=('A','B','C'))` validates a local J07 catalog entry and distinct modes.
- `SimulationService(model_run='j09').catalog()` returns scenario names.
- `service.run(request)` returns a mapping of mode to `RunResult` with trajectory, decisions, CAN trace, unified telemetry and metrics. The model is loaded lazily only in mode C, from a trusted local J09 artifact with the same scikit-learn version. Never load external joblib files.
- `campaign(service, scenarios, modes, output)` exports the selected runs as CSV and a versioned JSON summary with source/config/model SHA-256 fingerprints and package versions. A temporary directory is verified before publication; existing output is not overwritten. `verify_bundle(path)` checks inventory and hashes, not authenticity.

The telemetry join is performed after control. `true_gap_m`, target position and exposure are evaluation/display data only. The terminal physical sample has no decision, tick or sensor score, and may occur between nominal 100 ms cycles. Missing observations remain empty in CSV. No real-time guarantee is claimed.

## Integration checks
Verify row alignment, consecutive ticks, valid interval and command bounds, valid frames, no AI inference failure in mode C, and identical trajectories and authorized commands when comparing B and C. A collision in a deliberately difficult scenario does not itself mean the software integration failed. Preserve J10 limitations: no blind source selection, no guarantee of safe fallback, no cryptographic authentication, no AI brake authority. A/B/C use independent simulation objects and the same scenario conditions.

## Run (PowerShell, repository root)
```powershell
conda run --no-capture-output -n adas-trustguard-py311 python -u scripts/run_j11.py --list
conda run --no-capture-output -n adas-trustguard-py311 python -u -m pytest tests/test_j11_system.py -v -s
conda run --no-capture-output -n adas-trustguard-py311 python -u scripts/run_j11.py
conda run --no-capture-output -n adas-trustguard-py311 python -u scripts/run_j11.py --verify
```
Default campaign: eleven J07 scenarios × three modes = 33 runs. Each exports trajectory, decisions, CAN trace, telemetry; plus summary and checksums = 134 files. Use `--scenario 09_low_visibility --mode B --mode C --run-name J11_fog` for two runs. Use `--model-run j09_repeat` if your trusted artifact was saved under that name. Use a fresh `--run-name` for repeat campaigns.

## Requirements and limitations
SYS-03 logging and SYS-01 comparison are supported; FSR/CSR/SFR mechanisms remain the J10 implementations. J11 is integration evidence, not final system safety validation. J12 will diversify test cases and measure requirements. Streamlit J13 can consume the same service and unified telemetry; the graphical application is not built here.
