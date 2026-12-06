"""Command line: write the site facts of a repository at one level.

    python3 -I -m frontend --level P2 --repo DIR --facts OUT.jsonl [--oracle DIR] [--stats STATS.json]

P1/P2 read only the syntax trees of the files (no network, no project code). P3/F also read
the compiler facts written by rsfacts-driver into --oracle (the wrapper `analyze` runs it).
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from frontend import NAME, VERSION  # noqa: E402
from frontend.files import rust_files, submodule_paths  # noqa: E402
from frontend.oracle import Oracle  # noqa: E402
from frontend.walker import FileWalker  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--level", required=True, choices=["P1", "P2", "P3", "F"])
    ap.add_argument("--repo", required=True)
    ap.add_argument("--facts", required=True)
    ap.add_argument("--oracle", help="directory of rsfacts-driver output (P3/F)")
    ap.add_argument("--stats", help="write counts (files seen/analysed/failed) here")
    ap.add_argument("--only", nargs="*", help="restrict to these relative paths (tests)")
    ap.add_argument("--debug", action="store_true", help="raise on the first failing file")
    ap.add_argument("--clippy", help="clippy.json written by the wrapper (needless_range_loop hits)")
    ap.add_argument("--files-from", help="analyse exactly these relative paths (one per line): the files of the "
                    "original checkout when --repo is the build copy (build scripts may add files to the copy)")
    a = ap.parse_args(argv)
    repo = os.path.realpath(a.repo)
    oracle = Oracle(repo, a.oracle, a.level) if a.oracle and a.level in ("P3", "F") else None
    clippy = None
    if a.clippy and oracle is not None:
        with open(a.clippy) as f:
            c = json.load(f)
        if c.get("ran"):
            clippy = {"hits": {tuple(h) for h in c.get("hits", [])}, "files": oracle.clean_files(),
                      "tool": c.get("tool")}
    files = a.only or rust_files(repo)
    if a.files_from:
        with open(a.files_from) as f:
            want = [l.strip() for l in f if l.strip()]
        files = [p for p in want if os.path.exists(os.path.join(repo, p))]
    subs = submodule_paths(repo)
    stats = {"files_seen": len(files), "files_analysed": 0, "files_failed": 0, "failed": [], "sites": 0}
    t0 = time.time()
    with open(a.facts, "w", encoding="utf-8") as out:
        out.write(json.dumps({"fact": "run", "ir_version": "1", "front_end": {"name": NAME, "version": VERSION},
                              "language": "rust", "level": a.level, "lvl": "P0"}) + "\n")
        for p in files:
            try:
                fw = FileWalker(repo, p, a.level, oracle=oracle, stats=stats, clippy=clippy,
                                is_submodule=any(p == s or p.startswith(s + "/") for s in subs))
                fw.run()
                facts = fw.finish()
            except RecursionError as e:
                stats["files_failed"] += 1
                stats["failed"].append({"path": p, "error": "RecursionError"})
                continue
            except Exception as e:  # a failing file is data (analyzers/README.md)
                if a.debug:
                    raise
                stats["files_failed"] += 1
                stats["failed"].append({"path": p, "error": "%s: %s" % (type(e).__name__, str(e)[:200])})
                continue
            stats["files_analysed"] += 1
            for f in facts:
                if f.get("fact") == "site":
                    stats["sites"] += 1
                out.write(json.dumps(f, ensure_ascii=False) + "\n")
    stats["seconds"] = round(time.time() - t0, 3)
    if oracle is not None:
        stats["oracle_crates"] = len(oracle.crates)
        stats["oracle_files"] = len(oracle.files())
    if a.stats:
        with open(a.stats, "w") as f:
            json.dump(stats, f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
