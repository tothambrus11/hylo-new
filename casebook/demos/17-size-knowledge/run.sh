#!/usr/bin/env bash
source "$(dirname "$0")/../common/env.sh"
{
versions
echo "## C++"; cxx collect collect.cpp && "$B/collect"
echo "## Rust"; rust crs collect.rs && "$B/crs"
echo "## Swift"; swift csw collect.swift && "$B/csw"
echo "## Julia"; jl collect.jl
} 2>&1 | tee "$DEMO_DIR/output.txt"
