#!/usr/bin/env bash
source "$(dirname "$0")/../common/env.sh"
{
versions
echo "## C++ (std, range-v3, Flux v0.4.0)"; cxx flatten flatten.cpp && "$B/flatten"
echo "## Rust"; rust frust flatten.rs && "$B/frust"
echo "## Swift"; swift fswift flatten.swift && "$B/fswift"
echo "## Julia"; jl flatten.jl
} 2>&1 | tee "$DEMO_DIR/output.txt"
