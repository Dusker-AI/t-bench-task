#!/bin/bash
# Reference solution: install the CTP-2026 calculator (DutyCalc 5 behaviour kept where the documents leave details
# open) with copies of the agent-visible reference tables, then run it on the visible batch as a smoke test.
set -euo pipefail
rm -rf /app/dutycalc
cp -r /solution/dutycalc /app/dutycalc
mkdir -p /app/dutycalc/reference
cp /app/tariff/hts_extract.csv /app/dutycalc/reference/hts_extract.csv
cp /app/fx/certified_rates_2026Q3.csv /app/dutycalc/reference/certified_rates.csv
find /app/dutycalc -name '__pycache__' -prune -exec rm -rf {} +
cd /app && python3 -m dutycalc /app/data --out /app/output/duties.csv
