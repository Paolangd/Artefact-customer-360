# Cadrage business : Customer 360 pour dataBank CI

## Problème
La banque a ses données dans des tables séparées : comptes, transactions, cartes, crédits, contacts, plaintes, offres. Personne n'a une vue unique d'un client. On ne sait pas facilement qui est actif, qui risque de partir, ni à qui proposer quoi.

## Qui décide et quoi
| Qui | Décision | Ce dont il a besoin |
|---|---|---|
| Direction générale | Où investir : rétention, digital, ventes croisées | Une vue d'ensemble et 5 à 6 recommandations chiffrées |
| Responsable des agences | Qui appeler cette semaine | Liste des clients à risque avec la raison de l'alerte |
| Marketing | À qui envoyer quelle offre, par quel canal | Meilleure action par client, taux de conversion, consentement |
| Service client | Quelles plaintes traiter en priorité | Plaintes ouvertes et graves, clients concernés |
| Équipe digitale | Qui activer sur l'appli | Clients à fort revenu peu digitaux |

## Indicateurs clés
| Indicateur | Définition |
|---|---|
| Client actif | Au moins 1 transaction dans les 90 derniers jours (avant le 31/12/2025) |
| Clients actifs en % | Clients actifs / clients totaux |
| Produits par client | Comptes + cartes utilisables + crédits, divisés par le nombre de clients |
| Encours | Somme des soldes courants |
| Client digitalement engagé | Accès digital et au moins 2 transactions digitales sur 90 jours |
| Salarié digitalement dormant | Salaire domicilié mais aucune transaction digitale sur 90 jours |
| Client de forte valeur | 20 % des plus gros soldes, ou segment Premier |
| Score de risque | Somme de points (voir le dictionnaire) : à risque si 3 ou plus, à surveiller si 2 |
| Taux de conversion d'une offre | Offres acceptées / offres envoyées |
| Valeur attendue d'une action | Taux de conversion historique du type d'offre x valeur moyenne attendue |

## Ce qu'on ne peut pas mesurer avec ces données
- Le vrai taux de départ : on n'a pas de date de clôture client.
- L'évolution des soldes dans le temps : on a seulement le solde courant et une moyenne sur 90 jours.
- L'usage réel de l'appli : pas de logs de connexion.
- La satisfaction : pas de questionnaire.
- Le coût des offres et des appels : donc pas de rentabilité.

## Données synthétiques ajoutées
| Table | Pourquoi | Comment | Effet sur le modèle |
|---|---|---|---|
| app_sessions | Mesurer l'usage réel de l'appli | Sessions par mois et par client, aléatoire (Poisson) pour juillet à décembre 2025, à zéro si le client n'a pas l'appli | Alimente "sessions appli 90 jours" |
| customer_feedback | Avoir une note de satisfaction (NPS) et un verbatim | Tirage aléatoire (seed 42). Note plus basse si le client a une plainte ouverte ou un contact négatif | Alimente 1 point du score de risque (détracteur) |

Ces données sont fabriquées. Elles servent à montrer comment le modèle les accueillerait. Elles ne doivent jamais servir à une vraie décision. La graine fixe (42) rend le résultat identique à chaque exécution.
