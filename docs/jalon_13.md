# J13 — Streamlit Control Center

Local academic dashboard for the J11 service and verified J12 report bundles. No changes to the control algorithms or J09 model. Run from project root: `python -m streamlit run dashboard/app.py --server.address 127.0.0.1`. Use the existing Python 3.11 environment; trusted local J09 joblib required only for mode C. No upload/deserialization of arbitrary model files.

## Views
- Accueil: catalog, model availability and safety limitation.
- Simulation & rejeu: choose scenario and modes, compute once, store result per Streamlit session, animate stored samples or inspect a selected sample. Animation only moves the chart; sidebar slider synchronizes all panels.
- Perception & CAN: actual decoded measurements and gap (evaluation only), residual, fusion status, trace filter by message and embedded timestamp. Tick is not arrival time. No fused distance in J11 telemetry; no fabricated value.
- IA & Safety: actual model threshold, score, state, source, reasons, authorized/applied commands. AI does not command brakes.
- Benchmark: discover J12 directories, verify checksums before reading, show historical/fresh/all, introduced collisions, selected requirement evidence.
- Export: ZIP of actual results, four CSV per mode, summary and SHA-256 manifest, separate J13 replay schema. Does not modify source or reports.

## Acceptance
Run `pytest tests/test_j13_dashboard.py -v -s` then all tests. Browser checks: run low visibility A/B/C, check B/C physical equality; select terminal sample and confirm no score or command; inspect CAN; select J12_final and verify counts 11/9/9, five avoided and three introduced; download ZIP and inspect CSV/manifest. Run normal and combined scenarios. Stop with Ctrl+C. Save screenshots for J15 if desired. No real-time or safety certification claim.
