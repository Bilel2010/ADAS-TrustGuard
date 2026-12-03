# ADAS TrustGuard — synthèse du rapport académique

## Résumé
Prototype logiciel d'un AEB supervisé associant perception numérique, réseau CAN virtuel, mécanismes déterministes et Isolation Forest consultative. L'objectif est d'évaluer conjointement Safety, Security et SOTIF dans un banc reproductible, sans usage réel.

## Méthodologie et réalisation
J01 environnement Python/Conda et tests ; J02 analyse HARA/TARA/SOTIF et exigences ; J03 dynamique longitudinale ; J04 radar/caméra et fusion ; J05 AEB en boucle fermée ; J06 quatre messages CAN fictifs et ECU ; J07 perturbations contrôlées ; J08 dataset groupé de 360 trajectoires et 39 caractéristiques causales ; J09 Isolation Forest entraînée sur références Train, seuil Validation ; J10 superviseur déterministe avec IA consultative ; J11 service unifié ; J12 benchmark indépendant ; J13 dashboard Streamlit ; J14 dossier de preuves.

## Résultats et discussion
Le journal Windows J12 confirme 487 tests et 141 simulations. A/B/C : 11/9/9 collisions sur 47 cas. Les onze cas historiques donnent 8/4/4 ; les 36 nouveaux 3/5/5. Cinq collisions évitées et trois introduites. Réduction nette de 2/11 = 18,18 % sur cette campagne, mais dégradation sur cas nouveaux. L'IA ne commande pas le freinage ; aucune amélioration physique propre à C n'est revendiquée. Les métriques IA Windows détaillées doivent être reprises depuis le rapport généré, non les résultats préliminaires. Les 515 tests J13 sont un objectif tant que le journal final n'est pas vérifié. Voir le dossier de preuves généré et la recette manuelle.

## Conclusion et perspectives
Le prototype démontre une démarche d'ingénierie et identifie des contre-exemples. Priorités : analyser le retard du superviseur, renforcer la disponibilité de perception, étudier les causes communes, étendre le modèle physique et la validation indépendante, puis évaluer les fausses alertes. Aucune homologation ni conformité normative démontrée. Les références et hypothèses originales sont dans docs/references.md et docs/j02. Les chiffres sont des résultats de simulation, pas des statistiques routières.
