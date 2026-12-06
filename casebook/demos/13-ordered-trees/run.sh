#!/usr/bin/env bash
source "$(dirname "$0")/../common/env.sh"
mkdir -p "$B/swpkg/Sources/tree"; cp "$DEMO_DIR/swift/main.swift" "$B/swpkg/Sources/tree/main.swift"
cat > "$B/swpkg/Package.swift" <<SW
// swift-tools-version:5.9
import PackageDescription
let package = Package(name: "tree",
  dependencies: [.package(path: "$DEPS/swift-collections")],
  targets: [.executableTarget(name: "tree", dependencies: [.product(name: "HashTreeCollections", package: "swift-collections")])])
SW
{
versions
cxx tree tree.cpp; rust trs tree.rs; (cd "$B/swpkg" && "$SWIFT_BIN/swift" build -q -c release 2>&1 | grep -v warning >&2 || true)
SW="$B/swpkg/.build/release/tree"
echo "## Instructions executed (callgrind); traversal is shown per element"
echo "   C++ std::set:   n          traverse/elem  next(begin,n/2)  lower_bound(n/2)  distance(begin,end)  size()"
for n in 10000 100000 1000000; do printf '                   %-10s' $n
  t=$(ir "$B/tree" probe_traverse $n); printf ' %-14s' "$(awk -v a=$t -v n=$n 'BEGIN{printf "%.2f", a/n}')"
  for f in probe_next_half probe_lower_bound probe_distance probe_size; do printf ' %-16s' "$(ir "$B/tree" $f $n)"; done; echo; done
echo "   $("$B/tree" 10 x | tr '\n' ';')"
echo "   Rust BTreeSet:  n          traverse/elem  iter().nth(n/2)  range(n/2..)      len()"
for n in 10000 100000 1000000; do printf '                   %-10s' $n
  t=$(ir "$B/trs" probe_traverse $n); printf ' %-14s' "$(awk -v a=$t -v n=$n 'BEGIN{printf "%.2f", a/n}')"
  for f in probe_nth_half probe_range_half probe_len; do printf ' %-16s' "$(ir "$B/trs" $f $n)"; done; echo; done
echo "   Swift TreeSet:  n          traverse/elem  index(offsetBy: n/2)  distance(start,end)"
for n in 10000 100000 1000000; do printf '                   %-10s' $n
  t=$(ir "$SW" '*probeTraverse*' $n); printf ' %-14s' "$(awk -v a=$t -v n=$n 'BEGIN{printf "%.2f", a/n}')"
  for f in probeOffsetHalf probeDistance; do printf ' %-21s' "$(ir "$SW" "*$f*" $n)"; done; echo; done
echo "   $("$SW" 10 x)"
echo "## Julia DataStructures (minimum wall time; timing, not a count)"; jl tree.jl
} 2>&1 | tee "$DEMO_DIR/output.txt"
