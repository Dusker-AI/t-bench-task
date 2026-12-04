# Larkspur Pharmacy Network: Pricing Schedule 2026

| | |
|---|---|
| Effective | Fills from 2026-01-01 |
| Applies to | Every network retail, mail-order and specialty pharmacy |

---

## 1. Price sources

1.1 **AWP:** the average wholesale price per unit of the dispensed NDC, from the weekly price file (`tables/price_file.csv` in each batch).

1.2 **MAC:** Larkspur's maximum allowable cost per unit of a generic drug (by GPI), from the MAC list in force on the fill date (`tables/mac_list.csv`). A MAC list is in force from its `effective_date` until the next list's `effective_date`.

1.3 **U&C:** the pharmacy's usual and customary price for the fill, as submitted on the claim.

## 2. Ingredient cost and dispensing fee

2.1 Brand products (`B`): AWP × quantity, less the brand discount.

2.2 Generic products (`G`): the lower of AWP × quantity less the generic discount, and MAC × quantity. A generic with no MAC is priced at the discounted AWP.

| Channel | Brand discount | Generic discount | Dispensing fee, brand | Dispensing fee, generic |
|---|---|---|---|---|
| `RETAIL` | AWP − 17% | AWP − 78% | $1.25 | $1.75 |
| `MAIL` | AWP − 22% | AWP − 82% | $0.00 | $0.00 |
| `SPECIALTY` | AWP − 16% | AWP − 75% | $7.50 | $7.50 |

## 3. Lesser of

3.1 A claim is paid at the lower of:
- the U&C price;
- the ingredient cost plus the dispensing fee.

## 4. Compounds

4.1 Compounds are priced under the Compound Policy.
