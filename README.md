# Customer 360 : dataBank CI

Projet réalisé pour le challenge Analytics Engineer d'Artefact. Il construit une vue unique par client à partir de 10 tables bancaires (Excel), avec un modèle SQL, des contrôles et un tableau de bord.

## Ce que fait le projet
1. Charge les 10 feuilles Excel dans une base DuckDB (couche raw).
2. Ajoute deux tables synthétiques (sessions appli, satisfaction), clairement signalées.
3. Nettoie les données (staging), construit un modèle en étoile (marts) et une table `customer_360`.
4. Contrôle l'intégrité avec 8 tests.
5. Affiche tout dans un tableau de bord Streamlit à 6 pages.

## Lancer le projet
```bash
conda activate artefact
python scripts/load_data.py
python scripts/generate_synthetic.py
python scripts/build_model.py
streamlit run app/dashboard.py
```

## Structure
- `data/` : fichier Excel source et CSV synthétiques
- `scripts/` : chargement, données synthétiques, construction du modèle
- `models/` : SQL en couches (01 staging, 02 marts, 03 customer_360, 04 contrôles)
- `app/` : tableau de bord
- `docs/` : cadrage, exploration, modèle et définitions, recommandations, captures

## Choix techniques
- **DuckDB** : base locale, rapide, aucune installation de serveur.
- **SQL pur lancé par Python** plutôt que dbt : plus lisible pour 140 clients. dbt est la suite logique en production.
- **Seuils dans une table de paramètres** : modifiables sans toucher à la logique.
- **Graine aléatoire fixe** pour les données synthétiques : résultats reproductibles.

## Limites
- 140 clients : les pourcentages bougent beaucoup avec peu de clients.
- Les données synthétiques ne servent qu'à la démonstration. 9 des 22 clients à risque en dépendent.
- Le score de risque est une règle métier simple, pas un modèle statistique.
- Pas de vrai historique de soldes ni de date de départ client.

## Pistes pour la suite
- Passer le modèle sous dbt avec tests et documentation générés.
- Remplacer le score par un modèle de prévision de départ, quand on aura la date de clôture.
- Brancher de vraies données d'usage de l'appli.
- Ajouter un assistant IA qui interroge la table customer_360 (partie optionnelle du brief, non réalisée).
