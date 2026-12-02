# FTA — Arbres de défaillances

**Statut : V0.2 — proposition académique à revoir en binôme. Aucun résultat fonctionnel ni certification.**

Analyse descendante : partir d’un événement redouté et rechercher ses causes. Porte OU : une cause suffit dans le modèle ; porte ET : toutes les conditions sont nécessaires.

```mermaid
flowchart TD
  T[Collision frontale dans scénario évitable] --> G{ET}
  G --> D[Rapprochement dangereux]
  G --> F[Freinage insuffisant]
  F --> O{OU}
  O --> A[Actionneur ne répond pas]
  O --> X{ET}
  X --> B[Commande nominale insuffisante]
  X --> M[Protection absente ou inefficace]
  B --> Q{OU}
  Q --> R[Mesure erronée]
  Q --> S[Erreur de calcul AEB]
```

```mermaid
flowchart TD
  T[Freinage fort injustifié] --> G{ET}
  G --> N[Absence de nécessité physique]
  G --> B[Commande forte appliquée]
  B --> O{OU}
  O --> A[Commande erronée non bloquée]
  O --> C[Défaillance du chemin actionneur]
```

Arbres qualitatifs et incomplets ; le premier exclut les collisions physiquement inévitables. Le second sert de proxy du risque arrière, car le suiveur n’est pas simulé. Aucune probabilité ni indépendance des événements n’est supposée. Les causes cyber et SOTIF peuvent alimenter une mesure erronée, mais ne sont pas des pannes matérielles par définition.
