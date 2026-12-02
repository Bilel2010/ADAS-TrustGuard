# J01 — Project Setup | fiche de validation

Objectif : obtenir un socle logiciel stable, indépendant et reproductible.

| ID | Tâche | Preuve / critère de validation | Statut initial |
|---|---|---|---|
| 1.1 | Créer le dossier ADAS-TrustGuard | Dossier extrait, accès en écriture | À vérifier |
| 1.2 | Créer l'environnement Conda Python 3.11 | Python 3.11.x dans le bon environnement | À exécuter |
| 1.3 | Installer les bibliothèques | Imports OK, pip check OK | À exécuter |
| 1.4 | Configurer VS Code | Interpréteur sélectionné, pytest détecté | À vérifier |
| 1.5 | Créer l'architecture des dossiers | Tests de structure PASS | À vérifier |
| 1.6 | Configurer Git et GitHub | git status, commit et dépôt distant vérifiés | À exécuter |
| 1.7 | Créer requirements.txt et environment.yml | Fichiers présents, installation réussie | À vérifier |
| 1.8 | Créer le script de vérification | check_environment.py PASS | À exécuter |
| 1.9 | Configurer pytest et lancer les tests | 19 tests PASS sous Windows | À exécuter |

## Journal à compléter après exécution

- Date :
- Poste / OS :
- Version Python :
- Version Conda :
- Résultat pip check :
- Résultat des tests :
- Vérification VS Code :
- Commit Git :
- URL GitHub :
- Erreurs / corrections :
- Décision J01 : PASS / FAIL / validation partielle

## Distinction des tests

15 tests de structure et d'import du paquet; 4 tests marqués `environment` vérifient le Python cible, les dépendances et deux mini-tests fonctionnels. Ces tests n'évaluent ni un système de freinage, ni les performances de l'IA, ni une conformité normative. Les scripts utilisent uniquement un réseau CAN en mémoire.

Le jalon suivant ne sera ouvert qu'après confirmation des preuves sur le poste de travail. Le lien GitHub et la configuration VS Code doivent être vérifiés manuellement.
