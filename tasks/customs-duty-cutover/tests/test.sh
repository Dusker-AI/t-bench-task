#!/bin/bash
set -euo pipefail

chmod -R go-rwx /tests
mkdir -p /logs/verifier
chmod 700 /logs/verifier
rm -f /logs/verifier/reward.txt /logs/verifier/details.json
PYTHONDONTWRITEBYTECODE=1 python3 /tests/check.py
test -s /logs/verifier/reward.txt
