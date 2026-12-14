-- 01_staging.sql
-- Couche "staging" : on nettoie et on type les tables brutes (schéma raw).
-- Règle de la maison : on corrige quand c'est sûr, sinon on garde la valeur et on pose un drapeau dq_*.

CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS marts;

-- Tous les seuils métier au même endroit : on les change ici, tout le reste suit.
CREATE OR REPLACE TABLE staging.params AS
SELECT
    DATE '2025-12-31' AS as_of,          -- fin de l'historique des transactions
    90      AS active_window_days,       -- fenêtre "récent" (jours)
    45      AS inactive_days,            -- sans opération depuis plus de N jours = inactif
    CAST(0.5 AS DOUBLE) AS decline_ratio,            -- activité divisée par 2 = baisse
    CAST(0.8 AS DOUBLE) AS high_value_pct,           -- top 20 % des soldes
    3       AS risk_threshold,           -- score >= 3 : à risque
    2       AS watch_threshold,          -- score >= 2 : à surveiller
    300000  AS min_income_loan;          -- revenu mini pour proposer un crédit

CREATE OR REPLACE TABLE staging.stg_customers AS
SELECT
    c.customer_id,
    TRIM(c.full_name)                            AS full_name,
    c.gender,
    CAST(c.date_of_birth AS DATE)                AS date_of_birth,
    CAST(TRUNC(date_diff('day', CAST(c.date_of_birth AS DATE), p.as_of) / 365.25) AS INTEGER) AS age,
    c.city,
    c.district,
    c.occupation,
    c.segment,
    c.monthly_income_xof,
    CAST(c.onboarding_date AS DATE)              AS onboarding_date,
    date_diff('day', CAST(c.onboarding_date AS DATE), p.as_of) AS tenure_days,
    c.primary_branch_id,
    c.preferred_channel,
    c.mobile_app_active,
    c.internet_banking_active,
    c.mobile_money_linked,
    c.kyc_level,
    c.risk_band,
    c.marketing_opt_in,
    CAST(c.last_contact_date AS DATE)            AS last_contact_date,
    c.marital_status
FROM raw.customers c
CROSS JOIN staging.params p;

CREATE OR REPLACE TABLE staging.stg_accounts AS
SELECT
    a.account_id,
    a.customer_id,
    a.account_type,
    a.currency,
    CAST(a.open_date AS DATE) AS open_date,
    a.status,
    a.branch_id,
    a.avg_balance_90d_xof,
    a.current_balance_xof,
    a.salary_domiciled_flag,
    a.overdraft_limit_xof
FROM raw.accounts a;

CREATE OR REPLACE TABLE staging.stg_transactions AS
SELECT
    t.txn_id,
    t.account_id,
    t.customer_id,
    CAST(t.txn_datetime AS DATE) AS txn_date,
    t.txn_datetime,
    t.txn_type,
    t.channel_id,
    h.channel_name,
    h.channel_group,
    -- la catégorie marchand est aléatoire hors paiements (ex : salaire classé "Fuel") : on la garde seulement quand elle a un sens
    CASE WHEN t.txn_type IN ('card_purchase', 'bill_payment') THEN t.merchant_category END AS merchant_category,
    t.amount_xof,
    t.direction,
    CASE WHEN t.direction = 'IN' THEN t.amount_xof ELSE -t.amount_xof END AS signed_amount_xof,
    t.counterparty_type,
    t.city,
    t.is_international,
    t.is_disputed,
    (h.channel_group = 'Digital') AS is_digital
FROM raw.transactions t
LEFT JOIN raw.channels h ON h.channel_id = t.channel_id;

CREATE OR REPLACE TABLE staging.stg_loans AS
SELECT
    l.loan_id,
    l.customer_id,
    l.repayment_account_id,
    l.loan_type,
    CAST(l.origination_date AS DATE) AS origination_date,
    l.principal_xof,
    l.interest_rate_pct,
    l.term_months,
    l.monthly_installment_xof,
    l.outstanding_balance_xof,
    l.days_past_due,
    l.status,
    l.purpose,
    l.collateral_flag,
    CAST(l.next_due_date AS DATE) AS next_due_date,
    -- 6 crédits ont des jours de retard alors que leur statut est "Current" : le retard fait foi
    (l.days_past_due > 0 OR l.status IN ('Watchlist', 'Delinquent')) AS is_delinquent,
    (CAST(l.origination_date AS DATE) > p.as_of) AS dq_after_as_of
FROM raw.loans l
CROSS JOIN staging.params p;

CREATE OR REPLACE TABLE staging.stg_cards AS
SELECT
    k.card_id,
    k.customer_id,
    k.account_id,
    k.card_type,
    k.card_tier,
    k.network,
    CAST(k.issue_date AS DATE)  AS issue_date,
    CAST(k.expiry_date AS DATE) AS expiry_date,
    k.status,
    k.contactless_flag,
    k.ecommerce_enabled,
    k.monthly_spend_90d_xof,
    -- une carte n'est utilisable que si elle est active, déjà émise et non expirée
    (k.status = 'Active' AND CAST(k.issue_date AS DATE) <= p.as_of AND CAST(k.expiry_date AS DATE) > p.as_of) AS is_usable
FROM raw.cards k
CROSS JOIN staging.params p;

CREATE OR REPLACE TABLE staging.stg_interactions AS
SELECT
    i.interaction_id,
    i.customer_id,
    CAST(i.interaction_datetime AS DATE) AS interaction_date,
    i.channel,
    i.interaction_type,
    i.topic,
    i.sentiment,
    i.resolved_flag,
    -- un délai de résolution n'a pas de sens si la demande n'est pas résolue
    CASE WHEN i.resolved_flag THEN i.resolution_time_hours END AS resolution_time_hours,
    i.agent_team,
    i.notes,
    (i.sentiment = 'Negative') AS is_negative
FROM raw.interactions i;

CREATE OR REPLACE TABLE staging.stg_complaints AS
SELECT
    p.complaint_id,
    p.customer_id,
    CAST(p.opened_date AS DATE) AS opened_date,
    CAST(p.closed_date AS DATE) AS closed_date,
    p.category,
    p.severity,
    p.status,
    p.root_cause,
    p.compensation_xof,
    p.free_text,
    (p.status = 'Open') AS is_open,
    (CAST(p.closed_date AS DATE) > a.as_of) AS dq_closed_after_as_of
FROM raw.complaints p
CROSS JOIN staging.params a;

CREATE OR REPLACE TABLE staging.stg_offers AS
SELECT
    o.offer_id,
    o.customer_id,
    CAST(o.offer_date AS DATE) AS offer_date,
    o.offer_type,
    o.channel,
    o.accepted_flag,
    o.product_target,
    o.expected_value_xof,
    -- l'offre envoyée correspond-elle au produit visé ? (souvent non dans le jeu de départ)
    CASE o.offer_type
        WHEN 'Travel card'     THEN o.product_target = 'Travel Card'
        WHEN 'Card upgrade'    THEN o.product_target = 'Visa Gold'
        WHEN 'Personal loan'   THEN o.product_target = 'Personal Loan'
        WHEN 'Savings product' THEN o.product_target IN ('Savings Plus', 'Term Deposit')
    END AS is_target_consistent
FROM raw.offers o;

-- données synthétiques
CREATE OR REPLACE TABLE staging.stg_app_sessions AS
SELECT s.customer_id, CAST(s.month_start AS DATE) AS month_start, s.sessions
FROM raw.app_sessions s;

CREATE OR REPLACE TABLE staging.stg_feedback AS
SELECT f.feedback_id, f.customer_id, CAST(f.feedback_date AS DATE) AS feedback_date, f.channel,
       f.nps_score, f.theme, f.feedback_text
FROM raw.customer_feedback f;
