#!/usr/bin/env python3
"""Full-level arm of the main study for Julia (main-study/full-arm-brief.md, deviation DV-1).

    analyzers/julia/run_full_arm.py (--budget-hours H | --until 2026-12-06T20:30:00Z) [--max-units N] [--status-only]

Takes the Julia rows of main-study/full-arm-order.csv in `order` and, for each unit, runs the frozen level-F front end
(`analyze --level F`, the pilot's generic procedure of build-env.md: copy, instantiate, precompile, load, test, typed
collection, join) on the checkout in /home/user/research-work/main-units/julia/<slug>/ (the analyzer works on a copy;
the checkout is never written). Nothing in the front end is changed; this driver only

- sets the depot (/home/user/research-work/main-julia/full-depot, one depot for the arm) and the CPU share: the whole
  process tree is confined with `taskset` to 1 core while another job (`engine --facts`) occupies the machine, else to
  2 cores, and JULIA_NUM_PRECOMPILE_TASKS is set to the same number;
- enforces the limits: the analyzer's own 20-minute cycle limit (instantiate + load + test + typed collection) and an
  outer limit of 300 s (syntax pass) + 1200 s + 600 s (extraction) + 60 s, after which the process group is killed;
- writes, under /home/user/research-work/main-runs/julia/<slug>/F/: run.json (the analyzer's run.json plus an `arm`
  block), build.log, and facts.jsonl.gz only when the build outcome is ok or partial and the typed join ran;
- deletes the scratch copy and build products after each unit, prunes the depot (everything but the registry) when it
  exceeds 3 GB, pauses while less than 6 GB of disk is free;
- rewrites main-study/runs/julia/full-arm-status.csv after every unit.

Resumable: a unit whose F/run.json carries an `arm.outcome` is not run again. Stops cleanly when the wall-clock budget
is used up: no unit is started after it, and a unit still running at that moment is stopped and left unattempted (its
partial outputs are removed).
"""
import argparse
import csv
import datetime
import gzip
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
ORDER = os.path.join(ROOT, "main-study", "full-arm-order.csv")
STATUS = os.path.join(ROOT, "main-study", "runs", "julia", "full-arm-status.csv")
CO = "/home/user/research-work/main-units/julia"
OUT = "/home/user/research-work/main-runs/julia"
WORK = "/home/user/research-work/main-julia/full-work"
DEPOT = "/home/user/research-work/main-julia/full-depot"
JULIA = "/home/user/research-work/toolchains/julia/bin/julia"
VENV_PYTHON = os.environ.get("JULIA_ANALYZER_PYTHON", "/home/user/research-work/analyzers-julia/venv/bin/python")
LOG = os.path.join(WORK, "arm.log")

BUILD_LIMIT = 1200            # analyzer's cycle limit (instantiate + load + test + typed collection)
SYNTAX_LIMIT = 300            # analyzer's syntax pass limit
EXTRACT_LIMIT = 600           # join (extraction)
OUTER_LIMIT = SYNTAX_LIMIT + BUILD_LIMIT + EXTRACT_LIMIT + 60
DEPOT_PRUNE_BYTES = 3 * 1024 ** 3
DEPOT_CAP_BYTES = 4 * 1024 ** 3
MIN_FREE_BYTES = 6 * 1024 ** 3

PLATFORM_PATTERNS = [
    r"unsupported platform", r"not supported on (this|your) platform", r"no .*artifact.* for (the )?platform",
    r"unable to automatically (download|install) artifact", r"platform .* is not supported",
    r"only (supported|available) on (windows|macos|apple|darwin)", r"cuda driver not found", r"no cuda-capable device",
    r"libcuda", r"could not load library .*(nvidia|cuda)", r"requires (windows|macos)",
    r"matlab (engine|executable|not found)", r"xpress(dir)?.* (not found|cannot)",
]

FIELDS = ["order", "unit_key", "slug", "commit", "build_outcome", "extraction", "first_error", "build_seconds",
          "resolve_seconds", "precompile_seconds", "load_test_seconds", "extraction_seconds", "syntax_seconds",
          "wall_seconds", "peak_memory_mb", "files_seen", "files_analysed", "files_failed", "candidate_sites",
          "f_facts_written", "tests_ran", "tests_passed", "platform_missing", "cores", "depot_gb_after", "started"]


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def log(msg):
    line = f"{now()} {msg}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def dir_bytes(p):
    tot = 0
    for dp, dn, fn in os.walk(p):
        for f in fn:
            try:
                st = os.lstat(os.path.join(dp, f))
                tot += st.st_size
            except OSError:
                pass
    return tot


def free_bytes():
    st = os.statvfs("/home/user")
    return st.f_bavail * st.f_frsize


def engine_busy():
    r = subprocess.run(["pgrep", "-f", "engine --facts"], capture_output=True, text=True)
    return bool(r.stdout.strip())


def prune_depot(reason):
    before = dir_bytes(DEPOT)
    for d in os.listdir(DEPOT):
        if d == "registries":
            continue
        p = os.path.join(DEPOT, d)
        if os.path.isdir(p) and not os.path.islink(p):
            shutil.rmtree(p, ignore_errors=True)
        else:
            try:
                os.remove(p)
            except OSError:
                pass
    log(f"depot pruned ({reason}): {before / 1e9:.2f} GB -> {dir_bytes(DEPOT) / 1e9:.2f} GB")


def units():
    with open(ORDER) as f:
        rows = [r for r in csv.DictReader(f) if r["language"] == "julia"]
    rows.sort(key=lambda r: int(r["order"]))
    return rows


def fdir(slug):
    return os.path.join(OUT, slug, "F")


def recorded(slug):
    p = os.path.join(fdir(slug), "run.json")
    if not os.path.exists(p):
        return None
    try:
        m = json.load(open(p))
    except (OSError, ValueError):
        return None
    return m if (m.get("arm") or {}).get("outcome") else None


def write_status(rows):
    out = []
    for r in rows:
        m = recorded(r["slug"])
        if not m:
            continue
        a = m["arm"]
        out.append({k: a.get(k) for k in FIELDS} | {"order": r["order"], "unit_key": r["unit_key"], "slug": r["slug"],
                                                   "commit": r["commit"], "build_outcome": a["outcome"]})
    os.makedirs(os.path.dirname(STATUS), exist_ok=True)
    tmp = STATUS + ".tmp"
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for o in out:
            w.writerow({k: ("" if o.get(k) is None else " | ".join(str(o.get(k)).split("\n"))) for k in FIELDS})
    os.replace(tmp, STATUS)


def typed_status(work):
    p = os.path.join(work, "typed.jsonl")
    st = None
    if os.path.exists(p):
        with open(p, errors="replace") as f:
            for line in f:
                if '"kind":"status"' in line:
                    try:
                        st = json.loads(line)
                    except ValueError:
                        pass
    return st


def platform_missing(text):
    low = (text or "").lower()
    hits = [p for p in PLATFORM_PATTERNS if re.search(p, low)]
    return hits


def run_unit(r, deadline):
    """Returns True if the unit got a recorded outcome, False if it was stopped by the budget."""
    slug = r["slug"]
    work = os.path.join(WORK, slug)
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    dst = fdir(slug)
    cores = 1 if engine_busy() else 2
    cpus = "3" if cores == 1 else "2,3"
    env = dict(os.environ, JULIA_DEPOT_PATH=DEPOT, JULIA_NUM_PRECOMPILE_TASKS=str(cores),
               TMPDIR=os.path.join(work, "tmp"))
    os.makedirs(env["TMPDIR"])
    facts_tmp = os.path.join(work, "facts.F.jsonl")
    meta_tmp = os.path.join(work, "run.F.json")
    cmd = ["taskset", "-c", cpus, VENV_PYTHON, os.path.join(HERE, "analyze"), "--level", "F",
           "--repo", os.path.join(CO, slug), "--repo-id", r["unit_key"], "--commit", r["commit"],
           "--out", os.path.join(work, "records.jsonl"), "--run-meta", meta_tmp, "--no-engine",
           "--facts-out", facts_tmp, "--work", os.path.join(work, "a"), "--depot", DEPOT, "--julia", JULIA,
           "--timeout", str(BUILD_LIMIT)]
    started = now()
    t0 = time.time()
    log(f"start #{r['order']} {slug} cores={cores}")
    p = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True,
                         cwd=work)
    limit = OUTER_LIMIT
    killed = None
    out_text = ""
    try:
        out_text, _ = p.communicate(timeout=max(1, min(limit, deadline - time.time())))
    except subprocess.TimeoutExpired:
        killed = "outer_limit" if time.time() - t0 >= limit - 1 else "budget"
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            out_text, _ = p.communicate(timeout=60)
        except subprocess.TimeoutExpired:
            out_text = ""
    # stray processes of the session (test suites that start Julia workers) are killed in every case
    try:
        os.killpg(p.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass
    out_text = out_text.decode("utf-8", "replace") if isinstance(out_text, bytes) else (out_text or "")
    wall = round(time.time() - t0, 1)
    if killed == "budget":
        log(f"budget used up during #{r['order']} {slug}: stopped, left unattempted")
        shutil.rmtree(work, ignore_errors=True)
        return False

    awork = os.path.join(work, "a")
    alog = os.path.join(awork, "log.txt")
    log_text = open(alog, errors="replace").read() if os.path.exists(alog) else ""
    meta = {}
    if os.path.exists(meta_tmp):
        try:
            meta = json.load(open(meta_tmp))
        except ValueError:
            meta = {}
    build = meta.get("build") or {}
    st = typed_status(awork)
    arm = {"order": int(r["order"]), "unit_key": r["unit_key"], "slug": slug, "commit": r["commit"],
           "stratum": r["stratum"], "takeall": r["takeall"], "started": started, "cores": cores,
           "driver": "analyzers/julia/run_full_arm.py", "depot": DEPOT}
    if killed == "outer_limit":
        # the analyzer did not return within syntax + build + extraction limits
        if st is not None:
            outcome = "partial" if st.get("tests") == "failed" else ("ok" if st.get("load") == "ok" else "other")
            arm.update(outcome=outcome, extraction="timeout",
                       first_error=f"extraction (join) did not finish within {EXTRACT_LIMIT} s")
        else:
            arm.update(outcome="timeout", extraction="not-run",
                       first_error="build did not finish within the limit (process group killed by the outer limit)")
        meta.setdefault("analyzer", {"name": "julia-f", "version": "0.2.0", "level": "F"})
        meta.setdefault("repo", r["unit_key"])
        meta.setdefault("commit", r["commit"])
        meta["wall_seconds"] = wall
        meta["killed_by_outer_limit"] = OUTER_LIMIT
    elif not meta:
        arm.update(outcome="other", extraction="failed",
                   first_error=("analyzer wrote no run.json: " + out_text.strip()[-400:]) or "analyzer wrote no run.json")
    else:
        outcome = build.get("outcome") or "other"
        arm["outcome"] = outcome
        arm["first_error"] = build.get("first_error")
        if outcome in ("ok", "partial"):
            if meta.get("error"):
                arm["extraction"] = "failed"
                arm["extraction_error"] = meta["error"][:500]
            elif not build.get("typer_status"):
                arm["extraction"] = "failed"
                arm["extraction_error"] = "no typed facts were produced (typer status missing); P2 facts not written as F"
            else:
                arm["extraction"] = "ok"
        else:
            arm["extraction"] = "not-run"
    # timings
    inst = build.get("instantiate_seconds") or 0.0
    lt = build.get("load_test_seconds") or 0.0
    syn = meta.get("syntax_seconds")
    arm["build_seconds"] = round(inst + lt, 1) if (inst or lt) else None
    arm["resolve_seconds"] = build.get("resolve_seconds")
    arm["precompile_seconds"] = build.get("precompile_seconds")
    arm["load_test_seconds"] = build.get("load_test_seconds")
    arm["syntax_seconds"] = syn
    if arm.get("extraction") in ("ok", "failed") and meta.get("wall_seconds") is not None:
        arm["extraction_seconds"] = round(max(0.0, meta["wall_seconds"] - (syn or 0) - inst - lt), 1)
    elif arm.get("extraction") == "timeout":
        arm["extraction_seconds"] = round(max(0.0, wall - (syn or 0) - inst - lt), 1)
    arm["wall_seconds"] = wall
    arm["peak_memory_mb"] = meta.get("peak_memory_mb")
    files = meta.get("files") or {}
    arm["files_seen"], arm["files_analysed"], arm["files_failed"] = files.get("seen"), files.get("analysed"), files.get("failed")
    arm["tests_ran"], arm["tests_passed"] = build.get("tests_ran"), build.get("tests_passed")
    hits = platform_missing(log_text + "\n" + (arm.get("first_error") or ""))
    arm["platform_missing"] = "yes" if hits and arm["outcome"] not in ("ok", "partial") else "no"
    if hits:
        arm["platform_patterns"] = hits
    # outputs
    os.makedirs(dst, exist_ok=True)
    for f in ("facts.jsonl.gz", "run.json", "build.log"):
        if os.path.exists(os.path.join(dst, f)):
            os.remove(os.path.join(dst, f))
    write_facts = arm["outcome"] in ("ok", "partial") and arm.get("extraction") == "ok" and os.path.exists(facts_tmp)
    n_sites = None
    if write_facts:
        n_sites = 0
        with open(facts_tmp, "rb") as src, gzip.open(os.path.join(dst, "facts.jsonl.gz"), "wb") as gz:
            for line in src:
                if b'"fact": "site"' in line:
                    n_sites += 1
                gz.write(line)
        meta["facts_file"] = os.path.join(dst, "facts.jsonl.gz")
    arm["f_facts_written"] = bool(write_facts)
    arm["candidate_sites"] = n_sites
    with open(os.path.join(dst, "build.log"), "w") as f:
        f.write(log_text)
        if out_text.strip():
            f.write("\n# analyzer stdout/stderr\n" + out_text[-20000:])
    meta["engine_note"] = "facts only; the shared engine is run centrally (decision D-014)"
    meta["build_outcome"] = arm["outcome"]
    meta["first_error"] = arm.get("first_error")
    # cleanup of scratch copy, environment and build products of this unit
    shutil.rmtree(work, ignore_errors=True)
    db = dir_bytes(DEPOT)
    arm["depot_gb_after"] = round(db / 1e9, 2)
    meta["arm"] = arm
    tmpj = os.path.join(dst, "run.json.tmp")
    with open(tmpj, "w") as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
    os.replace(tmpj, os.path.join(dst, "run.json"))
    log(f"done #{r['order']} {slug}: {arm['outcome']} extraction={arm.get('extraction')} wall={wall}s "
        f"sites={n_sites} depot={arm['depot_gb_after']}GB err={(arm.get('first_error') or '')[:120]!r}")
    if db > DEPOT_PRUNE_BYTES:
        prune_depot(f"over 3 GB after #{r['order']}" + (" (cap of 4 GB exceeded during the unit)" if db > DEPOT_CAP_BYTES else ""))
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--budget-hours", type=float, default=None, help="wall-clock budget of this invocation")
    ap.add_argument("--until", default=None, help="absolute end of the budget (ISO 8601, UTC)")
    ap.add_argument("--max-units", type=int, default=None, help="attempt at most N new units (testing)")
    ap.add_argument("--status-only", action="store_true")
    a = ap.parse_args()
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(DEPOT, exist_ok=True)
    rows = units()
    if a.status_only:
        write_status(rows)
        return 0
    deadline = float("inf")
    if a.budget_hours is not None:
        deadline = time.time() + a.budget_hours * 3600
    if a.until:
        u = datetime.datetime.fromisoformat(a.until.replace("Z", "+00:00")).timestamp()
        deadline = min(deadline, u)
    if deadline == float("inf"):
        sys.exit("give --budget-hours or --until")
    log(f"arm start: {len(rows)} units, deadline {datetime.datetime.fromtimestamp(deadline, datetime.timezone.utc).isoformat(timespec='seconds')}")
    n_new = 0
    for r in rows:
        if recorded(r["slug"]):
            continue
        if a.max_units is not None and n_new >= a.max_units:
            break
        while free_bytes() < MIN_FREE_BYTES and time.time() < deadline:
            log(f"paused: {free_bytes() / 1e9:.1f} GB free (< 6 GB)")
            time.sleep(60)
        if time.time() >= deadline:
            log("budget used up: stopping before the next unit")
            break
        if dir_bytes(DEPOT) > DEPOT_PRUNE_BYTES:
            prune_depot("over 3 GB before the unit")
        if not run_unit(r, deadline):
            break
        n_new += 1
        write_status(rows)
    write_status(rows)
    log(f"arm stop: {n_new} units attempted in this invocation")
    return 0


if __name__ == "__main__":
    sys.exit(main())
