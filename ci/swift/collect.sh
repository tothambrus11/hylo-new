#!/usr/bin/env bash
# Download the facts of a CI run and run the shared engine on them locally.
#   ci/swift/collect.sh <run-id> <records-dir> <runjson-dir>
# For every artifact swift-F-<key>: <records-dir>/<key>/F.{facts.jsonl,records.jsonl,...} and
# <runjson-dir>/<key>/F.run.json (front-end statistics from the runner merged with the engine run).
set -euo pipefail
run="$1"; rec="$2"; meta="$3"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
repo="tothambrus11/hylo-new"
gh api "repos/$repo/actions/runs/$run/artifacts" --jq '.artifacts[] | "\(.id) \(.name)"' | while read -r id name; do
  key="${name#swift-F-}"
  d="$rec/$key/ci-$run"; mkdir -p "$d" "$meta/$key"
  gh api "repos/$repo/actions/artifacts/$id/zip" > "$d/a.zip"
  (cd "$d" && unzip -qo a.zip && rm a.zip)
  url=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('repo',''))" "$d/F.run.json")
  sha=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('commit',''))" "$d/F.run.json")
  python3 - "$d/F.facts.jsonl.stats.json" "$d/F.run.json" <<'PY'
import json, sys
s = json.load(open(sys.argv[1])); r = json.load(open(sys.argv[2]))
s["ci"] = {k: r.get(k) for k in ("host", "tool_versions", "start", "end", "wall_seconds", "cpu_seconds", "peak_memory_mb")}
s["ci"]["runner_wall_seconds_incl_setup"] = s.get("ci_wall_seconds")
json.dump(s, open(sys.argv[1], "w"), indent=1)
PY
  "$here/analyzers/swift/analyze" --level F --repo "$d" --repo-id "$url" --commit "$sha" \
     --from-facts "$d/F.facts.jsonl" --front-stats "$d/F.facts.jsonl.stats.json" \
     --out "$rec/$key/F.records.jsonl" --run-meta "$meta/$key/F.run.json"
  echo "$key: $(wc -l < "$rec/$key/F.records.jsonl") records"
done
