"""
Builds all the tables of the model in customer360.duckdb. It runs, in order,
the SQL files in the models/ folder (01 staging, 02 marts, 03 customer_360, 04 checks).

Usage: python scripts/build_model.py
"""
import pathlib
import duckdb

DB = "customer360.duckdb"

con = duckdb.connect(DB)

for path in sorted(pathlib.Path("models").glob("0*.sql")):
    queries = [s.strip() for s in path.read_text(encoding="utf-8").split(";") if s.strip()]
    for query in queries:
        result = con.execute(query)
        if path.name.startswith("04"):          # the checks file returns a table
            print(result.df().to_string(index=False))
    print(f"OK  {path.name}")

con.close()