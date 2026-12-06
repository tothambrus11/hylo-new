"""Robustness check on real code: run the engine (batch mode) over every pilot facts file that exists and validate
every records file with validate.py.

  python3 tests/run_pilot_check.py [--roots DIR ...] [--work DIR]

Facts files are found as <root>/<lang>/<unit>/<level>/facts.jsonl.gz (the layout of research-work/pilot-runs) and
as any *facts*.jsonl(.gz) under analyzers/<lang>/pilot-runs/<...>/<level>/. Output (bulky) goes to --work; the
summary is written to tests/results/pilot-check.md and tests/results/pilot-check.json.
"""
import argparse
import collections
import glob
import gzip
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
COMMON = os.path.dirname(HERE)
RESEARCH = os.path.dirname(os.path.dirname(COMMON))
LEVELS = ("P0", "P1", "P2", "P3", "F")


def find(roots):
    out = []
    for root in roots:
        for p in glob.glob(os.path.join(root, "**", "*facts*.jsonl*"), recursive=True):
            parts = p.split(os.sep)
            lvl = next((x for x in reversed(parts[:-1]) if x in LEVELS), None)
            lang = next((x for x in parts if x in ("cpp", "rust", "swift", "julia")), None)
            if lvl and lang:
                out.append((lang, lvl, p))
    return sorted(set(out))


def one(a, lang, lvl, p):
    tag = re.sub(r"[^A-Za-z0-9_.-]+", "_", os.path.relpath(p, os.path.dirname(RESEARCH)))
    out = os.path.join(a.work, tag.replace("facts", "records"))
    if not out.endswith(".gz"):
        out += ".gz"
    summ = out.replace(".jsonl.gz", ".summary.json")
    rep = out[:-3] + ".validate.json"
    if a.resume and os.path.exists(rep) and os.path.exists(summ):
        v, s = json.load(open(rep)), json.load(open(summ))
        return {"file": os.path.relpath(p, os.path.dirname(RESEARCH)), "lang": lang, "level": lvl, "sites_in": s["sites_in"],
                "records": s["records_out"], "internal_errors": s["internal_errors"], "unreadable": s["unreadable_lines"],
                "rejected": s["rejected"], "absorbed": s["absorbed"], "validate_errors": v["errors"],
                "validate_warnings": v["warnings"], "by_code": v.get("by_code", {})}
    r = subprocess.run([sys.executable, "-m", "engine", "--facts", p, "--language", lang, "--level", lvl, "--repo", tag,
                        "--commit", "0" * 40, "--out", out, "--summary", summ], cwd=COMMON, capture_output=True, text=True)
    if r.returncode != 0:
        return {"file": p, "lang": lang, "level": lvl, "engine_exit": r.returncode, "stderr": r.stderr[-500:]}
    plain = out[:-3]
    with gzip.open(out, "rb") as fi, open(plain, "wb") as fo:
        shutil.copyfileobj(fi, fo)
    rep = plain + ".validate.json"
    subprocess.run([sys.executable, "-I", "validate.py", plain, "--report", rep], cwd=COMMON, capture_output=True, text=True)
    v = json.load(open(rep))
    os.remove(plain)
    s = json.load(open(summ))
    return {"file": os.path.relpath(p, os.path.dirname(RESEARCH)), "lang": lang, "level": lvl, "sites_in": s["sites_in"],
            "records": s["records_out"], "internal_errors": s["internal_errors"], "unreadable": s["unreadable_lines"],
            "rejected": s["rejected"], "absorbed": s["absorbed"], "validate_errors": v["errors"],
            "validate_warnings": v["warnings"], "by_code": v.get("by_code", {})}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--roots", nargs="*", default=[os.path.join(os.path.dirname(RESEARCH), "research-work", "pilot-runs")] +
                    sorted(glob.glob(os.path.join(RESEARCH, "analyzers", "*", "pilot-runs"))))
    ap.add_argument("--work", default=os.path.join(os.path.dirname(RESEARCH), "research-work", "engine", "pilot-check"))
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--resume", action="store_true", help="reuse results of files already checked by this engine version")
    a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True)
    rows, codes, tot = [], collections.Counter(), collections.Counter()
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=a.jobs) as ex:
        results = list(ex.map(lambda t: one(a, *t), find(a.roots)))
    for row in results:
        rows.append(row)
        if "engine_exit" in row:
            tot["engine_failures"] += 1
            continue
        for k, n in row["by_code"].items():
            codes[k] += n
        for k in ("sites_in", "records", "internal_errors", "unreadable", "validate_errors", "validate_warnings"):
            tot[k] += row[k]
        tot["files"] += 1
    res = {"engine": subprocess.run([sys.executable, "-m", "engine", "--version"], cwd=COMMON, capture_output=True,
                                    text=True).stdout.strip(), "totals": dict(tot), "codes": dict(codes), "files": rows}
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    json.dump(res, open(os.path.join(HERE, "results", "pilot-check.json"), "w"), indent=1)
    L = ["# Engine robustness check on the pilot facts", "", f"Engine: `{res['engine']}`. Generated by `tests/run_pilot_check.py`.", "",
         "| Totals | |", "|---|---|"] + [f"| {k} | {v} |" for k, v in sorted(tot.items())]
    L += ["", "validate.py findings by code (all files):", ""] + [f"- `{k}`: {n}" for k, n in sorted(codes.items())]
    L += ["", "| Facts file | lang | level | facts | records | internal errors | validate errors | warnings |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| `{r['file']}` | {r['lang']} | {r['level']} | {r.get('sites_in', '')} | {r.get('records', '')} | "
                 f"{r.get('internal_errors', r.get('engine_exit'))} | {r.get('validate_errors', '')} | {r.get('validate_warnings', '')} |")
    open(os.path.join(HERE, "results", "pilot-check.md"), "w").write("\n".join(L) + "\n")
    print(json.dumps(res["totals"]), json.dumps(res["codes"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
