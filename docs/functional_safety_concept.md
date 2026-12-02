# Functional Safety Concept (FSC)

**Statut : V0.2 — proposition académique à revoir en binôme. Aucun résultat fonctionnel ni certification.**

Le FSC transforme les objectifs en fonctions de protection et décrit leurs réactions. FSR-01 à FSR-08 sont une première base ; les exigences système et cyber complètent cette base.

| État | Entrée | Réaction |
|---|---|---|
| NORMAL | Mesures valides et compatibles | AEB nominal selon règles |
| WARNING | Anomalie suspectée | Surveillance et alerte ; aucune autorisation par score seul |
| DEGRADED | Source indisponible ou incohérence confirmée | Limiter fonction ; n’utiliser une source restante que si sa validité est établie |
| CRITICAL | Perte globale de perception ou danger critique | Alerte explicite, disponibilité limitée ; réaction selon informations valides et contexte |

Transitions directes vers CRITICAL permises. Si deux mesures se contredisent, on ne sait pas automatiquement laquelle est juste. Ne pas choisir arbitrairement un capteur. Si perception totalement perdue, pas de distance inventée ni de freinage d’urgence déclenché uniquement par cette perte ; avertissement et repli à spécifier selon scénario. Ce repli ne garantit pas l’absence de collision. Le danger d’un freinage déjà engagé doit être analysé avant toute annulation.

Le superviseur possède des contrôles déterministes, indépendants de la prédiction IA dans la logique, mais partage le même processus et des entrées : aucune indépendance matérielle ni ASIL decomposition revendiquée. Le modèle IA est consultatif. La validation A/B/C isolera la contribution des règles et du modèle.
