"""
Construit toutes les tables du modèle dans customer360.duckdb en exécutant, dans l'ordre,
les fichiers SQL du dossier models/ (01 staging, 02 marts, 03 customer_360, 04 contrôles).

Usage : python scripts/build_model.py
"""
import pathlib
import duckdb

DB = "customer360.duckdb"

con = duckdb.connect(DB)

for path in sorted(pathlib.Path("models").glob("0*.sql")):
    requetes = [s.strip() for s in path.read_text(encoding="utf-8").split(";") if s.strip()]
    for requete in requetes:
        resultat = con.execute(requete)
        if path.name.startswith("04"):          # le fichier de contrôles renvoie un tableau
            print(resultat.df().to_string(index=False))
    print(f"OK  {path.name}")

con.close()
