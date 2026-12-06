#!/bin/bash
# Run every level of the Julia analyzer on pilot checkouts; keeps run.json in analyzers/julia/pilot-runs/,
# records (bulk) under $WORK/pilot-records/. Usage: run_pilot.sh "LEVELS" name=url@sha ...
# Checkouts are expected in $CLONES/<name> (shallow clones at the pinned commits of pilot/units.csv).
set -u
HERE=$(cd "$(dirname "$0")/.." && pwd)
WORK=${WORK:-/home/user/research-work/analyzers-julia}
CLONES=${CLONES:-$WORK/clones}
LEVELS=$1; shift
for spec in "$@"; do
  name=${spec%%=*}; rest=${spec#*=}; url=${rest%@*}; sha=${rest##*@}
  mkdir -p "$HERE/pilot-runs/$name" "$WORK/pilot-records/$name"
  for L in $LEVELS; do
    echo "== $name $L $(date -u +%H:%M:%S)"
    "$HERE/analyze" --level "$L" --repo "$CLONES/$name" --repo-id "$url" --commit "$sha" \
      --out "$WORK/pilot-records/$name/$L.records.jsonl" --run-meta "$HERE/pilot-runs/$name/$L.run.json" \
      --work "$WORK/runs/$name-$L"
    echo "   exit $? $(python3 -c "import json;d=json.load(open('$HERE/pilot-runs/$name/$L.run.json'));print(d['wall_seconds'],'s',d['records'],'records',(d.get('build') or {}).get('outcome'))")"
  done
done
