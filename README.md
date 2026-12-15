# Customer 360: dataBank CI

This project was made for the Artefact Analytics Engineer challenge. It builds one view per customer from 10 bank tables (Excel). It has an SQL model, automatic checks and a dashboard.

## What the project does
1. Loads the 10 Excel sheets into a DuckDB database (raw layer).
2. Adds two synthetic tables (app sessions and satisfaction). They are clearly marked as made up.
3. Cleans the data (staging), builds a star model (marts) and one table per customer called `customer_360`.
4. Checks the data with 8 automatic tests.
5. Shows everything in a Streamlit dashboard with 6 pages.

## How to run it
```bash
conda activate artefact
python scripts/load_data.py
python scripts/generate_synthetic.py
python scripts/build_model.py
streamlit run app/dashboard.py
```

## Folders
- `data/`: the Excel file and the synthetic CSV files
- `scripts/`: loading, synthetic data, and model building
- `models/`: the SQL files (01 staging, 02 marts, 03 customer_360, 04 checks)
- `app/`: the dashboard
- `docs/`: business framing, data notes, model and definitions, recommendations, answers to the acceptance questions, screenshots

## Choices
- **DuckDB.** It is a local database. It is fast and needs no server.
- **Plain SQL run by Python, not dbt.** With 140 customers, simple SQL files are easier to read and to explain. dbt would be the next step in real life.
- **Limits in a parameter table.** To change "90 days" to "60 days", we change one line.
- **Fixed random seed.** The synthetic data is the same every time.

## Limits
- There are only 140 customers, so percentages move a lot.
- The synthetic data is only for the demo. 9 of the 22 customers at risk depend on it.
- The risk score is a simple rule. It is not a statistical model.
- There is no balance history and no date when a customer left.

## Next steps
- Move the model to dbt, with tests and documentation.
- Replace the score with a churn model, once we have the date a customer left.
- Use real app usage data.
- Add an AI assistant that can answer questions from the `customer_360` table (optional part of the brief, not done).
