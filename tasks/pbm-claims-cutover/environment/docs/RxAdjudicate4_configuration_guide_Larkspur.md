# RxAdjudicate 4: configuration guide, Larkspur Health Plan

| | |
|---|---|
| Vendor | Corvane Health Systems |
| Product | RxAdjudicate 4 pharmacy claim adjudication engine |
| Customer profile | LARKSPUR-2026 |
| Document revision | 2026-03-20 (profile update for Amendment 1) |

This guide describes how RxAdjudicate 4 adjudicates Larkspur's pharmacy claims under the LARKSPUR-2026 profile.

---

## 1. Reading the claim file

1.1 RxAdjudicate 4 reads each row of `claims.csv` as one claim, and the pharmacy channel from `batch.json`.

1.2 NDCs are read as 11-digit codes. The price file supplies each NDC's GPI, brand/generic status and AWP.

1.3 Compound claims (compound code `2`): RxAdjudicate 4 reads the claim's ingredient records from `compounds.csv`. All ingredients are priced.

1.4 A blank DAW code is read as `0`.

1.5 The submitted U&C price always takes part in the lesser-of comparison.

## 2. Formulary and edits

2.1 Tiers, prior authorization, step therapy and quantity limits are loaded from the LHP Formulary 2026 file.

2.2 Edits run in this order: coverage (`70`), prior authorization (`75`), step therapy (`608`), quantity limit (`76`).

2.3 Quantity limits are counted per calendar month: the quantity of the member's paid fills of the drug in the month of the fill date, plus the claim's quantity.

2.4 Step therapy looks back 180 days in the member's paid claims.

## 3. Pricing

3.1 Ingredient cost follows the network pricing schedule: brand AWP less the channel's brand discount; generic the lower of the discounted AWP and the MAC price.

3.2 MAC list: LHP-MAC-2026-07.

3.3 The claim is paid at the lower of the U&C price and the ingredient cost plus the dispensing fee. When the U&C price is lower, the dispensing fee is still paid in full and the ingredient cost is the U&C price less the fee.

3.4 Compounds: the compound fee ($12.00) is added to the channel's generic dispensing fee.

## 4. Member cost share

4.1 Copays: tier 1 $8, tier 2 $45.

4.2 Coinsurance: tier 3 30% ($40 to $90), tier 4 40% ($60 to $175), tier 5 25% ($100 to $300).

4.3 Coinsurance is rounded to the cent with round-half-to-even (banker's rounding), then held between the minimum and the maximum.

4.4 Deductible $300 (tiers 3 to 5 only) and out-of-pocket maximum $2,800, per member per plan year. When a claim reaches the out-of-pocket maximum, the member pays only what is left to reach it, deductible first.

4.5 When a claim meets the deductible, the coinsurance applies to the rest of the allowed amount, held between the minimum and the maximum, and never more than that rest.

4.6 DAW `2`: the generic's cost share plus the brand's ingredient cost less the generic's. The difference is not counted in the accumulators.

4.7 Days' supply multipliers: retail and specialty 35 to 60 days 2 ×, 61 to 90 days 3 ×; mail 35 to 90 days 2 ×.

## 5. Accumulators

5.1 Within a batch, RxAdjudicate 4 applies claims to the member accumulators in fill-date order (chronologically), whatever the order of the claim file.

5.2 Rejected claims do not update the accumulators or the claims history.

## 6. Amounts and output

6.1 Every computed amount is rounded to the cent with round-half-to-even.

6.2 RxAdjudicate 4 writes one result row per claim. A rejected claim has zero amounts and its reject code.
