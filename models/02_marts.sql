-- 02_marts.sql
-- Marts layer: the star model. Dimensions (who, where, which channel) and facts (what happened).

CREATE OR REPLACE TABLE marts.dim_branch AS
SELECT branch_id, branch_name, city, district, branch_type
FROM raw.branches;

CREATE OR REPLACE TABLE marts.dim_channel AS
SELECT channel_id, channel_name, channel_group, description
FROM raw.channels;

CREATE OR REPLACE TABLE marts.dim_customer AS
SELECT
    s.customer_id,
    s.full_name,
    s.gender,
    s.age,
    CASE WHEN s.age < 30 THEN '20-29' WHEN s.age < 40 THEN '30-39' WHEN s.age < 50 THEN '40-49' ELSE '50+' END AS age_band,
    s.city,
    s.district,
    s.occupation,
    s.segment,
    s.monthly_income_xof,
    CASE
        WHEN s.monthly_income_xof < 250000  THEN '1. Under 250 k'
        WHEN s.monthly_income_xof < 600000  THEN '2. 250 k - 600 k'
        WHEN s.monthly_income_xof < 1200000 THEN '3. 600 k - 1.2 M'
        ELSE '4. Over 1.2 M'
    END AS income_band,
    s.onboarding_date,
    s.tenure_days,
    s.primary_branch_id,
    b.branch_name,
    s.preferred_channel,
    s.mobile_app_active,
    s.internet_banking_active,
    s.mobile_money_linked,
    (s.mobile_app_active OR s.internet_banking_active) AS has_digital_access,
    s.kyc_level,
    s.risk_band,
    s.marketing_opt_in,
    s.last_contact_date,
    s.marital_status,
    -- quality checks (we flag, we do not fix)
    (s.occupation = 'Student' AND s.monthly_income_xof > 1000000) AS dq_student_high_income,
    (s.segment = 'Youth' AND s.age > 30)                          AS dq_youth_over_30
FROM staging.stg_customers s
LEFT JOIN raw.branches b ON b.branch_id = s.primary_branch_id;

CREATE OR REPLACE TABLE marts.fct_transactions AS
SELECT
    t.*,
    CAST(date_trunc('month', t.txn_date) AS DATE) AS txn_month
FROM staging.stg_transactions t;

CREATE OR REPLACE TABLE marts.fct_accounts AS
SELECT * FROM staging.stg_accounts;

CREATE OR REPLACE TABLE marts.fct_loans AS
SELECT * FROM staging.stg_loans;

CREATE OR REPLACE TABLE marts.fct_cards AS
SELECT * FROM staging.stg_cards;

CREATE OR REPLACE TABLE marts.fct_interactions AS
SELECT * FROM staging.stg_interactions;

CREATE OR REPLACE TABLE marts.fct_complaints AS
SELECT * FROM staging.stg_complaints;

CREATE OR REPLACE TABLE marts.fct_offers AS
SELECT
    o.*,
    c.marketing_opt_in,
    -- digital activation offer sent to someone who already had the app
    (o.offer_type = 'Digital activation' AND c.mobile_app_active) AS dq_activation_already_active
FROM staging.stg_offers o
LEFT JOIN marts.dim_customer c ON c.customer_id = o.customer_id;

-- Past results of each offer type: used to estimate the possible value
CREATE OR REPLACE TABLE marts.offer_stats AS
SELECT
    offer_type,
    COUNT(*)                                                     AS nb_offers,
    SUM(CASE WHEN accepted_flag THEN 1 ELSE 0 END)               AS nb_accepted,
    SUM(CASE WHEN accepted_flag THEN 1 ELSE 0 END) * 1.0 / COUNT(*) AS conversion_rate,
    AVG(expected_value_xof)                                      AS avg_expected_value_xof,
    SUM(CASE WHEN accepted_flag THEN 1 ELSE 0 END) * 1.0 / COUNT(*) * AVG(expected_value_xof) AS value_per_offer_xof
FROM staging.stg_offers
GROUP BY offer_type; 