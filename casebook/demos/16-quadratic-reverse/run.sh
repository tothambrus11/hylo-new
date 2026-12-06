#!/usr/bin/env bash
source "$(dirname "$0")/../common/env.sh"
mkdir -p "$B/rs/src"; cp "$DEMO_DIR/reverse.rs" "$B/rs/src/main.rs"
cat > "$B/rs/Cargo.toml" <<TOML
[package]
name = "rev"
version = "0.0.0"
edition = "2021"
[dependencies]
stl = { path = "$DEPS/rs-stl" }
TOML
{
versions
echo "## Rust (rs-stl $(git -C "$DEPS/rs-stl" rev-parse --short HEAD); std)"; (cd "$B/rs" && { cargo build -q --release 2>&1 | grep -v '^warning' >&2 || true; } && ./target/release/rev)
echo "## C++"; cxx reverse reverse.cpp && "$B/reverse"
echo "## Swift"; swift rsw reverse.swift && "$B/rsw"
} 2>&1 | tee "$DEMO_DIR/output.txt"
