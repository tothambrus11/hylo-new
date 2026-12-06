"""Command line of the Swift front ends.

    python3 -m swiftfe facts --level {P1,P2,P3,F} --repo DIR --out facts.jsonl [--stats stats.json]
                             [--work DIR] [--build-log LOG] [--files-from LIST]

P1 and P2 write the same syntax facts (P2 objects carry lvl P2; the engine drops them at P1).
P3 and F add compiler facts (see compiler.py and driver.py).
"""
import argparse
import json
import os
import sys
import time

from . import syntax


def list_swift_files(repo):
    out = []
    for root, dirs, files in os.walk(repo):
        dirs[:] = sorted(d for d in dirs if d not in (".git", ".build", ".swiftpm", "DerivedData") and not d.startswith(".git"))
        for f in sorted(files):
            if f.endswith(".swift"):
                full = os.path.join(root, f)
                if os.path.islink(full) and not os.path.exists(full):
                    continue
                out.append(os.path.relpath(full, repo).replace(os.sep, "/"))
    return out


def syntax_facts(repo, files=None, level="P2"):
    fe = syntax.SyntaxFE()
    files = files if files is not None else list_swift_files(repo)
    facts = []
    stats = {"files_seen": len(files), "files_analysed": 0, "files_failed": 0, "functions_failed": 0,
             "parse_errors": 0, "failures": []}
    ffs = {}
    for i, rel in enumerate(files):
        try:
            with open(os.path.join(repo, rel), "rb") as f:
                src = f.read()
            ff, fl = fe.analyze_file(rel, src, i, repo)
            ffs[rel] = ff
            if ff.tree.root_node.has_error:
                stats["parse_errors"] += 1
            stats["functions_failed"] += ff.failed_functions
            facts.extend(fl)
            stats["files_analysed"] += 1
        except Exception as ex:   # a failing file is data (analyzers/README.md)
            if os.environ.get("SWIFTFE_DEBUG"):
                raise
            stats["files_failed"] += 1
            stats["failures"].append({"path": rel, "error": f"{type(ex).__name__}: {ex}"[:300]})
    return facts, stats, ffs


def run_fact(level):
    return {"fact": "run", "ir_version": "1", "front_end": {"name": syntax.FRONT_END_NAME,
                                                            "version": syntax.FRONT_END_VERSION},
            "language": "swift", "level": level}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="swiftfe")
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("facts")
    f.add_argument("--level", required=True, choices=["P1", "P2", "P3", "F"])
    f.add_argument("--repo", required=True)
    f.add_argument("--out", required=True)
    f.add_argument("--stats")
    f.add_argument("--work", help="scratch directory for P3/F (never inside the checkout)")
    f.add_argument("--build-log", help="F: an existing verbose build log to reuse")
    f.add_argument("--allow-network", action="store_true", help="F/P3: allow dependency resolution")
    f.add_argument("--platform", default=None, help="F: linux | macos (default: host)")
    f.add_argument("--timeout", type=int, default=1200)
    f.add_argument("--jobs", type=int, default=2)
    f.add_argument("--keep-work", action="store_true")
    f.add_argument("--synth-package", action="store_true",
                   help="F: build loose Swift files without a manifest as one SwiftPM target (conformance corpus)")
    p = sub.add_parser("platform", help="D-009 platform decision for a checkout")
    p.add_argument("--repo", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "platform":
        from . import platform
        print(json.dumps(platform.scan(a.repo), indent=1))
        return 0
    repo = os.path.abspath(a.repo)
    t0 = time.time()
    facts, stats, ffs = syntax_facts(repo, level=a.level)
    stats["syntax_seconds"] = round(time.time() - t0, 3)
    if a.level in ("P3", "F"):
        from . import driver
        extra = driver.compiler_facts(a.level, repo, ffs, facts, a)
        stats.update(extra)
        facts = []
        for rel in sorted(ffs):
            ff = ffs[rel]
            facts.append(ff.file_fact())
            facts.extend(s.fact() for s in ff.sites)
    with open(a.out, "w") as out:
        out.write(json.dumps(run_fact(a.level)) + "\n")
        for x in facts:
            out.write(json.dumps(x, sort_keys=False) + "\n")
    if a.stats:
        with open(a.stats, "w") as s:
            json.dump(stats, s, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
