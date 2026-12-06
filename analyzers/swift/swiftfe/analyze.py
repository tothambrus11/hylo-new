"""The contract's command line (analyzers/README.md) for Swift:

    analyze --level {P0|P1|P2|P3|F} --repo <checkout> --out <records.jsonl> --run-meta <run.json>
            [--repo-id ID] [--commit SHA] [--work DIR] [--facts-out FILE] [--allow-network]
            [--facts-only] [--from-facts FILE --front-stats FILE] [--synth-package]

P0 delegates to the shared lexical front end (analyzers/common/p0); P1-P3 and F run the Swift front
ends (swiftfe); every level then runs the shared engine.  `--facts-only` stops after the front end
(used on the macOS CI runners); `--from-facts` runs only the engine on downloaded facts and merges
the front end's statistics into run.json.
"""
import argparse
import datetime as dt
import json
import os
import platform as pyplatform
import resource
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SWIFT_DIR = os.path.dirname(HERE)
RESEARCH = os.path.abspath(os.path.join(SWIFT_DIR, "..", ".."))
COMMON = os.path.join(RESEARCH, "analyzers", "common")
ANALYZER_NAME = "swift-analyzer"
ANALYZER_VERSION = "0.2.0"
OUTCOMES = {"ok", "partial", "dependency-failure", "toolchain-mismatch", "platform-unsupported",
            "build-script-failure", "timeout", "other"}


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def children_usage():
    ru = resource.getrusage(resource.RUSAGE_CHILDREN)
    me = resource.getrusage(resource.RUSAGE_SELF)
    scale = 1 if pyplatform.system() == "Darwin" else 1024   # ru_maxrss: bytes on macOS, KiB on Linux
    peak = max(ru.ru_maxrss, me.ru_maxrss) * scale
    return ru.ru_utime + ru.ru_stime + me.ru_utime + me.ru_stime, peak


def git_commit(repo):
    try:
        r = subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"], capture_output=True, text=True, timeout=30)
        sha = r.stdout.strip()
        return sha if len(sha) == 40 else None
    except Exception:
        return None


def versions():
    v = {"python": pyplatform.python_version(), "os": f"{pyplatform.system()} {pyplatform.release()}"}
    try:
        from importlib.metadata import version
        v["tree-sitter"] = version("tree-sitter")
        v["tree-sitter-swift"] = version("tree-sitter-swift")
    except Exception:
        pass
    return v


def run(cmd, env=None, cwd=None):
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=cwd)
    return r.returncode, r.stdout, r.stderr


def main(argv=None):
    ap = argparse.ArgumentParser(prog="analyze")
    ap.add_argument("--level", required=True, choices=["P0", "P1", "P2", "P3", "F"])
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--run-meta", required=True)
    ap.add_argument("--repo-id")
    ap.add_argument("--commit")
    ap.add_argument("--work")
    ap.add_argument("--facts-out")
    ap.add_argument("--allow-network", action="store_true")
    ap.add_argument("--facts-only", action="store_true")
    ap.add_argument("--from-facts")
    ap.add_argument("--front-stats")
    ap.add_argument("--synth-package", action="store_true")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--timeout", type=int, default=1200, help="F: build limit in seconds (D-023: 20 minutes)")
    ap.add_argument("--syntax-time-limit", type=int, default=300, help="P1/P2: whole-unit limit (D-023: 5 minutes)")
    ap.add_argument("--unit-time-limit", type=int, default=900, help="P3: whole-unit limit (D-023: 15 minutes)")
    a = ap.parse_args(argv)

    repo = os.path.abspath(a.repo)
    out = os.path.abspath(a.out)
    meta = {"analyzer": {"name": ANALYZER_NAME, "version": ANALYZER_VERSION}, "level": a.level,
            "language": "swift", "repo": a.repo_id or repo, "commit": a.commit or git_commit(repo),
            "start": now(), "tool_versions": versions(), "host": pyplatform.platform()}
    t0 = time.time()
    facts = os.path.abspath(a.facts_out or (out + ".facts.jsonl"))
    stats_path = facts + ".stats.json"
    work = os.path.abspath(a.work or os.path.join(os.path.dirname(out), "work-" + a.level))
    env = dict(os.environ)
    env["PYTHONPATH"] = SWIFT_DIR + os.pathsep + COMMON + os.pathsep + env.get("PYTHONPATH", "")
    front = {}
    rc_front = 0
    err_front = ""
    if a.from_facts:
        facts = os.path.abspath(a.from_facts)
        if a.front_stats and os.path.exists(a.front_stats):
            with open(a.front_stats) as fh:
                front = json.load(fh)
    elif a.level == "P0":
        rc_front, _, err_front = run([sys.executable, "-m", "p0", "--language", "swift", "--repo", repo,
                                      "--out", facts], env=env, cwd=COMMON)
        n = 0
        for root, dirs, files in os.walk(repo):
            dirs[:] = [d for d in dirs if d != ".git"]
            n += sum(1 for f in files if f.endswith(".swift"))
        front = {"files_seen": n, "files_analysed": n if rc_front == 0 else 0, "files_failed": 0 if rc_front == 0 else n,
                 "front_end": "analyzers/common/p0"}
    else:
        cmd = [sys.executable, "-m", "swiftfe", "facts", "--level", a.level, "--repo", repo, "--out", facts,
               "--stats", stats_path, "--work", work, "--jobs", str(a.jobs), "--timeout", str(a.timeout),
               "--syntax-time-limit", str(a.syntax_time_limit), "--unit-time-limit", str(a.unit_time_limit)]
        if a.allow_network:
            cmd.append("--allow-network")
        if a.synth_package:
            cmd.append("--synth-package")
        rc_front, _, err_front = run(cmd, env=env)
        if os.path.exists(stats_path):
            with open(stats_path) as fh:
                front = json.load(fh)
    meta["front_end_seconds"] = round(time.time() - t0, 3)
    records = 0
    engine_err = None
    if not a.facts_only:
        if not os.path.exists(facts):
            engine_err = "no facts file (front end failed): " + err_front.strip()[-400:]
            open(out, "w").close()
        else:
            t1 = time.time()
            rc, so, se = run([sys.executable, "-m", "engine", "--facts", facts, "--language", "swift", "--level",
                              a.level, "--repo", meta["repo"], "--commit", meta["commit"] or "0" * 40, "--out", out,
                              "--analyzer-name", ANALYZER_NAME + "-" + a.level], env=env, cwd=COMMON)
            meta["engine_seconds"] = round(time.time() - t1, 3)
            if rc != 0:
                engine_err = se.strip()[-600:]
            meta["engine_messages"] = [l for l in se.strip().splitlines() if l][-20:]
            if os.path.exists(out):
                with open(out) as fh:
                    records = sum(1 for l in fh if l.strip())
    cpu, peak = children_usage()
    meta["end"] = now()
    meta["wall_seconds"] = round(time.time() - t0, 3) + (front.get("ci_wall_seconds") or 0 if a.from_facts else 0)
    meta["cpu_seconds"] = round(cpu, 3)
    meta["peak_memory_mb"] = round(peak / 1e6, 1)
    ci = front.get("ci") if a.from_facts else None
    if ci:
        # the front end (and the build) ran on a CI runner: costs are the sum (CPU) and maximum (memory)
        meta["cpu_seconds"] = round(cpu + (ci.get("cpu_seconds") or 0), 3)
        meta["peak_memory_mb"] = max(meta["peak_memory_mb"], ci.get("peak_memory_mb") or 0)
        meta["wall_seconds"] = round((time.time() - t0) + (ci.get("wall_seconds") or 0), 3)
        meta["costs_note"] = ("front end and build on the CI runner (front_end_run); engine locally; "
                              "wall/cpu = runner + local engine; runner wall including setup in front_end_run")
    if a.from_facts and front.get("ci"):
        meta["front_end_run"] = front.get("ci")
    meta["files_seen"] = front.get("files_seen")
    meta["files_analysed"] = front.get("files_analysed")
    meta["files_failed"] = front.get("files_failed")
    meta["functions_failed"] = front.get("functions_failed")
    meta["parse_errors"] = front.get("parse_errors")
    for k in ("parse_error_regions", "files_size_cap", "files_generated", "files_time_limit", "timed_out",
              "time_limit_seconds", "syntax_wall_seconds", "failures"):
        if k in front:
            meta[k] = front[k]
    meta["records"] = records
    meta["facts"] = os.path.relpath(facts, os.path.dirname(os.path.abspath(a.run_meta)))
    if a.level in ("P3", "F"):
        bo = front.get("build_outcome") or ("other" if rc_front != 0 else None)
        if bo not in OUTCOMES:
            bo = "other"
        meta["build_outcome"] = bo
        meta["first_error"] = front.get("first_error") or front.get("compiler_first_error") or \
            (err_front.strip().splitlines()[-1][:400] if rc_front != 0 and err_front.strip() else None)
        meta["network_used"] = bool(front.get("network_used"))
        meta["project_code_run"] = bool(front.get("project_code_run"))
        for k in ("build_system", "build_seconds", "dump_seconds", "compiler_seconds", "files_typechecked",
                  "compiler_errors", "dump_errors", "imports_blanked", "modules", "build_modules", "enrichment",
                  "toolchain", "platform_scan", "host_platform", "xcodebuild", "built_tests", "synthesized_manifest",
                  "dump_first_error", "typed_share", "reach", "unit_timed_out", "unit_time_limit_seconds",
                  "modules_skipped_time", "build_outcome_raw"):
            if k in front:
                meta[k] = front[k]
    else:
        meta["network_used"] = False
        meta["project_code_run"] = False
    if rc_front != 0:
        meta["front_end_error"] = err_front.strip()[-800:]
    if engine_err:
        meta["engine_error"] = engine_err
    with open(a.run_meta, "w") as fh:
        json.dump(meta, fh, indent=1)
    # exit status zero when a records file was produced (zero sites is a result, analyzers/README.md)
    produced = (a.facts_only and os.path.exists(facts)) or (os.path.exists(out) and not engine_err)
    return 0 if produced else 1


if __name__ == "__main__":
    sys.exit(main())
