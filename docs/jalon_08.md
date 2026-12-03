# J08 — Dataset Engineering

## Objectif
Construire un dataset synthétique reproductible pour J09 (Isolation Forest), sans utiliser de vérité terrain, de labels ou de paramètres cachés comme caractéristiques. J07 et le réseau VirtualBus J06 sont réutilisés sans modification. Aucune connexion à un véhicule réel.

## Plan expérimental
Configuration `configs/dataset/j08.json` : seed 20261203, split_seed 8123, 20 groupes par type (multiple de 20, de 20 à 200). Neuf types : freeze, bias, dropout, delay, synthetic_value, duplicate, excess_samples, visibility, combined. Pour chaque groupe : deux trajectoires indépendantes, référence sans événement et variante perturbée, mêmes conditions et graines. Trois modes de mouvement (cible fixe, mobile avec éventuel freinage, éloignement). Distance initiale 38–85 m ; vitesse ego 15–60 km/h selon mode ; durée maximale 8 s, dt=100 ms, arrêt au contact. Bruit et visibilité nominale variés. Les paramètres sont pédagogiques, non représentatifs d'une distribution réelle de trafic.

## Séparation et labels
- 180 groupes, 360 trajectoires par défaut : train 126 groupes/252 trajectoires ; validation 27/54 ; test 27/54. Stratification par type prévu, trois modes présents dans chaque ensemble. La paire reste dans le même ensemble, aucun groupe ni seed partagé.
- Le taux 70/15/15 porte sur les groupes, pas les lignes, car les collisions écourtent certaines trajectoires.
- `anomaly` indique l'exposition J07 à un événement configuré, y compris la livraison tardive étiquetée par J07. Ce n'est pas une preuve de panne détectable ni de danger réel. `phase`: reference, pre_event, exposed, post_event. Après une première exposition, les cycles non exposés restent post_event, même après disparition de la perturbation ; ils sont exclus de l'évaluation binaire principale mais conservés pour étudier la récupération.
- `fit_eligible=1` uniquement pour les trajectoires de référence du train. Une référence peut contenir des limites nominales (p. ex. hors portée) ou une collision ; nominal signifie absence de perturbation configurée, pas absence de risque. Les labels et les identifiants ne sont jamais des entrées du modèle.
- J09 doit ajuster l'imputation et tout prétraitement appris exclusivement sur `train_nominal_features.csv` puis appliquer le même traitement aux autres splits. Les paramètres/seuils se choisissent sur validation, le test reste réservé à l'évaluation finale. Les lignes temporelles sont corrélées : rapporter aussi des métriques par groupe/trajectoire.

## Feature Engineering
39 variables numériques, liste explicite et ordonnée dans `feature_columns.json`, réutilisable dans `FeatureExtractor` (une instance par trajectoire). Distances radar/caméra/fusion, qualité, vitesse ego, nombres de messages, résidu absolu, indicateurs de valeurs absentes, encodage one-hot des états capteurs/âge/fusion, vitesses de rapprochement par différences causales, moyenne/écart-type des résidus sur les cinq dernières observations, compteurs de mesures manquantes et taille de l'historique. La fenêtre couvre cinq échantillons (t-0.4 s à t en régime établi). Aucune dérivée calculée à travers une valeur manquante. Aucun futur ni autre trajet utilisé. Les valeurs absentes restent des champs CSV vides, pas des zéros physiques. Les colonnes d'identification `trajectory_id`, `tick` servent uniquement aux jointures. Exclusion des décisions de freinage, du TTC calculé par AEB, des événements réseau agrégés incluant le Brake ECU, des labels, de la visibilité cachée et de la vérité terrain. Les événements réseau bruts restent disponibles hors modèle pour analyse.

## Commandes
```
python -m pytest tests/test_j08_dataset.py -v -s
python -u scripts/run_j08.py
python -u scripts/verify_j08.py
python -u scripts/plot_j08.py
```
Le script génère de nouveaux répertoires et refuse de remplacer des sorties existantes. Pour reproduire une expérience, passer `--run-name j08_repeat` aux trois scripts. Le transport de production est VirtualBus ; MemoryNetwork est réservé aux tests.

## Livrables générés
- `data/raw/j08/` : observations.csv, labels.csv, ground_truth.csv, trajectory_groups.json (paramètres et partitions), trajectory_metrics.json (résultats physiques).
- `data/processed/j08/` : train/validation/test_features.csv, train/validation/test_labels.csv, train_nominal_features.csv, feature_columns.json.
- `reports/test_results/J08/` : summary.json, checksums.json, split_distribution.png, anomaly_distribution.png (après plot_j08).
- Les données et rapports générés restent ignorés par Git ; publier les synthèses et le schéma dans docs/validation, pas les gros CSV. Conserver le seed et le code pour régénération.

## Validation / limites
40 nouveaux tests, dont un test d'intégration VirtualBus obligatoire. Campagne complète + vérificateur à lancer sous Windows. Les tests ne prouvent pas la performance du futur modèle ni la conformité ISO. Le dataset est synthétique, les catégories sont connues dans les trois splits ; tester des conditions nouvelles au J12. Certaines variables nominales peuvent être constantes et les anomalies proches du normal peu séparables. Aucune IA entraînée dans J08. Traçabilité : contribution à SYS-02 et préparation de l'évaluation de SYS-01, FSR-01/02/03/04/05 et SFR-01 ; exigences système complètes non validées.
