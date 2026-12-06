"""Command line of the Swift front ends.

    python3 -m swiftfe facts --level {P1,P2,P3,F} --repo DIR --out facts.jsonl [--stats stats.json]
                             [--work DIR] [--build-log LOG] [--files-from LIST]

P1 and P2 write the same syntax facts (P2 objects carry lvl P2; the engine drops them at P1).
P3 and F add compiler facts (see compiler.py and driver.py).
"""
import argparse
import json
import os
import signal
import sys
import time

from . import syntax
from . import filefacts as FF

SIZE_CAP = 1_000_000          # bytes (decision D-023: files above 1 MB are skipped and recorded)
SYNTAX_LIMIT = 300            # seconds for P1 and P2 together, for the whole unit (D-023)


class UnitTimeout(BaseException):
    """Raised by the alarm when the unit's time limit is reached (BaseException: not swallowed by the
    front end's per-function `except Exception`)."""


def _generated(rel, lex, sib):
    """R-CTX-GEN as the shared engine decides it (engine/context.py), so that skipping and the records agree."""
    try:
        from engine.context import generated
    except Exception:
        return False
    return bool(generated(rel, {"head_comments": lex["head_comments"], "sibling_templates": sib}, set(), None))


def skipped_file_fact(rel, size, reason, lex=None):
    d = {"fact": "file", "path": rel, "language": "swift", "lvl": "P0", "analysed": False,
         "not_analysed_reason": reason, "size_bytes": size}
    if lex is not None:
        d["head_comments"] = lex["head_comments"]
        d["code_lines"] = lex["code_lines"]
        d["line_count"] = lex["line_count"]
    return d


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


def syntax_facts(repo, files=None, level="P2", time_limit=SYNTAX_LIMIT, size_cap=SIZE_CAP):
    """Syntax facts of every .swift file.  Files above the size cap and generated files are not analysed
    (recorded with `analysed: false`); when the unit's time limit is reached, the remaining files are
    recorded with `not_analysed_reason: time_limit`; a file whose analysis raises is recorded as failed
    (`parse_failure`)."""
    fe = syntax.SyntaxFE()
    files = files if files is not None else list_swift_files(repo)
    facts = []
    skipped = []
    stats = {"files_seen": len(files), "files_analysed": 0, "files_failed": 0, "functions_failed": 0,
             "parse_errors": 0, "parse_error_regions": 0, "files_size_cap": 0, "files_generated": 0,
             "files_time_limit": 0, "timed_out": False, "time_limit_seconds": time_limit, "failures": []}
    ffs = {}
    t0 = time.time()
    use_alarm = time_limit and hasattr(signal, "SIGALRM")

    def on_alarm(signum, frame):
        raise UnitTimeout()

    old = signal.signal(signal.SIGALRM, on_alarm) if use_alarm else None
    if use_alarm:
        signal.setitimer(signal.ITIMER_REAL, max(0.01, time_limit))
    try:
        for i, rel in enumerate(files):
            if stats["timed_out"]:
                skipped.append(skipped_file_fact(rel, _size(repo, rel), "time_limit"))
                stats["files_time_limit"] += 1
                continue
            try:
                size = _size(repo, rel)
                if size > size_cap:
                    skipped.append(skipped_file_fact(rel, size, "size_cap"))
                    stats["files_size_cap"] += 1
                    continue
                with open(os.path.join(repo, rel), "rb") as f:
                    src = f.read()
                lex = FF.scan_lexical(src)
                sib = [rel + ".gyb"] if os.path.exists(os.path.join(repo, rel + ".gyb")) else []
                if _generated(rel, lex, sib):
                    skipped.append(skipped_file_fact(rel, size, "generated_excluded", lex))
                    stats["files_generated"] += 1
                    continue
                ff, fl = fe.analyze_file(rel, src, i, repo)
                ffs[rel] = ff
                if ff.tree.root_node.has_error:
                    stats["parse_errors"] += 1
                stats["parse_error_regions"] += ff.parse_error_regions
                stats["functions_failed"] += ff.failed_functions
                facts.extend(fl)
                stats["files_analysed"] += 1
            except UnitTimeout:
                stats["timed_out"] = True
                ffs.pop(rel, None)
                skipped.append(skipped_file_fact(rel, _size(repo, rel), "time_limit"))
                stats["files_time_limit"] += 1
            except Exception as ex:   # a failing file is data (analyzers/README.md)
                if os.environ.get("SWIFTFE_DEBUG"):
                    raise
                stats["files_failed"] += 1
                stats["failures"].append({"path": rel, "error": f"{type(ex).__name__}: {ex}"[:300]})
                skipped.append(skipped_file_fact(rel, _size(repo, rel), "parse_failure"))
    except UnitTimeout:
        stats["timed_out"] = True
    finally:
        if use_alarm:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, old)
    stats["syntax_wall_seconds"] = round(time.time() - t0, 3)
    facts.extend(skipped)
    syntax_facts.skipped = skipped
    return facts, stats, ffs


def _size(repo, rel):
    try:
        return os.path.getsize(os.path.join(repo, rel))
    except OSError:
        return 0


def repo_has_c_files(repo):
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if not d.startswith(".git") and d not in (".build",)]
        if any(f.endswith(".c") for f in files):
            return True
    return False


def run_fact(level, repo=None):
    d = {"fact": "run", "ir_version": "2", "front_end": {"name": syntax.FRONT_END_NAME,
                                                         "version": syntax.FRONT_END_VERSION},
         "language": "swift", "level": level}
    if repo is not None:
        d["repo_has_c_files"] = repo_has_c_files(repo)
    return d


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
    f.add_argument("--timeout", type=int, default=1200, help="F: build time limit (seconds)")
    f.add_argument("--syntax-time-limit", type=int, default=SYNTAX_LIMIT,
                   help="P1/P2 (and the syntax part of P3/F): limit for the whole unit (seconds)")
    f.add_argument("--unit-time-limit", type=int, default=900, help="P3: limit for the whole unit (seconds)")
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
    facts, stats, ffs = syntax_facts(repo, level=a.level, time_limit=a.syntax_time_limit)
    skipped = list(getattr(syntax_facts, "skipped", []))
    stats["syntax_seconds"] = round(time.time() - t0, 3)
    if a.level in ("P3", "F"):
        from . import driver
        a.unit_start = t0
        extra = driver.compiler_facts(a.level, repo, ffs, facts, a)
        stats.update(extra)
        facts = []
        typed = set(extra.get("typed_files") or [])
        for rel in sorted(ffs):
            ff = ffs[rel]
            fd = ff.file_fact()
            # whether the semantic level actually type-checked this file (FE-f-dump-coverage)
            fd["x_typechecked"] = {"value": rel in typed, "lvl": a.level}
            facts.append(fd)
            facts.extend(getattr(ff, "functions", []))
            if a.level == "F" and rel not in typed:
                # codebook 6.2: at F, files outside the build are not analysed (a coverage figure, not a status)
                fd["analysed"] = False
                fd["not_analysed_reason"] = "not_in_build"
                continue
            facts.extend(s.fact() for s in ff.sites)
        facts.extend(skipped)
        stats.pop("typed_files", None)
    with open(a.out, "w") as out:
        out.write(json.dumps(run_fact(a.level, repo)) + "\n")
        for x in facts:
            out.write(json.dumps(x, sort_keys=False) + "\n")
    if a.stats:
        with open(a.stats, "w") as s:
            json.dump(stats, s, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
