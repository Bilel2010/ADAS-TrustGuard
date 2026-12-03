# Soutenance — préparation (15 min, binôme)

Étudiant 1 (7 min) : contexte, problématique, ISO 26262 / ISO 21434 / SOTIF, architecture physique, capteurs, TTC et CAN. Expliquer la différence entre défaut, altération synthétique et limite de perception. Illustrer les états AEB. Transition : « Comment surveiller ce système lorsque ses observations deviennent incohérentes ? »

Étudiant 2 (8 min) : dataset, Isolation Forest, TrustGuard, résultats et démonstration. Expliquer que les règles seules autorisent le freinage. Démontrer faible visibilité A/B/C, puis anomalies combinées. Afficher les trois collisions introduites dans le benchmark. Conclure avec les risques ouverts et perspectives.

## Recette et vidéo (2–3 minutes)

Après recette manuelle J13, enregistrer uniquement la fenêtre locale : accueil (15 s), nominal (20 s), faible visibilité et repli radar (45 s), états/score/CAN (30 s), benchmark et limites (30 s), export (10 s). Masquer identifiants, chemins locaux et notifications. Préparer des captures de secours réelles, sans les fabriquer. Noter date, commit et résultat de la recette dans docs/validation/J13_browser_review.md. Ne pas déclarer la recette réussie avant réalisation.

## Questions du jury

1. Pourquoi AEB ? Une fonction longitudinale concrète, utile pour comparer perception, commande et sûreté.
2. Pourquoi CAN virtuel ? Reproductibilité sans véhicule ; pas de garantie électrique, arbitrage ou temps réel.
3. Qu'est-ce que le TTC ? Distance sur vitesse de rapprochement positive, sous hypothèse de vitesses constantes.
4. Safety vs Security vs SOTIF ? Pannes, menaces intentionnelles, insuffisances de la fonctionnalité prévue.
5. Pourquoi Isolation Forest ? Apprendre les comportements de référence sans anomalies étiquetées au fit ; ce n'est pas un diagnostic causal.
6. Comment éviter la fuite ? Groupes appariés disjoints, variables observables et fenêtres causales, imputation Train uniquement.
7. Pourquoi B et C identiques ? L'IA ne décide pas du freinage ; les règles restent indépendantes.
8. Quel gain ? 11 vers 9 collisions sur 47 cas, cinq évitées et trois introduites ; pas de généralisation.
9. Pourquoi trois collisions introduites ? Freinage initial plus tardif observé ; cause détaillée à investiguer.
10. Est-ce certifié ? Non, preuve académique sélectionnée, huit risques ouverts.
11. Comment améliorer ? Examiner les délais et refus de perception, tester les corrections sur de nouveaux scénarios indépendants.
12. Pourquoi Streamlit ? Interface locale et réutilisation du service J11, rejeu des échantillons calculés, pas du temps réel.

## CV (français)
ADAS TrustGuard — Prototype académique de supervision Safety & Security d'un AEB : simulation automobile, ECU/CAN virtuels, Isolation Forest consultative, validation comparative A/B/C (141 simulations) et dashboard Streamlit. Traçabilité HARA/TARA et Safety Case avec analyse des risques résiduels.

## LinkedIn (anglais)
Built a software-only automotive AEB supervision prototype combining virtual CAN, causal feature engineering, Isolation Forest advisory monitoring and deterministic safety rules. Evaluated three architectures across 141 simulations and documented both improvements and residual risks. Streamlit control center and traceable academic Safety Case.
