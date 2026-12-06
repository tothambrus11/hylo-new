#!/usr/bin/env bash
source "$(dirname "$0")/../common/env.sh"
# Rust demo uses itertools from crates.io, built with cargo in the scratch build directory.
mkdir -p "$B/rs/src"; cp "$DEMO_DIR/chunk.rs" "$B/rs/src/main.rs"
cat > "$B/rs/Cargo.toml" <<'TOML'
[package]
name = "chunk"
version = "0.0.0"
edition = "2021"
[dependencies]
itertools = "=0.14.0"
TOML
{
versions
echo "## C++ (std, range-v3, Flux v0.4.0)"; cxx chunk chunk.cpp && "$B/chunk"
echo "## Rust (std slices; itertools 0.14.0)"; (cd "$B/rs" && { cargo build -q --release 2>&1 | grep -v '^warning' >&2 || true; } && ./target/release/chunk)
echo "## Swift (swift-algorithms)"; swift cswift chunk.swift --algorithms && "$B/cswift"
expect_compile_error "Swift: windows(ofCount:) on a single-pass Sequence" "$SWIFT_BIN/swiftc" -parse-as-library -module-name Demo "$DEMO_DIR/windows_seq_fail.swift" $(ls "$SALG"/*.swift | grep -v RandomSample) -o "$B/x"
echo "## Julia"; jl chunk.jl
} 2>&1 | tee "$DEMO_DIR/output.txt"
