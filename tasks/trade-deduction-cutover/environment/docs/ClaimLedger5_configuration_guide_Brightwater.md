# ClaimLedger 5: configuration guide, Brightwater Pantry Co.

| | |
|---|---|
| Vendor | Tessaline Systems |
| Product | ClaimLedger 5 deduction management engine |
| Customer profile | BRIGHTWATER-2026 |
| Document revision | 2026-04-22 (profile update for the 2026 deal-sheet layout) |

This guide describes how ClaimLedger 5 settles Brightwater's trade-promotion deduction claims under the BRIGHTWATER-2026 profile.

---

## 1. Reading a batch

1.1 ClaimLedger 5 reads `batch.json`, the retailer's schedule (`retailer.json`), the deal sheets (`deals.csv` and `deal_items.csv`) and the claim and backup files that `batch.json` lists.

1.2 Every deal referenced on a claim is validated against the retailer's deal sheets.

1.3 Scan rows are matched to items on the consumer unit's 12-digit UPC-A. Invoice rows are matched on the shipping case's 14-digit GTIN or the unit's 12-digit UPC-A. Codes in other forms are not matched.

1.4 Quantities in eaches are converted to whole cases at the item master's case pack.

## 2. Validation

2.1 A deal is valid for a claim that Brightwater receives within 120 days after the end of the deal's performance period.

2.2 Scan allowances are earned on the units scanned in the performance period. Bill-back and percentage deals are earned on the cases shipped in it, by ship date. Lump sums need proof of performance.

2.3 Percentage deals are priced at the list price on file for the item on the ship date.

2.4 A deal's cap limits what is settled against it, including what was settled against it before the batch.

## 3. Settlement

3.1 A claim's approved amount is allocated to its deals pro rata to their allowable amounts.

3.2 A claim that exceeds its allowable amount by no more than USD 25.00 is approved in full, and the difference is written off.

3.3 Allowable amounts are accumulated without rounding. Each claim's amounts are rounded to the cent at claim level.

3.4 Reason codes: `AP` approved, `WO` approved within the write-off tolerance, `OA` over the allowable amount, `NV` no valid deal.

3.5 ClaimLedger 5 writes one settlement line for each claim, with its deal lines, and one total for each retailer.
