"""Summary figures for pilot/runs/swift/README.md from units-status.csv and the bulk layout.

    python3 ci/swift/summarize.py
"""
import csv
import json
import os
import statistics as stat
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = "/home/user/research-work/pilot-runs/swift"


def du(path):
    n = 0
    for root, dirs, files in os.walk(path):
        for f in files:
            n += os.path.getsize(os.path.join(root, f))
    return n


rows = list(csv.DictReader(open(os.path.join(RESEARCH, "pilot", "runs", "swift", "units-status.csv"))))
print("checkout:", Counter(r["checkout"] for r in rows))
print("eligibility:", Counter(r["eligibility"] for r in rows))
print("eligibility by domain:", {d: dict(Counter(r["eligibility"] for r in rows if r["frame_domain"] == d)) for d in "RAH"})
for L in ["P0", "P1", "P2", "P3", "F"]:
    w = [float(r[f"{L}_wall_s"]) for r in rows if r.get(f"{L}_wall_s")]
    c = [float(r[f"{L}_cpu_s"]) for r in rows if r.get(f"{L}_cpu_s")]
    m = [float(r[f"{L}_peak_mb"]) for r in rows if r.get(f"{L}_peak_mb")]
    s = [int(r[f"{L}_candidate_sites"]) for r in rows if r.get(f"{L}_candidate_sites")]
    if w:
        print(f"{L}: n={len(w)} wall median {stat.median(w):.1f} max {max(w):.1f}; cpu median {stat.median(c):.1f} max "
              f"{max(c):.1f}; peak MB median {stat.median(m):.0f} max {max(m):.0f}; sites total {sum(s)}")
    print(f"  {L} outcomes:", dict(Counter(r[f'{L}_outcome'] for r in rows if r.get(f'{L}_attempted') == '1')))
f = [r for r in rows if r.get("F_attempted") == "1"]
for key in ("frame_domain", "F_where"):
    g = defaultdict(Counter)
    for r in f:
        g[r[key]][r["F_outcome"]] += 1
    for k, v in g.items():
        okn = v["ok"] + v["partial"]
        print(f"F by {key}={k}: {dict(v)}; built (ok or partial) {okn}/{sum(v.values())}")
cim = [json.load(open(os.path.join(OUT, p))) for p in os.listdir(OUT) if p.startswith("ci-minutes")]
print("CI minutes per run:", [round(sum(x.values()), 1) for x in cim], "total", round(sum(sum(x.values()) for x in cim), 1))
print("bulk size MB:", round(du(OUT) / 1e6, 1), "checkouts MB:", round(du("/home/user/research-work/pilot-units/swift") / 1e6, 1))
