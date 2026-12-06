#!/usr/bin/env bash
source "$(dirname "$0")/../common/env.sh"
{
versions
echo "## C++ (std, range-v3, Flux v0.4.0)"; cxx inf inf.cpp && "$B/inf"
set +e; timeout 3 "$B/inf" run-reverse; st=$?; set -e
echo "   running *views::reverse(views::iota(0)).begin() under a 3 s limit: exit status $st (124 = killed by the limit, i.e. begin() did not return)"
echo "## Rust (optimised build; overflow checks off)"; rust irs inf.rs && "$B/irs"
echo "## Rust (debug build; overflow checks on)"; rustc --edition 2021 -A warnings "$DEMO_DIR/inf.rs" -o "$B/irs_dbg" && "$B/irs_dbg" 2>/dev/null
expect_compile_error "Rust: (0..).rev()" rustc --edition 2021 "$DEMO_DIR/inf_rev_fail.rs" -o "$B/x"
expect_compile_error "Rust: (0..).take(5).rev()" rustc --edition 2021 "$DEMO_DIR/inf_take_rev_fail.rs" -o "$B/x"
echo "## Swift"; swift isw inf.swift; set +e; "$B/isw"; st=$?; set -e; echo "   (process exit status $st; 132 = trap)"
echo "## Julia"; jl inf.jl
} 2>&1 | grep -v 'Illegal instruction' | tee "$DEMO_DIR/output.txt"
