# Brightwater Pantry Co.: Deduction Policy Notes

| | |
|---|---|
| Document | BWP-DN-2026, revision 3 |
| Owner | Deductions team, Finance |
| Applies to | Deduction claims received from 2026-07-01 |

These notes are the Deductions team's working rules where the Customer Trade Agreement (CTA) needs more detail. They apply with BWP-DED-2026.

---

## 1. Deals on a claim

1.1 A claim may reference several deals. Each deal is validated on its own against the claim's backup, and the claim is approved up to the total of the deals' allowable amounts (CTA 5.1).

1.2 A deal number that is not on the retailer's deal sheets has an allowable amount of nil (CTA 4.5). So does a deal that the claim references after its filing window has closed (CTA 4.3).

## 2. Matching backup to deals

2.1 Backup rows are matched to a claim's deals by item and by date. A row whose item is not eligible for a deal, or whose date is outside the deal's performance period, earns nothing under that deal. The claim's other rows are validated as usual: a claim that mixes eligible and ineligible items is not rejected.

2.2 Scan data counts for scan allowances, invoice records for bill-back allowances and percentage deals, and proof of performance for lump sums.

2.3 A row that is eligible for two deals of the same type on one claim earns under both.

2.4 Items are identified through Brightwater's item master, by the consumer unit's UPC and the shipping case's GTIN. How the item codes in a retailer's files are read is set by BWP-DED-2026 1.2.

## 3. Quantities

3.1 A scan row's units are consumer units.

3.2 An invoice row's quantity is in cases when its `uom` is `CS`, and in eaches (consumer units) when its `uom` is `EA`. Eaches are converted to cases at the case pack in Brightwater's item master, in whole cases: a part case earns nothing. The `pack` in a retailer's file is the retailer's own record and is not used.

## 4. Prices

4.1 Percentage deals use the list price per case in Brightwater's price list (`/app/master/`) that is in force on the ship date (CTA 3.4).

## 5. Write-offs

5.1 An amount written off under the write-off tolerance (CTA 5.3) is approved, but it is not settled against any deal and does not count toward a deal's cap.
