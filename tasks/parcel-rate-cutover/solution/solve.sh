#!/bin/bash
# Reference solution: install the MRP-2026 rater (ShipRate 6 behaviour kept where the documents are silent),
# then run it on the visible batch as a smoke test.
set -euo pipefail
rm -rf /app/rater
cp -r /solution/rater /app/rater
find /app/rater -name '__pycache__' -prune -exec rm -rf {} +
cd /app && python3 -m rater --batch /app/data --out /app/output/charges.csv
