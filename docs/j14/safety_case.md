# Safety Case — ADAS TrustGuard (academic, J14)

## Claim and scope
C0: the prototype provides traceable experimental evidence for selected safety/security mechanisms in an isolated longitudinal software simulation. The claim that the vehicle is safe in real traffic is **not demonstrated**. All residual risks are open. J02 is retained unchanged as the historical requirements baseline; this dossier is its review supplement.

## Argument (GSN-inspired, not certified)
```mermaid
flowchart TD
 C0[Limited experimental evidence] --> C1[Scope and hazards defined]
 C0 --> C2[Mechanisms implemented and tested]
 C0 --> C3[Comparative evidence evaluated]
 C0 --> C4[Limitations explicit]
 C1 --> E1[J02 item HARA TARA SOTIF]
 C2 --> E2[J03-J11 selected tests]
 C3 --> E3[J12 paired benchmark and JUnit]
 C4 --> E4[J14 open risk register]
 C3 --> R[Counterevidence: introduced collisions]
```
- C1: item definition, six goals, thirteen requirements and provisional ASIL assumptions exist; real exposure/controllability unverified.
- C2: tests support freshness, guarded fusion, fallback and brake authorization in selected scenarios. Shared process; no hardware independence. Full satisfaction is not inferred.
- C3: J12 Windows journal confirms 487 tests, 141 simulations, 11/9/9 collisions, five avoided and three introduced. Fresh cohort degrades from 3 to 5. B/C collision counts identical; AI advisory, no physical improvement attributable to AI. Generated evidence snapshot must read the actual report, not these historical counts.
- C4: residual_risks.csv documents open issues. J13 browser acceptance is a manual review, not proof of real driver response.

## Evidence review
Run J14 against the original J12 report and matching JUnit. The script checks inventory, hashes, listed benchmark inputs, exact requirement links and paired totals; latest JUnit supports regression evidence. `EVIDENCE_COMPLETE_FOR_REVIEW` means only documentary prerequisites met. Hashes are integrity checks, not authenticity or independent assessment. A newly generated JUnit cannot replace the original J12 XML because its hash changes. Do not alter historic evidence to pass checks. If missing, repeat J12 with a new report name and retain the new matching XML.

## Decision
Academic prototype can be documented and demonstrated in isolation; no deployment or real vehicle connection. Negative results, uncertainty and open risks accompany any release. Human review by both students and instructor remains necessary. No ASIL reassignment, certification or claim of compliance.
