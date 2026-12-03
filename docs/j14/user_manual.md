# Manuel utilisateur — ADAS TrustGuard

Depuis la racine du projet sous Windows, environnement `adas-trustguard-py311` installé (J01). Les fichiers J08 et J09 doivent provenir de l'exécution locale. Ne jamais charger un modèle Joblib inconnu. Aucun matériel CAN nécessaire.

```powershell
conda run --no-capture-output -n adas-trustguard-py311 python -u scripts/run_j11.py --list
conda run --no-capture-output -n adas-trustguard-py311 python -m streamlit run dashboard/app.py --server.address 127.0.0.1
```
Ouvrir http://127.0.0.1:8501 (port par défaut). Sélectionner scénario et modes A/B/C, lancer, puis consulter Simulation & rejeu, Perception & CAN, IA & Safety, Benchmark J12 et Export. Le rejeu n'est pas un système temps réel. Démo : nominal, faible visibilité, anomalies combinées ; montrer aussi les collisions introduites du benchmark. Exporter les résultats et arrêter avec Ctrl+C.

Recette à signer manuellement : navigation six vues ; lancement des simulations ; animation/pause et curseur ; données capteurs et CAN ; score/seuil ; états et commandes ; benchmark et risques ; export. Noter date, version Git, résultat et captures dans docs/validation. Ne pas déclarer cette recette réussie sans l'avoir réalisée.

Si modèle absent : vérifier models/j09/isolation_forest.joblib et model_card.json. Si benchmark absent : retrouver le dossier J12_final et vérifier avec run_j12.py --verify --run-name J12_final. Si JUnit original absent : rejouer J12 avec nouvelle preuve XML et nouveau nom de rapport, sans écraser les preuves anciennes.
