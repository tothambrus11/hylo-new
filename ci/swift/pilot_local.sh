#!/usr/bin/env bash
# Run every level of the Swift analyzer on one local checkout of a pilot unit.
#   ci/swift/pilot_local.sh <key> <checkout> <url> <sha> <records-dir> <runjson-dir> [levels...]
# run.json files go to <runjson-dir>/<key>/<level>.run.json (kept in analyzers/swift/pilot-runs/);
# records and facts go to <records-dir>/<key>/ (bulk, not in the repository).
set -uo pipefail
key="$1"; co="$2"; url="$3"; sha="$4"; rec="$5"; meta="$6"; shift 6
levels="${*:-P0 P1 P2 P3 F}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
mkdir -p "$rec/$key" "$meta/$key"
for L in $levels; do
  extra=()
  [ "$L" = "F" ] && extra=(--allow-network)
  "$here/analyzers/swift/analyze" --level "$L" --repo "$co" --repo-id "$url" --commit "$sha" \
     --out "$rec/$key/$L.records.jsonl" --run-meta "$meta/$key/$L.run.json" \
     --facts-out "$rec/$key/$L.facts.jsonl" --work "$rec/$key/work-$L" "${extra[@]}"
  echo "$key $L exit=$? records=$(wc -l < "$rec/$key/$L.records.jsonl" 2>/dev/null)"
  rm -rf "$rec/$key/work-$L"
done
