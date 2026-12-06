#!/usr/bin/env bash
source "$(dirname "$0")/../common/env.sh"
{
versions
echo "## Swift: instructions executed inside each operation (valgrind callgrind, deterministic)"
swift sw strings.swift
printf '   %-10s %-22s %-22s %-28s %-28s %-18s %s\n' n "Character offset n/4" "utf8 offset n/2" "utf16 count+offset (1st)" "utf16 offset (2nd)" "String.count" "utf8.count"
for n in 10000 100000 1000000; do
  printf '   %-10s' $n; for f in probeCharOffset probeUTF8Offset probeUTF16First probeUTF16Second probeCount probeUTF8Count; do printf ' %-22s' "$(ir "$B/sw" "*$f*" $n)"; done; echo
done
echo "## Rust: instructions executed inside each operation (callgrind)"
rust rs strings.rs
printf '   %-10s %-22s %-28s %-22s %s\n' n "chars().nth(n/3)" "byte slice at mid boundary" "chars().count()" "len()"
for n in 10000 100000 1000000; do
  printf '   %-10s' $n; for f in probe_chars_nth probe_byte_slice probe_chars_count probe_len; do printf ' %-22s' "$(ir "$B/rs" $f $n)"; done; echo
done
echo "## Julia (minimum wall time; timing, not a count)"; jl strings.jl
echo "## C++: the standard library has no code point or grapheme view of std::string (not applicable)"
} 2>&1 | tee "$DEMO_DIR/output.txt"
