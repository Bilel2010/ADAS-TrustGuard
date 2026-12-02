# SOTIF — Safety of the Intended Functionality

**Statut : V0.2 — proposition académique à revoir en binôme. Aucun résultat fonctionnel ni certification.**

Une insuffisance de perception peut créer un risque même sans panne ni attaque. Les modèles de visibilité sont numériques ; ils ne prouvent rien sur un véritable algorithme caméra.

| id | condition | insuffisance | effet | goal |
| --- | --- | --- | --- | --- |
| SO-01 | Brouillard simulé | Caméra moins précise sans panne | Distance surestimée ou absence de mesure | SOT-01 |
| SO-02 | Contraste faible simulé | Qualité insuffisante de perception nominale | Mesure incertaine | SOT-01 |
| SO-03 | Conditions non vues par IA | Distribution de données différente | Score d’anomalie peu fiable | SOT-01 |

Prévoir des scénarios nominaux, dégradés et non vus ; séparer les trajets d’apprentissage et de test ; ne pas utiliser les paramètres cachés du simulateur comme features. Les situations inconnues ne peuvent être déclarées couvertes par cette campagne limitée.
