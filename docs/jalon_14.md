# J14 — Safety Case & Final Documentation

Dossier final dans `docs/j14/` : safety_case.md, engineering_review.md, academic_report.md, user_manual.md, residual_risks.csv. Il complète les documents historiques J02 sans les écraser. Aucun changement de contrôle automobile.

Exécuter tous les tests avec `--junitxml=reports/test_results/J14_pytest.xml`, puis `python scripts/run_j14.py --benchmark J12_final --run-name J14_final` et `python scripts/run_j14.py --verify --run-name J14_final`. Les rapports J12 originaux et leur XML correspondant sont obligatoires. Le rapport J14 est généré sous reports/test_results/J14_final. Les entrées J12 sont vérifiées par empreinte ; les ajouts J13/J14 sont autorisés, les changements des fichiers historiques listés sont signalés. Le statut de preuves n'est pas une conclusion de sécurité. La recette navigateur doit être faite manuellement.

Clôture : tests J14 et régression, inventaire vérifié, état des preuves examiné, risques ouverts explicitement conservés, revue en binôme. Publier synthèse/matrice/risques dans docs/validation après contrôle. Ne pas publier de preuves préliminaires comme résultats Windows.
