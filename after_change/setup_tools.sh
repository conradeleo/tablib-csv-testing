#!/usr/bin/env bash
# Create final_project/work/venv-tools: test tools, no tablib.
set -euo pipefail
FP="$(cd "$(dirname "$0")/.." && pwd)"
python3 -m venv "$FP/work/venv-tools"
. "$FP/work/venv-tools/bin/activate"
pip install -q --upgrade pip
pip install -q -r "$FP/after_change/requirements-tools.txt"
pip uninstall -y -q tablib || true   # pulled in by django-import-export
python -c "import tablib" 2>/dev/null && { echo "tablib still importable"; exit 1; } || true
echo "ready: . $FP/work/venv-tools/bin/activate"
