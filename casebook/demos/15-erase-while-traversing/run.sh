#!/usr/bin/env bash
source "$(dirname "$0")/../common/env.sh"
{
versions
echo "## C++"; cxx erase erase.cpp && "$B/erase"
echo "## Rust: instructions (callgrind) for removing the even elements of 0..N"
rust ers erase.rs
for n in 1000 10000 100000; do echo "   N=$n: remove(i) loop $(ir "$B/ers" probe_remove_loop $n loop)   retain $(ir "$B/ers" probe_retain $n retain)"; done
expect_compile_error "Rust: Vec::remove inside a loop over v.iter()" rustc --edition 2021 "$DEMO_DIR/erase_borrow_fail.rs" -o "$B/x"
echo "## Swift: instructions (callgrind)"
swift esw erase.swift
for n in 1000 10000 100000; do echo "   N=$n: remove(at:) loop $(ir "$B/esw" '*probeRemoveLoop*' $n loop)   removeAll(where:) $(ir "$B/esw" '*probeRemoveAll*' $n all)"; done
echo "   $("$B/esw")"
echo "## Julia"; jl erase.jl
} 2>&1 | tee "$DEMO_DIR/output.txt"
