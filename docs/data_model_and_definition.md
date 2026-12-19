# Modèle de données et définitions métier

## Schéma (modèle en étoile)

```mermaid
erDiagram
    dim_customer ||--o{ fct_accounts : possede
    dim_customer ||--o{ fct_transactions : realise
    dim_customer ||--o{ fct_loans : souscrit
    dim_customer ||--o{ fct_cards : detient
    dim_customer ||--o{ fct_interactions : contacte
    dim_customer ||--o{ fct_complaints : depose
    dim_customer ||--o{ fct_offers : recoit
    dim_branch ||--o{ dim_customer : rattache
    dim_channel ||--o{ fct_transactions : passe_par
    dim_customer ||--|| customer_360 : resume
```

## Pourquoi cette structure
- **Dimensions** (client, agence, canal) : qui, où, comment. Elles changent rarement.
- **Faits** (transactions, comptes, crédits, cartes, contacts, plaintes, offres) : ce qui se passe, une ligne par événement.
- **customer_360** : une table large, une ligne par client, qui rassemble tous les indicateurs. C'est elle que lit le tableau de bord. Ça évite de refaire des jointures compliquées à chaque graphique.

## Dictionnaire des tables

| Table | Grain | Rôle |
|---|---|---|
| staging.params | 1 ligne | Date d'analyse et seuils (90 jours, 45 jours, 3 points...) |
| staging.stg_* | comme la source | Données nettoyées : âge, statuts, indicateurs de contrôle |
| marts.dim_customer | 1 par client | Profil, tranche d'âge, tranche de revenu, agence |
| marts.dim_branch / dim_channel | 1 par agence / canal | Référentiels |
| marts.fct_transactions | 1 par transaction | Montant signé, mois, canal numérique ou non |
| marts.fct_accounts / loans / cards | 1 par produit | Produits détenus |
| marts.fct_interactions / complaints | 1 par contact / plainte | Relation client |
| marts.fct_offers | 1 par offre | Offres envoyées et acceptées, consentement |
| marts.offer_stats | 1 par type d'offre | Taux de conversion et valeur attendue |
| marts.customer_360 | 1 par client | Tous les indicateurs, le risque, la meilleure action |

## Colonnes principales de customer_360
| Colonne | Sens |
|---|---|
| total_balance_xof | Somme des soldes courants du client |
| nb_products | Comptes + cartes utilisables + crédits |
| nb_txn_90d / nb_txn_prev_90d | Transactions sur les 90 derniers jours / les 90 jours d'avant |
| days_since_last_txn | Jours depuis la dernière transaction |
| is_active | 1 si au moins une transaction en 90 jours |
| is_high_value | 1 si dans les 20 % des plus gros soldes ou Premier |
| is_digitally_engaged | Accès digital et au moins 2 transactions digitales en 90 jours |
| is_digitally_dormant_salary | Salaire domicilié mais aucune transaction digitale en 90 jours |
| risk_score / risk_level / risk_reasons | Score en points, niveau, et explication en texte |
| next_best_action | Meilleure action commerciale ou de service |
| nbo_expected_value_xof | Valeur attendue de cette action |
| is_cross_sell_eligible | 1 si on peut proposer une offre (accord marketing, pas de problème en cours) |
| business_class | Classe métier déduite (voir plus bas) |
| dq_* | Colonnes de contrôle qualité, gardées pour transparence |

## Définitions métier
| Notion | Règle |
|---|---|
| Client actif | Au moins 1 transaction dans les 90 jours avant le 31/12/2025 |
| Activité en baisse | Au moins 3 transactions sur la période précédente et moins de la moitié sur les 90 derniers jours |
| Client de forte valeur | 20 % des plus gros soldes, ou segment Premier |
| Carte utilisable | Statut actif, émise avant la date d'analyse, non expirée |
| Éligible vente croisée | Accord marketing, et aucune plainte ouverte ni impayé |

## Score de risque (points)
| Signal | Points |
|---|---|
| Aucune transaction depuis plus de 45 jours | 2 |
| Activité en baisse | 2 |
| Plainte ouverte | 2 |
| Au moins 2 contacts négatifs sur 180 jours | 1 |
| Retard de paiement sur un crédit | 1 |
| Compte dormant | 1 |
| Plainte de gravité haute | 1 |
| Note de satisfaction de 6 ou moins | 1 |

Niveaux : **À risque** à partir de 3 points, **À surveiller** à 2 points, sinon **Stable**.
Pourquoi 3 ? Un seul signal, même fort, ne fait pas un risque. Il faut deux problèmes ou une plainte plus autre chose.

## Classes de clients déduites
| Classe | Règle |
|---|---|
| Client de valeur à risque | Forte valeur et score de risque de 2 ou plus |
| Salarié digitalement dormant | Salaire domicilié et aucune transaction digitale en 90 jours |
| Risque de départ lié aux plaintes | Plainte ouverte ou récente, et activité en baisse |

## Priorité de la meilleure action
Du plus urgent au moins urgent : traiter la plainte ou l'impayé, appel de rétention, non contactable (pas de consentement), activation digitale, nouvelle carte, épargne, crédit consommation, montée en gamme de la carte, aucune action.
On règle le problème avant de vendre. On ne propose rien sans consentement.
