#!/usr/bin/env python3
"""Draw the pilot's site samples for double labelling (sampling/design.md 7.2).

Deviation from the design, recorded as decision D-015: k = 4 proxy-detected sites
and r = 2 random code regions per repository (design: 10 and 3).

Usage: python3 pilot/draw_label_sample.py
"""
import csv
import gzip
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REC = Path("/home/user/research-work/pilot-records")
CO = Path("/home/user/research-work/pilot-units")
STAGE = Path("/home/user/research-work/labelling/pilot")
SEED = "D5-pilot-labels-2026-12-06"
K, R = 4, 2

for lang in ["cpp", "rust", "swift", "julia"]:
    st = STAGE / lang
    (st / "p1").mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(open(ROOT / "pilot" / "runs" / lang / "units-status.csv")))
    recs = []
    with open(st / "build.csv", "w", newline="") as fb, open(st / "checkouts.csv", "w", newline="") as fc:
        wb, wc = csv.writer(fb), csv.writer(fc)
        wb.writerow(["repo", "build_status"])
        wc.writerow(["repo", "dir"])
        for r in rows:
            src = REC / lang / r["slug"] / "P1" / "records.jsonl.gz"
            if not src.exists():
                continue
            dst = st / "p1" / f"{r['slug']}.jsonl"
            with gzip.open(src, "rb") as fi, open(dst, "wb") as fo:
                shutil.copyfileobj(fi, fo)
            recs.append(str(dst))
            att = str(r.get("F_attempted", "")).strip() in ("1", "true", "True", "yes")
            out = (r.get("F_outcome") or "").strip()
            status = "BUILD-NA" if not att else ("BUILD-OK" if out in ("ok", "partial") else "BUILD-FAIL")
            wb.writerow([r["unit_key"], status])
            wc.writerow([r["unit_key"], str(CO / lang / r["slug"])])
    out_dir = ROOT / "pilot" / "labels" / "pilot-sites" / lang
    cmd = [sys.executable, "-I", str(ROOT / "analyzers" / "common" / "sample_sites.py"),
           "--records", *recs, "--sample", str(ROOT / "pilot" / "units.csv"),
           "--build-status", str(st / "build.csv"), "--checkouts", str(st / "checkouts.csv"),
           "--out-dir", str(out_dir), "--seed", SEED, "--k", str(K), "--sample-b", "--r", str(R)]
    p = subprocess.run(cmd, capture_output=True, text=True)
    print(lang, p.returncode, (p.stdout + p.stderr).strip()[-600:])
