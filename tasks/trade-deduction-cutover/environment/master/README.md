# Brightwater master data

- `BWP_Item_Master.csv`: every Brightwater item: `item_no`, `brand`, `description`, `size`, `case_pack` (consumer
  units in a shipping case), `unit_upc` (the consumer unit's 12-digit UPC-A), `case_gtin` (the shipping case's
  14-digit GTIN), `status`.
- `BWP_Price_List_2026.csv`: Brightwater's list prices per case: `item_no`, `description`, `list_price_case` (US
  dollars), `effective_from`. A price applies from its `effective_from` date until the item's next price.
