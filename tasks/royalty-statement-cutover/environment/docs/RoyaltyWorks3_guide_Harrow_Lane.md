# RoyaltyWorks 3: configuration guide, Harrow Lane Music Publishing

| | |
|---|---|
| Vendor | Calder Ledger Systems |
| Product | RoyaltyWorks 3 royalty accounting engine |
| Customer profile | HARROW-2026 |
| Document revision | 2025-01-20 (profile update for Amendment 1 and the 2025 Mechanical Rate Notice) |

This guide describes how RoyaltyWorks 3 computes Harrow Lane's writer statements under the HARROW-2026 profile.

---

## 1. Reading a period

1.1 RoyaltyWorks 3 reads `period.json` and each income file it lists, together with the writer master, the agreement schedules, the works, the split sheets and the releases of the period.

1.2 Writers are identified by their 11-digit IPI name numbers.

1.3 Each income line is allocated to the writers on its work's split sheet. All writers on the split sheet are paid their share.

1.4 A share may be written as a percentage or as a fraction. RoyaltyWorks 3 reads it exactly as written.

1.5 If the writer shares on a split sheet do not total 100%, RoyaltyWorks 3 scales them so that they do.

1.6 Publisher rows are not used for writer royalties.

## 2. Royalty rates

2.1 Mechanical and performance percentages come from the writer's schedule (`agreements.csv`), for the agreement the split sheet names.

2.2 Units sold are priced at the 2025 Mechanical Rate Notice: the greater of 12.90 cents per track or 2.48 cents per minute of playing time or fraction thereof.

2.3 Controlled Releases are priced at the Controlled Rate of the writer agreement, with the album cap of Amendment 1.

2.4 Synchronisation: 50% of the licence fee.

2.5 Print: 12.5% of print receipts.

2.6 Sub-publisher income is converted at the month-end rate for the last day of the sub-publisher's statement period.

## 3. Advances and withholding

3.1 Royalties are applied to the unrecouped advances of the agreement that covers the work, and of any agreement cross-collateralised with it, before anything is paid.

3.2 Withholding follows the Withholding Schedule: the treaty rate when a certificate is on file, otherwise 30%. Royalties on sub-publisher income and royalties applied to an advance are not withheld.

3.3 Withholding is computed once per statement and rounded to the cent.

## 4. Amounts and statements

4.1 Royalties are accumulated without rounding. Each statement amount is rounded to the cent at statement level.

4.2 A statement balance below $50.00 is carried forward to the next statement.

4.3 RoyaltyWorks 3 writes one statement for each writer in `writers.csv`, with the income lines that pay the writer.
