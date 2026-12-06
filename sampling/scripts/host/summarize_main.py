#!/usr/bin/env python3
"""Per-stratum summary of main-study sample files (for README-cpp-host.md).

Usage: python3 -I summarize_main.py FILE.csv [FILE.csv ...]
Prints a markdown table: file, stratum, N_h, planned n_h, rows written, rows
URL-checked (head_sha or url_check present), precheck failures, and for Swift the
Apple-only import classes among scanned rows.
"""
import csv
import os
import sys
from collections import Counter, OrderedDict

print("| file | stratum | N_h | n_h | rows | checked | E10 precheck | Swift imports (scanned) |")
print("|---|---|---|---|---|---|---|---|")
for p in sys.argv[1:]:
    rows = list(csv.DictReader(open(p, newline="", encoding="utf-8")))
    st = OrderedDict()
    for r in rows:
        st.setdefault(r["stratum"], []).append(r)
    for s, rs in st.items():
        chk = [r for r in rs if r["url_check"]]
        bad = sum(1 for r in rs if r["outcome"].startswith("INEL-E10"))
        sw = ""
        if rs[0]["language"] == "swift":
            c = Counter(r.get("x_apple_only_imports", "").split(":")[0] for r in rs
                        if r.get("x_apple_only_imports", "") and not r["x_apple_only_imports"].startswith("not-scanned"))
            sw = ", ".join(f"{k} {v}" for k, v in sorted(c.items()))
        print(f"| {os.path.basename(p)} | {s} | {rs[0]['N_h']} | {rs[0]['n_h']} | {len(rs)} | {len(chk)} | {bad} | {sw} |")
