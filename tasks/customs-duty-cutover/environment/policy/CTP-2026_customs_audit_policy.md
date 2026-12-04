# Kestrel Home Goods: Customs Entry Audit Policy CTP-2026

| | |
|---|---|
| Document | CTP-2026 |
| Owner | Trade Compliance |
| Applies to | Post-entry audit of the consumption entries Kestrel's customs brokers file |
| Effective | Audits run on or after 2026-09-28 |

---

## 1. Purpose

1.1 Each customs broker sends Trade Compliance regular exports, usually weekly, of the entries it filed for Kestrel. For every entry line and every entry, the audit computes the duties and fees that should have been paid. Differences from what the broker filed are raised with the broker.

## 2. Authority

2.1 These documents govern every rule they state:
- the HTS extract (`/app/tariff/`): rates of duty, units of quantity and special programs;
- the Chapter 99 provisions in the extract, as modified by USTR notices (`/app/notices/`). A later notice prevails over an earlier one to the extent it says;
- CBP's user fee notice for the fiscal year of entry (`/app/fees/`);
- CBP's certified rates of exchange and the conversion rule (`/app/fx/`).

2.2 The documents leave some things to the duty engine. The replacement must do these exactly as DutyCalc 5, Kestrel's duty engine since 2021, does:
- how entries and lines are read from a broker's export;
- every calculation detail the documents leave open, including how amounts are rounded, where minimums and maximums apply, and how an entry's fees are allocated to its lines.

The vendor's DutyCalc 5 guide has not been maintained since 2024. Where the guide and DutyCalc 5 differ, DutyCalc 5's behaviour counts.

2.3 DutyCalc 5's tariff data was last updated with HTS 2026 Revision 12. It does not have the USTR notices published on 2026-07-21, 2026-08-25 and 2026-09-08. It still runs CBP's FY2025 fee table, and it converts foreign currency at the rate for the date of entry. Where these differ from the documents in 2.1, the documents in 2.1 govern.

2.4 The audit does not review classification. Each line's HTS number, country of origin and special program claim are taken as filed.

## 3. Expected amounts

3.1 Each entry line gets one amount per code:
- `DUTY`: regular duty at the HTS column 1 rate. A line that claims a special program listed for its subheading takes the Special rate;
- `S301`: Section 301 additional duty (Chapter 99, subchapter III);
- `S232`: Section 232 additional duty (Chapter 99, subchapter III);
- `MPF`: the line's merchandise processing fee;
- `HMF`: the line's harbor maintenance fee.

3.2 Each entry gets its fees: `MPF` and `HMF`.

3.3 Every amount is in US dollars, to the cent.

## 4. Revision history

| Version | Date | Change |
|---|---|---|
| CTP-2026 | 2026-09-28 | Replacement of DutyCalc 5: sections 2.2 and 2.3 added. USTR notices of July to September 2026; FY2026 fee notice. |
| CTP-2025 | 2025-01-06 | HTS 2025; FY2025 fee notice. |
| CTP-2021 | 2021-03-01 | DutyCalc 5 go-live. |
