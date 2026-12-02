# J05 — AEB Baseline Controller

Academic simulation only. Builds on J03 and J04 without modifying their interfaces.

## Architecture

```mermaid
flowchart TD
 P[VehicleSimulator J03] --> S[Radar and camera J04]
 S --> F[Guarded fusion]
 F --> A[AEB controller J05]
 O[Ideal ego odometry] --> A
 A --> B[Brake command 0 or 100 percent]
 B --> P
 P --> E[Evaluation only: ground truth]
```

At each 0.1 s cycle the plant produces observations via J04. The AEB receives only `FusionResult` and ideal ego speed (a new simulated odometry assumption), not true gap, true target speed, scenario identity or visibility. The loop applies the command to the next interval; CSV `applied_brake_pct` is the command for that interval; inherited J03 `brake_pct` describes the preceding interval. Terminal rows carry no new decision. No post-impact model. Target acceleration follows the scenario; ego throttle is zero.

## Algorithm

- Estimate closing speed as the negative least-squares slope of up to five consecutive fused distances, clipped to the physical relative-speed range ±16.667 m/s. Require at least two samples; clear history on missing fusion or nonconsecutive timestamps. A 0.5 m/s deadband limits small noisy estimates.
- TTC = gap / closing speed if positive; infinity otherwise; zero distance returns zero (FSR-08 / TC-08). A zero measured gap is a risk indicator, not proof of a real contact.
- Ego stopping distance = v*0.3 + v²/(2*6), shown for interpretation. Relative braking envelope = max(c,0)*0.3 + max(c,0)²/(2*6) + 3 m; assumes target speed constant. 0.3 s is a planning margin, not an imposed actuator delay. All thresholds are experimental.
- BRAKING (100%) when ego moves and estimated closure is positive and TTC <= 1.5 s OR distance <= relative envelope; also on zero measured gap while moving. WARNING (0%) when TTC <= 3 s or distance <= 1.5 times envelope with positive closure. NORMAL otherwise. INITIALIZING while insufficient history. UNAVAILABLE with no brake proposal if J04 abstains. No fallback or brake hold/hysteresis; this is an intentionally limited baseline, not a safety recommendation.
- Missing TTC in JSON/CSV is distinguished from infinity using `ttc_infinite` in CSV.

## Verification and limits

Run `python -u scripts/run_j05.py` and `python -m pytest -v -s`. Each of eight scenarios has identical initial conditions, target command schedule, seed and sensor parameters in OFF/ON runs. After braking the physical paths differ. OFF computes shadow decisions but applies zero brake. Compare contact, minimum sampled gap, impact speed, brake duration/cycles, first braking time and unavailability. Reports in `reports/test_results/J05/` (two CSV, one JSON and one PNG per scenario, plus summary JSON). Minimum gap is sampled, not a continuous minimum except first contact. No claim of statistical generalization from a single seed.

FSR-08 / TC-08: direct TTC unit tests cover positive, zero and negative closure and zero gap. J05 implements a baseline only; other FSRs, independent diagnostics, supervision, fallback, latency and SYS-01 A/B/C validation remain future work. Initial perception delay, sensor noise, common-mode bias, target braking, no friction or actual actuator lag, no driver override, no rear traffic and no post-impact physics limit validity. A collision in an unavoidable or unavailable case is an expected scenario outcome, not proof of safety. No real car use.
