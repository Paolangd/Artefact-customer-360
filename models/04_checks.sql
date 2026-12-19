-- 04_checks.sql
-- Automatic checks: every row must show OK.

SELECT test, CASE WHEN ok THEN 'OK' ELSE 'FAIL' END AS result
FROM (
    SELECT 'customer_360: one row per customer' AS test,
           (SELECT COUNT(*) FROM marts.customer_360) = (SELECT COUNT(*) FROM raw.customers)
           AND (SELECT COUNT(DISTINCT customer_id) FROM marts.customer_360) = (SELECT COUNT(*) FROM raw.customers) AS ok
    UNION ALL
    SELECT 'transactions: the sum per customer equals the total',
           (SELECT SUM(nb_txn_total) FROM marts.customer_360) = (SELECT COUNT(*) FROM raw.transactions)
    UNION ALL
    SELECT 'balances: the sum per customer equals the sum of the accounts',
           ABS((SELECT SUM(total_balance_xof) FROM marts.customer_360) - (SELECT SUM(current_balance_xof) FROM raw.accounts)) < 1
    UNION ALL
    SELECT 'no transaction without an account',
           (SELECT COUNT(*) FROM raw.transactions t LEFT JOIN raw.accounts a ON a.account_id = t.account_id WHERE a.account_id IS NULL) = 0
    UNION ALL
    SELECT 'open complaints: same total as the source',
           (SELECT SUM(nb_open_complaints) FROM marts.customer_360) = (SELECT COUNT(*) FROM raw.complaints WHERE status = 'Open')
    UNION ALL
    SELECT 'offers: same total as the source',
           (SELECT SUM(nb_offers) FROM marts.customer_360) = (SELECT COUNT(*) FROM raw.offers)
    UNION ALL
    SELECT 'risk levels are valid',
           (SELECT COUNT(*) FROM marts.customer_360 WHERE risk_level NOT IN ('At risk', 'Watch', 'Stable')) = 0
    UNION ALL
    SELECT 'every customer has a best action',
           (SELECT COUNT(*) FROM marts.customer_360 WHERE next_best_action IS NULL) = 0
) t;