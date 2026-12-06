"""Command line.

  python3 -m engine --facts FILE --language LANG --level LEVEL --repo ID --commit SHA --out records.jsonl
                    [--summary run-summary.json]
  python3 -m engine --version
  [--frame FRAME.jsonl]   region frame from the file and function facts (IR 2 §16.5)

FILE and --out may end in .gz (batch mode: gzip in, gzip out). The run summary (JSON) gives the engine version, the
numbers of facts in and records out, the sites absorbed into other sites and rejected by exclusion rules (by rule id),
unreadable fact lines, and every internal error (the site still gets a record, with its fields unknown).
"""
import argparse
import gzip
import json
import sys
import time

from .core import Engine
from .facts import load
from .version import ENGINE_VERSION


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m engine", description=__doc__.split("\n\n")[0])
    ap.add_argument("--version", action="version", version=f"common-engine {ENGINE_VERSION}")
    ap.add_argument("--facts", required=True, help="site facts (JSON lines, analyzers/common/ir.md); .gz allowed")
    ap.add_argument("--language", required=True, choices=["cpp", "rust", "swift", "julia"])
    ap.add_argument("--level", required=True, choices=["P0", "P1", "P2", "P3", "F"])
    ap.add_argument("--repo", required=True)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--out", required=True, help="records (JSON lines); .gz writes gzip")
    ap.add_argument("--summary", help="run summary (JSON)")
    ap.add_argument("--analyzer-name", default=None, help="analyzer.name (default: the front end's name from the run fact)")
    ap.add_argument("--frame", help="region frame (JSON lines, region-frame.md §1) built from the file and function facts")
    a = ap.parse_args(argv)
    t0 = time.time()
    bad = []
    funcs = []
    run, files, sites = load(a.facts, a.level, bad=bad, functions=funcs)
    fe = (run or {}).get("front_end") or {}
    name = a.analyzer_name or fe.get("name") or "common-engine"
    version = f"{fe.get('version') or '0'}; engine {ENGINE_VERSION}"
    eng = Engine(a.language, a.level, a.repo, a.commit, name=name, version=version)
    recs = eng.run(files, sites, run_fact=run, functions=funcs)
    opener = gzip.open if a.out.endswith(".gz") else open
    with opener(a.out, "wt", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    summ = {"engine_version": ENGINE_VERSION, "front_end": fe, "language": a.language, "level": a.level, "repo": a.repo,
            "commit": a.commit, "facts": a.facts, "records": a.out, "file_facts": len(files), "unreadable_lines": len(bad),
            "unreadable": bad[:50], "table_additions_log": eng.table.additions_log, "seconds": round(time.time() - t0, 3)}
    summ.update(eng.summary)
    summ["function_facts"] = len(funcs)
    if a.frame:
        from .regions import write_frame
        summ["frame"] = write_frame(a.frame, eng, files, funcs, recs)
    if a.summary:
        with open(a.summary, "w") as f:
            json.dump(summ, f, indent=1)
    print(f"engine {ENGINE_VERSION}: {summ['sites_in']} candidate facts -> {summ['records_out']} records "
          f"({a.language}, level {a.level}); internal errors {summ['internal_errors']}, unreadable lines {len(bad)}",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
