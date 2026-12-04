# Northgate Telecom: Surcharge Schedule 2026

| | |
|---|---|
| Document | NGT-SUR-2026 |
| Issued | 2026-02-27 |
| Effective | Calls from 2026-04-01 |
| Under | Wholesale Voice Interconnect Agreement, standard terms (2024 edition), clause 5 |

---

## 1. Non-EEA origin surcharge (NEO)

1.1 Mobile network operators in the European Economic Area (EEA) charge a higher termination rate for calls that originate outside the EEA. Northgate passes this cost on as the NEO surcharge.

1.2 NEO applies to a Call that:
- is rated at a deck code of destination class `MOBILE` whose country is an EEA country (section 2); and
- originates outside the EEA.

1.3 A Call's origin is the `origin_country` in its CDR. A Call whose CDR has no origin country (for example, because the caller's number was withheld) is treated as originating outside the EEA.

1.4 NEO is USD 0.0120 per minute of the Call's billed duration.

1.5 The invoice shows NEO on a separate surcharge line, with code `NEO`.

## 2. EEA countries

Austria (`AT`), Belgium (`BE`), Bulgaria (`BG`), Croatia (`HR`), Cyprus (`CY`), Czechia (`CZ`), Denmark (`DK`), Estonia (`EE`), Finland (`FI`), France (`FR`), Germany (`DE`), Greece (`GR`), Hungary (`HU`), Iceland (`IS`), Ireland (`IE`), Italy (`IT`), Latvia (`LV`), Liechtenstein (`LI`), Lithuania (`LT`), Luxembourg (`LU`), Malta (`MT`), the Netherlands (`NL`), Norway (`NO`), Poland (`PL`), Portugal (`PT`), Romania (`RO`), Slovakia (`SK`), Slovenia (`SI`), Spain (`ES`) and Sweden (`SE`).

The United Kingdom, Switzerland, the Isle of Man, Guernsey and Jersey are not EEA countries.
