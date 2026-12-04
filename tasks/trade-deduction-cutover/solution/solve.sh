#!/bin/bash
# Reference solution: install the BWP-DED-2026 deduction engine (ClaimLedger 5 behaviour kept where the documents are
# silent), with Brightwater's item master and price list copied into the package, then run it on the visible batch
# as a smoke test.
set -euo pipefail
rm -rf /app/dedcheck
cp -r /solution/dedcheck /app/dedcheck
cp /app/master/BWP_Item_Master.csv /app/dedcheck/BWP_Item_Master.csv
cp /app/master/BWP_Price_List_2026.csv /app/dedcheck/BWP_Price_List_2026.csv
find /app/dedcheck -name '__pycache__' -prune -exec rm -rf {} +
mkdir -p /app/output
cd /app && python3 -m dedcheck /app/data --out /app/output/settlement.json
