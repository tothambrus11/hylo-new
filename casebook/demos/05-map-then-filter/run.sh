#!/usr/bin/env bash
source "$(dirname "$0")/../common/env.sh"
{
versions
echo "## C++ (std, range-v3, Flux v0.4.0)"; cxx mapfilter mapfilter.cpp && "$B/mapfilter"
echo "## Rust"; rust mrust mapfilter.rs && "$B/mrust"
echo "## Swift"; swift mswift mapfilter.swift && "$B/mswift"
echo "## Julia"; jl mapfilter.jl
} 2>&1 | tee "$DEMO_DIR/output.txt"
