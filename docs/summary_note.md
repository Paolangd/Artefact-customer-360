# Summary note: Customer 360 for dataBank CI

## Assumptions
- The analysis date is 31 December 2025. Every "last 90 days" counts back from this date.
- A customer is active if they made at least 1 transaction in the last 90 days.
- A customer is at risk with 3 risk points or more. The points come from warning signs. For example: no activity, an open complaint or a late payment. All the limits are in one table. So they are easy to change.
- Two tables are made up: app sessions and satisfaction. The data had no real app use and no satisfaction score. We use them only for the demo.
- Strange data is marked in check columns. We do not fix it in silence.

## Architecture
- The 10 Excel sheets go into a DuckDB database. This is the raw layer. We never change it.
- The staging layer cleans the data. It adds the age, the statuses and the limits.
- The marts layer is a star model. The dimensions are customer, branch and channel. The facts are transactions, accounts, loans, cards, contacts, complaints and offers.
- One wide table, customer_360, has one row per customer. It has the key numbers, the risk score and the best action.
- 8 automatic checks make sure we lose no customer and no amount.
- A Streamlit dashboard reads customer_360. It has 6 pages.

## Recommendations
1. Call the 7 high-value customers at risk this week. They hold 82.6 M XOF, which is 18% of balances.
2. Fix problems before selling. 16 customers have an open complaint or a late payment.
3. Help customers start digital, but not only in the app. Offers in the app are accepted 15.8% of the time. In branches and by SMS, it is 33.3%.
4. Start cross-selling with cards. 74 customers can get an offer.
5. Respect marketing consent. 31 of 130 offers went to customers who did not agree.
6. Fill the data gaps: balance history, the date a customer left, real app use and the cost of offers.

## Limits and next steps
- There are only 140 customers. So the percentages can change a lot.
- 9 of the 22 customers at risk depend on made-up data. Without it, 13 would be at risk.
- The risk score is a simple rule. It is not a machine learning model.
- Next steps: move the model to dbt, with tests. Build a churn model when we know the date a customer left. Add real app data.