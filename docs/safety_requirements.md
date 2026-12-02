# Objectifs et exigences de sécurité

**Statut : V0.2 — proposition académique à revoir en binôme. Aucun résultat fonctionnel ni certification.**

## Objectifs (SG : safety goal ; CG : cybersecurity goal ; SOT : objectif SOTIF)

| id | objectif | asil_provisoire | sources |
| --- | --- | --- | --- |
| SG-01 | Limiter le risque de freinage nécessaire absent, tardif ou insuffisant | D | HE-01;HE-03 |
| SG-02 | Éviter le freinage automatique fort non justifié | C | HE-02 |
| SG-03 | Signaler la perte de capacité et appliquer un repli contextuel | B | HE-04 |
| CG-01 | Surveiller l’intégrité apparente et la fraîcheur des données reçues | N/A | TH-01;TH-02;TH-03 |
| CG-02 | Limiter les commandes non autorisées dans la chaîne protégée | N/A | TH-04 |
| SOT-01 | Limiter l’utilisation de mesures insuffisamment fiables | N/A | SO-01;SO-02;SO-03 |

Le niveau provisoire du SG est le maximum des événements HARA associés. CG et SOT ne reçoivent pas un ASIL par simple analogie.

## Exigences

| id | goals | module | exigence | critere | test | jalon |
| --- | --- | --- | --- | --- | --- | --- |
| FSR-01 | SG-01;CG-01 | TrustGuard | Détecter incohérence radar/caméra persistante | Écart > 5 m sur 2 cycles valides ; alerte au plus tard au 2e cycle | TC-01 | J10 |
| FSR-02 | SG-01;SG-03;CG-01 | CAN monitor | Détecter mesure périmée ou absente | Âge > 0,3 s ; signaler au cycle suivant (0,1 s nominal) | TC-02 | J06/J10 |
| FSR-03 | SG-01;SG-02 | TrustGuard | Ne pas fusionner aveuglément les sources incohérentes | Aucune moyenne pondérée des mesures déclarées incompatibles | TC-03 | J10 |
| FSR-04 | SG-01;SG-03 | TrustGuard | Gérer une source indisponible | DEGRADED ou CRITICAL ; utiliser une source restante seulement si contrôles indépendants satisfaits | TC-04 | J10 |
| FSR-05 | SG-03 | TrustGuard | Signaler la perte des deux sources | CRITICAL et alerte au cycle suivant ; ne pas inventer de distance ; pas de freinage fort sur données absentes seules | TC-05 | J10 |
| FSR-06 | SG-02;CG-02 | Brake ECU | Encadrer la commande autorisée | 0–100 % ; aucun freinage fort demandé par le seul score IA ; rejeter entrée non autorisée dans le chemin logiciel | TC-06 | J10/J11 |
| FSR-07 | SG-02;SG-03 | TrustGuard | Récupérer de manière contrôlée | Au moins 5 cycles cohérents et frais avant retour nominal, et aucun danger actif | TC-07 | J10 |
| FSR-08 | SG-01;SG-02 | AEB nominal | Évaluer le risque de collision | TTC correct à vitesse de rapprochement positive ; infini sinon ; cas distance nulle traité comme contact | TC-08 | J05 |
| CSR-01 | CG-01 | CAN monitor | Détecter anomalies de séquence observables | Signaler compteur répété hors règle de rollover ou message périmé ; ne pas conclure à une attaque certaine | TC-09 | J06/J10 |
| SFR-01 | SOT-01 | Sensors / TrustGuard | Surveiller qualité de perception observable | Qualité déclarée insuffisante entraîne état non nominal ; aucune utilisation de météo cachée | TC-10 | J04/J10 |
| SYS-01 | SG-01;SG-02;SG-03 | Evaluation | Évaluer le véhicule en boucle fermée | Comparer collisions, distance min, freinage injustifié et délais pour A/B/C avec mêmes conditions | TC-11 | J12 |
| SYS-02 | SG-01;SG-02;CG-01;SOT-01 | AI / Evaluation | Évaluer contribution de l’IA sans fuite | Trajets disjoints train/val/test ; aucune vérité terrain en entrée ; mesurer F1, FPR et latence | TC-12 | J08/J09 |
| SYS-03 | SG-03;CG-02 | TrustGuard | Tracer les décisions | Chaque cycle de décision enregistre temps simulé, état, motif et commande autorisée | TC-13 | J10 |

Seuils 5 m, 0,3 s et 5 cycles : hypothèses expérimentales configurables, non déduites d’une FTTI validée. Au J03/J05 puis J10, vérifier les marges de freinage, les délais cumulés et la sensibilité aux seuils. FTTI (intervalle tolérable avant danger) dépend du scénario ; ne pas confondre avec TTC. Une situation inévitable doit être signalée et analysée, pas déclarée sûre. Le niveau ASIL des exigences détaillées n’est pas alloué formellement ici.
