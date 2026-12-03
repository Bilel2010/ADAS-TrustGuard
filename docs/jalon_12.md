# J12 — Safety Validation & Benchmark

## Purpose
Evaluate rather than tune the validated AEB and TrustGuard. The benchmark uses the isolated virtual transport only. J11 service executes the eleven regression cases; fresh in-memory scenario objects reuse the J10 closed loop and J11 contract checks. No existing controller, supervisor or detector is changed.

## Protocol
- 11 fixed J07 scenarios (regression cohort, not independent evidence of generalization).
- 18 new groups (two per anomaly kind), each with matched reference and perturbed trajectories, selected from a newly seeded J08-style generation plan. 36 fresh cases, three driving situations, 47 cases / 141 runs for A/B/C.
- Independent seeds and base signatures checked against default J08 group metadata. Same conditions and sensor seeds for A/B/C. The model is frozen; the J09 model card must match the default J08 checksum manifest. Verify J08 before running. These are new realizations of known synthetic anomaly kinds, not unseen anomaly kinds or real roads.
- B/C trajectory and authorized-command independence are enforced. A is nominal AEB, B deterministic supervisor, C B plus advisory IA.

## Metrics
- Collision, minimum gap, impact ego speed (if contact), first brake time, brake cycles, unavailable cycles and last logged state/source/reasons. The stationary-obstacle short-gap flag is only a sufficient initial-model infeasibility indicator; other collisions are not automatically preventable or inevitable.
- Pair comparison: avoided = A collision and B no collision; introduced = A no collision and B collision. Report regression and fresh cohorts separately. Never hide a worsened case.
- A diagnostic alert is non-normal fusion or network event. B/C alerts are non-normal supervisor states. This is a system-level proxy, not the J09 classifier metric. Exposure indicates configured event activity, not verified observability. Reference and pre-event samples are negatives; post-event excluded. Recall, precision, F1, FPR use actual observed cycles. Episode latency measured from first observed exposed cycle to first active alarm; a pre-existing alert may give zero delay, not evidence of instantaneous detection. Episodes truncated by contact and events not reached are recorded. No wall-clock deadline claims.
- Unjustified braking proxy: only predefined non-closing controls; count applied braking on positive-gap cycles where true target speed >= ego speed. Does not cover rear impacts, changing future risk or every false-braking condition.
- `requirements.csv` links all 13 J02 requirements to selected pytest names and JUnit results. Evidence incomplete if no XML or selected tests missing/failed/skipped. Passing evidence is not full requirement satisfaction or certification. J08/J09 metrics remain their own evidence. The XML must correspond to this checkout.

## Files and commands
Run J08 verifier and ensure the J09 local model and J11 merged source exist. From the root, run pytest with `--junitxml=reports/test_results/J12_pytest.xml` then `python scripts/run_j12.py --junit reports/test_results/J12_pytest.xml`, and `python scripts/run_j12.py --verify`. Use the same `--run-name` for both commands if repeated; no overwrites. `--model-run` selects a model trained on the default J08 dataset. No third-party Joblib artifacts.

Outputs: summary.json, runs.csv (including failure diagnostics), episodes.csv, paired.csv, plan.json, requirements.csv, checksums.json. The final folder appears only after all checks pass; verification checks inventory and SHA-256 integrity, not authenticity. The benchmark does not modify the original risk assessments; see j12_risk_review.md.

## Acceptance
Technical completion = new and regression tests pass in target environment, all 141 runs complete, verified report, explicit negative findings. This is distinct from safety acceptance: if B introduces collisions relative to A, retain those findings as open risks. No real vehicle, physical CAN, time-real guarantees, or standard compliance claim.
