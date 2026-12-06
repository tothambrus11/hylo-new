#!/usr/bin/env bash
source "$(dirname "$0")/../common/env.sh"
{
versions
echo "## C++ (std, range-v3, Flux v0.4.0)"; cxx mutate mutate.cpp && "$B/mutate"
echo "## Rust"; rust mrust mutate.rs && "$B/mrust"
expect_compile_error "Rust: clone of iter_mut().filter(..)" rustc --edition 2021 "$DEMO_DIR/mutate_clone_fail.rs" -o "$B/x"
echo "## Swift"; swift mswift mutate.swift && "$B/mswift"
expect_compile_error "Swift: assignment through a lazy filter subscript" "$SWIFT_BIN/swiftc" "$DEMO_DIR/mutate_assign_fail.swift" -o "$B/x"
echo "## Julia"; jl mutate.jl
} 2>&1 | tee "$DEMO_DIR/output.txt"
