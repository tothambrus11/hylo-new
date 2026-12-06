#!/usr/bin/env python3
"""Record labeller session logs in the assignment tables used by the independence audit.

Usage: python3 -I main-study/set_logs.py [--labels-root main-study/labels] lang:batch=session ...

`session` is the labeller's session id; its transcript is copied (if present) from the session's
task directory to /home/user/research-work/labellers/logs/<tag>/<lang>-<batch>.jsonl, and that
path is written to the `log` column.
"""
import argparse
import csv
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TASKS = Path("/tmp/claude-0/-home-user/9379059a-2432-5fd9-941c-79a5feadf2cd/tasks")
LOGS = Path("/home/user/research-work/labellers/logs")

ap = argparse.ArgumentParser()
ap.add_argument("--labels-root", default="main-study/labels")
ap.add_argument("pairs", nargs="+")
a = ap.parse_args()
root = ROOT / a.labels_root
by = {}
for p in a.pairs:
    key, sess = p.split("=")
    lang, batch = key.split(":")
    by.setdefault(lang, {})[batch] = sess
for lang, m in by.items():
    f = root / "_assignments" / f"{lang}.csv"
    rows = list(csv.DictReader(open(f, newline="")))
    for r in rows:
        if r["batch"] in m:
            src = TASKS / f"{m[r['batch']]}.output"
            dst = LOGS / root.name / f"{lang}-{r['batch']}.jsonl"
            dst.parent.mkdir(parents=True, exist_ok=True)
            if src.exists():
                shutil.copyfile(src, dst)
            r["log"] = str(dst)
            r["session"] = m[r["batch"]]
    keys = ["language", "batch", "labeller", "workdir", "log", "session"]
    with open(f, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in keys})
    print(lang, sorted(m))
