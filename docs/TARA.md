# TARA — Threat Analysis and Risk Assessment

**Statut : V0.2 — proposition académique à revoir en binôme. Aucun résultat fonctionnel ni certification.**

Actif : donnée ou fonction à protéger. Menace : événement intentionnel pouvant compromettre un actif. Impact : conséquence de la compromission. Faisabilité : estimation des ressources, accès et connaissances nécessaires. Ici, hypothèses limitées à un banc virtuel ; aucun accès à une voiture réelle. Méthode de priorité pédagogique : impact élevé et faisabilité moyenne ou élevée = prioritaire ; impact élevé et faisabilité faible = à traiter. Ce n'est pas la matrice officielle ISO/SAE 21434.

| id | actif | propriete | menace | impact_safety | impact | faisabilite | priorite | goal |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TH-01 | Distance reçue | Intégrité | Donnée incohérente ou modifiée | HE-01;HE-02 | Élevé | Moyenne | Prioritaire | CG-01 |
| TH-02 | Messages de perception | Fraîcheur | Donnée ancienne réutilisée | HE-01;HE-03 | Élevé | Moyenne | Prioritaire | CG-01 |
| TH-03 | Disponibilité du transport | Disponibilité | Absence ou fréquence anormale de messages | HE-04 | Élevé | Moyenne | Prioritaire | CG-01 |
| TH-04 | Commande autorisée | Intégrité | Commande hors chemin autorisé | HE-01;HE-02 | Élevé | Faible | À traiter | CG-02 |

Les contre-mesures sont la surveillance de cohérence/fraîcheur et la limitation de l'interface de commande. Un compteur ou un IDS ne prouve pas l'authenticité d'un message. Un CAN partagé classique ne fournit pas à lui seul l'identité de l'émetteur. Le test TH-04 évalue le chemin logiciel de commande, pas une authentification cryptographique. Une panne et une action intentionnelle peuvent être indistinguables à partir des signaux : étiquettes réservées à l'évaluateur. Risque résiduel : anomalies plausibles ou communes aux deux capteurs. Une protection cryptographique et une TARA complète restent hors périmètre V1.
