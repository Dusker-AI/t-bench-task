#!/bin/bash
# Reference solution: install the compliant editor (CEP-4.2 + B-2026-10A/10B, legacy behaviour kept where
# the documents are silent) over the deployed one, then run it on the visible batch as a smoke test.
set -euo pipefail
rm -rf /app/editor
cp -r /solution/editor /app/editor
find /app/editor -name '__pycache__' -prune -exec rm -rf {} +
cd /app && python3 -m editor --data /app/data --out /app/output/edit_decisions.csv
