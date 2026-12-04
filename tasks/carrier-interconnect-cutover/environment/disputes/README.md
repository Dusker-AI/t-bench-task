# Billing disputes

`disputes_log.csv` lists invoice disputes and revenue-assurance queries resolved in the last three months, and how
Northgate's Carrier Billing team resolved each one.
- `raised_by` is `customer`, or `Northgate Revenue Assurance` for Northgate's own invoice reviews.
- `item` is the disputed amount: `total` for the invoice total, or the `call_id` of one call's charge.
- `tariffline_amount` is TariffLine 6's amount, in the invoice currency.
- `outcome` is `UPHELD` when TariffLine 6's amount was wrong under the documents, or `REJECTED` when it was right.
- `final_amount` is the correct amount.
- `resolution` is the team's explanation.

Only the disputed amount was reviewed. `case_directory` holds a billing period directory with just the disputed
calls, in the same layout as `/app/data`.
