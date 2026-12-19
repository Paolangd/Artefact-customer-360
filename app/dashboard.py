"""
Customer 360 dashboard - dataBank CI
Run with:  streamlit run app/dashboard.py
"""
import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st

DB = "customer360.duckdb"
BLUE, ORANGE, GREY = "#1F3A5F", "#D9822B", "#8A94A6"
px.defaults.color_discrete_sequence = [BLUE, ORANGE, "#3E9B54", GREY, "#7B5EA7"]

st.set_page_config(page_title="dataBank CI - Customer 360", layout="wide")


# --- Load the data ---------------------------------------------------------------------
@st.cache_data
def load(query):
    con = duckdb.connect(DB, read_only=True)
    df = con.sql(query).df()
    con.close()
    return df


c = load("SELECT * FROM marts.customer_360")
tx = load("SELECT customer_id, txn_month, channel_group, amount_xof FROM marts.fct_transactions")
tx_detail = load("SELECT customer_id, txn_date, txn_type, channel_name, amount_xof, direction FROM marts.fct_transactions")
interactions = load("SELECT * FROM marts.fct_interactions")
complaints = load("SELECT * FROM marts.fct_complaints")
offers = load("SELECT * FROM marts.fct_offers")
loans = load("SELECT * FROM marts.fct_loans")
cards = load("SELECT * FROM marts.fct_cards")
accounts = load("SELECT * FROM marts.fct_accounts")
offer_stats = load("SELECT * FROM marts.offer_stats")


def millions(x):
    return f"{x / 1_000_000:,.1f} M".replace(",", " ")


# --- Sidebar: navigation and filters -----------------------------------------------------
st.sidebar.title("Customer 360")
st.sidebar.caption("dataBank CI - data as of 31 Dec 2025")
page = st.sidebar.radio(
    "View",
    ["Portfolio", "Engagement", "Retention and risk", "Cross-sell", "Customer 360 card", "Recommendations"],
)
segments = st.sidebar.multiselect("Segment", sorted(c.segment.unique()), default=sorted(c.segment.unique()))
cities = st.sidebar.multiselect("City", sorted(c.city.unique()), default=sorted(c.city.unique()))

cf = c[c.segment.isin(segments) & c.city.isin(cities)]      # filtered customers
ids = set(cf.customer_id)
if cf.empty:
    st.warning("No customer matches these filters.")
    st.stop()


# --- 1. Portfolio ------------------------------------------------------------------------
if page == "Portfolio":
    st.title("Customer portfolio")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Customers", len(cf))
    k2.metric("Active customers (90 days)", f"{cf.is_active.mean():.0%}")
    k3.metric("Products per customer", f"{cf.nb_products.mean():.1f}")
    k4.metric("Total balances", millions(cf.total_balance_xof.sum()))

    g1, g2 = st.columns(2)
    by_segment = cf.groupby("segment").agg(customers=("customer_id", "count"), balances=("total_balance_xof", "sum")).reset_index()
    g1.plotly_chart(px.bar(by_segment, x="segment", y="customers", text_auto=True, title="Customers by segment"))
    g2.plotly_chart(px.bar(by_segment, x="segment", y="balances", title="Balances by segment (XOF)"))

    g3, g4 = st.columns(2)
    products = cf.groupby("segment")[["nb_accounts", "nb_cards", "nb_loans"]].mean().reset_index()
    products = products.melt(id_vars="segment", var_name="product", value_name="average per customer")
    products["product"] = products["product"].map({"nb_accounts": "Accounts", "nb_cards": "Cards", "nb_loans": "Loans"})
    g3.plotly_chart(px.bar(products, x="segment", y="average per customer", color="product", barmode="group", title="Products per customer"))
    active = cf.is_active.map({True: "Active", False: "Inactive"}).value_counts().reset_index()
    active.columns = ["status", "customers"]
    g4.plotly_chart(px.pie(active, names="status", values="customers", hole=0.5, title="Active / inactive"))

    g5, g6 = st.columns(2)
    branches = cf.groupby("branch_name").size().reset_index(name="customers").sort_values("customers")
    g5.plotly_chart(px.bar(branches, x="customers", y="branch_name", orientation="h", title="Customers by branch"))
    channels = cf.groupby("preferred_channel").size().reset_index(name="customers")
    g6.plotly_chart(px.bar(channels, x="preferred_channel", y="customers", title="Preferred channel"))


# --- 2. Engagement -----------------------------------------------------------------------
elif page == "Engagement":
    st.title("Engagement")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Digital access (app or web)", f"{cf.has_digital_access.mean():.0%}")
    k2.metric("Digitally engaged", f"{cf.is_digitally_engaged.mean():.0%}")
    k3.metric("Salary customers not using digital", int(cf.is_digitally_dormant_salary.sum()))
    k4.metric("App sessions (90 days) per customer", f"{cf.app_sessions_90d.mean():.0f}")

    t = tx[tx.customer_id.isin(ids)].groupby(["txn_month", "channel_group"]).size().reset_index(name="transactions")
    st.plotly_chart(px.line(t, x="txn_month", y="transactions", color="channel_group", title="Transactions per month and channel type"))

    g1, g2 = st.columns(2)
    g1.plotly_chart(px.histogram(cf, x="days_since_last_txn", nbins=20, title="Days since the last transaction"))
    trend = pd.DataFrame({
        "period": ["Previous 90 days", "Last 90 days"],
        "transactions": [cf.nb_txn_prev_90d.sum(), cf.nb_txn_90d.sum()],
    })
    g2.plotly_chart(px.bar(trend, x="period", y="transactions", text_auto=True, title="Transactions: recent vs previous period"))

    i = interactions[interactions.customer_id.isin(ids)]
    g3, g4 = st.columns(2)
    sentiment = i.groupby(["topic", "sentiment"]).size().reset_index(name="contacts")
    g3.plotly_chart(px.bar(sentiment, x="contacts", y="topic", color="sentiment", orientation="h", title="Customer service contacts by topic"))
    resolved = i.resolved_flag.map({True: "Resolved", False: "Not resolved"}).value_counts().reset_index()
    resolved.columns = ["status", "contacts"]
    g4.plotly_chart(px.pie(resolved, names="status", values="contacts", hole=0.5, title="Resolved contacts"))


# --- 3. Retention and risk ---------------------------------------------------------------
elif page == "Retention and risk":
    st.title("Retention and risk")
    at_risk = cf[cf.risk_level == "At risk"]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Customers at risk", len(at_risk))
    k2.metric("Customers on the watch list", int((cf.risk_level == "Watch").sum()))
    k3.metric("High-value customers at risk", int(cf.is_high_value_at_risk.sum()))
    k4.metric("Balances of customers at risk", millions(at_risk.total_balance_xof.sum()))
    st.caption("Risk score = sum of points: no transaction for 45 days 2, falling activity 2, open complaint 2, "
               "bad contacts 1, late payment 1, dormant account 1, serious complaint 1, unhappy customer 1. "
               "At risk: 3 points or more. Watch: 2 points.")

    g1, g2 = st.columns(2)
    levels = cf.groupby(["segment", "risk_level"]).size().reset_index(name="customers")
    g1.plotly_chart(px.bar(levels, x="segment", y="customers", color="risk_level", title="Risk level by segment"))
    groups = cf.business_class.fillna("None").value_counts().reset_index()
    groups.columns = ["group", "customers"]
    g2.plotly_chart(px.bar(groups, x="customers", y="group", orientation="h", title="Customer groups"))

    st.subheader("Customers to follow first (with the reason for each alert)")
    watch_list = cf[cf.risk_level != "Stable"].sort_values(["risk_score", "total_balance_xof"], ascending=False)
    st.dataframe(
        watch_list[["customer_id", "full_name", "segment", "total_balance_xof", "risk_score", "risk_level", "risk_reasons", "next_best_action"]],
        hide_index=True,
    )

    p = complaints[complaints.customer_id.isin(ids)]
    g3, g4 = st.columns(2)
    g3.plotly_chart(px.bar(p.groupby(["category", "severity"]).size().reset_index(name="complaints"),
                           x="complaints", y="category", color="severity", orientation="h", title="Complaints by category and severity"))
    late = loans[loans.customer_id.isin(ids) & (loans.is_delinquent == True)]
    g4.subheader("Late loans")
    g4.dataframe(late[["loan_id", "customer_id", "loan_type", "days_past_due", "status", "outstanding_balance_xof"]], hide_index=True)


# --- 4. Cross-sell -----------------------------------------------------------------------
elif page == "Cross-sell":
    st.title("Cross-sell and upsell")
    elig = cf[cf.is_cross_sell_eligible]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Eligible customers", len(elig))
    k2.metric("Without a usable card", int((cf.nb_usable_cards == 0).sum()))
    k3.metric("Without a savings account", int((cf.nb_savings_accounts == 0).sum()))
    k4.metric("Expected value (XOF)", f"{elig.nbo_expected_value_xof.sum():,.0f}".replace(",", " "))
    st.caption("Expected value = past conversion rate of the offer type x average expected value of the offer.")

    g1, g2 = st.columns(2)
    actions = cf.next_best_action.value_counts().reset_index()
    actions.columns = ["action", "customers"]
    g1.plotly_chart(px.bar(actions, x="customers", y="action", orientation="h", title="Best action per customer"))
    conv = offer_stats.copy()
    conv["conversion rate"] = conv.conversion_rate
    g2.plotly_chart(px.bar(conv, x="offer_type", y="conversion rate", text_auto=".0%", title="Past conversion by offer type"))

    o = offers[offers.customer_id.isin(ids)]
    by_channel = o.groupby("channel").agg(offers=("offer_id", "count"), accepted=("accepted_flag", "sum")).reset_index()
    by_channel["conversion rate"] = by_channel.accepted / by_channel.offers
    st.plotly_chart(px.bar(by_channel, x="channel", y="conversion rate", text_auto=".0%", title="Conversion by sending channel"))

    st.subheader("Eligible customers, sorted by expected value")
    st.dataframe(
        elig.sort_values("nbo_expected_value_xof", ascending=False)[
            ["customer_id", "full_name", "segment", "next_best_action", "next_best_action_reason", "nbo_expected_value_xof"]],
        hide_index=True,
    )


# --- 5. Customer 360 card ----------------------------------------------------------------
elif page == "Customer 360 card":
    st.title("Customer 360 card")
    choice = st.selectbox("Customer", sorted(cf.customer_id))
    cl = cf[cf.customer_id == choice].iloc[0]

    st.subheader(f"{cl.full_name} ({cl.customer_id})")
    st.caption(f"{cl.segment} - {cl.age} years old - {cl.occupation} - {cl.city} - branch {cl.branch_name}")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total balance", millions(cl.total_balance_xof))
    k2.metric("Products", int(cl.nb_products))
    k3.metric("Transactions (90 days)", int(cl.nb_txn_90d))
    k4.metric("Last transaction", f"{int(cl.days_since_last_txn)} days ago")

    if cl.risk_level != "Stable":
        st.warning(f"{cl.risk_level} (score {int(cl.risk_score)}): {cl.risk_reasons}")
    else:
        st.success("Stable customer: no alert.")
    st.info(f"Recommended action: {cl.next_best_action}. {cl.next_best_action_reason}.")

    t1, t2, t3, t4, t5 = st.tabs(["Products", "Recent activity", "Contacts", "Complaints", "Offers"])
    with t1:
        st.write("Accounts")
        st.dataframe(accounts[accounts.customer_id == choice][["account_id", "account_type", "status", "current_balance_xof", "salary_domiciled_flag"]], hide_index=True)
        st.write("Cards")
        st.dataframe(cards[cards.customer_id == choice][["card_id", "card_type", "card_tier", "status", "is_usable"]], hide_index=True)
        st.write("Loans")
        st.dataframe(loans[loans.customer_id == choice][["loan_id", "loan_type", "outstanding_balance_xof", "days_past_due", "status"]], hide_index=True)
    with t2:
        st.dataframe(tx_detail[tx_detail.customer_id == choice].sort_values("txn_date", ascending=False).head(15), hide_index=True)
    with t3:
        st.dataframe(interactions[interactions.customer_id == choice].sort_values("interaction_date", ascending=False)[
            ["interaction_date", "channel", "topic", "sentiment", "resolved_flag"]], hide_index=True)
    with t4:
        st.dataframe(complaints[complaints.customer_id == choice][["opened_date", "category", "severity", "status", "root_cause"]], hide_index=True)
    with t5:
        st.dataframe(offers[offers.customer_id == choice][["offer_date", "offer_type", "channel", "accepted_flag", "expected_value_xof"]], hide_index=True)


# --- 6. Recommendations ------------------------------------------------------------------
else:
    hv = c[c.is_high_value_at_risk]
    fix = c[c.next_best_action == "Solve complaint or late payment"]
    activation = c[c.next_best_action == "Digital activation"]
    elig = c[c.is_cross_sell_eligible]
    no_consent = c[~c.marketing_opt_in]
    o = offers
    wasted = int(o.dq_activation_already_active.sum())
    nb_activation_offers = int((o.offer_type == "Digital activation").sum())
    conv_app = o[o.channel == "Mobile App"].accepted_flag.mean()
    conv_other = o[o.channel != "Mobile App"].accepted_flag.mean()
    value_text = f"{elig.nbo_expected_value_xof.sum():,.0f}".replace(",", " ")
    share = hv.total_balance_xof.sum() / c.total_balance_xof.sum()

    recos = [
        ("Call the high-value customers at risk",
         f"{len(hv)} customers hold {millions(hv.total_balance_xof.sum())} XOF. This is {share:.0%} of the bank's balances. "
         "An advisor should call them this week."),
        ("Fix problems before selling",
         f"{len(fix)} customers have an open complaint or a late loan. "
         "They should get no sales offer until the problem is solved."),
        ("Help customers start digital, but not only in the app",
         f"{len(activation)} salary customers rarely use digital. {wasted} of the {nb_activation_offers} digital activation offers "
         f"went to customers who already had the app. Offers in the app convert at {conv_app:.0%}. "
         f"Other channels convert at {conv_other:.0%}."),
        ("Start cross-selling with cards",
         f"{len(elig)} customers can get an offer. The expected value is {value_text} XOF."),
        ("Respect marketing consent",
         f"{len(no_consent)} customers did not give it. We should check the offers already sent to them."),
        ("Fill the data gaps",
         "We need balance history, real app use, the reason customers leave, the cost of offers and a real satisfaction score."),
    ]

    css = (
        "<style>"
        ".reco{max-width:720px;margin:0 auto;text-align:center;}"
        ".reco-title{font-size:2.2rem;font-weight:700;margin:0.5rem 0 0.3rem 0;}"
        ".reco-sub{opacity:0.7;margin-bottom:2rem;}"
        ".reco-card{padding:1.2rem 1.5rem;margin-bottom:1rem;border-radius:12px;"
        "border:1px solid rgba(128,128,128,0.25);}"
        ".reco-card h3{margin:0 0 0.4rem 0;font-size:1.2rem;color:" + BLUE + ";}"
        ".reco-card p{margin:0;font-size:1rem;line-height:1.6;}"
        "</style>"
    )
    cards = "".join(f"<div class='reco-card'><h3>{title}</h3><p>{text}</p></div>" for title, text in recos)
    html = (
        css
        + "<div class='reco'>"
        + "<div class='reco-title'>Recommendations for management</div>"
        + "<div class='reco-sub'>Six actions, from the most urgent to the least urgent.</div>"
        + cards
        + "</div>"
    )
    st.markdown(html, unsafe_allow_html=True)