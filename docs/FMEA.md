# FMEA — Analyse des modes de défaillance et de leurs effets

**Statut : V0.2 — proposition académique à revoir en binôme. Aucun résultat fonctionnel ni certification.**

Analyse ascendante : partir du composant et remonter vers les effets au niveau du véhicule.

| id | composant | mode | effet | hazards | mecanisme | requirements |
| --- | --- | --- | --- | --- | --- | --- |
| FM-01 | Radar | Valeur figée | Distance erronée | HE-01;HE-03 | Plausibilité temporelle / comparaison | FSR-01;FSR-03 |
| FM-02 | Caméra | Biais matériel/logiciel | Obstacle mal localisé | HE-01;HE-02 | Contrôle de cohérence | FSR-01;FSR-03 |
| FM-03 | Transport | Perte / retard | Mesure obsolète | HE-04 | Timeout | FSR-02;FSR-05 |
| FM-04 | AEB | Commande injustifiée | Freinage fort sans nécessité | HE-02 | Contrôle de commande | FSR-06 |
| FM-05 | TrustGuard | Erreur de logique / blocage | Protection indisponible | HE-01;HE-04 | Tests transitions et journal ; watchdog superviseur à étudier | FSR-07;SYS-03 |
| FM-06 | Radar + caméra | Cause commune de mesure erronée | Accord apparent incorrect | HE-01;HE-02 | Limite : contrôles insuffisants possibles ; campagne dédiée | SYS-01 |

Cette AMDE est qualitative : pas de taux de défaillance matériel, de FMEDA, de RPN arbitraire ou de métriques SPFM/LFM. FM-05 et FM-06 restent des risques ouverts. Les insuffisances nominales SOTIF et les menaces sont traitées séparément.
