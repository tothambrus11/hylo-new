#!/bin/sh
# Pairwise comparison of the levels on the pilot units (analyzers/common/compare.py pairwise mode).
# Records of all units are pooled per level; compare.py groups them by repository and commit.
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../../.." && pwd)"
IN="${CPPFE_PILOT_OUT:-/home/user/research-work/analyzers-cpp/pilot}"
OUT="$IN/pairwise"
mkdir -p "$OUT"
for L in P0 P1 P2 P3 F; do cat "$IN"/*."$L".jsonl > "$OUT/all.$L.jsonl"; done
for PAIR in "F P3" "F P2" "F P1" "F P0" "P3 P2" "P3 P1" "P3 P0" "P2 P1" "P1 P0"; do
  set -- $PAIR
  (cd "$ROOT/analyzers/common" && python3 -I compare.py pairwise --ref "$OUT/all.$1.jsonl" --test "$OUT/all.$2.jsonl" \
      --md "$OUT/$1-vs-$2.md" --json "$OUT/$1-vs-$2.json" > "$OUT/$1-vs-$2.log" 2>&1) || echo "pairwise $1 $2 failed"
done
