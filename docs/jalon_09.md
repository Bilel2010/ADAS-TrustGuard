# J09 — AI Anomaly Detection

## Objectif
Développer un détecteur d'anomalies observable et reproductible, indépendant du freinage. Isolation Forest apprend les références nominales du Train J08, sans labels en entrée. Comparaison avec des règles fixes, et union OR exploratoire (pas le futur superviseur J10).

## Pipeline
1. `run_j09.py` appelle le vérificateur J08 (SHA-256, alignement, séparation des groupes, fit subset). Refuse par défaut un dataset issu d'un test double.
2. Charge `train_nominal_features.csv`, extrait les 39 colonnes dans l'ordre du contrat J08. Identifiants et labels exclus. Imputation par médiane ajustée exclusivement sur ce fichier ; colonne entièrement manquante : placeholder 0 interne, conservée ; les indicateurs de manque restent disponibles. Aucun scaling nécessaire pour les arbres. Les variables constantes à l'apprentissage sont une limite.
3. Trois candidats (100 arbres/128 échantillons, 100/256, 150/512), random_state=20261203, n_jobs=1. Score = -score_samples, plus grand = plus atypique, pas une probabilité. `contamination=auto` n'est pas notre seuil de décision.
4. Calibrer chaque candidat sur les seules lignes éligibles de Validation (post_event exclu), seuil score >= seuil, F1 maximal sous FPR <= 10 % ; en cas d'égalité préférer FPR inférieur puis seuil supérieur ; entre candidats, F1, FPR puis ordre. La contrainte ne garantit pas la FPR sur Test.
5. Évaluer le modèle sélectionné sur Test, sans réajustement. Comparateur fixe : résidu >5 m, qualité <0,5, fraîcheur non FRESH, nombre de messages !=1, absence de mesure ou incohérence de fusion. Union OR exploratoire, non retenue comme stratégie de commande.
6. Mesures : précision, rappel, F1, FPR, accuracy, ROC-AUC/AP pour IF, matrice de confusion, rappel par catégorie, trajectoires/groupes détectés, épisodes contigus détectés et délai médian/p95 parmi épisodes détectés. Les misses sont comptées et ne reçoivent pas un délai artificiel de zéro. Latence d'inférence sur 100 lignes (inclut validation/imputation, exclut extraction/CAN/I/O), pas de garantie temps réel.
7. Export modèle joblib local + model_card.json, paramètres et empreintes, prédictions et rapports. `Detector.load` vérifie le contrat et la version sklearn ; ne charger que les fichiers de confiance générés localement. Le modèle ne produit qu'un score/alerte, jamais de freinage.

## Exécution
```
python -m pytest tests/test_j09_ai.py -v -s
python -u scripts/run_j09.py
python -u scripts/plot_j09.py
```
Les sorties `models/j09/` et `reports/test_results/J09/` ne sont jamais écrasées par l'entraînement. Pour une répétition documentée : `--run-name j09_repeat` et même argument pour plot. Ne pas utiliser le test pour choisir un nouveau modèle. `--dataset-run j08_repeat` sélectionne un dataset J08 différent vérifié. Option `--allow-test-double` réservée à un aperçu local, exige un run distinct de j09.

## Validation et limites
45 nouveaux tests ; cible 349 cumulés (304 précédents confirmés par l'utilisateur). Exécution locale : 317 réussis, 32 exclus (environnement cible et CAN). Entraînement complet préliminaire sur dataset J08 issu du réseau de test quantifié : les règles surpassent IF en F1, OR améliore le rappel mais augmente les fausses alertes. Le Test n'est pas une validation sur des catégories inédites : neuf catégories connues dans chaque split, groupes indépendants. Les labels mesurent l'exposition, non la dangerosité. Aucune preuve d'amélioration de sécurité ni conformité ISO. SYS-02 / TC-12 : contribution évaluée ; validation Windows et future campagne J12 nécessaires. L'IA reste une source d'évidence, J10 doit garder des contrôles déterministes indépendants.
