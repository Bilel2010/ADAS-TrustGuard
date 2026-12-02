# HARA — Hazard Analysis and Risk Assessment

**Statut : V0.2 — proposition académique à revoir en binôme. Aucun résultat fonctionnel ni certification.**

Un événement dangereux associe un comportement défaillant à une situation opérationnelle. S évalue les blessures possibles (S0–S3), E l'exposition à la situation (E0–E4, pas la probabilité de panne), C la capacité des personnes à éviter le dommage (C0–C3). ASIL A à D indique les exigences d'intégrité croissantes ; QM relève de la qualité. Les évaluations sont effectuées sans créditer les mécanismes TrustGuard projetés.

| id | situation | dysfonctionnement | danger | severity | exposure | controllability | asil_provisoire | goal | justification |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| HE-01 | Approche à 50–60 km/h d’un véhicule lent/arrêté | Freinage nécessaire absent | Collision frontale | S3 | E4 | C3 | D | SG-01 | Blessures potentiellement mortelles ; situation supposée fréquente ; marge de réaction faible. |
| HE-02 | Conduite à 40–60 km/h avec suiveur proche (conceptuel) | Freinage fort sans nécessité | Collision arrière | S3 | E3 | C3 | C | SG-02 | Conséquence grave possible ; exposition moyenne supposée ; suiveur peu capable d’éviter. |
| HE-03 | Rapprochement d’un véhicule en mouvement | Freinage tardif ou insuffisant | Collision frontale | S3 | E3 | C3 | C | SG-01 | Impact grave possible ; fréquence moyenne supposée ; temps disponible limité. |
| HE-04 | Conduite avec perte des mesures | Indisponibilité non signalée de l’AEB | Absence de réaction du conducteur, collision | S3 | E3 | C2 | B | SG-03 | Blessures graves à mortelles possibles ; exposition moyenne supposée ; conducteur peut parfois réagir. |

Les valeurs E et C sont des hypothèses qualitatives, faute de données de conduite et d'étude humaine ; S est aussi à confirmer selon les conditions d'impact. Les ASIL sont des exemples conditionnels obtenus à partir de ces hypothèses, pas des classifications industrielles. Si HE-01 passe de E4 à E3, S3/C3 donnent C au lieu de D. HE-02 est un risque conceptuel hors simulation arrière V1 ; il reste ouvert.

Source de lecture de la matrice : i-Q, HARA ranking cards, édition 2018, p.2 (voir references.md). La version licenciée ISO 26262 doit être consultée pour une évaluation formelle.
