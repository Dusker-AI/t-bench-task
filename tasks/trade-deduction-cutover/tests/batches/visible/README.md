# Deduction batch directory: field dictionary

A batch directory holds the deduction claims one retailer sent Brightwater in one month, with the retailer's schedule
under the Customer Trade Agreement, the retailer's deal sheets and their amendments, and the backup the retailer sent
with its claims.

| File | Contents |
|---|---|
| `batch.json` | `batch_id`, `retailer_id`, `batch_month` (`YYYY-MM`), `received_from` and `received_to` (the receipt dates the batch covers), and the batch's files: `claim_files`, `scan_files`, `shipment_files` and `proof_files` (paths relative to the directory) |
| `retailer.json` | the retailer's schedule under the Customer Trade Agreement: `retailer_id`, `name`, `channel`, `headquarters`, `agreement`, `terms`, `signed_date`, `stores`, `settlement_contact`, `remittance` |
| `deals.csv` | the retailer's deal sheets, one row per deal: `deal_no`, `retailer_id`, `event` (the promotion the deal belongs to), `deal_type` (`SCAN`, `BILLBACK`, `PCT_OFF_LIST` or `LUMP_SUM`), `rate` (US dollars per unit for `SCAN`, US dollars per case for `BILLBACK`, percent of the list price per case for `PCT_OFF_LIST`, the lump sum in US dollars for `LUMP_SUM`), `start_date` and `end_date` (the performance period, both days included), `cap` (the deal's maximum spend, US dollars), `settled_to_date` (US dollars settled against the deal before this batch), `issued_date`, `proof` (for a lump sum: `DISPLAY` or `AD`) |
| `deal_items.csv` | the eligible items of each deal: `deal_no`, `item_no` (Brightwater item number, as in the item master) |
| `deal_amendments.csv` | amendments to the retailer's deal sheets, one row per change: `amendment_id`, `deal_no`, `issued_date`, `effective_date`, `term` (`RATE` or `END_DATE`), `new_value` (the new rate, or the new end of the performance period) |
| `claims.csv` | the retailer's claims, one row per claim: `claim_id`, `retailer_id`, `claim_date` (the date on the retailer's claim), `received_date` (the date Brightwater received the claim with its backup), `claim_type` (the retailer's own category: `SCAN`, `BILLBACK`, `PROMO` or `MIXED`), `deal_refs` (the deal numbers the claim references, in the retailer's order, separated by semicolons or commas; a claim may reference several deals), `claimed_amount` (US dollars), `deduction_ref` (the retailer's payment reference) |
| `backup/scan_data.csv` | scan data from the retailer's registers, as the retailer's systems reported it (a store can report an item more than once for a day): `claim_id`, `store`, `upc` (the item's UPC as the retailer's systems report it), `scan_date`, `units` (consumer units sold) |
| `backup/shipments.csv` | the retailer's purchase records of Brightwater invoices: `claim_id`, `invoice_no`, `item_code` (the item's UPC or case GTIN as the retailer's systems record it), `pack` (the retailer's pack for the item), `uom` (`CS` cases or `EA` eaches), `qty`, `ship_date`, `invoice_date` |
| `backup/proof_of_performance.csv` | proof of performance for display and ad deals: `claim_id`, `deal_no`, `proof_type`, `performed_date`, `reference` |

- Every claim in the claim files was received within the batch's receipt dates.
- Brightwater's item master and price list (`/app/master/`) identify the items and give their case packs and list
  prices.
