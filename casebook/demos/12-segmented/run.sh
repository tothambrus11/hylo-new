#!/usr/bin/env bash
source "$(dirname "$0")/../common/env.sh"
mkdir -p "$B/swpkg/Sources/seg"; cp "$DEMO_DIR/swift/main.swift" "$B/swpkg/Sources/seg/main.swift"
cat > "$B/swpkg/Package.swift" <<SW
// swift-tools-version:5.9
import PackageDescription
let package = Package(name: "seg",
  dependencies: [.package(path: "$DEPS/swift-collections")],
  targets: [.executableTarget(name: "seg", dependencies: [.product(name: "DequeModule", package: "swift-collections")])])
SW
per() { awk -v a="$1" -v n="$2" 'BEGIN { printf "%.2f", a / n }'; }
{
versions
cxx seg seg.cpp; rust srs seg.rs; (cd "$B/swpkg" && "$SWIFT_BIN/swift" build -q -c release 2>&1 | grep -v warning >&2 || true)
SW="$B/swpkg/.build/release/seg"
echo "## Instructions per element (callgrind)"
echo "   C++:   n          deque range-for   std::fill(deque)  ranges::fill(deque)  std::copy(deque->vector)  vector range-for  std::fill(vector)"
for n in 10000 100000 1000000; do printf '          %-10s' $n; for f in probe_deque_loop probe_deque_fill probe_deque_rfill probe_deque_copy probe_vector_loop probe_vector_fill; do printf ' %-18s' "$(per "$(ir "$B/seg" $f $n)" $n)"; done; echo; done
echo "   Rust:  n          VecDeque next()   VecDeque sum()    as_slices + sum      Vec next()               Vec sum()"
for n in 10000 100000 1000000; do printf '          %-10s' $n; for f in probe_deque_next probe_deque_sum probe_deque_slices probe_vec_next probe_vec_sum; do printf ' %-18s' "$(per "$(ir "$B/srs" $f $n)" $n)"; done; echo; done
echo "          $("$B/srs" 1000 x)"
echo "   Swift: n          Deque for-in      Deque reduce      Array for-in"
for n in 10000 100000 1000000; do printf '          %-10s' $n; for f in probeDequeForIn probeDequeReduce probeArrayForIn; do printf ' %-18s' "$(per "$(ir "$SW" "*$f*" $n)" $n)"; done; echo; done
"$SW" 1000 x | sed 's/^/          /'
echo "## Julia (minimum wall time; timing, not a count)"; jl seg.jl
} 2>&1 | tee "$DEMO_DIR/output.txt"
