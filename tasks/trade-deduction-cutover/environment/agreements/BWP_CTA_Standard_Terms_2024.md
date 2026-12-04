# Brightwater Pantry Co.: Customer Trade Agreement, standard terms (2024 edition)

| | |
|---|---|
| Terms | BWP-CTA-2024 |
| Used for | Every customer trade agreement Brightwater has signed since 2024-01-01, and every earlier agreement, conformed to these terms on 2024-01-01 |
| Amended by | Amendments 1 and 2 (this folder) |
| Retailer's schedule | The retailer's identification and contacts (`retailer.json` of each deduction batch), and the retailer's deal sheets and deal amendments |

This copy shows the trade promotion, claim and settlement terms. The supply, pricing, payment, liability and term clauses are omitted.

---

## 1. Definitions

1.1 **Deal**: a trade promotion Brightwater agrees with the Retailer, set out on a deal sheet. Each deal has a deal number.

1.2 **Deal sheet**: the record of a deal: its type, its rate, its eligible items, its performance period and its cap.

1.3 **Performance period**: the dates of a deal, from its start date to its end date, both days included.

1.4 **Eligible items**: the Brightwater items a deal covers, by Brightwater item number.

1.5 **Claim**: the Retailer's request for payment under one or more deals. The Retailer takes the amount as a deduction from its payment of Brightwater invoices and sends the claim, with its backup, to Brightwater.

1.6 **Backup**: the records that support a claim (clause 4.4).

1.7 **Allowable amount**: what a deal supports on a claim (clause 3). A claim's allowable amount is the total of the allowable amounts of the deals it is validated against.

1.8 **Item master** and **price list**: Brightwater's records of its items (unit UPC, case GTIN and case pack) and of their list prices per case.

## 2. Deals

2.1 A deal applies only to the Retailer named on its deal sheet, and only to its eligible items in its performance period.

2.2 Deal types:

| Deal type | `deal_type` | Rate |
|---|---|---|
| Scan allowance | `SCAN` | US dollars per consumer unit the Retailer sells |
| Bill-back allowance | `BILLBACK` | US dollars per case the Retailer buys |
| Percentage off list | `PCT_OFF_LIST` | a percentage of Brightwater's list price per case the Retailer buys |
| Lump sum | `LUMP_SUM` | a fixed amount for a display or an advertisement |

2.3 Each deal has a cap: the most Brightwater pays under the deal in total.

2.4 **Deal amendments.** Brightwater may amend a deal's rate or the end of its performance period in writing. An amendment changes only the deals it lists, from the effective date it states: units scanned or cases shipped before that date keep the previous rate. An amendment of the end date moves the end of the performance period.

## 3. Allowable amount

3.1 The allowable amount of a deal on a claim is what the deal earns on the claim's backup under clauses 3.2 to 3.5, up to the cap left on the deal (clause 3.6).

3.2 **Scan allowance:** the units of eligible items scanned at the Retailer's registers in the performance period, by the Retailer's scan date, × the rate.

3.3 **Bill-back allowance:** the cases of eligible items shipped to the Retailer in the performance period, by ship date, × the rate.

3.4 **Percentage off list:** for each case of an eligible item shipped to the Retailer in the performance period, by ship date, the item's list price per case in force on the ship date × the percentage.

3.5 **Lump sum:** the fixed amount, when the claim includes proof of performance for the deal (clause 4.4). Without it, the deal's allowable amount on the claim is nil.

3.6 **Caps.** The total settled against a deal may not exceed its cap. Amounts already settled against the deal, including amounts settled in earlier months (the deal sheet's `settled_to_date`), count toward the cap.

## 4. Claims

4.1 The Retailer claims under a deal by sending Brightwater a claim that references the deal's number, with its backup.

4.2 **Filing date.** A claim is filed on the date Brightwater receives it with its backup (the received date), whatever the date written on the claim.

4.3 **Filing window.** A claim must be filed within 120 days after the end of the deal's performance period. A deal that a claim references after its filing window has closed is not valid for the claim: its allowable amount on the claim is nil.

4.4 **Backup.**

| Deal type | Backup |
|---|---|
| Scan allowance | the Retailer's scan data: store, item, scan date and units |
| Bill-back allowance and percentage off list | the Retailer's records of Brightwater's invoices: invoice number, item, quantity, ship date and invoice date |
| Lump sum | proof of performance: for a display, a dated photograph or a store compliance report; for an advertisement, a tear sheet or a copy of the circular |

4.5 A deal number that is not one of the Retailer's deals supports nothing.

## 5. Validation and settlement

5.1 Brightwater validates each claim against the deals it references. The claim is approved up to its allowable amount, and the rest of the claim is disputed.

5.2 Brightwater re-bills a disputed amount to the Retailer.

5.3 **Write-off tolerance.** A claim that exceeds its allowable amount by no more than USD 25.00 is approved in full, and Brightwater writes off the difference. The tolerance does not apply to a claim whose allowable amount is nil.

## 6. Settlement notices and disputes

6.1 Brightwater sends the Retailer a settlement notice for the claims it settles each month.

6.2 The Retailer may dispute a settlement in writing within 60 days of the settlement notice, stating the claims and the amounts it disputes.

6.3 A settlement, or any part of a settlement, that is not disputed within that period is final and binding on both parties.

6.4 A dispute is resolved under these terms, the Retailer's deal sheets and deal amendments, and the documents they refer to.
