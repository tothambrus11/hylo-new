#!/usr/bin/env bash
source "$(dirname "$0")/../common/env.sh"
{
versions
echo "## C++ (std, range-v3, Flux v0.4.0)"; cxx take take.cpp && "$B/take"
echo "## Rust"; rust trust take.rs && "$B/trust"
echo "## Swift"; swift tswift take.swift && "$B/tswift"
echo "## Julia"; jl take.jl
} 2>&1 | tee "$DEMO_DIR/output.txt"
