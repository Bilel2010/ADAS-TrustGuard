# J12 — Risk review and open findings

This is a supplement to J02, not a replacement of its HARA/TARA/FMEA/FTA. ASIL values remain provisional; severity, exposure and controllability have not been assessed in a real operational domain.

| J02 reference | Review at J12 | Next action |
|---|---|---|
| HE-01, HE-03 / SG-01 | A conservative rejection of perception can cause missed or late braking. Inspect all introduced collisions, including reference trajectories. | Review logs of source eligibility, first brake, jumps, warm-up and gap; derive a requirement for degraded-mode availability; do not tune on J12 evaluation cases. |
| HE-02 / SG-02 | Non-closing control proxy covers only a subset of unnecessary braking; rear vehicles are absent. | Add a rear-vehicle model and broader false-braking definition in future work. |
| HE-04 / SG-03 | Non-normal states signal unavailability; driver response and human-machine interface are not validated. | Explicit warnings in J13, no claims about driver response. |
| FM-01 / FM-02 / FM-06 | Plausibility and agreement do not guarantee truth; common-cause error remains possible. | Add independent evidence and common-cause tests in future work. |
| FM-03 | Timeout and sequence checks work in a discrete virtual network. | Assess real timing and availability separately, outside scope. |
| FM-05 | Supervision can reject useful measurements; recovery and thresholds require further analysis. | Track any introduced collisions and revalidate on a fresh independent campaign after revisions. |
| CG-01 / CG-02 (TARA) | Message monitoring is not sender authentication; local brake authorization is not cryptographic protection. | Keep cyber claims limited to synthetic fixtures. |
| SOT-01 | Synthetic visibility is not a calibrated real camera model. | No real-weather generalization claim. |
| SYS-02 | IA advisory changes alerts, not braking; false-alert burden must be measured. | Report independently of physical collision metrics. |

No new ASIL assignment or risk closure based on simulation alone. The actual J12 report provides evidence and counterexamples; open findings remain open in J14 Safety Case. If changes are made, freeze this evaluation, use separate development scenarios, then generate a new independent benchmark.
