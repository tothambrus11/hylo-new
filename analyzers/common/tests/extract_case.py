"""Extract the stored pilot facts behind one error-analysis case into a regression facts file.

python3 tests/extract_case.py LANG TASK_ID [--level P2] [--out tests/regressions/v2/<lang>_<task>.jsonl]

Reads pilot/analysis/error-analysis/<lang>/cases.jsonl (anchor, repo), pilot/runs/<lang>/units-status.csv (slug) and
/home/user/research-work/pilot-runs/<lang>/<slug>/<LEVEL>/facts.jsonl.gz; keeps the run fact, the file fact of the
anchor's file and every site fact of the function that holds the anchor (so that linked facts come along).
"""
import argparse
import csv
import gzip
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
RUNS = "/home/user/research-work/pilot-runs"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lang")
    ap.add_argument("task")
    ap.add_argument("--level", default="P2")
    ap.add_argument("--out")
    a = ap.parse_args()
    case = None
    for l in open(os.path.join(ROOT, "pilot", "analysis", "error-analysis", a.lang, "cases.jsonl")):
        c = json.loads(l)
        if c.get("task_id") == a.task:
            case = c
            break
    if case is None:
        sys.exit(f"no case {a.task}")
    slug = None
    for r in csv.DictReader(open(os.path.join(ROOT, "pilot", "runs", a.lang, "units-status.csv"))):
        if r["unit_key"] == case["repo"]:
            slug = r["slug"]
    facts = os.path.join(RUNS, a.lang, slug, a.level, "facts.jsonl.gz")
    an = case["anchor"]
    lines = [json.loads(l) for l in gzip.open(facts, "rt") if l.strip()]
    fid = None
    for f in lines:
        if f.get("fact") == "site" and f["anchor"]["path"] == an["path"] and abs(f["anchor"]["line"] - an["line"]) <= 1:
            fid = (f.get("function") or {}).get("id")
            if f["anchor"]["line"] == an["line"]:
                break
    keep = []
    for f in lines:
        k = f.get("fact")
        if k == "run" or (k == "file" and f.get("path") == an["path"]):
            keep.append(f)
        elif k == "site" and f["anchor"]["path"] == an["path"] and (
                (fid and (f.get("function") or {}).get("id") == fid) or (not fid and abs(f["anchor"]["line"] - an["line"]) <= 2)):
            keep.append(f)
    out = a.out or os.path.join(os.path.dirname(__file__), "regressions", "v2", f"{a.lang}_{a.task}.jsonl")
    with open(out, "w") as fh:
        for f in keep:
            fh.write(json.dumps(f, ensure_ascii=False) + "\n")
    print(out, len(keep), "facts;", case.get("defect"), an)


if __name__ == "__main__":
    main()
