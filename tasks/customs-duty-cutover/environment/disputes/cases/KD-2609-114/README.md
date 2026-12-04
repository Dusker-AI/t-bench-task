# Broker export: field dictionary

A batch is one customs broker's export of the consumption entries it filed for Kestrel Home Goods, usually covering one week.

| File | Contents |
|---|---|
| `batch.json` | `batch_id`, `broker`, `broker_office`, `filer_code`, `importer`, `importer_number`, `ports` (CBP port codes), `first_entry_date`, `last_entry_date` |
| `entries.csv` | one row per entry: `entry_no`, `entry_type` (`01`: formal consumption entry), `port_of_entry` (CBP port code), `mode_of_transport` (CBP code: `10` and `11` vessel, `30` truck, `40` air), `country_of_export`, `export_date`, `import_date` (date the carrier arrived), `entry_date` (date of entry), `carrier`, `bill_of_lading` |
| `lines.csv` | one row per entry line: `entry_no`, `line_no`, `hts_number`, `description`, `country_of_origin`, `spi` (special program indicator claimed; blank if none), `invoice_value` (in `currency`), `currency` (ISO 4217 code), `quantity`, `metal_content_value`, `ch99_numbers` |

- `quantity` is the quantity in the HTS unit of quantity followed by the unit (`NO`, `DOZ`, `KG`, `M2`), as the broker's system writes it.
- `metal_content_value` is the value of the steel or aluminum content of the article, in `currency`, where the broker reported one.
- `ch99_numbers` lists the Chapter 99 headings reported for the line, separated by `;`, in the order the broker's system writes them. The Chapter 99 extract in `/app/tariff/` lists the headings.
- Dates are ISO dates (`YYYY-MM-DD`).
