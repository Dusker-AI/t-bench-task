#!/bin/bash
# Reference solution: install the LHP-RX-2026 auditor (RxAdjudicate 4 behaviour kept where the documents are
# silent), then run it on the visible batch as a smoke test.
set -euo pipefail
rm -rf /app/rxaudit
cp -r /solution/rxaudit /app/rxaudit
cp /app/formulary/LHP_Formulary_2026.csv /app/rxaudit/formulary.csv
find /app/rxaudit -name '__pycache__' -prune -exec rm -rf {} +
cd /app && python3 -m rxaudit /app/data --out /app/output/results.csv
