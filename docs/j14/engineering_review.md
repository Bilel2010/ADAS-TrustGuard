# J14 — Engineering review of J02 baseline

## Item Definition and architecture
Scope: straight flat single-lane road, 0–60 km/h, 0.1 s logical step, 6 m/s² nominal maximal braking, numerical sensors, virtual bus, no physical ECU, no driver response, no rear vehicle, no real-time guarantee. J03 dynamics feeds J04 sensors; J06 CAN transports observations; J05 AEB proposes commands; J10 deterministic supervisor authorizes braking; J09 Isolation Forest is advisory. J11 orchestrates; J12 evaluates; J13 replays and visualizes. J08 features are causal and exclude hidden truth and labels.

## HARA review (original S/E/C retained, provisional)
| Hazard | J02 S/E/C / ASIL | Evidence and remaining concern |
|---|---|---|
| HE-01 Missing necessary braking | S3/E4/C3 / D | Fallback avoids some collisions; RR-01, RR-03 remain. |
| HE-02 Unjustified strong braking | S3/E3/C3 / C | Local gate and proxy tested; rear impact not modelled (RR-02). |
| HE-03 Late/insufficient braking | S3/E3/C3 / C | J12 introduced collisions, delayed initial braking observed in preliminary runs; exact cause unproven. |
| HE-04 Unannounced unavailability | S3/E3/C2 / B | States/logs available; driver notification effectiveness untested. |

## TARA / SOTIF review
TH-01 apparent integrity, TH-02 freshness, TH-03 availability, TH-04 command integrity: synthetic fixtures and local checks provide limited evidence, no sender authentication. SO-01 fog and SO-02 low contrast represented by synthetic quality degradation (not a calibrated optical model); SO-03 unseen conditions remain open. Do not infer adversarial intent from a score or sequence error.

## FMEA / FTA supplement
FM-01 freeze and FM-02 bias: residual/variation checks cannot always identify trustworthy source. FM-03 loss/delay: timeout and conditional fallback tested. FM-04 wrong brake: local gate cannot prove physical actuation. FM-05 supervisor rejection: J12 counterexamples show potential harm. FM-06 common cause: apparent agreement insufficient. Add a qualitative OR branch to the J02 insufficient-braking tree: supervisor rejects useful observations / history warm-up delays command / no admissible source. These are hypotheses to investigate, not established root causes. Preserve the original FTA and do not assign probabilities.

## Functional Safety Concept review
NORMAL: qualified fusion; WARNING: anomaly suspected; DEGRADED: conditional single-source operation; CRITICAL: no usable perception or persistent inconsistency, signal and abstain when no admissible estimate. IA only changes monitoring. FSR-01–08, CSR-01, SFR-01, SYS-01–03 retain baseline wording. A passing test is selected evidence, not full satisfaction. See generated traceability.csv. RR-01 to RR-08 remain open.
