#!/usr/bin/env python3
"""In-sample check of the D-023 repair: re-run P1 and P2 on the pilot checkouts of every eligible Rust pilot
unit (pilot/runs/rust/units-status.csv), in the pilot layout:
/home/user/research-work/pilot-runs-v2/rust/<slug>/<LEVEL>/{facts.jsonl.gz,run.json}. Same repo ids and commits
as the pilot, so the coordinator can run the engine and compare with the pilot labels."""
import csv
import gzip
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
COMMON = os.path.join(ROOT, "analyzers", "common")
UNITS = "/home/user/research-work/pilot-units/rust"
OUT = "/home/user/research-work/pilot-runs-v2/rust"
WORK = "/home/user/research-work/main-rust"


def main():
    rows = [r for r in csv.DictReader(open(os.path.join(ROOT, "pilot", "runs", "rust", "units-status.csv")))
            if r["eligibility"] == "OK"]
    summary = {}
    for r in rows:
        slug, d = r["slug"], os.path.join(UNITS, r["slug"])
        commit = r["pinned_commit"]
        if not re.fullmatch(r"[0-9a-f]{40}", commit):
            commit = "sha256:" + commit.split("sha256=")[-1]
        budget = 300.0
        for L in ("P1", "P2"):
            od = os.path.join(OUT, slug, L)
            os.makedirs(od, exist_ok=True)
            subprocess.run([os.path.join(HERE, "analyze"), "--level", L, "--repo", d, "--facts-dir", od,
                            "--run-meta", os.path.join(od, "run.json"), "--repo-id", r["unit_key"], "--commit", commit,
                            "--work", WORK, "--frontend-time-limit", str(int(budget))], capture_output=True, text=True)
            m = json.load(open(os.path.join(od, "run.json")))
            budget = max(5.0, budget - (m.get("wall_seconds") or 0))
            gz = os.path.join(od, "facts.jsonl.gz")
            p = os.path.join(WORK, "scratch", "v2val.jsonl")
            with gzip.open(gz, "rb") as fi, open(p, "wb") as fo:
                shutil.copyfileobj(fi, fo)
            v = subprocess.run([sys.executable, "-m", "engine.validate_ir", p], cwd=COMMON, capture_output=True, text=True)
            mm = re.search(r"(\d+) facts, (\d+) invalid", v.stdout + v.stderr)
            m["ir_validation"] = {"facts": int(mm.group(1)), "invalid": int(mm.group(2))} if mm else None
            json.dump(m, open(os.path.join(od, "run.json"), "w"), indent=1)
            summary.setdefault(slug, {})[L] = {"wall_s": m.get("wall_seconds"), "sites": m.get("candidate_facts"),
                                               "files": m.get("files_analysed"),
                                               "functions": (m.get("frontend_stats") or {}).get("functions"),
                                               "invalid": (m.get("ir_validation") or {}).get("invalid")}
            print(slug, L, summary[slug][L], flush=True)
    json.dump(summary, open(os.path.join(OUT, "_summary.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
