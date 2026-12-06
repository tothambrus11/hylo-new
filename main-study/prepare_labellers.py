#!/usr/bin/env python3
"""Private working directories for the labellers of a draw (decision D-016, D-024).

For every batch under <labels-root>/<language>/ creates
/home/user/research-work/labellers/<tag>/<language>/<batch>/checkouts.tsv, the map from each
repository of the batch's tasks to its checkout, and checks that every task's file exists and
has the lines the task names. Writes <labels-root>/_assignments/<language>.csv
(language, batch, labeller, workdir, log) for the independence audit; the log column is
filled in when the labeller's session ends.

Usage: python3 -I main-study/prepare_labellers.py --lang rust [--labels-root main-study/labels]
"""
import argparse
import csv
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UNITS = Path("/home/user/research-work/main-units")
WORK = Path("/home/user/research-work/labellers")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", required=True)
    ap.add_argument("--labels-root", default="main-study/labels")
    ap.add_argument("--id-prefix", default="L-m", help="labeller ids are <prefix>-<language>-<batch>")
    a = ap.parse_args()
    root = ROOT / a.labels_root
    tag = root.name
    slug = {}
    with open(ROOT / "main-study" / "units-final.csv", newline="") as f:
        for r in csv.DictReader(f):
            if r["language"] == a.lang:
                slug[r["unit_key"]] = (r["slug"], r["commit"])
    rows, problems, ntasks = [], [], 0
    for bdir in sorted(p for p in (root / a.lang).iterdir() if p.is_dir()):
        batch = bdir.name
        work = WORK / tag / a.lang / batch
        work.mkdir(parents=True, exist_ok=True)
        repos = {}
        for line in (bdir / "tasks.jsonl").read_text().splitlines():
            t = json.loads(line)
            ntasks += 1
            s, commit = slug[t["repo"]]
            if commit != t["commit"]:
                problems.append(f"{batch} {t['task_id']}: commit differs from units-final")
            co = UNITS / a.lang / s
            repos[t["repo"]] = co
            fp = co / t["path"]
            if not fp.is_file():
                problems.append(f"{batch} {t['task_id']}: missing file {fp}")
                continue
            with open(fp, "rb") as fh:
                n = sum(1 for _ in fh)
            if t["end_line"] > n + 1:
                problems.append(f"{batch} {t['task_id']}: end_line {t['end_line']} > {n} lines")
        with open(work / "checkouts.tsv", "w") as f:
            f.write("repo\tcheckout\n")
            for repo, co in sorted(repos.items()):
                f.write(f"{repo}\t{co}\n")
        rows.append({"language": a.lang, "batch": batch,
                     "labeller": f"{a.id_prefix}-{a.lang}-{batch}",
                     "workdir": str(work), "log": ""})
    out = root / "_assignments"
    out.mkdir(exist_ok=True)
    dest = out / f"{a.lang}.csv"
    old = {}
    if dest.exists():
        with open(dest, newline="") as f:
            old = {r["batch"]: r for r in csv.DictReader(f)}
    for r in rows:
        if r["batch"] in old:
            r["log"] = old[r["batch"]].get("log", "")
    with open(dest, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["language", "batch", "labeller", "workdir", "log"])
        w.writeheader()
        w.writerows(rows)
    print(f"{a.lang}: {len(rows)} batches, {ntasks} tasks, {len(problems)} problems")
    for p in problems[:20]:
        print("  ", p)


if __name__ == "__main__":
    main()
