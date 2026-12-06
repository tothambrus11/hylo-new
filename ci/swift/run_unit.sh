#!/usr/bin/env bash
# Run the Swift F front end on one pinned unit (macOS CI runner or any machine with Swift/Xcode).
#   ci/swift/run_unit.sh <key> <url> <sha> <out-dir>
# Writes <out-dir>/<key>/{F.facts.jsonl, F.facts.jsonl.stats.json, F.run.json, build.log.tail, env.txt}.
# Only the front end runs here; the shared engine runs later from the downloaded facts
# (analyzers/swift/analyze --from-facts).  The unit is untrusted code: its build runs only
# because level F requires the project's own build (analyzers/README.md).
set -uo pipefail
key="$1"; url="$2"; sha="$3"; out="$4"
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
tmp="${RUNNER_TEMP:-${TMPDIR:-/tmp}}/swiftfe-$key"
rm -rf "$tmp"; mkdir -p "$tmp" "$out/$key"
start=$(date +%s)
{
  echo "unit=$key url=$url sha=$sha"
  sw_vers 2>/dev/null || uname -a
  swift --version 2>&1 | head -2
  xcodebuild -version 2>/dev/null | head -2
  sysctl -n hw.ncpu hw.memsize 2>/dev/null || nproc
} > "$out/$key/env.txt"
# fetch exactly the pinned commit
git init -q "$tmp/unit"
git -C "$tmp/unit" remote add origin "$url"
if ! GIT_LFS_SKIP_SMUDGE=1 git -C "$tmp/unit" fetch -q --depth 1 origin "$sha"; then
  echo '{"build_outcome": "other", "first_error": "could not fetch pinned commit"}' > "$out/$key/F.facts.jsonl.stats.json"
  exit 0
fi
git -C "$tmp/unit" -c advice.detachedHead=false checkout -q FETCH_HEAD
# front end environment
python3 -m venv "$tmp/venv"
"$tmp/venv/bin/pip" install -q -r "$root/analyzers/swift/requirements.txt"
SWIFTFE_VENV="$tmp/venv" "$root/analyzers/swift/analyze" --level F --repo "$tmp/unit" \
  --repo-id "$url" --commit "$sha" --out "$out/$key/F.records.jsonl" --run-meta "$out/$key/F.run.json" \
  --facts-out "$out/$key/F.facts.jsonl" --work "$tmp/work" --allow-network --facts-only --jobs 3 --timeout 1200
rc=$?
end=$(date +%s)
python3 - "$out/$key/F.facts.jsonl.stats.json" "$((end-start))" <<'PY'
import json, sys
p, secs = sys.argv[1], int(sys.argv[2])
try:
    d = json.load(open(p))
except Exception:
    d = {}
d["ci_wall_seconds"] = secs
json.dump(d, open(p, "w"), indent=1)
PY
if [ -f "$tmp/work/build.log" ]; then
  tail -c 200000 "$tmp/work/build.log" > "$out/$key/build.log.tail"
fi
rm -rf "$tmp/work" "$tmp/unit"
echo "front end exit status $rc"
exit 0
