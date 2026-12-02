# J02 — Safety & Security Engineering

**Statut : V0.2 — proposition académique à revoir en binôme. Aucun résultat fonctionnel ni certification.**

| Tâche | Document |
|---|---|
| 2.1 Item Definition | item_definition.md |
| 2.2 Domaine opérationnel | item_definition.md |
| 2.3 Architecture E/E | item_definition.md |
| 2.4 Dangers | HARA.md |
| 2.5 HARA | HARA.md |
| 2.6 ASIL | HARA.md |
| 2.7 Objectifs | safety_requirements.md |
| 2.8 TARA | TARA.md |
| 2.9 SOTIF | SOTIF.md |
| 2.10 Exigences / FSC | safety_requirements.md, functional_safety_concept.md |
| 2.11 FMEA / FTA | FMEA.md, FTA.md |
| 2.12 Traçabilité | traceability.md, j02/*.csv |

## Validation
Revoir les hypothèses S/E/C en binôme, les limites, les risques résiduels et la cohérence des objectifs. Exécuter `python -m pytest -v -s tests/test_j02_engineering.py`, puis la suite complète. J02 est prêt à être revu, pas certifié. Les tests de structure ne prouvent pas la maîtrise des risques. La conception devra évoluer avec les résultats J03–J12. Le Safety Case est réservé à J14.
