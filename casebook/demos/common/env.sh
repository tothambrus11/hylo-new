# Shared settings for casebook demonstrations. Source from a demo's run.sh.
# Everything built or downloaded goes outside the repository.
set -euo pipefail
CASEBOOK_WORK=${CASEBOOK_WORK:-/home/user/research-work/casebook}
DEPS=${CASEBOOK_DEPS:-$CASEBOOK_WORK/deps}
SWIFT_BIN=${SWIFT_BIN:-/home/user/research-work/toolchains/swift/usr/bin}
JULIA=${JULIA:-/home/user/research-work/toolchains/julia/bin/julia}
export JULIA_DEPOT_PATH=${JULIA_DEPOT_PATH:-$CASEBOOK_WORK/julia-depot}
JULIA_ENV=${JULIA_ENV:-$CASEBOOK_WORK/julia-env}
DEMO_DIR=$(cd "$(dirname "${BASH_SOURCE[1]:-$PWD/x}")" && pwd)
DEMO_NAME=$(basename "$DEMO_DIR")
B=$CASEBOOK_WORK/build/$DEMO_NAME
mkdir -p "$B"
RV3=$DEPS/range-v3/include
FLUX=$DEPS/flux-v0.4.0/include
SALG=$DEPS/swift-algorithms/Sources/Algorithms
export SWIFT_BACKTRACE=enable=no SWIFT_DETERMINISTIC_HASHING=1

versions() {
  echo "# demo: $DEMO_NAME   run: $(date -u +%Y-%m-%dT%H:%MZ)"
  echo "# g++: $(g++ --version | head -1)"
  echo "# clang++: $(clang++ --version | head -1)"
  echo "# rustc: $(rustc --version)"
  echo "# swiftc: $("$SWIFT_BIN/swiftc" --version 2>&1 | head -1)"
  echo "# julia: $("$JULIA" --version)"
  echo "# range-v3: $(git -C "$DEPS/range-v3" rev-parse --short HEAD 2>/dev/null || echo absent)  flux: $(git -C "$DEPS/flux-v0.4.0" describe --tags 2>/dev/null || echo absent)  swift-algorithms: $(git -C "$DEPS/swift-algorithms" rev-parse --short HEAD 2>/dev/null || echo absent)"
}

# cxx NAME SRC [extra flags]: build with g++ -std=c++23 -O2 and include paths for range-v3 and Flux.
cxx() { local n=$1 s=$2; shift 2; g++ -std=c++23 -O2 -Wno-deprecated-declarations -I"$RV3" -I"$FLUX" "$@" "$DEMO_DIR/$s" -o "$B/$n"; }
# rust NAME SRC [extra flags]
rust() { local n=$1 s=$2; shift 2; rustc --edition 2021 -O -A warnings "$@" "$DEMO_DIR/$s" -o "$B/$n" 2>&1 | grep -v '^warning' >&2 || true; test -x "$B/$n"; }
# swift NAME SRC [--algorithms]: optionally compiles swift-algorithms sources into the same module.
swift() { local n=$1 s=$2 extra=(); if [ "${3:-}" = --algorithms ]; then extra=($(ls "$SALG"/*.swift | grep -v RandomSample)); fi
  "$SWIFT_BIN/swiftc" -O -suppress-warnings -parse-as-library -module-name Demo "$DEMO_DIR/$s" "${extra[@]}" -o "$B/$n" 2>&1 | grep -v 'warning:' >&2 || true; test -x "$B/$n"; }
jl() { "$JULIA" --project="$JULIA_ENV" --startup-file=no "$DEMO_DIR/$1" "${@:2}"; }

# expect_compile_error LABEL CMD...: records whether a negative test fails to compile as expected.
expect_compile_error() { local label=$1; shift; if "$@" >"$B/ce.log" 2>&1; then echo "compile-check  $label: COMPILED (unexpected)"; else echo "compile-check  $label: rejected by compiler: $(grep -m1 -E 'error' "$B/ce.log" | sed 's/^.*error/error/' | cut -c1-150)"; fi; }

# ir BIN FUNC ARGS...: instructions executed inside FUNC (inclusive), deterministic, via callgrind.
ir() { local bin=$1 fn=$2; shift 2; valgrind --tool=callgrind --collect-atstart=no --toggle-collect="$fn" --callgrind-out-file="$B/cg.out" "$bin" "$@" >/dev/null 2>"$B/cg.err"; grep -E '^(summary|totals):' "$B/cg.out" | head -1 | awk '{print $2}'; }
