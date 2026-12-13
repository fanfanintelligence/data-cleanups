#!/usr/bin/env bash
# Run all three demos end to end, then the full test suite.
set -euo pipefail
cd "$(dirname "$0")"

echo "=== [1/3] excel-cleanup ==="
python3 excel-cleanup/make_dirty_input.py
python3 excel-cleanup/cleanup.py

echo "=== [2/3] csv-etl ==="
python3 csv-etl/etl.py

echo "=== [3/3] data-report ==="
python3 data-report/generate_data.py
python3 data-report/report.py

echo "=== tests ==="
python3 -m pytest excel-cleanup/tests csv-etl/tests data-report/tests -q
