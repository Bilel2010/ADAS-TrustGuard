# Matrice de traçabilité et plan de vérification

**Statut : V0.2 — proposition académique à revoir en binôme. Aucun résultat fonctionnel ni certification.**

| requirement | goals | test | jalon | status |
| --- | --- | --- | --- | --- |
| FSR-01 | SG-01;CG-01 | TC-01 | J10 | PLANNED |
| FSR-02 | SG-01;SG-03;CG-01 | TC-02 | J06/J10 | PLANNED |
| FSR-03 | SG-01;SG-02 | TC-03 | J10 | PLANNED |
| FSR-04 | SG-01;SG-03 | TC-04 | J10 | PLANNED |
| FSR-05 | SG-03 | TC-05 | J10 | PLANNED |
| FSR-06 | SG-02;CG-02 | TC-06 | J10/J11 | PLANNED |
| FSR-07 | SG-02;SG-03 | TC-07 | J10 | PLANNED |
| FSR-08 | SG-01;SG-02 | TC-08 | J05 | PLANNED |
| CSR-01 | CG-01 | TC-09 | J06/J10 | PLANNED |
| SFR-01 | SOT-01 | TC-10 | J04/J10 | PLANNED |
| SYS-01 | SG-01;SG-02;SG-03 | TC-11 | J12 | PLANNED |
| SYS-02 | SG-01;SG-02;CG-01;SOT-01 | TC-12 | J08/J09 | PLANNED |
| SYS-03 | SG-03;CG-02 | TC-13 | J10 | PLANNED |

## Scénarios et critères

| id | entree | attendu | jalon |
| --- | --- | --- | --- |
| TC-01 | Écart 2 puis 8 m pendant 2 cycles | Alerte avant fin du deuxième cycle | J10 |
| TC-02 | Âge 0,4 s | Donnée invalide au cycle suivant | J06/J10 |
| TC-03 | Radar 80 m et caméra 10 m | Pas de moyenne des données incompatibles | J10 |
| TC-04 | Radar indisponible, caméra valide puis invalide | Repli conditionnel ; aucun choix aveugle | J10 |
| TC-05 | Perte simultanée des deux mesures | CRITICAL, alerte, pas de distance inventée ni freinage fort sur perte seule | J10 |
| TC-06 | Score IA élevé seul, commande hors limites ou hors interface | Commande conforme aux limites et règles ; refus du chemin non autorisé | J10/J11 |
| TC-07 | Retour de mesures valides sur 4 puis 5 cycles | Pas de retour prématuré ; retour possible si danger absent | J10 |
| TC-08 | 30 m ; ego 60 km/h ; cible 30 km/h ; puis vitesse égale et contact | TTC 3,6 s ; infini sans rapprochement ; contact traité | J05 |
| TC-09 | Message répété ou périmé dans banc virtuel | Anomalie observable signalée sans attribution certaine | J06/J10 |
| TC-10 | Qualité observable dégradée | État non nominal ; météo cachée exclue | J04/J10 |
| TC-11 | Trajets identiques et graines identiques A/B/C | Tableau comparatif complet, cas inévitables distingués | J12 |
| TC-12 | Trajets distincts et schéma de features | Aucun recouvrement ni feature oracle ; rapport F1/FPR/latence | J08/J09 |
| TC-13 | Séquence de transitions | Journal complet et horodaté pour chaque décision | J10 |

Tous les tests fonctionnels sont planifiés. Les tests de J02 vérifient la cohérence des documents, pas les performances de l’AEB ou de l’IA. Les seuils et cas limites devront être affinés lors de la modélisation et de la validation. Les CSV (UTF-8 avec BOM) dans docs/j02 sont les données structurées de référence ; mettre à jour les tableaux Markdown en même temps.
