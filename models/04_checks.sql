-- 04_checks.sql
-- Contrôles automatiques : chaque ligne doit afficher OK.

SELECT test, CASE WHEN ok THEN 'OK' ELSE 'ÉCHEC' END AS resultat
FROM (
    SELECT 'customer_360 : une ligne par client' AS test,
           (SELECT COUNT(*) FROM marts.customer_360) = (SELECT COUNT(*) FROM raw.customers)
           AND (SELECT COUNT(DISTINCT customer_id) FROM marts.customer_360) = (SELECT COUNT(*) FROM raw.customers) AS ok
    UNION ALL
    SELECT 'transactions : la somme par client égale le total',
           (SELECT SUM(nb_txn_total) FROM marts.customer_360) = (SELECT COUNT(*) FROM raw.transactions)
    UNION ALL
    SELECT 'soldes : la somme par client égale la somme des comptes',
           ABS((SELECT SUM(total_balance_xof) FROM marts.customer_360) - (SELECT SUM(current_balance_xof) FROM raw.accounts)) < 1
    UNION ALL
    SELECT 'aucune transaction sans compte',
           (SELECT COUNT(*) FROM raw.transactions t LEFT JOIN raw.accounts a ON a.account_id = t.account_id WHERE a.account_id IS NULL) = 0
    UNION ALL
    SELECT 'plaintes ouvertes : même total que la source',
           (SELECT SUM(nb_open_complaints) FROM marts.customer_360) = (SELECT COUNT(*) FROM raw.complaints WHERE status = 'Open')
    UNION ALL
    SELECT 'offres : même total que la source',
           (SELECT SUM(nb_offers) FROM marts.customer_360) = (SELECT COUNT(*) FROM raw.offers)
    UNION ALL
    SELECT 'niveaux de risque valides',
           (SELECT COUNT(*) FROM marts.customer_360 WHERE risk_level NOT IN ('À risque', 'À surveiller', 'Stable')) = 0
    UNION ALL
    SELECT 'chaque client a une meilleure action',
           (SELECT COUNT(*) FROM marts.customer_360 WHERE next_best_action IS NULL) = 0
) t;
