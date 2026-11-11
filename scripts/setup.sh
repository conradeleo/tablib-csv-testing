#!/usr/bin/env bash
# Clone tablib at the frozen baseline commit and create a venv with test deps.
# Usage: scripts/setup.sh            (run from final_project/)
set -euo pipefail
BASELINE=b6a75dc
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$ROOT/work"
mkdir -p "$WORK"
if [ ! -d "$WORK/tablib/.git" ]; then
  git clone https://github.com/jazzband/tablib "$WORK/tablib"
fi
git -C "$WORK/tablib" checkout -q "$BASELINE"
python3 -m venv "$WORK/venv"
# shellcheck disable=SC1091
. "$WORK/venv/bin/activate"
pip install -q --upgrade pip
pip install -q -e "$WORK/tablib" -r "$WORK/tablib/tests/requirements.txt" -r "$ROOT/requirements.txt"
echo "tablib @ $(git -C "$WORK/tablib" rev-parse --short HEAD) ready; activate with: . work/venv/bin/activate"
