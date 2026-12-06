#!/usr/bin/env bash
source "$(dirname "$0")/../common/env.sh"
{
versions
echo "## C++ (std, range-v3, Flux v0.4.0)"; cxx revfilter revfilter.cpp && "$B/revfilter"
expect_compile_error "C++: views::istream<int>(s) | views::reverse" g++ -std=c++23 -c "$DEMO_DIR/rev_istream_fail.cpp" -o "$B/x.o"
echo "## Rust"; rust rrust revfilter.rs && "$B/rrust"
expect_compile_error "Rust: BufRead::lines().rev()" rustc --edition 2021 "$DEMO_DIR/rev_lines_fail.rs" -o "$B/x"
echo "## Swift"; swift rswift revfilter.swift && "$B/rswift"
echo "## Julia"; jl revfilter.jl
} 2>&1 | tee "$DEMO_DIR/output.txt"
