# Continental Parcel Service: Service Guide and Rates 2026

| | |
|---|---|
| Publisher | Continental Parcel Service (CPS) |
| Effective | Packages tendered on or after 2026-01-05 |
| Amended by | CPS bulletins (`/app/bulletins/`) |

This guide sets CPS's charges for small packages. A shipper's agreement with CPS can change the prices and the dimensional weight divisor (section 3.3).

---

## 1. Services and tables

1.1 Services: `GND` (Ground), `2DA` (2nd Day Air) and `NDA` (Next Day Air). `2DA` and `NDA` are the **air services**.

1.2 The rate tables are published with every batch:
- `rates.csv`: list rate by service, zone and billable weight;
- `zones.csv`: the zone (2–8) for each origin ZIP3 and destination ZIP3 range;
- `areas.csv`: delivery area ZIP codes;
- `fuel.csv`: weekly fuel surcharge percentages.

1.3 The zone is read from the zone chart for the origin ZIP3 and the destination ZIP3.

## 2. Tender date

2.1 CPS picks up Monday through Saturday. A package with a Sunday ship date is tendered to CPS the next day, Monday.

2.2 The tender date decides which fuel surcharge percentage (section 6) and which bulletins apply.

## 3. Billable weight

3.1 **Actual weight:** any fraction of a pound is rounded up to the next whole pound.

3.2 **Dimensions:** length, width and height, each measured to the nearest whole inch. Length is the longest side, width the second-longest.

3.3 **Dimensional weight:** length × width × height in cubic inches, divided by the DIM divisor of 139, with any fraction rounded up to the next whole pound.

3.4 **Billable weight:** the greater of the actual weight and the dimensional weight. The maximum is 150 pounds.

## 4. Transportation charge

4.1 The transportation charge is the list rate for the service, zone and billable weight, less the shipper's agreement discount, and not less than the agreement's minimum charge.

## 5. Surcharges

5.1 **Residential surcharge:** charged when a delivery is made to a residence. Ground: $5.85. Air services: $6.20.

5.2 **Delivery area surcharges:** charged per package when the destination ZIP code is listed in `areas.csv`.

| Area | Commercial delivery | Residential delivery |
|---|---|---|
| `DAS` (delivery area) | $4.20 | $5.60 |
| `EDAS` (extended delivery area) | $5.15 | $7.40 |

5.3 **Additional handling (`AHS`):** one charge per package.
- Actual weight over 50 pounds: $27.50.
- Otherwise, length over 48 inches, or width over 30 inches (section 3.2): $18.75.

5.4 **Options.** The shipper requests options with these codes.

| Code | Option | Charge per package |
|---|---|---|
| `SIG` | Signature required | $6.95 |
| `ASR` | Adult signature required | $8.15. A package with `ASR` is not also charged `SIG`. |
| `SAT` | Saturday delivery | $16.00, air services only. Ignored on Ground. |
| `ACC` | Address correction | $21.00 |
| `NTF` | Delivery notification | No charge |
| `RTL` | Return label enclosed | No charge |
| `PRF` | Proof of delivery by email | No charge |
| `CRB` | Carbon-neutral shipping | No charge in 2026 |

5.5 **Declared value (`DVC`):** for a package declared above $100, $1.15 for each $100, or portion of $100, above the first $100.

## 6. Fuel surcharge

6.1 The fuel surcharge is a percentage. CPS publishes a Ground percentage and an air percentage each week in `fuel.csv`. A row applies from its `effective_date` until the next row's.

6.2 The percentage in effect on the tender date applies. It is charged on the transportation charge and on every surcharge, except declared value and address correction.

## 7. Peak surcharges

7.1 CPS announces peak surcharges by bulletin.
