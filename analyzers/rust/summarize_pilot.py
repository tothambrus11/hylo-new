#!/usr/bin/env python3
"""Summary tables for pilot/runs/rust/README.md from units-status.csv and the bulk output."""
import csv
import os
import statistics
import subprocess
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
STATUS = os.path.join(ROOT, "pilot", "runs", "rust", "units-status.csv")
BULK = "/home/user/research-work/pilot-runs/rust"
LEVELS = ["P0", "P1", "P2", "P3", "F"]


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


rows = list(csv.DictReader(open(STATUS)))
print("Units: %d" % len(rows))
print()
print("| Frame domain | units | checkout OK | NR-clone | eligible | INEL-E12 | INEL-E4 | INEL-E3 |")
print("|---|---|---|---|---|---|---|---|")
for dom in sorted({r["frame_domain"] for r in rows}) + ["all"]:
    rs = [r for r in rows if dom == "all" or r["frame_domain"] == dom]
    c = Counter(r["eligibility"] for r in rs)
    co = Counter(r["checkout_outcome"] for r in rs)
    print("| %s | %d | %d | %d | %d | %d | %d | %d |" % (dom, len(rs), co["OK"], co["NR-clone"], c["OK"], c["INEL-E12"],
                                                       c["INEL-E4"], c["INEL-E3"]))
print()
print("F build outcomes (eligible units with phase2_candidate = 1):")
print()
outs = sorted({r["F_outcome"] for r in rows if r["F_attempted"] == "1"})
print("| Frame domain | attempted | " + " | ".join(outs) + " | success rate (ok + partial) |")
print("|---|---|" + "---|" * len(outs) + "---|")
for dom in sorted({r["frame_domain"] for r in rows}) + ["all"]:
    rs = [r for r in rows if (dom == "all" or r["frame_domain"] == dom) and r["F_attempted"] == "1"]
    c = Counter(r["F_outcome"] for r in rs)
    ok = c["ok"] + c["partial"]
    print("| %s | %d | " % (dom, len(rs)) + " | ".join(str(c[o]) for o in outs) +
          " | %s |" % ("%d/%d (%.0f%%)" % (ok, len(rs), 100 * ok / len(rs)) if rs else "–"))
print()
print("P3 outcomes: " + ", ".join("%s %d" % kv for kv in Counter(r["P3_outcome"] for r in rows
                                                                 if r["P3_attempted"] == "1").most_common()))
print()
print("| Level | runs | wall s median | wall s max | CPU s median | peak MB median | peak MB max | candidate sites (sum) | invalid facts |")
print("|---|---|---|---|---|---|---|---|---|")
for L in LEVELS:
    rs = [r for r in rows if r[L + "_attempted"] == "1"]
    w = [f(r[L + "_wall_s"]) for r in rs if f(r[L + "_wall_s"]) is not None]
    c = [f(r[L + "_cpu_s"]) for r in rs if f(r[L + "_cpu_s"]) is not None]
    m = [f(r[L + "_peak_mb"]) for r in rs if f(r[L + "_peak_mb"]) is not None]
    s = sum(int(r[L + "_candidate_sites"]) for r in rs if r[L + "_candidate_sites"] not in ("", "None"))
    inv = sum(int(r[L + "_facts_invalid"]) for r in rs if r[L + "_facts_invalid"] not in ("", "None"))
    if not rs:
        continue
    print("| %s | %d | %.1f | %.1f | %.1f | %.0f | %.0f | %d | %d |" % (
        L, len(rs), statistics.median(w), max(w), statistics.median(c), statistics.median(m), max(m), s, inv))
print()
du = subprocess.run(["du", "-sb", BULK], capture_output=True, text=True).stdout.split()[0]
dus = subprocess.run(["du", "-sh", BULK], capture_output=True, text=True).stdout.split()[0]
units_du = subprocess.run(["du", "-sh", "/home/user/research-work/pilot-units/rust"], capture_output=True,
                          text=True).stdout.split()[0]
print("Bulk output `%s`: %s (%s bytes); checkouts `/home/user/research-work/pilot-units/rust`: %s." % (
    BULK, dus, du, units_du))
