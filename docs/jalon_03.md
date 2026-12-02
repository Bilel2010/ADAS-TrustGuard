# J03 — Vehicle Dynamics Simulator

Statut : implémentation académique V1, validation Windows à effectuer. Ce module ne commande aucun véhicule réel.

## Objectif et interfaces
Simuler deux véhicules en mouvement longitudinal sur route droite, plane et une voie. EgoVehicle.position_m représente le pare-chocs avant ; TargetVehicle.position_m représente le pare-chocs arrière. Leur différence est la distance libre : aucune longueur supplémentaire ne doit être soustraite. Les vitesses internes sont en m/s. Le pas nominal est 0,1 s. La vitesse reste entre 0 et 60 km/h ; l'accélération positive maximale 2 m/s² (nouvelle hypothèse J03), le freinage maximal 6 m/s² (J02). Pas de marche arrière. Le freinage et l'accélération ego simultanés sont rejetés. La cible peut accélérer ou freiner indépendamment.

```mermaid
flowchart LR
  C[Commande scriptée J03 / AEB J05] --> P[VehicleSimulator.step]
  T[Commande cible] --> P
  P --> S[Sample: état physique]
  S --> P
  S --> M[Capteurs virtuels J04]
  S --> E[Évaluateur et CSV / PNG]
```

Seuls les capteurs simulés et l'évaluateur ont besoin de la vérité terrain. L'AEB futur ne doit recevoir que les mesures observables ; l'IA ne doit pas recevoir true_gap_m ou les labels d'injection. L'API step ne dépend d'aucun modèle IA ni d'aucun bus CAN. La boucle fermée sera réalisée lorsque le contrôleur sera connecté (J05/J11).

## Équations et limites
Sur un intervalle à accélération constante : v'=v+a*dt et x'=x+v*dt+a*dt²/2. Lorsqu'une vitesse limite est atteinte au milieu du pas, le déplacement est calculé en deux morceaux (accélération puis vitesse constante). La commande de freinage b en pourcentage donne a=-6*b/100. Le modèle ne comporte ni délai actionneur ni dynamique pneumatique, pente, adhérence variable, masse, conducteur ou mouvement latéral. Aucun résultat ne doit être extrapolé à une distance d'arrêt réelle.

Le premier contact est recherché à l'intérieur du pas en divisant celui-ci aux changements d'accélération effective et aux extrema de distance relative ; une recherche dichotomique localise le premier zéro. Tolérance numérique de distance 1e-10 m (illustrative). La simulation s'arrête au premier contact, même si celui-ci précède la fin du pas ; aucune dynamique après choc. La distance minimale enregistrée est celle des échantillons, pas nécessairement le minimum continu hors contact.

## Tâches
| ID | Réalisation | Vérification |
|---|---|---|
| 3.1 | Équations et hypothèses | Tests cinématiques analytiques |
| 3.2 | EgoVehicle | Initialisation et déplacement |
| 3.3 | TargetVehicle | Mouvement et freinage indépendant |
| 3.4 | Distance libre et rapprochement | Vitesse constante, non-rapprochement |
| 3.5 | Accélération et freinage | Freinage partiel, arrêt, saturation |
| 3.6 | Premier contact | Contact dans le pas et tangentiel |
| 3.7 | Pas de 0,1 s | Grille temporelle et commande par intervalle |
| 3.8 | CSV, JSON, PNG | Exécution du script run_j03.py |
| 3.9 | Comparaison théorique | Distance d'arrêt et temps de contact |

## Scénarios
- 01 : ego 60, cible 30 km/h, 60 m, 4 s ; gap final 26,6667 m.
- 02 : ego part de 0, accélère à 2 m/s² ; plafonnement à 60 km/h.
- 03 : ego 60 km/h, cible arrêtée à 40 m, freinage 100 % immédiat ; arrêt après 2,7778 s et déplacement 23,1481 m, gap final 16,8519 m.
- 04 : ego 60 km/h, cible arrêtée à 55 m, freinage après 2 s ; collision attendue. Distance requise 2*v+v²/12 = 56,4815 m.
- 05 : ego 60 km/h, cible arrêtée à 20 m, aucun freinage ; contact à 1,2 s.
- 06 : la cible freine à 4 m/s², ego freine sur commande scriptée après 1 s.
- 07 : cible plus rapide, gap croissant.

Les collisions attendues dans 04 et 05 vérifient la physique et ne sont pas des échecs de test. Les commandes sont définies dans les JSON, pas calculées par l'AEB. Le sample à t=0 ne représente aucune commande passée ; les commandes des lignes suivantes s'appliquent à l'intervalle qui vient de se terminer. Les temps de contact ne sont pas arrondis à la grille.

## Exécution depuis la racine du projet
```powershell
conda run --no-capture-output -n adas-trustguard-py311 python -u scripts/run_j03.py
conda run --no-capture-output -n adas-trustguard-py311 python -u -m pytest tests/test_j03_dynamics.py -v -s
conda run --no-capture-output -n adas-trustguard-py311 python -u -m pytest -v -s
```

Les 13 tests fonctionnels planifiés au J02 demeurent planifiés. J03 fournit une fondation pour FSR-08 (J05) et SYS-01 (J12), mais ne les clôture pas. La version globale du paquet reste 0.1.0 pour préserver les tests J01 ; le module J03 est une extension distincte.
