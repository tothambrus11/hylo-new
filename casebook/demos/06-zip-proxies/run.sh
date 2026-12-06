#!/usr/bin/env bash
source "$(dirname "$0")/../common/env.sh"
{
versions
echo "## C++ (std, range-v3, Flux v0.4.0)"; cxx zip zip.cpp && "$B/zip"
expect_compile_error "C++ (g++ 13, libstdc++ 13): std::ranges::sort(views::zip(k, v)) with the default comparator" g++ -std=c++23 -c "$DEMO_DIR/zip_default_less.cpp" -o "$B/x.o"
expect_compile_error "C++ (clang++ 18, libstdc++ 13): same" clang++ -std=c++23 -c "$DEMO_DIR/zip_default_less.cpp" -o "$B/x.o"
expect_compile_error "C++: classic std::sort on zip iterators" g++ -std=c++23 -c "$DEMO_DIR/zip_classic_sort.cpp" -o "$B/x.o"
echo "## Rust"; rust zrust zip.rs && "$B/zrust"
expect_compile_error "Rust: zip(vec.iter(), str.chars()).rev()" rustc --edition 2021 "$DEMO_DIR/zip_rev_fail.rs" -o "$B/x"
echo "## Swift"; swift zswift zip.swift && "$B/zswift"
expect_compile_error "Swift: subscript on Zip2Sequence" "$SWIFT_BIN/swiftc" "$DEMO_DIR/zip_index_fail.swift" -o "$B/x"
echo "## Julia"; jl zip.jl
} 2>&1 | tee "$DEMO_DIR/output.txt"
