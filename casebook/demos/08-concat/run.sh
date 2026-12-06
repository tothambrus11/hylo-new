#!/usr/bin/env bash
source "$(dirname "$0")/../common/env.sh"
{
versions
echo "## C++ (range-v3, Flux v0.4.0)"; cxx concat concat.cpp && "$B/concat"
echo "## Rust"; rust crust concat.rs && "$B/crust"
expect_compile_error "Rust: chain(..).len() (ExactSizeIterator)" rustc --edition 2021 "$DEMO_DIR/concat_len_fail.rs" -o "$B/x"
echo "## Swift (swift-algorithms chain)"; swift cswift concat.swift --algorithms && { "$B/cswift" || echo "   (process ended with status $?)"; }
echo "## Julia"; jl concat.jl
} 2>&1 | tee "$DEMO_DIR/output.txt"
