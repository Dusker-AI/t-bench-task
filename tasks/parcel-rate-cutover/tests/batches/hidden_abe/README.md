# Batch directory: field dictionary

A batch is one distribution centre's packages for a week, with the CPS tables in force for that week.

| File | Contents |
|---|---|
| `batch.json` | `batch_id`, `warehouse`, `origin_zip` (where every package ships from), `first_ship_date`, `last_ship_date` |
| `packages.csv` | one row per package: `shipment_id`, `package_no`, `ship_date`, `service` (`GND`, `2DA`, `NDA`), `dest_zip`, `residential` (`Y`/`N`), `weight_lb`, `length_in`, `width_in`, `height_in`, `declared_value` (USD, blank if none; set on the first package of a shipment), `options` |
| `tables/rates.csv` | CPS list rates: `service`, `zone`, `weight_lb`, `list_rate` |
| `tables/zones.csv` | CPS zone chart: `origin_zip3`, `dest_zip3_low`, `dest_zip3_high`, `zone` |
| `tables/areas.csv` | delivery area ZIP codes: `zip5`, `area` (`DAS` or `EDAS`) |
| `tables/fuel.csv` | published fuel surcharge percentages: `effective_date`, `ground_pct`, `air_pct` |

- `weight_lb` and the dimensions are as the warehouse scale and dimensioner measured them (decimals).
- `options` lists the package's service options as CPS codes separated by `;`, in the order the warehouse system writes them. The CPS Service Guide lists the codes.
- A shipment can have several packages, numbered from 1.
