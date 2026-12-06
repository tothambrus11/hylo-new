#!/usr/bin/env python3
"""Labeller-model trial (deviation DV-2): task files for a second labeller model on a seeded
sample of the doubled regions of the main draw.

  python3 -I main-study/model-trial/setup_trial.py --lang rust [--n 50] [--batch s001]

Sample: the n doubled regions of the language with the smallest
prn(MAIN_SEED, language, region_key, "model-trial"). Each gets a new opaque task id
("S" + 11 hex digits of a hash of seed, language, region key and batch) so that nothing in the
trial's task files points to the main batches. Task content (repo, commit, path, range,
line_ranges) is copied from the main study's copy-1 task.

Outputs
  main-study/labels-model-trial/<language>/<batch>/tasks.jsonl   (seeded random order)
  main-study/labels-model-trial/_manifests/<language>/trial-tasks.csv
      trial_task_id, batch, region_key, main_task_copy1, main_batch_copy1, main_task_copy2,
      main_batch_copy2, prn_trial
"""
import argparse
import csv
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "main-study" / "tools"))
import toolkit as K  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--lang", required=True)
ap.add_argument("--n", type=int, default=50)
ap.add_argument("--batch", default="s001")
ap.add_argument("--exclude-from", nargs="*", default=[],
                help="earlier trial-tasks.csv files whose regions are not drawn again")
a = ap.parse_args()

main = ROOT / "main-study" / "labels"
regions = list(csv.DictReader(open(main / "_manifests" / a.lang / "regions.csv", newline="")))
done = set()
for f in a.exclude_from:
    done |= {r["region_key"] for r in csv.DictReader(open(f, newline=""))}
dbl = [r for r in regions if r["double"] == "1" and r["region_key"] not in done]
for r in dbl:
    r["_prn"] = K.prn(K.MAIN_SEED, a.lang, r["region_key"], "model-trial")
dbl.sort(key=lambda r: r["_prn"])
pick = dbl[: a.n]

tasks = {}
for bdir in (main / a.lang).iterdir():
    if bdir.is_dir():
        for line in (bdir / "tasks.jsonl").read_text().splitlines():
            t = json.loads(line)
            tasks[t["task_id"]] = t

out_rows, out_tasks = [], []
for r in pick:
    tids, bats = json.loads(r["task_ids"]), json.loads(r["batches"])
    t = dict(tasks[tids[0]])
    h = hashlib.sha256(f"{K.MAIN_SEED}|model-trial|{a.lang}|{r['region_key']}|{a.batch}".encode()).hexdigest()
    t["task_id"] = "S" + h[:11]
    out_tasks.append(t)
    out_rows.append({"trial_task_id": t["task_id"], "batch": a.batch, "region_key": r["region_key"],
                     "main_task_copy1": tids[0], "main_batch_copy1": bats[0],
                     "main_task_copy2": tids[1], "main_batch_copy2": bats[1],
                     "prn_trial": f"{r['_prn']:.12f}"})
out_tasks.sort(key=lambda t: K.prn(K.MAIN_SEED, a.lang, t["task_id"], "model-trial-order"))

troot = ROOT / "main-study" / "labels-model-trial"
bdir = troot / a.lang / a.batch
bdir.mkdir(parents=True, exist_ok=True)
with open(bdir / "tasks.jsonl", "w") as f:
    for t in out_tasks:
        f.write(json.dumps(t) + "\n")
mdir = troot / "_manifests" / a.lang
mdir.mkdir(parents=True, exist_ok=True)
mf = mdir / "trial-tasks.csv"
old = list(csv.DictReader(open(mf, newline=""))) if mf.exists() else []
old = [o for o in old if o["batch"] != a.batch]
with open(mf, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
    w.writeheader()
    w.writerows(old + out_rows)
print(f"{a.lang} {a.batch}: {len(out_tasks)} tasks from {len(dbl)} doubled regions available")
