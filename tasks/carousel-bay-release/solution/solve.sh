#!/bin/bash
set -euo pipefail
cp -R /solution/planner/. /app/planner/
cd /app
python3 -m planner --scenario /app/data --out /app/output/plan.jsonl
