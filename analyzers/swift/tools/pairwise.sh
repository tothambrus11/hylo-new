#!/usr/bin/env bash
# Pairwise comparison of levels on the pilot units (compare.py pairwise, schema.md §2.3).
#   analyzers/swift/tools/pairwise.sh <records-dir> <out-dir> unit...
# <records-dir>/<unit>/<L>.records.jsonl must exist for every level compared.
set -uo pipefail
rec="$1"; out="$2"; shift 2
common="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../common" && pwd)"
mkdir -p "$out"
for L in P0 P1 P2 P3 F; do
  : > "$out/$L.all.jsonl"
  for u in "$@"; do f="$rec/$u/$L.records.jsonl"; [ -f "$f" ] && cat "$f" >> "$out/$L.all.jsonl"; done
done
for pair in "F P0" "F P1" "F P2" "F P3" "P1 P0" "P2 P1" "P3 P2"; do
  set -- $pair
  (cd "$common" && python3 -I compare.py pairwise --ref "$out/$1.all.jsonl" --test "$out/$2.all.jsonl" \
     --md "$out/$1-vs-$2.md" --json "$out/$1-vs-$2.json" 2>&1 | tail -1)
done
