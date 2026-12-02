# ADAS TrustGuard — Jalon 01 : Project Setup

Prototype académique de supervision Safety / Security / SOTIF d'un freinage AEB simulé.
Ce ZIP contient **uniquement le socle du jalon 01**, tâches 1.1 à 1.9. Aucun simulateur AEB, modèle IA ou mécanisme de sûreté n'est encore implémenté. Aucun véhicule réel ne doit être connecté.

## 1. Démarrage sous Windows

Prérequis : Windows 10/11, Conda (Miniconda ou Anaconda), Git, VS Code et Internet pour télécharger les dépendances. Utiliser un terminal PowerShell où `conda --version` fonctionne (par exemple Anaconda PowerShell Prompt).

Extraire le ZIP dans un dossier accessible en écriture, par exemple `D:\Projet_ADAS`. Il crée un sous-dossier `ADAS-TrustGuard`. Dans PowerShell :

```powershell
Set-Location 'D:\Projet_ADAS\ADAS-TrustGuard'
conda --version
git --version
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\scripts\setup.ps1
```

La politique d'exécution ne change que pour la session PowerShell courante. Le script affiche la progression et s'arrête à la première commande en échec. Il crée (ou réutilise après vérification Python 3.11) l'environnement `adas-trustguard-py311`, installe les dépendances, installe le paquet local en mode éditable, initialise Git si nécessaire et lance la vérification puis les tests.
Il ne supprime pas un environnement existant, ne publie rien en ligne et ne modifie pas d'autres projets. Si un environnement du même nom contient un autre Python, il s'arrête.

## 2. Vérifier et tester à nouveau

Depuis la racine du projet :

```powershell
.\scripts\test.ps1
```

Ou exécuter séparément :

```powershell
conda run --no-capture-output -n adas-trustguard-py311 python -u scripts/check_environment.py
conda run --no-capture-output -n adas-trustguard-py311 python -m pip check
conda run --no-capture-output -n adas-trustguard-py311 python -u -m trustguard
conda run --no-capture-output -n adas-trustguard-py311 python -u -m pytest -v -s
```

Résultats attendus : Python 3.11.x, toutes les bibliothèques importées, échange CAN virtuel et entraînement miniature IA réussis, aucun conflit pip, puis **19 tests réussis**. Le nombre correspond à la suite fournie et non à des tests du futur AEB. Voir `docs/jalon_01.md` pour les neuf tâches et leurs preuves.

## 3. VS Code

Ouvrir ce dossier (pas son parent) dans VS Code : `code .` ou File > Open Folder.
Installer les extensions recommandées Python et Pylance. `Ctrl+Shift+P` > Python: Select Interpreter > sélectionner `adas-trustguard-py311` (Python 3.11). Si absent, afficher le chemin avec :

```powershell
conda run --no-capture-output -n adas-trustguard-py311 python -c "import sys; print(sys.executable)"
```

Sélectionner ce chemin via Enter interpreter path. Lancer les tests via l'onglet Testing ou utiliser le terminal. Le terminal peut ne pas activer Conda automatiquement : les commandes `conda run` fonctionnent sans activation.

## 4. Git et GitHub (action de l'utilisateur)

Le script initialise Git localement, mais ne crée ni commit ni dépôt distant. Après validation, contrôler les fichiers :

```powershell
git status
git add .
git diff --cached --stat
git commit -m "chore: initialize ADAS TrustGuard project (J01)"
```

Si Git demande votre identité, configurer `git config user.name "Votre nom"` puis `git config user.email "Votre email"` dans ce dépôt. Créer ensuite un dépôt GitHub vide nommé `ADAS-TrustGuard` (privé si souhaité), sans README initial. Remplacer `VOTRE_COMPTE` par votre identifiant réel :

```powershell
git branch -M main
git remote add origin https://github.com/VOTRE_COMPTE/ADAS-TrustGuard.git
git push -u origin main
```

Ne pas relancer `remote add` si `origin` existe déjà : vérifier `git remote -v`. Authentification GitHub à effectuer par vos soins. Aucun token ou secret ne doit être ajouté au dépôt.

## 5. Organisation et reproductibilité

- `src/trustguard/` : paquet Python et futurs modules (dossiers réservés).
- `scripts/` : installation, vérification et tests.
- `tests/` : contrôles du socle et tests de l'environnement.
- `configs/`, `scenarios/`, `data/`, `models/`, `dashboard/`, `reports/` : espaces réservés aux prochains jalons.
- `docs/` : journal de validation et futurs documents d'ingénierie.
- `.vscode/` : réglages pytest et recommandations d'extensions.
- `environment.yml` : environnement Conda Python 3.11 avec dépendances pip.
- `requirements.txt` : contraintes de versions directes, pas un verrou transitif exact. Après installation réussie, `conda run --no-capture-output -n adas-trustguard-py311 python -m pip freeze` permet de relever les versions réellement installées. Les fichiers de résultats locaux sont ignorés par Git par défaut.

## 6. Dépannage

- `conda` non reconnu : ouvrir Anaconda PowerShell Prompt ou initialiser PowerShell avec `conda init powershell` depuis un terminal où Conda fonctionne, puis rouvrir PowerShell.
- `git` non reconnu : installer Git for Windows et rouvrir le terminal.
- `Access denied` : extraire dans un dossier où vous avez les droits d'écriture, par exemple dans Documents.
- Erreur réseau ou pip : conserver la sortie complète ; ne pas modifier les versions au hasard.
- Le script peut être relancé après correction ; il ne recrée pas un environnement déjà existant et réutilise le dépôt local.

Statut : **J01 à valider sur le poste Windows**, puis J02 (Item Definition, HARA, TARA, exigences).
