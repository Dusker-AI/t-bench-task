# Batch directory: field dictionary

A batch is one pharmacy's paid claims for an audit period, with the member accumulators, the members' claims
history and the price tables in force for that period.

| File | Contents |
|---|---|
| `batch.json` | `batch_id`, `pharmacy`, `ncpdp_id`, `channel` (`RETAIL`, `MAIL` or `SPECIALTY`), `first_fill_date`, `last_fill_date`, `accumulators_as_of` |
| `claims.csv` | one row per claim: `claim_id`, `member_id`, `rx_number`, `fill_number`, `fill_date`, `ndc` (11 digits; `00000000000` on a compound), `compound_code` (`1` not a compound, `2` compound), `quantity` (metric decimal quantity), `days_supply`, `daw_code` (NCPDP dispense-as-written code), `prior_auth` (prior authorization number, blank if none), `usual_customary` (the pharmacy's usual and customary price, as submitted) |
| `compounds.csv` | the ingredient records of each compound claim: `claim_id`, `ndc`, `quantity`, in the order the pharmacy submitted them |
| `accumulators.csv` | each member's plan-year amounts before this batch: `member_id`, `deductible_met`, `oop_met` |
| `history.csv` | the members' paid claims in the 180 days before this batch, at any pharmacy: `member_id`, `fill_date`, `ndc`, `quantity`, `days_supply` |
| `tables/price_file.csv` | the weekly drug price file: `ndc`, `gpi`, `description`, `brand_generic` (`B` brand, `G` generic), `unit`, `awp_unit_price` |
| `tables/mac_list.csv` | Larkspur's MAC lists: `mac_list`, `effective_date`, `gpi`, `mac_unit_price` |

- `claims.csv` lists the claims in the order of the pharmacy's claim file.
- Money amounts are in US dollars.
