# Item Definition — AEB supervisé

**Statut : V0.2 — proposition académique à revoir en binôme. Aucun résultat fonctionnel ni certification.**

## Fonction et frontière
AEB (Automatic Emergency Braking) : assistance longitudinale qui évalue le risque de collision frontale et propose un freinage. TrustGuard surveille les données et la commande, puis autorise une action selon des règles. Le conducteur reste responsable dans l'hypothèse d'usage ; sa réaction réelle n'est pas modélisée initialement. Le système ne réalise ni direction ni conduite autonome.

- Entrées observables : vitesse ego, distance et vitesse relative estimées, disponibilité, horodatage, compteur, qualité mesurée des capteurs ; commande AEB.
- Sorties : commande autorisée (0–100 %), état NORMAL/WARNING/DEGRADED/CRITICAL, avertissement, raison et journal.
- Environnement externe : dynamique ego/cible, route, scénarios, conducteur conceptuel, obstacle et éventuel suiveur conceptuel.
- Vérité terrain (distance réelle, type de défaut, météo cachée) : évaluateur uniquement, jamais entrée du détecteur ni du superviseur.

## Domaine d'étude
| Paramètre | Hypothèse de simulation |
|---|---|
| Route | Droite, plane, une voie |
| Vitesse ego et cible | 0 à 60 km/h, sens identique |
| Distance initiale | 5 à 100 m, non négative |
| Obstacle | Véhicule fixe ou en mouvement ; pas de piéton |
| Temps | Pas nominal 0,1 s ; temps simulé monotone |
| Freinage | Décélération maximale nominale de 6 m/s² ; hypothèse non validée sur véhicule |
| Visibilité | Nominale ou dégradée numériquement, pas de traitement d'image |
| Exclusions | Virages, adhérence variable, trafic complexe, HIL, véhicule réel, certification |

Un véhicule suiveur n'est pas modélisé en V1 : le danger de collision arrière est analysé mais le test ne mesure qu'un proxy (freinage injustifié). Les situations physiquement inévitables ne seront pas comptées comme collisions évitables. La période de 100 ms n'est pas une garantie temps réel.

## Architecture E/E conceptuelle
```mermaid
flowchart TD
  P[Simulateur physique] --> R[Radar ECU virtuel]
  P --> C[Camera ECU virtuelle]
  P --> V[Vehicle ECU virtuel]
  R --> B[CAN virtuel]
  C --> B
  V --> B
  B --> A[AEB nominal]
  B --> M[Contrôles déterministes]
  B --> I[Détecteur IA]
  A --> T[TrustGuard]
  M --> T
  I --> T
  T --> F[Brake ECU simulé]
  F --> P
  P --> E[Évaluateur vérité terrain]
  T --> E
```
Le module d'injection modifie les sorties capteurs ou le transport virtuel dans un banc isolé. Les chemins logiciels ne constituent pas une indépendance matérielle démontrée. Le Brake ECU n'accepte que le chemin de commande autorisée dans la configuration protégée. Le mode baseline est une configuration expérimentale distincte.

Interfaces : DBC fictif à définir J06 ; unités internes SI (m, m/s, s) ; timestamps de mesure et réception distincts ; absence de donnée représentée explicitement et non par zéro. L'interface Streamlit est hors chaîne de décision.
