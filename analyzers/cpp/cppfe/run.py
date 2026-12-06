"""The contract's command line (analyzers/README.md):

  analyze --level {P0|P1|P2|P3|F} --repo <checkout> --out <records.jsonl> --run-meta <run.json>

Runs the level's front end, then the shared engine, and writes records.jsonl and run.json.
"""
import argparse
import datetime as dt
import json
import os
import platform
import re
import resource
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CPP_DIR = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(CPP_DIR, "..", ".."))
COMMON = os.path.join(ROOT, "analyzers", "common")
sys.path.insert(0, CPP_DIR)

from cppfe import NAME, VERSION  # noqa: E402

OUTCOMES = ("ok", "partial", "dependency-failure", "toolchain-mismatch", "platform-unsupported", "build-script-failure",
            "timeout", "other")


def git_head(repo):
    """Commit of the checkout read from .git files (no git command is run)."""
    g = os.path.join(repo, ".git")
    try:
        if os.path.isfile(g):
            m = re.match(r"gitdir:\s*(.+)", open(g).read().strip())
            g = os.path.join(repo, m.group(1)) if m else g
        head = open(os.path.join(g, "HEAD")).read().strip()
        if re.fullmatch(r"[0-9a-f]{40}", head):
            return head
        m = re.match(r"ref:\s*(\S+)", head)
        if m:
            p = os.path.join(g, m.group(1))
            if os.path.exists(p):
                return open(p).read().strip()
            pr = os.path.join(g, "packed-refs")
            if os.path.exists(pr):
                for line in open(pr):
                    parts = line.split()
                    if len(parts) == 2 and parts[1] == m.group(1):
                        return parts[0]
    except (OSError, AttributeError):
        pass
    return None


def git_remote(repo):
    try:
        txt = open(os.path.join(repo, ".git", "config")).read()
        m = re.search(r'\[remote "origin"\][^\[]*?url\s*=\s*(\S+)', txt, re.S)
        if m:
            return m.group(1)
    except OSError:
        pass
    return None


def c_for_index(repo, files):
    """`for (;;)` keyword positions per file (cheap syntax pass) for the clang-tidy baseline."""
    from cppfe.tsparse import parse
    out = {}
    for rel in files:
        try:
            data = open(os.path.join(repo, rel), "rb").read()
        except OSError:
            continue
        if b"for" not in data:
            continue
        tree = parse(data)
        stack = [tree.root_node]
        locs = []
        while stack:
            n = stack.pop()
            if n.type == "for_statement":
                kw = n.children[0] if n.children else n
                locs.append((kw.start_point[0] + 1, kw.start_point[1] + 1))
            stack.extend(n.children)
        if locs:
            out[rel] = sorted(locs)
    return out


def versions():
    from cppfe.semantic import tool_version
    from cppfe.tsparse import ts_versions
    v = {"python": platform.python_version()}
    v.update(ts_versions())
    try:
        import importlib.metadata as md
        v["libclang (python)"] = md.version("libclang")
    except Exception:
        v["libclang (python)"] = "unknown"
    v["clang"] = tool_version(["clang", "--version"])
    v["clang-tidy"] = tool_version(["clang-tidy", "--version"]).strip()
    v["cmake"] = tool_version(["cmake", "--version"])
    return v


def run_engine(facts, level, repo_id, commit, out, log):
    cmd = [sys.executable, "-m", "engine", "--facts", facts, "--language", "cpp", "--level", level, "--repo", repo_id,
           "--commit", commit, "--out", out]
    r = subprocess.run(cmd, cwd=COMMON, capture_output=True, text=True)
    with open(log, "a") as f:
        f.write(r.stdout + r.stderr)
    return r.returncode, (r.stderr or "").strip().splitlines()[-1:] if r.stderr else []


def main(argv=None):
    ap = argparse.ArgumentParser(prog="analyze", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--level", required=True, choices=["P0", "P1", "P2", "P3", "F"])
    ap.add_argument("--repo", required=True, help="checkout directory (never written)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--run-meta", required=True)
    ap.add_argument("--repo-id", default=None, help="repository identifier for the records (default: origin URL or path)")
    ap.add_argument("--commit", default=None, help="pinned commit (default: read from .git)")
    ap.add_argument("--work", default=None, help="scratch directory for facts, logs and builds (default: a temporary one)")
    ap.add_argument("--keep-facts", default=None, help="also copy the site-facts file here")
    ap.add_argument("--jobs", type=int, default=2, help="parallel compile jobs for F (default 2)")
    ap.add_argument("--build-timeout", type=int, default=1200, help="seconds for one repository's build at F")
    ap.add_argument("--compile-db", default=None,
                    help="F: use this compile database (the project's own means) instead of running a build")
    ap.add_argument("--no-tidy", action="store_true", help="P3/F: skip the clang-tidy modernize-loop-convert baseline")
    ap.add_argument("--keep-build", action="store_true", help="F: keep the build tree (default: deleted)")
    ap.add_argument("--facts-only", action="store_true",
                    help="write the facts file (--keep-facts) and run.json only; the engine is run elsewhere (D-014)")
    ap.add_argument("--extract-budget", type=int, default=600, help="seconds for the compiler pass at P3/F (default 600)")
    ap.add_argument("--registry", choices=["conan", "vcpkg"], default=None,
                    help="F: the unit comes from this registry; its recipe is tried as the build first")
    ap.add_argument("--packages", default=None, help="F: registry package names (';'-separated, as in units.csv)")
    ap.add_argument("--also-level", default=None, choices=["P2"],
                    help="with --level P1: also write the P2 facts in the same pass (facts.P2.jsonl, run.P2.json in "
                         "--work); the time limit then covers both levels")
    ap.add_argument("--time-limit", type=int, default=None,
                    help="hard limit in seconds for the unit at this level (default: P1/P2 300 together, P3 900; "
                         "F: --build-timeout for the build plus --extract-budget)")
    a = ap.parse_args(argv)
    if a.time_limit is None and a.level in ("P1", "P2"):
        a.time_limit = 300
    if a.time_limit is None and a.level == "P3":
        a.time_limit = 900

    repo = os.path.abspath(a.repo)
    a.out = os.path.abspath(a.out)
    a.run_meta = os.path.abspath(a.run_meta)
    if a.work:
        a.work = os.path.abspath(a.work)
    if a.compile_db:
        a.compile_db = os.path.abspath(a.compile_db)
    if a.keep_facts:
        a.keep_facts = os.path.abspath(a.keep_facts)
    start = time.time()
    if a.time_limit:
        import faulthandler
        _fh = open(os.path.join(tempfile.gettempdir(), f"cppfe-stack-{os.getpid()}.txt"), "w")
        faulthandler.dump_traceback_later(max(30, a.time_limit - 20), exit=False, file=_fh)
    start_iso = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    ru0 = resource.getrusage(resource.RUSAGE_SELF)
    work = a.work or tempfile.mkdtemp(prefix=f"cppfe-{a.level.lower()}-")
    os.makedirs(work, exist_ok=True)
    facts_path = os.path.join(work, f"facts.{a.level}.jsonl")
    log = os.path.join(work, f"log.{a.level}.txt")
    open(log, "w").close()
    commit = a.commit or git_head(repo) or "0" * 40
    repo_id = a.repo_id or git_remote(repo) or repo
    meta = {"analyzer": {"name": f"{NAME}-{a.level.lower()}", "version": VERSION, "level": a.level},
            "repo": repo_id, "commit": commit, "level": a.level, "start_time": start_iso,
            "tool_versions": versions(), "network": {"used": False, "note": ""}, "executed_project_code": False}
    fstats = {}
    extra_levels = {}
    try:
        if a.level == "P0":
            cmd = [sys.executable, "-m", "p0", "--language", "cpp", "--repo", repo, "--out", facts_path]
            r = subprocess.run(cmd, cwd=COMMON, capture_output=True, text=True)
            with open(log, "a") as f:
                f.write(r.stdout + r.stderr)
            from cppfe.repo import list_files
            files = list_files(repo)
            fstats = {"files_seen": len(files), "files_analysed": len(files) if r.returncode == 0 else 0,
                      "files_failed": 0 if r.returncode == 0 else len(files), "front_end": "analyzers/common/p0 (shared)"}
            meta["network"]["note"] = "no network access"
        elif a.level in ("P1", "P2"):
            from cppfe.facts import extract, write
            lv = [a.level] + ([a.also_level] if a.also_level and a.also_level != a.level else [])
            byl, fstats = extract(repo, a.level, levels=lv, deadline=start + a.time_limit - 100)
            facts = byl[a.level]
            write(facts, facts_path)
            meta["network"]["note"] = "no network access; no project code run"
            meta["time_limit_seconds"] = a.time_limit
            meta["time_limit_scope"] = "+".join(lv)
            if len(lv) > 1:
                extra_levels = {L: byl[L] for L in lv[1:]}
        else:
            from cppfe.facts import extract, write
            from cppfe.repo import list_files
            from cppfe import semantic
            files = list_files(repo)
            cfi = None if a.no_tidy else c_for_index(repo, files)
            if a.level == "P3":
                a.extract_budget = min(a.extract_budget, max(60, a.time_limit - 120))
                sem, sstats = semantic.p3_semantics(repo, "P3", log, time_budget=a.extract_budget,
                                                    run_tidy=not a.no_tidy, c_for_index=cfi)
                meta["build"] = {"outcome": "ok" if sstats["tus_fatal"] == 0 and sstats["tus_with_errors"] == 0 else
                                 ("partial" if sstats["tus_with_errors"] < max(1, sstats["tus"]) else "other"),
                                 "first_error": sstats["first_error"], "mode": "no build: guessed flags",
                                 "guessed_standard": sstats["std"], "standard_basis": sstats["std_basis"],
                                 "translation_units": sstats["tus"], "tus_with_errors": sstats["tus_with_errors"],
                                 "tus_fatal": sstats["tus_fatal"], "headers_parsed_alone": sstats["headers_parsed_alone"],
                                 "timed_out": sstats["timed_out"], "clang_tidy_runs": sstats["tidy_runs"]}
                meta["network"]["note"] = "no network access; no project code run; no dependency fetched"
                facts, fstats = extract(repo, "P3", sem, deadline=start + a.time_limit - 100)
                meta["time_limit_seconds"] = a.time_limit
                meta["files_compiled"] = sorted(sem.compiled_files()) if hasattr(sem, "compiled_files") else None
            else:
                if a.compile_db:
                    sem, sstats, info = f_from_db(repo, a.compile_db, cfi, not a.no_tidy)
                else:
                    sem, sstats, info = semantic.f_semantics(repo, os.path.join(work, "fbuild"), log, timeout=a.build_timeout,
                                                             jobs=a.jobs, run_tidy=not a.no_tidy, c_for_index=cfi,
                                                             keep_build=True, registry=a.registry,
                                                             packages=a.packages, extract_budget=a.extract_budget)
                meta["executed_project_code"] = bool(info.get("executed_project_code"))
                meta["build"] = {"outcome": info.get("outcome", "other"), "first_error": info.get("first_error"),
                                 "system": info.get("system"), "commands": info.get("commands", []),
                                 "translation_units": sstats["tus"], "tus_with_errors": sstats["tus_with_errors"],
                                 "tus_fatal": sstats["tus_fatal"], "compile_entries": sstats.get("compile_entries"),
                                 "files_reached": sstats.get("files_covered"), "clang_tidy_runs": sstats["tidy_runs"],
                                 "build_seconds": info.get("seconds"), "build_tree_deleted": info.get("build_tree_deleted", False)}
                if info.get("registry_attempt"):
                    meta["build"]["registry_attempt"] = info["registry_attempt"]
                if info.get("recipe"):
                    meta["build"]["recipe"] = info["recipe"]
                meta["build"]["extraction_timed_out"] = sstats.get("timed_out", False)
                if info.get("failure_class_if_total"):
                    meta["build"]["failure_class"] = info["failure_class_if_total"]
                nd = info.get("network_declared") or []
                nu = info.get("network_used") or []
                meta["network"] = {"used": True if nu else ("possible" if nd else False),
                                   "fetched": nu, "declared_by_build": nd,
                                   "note": "the project's build was run in a copy of the checkout; network access by the build "
                                           "itself is not monitored, only declared fetching is reported"}
                if info.get("outcome") in ("ok", "partial") or a.compile_db:
                    facts, fstats = extract(repo, "F", sem, only=sem.covered, time_budget=a.extract_budget)
                    meta["files_compiled"] = sorted(sem.covered)
                if not a.compile_db and not a.keep_build:
                    # the copy is kept until extraction (lambda instantiations are read from it), then deleted
                    for dd in (info.get("build"), info.get("src"), os.path.join(work, "fbuild")):
                        if dd:
                            shutil.rmtree(dd, ignore_errors=True)
                    meta["build"]["build_tree_deleted"] = True
                if info.get("outcome") in ("ok", "partial") or a.compile_db:
                    pass
                else:
                    # no build, no full analysis: F records exist only where the project builds; every file still
                    # gets a file fact (`reason: not_in_build`) so that the comparison counts it as outside the reach
                    from cppfe.facts import extract
                    facts, fstats = extract(repo, "F", None, only=set())
            write(facts, facts_path)
        if a.facts_only:
            meta["engine"] = {"note": "not run here; facts stored for the central engine run (D-014)"}
        else:
            rc, eng_msg = run_engine(facts_path, a.level, repo_id, commit, a.out, log)
            meta["engine"] = {"returncode": rc, "message": eng_msg}
            if rc != 0 and not os.path.exists(a.out):
                open(a.out, "w").close()
    except Exception as e:     # failures are data
        import traceback
        meta["error"] = f"{type(e).__name__}: {e}"
        with open(log, "a") as f:
            f.write(traceback.format_exc())
        if not os.path.exists(a.out):
            open(a.out, "w").close()
    if a.keep_facts and os.path.exists(facts_path):
        shutil.copy(facts_path, a.keep_facts)
    end = time.time()
    ru1 = resource.getrusage(resource.RUSAGE_SELF)
    ruc = resource.getrusage(resource.RUSAGE_CHILDREN)
    nrec = 0
    if os.path.exists(a.out):
        with open(a.out) as f:
            nrec = sum(1 for line in f if line.strip())
    meta.update({
        "end_time": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "wall_seconds": round(end - start, 2),
        "cpu_seconds": round((ru1.ru_utime - ru0.ru_utime) + (ru1.ru_stime - ru0.ru_stime) + ruc.ru_utime + ruc.ru_stime, 2),
        "peak_memory_mb": round(max(ru1.ru_maxrss, ruc.ru_maxrss) / 1024.0, 1),
        "peak_memory_note": "max resident set size of this process and of its largest child (KB from getrusage / 1024)",
        "files_seen": fstats.get("files_seen", 0), "files_analysed": fstats.get("files_analysed", 0),
        "files_failed": fstats.get("files_failed", 0), "files_not_reached": fstats.get("files_skipped", 0),
        "files_examined": fstats.get("files_examined"), "files_not_analysed": fstats.get("files_not_analysed"),
        "function_facts": fstats.get("functions"),
        "outcome": ("timeout" if fstats.get("budget_exhausted") else ("error" if meta.get("error") else "ok")),
        "extraction_budget_exhausted": fstats.get("budget_exhausted", False),
        "candidate_facts": fstats.get("sites"), "front_end_site_errors": fstats.get("site_errors"),
        "front_end_errors_sample": (fstats.get("errors") or [])[:10], "records": nrec,
        "work_dir": work if a.work else "(temporary, deleted)",
    })
    if a.level in ("P3", "F") and meta.get("build", {}).get("outcome") not in OUTCOMES:
        meta.setdefault("build", {})["outcome"] = "other"
    if a.level in ("P1", "P2") and isinstance(meta.get("files_compiled"), type(None)):
        meta.pop("files_compiled", None)
    with open(a.run_meta, "w") as f:
        json.dump(meta, f, indent=2)
    for L, fl in extra_levels.items():
        # the second syntax level of a combined pass: same pass, same costs (reported for the pass as a whole)
        from cppfe.facts import write
        write(fl, os.path.join(work, f"facts.{L}.jsonl"))
        m2 = json.loads(json.dumps(meta))
        m2["analyzer"] = {"name": f"{NAME}-{L.lower()}", "version": VERSION, "level": L}
        m2["level"] = L
        m2["candidate_facts"] = sum(1 for x in fl if x.get("fact") == "site")
        m2["cost_note"] = f"P1 and {L} facts were produced in one pass; time, CPU and memory are those of the pass"
        with open(os.path.join(os.path.dirname(a.run_meta), f"run.{L}.json"), "w") as f:
            json.dump(m2, f, indent=2)
    if not a.work:
        shutil.rmtree(work, ignore_errors=True)
    return 0 if (a.facts_only or os.path.exists(a.out)) else 1


def f_from_db(repo, db_path, cfi, run_tidy):
    """F with a compile database supplied as the project's own means (e.g. the corpus's documented command)."""
    from cppfe.clangsem import Semantics
    from cppfe.repo import list_files
    from cppfe import semantic
    files = list_files(repo)
    sem = Semantics("F", [repo], files)
    stats = {"tus": 0, "tus_with_errors": 0, "tus_fatal": 0, "first_error": None, "tidy_runs": 0, "compile_entries": 0}
    db = semantic.load_compile_db(db_path)
    for e in db:
        f = e["file"]
        full = f if os.path.isabs(f) else os.path.join(e["directory"], f)
        stats["compile_entries"] += 1
        args = semantic.clang_args_from_command(e["arguments"], f)
        st = sem.add_tu(full, args, cwd=e["directory"])
        semantic._count(stats, st)
        if run_tidy and cfi:
            semantic._tidy(sem, full, sem.rel(full), args, None, cfi, stats)
    stats["files_covered"] = len(sem.covered)
    outcome = "ok" if stats["tus_with_errors"] == 0 else "partial"
    info = {"outcome": outcome, "first_error": stats["first_error"], "system": "compile database supplied",
            "commands": [], "executed_project_code": False}
    return sem, stats, info


if __name__ == "__main__":
    sys.exit(main())
