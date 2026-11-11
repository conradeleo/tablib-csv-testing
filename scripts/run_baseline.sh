#!/usr/bin/env bash
# Week-9 baseline: upstream suite + CSV branch coverage, logged to results/.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
. "$ROOT/work/venv/bin/activate"
cd "$ROOT/work/tablib"
OUT="$ROOT/results/baseline_$(date +%Y%m%d).txt"
{
  echo "# tablib $(git rev-parse --short HEAD), $(python --version)"
  python -m pytest -q -p no:cacheprovider tests 2>&1 | tail -3
  echo "# CSV tests only, branch coverage of tablib/formats/_csv.py"
  python -m pytest -q -p no:cacheprovider -o addopts="" tests/test_tablib.py -k CSV \
    --cov=tablib --cov-branch --cov-report=term 2>&1 | grep -E "_csv|passed|failed"
} | tee "$OUT"
echo "saved -> $OUT"
