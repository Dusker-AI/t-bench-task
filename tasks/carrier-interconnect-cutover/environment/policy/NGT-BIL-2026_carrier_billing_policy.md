# Northgate Telecom: Carrier Billing Policy NGT-BIL-2026

| | |
|---|---|
| Document | NGT-BIL-2026 |
| Owner | Carrier Billing, Northgate Telecom Inc. |
| Applies to | Invoices to wholesale voice customers, for billing months from 2026-10 |
| Effective | 2026-11-16 |

---

## 1. Authority

1.1 These documents govern every rule they state, applied to a period's files as 1.2 says:
- the Wholesale Voice Interconnect Agreement, standard terms (2024 edition), and its Amendments 1 and 2 (`/app/agreements/`), with each customer's schedule (the period's `customer.json`), rate deck (`deck.csv`) and rate notifications (`notifications.csv`);
- the Surcharge Schedule 2026 and its Amendment 1 (`/app/surcharges/`);
- the Time Bands and Billing Calendar 2026 (`/app/calendar/`);
- the FX Policy and Northgate's FX rate table (`/app/fx/`).

A later amendment prevails over an earlier document, to the extent the amendment says.

1.2 Some things these documents leave to the billing system. The replacement must do them exactly as TariffLine 6, Northgate's rating engine since 2018, does:
- how CDR files and rate decks are read, including how a dialled number is normalised and which deck entry it is matched to;
- every calculation detail the documents leave open, including how a call's duration is rounded to billing increments, how charges are rounded, how a call that crosses a time-band boundary is rated, and tie-breaks between deck entries.

The documents' terms apply to a period's files as TariffLine 6 reads them. The rate of a call (Agreement clause 3.1), for example, is the rate of the deck entry that TariffLine 6 matches the call's dialled number to. Northgate's customers have settled TariffLine 6's invoices on that basis: under the interconnect agreements an invoice that is not disputed within 30 days is final, and customers reconcile their own rating against Northgate's invoices. The replacement must not change those results: a different reading would need a change to the interconnect agreements, not a new billing system.

The vendor's TariffLine 6 guide has not been maintained. Where the guide and TariffLine 6 differ, TariffLine 6's behaviour counts.

1.3 TariffLine 6's NORTHGATE-2026 profile was last updated in March 2026, for the Surcharge Schedule 2026.
- It applies every notified rate from the date the notification states, even when the Agreement's notice period means that an increase can take effect only later.
- It still runs the billing increments and the minimum charge of the 2024 standard terms: Amendments 1 and 2 were never loaded.
- It still runs the NEO surcharge rate of the Surcharge Schedule 2026 as issued: its Amendment 1 was never loaded.

Where these differ from the documents in 1.1, the documents in 1.1 govern.

## 2. Invoices

2.1 A billing period directory holds one customer's calls for one billing month. The replacement rates every call in the period's CDR files and writes the customer's invoice for the month.

2.2 For every call, the invoice file states:
- `prefix` and `destination`: the deck code the call is rated at, and its destination;
- `band`: the time band the call is rated in (`PEAK` or `OFFPEAK`);
- `billed_seconds`: the call's billed duration;
- `charge`: the call's charge, to four decimals;
- `surcharge`: the call's surcharges, to four decimals (`0.0000` if none).

A call whose dialled number matches no deck code is listed with `prefix`, `destination` and `band` null, and is not charged.

2.3 The invoice has one line for each destination, time band and rate per minute of the period's charged calls. A line states the number of `calls`, the billed `minutes` (the calls' billed seconds ÷ 60, rounded half up to two decimals) and the `amount`. Surcharges are shown on separate lines, one for each surcharge code and rate.

2.4 The invoice `total` is the sum of the amounts of the invoice lines and the surcharge lines.

2.5 Charges, rates, amounts and the total are in the customer's invoice currency (FX Policy). Amounts and the total are to the cent; rates are to four decimals.

## 3. Invoice file

3.1 The invoice of one billing period is written as one JSON object. The values below show the format only.

```json
{
  "period_id": "NGC-0418-202610",
  "customer_id": "NGC-0418",
  "invoice_currency": "USD",
  "calls": [
    {"call_id": "NYC1-2610-0000417", "prefix": "639", "destination": "Philippines - Mobile", "band": "PEAK",
     "billed_seconds": 120, "charge": "0.2170", "surcharge": "0.0000"}
  ],
  "lines": [
    {"destination": "Philippines - Mobile", "band": "PEAK", "rate": "0.1085", "calls": 214, "minutes": "702.40",
     "amount": "76.21"}
  ],
  "surcharges": [
    {"code": "NEO", "rate": "0.0120", "calls": 80, "minutes": "190.50", "amount": "2.29"}
  ],
  "total": "1043.87"
}
```

## 4. Revision history

| Version | Date | Change |
|---|---|---|
| NGT-BIL-2026 | 2026-11-16 | Amendments 1 and 2, Surcharge Schedule Amendment 1 and FX Policy revision 2; sections 1.2, 2 and 3 added for the TariffLine 6 replacement. |
| NGT-BIL-2024 | 2024-01-01 | Standard terms (2024 edition). |
| NGT-BIL-2018 | 2018-03-01 | Customer invoicing on TariffLine 6. |
