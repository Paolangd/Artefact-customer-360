# Data model and definitions

## Model diagram

```mermaid
erDiagram
    dim_customer ||--o{ fct_accounts : has
    dim_customer ||--o{ fct_transactions : makes
    dim_customer ||--o{ fct_loans : takes
    dim_customer ||--o{ fct_cards : holds
    dim_customer ||--o{ fct_interactions : contacts
    dim_customer ||--o{ fct_complaints : files
    dim_customer ||--o{ fct_offers : receives
    dim_branch ||--o{ dim_customer : serves
    dim_channel ||--o{ fct_transactions : used_in
    dim_customer ||--|| customer_360 : summarized_in
```

## Why this structure
- **Dimensions** tell us who, where and how: customer, branch and channel. They rarely change.
- **Facts** tell us what happened: transactions, accounts, loans, cards, contacts, complaints and offers. One row is one event.
- **customer_360** is one wide table with one row per customer. It has all the key numbers. The dashboard reads this table. So it does not need complex joins.

## Tables
| Table | One row is | What it is for |
|---|---|---|
| staging.params | 1 row | The analysis date and the limits (90 days, 45 days, 3 points) |
| staging.stg_* | the same as the source | Clean data: age, status, check columns |
| marts.dim_customer | a customer | Profile, age band, income band, branch |
| marts.dim_branch, dim_channel | a branch, a channel | Reference lists |
| marts.fct_transactions | a transaction | Amount with sign, month, digital or not |
| marts.fct_accounts, fct_loans, fct_cards | a product | The products a customer has |
| marts.fct_interactions, fct_complaints | a contact, a complaint | The relationship with the customer |
| marts.fct_offers | an offer | Offers sent and accepted, marketing consent |
| marts.offer_stats | an offer type | Conversion rate and expected value |
| marts.customer_360 | a customer | All key numbers, the risk and the best action |

## Main columns of customer_360
| Column | Meaning |
|---|---|
| total_balance_xof | The sum of the customer's current balances |
| nb_products | Accounts, usable cards and loans |
| nb_txn_90d, nb_txn_prev_90d | Transactions in the last 90 days, and in the 90 days before |
| days_since_last_txn | Days since the last transaction |
| is_active | 1 if there is at least 1 transaction in 90 days |
| is_high_value | 1 if in the top 20% of balances, or Premier |
| is_digitally_engaged | Has digital access and at least 2 digital transactions in 90 days |
| is_digitally_dormant_salary | Gets a salary, but has no digital transaction in 90 days |
| risk_score, risk_level, risk_reasons | The points, the level and the reasons in words |
| next_best_action | The best action for this customer |
| nbo_expected_value_xof | The expected value of that action |
| is_cross_sell_eligible | 1 if we can send an offer |
| business_class | A group name, like "High-value customer at risk" |
| dq_* | Data quality check columns |

## Definitions
| Word | Rule |
|---|---|
| Active customer | At least 1 transaction in the 90 days before 31 December 2025 |
| Falling activity | At least 3 transactions in the 90 days before, and less than half of that in the last 90 days |
| High-value customer | Top 20% of balances, or Premier segment |
| Usable card | Active, issued before the analysis date and not expired |
| Eligible for cross-sell | Agreed to marketing, with no open complaint and no late payment |

## Risk score
Each warning sign adds points.

| Warning sign | Points |
|---|---|
| No transaction for more than 45 days | 2 |
| Falling activity | 2 |
| Open complaint | 2 |
| At least 2 bad contacts in 180 days | 1 |
| Late loan payment | 1 |
| Dormant account | 1 |
| Serious complaint | 1 |
| Satisfaction score of 6 or less | 1 |

- 3 points or more: **At risk**
- 2 points: **Watch**
- Less than 2 points: **Stable**

Why 3 points? One warning sign is not enough. We want two problems, or a complaint plus another sign.

## Customer groups
| Group | Rule |
|---|---|
| High-value customer at risk | High-value and 2 points or more |
| Salary customer not using digital | Gets a salary and has no digital transaction in 90 days |
| Complaint-driven churn risk | Open or recent complaint, and falling activity |

## Order of the best action
From most urgent to least urgent:
1. Solve the complaint or the late payment
2. Retention call
3. Cannot contact (no marketing consent)
4. Digital activation
5. New card
6. Savings
7. Consumer loan
8. Card upgrade
9. No action

We fix problems before we sell. We never send an offer without consent.