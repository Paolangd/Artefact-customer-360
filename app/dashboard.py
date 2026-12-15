"""
Dashboard Customer 360 - dataBank CI
Lancer avec :  streamlit run app/dashboard.py
"""
import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st

DB = "customer360.duckdb"
BLEU, ORANGE, GRIS = "#1F3A5F", "#D9822B", "#8A94A6"
px.defaults.color_discrete_sequence = [BLEU, ORANGE, "#3E9B54", GRIS, "#7B5EA7"]

st.set_page_config(page_title="dataBank CI - Customer 360", layout="wide")


# --- Chargement des données ----------------------------------------------------------
@st.cache_data
def charger(requete):
    con = duckdb.connect(DB, read_only=True)
    df = con.sql(requete).df()
    con.close()
    return df


c = charger("SELECT * FROM marts.customer_360")
tx = charger("SELECT customer_id, txn_month, channel_group, amount_xof FROM marts.fct_transactions")
tx_detail = charger("SELECT customer_id, txn_date, txn_type, channel_name, amount_xof, direction FROM marts.fct_transactions")
interactions = charger("SELECT * FROM marts.fct_interactions")
plaintes = charger("SELECT * FROM marts.fct_complaints")
offres = charger("SELECT * FROM marts.fct_offers")
credits = charger("SELECT * FROM marts.fct_loans")
cartes = charger("SELECT * FROM marts.fct_cards")
comptes = charger("SELECT * FROM marts.fct_accounts")
stats_offres = charger("SELECT * FROM marts.offer_stats")


def millions(x):
    return f"{x / 1_000_000:,.1f} M".replace(",", " ")


def oui_non(serie):
    return serie.map({True: "Oui", False: "Non", 1: "Oui", 0: "Non"})


# --- Barre latérale : navigation et filtres ---------------------------------------------
st.sidebar.title("Customer 360")
st.sidebar.caption("dataBank CI - données au 31/12/2025")
page = st.sidebar.radio(
    "Vue",
    ["Portefeuille", "Engagement", "Rétention et risque", "Ventes croisées", "Fiche client 360", "Recommandations"],
)
segments = st.sidebar.multiselect("Segment", sorted(c.segment.unique()), default=sorted(c.segment.unique()))
villes = st.sidebar.multiselect("Ville", sorted(c.city.unique()), default=sorted(c.city.unique()))

cf = c[c.segment.isin(segments) & c.city.isin(villes)]      # clients filtrés
ids = set(cf.customer_id)
if cf.empty:
    st.warning("Aucun client avec ces filtres.")
    st.stop()


# --- 1. Portefeuille ------------------------------------------------------------------------
if page == "Portefeuille":
    st.title("Portefeuille clients")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Clients", len(cf))
    k2.metric("Clients actifs (90 j)", f"{cf.is_active.mean():.0%}")
    k3.metric("Produits par client", f"{cf.nb_products.mean():.1f}")
    k4.metric("Encours total (soldes)", millions(cf.total_balance_xof.sum()))

    g1, g2 = st.columns(2)
    par_segment = cf.groupby("segment").agg(clients=("customer_id", "count"), encours=("total_balance_xof", "sum")).reset_index()
    g1.plotly_chart(px.bar(par_segment, x="segment", y="clients", text_auto=True, title="Clients par segment"))
    g2.plotly_chart(px.bar(par_segment, x="segment", y="encours", title="Encours par segment (XOF)"))

    g3, g4 = st.columns(2)
    produits = cf.groupby("segment")[["nb_accounts", "nb_cards", "nb_loans"]].mean().reset_index()
    produits = produits.melt(id_vars="segment", var_name="produit", value_name="moyenne par client")
    produits["produit"] = produits["produit"].map({"nb_accounts": "Comptes", "nb_cards": "Cartes", "nb_loans": "Crédits"})
    g3.plotly_chart(px.bar(produits, x="segment", y="moyenne par client", color="produit", barmode="group", title="Produits détenus par client"))
    actifs = cf.is_active.map({True: "Actif", False: "Inactif"}).value_counts().reset_index()
    actifs.columns = ["statut", "clients"]
    g4.plotly_chart(px.pie(actifs, names="statut", values="clients", hole=0.5, title="Actifs / inactifs"))

    g5, g6 = st.columns(2)
    agences = cf.groupby("branch_name").size().reset_index(name="clients").sort_values("clients")
    g5.plotly_chart(px.bar(agences, x="clients", y="branch_name", orientation="h", title="Clients par agence"))
    canaux = cf.groupby("preferred_channel").size().reset_index(name="clients")
    g6.plotly_chart(px.bar(canaux, x="preferred_channel", y="clients", title="Canal préféré"))


# --- 2. Engagement --------------------------------------------------------------------------------
elif page == "Engagement":
    st.title("Engagement")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Accès digital (appli ou web)", f"{cf.has_digital_access.mean():.0%}")
    k2.metric("Digitalement engagés", f"{cf.is_digitally_engaged.mean():.0%}")
    k3.metric("Salariés digitalement dormants", int(cf.is_digitally_dormant_salary.sum()))
    k4.metric("Sessions appli (90 j) par client", f"{cf.app_sessions_90d.mean():.0f}")

    t = tx[tx.customer_id.isin(ids)].groupby(["txn_month", "channel_group"]).size().reset_index(name="operations")
    st.plotly_chart(px.line(t, x="txn_month", y="operations", color="channel_group", title="Opérations par mois et par type de canal"))

    g1, g2 = st.columns(2)
    g1.plotly_chart(px.histogram(cf, x="days_since_last_txn", nbins=20, title="Jours depuis la dernière opération"))
    evolution = pd.DataFrame({
        "période": ["90 jours précédents", "90 derniers jours"],
        "opérations": [cf.nb_txn_prev_90d.sum(), cf.nb_txn_90d.sum()],
    })
    g2.plotly_chart(px.bar(evolution, x="période", y="opérations", text_auto=True, title="Opérations : récent vs période précédente"))

    i = interactions[interactions.customer_id.isin(ids)]
    g3, g4 = st.columns(2)
    sentiment = i.groupby(["topic", "sentiment"]).size().reset_index(name="contacts")
    g3.plotly_chart(px.bar(sentiment, x="contacts", y="topic", color="sentiment", orientation="h", title="Contacts service client par sujet"))
    resolu = i.resolved_flag.map({True: "Résolu", False: "Non résolu"}).value_counts().reset_index()
    resolu.columns = ["statut", "contacts"]
    g4.plotly_chart(px.pie(resolu, names="statut", values="contacts", hole=0.5, title="Contacts résolus"))


# --- 3. Rétention et risque -----------------------------------------------------------------------
elif page == "Rétention et risque":
    st.title("Rétention et risque")
    a_risque = cf[cf.risk_level == "À risque"]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Clients à risque", len(a_risque))
    k2.metric("Clients à surveiller", int((cf.risk_level == "À surveiller").sum()))
    k3.metric("Clients de valeur à risque", int(cf.is_high_value_at_risk.sum()))
    k4.metric("Encours des clients à risque", millions(a_risque.total_balance_xof.sum()))
    st.caption("Score de risque = somme de points : inactif 2, activité en baisse 2, plainte ouverte 2, "
               "contacts négatifs 1, retard de paiement 1, compte dormant 1, plainte grave 1, détracteur 1. "
               "À risque : 3 points ou plus. À surveiller : 2 points.")

    g1, g2 = st.columns(2)
    niveaux = cf.groupby(["segment", "risk_level"]).size().reset_index(name="clients")
    g1.plotly_chart(px.bar(niveaux, x="segment", y="clients", color="risk_level", title="Niveau de risque par segment"))
    classes = cf.business_class.fillna("Aucune").value_counts().reset_index()
    classes.columns = ["classe", "clients"]
    g2.plotly_chart(px.bar(classes, x="clients", y="classe", orientation="h", title="Classes de clients déduites"))

    st.subheader("Clients à suivre en priorité (explication de chaque alerte)")
    liste = cf[cf.risk_level != "Stable"].sort_values(["risk_score", "total_balance_xof"], ascending=False)
    st.dataframe(
        liste[["customer_id", "full_name", "segment", "total_balance_xof", "risk_score", "risk_level", "risk_reasons", "next_best_action"]],
        hide_index=True,
    )

    p = plaintes[plaintes.customer_id.isin(ids)]
    g3, g4 = st.columns(2)
    g3.plotly_chart(px.bar(p.groupby(["category", "severity"]).size().reset_index(name="plaintes"),
                           x="plaintes", y="category", color="severity", orientation="h", title="Plaintes par catégorie et gravité"))
    cr = credits[credits.customer_id.isin(ids) & (credits.is_delinquent == True)]
    g4.subheader("Crédits en retard")
    g4.dataframe(cr[["loan_id", "customer_id", "loan_type", "days_past_due", "status", "outstanding_balance_xof"]], hide_index=True)


# --- 4. Ventes croisées ---------------------------------------------------------------------------------
elif page == "Ventes croisées":
    st.title("Ventes croisées et montée en gamme")
    elig = cf[cf.is_cross_sell_eligible]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Clients éligibles", len(elig))
    k2.metric("Sans carte utilisable", int((cf.nb_usable_cards == 0).sum()))
    k3.metric("Sans compte épargne", int((cf.nb_savings_accounts == 0).sum()))
    k4.metric("Valeur attendue (XOF)", f"{elig.nbo_expected_value_xof.sum():,.0f}".replace(",", " "))
    st.caption("Valeur attendue = taux de conversion historique du type d'offre x valeur moyenne attendue de l'offre.")

    g1, g2 = st.columns(2)
    actions = cf.next_best_action.value_counts().reset_index()
    actions.columns = ["action", "clients"]
    g1.plotly_chart(px.bar(actions, x="clients", y="action", orientation="h", title="Meilleure action par client"))
    conv = stats_offres.copy()
    conv["taux de conversion"] = conv.conversion_rate
    g2.plotly_chart(px.bar(conv, x="offer_type", y="taux de conversion", text_auto=".0%", title="Conversion historique par type d'offre"))

    o = offres[offres.customer_id.isin(ids)]
    par_canal = o.groupby("channel").agg(offres=("offer_id", "count"), acceptees=("accepted_flag", "sum")).reset_index()
    par_canal["taux de conversion"] = par_canal.acceptees / par_canal.offres
    st.plotly_chart(px.bar(par_canal, x="channel", y="taux de conversion", text_auto=".0%", title="Conversion par canal d'envoi"))

    st.subheader("Clients éligibles, classés par valeur attendue")
    st.dataframe(
        elig.sort_values("nbo_expected_value_xof", ascending=False)[
            ["customer_id", "full_name", "segment", "next_best_action", "next_best_action_reason", "nbo_expected_value_xof"]],
        hide_index=True,
    )


# --- 5. Fiche client 360 -------------------------------------------------------------------------------------
elif page == "Fiche client 360":
    st.title("Fiche client 360")
    choix = st.selectbox("Client", sorted(cf.customer_id))
    cl = cf[cf.customer_id == choix].iloc[0]

    st.subheader(f"{cl.full_name} ({cl.customer_id})")
    st.caption(f"{cl.segment} - {cl.age} ans - {cl.occupation} - {cl.city} - agence {cl.branch_name}")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Solde total", millions(cl.total_balance_xof))
    k2.metric("Produits", int(cl.nb_products))
    k3.metric("Opérations (90 j)", int(cl.nb_txn_90d))
    k4.metric("Dernière opération", f"il y a {int(cl.days_since_last_txn)} j")

    if cl.risk_level != "Stable":
        st.warning(f"{cl.risk_level} (score {int(cl.risk_score)}) : {cl.risk_reasons}")
    else:
        st.success("Client stable : aucune alerte.")
    st.info(f"Action recommandée : {cl.next_best_action}. {cl.next_best_action_reason}.")

    t1, t2, t3, t4, t5 = st.tabs(["Produits", "Activité récente", "Contacts", "Plaintes", "Offres"])
    with t1:
        st.write("Comptes")
        st.dataframe(comptes[comptes.customer_id == choix][["account_id", "account_type", "status", "current_balance_xof", "salary_domiciled_flag"]], hide_index=True)
        st.write("Cartes")
        st.dataframe(cartes[cartes.customer_id == choix][["card_id", "card_type", "card_tier", "status", "is_usable"]], hide_index=True)
        st.write("Crédits")
        st.dataframe(credits[credits.customer_id == choix][["loan_id", "loan_type", "outstanding_balance_xof", "days_past_due", "status"]], hide_index=True)
    with t2:
        st.dataframe(tx_detail[tx_detail.customer_id == choix].sort_values("txn_date", ascending=False).head(15), hide_index=True)
    with t3:
        st.dataframe(interactions[interactions.customer_id == choix].sort_values("interaction_date", ascending=False)[
            ["interaction_date", "channel", "topic", "sentiment", "resolved_flag"]], hide_index=True)
    with t4:
        st.dataframe(plaintes[plaintes.customer_id == choix][["opened_date", "category", "severity", "status", "root_cause"]], hide_index=True)
    with t5:
        st.dataframe(offres[offres.customer_id == choix][["offer_date", "offer_type", "channel", "accepted_flag", "expected_value_xof"]], hide_index=True)


# --- 6. Recommandations -----------------------------------------------------------------------------------------
else:
    st.title("Recommandations pour la direction")
    hv = c[c.is_high_value_at_risk]
    repare = c[c.next_best_action == "Traiter la plainte ou l'impayé"]
    activation = c[c.next_best_action == "Activation digitale"]
    elig = c[c.is_cross_sell_eligible]
    sans_accord = c[~c.marketing_opt_in]
    o = offres
    gaspillees = int(o.dq_activation_already_active.sum())
    conv_appli = o[o.channel == "Mobile App"].accepted_flag.mean()
    conv_autres = o[o.channel != "Mobile App"].accepted_flag.mean()

    st.markdown(f"""
**1. Appeler les {len(hv)} clients de valeur à risque cette semaine.**
Ils pèsent {millions(hv.total_balance_xof.sum())} XOF, soit {hv.total_balance_xof.sum() / c.total_balance_xof.sum():.0%} des soldes de la banque.
Un conseiller doit les contacter : c'est le plus gros risque financier du portefeuille.

**2. Réparer avant de vendre : {len(repare)} clients ont une plainte ouverte ou un crédit en retard.**
On ne leur envoie aucune offre commerciale tant que le problème n'est pas réglé. Suivre le délai de clôture des plaintes.

**3. Cibler l'activation digitale sur les {len(activation)} salariés peu digitaux, et par un autre canal que l'appli.**
{gaspillees} offres d'activation digitale sur {int((o.offer_type == 'Digital activation').sum())} ont été envoyées à des clients qui avaient déjà l'appli.
Les offres envoyées par l'appli convertissent à {conv_appli:.0%}, contre {conv_autres:.0%} pour les autres canaux (agence, SMS, centre d'appels).

**4. Lancer les ventes croisées sur les {len(elig)} clients éligibles, en commençant par les cartes.**
Valeur attendue : {elig.nbo_expected_value_xof.sum():,.0f} XOF. On suit la conversion par type d'offre.

**5. Respecter le consentement marketing : {len(sans_accord)} clients ne l'ont pas donné.**
Aucune offre commerciale pour eux. Les offres déjà envoyées à des clients sans accord doivent être auditées.

**6. Combler les manques de données avant d'aller plus loin.**
Historique des soldes, connexions réelles à l'appli, vrais motifs de départ, coût des offres, satisfaction mesurée.
""".replace(",", " "))
