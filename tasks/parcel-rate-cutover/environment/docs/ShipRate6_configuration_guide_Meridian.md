# ShipRate 6: configuration guide, Meridian Outfitters

| | |
|---|---|
| Vendor | Parcelogic |
| Product | ShipRate 6 small-package rating engine |
| Customer profile | MERIDIAN-CPS, configured for Agreement Amendment 2 |
| Document revision | 2025-08-22 |

This guide describes how ShipRate 6 rates Meridian's CPS packages. It was written for go-live.

---

## 1. Reading the manifest

1.1 ShipRate 6 reads each package row of the warehouse manifest.

1.2 Weights are rounded up to the next whole pound.

1.3 Each dimension is rounded up to the next whole inch. The dimensions are then sorted, longest first, for the length and width tests.

1.4 ShipRate 6 reads every option code listed on a package. Codes are compared without regard to case or surrounding spaces.

## 2. Zones and rates

2.1 The zone comes from the CPS zone chart for the origin ZIP3 and the destination ZIP3.

2.2 The list rate comes from the CPS rate table for the service, zone and billable weight.

## 3. Agreement values (MERIDIAN-CPS profile)

3.1 Discounts: Ground 28% (zones 2–4) and 32% (zones 5–8), 2nd Day Air 20%, Next Day Air 25%.

3.2 Minimum transportation charge: Ground $8.95, 2nd Day Air $17.80, Next Day Air $23.40.

3.3 DIM divisor: 139 for all services.

3.4 Residential surcharge discount: 25%. No fuel surcharge discount.

## 4. Surcharges

4.1 The residential surcharge is charged once per shipment.

4.2 A ZIP code on both the DAS and the EDAS lists is charged DAS.

4.3 Additional handling, options and declared value follow the CPS Service Guide. `ASR` replaces `SIG`. `SAT` is ignored on Ground.

4.4 Peak surcharges are loaded from CPS bulletin B-2026-14.

## 5. Fuel

5.1 The fuel percentage is taken from the CPS fuel table for the tender date. A Sunday ship date is tendered on Monday.

5.2 Fuel applies to the transportation charge and every surcharge except declared value and address correction.

## 6. Amounts

6.1 Every computed amount is rounded to the cent with round-half-to-even (banker's rounding).

6.2 ShipRate 6 writes one line per package and charge code with a non-zero amount.
