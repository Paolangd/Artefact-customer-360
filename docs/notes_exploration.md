# Notes d'exploration des données

Données au 31/12/2025. 10 tables, 140 clients, 190 comptes, 4 419 transactions (février 2024 à décembre 2025).

## Ce qui est propre
- Aucun doublon d'identifiant, aucune clé orpheline (comptes, transactions, cartes, crédits).
- Tous les clients ont au moins un compte et une transaction.

## Ce qui pose problème
- **Profils incohérents** : 9 étudiants sur 17 déclarent plus d'1 M XOF de revenu mensuel. 10 étudiants sur 17 ont plus de 30 ans. 7 des 10 clients "Youth" ont plus de 30 ans.
- **Prénom et genre** : le genre ne correspond pas au prénom pour un nombre important de clients (23 prénoms clairement féminins sur 45 sont marqués M).
- **Salaire** : 41 clients reçoivent un virement "salary_credit" sans que le compte soit marqué comme domicilié salaire. 9 comptes sont marqués domiciliés sans aucun salaire reçu.
- **Catégorie marchand** : remplie au hasard sur des opérations qui n'ont pas de marchand (par exemple un salaire classé "Carburant").
- **International** : 149 transactions sont marquées internationales, mais la ville de la transaction est toujours celle du client.
- **Comptes dormants** : 13 comptes dormants portent pourtant 345 transactions.
- **Crédits** : 6 crédits ont des jours de retard mais le statut "Current". 70 clients sur 95 qui paient une mensualité n'ont aucun crédit enregistré.
- **Cartes** : 7 cartes bloquées ou expirées ont encore des dépenses sur les 90 derniers jours.
- **Plaintes** : 42 plaintes pour seulement 7 textes différents. 21 avec compensation pour 215 000 XOF au total.
- **Interactions** : 36 contacts non résolus ont pourtant un délai de résolution. 20 suivis de plainte sont notés "Positif".
- **Offres** : seulement 23 offres sur 104 sont cohérentes entre le type d'offre et le produit visé. 18 offres d'activation digitale sur 26 sont allées à des clients déjà actifs sur l'appli. 31 offres sur 130 sont allées à des clients sans accord marketing (29 % acceptées).
- **Dates après la date d'analyse** : 3 cartes émises, 1 crédit et 1 clôture de plainte datent d'après le 31/12/2025.

## Conséquences pour le modèle
- Je ne fais pas confiance au drapeau "salaire domicilié" seul : je regarde aussi les virements reçus.
- Je filtre les cartes bloquées ou expirées avant de parler de "cartes utilisables".
- Je garde les anomalies sous forme de colonnes de contrôle (préfixe dq_) au lieu de les corriger en silence.
- Je limite les ventes croisées aux clients avec accord marketing.
