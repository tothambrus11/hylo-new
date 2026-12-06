#!/bin/sh
# Run every level of the Rust analyzer on spec/conformance/rust and compare with the expected
# records (analyzers/common/compare.py, conformance mode). Outputs go to $OUT (scratch);
# the per-level markdown sections are concatenated into $OUT/conformance-sections.md.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/../.." && pwd)
OUT=${OUT:-/home/user/research-work/analyzers-rust/conformance}
mkdir -p "$OUT"
: > "$OUT/conformance-sections.md"
for L in P0 P1 P2 P3 F; do
  "$HERE/analyze" --level $L --repo "$ROOT/spec/conformance/rust" --out "$OUT/$L.records.jsonl" \
      --run-meta "$OUT/$L.run.json" --repo-id conformance/rust \
      --commit 0000000000000000000000000000000000000000 --synthesize-manifest --keep-facts "$OUT/$L.facts.jsonl"
  (cd "$ROOT/analyzers/common" && python3 -I compare.py conformance --lang rust --records "$OUT/$L.records.jsonl" \
      --md "$OUT/$L.md" --json "$OUT/$L.json" && python3 -I validate.py "$OUT/$L.records.jsonl" --report "$OUT/$L.validate.json" > /dev/null || true)
  cat "$OUT/$L.md" >> "$OUT/conformance-sections.md"
  echo >> "$OUT/conformance-sections.md"
done
echo "sections: $OUT/conformance-sections.md"
