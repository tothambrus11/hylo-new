"""Command line: write the site facts of a repository at one level.

    python3 -I -m frontend --level P2 --repo DIR --facts OUT.jsonl [--oracle DIR] [--stats STATS.json]

P1/P2 read only the syntax trees of the files (no network, no project code). P3/F also read
the compiler facts written by rsfacts-driver into --oracle (the wrapper `analyze` runs it).
"""
import argparse
import re
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from frontend import NAME, VERSION  # noqa: E402
from frontend.files import cpp_only_token, examined_files, rust_files, submodule_paths  # noqa: E402
from frontend.oracle import Oracle  # noqa: E402
from frontend.walker import FileWalker  # noqa: E402


class _Timeout(Exception):
    pass


class _alarm:
    """Interrupt the current file when the run's deadline passes (a pathological file cannot hang a unit)."""
    def __init__(self, deadline):
        self.deadline = deadline

    def __enter__(self):
        if self.deadline is not None:
            import signal
            left = max(1, int(self.deadline - time.time()) + 1)

            def h(signum, frame):
                raise _Timeout("time limit")
            signal.signal(signal.SIGALRM, h)
            signal.alarm(left)

    def __exit__(self, *exc):
        if self.deadline is not None:
            import signal
            signal.alarm(0)
        return False


def _size(p):
    try:
        return os.path.getsize(p)
    except OSError:
        return 0


def _head_comments(p):
    """Comments that start within the first 20 lines (lexical; for the generated-file test before parsing)."""
    try:
        with open(p, "rb") as f:
            head = b"".join(f.readline() for _ in range(20)).decode("utf-8", "replace")
    except OSError:
        return []
    out = re.findall(r"//[^\n]*|/\*.*?(?:\*/|$)", head, flags=re.S)
    return out


def _engine_context():
    """The codebook's generated-file rule as implemented by the shared engine (R-CTX-GEN); the front end only
    applies it to skip files flagged generated (D-023), it does not decide context fields."""
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "common"))
    try:
        sys.path.insert(0, root)
        from engine import context as C
        from engine.common import Res
    except Exception:
        return None

    def gen(path, ff):
        return C.generated(path, ff, set(), Res("P0"))
    return gen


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
    ap.add_argument("--size-cap", type=int, default=1 << 20, help="files larger than this many bytes are skipped "
                    "and recorded (D-023 file-size cap: 1 MB)")
    ap.add_argument("--time-limit", type=float, default=0, help="seconds for this run; files not reached are "
                    "recorded with not_analysed_reason time_limit (0 = none)")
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
    # every file of the R-LANG table is examined and gets a file fact (IR 2 §16.4); only .rs files are analysed
    others = [] if a.only else [(p, l) for p, l in examined_files(repo) if l != "rust"]
    repo_has_c = any(l == "c" for _, l in others)
    subs = submodule_paths(repo)
    stats = {"files_seen": len(files), "files_analysed": 0, "files_failed": 0, "failed": [], "sites": 0,
             "functions": 0, "skipped": {}, "files_other_language": len(others)}
    covered = oracle.files() if oracle is not None else None
    stats["files_in_compiler_reach"] = len([p for p in files if p in covered]) if covered is not None else None
    t0 = time.time()
    deadline = t0 + a.time_limit if a.time_limit else None
    ctxrules = _engine_context()
    with open(a.facts, "w", encoding="utf-8") as out:
        out.write(json.dumps({"fact": "run", "ir_version": "2", "front_end": {"name": NAME, "version": VERSION},
                              "language": "rust", "level": a.level, "lvl": "P0", "repo_has_c_files": repo_has_c}) + "\n")
        for p, lang in others:
            ff = {"fact": "file", "path": p, "language": lang if lang != "h" else "cpp", "lvl": "P0",
                  "analysed": False, "not_analysed_reason": "outside_population",
                  "size_bytes": _size(os.path.join(repo, p))}
            if lang == "h":
                tok = cpp_only_token(os.path.join(repo, p))
                if tok is not None:
                    ff["cpp_only_token"] = tok
            out.write(json.dumps(ff, ensure_ascii=False) + "\n")
        for p in files:
            full = os.path.join(repo, p)
            sub = any(p == s or p.startswith(s + "/") for s in subs)
            size = _size(full)
            heads = _head_comments(full)
            skip = None
            if size > a.size_cap:
                skip = "size_cap"
            elif ctxrules is not None and ctxrules(p, {"head_comments": heads, "is_submodule": sub}):
                skip = "generated_excluded"
            elif deadline is not None and time.time() > deadline:
                skip = "time_limit"
            if skip:
                stats["skipped"][skip] = stats["skipped"].get(skip, 0) + 1
                out.write(json.dumps({"fact": "file", "path": p, "language": "rust", "lvl": "P0",
                                      "head_comments": heads, "is_submodule": sub, "analysed": False,
                                      "not_analysed_reason": skip, "size_bytes": size}, ensure_ascii=False) + "\n")
                continue
            try:
                with _alarm(deadline):
                    fw = FileWalker(repo, p, a.level, oracle=oracle, stats=stats, clippy=clippy, is_submodule=sub)
                    fw.run()
                    facts = fw.finish()
            except (Exception, RecursionError, _Timeout) as e:  # a failing file is data (analyzers/README.md)
                if a.debug and not isinstance(e, _Timeout):
                    raise
                reason = "time_limit" if isinstance(e, _Timeout) else "parse_failure"
                stats["files_failed"] += 1
                stats["failed"].append({"path": p, "error": "%s: %s" % (type(e).__name__, str(e)[:200])})
                out.write(json.dumps({"fact": "file", "path": p, "language": "rust", "lvl": "P0",
                                      "head_comments": heads, "is_submodule": sub, "analysed": False,
                                      "not_analysed_reason": reason, "size_bytes": size}, ensure_ascii=False) + "\n")
                continue
            if covered is not None and p not in covered:
                # semantic levels: the compiler did not reach this file. At F it is outside the build and not
                # analysed (codebook 6.2: a coverage figure); at P3 the syntax facts stay, marked uncovered.
                if a.level == "F":
                    ff = next(f for f in facts if f.get("fact") == "file")
                    ff.update(analysed=False, not_analysed_reason="not_in_build")
                    for k in ("code_lines",):
                        pass
                    facts = [ff] + [f for f in facts if f.get("fact") == "function"]
                    stats["files_not_in_build"] = stats.get("files_not_in_build", 0) + 1
                else:
                    ff = next(f for f in facts if f.get("fact") == "file")
                    ff["x_compiler_reached"] = {"value": False, "lvl": a.level}
            elif covered is not None:
                ff = next(f for f in facts if f.get("fact") == "file")
                ff["x_compiler_reached"] = {"value": True, "lvl": a.level}
            stats["files_analysed"] += 1
            for f in facts:
                if f.get("fact") == "site":
                    stats["sites"] += 1
                elif f.get("fact") == "function":
                    stats["functions"] += 1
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
