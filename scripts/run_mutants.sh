#!/usr/bin/env bash
# Fault-injection experiment: apply each mutants/*.patch to tablib, run
#   (A) the original upstream CSV tests and (B) original + our new tests,
# record killed / survived, then revert. Writes results/mutation_<date>.md
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
. "$ROOT/work/venv/bin/activate"
TB="$ROOT/work/tablib"
OUT="$ROOT/results/mutation_$(date +%Y%m%d).md"

git -C "$TB" diff --quiet || { echo "tablib checkout is dirty; aborting"; exit 1; }

suite_a() { (cd "$TB" && python -m pytest -q -x -p no:cacheprovider -o addopts="" \
              tests/test_tablib.py -k CSV >/dev/null 2>&1); }
suite_b() { suite_a && (cd "$ROOT" && python -m pytest -q -x -p no:cacheprovider \
              tests >/dev/null 2>&1); }
verdict() { if "$1"; then echo "survived"; else echo "**killed**"; fi; }

{
  echo "| mutant | original CSV tests | original + ours |"
  echo "|---|---|---|"
  ka=0; kb=0; n=0
  for p in "$ROOT"/mutants/M*.patch; do
    name="$(basename "$p" .patch)"
    git -C "$TB" apply "$p"
    a="$(verdict suite_a)"; b="$(verdict suite_b)"
    git -C "$TB" checkout -q -- .
    n=$((n+1)); [ "$a" != survived ] && ka=$((ka+1)); [ "$b" != survived ] && kb=$((kb+1))
    echo "| $name | $a | $b |"
  done
  echo
  echo "Killed: original $ka/$n, original+ours $kb/$n (mutants named *_EQUIVALENT cannot be killed)."
} | tee "$OUT"
echo "saved -> $OUT"
