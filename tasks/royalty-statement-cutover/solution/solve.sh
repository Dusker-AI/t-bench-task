#!/bin/bash
# Reference solution: install the HLM-ROY-2026 royalty engine (RoyaltyWorks 3 behaviour kept where the documents are
# silent), with the FX month-end table copied into the package, then run it on the visible period as a smoke test.
set -euo pipefail
rm -rf /app/royalties
cp -r /solution/royalties /app/royalties
cp /app/fx/HLM_month_end_rates.csv /app/royalties/fx_month_end_rates.csv
find /app/royalties -name '__pycache__' -prune -exec rm -rf {} +
mkdir -p /app/output
cd /app && python3 -m royalties /app/data --out /app/output/statements.json
