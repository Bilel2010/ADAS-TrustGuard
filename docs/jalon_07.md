# J07 — Fault, Cyber & SOTIF Injection

## Objective and scope
Characterize the nominal J06 AEB when synthetic sensor observations are perturbed, before designing TrustGuard. This is an isolated academic lab: the production runner exclusively uses the existing `VirtualNetwork` (python-can VirtualBus), fictional DBC and local in-process endpoints. No external bus, physical ECU, raw frame construction, credentials, or vehicle-specific identifiers. The security scenarios are synthetic input fixtures, not demonstrations of real exploitation or proof of attacker attribution.

## Design
J03 plant → J04 sensors → J07 bounded observation fixture → J06 codec and virtual network → unchanged J06 AEBECU and BrakeECU → J03 plant. SOTIF visibility changes act before the J04 sensor. The AEB receives no anomaly labels, true gap, hidden visibility or target speed. Ego odometry remains ideal as in J05/J06.

Each JSON refers to an existing J05 scenario and declares half-open intervals `[start_tick, end_tick)`, where one tick is 100 ms. Each scenario is run twice from independent initial conditions with the same seed: reference (events disabled) and perturbed. The perturbations apply to synthetic sensor records only. The actuator and controller are unchanged. Delayed samples keep their original timestamp; pending samples may remain undelivered when the run ends at collision. Multiple events can coexist on different sources; overlapping events on a single source are rejected. The excess-samples fixture is bounded to three extra observations per cycle, not a model of bus saturation or arbitration.

| Scenario | Family | Expected observable effect |
|---|---|---|
| 01_nominal | control | coherent observations |
| 02_freeze | Safety | held measurement despite changing scene |
| 03_bias | Safety | distance discrepancy |
| 04_dropout | Safety | missing observations |
| 05_delay | Safety | old observations, current-cycle data missing |
| 06_synthetic_value | Security simulated | discrepancy from a synthetic value change |
| 07_duplicate | Security simulated | old/repeated observation records |
| 08_excess_samples | Security simulated | multiple observations per cycle |
| 09_low_visibility | SOTIF | insufficient declared camera quality |
| 10_combined | Safety + SOTIF | simultaneous loss of radar and low camera quality |
| 11_no_closing_control | control | no approach, no disturbance |

## Output contract
`reports/test_results/J07/`: each pair has separate reference/perturbed CSVs: `_observations.csv` (available observations, freshness status, message counts, residual, AEB outputs), `_labels.csv` (tick, exposure flag, family, kind, fixture effects), `_truth.csv` (plant truth for evaluation), `_can_trace.csv` (virtual network trace). Join within one run by tick (truth time may include terminal fractional sample; traces may include multiple messages per tick). Each pair has a JSON report and PNG; summary.json collects all results. No terminal sample in observations/labels, because no decision occurred. Reference has zero injected labels. A delayed delivery after an event window is labeled as exposure. An exposure label is NOT proof of an observable anomaly or unsafe action; effects may persist after exposure due to controller history or changed trajectory. Missing values are blank in CSV, not zero. TTC infinite has its own indicator.

For J08 use independent trajectories, varied base conditions and seeds; do not split rows of one trajectory across train/validation/test. Do not use labels, truth, configured visibility, scenario identity, absolute tick, fixture metadata, or injection interval as inference features. Prefer physical observable measurements and causal temporal features, and exclude action outputs when the intended detector runs upstream of AEB. Handle post-event recovery windows explicitly; do not automatically treat all non-exposure rows as nominal. No dataset split or model training yet. The current campaign deliberately stresses a single stationary-target trajectory in most cases and is not representative of real traffic.

## Validation and traceability
J07 supports FSR-01/02/03/04/05, CSR-01, SFR-01, SYS-01/02 by producing test conditions; J10/J12 remain responsible for complete requirement validation. Execute `python -m pytest tests/test_j07_faults.py -v -s` and `python scripts/run_j07.py`, then full regression. 53 tests (42 software and 11 actual VirtualBus scenarios), expected cumulative 264. Before delivery: 42 software tests plus 191 earlier available tests passed; actual J07 VirtualBus tests not run locally because dependencies absent. J06 actual CAN previously validated on target. All 11 pairs executed with quantized memory test double; those results are preliminary. A collision is an experimental outcome, not necessarily a test failure. Campaign PASS indicates successful execution and nominal transport integrity, not validated safety.

## Limits
No certification, sensor images, hardware timing, physical bus load, authentication, actual vehicle communication or attack attribution. The controlled baseline does not yet have a safe fallback, so perception loss may result in missed braking. The experiment does not establish a safe strategy for real vehicles.
