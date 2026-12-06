#!/usr/bin/env bash
# Case 01 demonstrations. Output is written to output.txt next to this script.
source "$(dirname "$0")/../common/env.sh"
{
versions
echo "## C++ (std, range-v3, Flux v0.4.0)"; cxx filter filter.cpp && "$B/filter"
echo "## Swift (stdlib lazy filter, swift-algorithms compacted)"; swift fswift filter.swift --algorithms && "$B/fswift"
echo "## Rust"; rust frust filter.rs && "$B/frust"
echo "## Julia"; jl filter.jl
} 2>&1 | tee "$DEMO_DIR/output.txt"
