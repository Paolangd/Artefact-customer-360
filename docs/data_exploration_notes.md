# Notes from looking at the data

Data as of 31 December 2025. There are 10 tables, 140 customers, 190 accounts and 4,419 transactions (February 2024 to December 2025).

## What is clean
- There are no duplicate IDs.
- There are no broken links between tables (accounts, transactions, cards, loans).
- Every customer has at least 1 account and 1 transaction.

## What is wrong or strange
- **Customer profiles.** 9 of 17 students say they earn more than 1 million XOF a month. 10 of 17 students are over 30. 7 of 10 "Youth" customers are over 30.
- **Gender and first name.** The gender often does not match the first name. For example, 23 of 45 clearly female first names are marked M.
- **Salary.** 41 customers get a salary, but their account is not marked as a salary account. 9 accounts are marked as salary accounts, but never get a salary.
- **Merchant category.** It looks random. For example, a salary is put in "Fuel".
- **International flag.** 149 transactions are marked international, but the city is always the customer's own city.
- **Dormant accounts.** 13 dormant accounts have 345 transactions.
- **Loans.** 6 loans have late days, but their status is "Current". 70 of 95 customers who pay a loan instalment have no loan in the data.
- **Cards.** 7 blocked or expired cards still have spending in the last 90 days.
- **Complaints.** There are 42 complaints, but only 7 different texts. 21 complaints got compensation. The total is 215,000 XOF.
- **Contacts.** 36 unresolved contacts still have a resolution time. 20 "complaint follow-up" contacts are marked "Positive".
- **Offers.** Only 23 of 104 offers match their target product. 18 of 26 "Digital activation" offers went to customers who already use the app. 31 of 130 offers went to customers who did not agree to marketing. 29% of them accepted.
- **Dates after the analysis date.** 3 cards, 1 loan and 1 complaint closing have dates after 31 December 2025.

## What this means for the model
- I do not trust the salary flag alone. I also look at salary payments.
- I count a card as usable only if it is active and not expired.
- I keep the strange cases in check columns (they start with dq_). I do not fix them in silence.
- We only send cross-sell offers to customers who agreed to marketing.