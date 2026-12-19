"""
Synthetic (made-up) data to complete the starter data set.

Two tables are created (schema raw):
  - app_sessions      : number of app sessions, per customer and per month
  - customer_feedback : satisfaction scores (0-10) with a free comment

They are made from the real data (active app, digital transactions,
complaints, negative contacts) so that they stay realistic. Fixed seed: we always
get exactly the same rows.
"""
import numpy as np
import pandas as pd
import duckdb

EXCEL = "data/Analytics engineer challenge - starter_dataset.xlsx"
DB = "customer360.duckdb"
AS_OF = pd.Timestamp("2025-12-31")


# --- 1. App sessions -------------------------------------------------
def make_app_sessions(customers, transactions, rng):
    digital = transactions[transactions.channel_id.isin(["CH03", "CH04"])].copy()
    digital["month_start"] = digital.txn_datetime.dt.to_period("M").dt.to_timestamp()
    digital_by_month = digital.groupby(["customer_id", "month_start"]).size()

    months = pd.date_range("2025-07-01", "2025-12-01", freq="MS")
    rows = []
    for c in customers.itertuples():
        for m in months:
            if not c.mobile_app_active:
                sessions = 0                      # no app, no session
            else:
                n_digital = digital_by_month.get((c.customer_id, m), 0)
                sessions = rng.poisson(3 + 2.5 * n_digital)
            rows.append((c.customer_id, m.date(), int(sessions)))
    return pd.DataFrame(rows, columns=["customer_id", "month_start", "sessions"])


# --- 2. Customer feedback ---------------------------------------------------------
COMMENTS = {
    "ATM issue": [
        "The ATM kept my card and nobody called me back for two days.",
        "The ATM in my area is often broken. It is annoying.",
        "I withdrew money and the amount was taken, but no cash came out.",
    ],
    "Transfer delay": [
        "My transfer arrived three days late. I missed a payment.",
        "I cannot find where my transfer went. The app shows nothing.",
        "Transfers are too slow compared to mobile money.",
    ],
    "Mobile app issue": [
        "The app crashes as soon as I log in. I have to go to the branch.",
        "I cannot activate my account in the app. The SMS code never comes.",
        "The app is slow and logs me out by itself.",
    ],
    "Fee complaint": [
        "I was charged fees that I do not understand. Nobody explains.",
        "The account fees are too high for what I use.",
        "Nobody told me before the fees changed.",
    ],
    "Card dispute": [
        "A payment that I did not make appears on my card. I want a refund.",
        "My card was blocked for no reason while I was traveling.",
        "The dispute on my card has lasted for weeks with no answer.",
    ],
    "Transaction failure": [
        "My payment failed but the money left my account anyway.",
        "Several payments were refused even though I had enough money.",
        "A transaction failed and nobody can tell me why.",
    ],
    "Service quality": [
        "I waited more than one hour at the branch for simple information.",
        "The advisor did not call me back as promised.",
        "Cold welcome. I was sent from one desk to another.",
    ],
}
POSITIVE = [
    "The advisor listened to me and my case was handled fast.",
    "The app is practical. I do almost everything from my phone.",
    "Nothing to say, everything works well.",
    "Good welcome at the branch, thank you to the team.",
]
RESOLVED = [
    "My problem was finally solved, thank you for the follow-up.",
    "After my complaint, the service was fast.",
]
NEUTRAL = [
    "The service is okay, nothing more.",
    "It is fine, but I would like more offers that fit my profile.",
    "No special problem for now.",
]


def make_feedback(customers, complaints, interactions, rng):
    first_complaint = complaints.sort_values("opened_date").groupby("customer_id").first()
    open_complaint = set(complaints[complaints.status == "Open"].customer_id)
    negative_inter = interactions[interactions.sentiment == "Negative"].groupby("customer_id").size()

    rows = []
    for c in customers.itertuples():
        has_complaint = c.customer_id in first_complaint.index
        if not has_complaint and rng.random() > 0.35:
            continue                                   # not everyone answers

        # base score: mostly passives and promoters
        score = rng.choice([4, 6, 7, 8, 9, 10], p=[0.08, 0.17, 0.2, 0.2, 0.2, 0.15])
        if c.customer_id in open_complaint:
            score -= 3
        if negative_inter.get(c.customer_id, 0) >= 1:
            score -= 1
        score = int(min(10, max(0, score)))

        if has_complaint:
            cp = first_complaint.loc[c.customer_id]
            date = min(cp.opened_date + pd.Timedelta(days=int(rng.integers(3, 30))), AS_OF)
            theme = cp.category
            comment = str(rng.choice(COMMENTS[theme]) if score <= 7 else rng.choice(RESOLVED))
        else:
            date = AS_OF - pd.Timedelta(days=int(rng.integers(0, 180)))
            if score <= 6:
                theme = str(rng.choice(list(COMMENTS)))
                comment = str(rng.choice(COMMENTS[theme]))
            else:
                theme = "General"
                comment = str(rng.choice(POSITIVE if score >= 9 else NEUTRAL))
        channel = str(rng.choice(["SMS", "Mobile App", "Branch"], p=[0.45, 0.35, 0.2]))
        rows.append((c.customer_id, date.date(), channel, score, theme, comment))

    df = pd.DataFrame(rows, columns=["customer_id", "feedback_date", "channel", "nps_score", "theme", "feedback_text"])
    df.insert(0, "feedback_id", ["FB%04d" % i for i in range(1, len(df) + 1)])
    return df


def build_frames(sheets, seed=42):
    rng = np.random.default_rng(seed)
    sessions = make_app_sessions(sheets["Customers"], sheets["Transactions"], rng)
    feedback = make_feedback(sheets["Customers"], sheets["Complaints"], sheets["Interactions"], rng)
    return sessions, feedback


if __name__ == "__main__":
    sheets = pd.read_excel(EXCEL, sheet_name=None)
    sessions, feedback = build_frames(sheets)

    sessions.to_csv("data/synthetic_app_sessions.csv", index=False)
    feedback.to_csv("data/synthetic_customer_feedback.csv", index=False)

    con = duckdb.connect(DB)
    con.execute("CREATE SCHEMA IF NOT EXISTS raw")
    for name, df in [("app_sessions", sessions), ("customer_feedback", feedback)]:
        con.register("df_view", df)
        con.execute(f"CREATE OR REPLACE TABLE raw.{name} AS SELECT * FROM df_view")
        print(name, len(df))