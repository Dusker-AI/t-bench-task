#!/bin/bash
# Reference solution: install the NGT-BIL-2026 billing engine (TariffLine 6 behaviour kept where the documents are
# silent), with Northgate's FX rate table copied into the package, then run it on the visible period as a smoke test.
set -euo pipefail
rm -rf /app/carrierbill
cp -r /solution/carrierbill /app/carrierbill
cp /app/fx/NGT_fx_rates.csv /app/carrierbill/fx_rates.csv
find /app/carrierbill -name '__pycache__' -prune -exec rm -rf {} +
mkdir -p /app/output
cd /app && python3 -m carrierbill /app/data --out /app/output/invoice.json
