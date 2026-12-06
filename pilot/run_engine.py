#!/usr/bin/env python3
"""Central engine run over the stored pilot facts (decision D-014).

For every language, unit and level that has a stored facts file, run the frozen
shared engine and write records and a run summary. One engine version processes
every unit and level.

Usage: python3 pilot/run_engine.py [--languages cpp,rust,swift,julia] [--jobs 3]

Inputs : /home/user/research-work/pilot-runs/<lang>/<slug>/<LEVEL>/facts.jsonl.gz
         pilot/runs/<lang>/units-status.csv (unit_key, slug, pinned commit)
Outputs: /home/user/research-work/pilot-records/<lang>/<slug>/<LEVEL>/records.jsonl.gz
         .../run-summary.json
         pilot/runs/engine-run.csv (one row per language, unit and level)
"""
import argparse
import concurrent.futures
import csv
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FACTS = Path("/home/user/research-work/pilot-runs")
OUT = Path("/home/user/research-work/pilot-records")
LEVELS = ["P0", "P1", "P2", "P3", "F"]


def unit_table(lang):
    rows = {}
    p = ROOT / "pilot" / "runs" / lang / "units-status.csv"
    with open(p, newline="") as f:
        for r in csv.DictReader(f):
            commit = (r.get("pinned_commit") or r.get("pinned_sha") or r.get("head_sha")
                      or r.get("commit") or "")
            rows[r["slug"]] = (r["unit_key"], commit or "unknown")
    return rows


def run_one(job):
    lang, slug, level, unit_key, commit = job
    facts = FACTS / lang / slug / level / "facts.jsonl.gz"
    outdir = OUT / lang / slug / level
    outdir.mkdir(parents=True, exist_ok=True)
    records = outdir / "records.jsonl.gz"
    summary = outdir / "run-summary.json"
    t0 = time.time()
    cmd = [sys.executable, "-m", "engine", "--facts", str(facts), "--language", lang,
           "--level", level, "--repo", unit_key, "--commit", commit,
           "--out", str(records), "--summary", str(summary)]
    p = subprocess.run(cmd, cwd=ROOT / "analyzers" / "common", capture_output=True,
                       text=True, timeout=3600)
    row = {"language": lang, "slug": slug, "level": level, "unit_key": unit_key,
           "exit": p.returncode, "seconds": round(time.time() - t0, 1),
           "facts_bytes": facts.stat().st_size}
    if summary.exists():
        try:
            s = json.loads(summary.read_text())
            for k, v in s.items():
                if isinstance(v, (int, float, str)):
                    row[f"s_{k}"] = v
        except json.JSONDecodeError:
            row["exit"] = row["exit"] or -1
    if p.returncode != 0:
        row["stderr"] = p.stderr.strip().splitlines()[-1][:300] if p.stderr.strip() else ""
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--languages", default="cpp,rust,swift,julia")
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    jobs = []
    for lang in a.languages.split(","):
        units = unit_table(lang)
        for slug, (unit_key, commit) in sorted(units.items()):
            for level in LEVELS:
                if (FACTS / lang / slug / level / "facts.jsonl.gz").exists():
                    jobs.append((lang, slug, level, unit_key, commit))
    rows = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.jobs) as ex:
        for i, row in enumerate(ex.map(run_one, jobs), 1):
            rows.append(row)
            if i % 25 == 0:
                print(f"{i}/{len(jobs)}", file=sys.stderr, flush=True)
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    dest = ROOT / "pilot" / "runs" / f"engine-run-{'-'.join(a.languages.split(','))}.csv"
    with open(dest, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    bad = [r for r in rows if r["exit"] != 0]
    print(f"{len(rows)} runs, {len(bad)} failed; wrote {dest}")
    for r in bad[:10]:
        print("FAILED", r["language"], r["slug"], r["level"], r.get("stderr", ""))


if __name__ == "__main__":
    main()
