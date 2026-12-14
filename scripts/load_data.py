import pandas as pd
import duckdb

EXCEL = "data/Analytics engineer challenge - starter_dataset.xlsx"

con = duckdb.connect("customer360.duckdb")
con.execute("CREATE SCHEMA IF NOT EXISTS raw")

sheets = pd.read_excel(EXCEL, sheet_name=None)

for name, df in sheets.items():
    if name == "README":
        continue
    con.register("df_view", df)
    con.execute(f"CREATE OR REPLACE TABLE raw.{name.lower()} AS SELECT * FROM df_view")
    print(name, len(df))