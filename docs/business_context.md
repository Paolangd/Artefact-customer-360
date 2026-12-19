# Business context: Customer 360 for dataBank CI

## The problem
dataBank CI keeps its data in many separate tables. There are tables for accounts, transactions, cards, loans, contacts, complaints and offers.

Nobody can see one customer in one place. So it is hard to know who is active, who may leave and who should get an offer.

## Who needs what
| Who | What they decide | What they need |
|---|---|---|
| Management | Where to put money: keep customers, digital or cross-sell | A simple view and a few clear recommendations with numbers |
| Branch managers | Who to call this week | A list of customers at risk, with the reason |
| Marketing | Who gets which offer, and by which channel | The best action for each customer and the results of past offers |
| Customer service | Which complaints to solve first | Open and serious complaints, and the customers behind them |
| Digital team | Who to help start using digital | Customers with a salary who rarely use digital |

## Key numbers (KPIs)
| KPI | How we measure it |
|---|---|
| Active customer | At least 1 transaction in the last 90 days (until 31 December 2025) |
| Share of active customers | Active customers divided by all customers |
| Products per customer | Accounts, usable cards and loans, divided by the number of customers |
| Total balances | The sum of all current balances |
| Digitally engaged customer | Has digital access and at least 2 digital transactions in 90 days |
| Salary customer not using digital | Gets a salary at the bank, but has no digital transaction in 90 days |
| High-value customer | In the top 20% of balances, or in the Premier segment |
| Risk score | Points for warning signs. 3 points or more is "At risk". 2 points is "Watch" |
| Offer conversion rate | Offers accepted divided by offers sent |
| Expected value of an action | The past conversion rate of the offer type, times its average value |

## What we cannot measure with this data
- Real churn. We do not know when a customer left the bank.
- Balance changes over time. We only have the current balance and a 90-day average.
- Real app use. We have no app logs.
- Satisfaction. We have no survey.
- Profit. We do not know what an offer or a call costs.

## Data we added (made up)
| Table | Why we added it | How we made it | Where we use it |
|---|---|---|---|
| app_sessions | To see how much customers use the app | A random number of sessions per month, from July to December 2025. Zero if the customer has no app | Number of app sessions in 90 days |
| customer_feedback | To have a satisfaction score (NPS) and a comment | Random, with a fixed seed (42). Scores are lower for customers with an open complaint or a bad contact | 1 point in the risk score (unhappy customer) |

This data is made up. It only shows how the model would work with real data. Nobody should use it for real decisions. The fixed seed gives the same data every time.