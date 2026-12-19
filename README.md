# Customer 360 for dataBank CI

This project is for the Artefact Analytics Engineer challenge. It puts the data of each bank customer in one place. It uses 10 tables from an Excel file. It has SQL code, automatic checks and a dashboard.

## What the project does
1. It loads the 10 Excel sheets into a DuckDB database. This is the raw layer.
2. It adds two made-up tables: app sessions and customer feedback. They are marked as made up.
3. It cleans the data (staging). Then it builds a star model (marts). Then it builds one table with one row per customer. This table is called `customer_360`.
4. It runs 8 automatic checks on the data.
5. It shows the results in a Streamlit dashboard with 6 pages.

## How to run it
```bash
conda activate artefact
python scripts/load_data.py
python scripts/generate_synthetic.py
python scripts/build_model.py
streamlit run app/dashboard.py
```

## Folders
- `data/`: the Excel file and the made-up CSV files
- `scripts/`: Python files to load the data, make the fake data and build the model
- `models/`: the SQL files (01 staging, 02 marts, 03 customer_360, 04 checks)
- `app/`: the dashboard
- `docs/`: the business context, data notes, model, recommendations, answers to the acceptance questions and screenshots
- `docs/: screenshots/`: screenshots of the 6 dashboard pages 

## Choices I made
- **DuckDB.** It is a small database on my computer. It is fast. It needs no server.
- **Simple SQL files run by Python, not dbt.** There are only 140 customers. Simple files are easier to read and explain. With real data, I would use dbt.
- **One table for the limits.** To change "90 days" to "60 days", I change one line.
- **Fixed random seed.** The made-up data is the same every time.

## Limits
- There are only 140 customers. So the percentages can change a lot.
- The made-up data is only for the demo. 9 of the 22 customers at risk depend on it.
- The risk score is a simple rule. It is not a machine learning model.
- We have no balance history. We also do not know when a customer left the bank.

## Next steps
- Move the model to dbt, with tests and documentation.
- Build a real churn model when we know the date a customer left.
- Use real app data.
- Add an AI assistant that answers questions from the `customer_360` table. This is the optional part of the brief. I did not do it.