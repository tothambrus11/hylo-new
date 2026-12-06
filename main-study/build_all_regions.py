#!/usr/bin/env python3
"""Build the region frame of every eligible main-study unit of the given languages.

Uses the engine's frame output and the records of the syntax level with local
type inference (P2) for the proxy strata, as the pre-registration states.

Usage: python3 main-study/build_all_regions.py --languages rust,swift,julia [--jobs 3]
Output: /home/user/research-work/main-regions/<lang>/<slug>.json.gz
        main-study/runs/regions-<lang>.csv (one row per unit: outcome, span source, counts)
"""
import argparse
import concurrent.futures
import csv
import gzip
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REC = Path("/home/user/research-work/main-records")
CO = Path("/home/user/research-work/main-units")
OUT = Path("/home/user/research-work/main-regions")


def one(job):
    lang, slug, unit_key, commit = job
    out = OUT / lang / f"{slug}.json.gz"
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-I", str(ROOT / "main-study" / "tools" / "build_regions.py"),
           "--lang", lang, "--repo", unit_key, "--commit", commit,
           "--checkout", str(CO / lang / slug),
           "--frame", str(REC / lang / slug / "P2" / "frame.jsonl"),
           "--records", str(REC / lang / slug / "P2" / "records.jsonl.gz"),
           "--out", str(out)]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
        code, msg = p.returncode, (p.stderr or p.stdout).strip().splitlines()[-1:] or [""]
    except subprocess.TimeoutExpired:
        code, msg = -9, ["timeout"]
    row = {"language": lang, "slug": slug, "unit_key": unit_key, "exit": code, "message": msg[0][:200]}
    if out.exists():
        try:
            d = json.load(gzip.open(out, "rt"))
            regs = d.get("regions", [])
            row["regions"] = len(regs)
            row["span_source"] = d.get("span_source", "")
            row["scope_source"] = d.get("scope_source", "")
            for g in ("R", "T", "Q", "A", "N"):
                row[f"n_{g}"] = sum(1 for r in regs if r.get("stratum") == g)
        except Exception as e:  # noqa: BLE001
            row["exit"] = row["exit"] or -2
            row["message"] = f"unreadable output: {e}"[:200]
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--languages", required=True)
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    for lang in a.languages.split(","):
        jobs = []
        with open(ROOT / "main-study" / "runs" / lang / "units-status.csv", newline="") as f:
            for r in csv.DictReader(f):
                if r["outcome"] == "OK":
                    jobs.append((lang, r["slug"], r["unit_key"], r.get("pin") or "unknown"))
        with concurrent.futures.ThreadPoolExecutor(max_workers=a.jobs) as ex:
            rows = list(ex.map(one, jobs))
        keys = []
        for r in rows:
            for k in r:
                if k not in keys:
                    keys.append(k)
        dest = ROOT / "main-study" / "runs" / f"regions-{lang}.csv"
        with open(dest, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            w.writerows(rows)
        bad = [r for r in rows if r["exit"] != 0]
        src = {}
        for r in rows:
            src[r.get("span_source", "?")] = src.get(r.get("span_source", "?"), 0) + 1
        print(f"{lang}: {len(rows)} units, {len(bad)} failed, span sources {src}, "
              f"regions {sum(int(r.get('regions', 0) or 0) for r in rows)}")
        for r in bad[:6]:
            print("  FAILED", r["slug"], r["message"])


if __name__ == "__main__":
    main()
