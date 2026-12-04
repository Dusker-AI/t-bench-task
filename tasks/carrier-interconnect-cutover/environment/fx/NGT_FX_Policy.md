# Northgate Telecom: FX Policy for customer invoices

| | |
|---|---|
| Document | FIN-FX-03, revision 2 |
| Owner | Finance, Northgate Telecom Inc. |
| Applies to | Invoices in euros (EUR) or pounds sterling (GBP), for billing months from 2026-07 |
| Effective | 2026-07-01 |

---

1. Rate decks, rate notifications, the minimum charge per call and surcharges are in US dollars. A customer whose invoice currency is EUR or GBP is invoiced in that currency.

2. Every US dollar rate and amount used to rate the customer's calls (the deck and notified rates, the minimum charge per call and the surcharge rates) is converted into the invoice currency before the calls are rated: the US dollar value × the billing rate, rounded half up to four decimal places. The calls are then rated, and the invoice is computed, in the invoice currency.

3. The billing rate for a billing month is the rate in `NGT_fx_rates.csv` for the last business day of the month before the billing month. For example, the billing rate for August 2026 is the rate for 2026-07-31.

4. `NGT_fx_rates.csv` (in this folder) lists Northgate's published rates, for business days only: `rate_date`, `currency`, and `per_usd` (units of the currency for one US dollar).

5. Revision 1, for billing months before 2026-07, used the rate for the invoice date.
