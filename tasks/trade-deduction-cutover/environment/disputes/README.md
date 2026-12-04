# Settlement disputes

`disputes_log.csv` lists disputes of Brightwater settlement notices resolved in the last four months, and how the
Deductions team resolved each one.
- `raised_by` is `retailer`, or `Brightwater Deductions audit` for the team's own reviews.
- `claim_id` is the claim whose settlement was disputed, and `item` the disputed amount (`approved`: the amount
  approved on the claim).
- `claimledger_amount` is ClaimLedger 5's amount.
- `outcome` is `UPHELD` when ClaimLedger 5's amount was wrong under the documents, or `REJECTED` when it was right.
- `final_amount` is the correct amount.
- `resolution` is the team's explanation.

Only the disputed amount was reviewed. `case_directory` holds a batch directory with just the disputed claim, in the
same layout as `/app/data`.
