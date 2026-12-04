# TariffLine 6: configuration guide, Northgate Telecom

| | |
|---|---|
| Vendor | Corvane Systems |
| Product | TariffLine 6 wholesale voice rating engine |
| Customer profile | NORTHGATE-2026 |
| Document revision | 2026-03-12 (profile update for the Surcharge Schedule 2026) |

This guide describes how TariffLine 6 rates Northgate's wholesale voice calls and builds each customer's monthly invoice under the NORTHGATE-2026 profile.

---

## 1. Reading a billing period

1.1 TariffLine 6 reads `period.json`, the customer's schedule (`customer.json`), the rate deck, the rate notifications and each CDR file that `period.json` lists.

1.2 Dialled numbers are read in international form. A leading `+` or `00` is removed.

1.3 A dialled number written with the national trunk prefix 0 after the country code (for example `+44 0 20 7946 0000`) is normalised by removing that 0.

1.4 Each call is rated at the longest matching prefix in the customer's rate deck.

## 2. Rates and time bands

2.1 Rates come from the rate deck and the rate notifications. A notified rate applies from the effective date the notification states.

2.2 Peak and off-peak follow the Northgate billing calendar. Billing holidays are off-peak all day.

2.3 A call is rated in the time band in which it ends.

## 3. Billing increments and charges

3.1 Billing increments by destination class: `FIXED` 60/60, `MOBILE` 30/6, `PREMIUM` 1/1, `SATELLITE` 60/60.

3.2 Minimum charge per call: USD 0.0050.

3.3 Calls of zero seconds are not billed.

## 4. Surcharges and currency

4.1 NEO: USD 0.0120 per billed minute on calls to EEA mobile destinations that originate outside the EEA. A call without an origin country counts as originating outside the EEA.

4.2 For a customer invoiced in EUR or GBP, TariffLine 6 converts the US dollar rates at the billing rate of Northgate's FX Policy.

## 5. Amounts and the invoice

5.1 Call charges are accumulated without rounding. Amounts are rounded to the cent at invoice level.

5.2 TariffLine 6 writes one invoice line for each destination, time band and rate, and one surcharge line for each surcharge code and rate.
