-- 03_customer_360.sql
-- Une ligne par client : produits, soldes, activité, service client, offres, puis les définitions métier.
-- Lecture de haut en bas : CTE de base -> indicateurs -> définitions -> score de risque -> meilleure offre.

CREATE OR REPLACE TABLE marts.customer_360 AS
WITH p AS (
    SELECT * FROM staging.params
),

-- 1. Agrégats par client ------------------------------------------------------
accounts AS (
    SELECT
        customer_id,
        COUNT(*)                                                  AS nb_accounts,
        SUM(CASE WHEN account_type = 'Savings' THEN 1 ELSE 0 END) AS nb_savings_accounts,
        SUM(CASE WHEN status = 'Dormant' THEN 1 ELSE 0 END)       AS nb_dormant_accounts,
        SUM(current_balance_xof)                                  AS total_balance_xof,
        SUM(avg_balance_90d_xof)                                  AS avg_balance_90d_xof,
        SUM(overdraft_limit_xof)                                  AS overdraft_limit_xof,
        MAX(CASE WHEN salary_domiciled_flag THEN 1 ELSE 0 END)    AS salary_domiciled
    FROM staging.stg_accounts
    GROUP BY customer_id
),

cards AS (
    SELECT
        customer_id,
        COUNT(*)                                                      AS nb_cards,
        SUM(CASE WHEN is_usable THEN 1 ELSE 0 END)                    AS nb_usable_cards,
        MAX(CASE WHEN card_tier IN ('Gold', 'Premium') THEN 1 ELSE 0 END) AS has_gold_or_premium
    FROM staging.stg_cards
    GROUP BY customer_id
),

loans AS (
    SELECT
        customer_id,
        COUNT(*)                                           AS nb_loans,
        SUM(outstanding_balance_xof)                       AS loan_outstanding_xof,
        MAX(days_past_due)                                 AS max_days_past_due,
        MAX(CASE WHEN is_delinquent THEN 1 ELSE 0 END)     AS has_delinquent_loan
    FROM staging.stg_loans
    GROUP BY customer_id
),

txn_dated AS (
    SELECT x.*, date_diff('day', x.txn_date, q.as_of) AS days_ago
    FROM staging.stg_transactions x
    CROSS JOIN p q
),

txn AS (
    SELECT
        t.customer_id,
        COUNT(*)           AS nb_txn_total,
        MAX(t.txn_date)    AS last_txn_date,
        SUM(CASE WHEN t.days_ago < p.active_window_days THEN 1 ELSE 0 END) AS nb_txn_90d,
        SUM(CASE WHEN t.days_ago >= p.active_window_days AND t.days_ago < 2 * p.active_window_days THEN 1 ELSE 0 END) AS nb_txn_prev_90d,
        SUM(CASE WHEN t.days_ago < p.active_window_days AND t.is_digital THEN 1 ELSE 0 END) AS nb_digital_txn_90d,
        SUM(CASE WHEN t.days_ago < p.active_window_days AND t.direction = 'IN'  THEN t.amount_xof ELSE 0 END) AS inflow_90d_xof,
        SUM(CASE WHEN t.days_ago < p.active_window_days AND t.direction = 'OUT' THEN t.amount_xof ELSE 0 END) AS outflow_90d_xof,
        SUM(CASE WHEN t.is_disputed THEN 1 ELSE 0 END) AS nb_disputed_txn
    FROM txn_dated t
    CROSS JOIN p
    GROUP BY t.customer_id
),

inter AS (
    SELECT
        i.customer_id,
        SUM(CASE WHEN date_diff('day', i.interaction_date, p.as_of) < 180 THEN 1 ELSE 0 END) AS nb_interactions_180d,
        SUM(CASE WHEN date_diff('day', i.interaction_date, p.as_of) < 180 AND i.is_negative THEN 1 ELSE 0 END) AS nb_negative_interactions_180d,
        SUM(CASE WHEN date_diff('day', i.interaction_date, p.as_of) < 180 AND NOT i.resolved_flag THEN 1 ELSE 0 END) AS nb_unresolved_interactions_180d
    FROM staging.stg_interactions i
    CROSS JOIN p
    GROUP BY i.customer_id
),

complaints AS (
    SELECT
        c.customer_id,
        COUNT(*)                                                    AS nb_complaints,
        SUM(CASE WHEN c.is_open THEN 1 ELSE 0 END)                  AS nb_open_complaints,
        SUM(CASE WHEN c.severity = 'High' THEN 1 ELSE 0 END)        AS nb_high_severity_complaints,
        SUM(CASE WHEN date_diff('day', c.opened_date, p.as_of) < 180 THEN 1 ELSE 0 END) AS nb_complaints_180d,
        SUM(c.compensation_xof)                                     AS compensation_xof
    FROM staging.stg_complaints c
    CROSS JOIN p
    GROUP BY c.customer_id
),

offers AS (
    SELECT
        customer_id,
        COUNT(*)                                          AS nb_offers,
        SUM(CASE WHEN accepted_flag THEN 1 ELSE 0 END)    AS nb_offers_accepted
    FROM staging.stg_offers
    GROUP BY customer_id
),

sessions AS (
    SELECT s.customer_id, SUM(s.sessions) AS app_sessions_90d
    FROM staging.stg_app_sessions s
    CROSS JOIN p
    WHERE date_diff('month', s.month_start, p.as_of) <= 2     -- oct, nov, déc
    GROUP BY s.customer_id
),

feedback AS (
    SELECT customer_id, nps_score AS nps_last
    FROM (
        SELECT f.*, ROW_NUMBER() OVER (PARTITION BY f.customer_id ORDER BY f.feedback_date DESC) AS rn
        FROM staging.stg_feedback f
    ) x
    WHERE rn = 1
),

-- 2. Une ligne par client, tous les indicateurs côte à côte -----------------------
feat AS (
    SELECT
        d.customer_id, d.full_name, d.gender, d.age, d.age_band, d.city, d.district, d.occupation, d.segment,
        d.monthly_income_xof, d.income_band, d.tenure_days, d.branch_name, d.preferred_channel,
        d.mobile_app_active, d.internet_banking_active, d.mobile_money_linked, d.has_digital_access,
        d.kyc_level, d.risk_band, d.marketing_opt_in,

        COALESCE(a.nb_accounts, 0)          AS nb_accounts,
        COALESCE(a.nb_savings_accounts, 0)  AS nb_savings_accounts,
        COALESCE(a.nb_dormant_accounts, 0)  AS nb_dormant_accounts,
        COALESCE(k.nb_cards, 0)             AS nb_cards,
        COALESCE(k.nb_usable_cards, 0)      AS nb_usable_cards,
        COALESCE(k.has_gold_or_premium, 0)  AS has_gold_or_premium,
        COALESCE(l.nb_loans, 0)             AS nb_loans,
        COALESCE(a.nb_accounts, 0) + COALESCE(k.nb_cards, 0) + COALESCE(l.nb_loans, 0) AS nb_products,

        COALESCE(a.total_balance_xof, 0)    AS total_balance_xof,
        COALESCE(a.avg_balance_90d_xof, 0)  AS avg_balance_90d_xof,
        COALESCE(a.overdraft_limit_xof, 0)  AS overdraft_limit_xof,
        COALESCE(a.salary_domiciled, 0)     AS salary_domiciled,
        COALESCE(l.loan_outstanding_xof, 0) AS loan_outstanding_xof,
        COALESCE(l.max_days_past_due, 0)    AS max_days_past_due,
        COALESCE(l.has_delinquent_loan, 0)  AS has_delinquent_loan,

        COALESCE(t.nb_txn_total, 0)         AS nb_txn_total,
        t.last_txn_date,
        date_diff('day', t.last_txn_date, p.as_of) AS days_since_last_txn,
        COALESCE(t.nb_txn_90d, 0)           AS nb_txn_90d,
        COALESCE(t.nb_txn_prev_90d, 0)      AS nb_txn_prev_90d,
        COALESCE(t.nb_digital_txn_90d, 0)   AS nb_digital_txn_90d,
        COALESCE(t.inflow_90d_xof, 0)       AS inflow_90d_xof,
        COALESCE(t.outflow_90d_xof, 0)      AS outflow_90d_xof,
        COALESCE(t.nb_disputed_txn, 0)      AS nb_disputed_txn,

        COALESCE(i.nb_interactions_180d, 0)            AS nb_interactions_180d,
        COALESCE(i.nb_negative_interactions_180d, 0)   AS nb_negative_interactions_180d,
        COALESCE(i.nb_unresolved_interactions_180d, 0) AS nb_unresolved_interactions_180d,
        COALESCE(c.nb_complaints, 0)                   AS nb_complaints,
        COALESCE(c.nb_open_complaints, 0)              AS nb_open_complaints,
        COALESCE(c.nb_high_severity_complaints, 0)     AS nb_high_severity_complaints,
        COALESCE(c.nb_complaints_180d, 0)              AS nb_complaints_180d,
        COALESCE(c.compensation_xof, 0)                AS compensation_xof,

        COALESCE(o.nb_offers, 0)            AS nb_offers,
        COALESCE(o.nb_offers_accepted, 0)   AS nb_offers_accepted,

        COALESCE(s.app_sessions_90d, 0)     AS app_sessions_90d,
        f.nps_last
    FROM marts.dim_customer d
    CROSS JOIN p
    LEFT JOIN accounts   a ON a.customer_id = d.customer_id
    LEFT JOIN cards      k ON k.customer_id = d.customer_id
    LEFT JOIN loans      l ON l.customer_id = d.customer_id
    LEFT JOIN txn        t ON t.customer_id = d.customer_id
    LEFT JOIN inter      i ON i.customer_id = d.customer_id
    LEFT JOIN complaints c ON c.customer_id = d.customer_id
    LEFT JOIN offers     o ON o.customer_id = d.customer_id
    LEFT JOIN sessions   s ON s.customer_id = d.customer_id
    LEFT JOIN feedback   f ON f.customer_id = d.customer_id
),

-- 3. Définitions métier (les seuils viennent de staging.params) -------------------
scored AS (
    SELECT
        f.*,
        PERCENT_RANK() OVER (ORDER BY f.total_balance_xof) AS balance_pct_rank,
        (f.nb_txn_90d >= 1)                                AS is_active,
        (f.nb_txn_prev_90d >= 3 AND f.nb_txn_90d < p.decline_ratio * f.nb_txn_prev_90d) AS is_activity_declining
    FROM feat f
    CROSS JOIN p
),

flags AS (
    SELECT
        s.*,
        (s.balance_pct_rank >= p.high_value_pct OR s.segment = 'Premier')      AS is_high_value,
        (s.has_digital_access AND s.nb_digital_txn_90d >= 2)                    AS is_digitally_engaged,
        (s.salary_domiciled = 1 AND s.nb_digital_txn_90d = 0)                   AS is_digitally_dormant_salary,
        -- score de risque : chaque signal ajoute des points, et on garde la raison en clair
        CASE WHEN s.days_since_last_txn > p.inactive_days THEN 2 ELSE 0 END
      + CASE WHEN s.is_activity_declining THEN 2 ELSE 0 END
      + CASE WHEN s.nb_open_complaints > 0 THEN 2 ELSE 0 END
      + CASE WHEN s.nb_negative_interactions_180d >= 2 THEN 1 ELSE 0 END
      + CASE WHEN s.max_days_past_due > 0 THEN 1 ELSE 0 END
      + CASE WHEN s.nb_dormant_accounts > 0 THEN 1 ELSE 0 END
      + CASE WHEN s.nb_high_severity_complaints > 0 THEN 1 ELSE 0 END
      + CASE WHEN s.nps_last <= 6 THEN 1 ELSE 0 END                             AS risk_score,
        NULLIF(RTRIM(
              CASE WHEN s.days_since_last_txn > p.inactive_days THEN 'inactif depuis ' || CAST(s.days_since_last_txn AS VARCHAR) || ' jours, ' ELSE '' END
           || CASE WHEN s.is_activity_declining THEN 'activité en forte baisse, ' ELSE '' END
           || CASE WHEN s.nb_open_complaints > 0 THEN 'plainte ouverte, ' ELSE '' END
           || CASE WHEN s.nb_negative_interactions_180d >= 2 THEN 'plusieurs contacts négatifs, ' ELSE '' END
           || CASE WHEN s.max_days_past_due > 0 THEN 'retard de paiement, ' ELSE '' END
           || CASE WHEN s.nb_dormant_accounts > 0 THEN 'compte dormant, ' ELSE '' END
           || CASE WHEN s.nb_high_severity_complaints > 0 THEN 'plainte grave, ' ELSE '' END
           || CASE WHEN s.nps_last <= 6 THEN 'client détracteur, ' ELSE '' END
        , ', '), '') AS risk_reasons
    FROM scored s
    CROSS JOIN p
),

leveled AS (
    SELECT
        f.*,
        CASE
            WHEN f.risk_score >= p.risk_threshold  THEN 'À risque'
            WHEN f.risk_score >= p.watch_threshold THEN 'À surveiller'
            ELSE 'Stable'
        END AS risk_level
    FROM flags f
    CROSS JOIN p
),

-- 4. Meilleure offre suivante : on suit un ordre de priorité, la première règle vraie gagne ---
nbo AS (
    SELECT
        l.*,
        CASE
            WHEN l.nb_open_complaints > 0 OR l.has_delinquent_loan = 1                    THEN 'Traiter la plainte ou l''impayé'
            WHEN l.risk_level <> 'Stable' AND l.is_high_value                              THEN 'Appel de rétention (conseiller)'
            WHEN NOT l.marketing_opt_in                                                    THEN 'Non contactable (pas de consentement)'
            WHEN NOT l.is_digitally_engaged AND l.salary_domiciled = 1                     THEN 'Activation digitale'
            WHEN l.nb_usable_cards = 0                                                     THEN 'Nouvelle carte (Travel Card)'
            WHEN l.nb_savings_accounts = 0 AND l.balance_pct_rank >= 0.5                   THEN 'Épargne (Savings Plus / Term Deposit)'
            WHEN l.nb_loans = 0 AND l.salary_domiciled = 1 AND l.monthly_income_xof >= p.min_income_loan AND l.risk_level = 'Stable' THEN 'Crédit consommation'
            WHEN l.nb_usable_cards > 0 AND l.has_gold_or_premium = 0 AND l.is_high_value   THEN 'Montée en gamme carte (Visa Gold)'
            ELSE 'Aucune action prioritaire'
        END AS next_best_action
    FROM leveled l
    CROSS JOIN p
),

-- type d'offre correspondant à l'action (sert à aller chercher le taux de conversion historique)
nbo2 AS (
    SELECT
        n.*,
        CASE n.next_best_action
            WHEN 'Activation digitale'                      THEN 'Digital activation'
            WHEN 'Nouvelle carte (Travel Card)'                        THEN 'Travel card'
            WHEN 'Épargne (Savings Plus / Term Deposit)'    THEN 'Savings product'
            WHEN 'Crédit consommation'                      THEN 'Personal loan'
            WHEN 'Montée en gamme carte (Visa Gold)'        THEN 'Card upgrade'
        END AS nbo_offer_type
    FROM nbo n
)

SELECT
    n.*,
    CASE n.next_best_action
        WHEN 'Traiter la plainte ou l''impayé'          THEN 'Plainte ouverte ou crédit en retard : on répare avant de vendre'
        WHEN 'Appel de rétention (conseiller)'          THEN 'Client de valeur avec des signaux de départ'
        WHEN 'Non contactable (pas de consentement)'    THEN 'Pas d''accord marketing : aucune offre commerciale'
        WHEN 'Activation digitale'                      THEN 'Salaire domicilié mais peu d''usage digital'
        WHEN 'Nouvelle carte (Travel Card)'                        THEN 'Aucune carte utilisable'
        WHEN 'Épargne (Savings Plus / Term Deposit)'    THEN 'Solde au-dessus de la médiane et aucun compte épargne'
        WHEN 'Crédit consommation'                      THEN 'Salaire domicilié, revenu suffisant, aucun crédit, profil stable'
        WHEN 'Montée en gamme carte (Visa Gold)'        THEN 'Client de valeur avec une carte d''entrée de gamme'
    END AS next_best_action_reason,
    os.conversion_rate      AS nbo_conversion_rate,
    os.value_per_offer_xof  AS nbo_expected_value_xof,
    (n.next_best_action IN ('Activation digitale', 'Nouvelle carte (Travel Card)', 'Épargne (Savings Plus / Term Deposit)',
                            'Crédit consommation', 'Montée en gamme carte (Visa Gold)')) AS is_cross_sell_eligible,
    -- classes déduites par règles
    (n.is_high_value AND n.risk_score >= p.watch_threshold)                       AS is_high_value_at_risk,
    ((n.nb_open_complaints > 0 OR n.nb_complaints_180d > 0) AND n.nb_txn_90d < n.nb_txn_prev_90d) AS is_complaints_driven_churn_risk,
    CASE
        WHEN n.is_high_value AND n.risk_score >= p.watch_threshold                                                    THEN 'Client de valeur à risque'
        WHEN (n.nb_open_complaints > 0 OR n.nb_complaints_180d > 0) AND n.nb_txn_90d < n.nb_txn_prev_90d              THEN 'Risque de départ lié aux plaintes'
        WHEN n.is_digitally_dormant_salary                                                                            THEN 'Salarié digitalement dormant'
    END AS business_class
FROM nbo2 n
CROSS JOIN p
LEFT JOIN marts.offer_stats os ON os.offer_type = n.nbo_offer_type;
