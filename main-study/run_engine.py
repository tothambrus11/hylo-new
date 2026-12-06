#!/usr/bin/env python3
"""Central engine run over the stored main-study facts (decision D-014).

For every eligible unit and level with a stored facts file, run the frozen shared
engine and write records, a run summary and (at P2) the region-frame input.

Usage: python3 main-study/run_engine.py --languages rust,swift,julia [--levels P1,P2] [--jobs 3]

Inputs : /home/user/research-work/main-runs/<lang>/<slug>/<LEVEL>/facts.jsonl.gz
         main-study/runs/<lang>/units-status.csv (unit_key, slug, outcome, pin)
Outputs: /home/user/research-work/main-records/<lang>/<slug>/<LEVEL>/{records.jsonl.gz,
         run-summary.json, frame.jsonl}; main-study/runs/engine-run-<lang>.csv
"""
import argparse
import concurrent.futures
import csv
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FACTS = Path("/home/user/research-work/main-runs")
OUT = Path("/home/user/research-work/main-records")


def units(lang):
    with open(ROOT / "main-study" / "runs" / lang / "units-status.csv", newline="") as f:
        for r in csv.DictReader(f):
            if r["outcome"] == "OK":
                yield r["slug"], r["unit_key"], (r.get("pin") or "unknown")


def run_one(job):
    lang, slug, level, unit_key, commit = job
    facts = FACTS / lang / slug / level / "facts.jsonl.gz"
    outdir = OUT / lang / slug / level
    outdir.mkdir(parents=True, exist_ok=True)
    summary = outdir / "run-summary.json"
    cmd = [sys.executable, "-m", "engine", "--facts", str(facts), "--language", lang,
           "--level", level, "--repo", unit_key, "--commit", commit,
           "--out", str(outdir / "records.jsonl.gz"), "--summary", str(summary),
           "--frame", str(outdir / "frame.jsonl")]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=ROOT / "analyzers" / "common", capture_output=True,
                           text=True, timeout=3600)
        code, err = p.returncode, p.stderr
    except subprocess.TimeoutExpired:
        code, err = -9, "timeout"
    row = {"language": lang, "slug": slug, "level": level, "unit_key": unit_key,
           "exit": code, "seconds": round(time.time() - t0, 1)}
    if summary.exists():
        try:
            for k, v in json.loads(summary.read_text()).items():
                if isinstance(v, (int, float, str)):
                    row[f"s_{k}"] = v
        except json.JSONDecodeError:
            row["exit"] = row["exit"] or -1
    if code != 0:
        row["stderr"] = err.strip().splitlines()[-1][:300] if err.strip() else ""
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--languages", required=True)
    ap.add_argument("--levels", default="P1,P2")
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    for lang in a.languages.split(","):
        jobs, missing = [], 0
        for slug, unit_key, commit in units(lang):
            for level in a.levels.split(","):
                if (FACTS / lang / slug / level / "facts.jsonl.gz").exists():
                    jobs.append((lang, slug, level, unit_key, commit))
                else:
                    missing += 1
        with concurrent.futures.ThreadPoolExecutor(max_workers=a.jobs) as ex:
            rows = list(ex.map(run_one, jobs))
        keys = []
        for r in rows:
            for k in r:
                if k not in keys:
                    keys.append(k)
        dest = ROOT / "main-study" / "runs" / f"engine-run-{lang}.csv"
        with open(dest, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            w.writerows(rows)
        bad = [r for r in rows if r["exit"] != 0]
        print(f"{lang}: {len(rows)} runs, {len(bad)} failed, {missing} facts files missing; wrote {dest}")
        for r in bad[:8]:
            print("  FAILED", r["slug"], r["level"], r.get("stderr", ""))


if __name__ == "__main__":
    main()
