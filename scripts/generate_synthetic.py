"""
Données synthétiques pour compléter le jeu de départ.

Deux tables sont créées (schéma raw) :
  - app_sessions      : nombre de sessions sur l'appli, par client et par mois
  - customer_feedback : notes de satisfaction (0-10) avec un commentaire libre

Elles sont fabriquées à partir des vraies données (appli active, opérations digitales,
plaintes, interactions négatives) pour rester cohérentes. Graine fixe : on obtient
toujours exactement les mêmes lignes.
"""
import numpy as np
import pandas as pd
import duckdb

EXCEL = "data/Analytics engineer challenge - starter_dataset.xlsx"
DB = "customer360.duckdb"
AS_OF = pd.Timestamp("2025-12-31")


# --- 1. Sessions sur l'appli -------------------------------------------------
def make_app_sessions(customers, transactions, rng):
    digital = transactions[transactions.channel_id.isin(["CH03", "CH04"])].copy()
    digital["month_start"] = digital.txn_datetime.dt.to_period("M").dt.to_timestamp()
    digital_by_month = digital.groupby(["customer_id", "month_start"]).size()

    months = pd.date_range("2025-07-01", "2025-12-01", freq="MS")
    rows = []
    for c in customers.itertuples():
        for m in months:
            if not c.mobile_app_active:
                sessions = 0                      # pas d'appli, pas de session
            else:
                n_digital = digital_by_month.get((c.customer_id, m), 0)
                sessions = rng.poisson(3 + 2.5 * n_digital)
            rows.append((c.customer_id, m.date(), int(sessions)))
    return pd.DataFrame(rows, columns=["customer_id", "month_start", "sessions"])


# --- 2. Avis clients ---------------------------------------------------------
COMMENTS = {
    "ATM issue": [
        "Le distributeur a avalé ma carte et personne ne m'a rappelé avant deux jours.",
        "Le GAB de mon quartier est souvent en panne, c'est pénible.",
        "J'ai retiré de l'argent et le montant a été débité sans que les billets sortent.",
    ],
    "Transfer delay": [
        "Mon virement est arrivé avec trois jours de retard, j'ai raté un paiement.",
        "Je n'arrive pas à savoir où est passé mon virement, l'appli ne montre rien.",
        "Les virements sont trop lents par rapport au mobile money.",
    ],
    "Mobile app issue": [
        "L'appli plante dès que je me connecte, je dois passer en agence.",
        "Impossible d'activer mon compte sur l'appli, le code SMS n'arrive jamais.",
        "L'appli est lente et se déconnecte toute seule.",
    ],
    "Fee complaint": [
        "On m'a prélevé des frais que je ne comprends pas, personne n'explique.",
        "Les frais de tenue de compte sont trop élevés pour ce que j'utilise.",
        "Je n'ai pas été prévenu avant le changement des frais.",
    ],
    "Card dispute": [
        "Une dépense que je n'ai pas faite apparaît sur ma carte, je veux être remboursé.",
        "Ma carte a été bloquée sans raison alors que je voyageais.",
        "Le litige sur ma carte dure depuis des semaines sans réponse.",
    ],
    "Transaction failure": [
        "Mon paiement a échoué mais l'argent est parti quand même.",
        "Plusieurs paiements refusés alors que j'avais le solde.",
        "Une opération en échec et personne ne sait me dire pourquoi.",
    ],
    "Service quality": [
        "J'ai attendu plus d'une heure en agence pour un simple renseignement.",
        "Le conseiller ne m'a pas rappelé comme promis.",
        "Accueil froid, on m'a renvoyé de guichet en guichet.",
    ],
}
POSITIVE = [
    "Conseiller à l'écoute, mon dossier a été traité rapidement.",
    "L'appli est pratique, je fais presque tout depuis mon téléphone.",
    "Rien à dire, tout fonctionne bien.",
    "Bon accueil en agence, merci à l'équipe.",
]
RESOLVED = [
    "Mon problème a fini par être réglé, merci pour le suivi.",
    "Après ma réclamation, le service a été réactif.",
]
NEUTRAL = [
    "Service correct, sans plus.",
    "Ça va, mais j'aimerais plus d'offres adaptées à mon profil.",
    "Pas de souci particulier pour le moment.",
]


def make_feedback(customers, complaints, interactions, rng):
    first_complaint = complaints.sort_values("opened_date").groupby("customer_id").first()
    open_complaint = set(complaints[complaints.status == "Open"].customer_id)
    negative_inter = interactions[interactions.sentiment == "Negative"].groupby("customer_id").size()

    rows = []
    for c in customers.itertuples():
        has_complaint = c.customer_id in first_complaint.index
        if not has_complaint and rng.random() > 0.35:
            continue                                   # tout le monde ne répond pas

        # note de base : majorité de passifs et promoteurs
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
