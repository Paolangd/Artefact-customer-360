"""Petit outil : lance une requête SQL sur la base et affiche le résultat.
Usage : python scripts/q.py "SELECT COUNT(*) FROM raw.customers"
"""
import sys
import duckdb

con = duckdb.connect("customer360.duckdb", read_only=True)
print(con.sql(sys.argv[1]).df().to_string(index=False))
