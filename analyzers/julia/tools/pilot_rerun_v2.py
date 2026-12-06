"""In-sample check of the repair round (D-023): P1 and P2 of the repaired front end on the pilot checkouts, in the
pilot layout (pilot/run-protocol.md section 5), facts only (the coordinator runs the engine centrally).

    analyzers/julia/tools/pilot_rerun_v2.py [--jobs 2] [slug ...]

Reads the pilot state (/home/user/research-work/pilot-runs/julia/_state.json) for each unit's key, commit and
eligibility; writes /home/user/research-work/pilot-runs-v2/julia/<slug>/<P1|P2>/{facts.jsonl.gz,run.json} and
/home/user/research-work/pilot-runs-v2/julia/summary.json. Run with the analyzer's venv Python.
"""
import argparse
import concurrent.futures as cf
import gzip
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
JL = os.path.abspath(os.path.join(HERE, ".."))
COMMON = os.path.abspath(os.path.join(JL, "..", "common"))
CO = "/home/user/research-work/pilot-units/julia"
STATE = "/home/user/research-work/pilot-runs/julia/_state.json"
OUT = "/home/user/research-work/pilot-runs-v2/julia"
WORK = "/home/user/research-work/main-julia/work/pilot-v2"


def validate(path):
    sys.path.insert(0, COMMON)
    import jsonschema
    schema = json.load(open(os.path.join(COMMON, "ir.schema.json")))
    v = jsonschema.Draft202012Validator(schema)
    n = bad = 0
    first = None
    for line in open(path):
        n += 1
        errs = list(v.iter_errors(json.loads(line)))
        if errs:
            bad += 1
            first = first or (str(errs[0].message)[:300])
    return {"lines": n, "invalid": bad, "first_error": first}


def run_unit(slug, st):
    repo = os.path.join(CO, slug)
    work = os.path.join(WORK, slug)
    os.makedirs(work, exist_ok=True)
    d1, d2 = os.path.join(OUT, slug, "P1"), os.path.join(OUT, slug, "P2")
    os.makedirs(d1, exist_ok=True)
    os.makedirs(d2, exist_ok=True)
    f2, f1 = os.path.join(work, "p2.jsonl"), os.path.join(work, "p1.jsonl")
    cmd = [sys.executable, os.path.join(JL, "analyze"), "--level", "P2", "--repo", repo, "--repo-id", st["unit_key"],
           "--commit", st["commit"], "--out", os.path.join(work, "records.jsonl"), "--run-meta", os.path.join(d2, "run.json"),
           "--no-engine", "--facts-out", f2, "--p1-out", f1, "--p1-run-meta", os.path.join(d1, "run.json"),
           "--work", work]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True)
    out = {"slug": slug, "exit": r.returncode, "seconds": round(time.time() - t0, 2)}
    for lv, f, d in (("P1", f1, d1), ("P2", f2, d2)):
        if not os.path.exists(f):
            out[lv] = {"error": (r.stderr or "")[-500:]}
            continue
        val = validate(f)
        with open(f, "rb") as src, gzip.open(os.path.join(d, "facts.jsonl.gz"), "wb") as dst:
            shutil.copyfileobj(src, dst)
        m = json.load(open(os.path.join(d, "run.json")))
        m["facts_validation"] = val
        m["facts_file"] = os.path.join(d, "facts.jsonl.gz")
        m["engine_note"] = "facts only; the shared engine is run centrally (decision D-014)"
        m["note"] = "repair-round re-run (D-023 in-sample check); IR 2"
        json.dump(m, open(os.path.join(d, "run.json"), "w"), indent=1)
        out[lv] = {"sites": m.get("candidate_facts"), "facts": m.get("fact_counts"), "invalid": val["invalid"],
                   "wall": m.get("wall_seconds"), "skipped": m.get("files", {}).get("skipped"),
                   "failed": m.get("files", {}).get("failed")}
    shutil.rmtree(work, ignore_errors=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("slugs", nargs="*")
    a = ap.parse_args()
    state = json.load(open(STATE))
    todo = [(s, v) for s, v in state.items() if (not a.slugs or s in a.slugs) and v.get("eligibility") == "OK"
            and os.path.isdir(os.path.join(CO, s))]
    res = []
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for r in ex.map(lambda sv: run_unit(*sv), todo):
            print(json.dumps(r), flush=True)
            res.append(r)
    summ = os.path.join(OUT, "summary.json")
    old = json.load(open(summ)) if os.path.exists(summ) and a.slugs else {}
    old.update({r["slug"]: r for r in res})
    json.dump(old, open(summ, "w"), indent=1)


if __name__ == "__main__":
    main()
