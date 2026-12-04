# Meridian Outfitters: Parcel Rating Policy MRP-2026

| | |
|---|---|
| Document | MRP-2026 |
| Owner | Transportation Finance |
| Applies to | Expected CPS charges for every package Meridian ships, used for carrier invoice audit |
| Effective | Packages tendered on or after 2026-11-16 |

---

## 1. Authority

1.1 These documents govern every rule they state:
- the CPS Service Guide 2026 (`/app/tariff/`);
- CPS bulletins (`/app/bulletins/`);
- the Meridian–CPS Agreement in force (`/app/contract/`).

The Agreement prevails over the Service Guide. A later bulletin prevails over an earlier one, to the extent the later bulletin says.

1.2 Some things these documents leave to the rating system. The replacement rater must do them exactly as ShipRate 6, Meridian's rating system since 2025, does:
- how a package's details are read from the warehouse manifest;
- every calculation detail the documents leave open, including how measurements and amounts are rounded, how a ZIP code on more than one list is treated, and whether a charge applies per package or per shipment.

The vendor's ShipRate 6 guide has not been maintained. Where the guide and ShipRate 6 differ, ShipRate 6's behaviour counts.

1.3 ShipRate 6 is still configured with Agreement Amendment 2 and bulletin B-2026-14. Where those differ from the documents in 1.1, the documents in 1.1 govern.

## 2. Expected charges

2.1 Each package gets one charge line per charge code with a non-zero amount:
- `BASE`: transportation charge;
- `RES`, `DAS`, `EDAS`, `AHS`, `SIG`, `ASR`, `SAT`, `ACC`, `DVC`: Service Guide sections 5.1–5.5;
- `PEAK_RES`, `PEAK_AHS`: bulletins;
- `FUEL`: Service Guide section 6.

2.2 Every amount is in US dollars, to the cent.

## 3. Revision history

| Version | Date | Change |
|---|---|---|
| MRP-2026 | 2026-11-16 | Agreement Amendment 3 and bulletin B-2026-15; section 1.2 added for the ShipRate 6 replacement. |
| MRP-2025 | 2025-09-01 | ShipRate 6 go-live with Agreement Amendment 2. |
