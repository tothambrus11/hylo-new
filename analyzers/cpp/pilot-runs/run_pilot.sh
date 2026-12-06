#!/bin/sh
# Runs every level on the pilot checkouts and keeps run.json here (records and facts stay in scratch).
# usage: run_pilot.sh <unit-name> <checkout dir> <repository url> [levels]
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
NAME="$1"; CO="$2"; URL="$3"; LEVELS="${4:-P0 P1 P2 P3 F}"
OUT="${CPPFE_PILOT_OUT:-/home/user/research-work/analyzers-cpp/pilot}"
mkdir -p "$OUT"
for L in $LEVELS; do
  "$HERE/../analyze" --level "$L" --repo "$CO" --repo-id "$URL" --out "$OUT/$NAME.$L.jsonl" \
      --run-meta "$HERE/$NAME.$L.run.json" --work "$OUT/w-$NAME-$L" --jobs 2 --build-timeout 1200
done
