"""Command line: python3 -m engine --facts FILE --language LANG --level LEVEL --repo ID --commit SHA --out records.jsonl"""
import argparse
import json
import sys

from .core import Engine
from .facts import load


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m engine", description=__doc__)
    ap.add_argument("--facts", required=True, help="site facts (JSON lines, analyzers/common/ir.md)")
    ap.add_argument("--language", required=True, choices=["cpp", "rust", "swift", "julia"])
    ap.add_argument("--level", required=True, choices=["P0", "P1", "P2", "P3", "F"])
    ap.add_argument("--repo", required=True)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--analyzer-name", default=None, help="analyzer.name in the records (default: the front end's name from the run fact)")
    a = ap.parse_args(argv)
    run, files, sites = load(a.facts, a.level)
    name = a.analyzer_name or ((run or {}).get("front_end") or {}).get("name") or "common-engine"
    version = ((run or {}).get("front_end") or {}).get("version") or "0"
    eng = Engine(a.language, a.level, a.repo, a.commit, name=name, version=version)
    recs = eng.run(files, sites)
    with open(a.out, "w") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"engine: {len(sites)} candidate facts -> {len(recs)} records ({a.language}, level {a.level})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
