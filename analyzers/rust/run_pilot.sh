#!/bin/sh
# Run every level on the pilot units checked out under $PILOT (scratch) and keep run.json under
# analyzers/rust/pilot-runs/<unit>/. Records stay in scratch ($OUT). Units: name|dir|repo-id|commit.
# Checkouts: GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 <url> (commit verified against units.csv);
# the registry tarball is downloaded from static.crates.io and its SHA-256 checked.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
PILOT=${PILOT:-/home/user/research-work/analyzers-rust/pilot}
OUT=${OUT:-/home/user/research-work/analyzers-rust/pilot-out}
LEVELS=${LEVELS:-"P0 P1 P2 P3 F"}
mkdir -p "$OUT"
UNITS=${UNITS:-"rust-bitfield|$PILOT/rust-bitfield|https://github.com/dzamlo/rust-bitfield|61ab07f58cfc282b617a524ef5a9b313f37b5f52
sad|$PILOT/sad|https://github.com/ms-jpq/sad|e3c319d5afd88866f7aea1425ee251895feb3bc2
content-aware-resize|$PILOT/content-aware-resize|https://github.com/martinhath/content-aware-resize|0bf25b6a00667d4a10cde4a4c02b4eba5b4516c8
datex-crypto-facade|$PILOT/tarball/datex-crypto-facade-0.0.4|crate:datex-crypto-facade|sha256:337cd47bb87f8282ac74f393eb249a064ea11ad9d31d2687714dd871db76b437"}
echo "$UNITS" | while IFS='|' read name dir id commit; do
  [ -n "$name" ] || continue
  mkdir -p "$HERE/pilot-runs/$name" "$OUT/$name"
  for L in $LEVELS; do
    echo "== $name $L"
    "$HERE/analyze" --level $L --repo "$dir" --out "$OUT/$name/$L.records.jsonl" \
        --run-meta "$HERE/pilot-runs/$name/$L.run.json" --repo-id "$id" --commit "$commit" \
        --keep-facts "$OUT/$name/$L.facts.jsonl" || echo "exit status $? for $name $L"
  done
done
