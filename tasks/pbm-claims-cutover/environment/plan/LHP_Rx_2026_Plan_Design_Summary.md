# Larkspur Choice Rx 2026: Plan Design Summary

| | |
|---|---|
| Plan | Larkspur Choice Rx (group pharmacy benefit) |
| Plan year | 2026-01-01 to 2026-12-31 |
| Amended by | Amendments 1 to 3 (`/app/plan/`) |

---

## 1. Pharmacies

1.1 Members fill prescriptions at network retail pharmacies (channel `RETAIL`), at the Larkspur Home Delivery mail-order pharmacy (`MAIL`) and at network specialty pharmacies (`SPECIALTY`). A batch's `channel` says which kind of pharmacy filled its claims.

## 2. Covered drugs and tiers

2.1 Every covered drug product is on the LHP Formulary 2026 at one of five tiers:

| Tier | Name |
|---|---|
| 1 | Generic |
| 2 | Preferred brand |
| 3 | Non-preferred brand and non-preferred generic |
| 4 | Non-preferred high cost |
| 5 | Specialty |

2.2 The formulary lists brand and generic products of the same drug separately. A claim's product is the GPI and brand/generic status of the dispensed NDC in the price file. A product that is not on the formulary is not covered (reject code `70`).

2.3 Compounded prescriptions are covered at tier 3 (Compound Policy).

## 3. Member cost share per fill

3.1 For a supply of up to 34 days the member pays:

| Tier | Member pays |
|---|---|
| 1 | $10 copay |
| 2 | $40 copay |
| 3 | 30% coinsurance, at least $40 and at most $90 |
| 4 | 40% coinsurance, at least $60 and at most $150 |
| 5 | 25% coinsurance, at least $100 and at most $250 |

3.2 Coinsurance is a percentage of the claim's allowed amount (ingredient cost plus dispensing fee).

3.3 The member never pays more than the allowed amount the cost share is computed on.

3.4 **Longer supplies.** The copays and the coinsurance minimums and maximums in 3.1 are for up to 34 days. For a longer supply they are multiplied:

| Channel | 35 to 60 days | 61 to 90 days |
|---|---|---|
| Retail and specialty | 2 × | 3 × |
| Mail order | 2 × | 2 × |

The 2 × for up to 90 days is the mail-order benefit. It does not apply at retail pharmacies. Coinsurance percentages do not change with the supply.

## 4. Deductible

4.1 $300 per member per plan year.

4.2 Only tiers 3, 4 and 5 are subject to the deductible. Tier 1 and tier 2 fills pay their copay from the first fill of the year.

4.3 Until the deductible is met, the member pays the allowed amount of a tier 3, 4 or 5 fill toward the deductible. Once it is met, the tier's coinsurance applies.

## 5. Out-of-pocket maximum

5.1 $2,800 per member per plan year. The deductible, copays and coinsurance count toward it.

5.2 Once the out-of-pocket maximum is met, the member pays nothing for covered drugs for the rest of the plan year, except DAW penalties (section 6).

## 6. Dispense as written (DAW)

6.1 When the prescriber allows substitution but the member asks for the brand of a drug that has a generic (DAW code `2`), the member pays:
- the cost share of the generic product: its tier, computed on the generic's allowed amount; plus
- the DAW penalty: the brand's ingredient cost minus the generic's ingredient cost.

6.2 The generic's ingredient cost is the MAC price for the quantity dispensed. The generic's allowed amount is that ingredient cost plus the claim's dispensing fee.

6.3 The DAW penalty counts toward neither the deductible nor the out-of-pocket maximum. It is charged even after the out-of-pocket maximum is met.

6.4 With DAW code `1` (brand medically necessary) the brand is covered at its own tier, with no penalty.

## 7. Coverage edits

7.1 **Prior authorization.** A product with `prior_auth` = `Y` on the formulary needs a prior authorization number on the claim; otherwise the claim rejects with `75`.

7.2 **Step therapy.** A product with `step_prerequisites` on the formulary is covered only if the member has a paid claim for one of the prerequisite drugs (by GPI) in the 180 days before the fill, in the claims history or in the batch; otherwise the claim rejects with `608`.

7.3 **Quantity limits.** A product with a quantity limit (`ql_quantity` units per `ql_days` days) is limited for the drug as a whole: brand and generic products with the same GPI count together. If the member's paid quantity for the drug in the period, plus the claim's quantity, is more than the limit, the claim rejects with `76`.

7.4 Edits are applied in this order, and the first that fails gives the reject code: not covered (`70`), prior authorization (`75`), step therapy (`608`), quantity limit (`76`).
