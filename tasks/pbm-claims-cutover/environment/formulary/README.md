# LHP Formulary 2026

`LHP_Formulary_2026.csv` lists every covered drug product, effective for fills from 2026-01-01. Amendment 2 (`/app/plan/`) changes the tier of some products from 2026-11-01.

| Column | Meaning |
|---|---|
| `gpi` | 14-digit Generic Product Identifier of the drug. Brand and generic products of the same drug share it. |
| `brand_generic` | `B` brand, `G` generic, as in the price file |
| `drug` | label name |
| `tier` | 1 to 5 (Plan Design Summary section 2) |
| `prior_auth` | `Y` if prior authorization is required |
| `ql_quantity`, `ql_days` | quantity limit: at most `ql_quantity` units per `ql_days` days; blank if none |
| `step_prerequisites` | GPIs of the prerequisite drugs, separated by `;`; blank if the product has no step therapy |

A product (GPI and brand/generic status) that is not in this list is not covered.
