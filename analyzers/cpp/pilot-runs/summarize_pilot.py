"""Write pilot/runs/cpp/units-status.csv from the bulk output (pilot/run-protocol.md section 5) and print
the aggregates used in pilot/runs/cpp/README.md.

  python3 -I summarize_pilot.py [--out /home/user/research-work/pilot-runs/cpp]
"""
import argparse
import csv
import json
import os
import statistics
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
LEVELS = ["P0", "P1", "P2", "P3", "F"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/home/user/research-work/pilot-runs/cpp")
    ap.add_argument("--units", default=os.path.join(ROOT, "pilot", "units.csv"))
    ap.add_argument("--csv", default=os.path.join(ROOT, "pilot", "runs", "cpp", "units-status.csv"))
    a = ap.parse_args()
    rows = sorted([r for r in csv.DictReader(open(a.units)) if r["language"] == "cpp"], key=lambda r: int(r["draw_order"]))
    scr = json.load(open(os.path.join(a.out, "screening.json")))
    cols = ["unit_key", "slug", "frame_domain", "frame_source", "phase2_candidate", "checkout_outcome", "head_sha",
            "cpp_lines", "cpp_files", "vendored_line_share", "generated_line_share", "eligibility"]
    for L in LEVELS:
        cols += [f"{L}_attempted", f"{L}_outcome", f"{L}_first_error", f"{L}_wall_s", f"{L}_cpu_s", f"{L}_peak_mb",
                 f"{L}_files_seen", f"{L}_files_analysed", f"{L}_files_failed", f"{L}_candidate_sites"]
    os.makedirs(os.path.dirname(a.csv), exist_ok=True)
    agg = {L: {"wall": [], "cpu": [], "mem": []} for L in LEVELS}
    fdom = {}
    invalid = 0
    with open(a.csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            s = scr[r["unit_key"]]
            lines = s.get("lines") or 0
            o = {"unit_key": r["unit_key"], "slug": s["slug"], "frame_domain": r["frame_domain"],
                 "frame_source": r["frame_source"], "phase2_candidate": r["phase2_candidate"],
                 "checkout_outcome": s["checkout"], "head_sha": r["head_sha"], "cpp_lines": lines,
                 "cpp_files": s.get("files", ""),
                 "vendored_line_share": f"{(s.get('vendored_lines', 0) / lines):.3f}" if lines else "",
                 "generated_line_share": f"{(s.get('generated_lines', 0) / lines):.3f}" if lines else "",
                 "eligibility": s["eligibility"] + (f" (duplicate of {s['duplicate_of']})" if s.get("duplicate_of") else "")}
            for L in LEVELS:
                p = os.path.join(a.out, s["slug"], L, "run.json")
                if not os.path.exists(p):
                    o[f"{L}_attempted"] = "no"
                    continue
                m = json.load(open(p))
                b = m.get("build") or {}
                o[f"{L}_attempted"] = "yes"
                if L in ("P3", "F"):
                    o[f"{L}_outcome"] = b.get("outcome", "other")
                    o[f"{L}_first_error"] = (b.get("first_error") or m.get("error") or "").replace("\n", " ")[:300]
                else:
                    o[f"{L}_outcome"] = "error" if m.get("error") else "ok"
                    o[f"{L}_first_error"] = (m.get("error") or "")[:300]
                o[f"{L}_wall_s"] = m.get("wall_seconds")
                o[f"{L}_cpu_s"] = m.get("cpu_seconds")
                o[f"{L}_peak_mb"] = m.get("peak_memory_mb")
                o[f"{L}_files_seen"] = m.get("files_seen")
                o[f"{L}_files_analysed"] = m.get("files_analysed")
                o[f"{L}_files_failed"] = m.get("files_failed")
                cs = m.get("candidate_facts")
                gz = os.path.join(a.out, s["slug"], L, "facts.jsonl.gz")
                if cs is None and os.path.exists(gz):
                    import gzip
                    with gzip.open(gz, "rt") as fz:
                        cs = sum(1 for line in fz if '"fact":"site"' in line or '"fact": "site"' in line)
                o[f"{L}_candidate_sites"] = cs
                fv = m.get("facts_validation") or {}
                invalid += fv.get("invalid", 0) or 0
                if m.get("wall_seconds") is not None:
                    agg[L]["wall"].append(m["wall_seconds"])
                    agg[L]["cpu"].append(m.get("cpu_seconds") or 0)
                    agg[L]["mem"].append(m.get("peak_memory_mb") or 0)
                if L == "F":
                    fdom.setdefault(r["frame_domain"], []).append(b.get("outcome", "other"))
            w.writerow(o)
    print("invalid facts:", invalid)
    for L in LEVELS:
        x = agg[L]
        if x["wall"]:
            print(L, "n", len(x["wall"]), "wall median", round(statistics.median(x["wall"]), 1), "max", max(x["wall"]),
                  "cpu median", round(statistics.median(x["cpu"]), 1), "mem max", max(x["mem"]))
    for d, outs in sorted(fdom.items()):
        ok = sum(1 for z in outs if z in ("ok", "partial"))
        print("F", d, f"{ok}/{len(outs)} built (ok or partial)", sorted(outs))
    size = subprocess.run(["du", "-sb", a.out], capture_output=True, text=True).stdout.split()[0]
    print("bulk bytes", size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
