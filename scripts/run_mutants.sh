#!/usr/bin/env bash
# Compatibility entry point for the portable, isolated Python runner.
# Results are written to a new results/mutation_<UTC timestamp>/ directory.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${MUTATION_PYTHON:-$ROOT/work/venv/bin/python}"
if [ ! -x "$PY" ]; then PY="$ROOT/work/venv/Scripts/python.exe"; fi
if [ ! -x "$PY" ]; then PY=python3; fi
exec "$PY" "$ROOT/scripts/run_mutants.py" "$@"
