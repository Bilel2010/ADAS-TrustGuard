# J10 — TrustGuard Hybrid Safety & Security Supervisor

Academic simulation only. J10 adds an independent deterministic authorization path, without modifying J01–J09. It reuses the J07 scenario fixtures and J09 trained artifact. No physical vehicle interface. No safety certification.

## Design

- `Supervisor` receives decoded observations and pre-decision network facts only. A new instance is created for every trajectory. The 39-feature extractor receives the original nominal fusion, not the fallback estimate. Ground truth and exposure labels are logged only after the decision.
- Freshness uses the current-cycle policy from J06, exactly one message per channel, age FRESH, and no channel sequence event. Source checks include declared quality >= 0.5, distance range (radar 120 m, camera 100 m), and consecutive range change <= 16.6667 * 0.1 + 1.5 m. These thresholds are hypotheses, not evidence of correctness. A missing or inadmissible channel resets its history. Invalid ego speed disables command generation. Nonconsecutive supervisor ticks raise an error (logical watchdog, not real-time watchdog).
- Two admissible raw sources with residual > 5 m are never averaged or selected individually; first cycle WARNING, second CRITICAL. Conflict resets both source histories. If one source fails independent checks, three consecutive admissible samples of the remaining source are required before using its separate J05 estimator. The alternative estimator receives an internal FusionResult adapter; the original fusion status is not changed.
- No available source: CRITICAL, command 0, alert; this is an experimental abstention, not proof of a safe fallback. NORMAL indicates integrity, not absence of collision risk. Recovery from nonnominal state requires five consecutive coherent/fresh cycles with no observed network event, active AI alert or deterministic warning/braking. The state latch is not a brake latch.
- The AI score affects advisory WARNING after two consecutive alerts and the recovery indication only. It neither enables nor vetoes braking or changes source selection. A scoring failure signals AI_UNAVAILABLE while deterministic control continues; the campaign stops on an inference failure. B/C trajectories must be equal for the same inputs. AI thresholds remain frozen from J09.
- The local Brake ECU gate checks a single received request against the authorized request, then uses existing J06 validation. This is not cryptographic authentication, and the gate has an in-process trusted reference. It does not protect a real CAN system.

## Run and evidence

Run `scripts/run_j10.py` using your own `models/j09/isolation_forest.joblib` (same scikit-learn version, trusted local joblib). Optional `--model-run j09_repeat` for an alternate model. Default report folder `reports/test_results/J10` must not exist; `--run-name J10_repeat` uses another folder. All 11 J07 fixtures run in A (baseline), B (deterministic supervisor), C (B + advisory AI). 33 runs; 66 CSV files, 11 figures and summary.json. No retuning based on these results.

59 new tests: 48 passed locally using memory routing and unit checks, 11 VirtualBus tests pending Windows. 365 compatible cumulative tests passed, 43 excluded (32 existing environment/CAN + 11 new CAN). Expected Windows total 408. Preliminary quantized-memory campaign: A 8 collisions, B 4, C 4; 229 raw AI alert cycles across C. B/C physical trajectories identical. These results are not confirmed on Windows. Four residual collisions: freeze, bias, synthetic value, combined. Single-source checks cannot prove sensor correctness; common-mode faults and real-time constraints not addressed.

## Traceability (partial academic evidence)

- FSR-01/TC-01: discrepancy at second consecutive cycle; abstention from first.
- FSR-02/TC-02, CSR-01/TC-09: current-cycle policy and sequence events.
- FSR-03/TC-03: no blind fusion on disagreement.
- FSR-04/TC-04, FSR-05/TC-05: qualified fallback and explicit total loss.
- FSR-06/TC-06: deterministic bounded command, local gate, AI independence.
- FSR-07/TC-07: five coherent risk-free cycles before nominal recovery.
- SFR-01/TC-10: declared quality check.
- SYS-03/TC-13: per-cycle time, state, reason, source, command and advisory logging.

J11 will consolidate interfaces; J12 will perform independent broader validation including false braking, detection and reaction delays. No requirement is claimed fully satisfied at vehicle level.
