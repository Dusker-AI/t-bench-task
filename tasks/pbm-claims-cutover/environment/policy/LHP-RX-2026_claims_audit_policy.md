# Larkspur Health Plan: Pharmacy Claims Audit Policy LHP-RX-2026

| | |
|---|---|
| Document | LHP-RX-2026 |
| Owner | Pharmacy Audit, Larkspur Health Plan |
| Applies to | Re-adjudication of the retail, mail-order and specialty pharmacy claims that Larkspur's pharmacy benefit manager paid in plan year 2026 |
| Effective | Audit cycles from 2026-10-01 |

---

## 1. Authority

1.1 These documents govern every rule they state:
- the Larkspur Choice Rx Plan Design Summary 2026 and its Amendments 1 to 3 (`/app/plan/`);
- the LHP Formulary 2026 (`/app/formulary/`), as amended;
- the Larkspur Pharmacy Network Pricing Schedule 2026, with the MAC lists it names, and the Compound Policy (`/app/pricing/`).

A later amendment prevails over an earlier document, to the extent the amendment says.

1.2 Some things these documents leave to the adjudication system. The replacement must do them exactly as RxAdjudicate 4, Larkspur's audit adjudication system since 2023, does:
- how claims are read from the pharmacy's claim file;
- every calculation detail the documents leave open, including rounding, how compounds are handled, the order in which claims update the member accumulators, and how quantity limits are counted.

The vendor's RxAdjudicate 4 guide has not been maintained. Where the guide and RxAdjudicate 4 differ, RxAdjudicate 4's behaviour counts.

1.3 RxAdjudicate 4's LARKSPUR-2026 profile was last updated for Amendment 1. It still runs the formulary as it was before Amendment 2, the copays of Amendment 1 (Amendment 3 was never loaded), and MAC list LHP-MAC-2026-07 for every fill. Where those differ from the documents in 1.1, the documents in 1.1 govern.

## 2. Audit results

2.1 Each claim gets one result:
- `ingredient_cost`: the allowed ingredient cost;
- `dispensing_fee`: the allowed dispensing fee, including any compound fee;
- `deductible`: the part of the claim applied to the member's deductible;
- `copay`: the rest of the member's cost share on the claim (copay or coinsurance), including any DAW penalty;
- `plan_paid`: `ingredient_cost + dispensing_fee - deductible - copay`;
- `reject_code`: the NCPDP reject code of a rejected claim, blank for a paid claim.

2.2 A rejected claim has every amount 0.00. It changes neither the member's accumulators nor the member's claims history.

2.3 The claims of a batch are adjudicated one after another. Each paid claim updates the member's deductible, out-of-pocket total and claims history before the next claim is adjudicated. A member's amounts before the batch are in the batch's `accumulators.csv` and `history.csv`.

2.4 Every amount is in US dollars, to the cent.

## 3. Revision history

| Version | Date | Change |
|---|---|---|
| LHP-RX-2026 | 2026-10-01 | Amendments 2 and 3 and MAC list LHP-MAC-2026-10; section 1.2 added for the RxAdjudicate 4 replacement. |
| LHP-RX-2025 | 2025-01-01 | Audit re-adjudication on RxAdjudicate 4. |
