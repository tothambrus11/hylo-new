#!/usr/bin/env bash
source "$(dirname "$0")/../common/env.sh"
{
versions
echo "## Instructions executed (callgrind) to obtain the first element, and for a full iteration, after inserting n keys and removing all but one (capacity kept)"
cxx hash hash.cpp; rust hrs hash.rs; swift hsw hash.swift
printf '   %-9s %-20s %-20s %-20s %-20s %-20s %s\n' n "C++ begin()" "C++ iterate" "Rust iter().next()" "Rust iterate" "Swift startIndex" "Swift iterate"
for n in 10000 100000 1000000; do
  printf '   %-9s %-20s %-20s %-20s %-20s %-20s %s\n' $n "$(ir "$B/hash" probe_first $n)" "$(ir "$B/hash" probe_iterate $n)" \
    "$(ir "$B/hrs" probe_first $n)" "$(ir "$B/hrs" probe_iterate $n)" "$(ir "$B/hsw" '*probeStartIndex*' $n)" "$(ir "$B/hsw" '*probeIterate*' $n)"
done
for n in 10000 100000 1000000; do echo "   n=$n: C++ $("$B/hash" $n); Rust $("$B/hrs" $n); Swift $("$B/hsw" $n)"; done
echo "## Order and position validity under mutation"
echo -n "   C++: "; "$B/hash" 0
expect_compile_error "Rust: insert into a HashMap while iterating it" rustc --edition 2021 "$DEMO_DIR/hash_borrow_fail.rs" -o "$B/x"
set +e; out=$("$B/hsw" 0 2>&1); st=$?; set -e
echo "   Swift: $(echo "$out" | grep -v 'Illegal instruction' | tr '\n' ' ') -> process exit status $st (132 = trap, SIGILL)"
echo "## Julia (minimum wall time; timing, not a count)"; jl hash.jl
} 2>&1 | tee "$DEMO_DIR/output.txt"
