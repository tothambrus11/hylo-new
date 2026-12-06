#!/bin/sh
# Runs every level on spec/conformance/cpp and compares with analyzers/common/compare.py (conformance mode).
# F uses the corpus's own documented check command (catalogue.md, "Checks": clang++ -std=c++23 -Wall -Wextra
# -fsyntax-only on every .cpp) as its compile database, because the corpus has no build system.
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../../.." && pwd)"
OUT="${CPPFE_CONF_OUT:-/home/user/research-work/analyzers-cpp/conf}"
CORPUS="$ROOT/spec/conformance/cpp"
mkdir -p "$OUT"
python3 -I - "$CORPUS" "$OUT/compile_commands.json" <<'PY'
import json, os, sys
corpus, out = sys.argv[1], sys.argv[2]
db = []
for root, _, files in os.walk(corpus):
    for f in sorted(files):
        if f.endswith(".cpp"):
            p = os.path.join(root, f)
            db.append({"directory": corpus, "arguments": ["clang++", "-std=c++23", "-Wall", "-Wextra", "-fsyntax-only", p], "file": p})
json.dump(db, open(out, "w"), indent=1)
PY
for L in P0 P1 P2 P3 F; do
  EXTRA=""
  [ "$L" = F ] && EXTRA="--compile-db $OUT/compile_commands.json"
  "$HERE/../analyze" --level "$L" --repo "$CORPUS" --repo-id conformance/cpp --commit 0000000000000000000000000000000000000000 \
      --out "$OUT/$L.jsonl" --run-meta "$OUT/$L.run.json" --work "$OUT/w$L" $EXTRA
  (cd "$ROOT/analyzers/common" && python3 -I compare.py conformance --lang cpp --records "$OUT/$L.jsonl" \
      --md "$OUT/$L.md" --json "$OUT/$L.cmp.json" --title "Level $L")
  (cd "$ROOT/analyzers/common" && python3 -I validate.py "$OUT/$L.jsonl" --report "$OUT/$L.validate.json" > "$OUT/$L.validate.txt" 2>&1 || true)
done
