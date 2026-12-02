# J04 — Virtual Sensors & Sensor Fusion

## Objectif et périmètre
Modéliser deux estimations de distance à partir des trajectoires J03, mesurer leur précision et exposer leur disponibilité et qualité. Pas de caméra réelle, de point cloud radar, de modèle d'adhérence ou de commande AEB. Les trajectoires restent scriptées. Le simulateur connaît la vérité terrain ; la fusion n'accède qu'aux observations. Les CSV de validation contiennent la vérité terrain uniquement pour l'évaluation : ne jamais l'utiliser en entrée du futur AEB, superviseur ou ML.

```mermaid
flowchart TD
 A[Ground truth J03] --> R[Radar virtuel]
 A --> C[Caméra virtuelle]
 V[Visibilité simulée] --> C
 R --> F[Fusion: observations seules]
 C --> F
 F --> O[Distance ou abstention + motifs]
 A --> E[Évaluation hors décision]
 O --> E
```

## Modèle
Distance mesurée = clip(distance réelle + biais + bruit gaussien, 0, portée). Si hors portée ou dropout, distance=None et qualité=0. Les tirages sont déterministes par graine, distincts pour les deux capteurs. Écart-type nominal radar 0,3 m, caméra 0,8 m ; caméra sigma = sigma nominal * (1 + 4*(1-visibilité)). La qualité déclarée caméra est ici un proxy synthétique égal à la visibilité ; ce n'est pas une mesure indépendante de confiance, ni une probabilité calibrée. Le radar est supposé insensible à cette variable dans le modèle, pas dans la réalité. Portées nominales 120 m / 100 m. Biais et probabilités de dropout configurables. Hypothèses pédagogiques, non paramètres constructeur.

## Fusion
Si les deux observations synchrones sont disponibles, de qualité >=0,5 et écart <=5 m, distance = 0,7*radar + 0,3*caméra. Sinon abstention (None), avec motifs ; SINGLE_SOURCE si une seule mesure admissible, UNAVAILABLE si aucune, INCONSISTENT si deux admissibles divergent. Ces états de perception ne sont pas les états du futur superviseur. Pas de sélection automatique d'une source : contrôles indépendants nécessaires au J10. Pas de temporisation ni watchdog à ce stade. Des mesures cohérentes peuvent être fausses (cause commune). Seuils et poids à réévaluer sur données. Les observations exposent uniquement source, temps, distance, qualité et statut.

## Tâches
4.1 Radar ; 4.2 caméra ; 4.3 bruit ; 4.4 biais/incertitudes ; 4.5 disponibilité ; 4.6 visibilité ; 4.7 fusion ; 4.8 écart ; 4.9 évaluation. Les tests couvrent les limites, reproductibilité, cas nominal et abstention. SFR-01/TC-10 : la dégradation de qualité observable est exposée, mais la réaction finale du superviseur reste à vérifier au J10. FSR-03 : protection locale contre la fusion aveugle, vérification système future au J10. FSR-04/05 ne sont pas satisfaites à ce stade par la seule abstention.

## Scénarios et preuves
Sept scénarios JSON dans scenarios/j04 : idéal, nominal, faible visibilité, dropout caméra, biais de calibration (stress synthétique, pas attaque), limites de portée, indisponibilité totale. Le runner génère CSV, JSON, PNG, summary.json. MAE = moyenne des erreurs absolues ; RMSE = racine de la moyenne des erreurs quadratiques ; couverture = part des échantillons avec estimation disponible. Les erreurs sont calculées sur les mesures présentes ; comparaison sur sous-ensemble commun également fournie. Aucune erreur n'est calculée si aucune mesure disponible (null). Pas de garantie de supériorité de la fusion ; les expériences sont synthétiques et limitées à ces trajectoires/graines. Le J07 ajoutera les injections temporelles de défauts et anomalies cyber.

## Exécution
Depuis le projet existant : `conda run --no-capture-output -n adas-trustguard-py311 python -u scripts/run_j04.py` puis `conda run --no-capture-output -n adas-trustguard-py311 python -u -m pytest -v -s`. Les rapports sont ignorés par Git par défaut ; publier uniquement une synthèse revue, ou sélectionner explicitement les preuves non sensibles.
