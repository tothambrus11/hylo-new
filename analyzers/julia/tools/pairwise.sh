#!/bin/bash
# Pairwise comparison of the levels on the pilot repositories (compare.py pairwise, schema.md section 2.3).
# Records of all repositories of one level are concatenated (records carry repo and commit).
set -u
HERE=$(cd "$(dirname "$0")/.." && pwd)
WORK=${WORK:-/home/user/research-work/analyzers-julia}
REC=$WORK/pilot-records
OUT=$HERE/pilot-runs/pairwise
mkdir -p "$OUT" "$WORK/pairwise"
for L in P0 P1 P2 P3 F; do cat $REC/*/$L.records.jsonl > "$WORK/pairwise/$L.jsonl"; done
cd "$HERE/../common"
for pair in P0:P1 P1:P2 P2:P3 P3:F P0:F P1:F P2:F; do
  t=${pair%%:*}; r=${pair##*:}
  python3 -I compare.py pairwise --ref "$WORK/pairwise/$r.jsonl" --test "$WORK/pairwise/$t.jsonl" \
     --md "$OUT/$t-vs-$r.md" --json "$WORK/pairwise/$t-vs-$r.json" 2>&1 | tail -1
done
