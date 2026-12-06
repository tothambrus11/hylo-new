#!/usr/bin/env python3
"""Full-level comparison arm of the main study, Rust (main-study/full-arm-brief.md).

Takes the Rust rows of main-study/full-arm-order.csv in `order` and, for each unit, runs the pilot's generic
build procedure and the level-F front end (`analyze --level F --facts-dir`, build-env.md section 3) on a copy of
the checkout in a per-unit scratch directory, then deletes the copy and every build product.

  outputs   /home/user/research-work/main-runs/rust/<slug>/F/{facts.jsonl.gz,run.json,build.log}
  summary   main-study/runs/rust/full-arm-status.csv (rewritten after every unit)
  state     /home/user/research-work/main-runs/rust/_full-arm-state.json (resume: a unit with a recorded outcome
            is never run again)

Rules (brief section 2): no per-unit fix; 20 min for fetch + check (analyze --timeout 1200), Clippy at most
10 min (as in the pilot), front end at most 10 min (--frontend-time-limit 600); one build at a time, -j 1 while
another process's engine run (`pgrep -f "engine --facts"`) is active, else -j 2. F facts are kept only for build
outcome ok or partial: for every other outcome the driver's partial extraction is deleted, and a front-end crash
is an extraction failure whose (possibly truncated) facts are deleted. Free disk is checked before each unit
(pause below 6 GB) and the cargo caches are pruned to stay under the 4 GB limit.

Usage: run_full_arm.py --budget-hours H [--max-units N] [--only SLUG ...]
The budget is wall-clock time of this invocation; a unit cut by the budget is discarded (not recorded) and
the script stops, so a later invocation runs it again.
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
import tempfile
import time

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
COMMON = os.path.join(ROOT, "analyzers", "common")
ORDER_CSV = os.path.join(ROOT, "main-study", "full-arm-order.csv")
UNITS_DIR = "/home/user/research-work/main-units/rust"
OUT_DIR = "/home/user/research-work/main-runs/rust"
STATE = os.path.join(OUT_DIR, "_full-arm-state.json")
STATUS_CSV = os.path.join(ROOT, "main-study", "runs", "rust", "full-arm-status.csv")
WORK = "/home/user/research-work/analyzers-rust"
SCRATCH = os.path.join(WORK, "full-arm-scratch")
DRIVER_TARGET = os.path.join(WORK, "driver-target")
CARGO_HOME = os.environ.get("CARGO_HOME") or os.path.expanduser("~/.cargo")
CACHE_PRUNE_BYTES = 2 * 1024 ** 3          # caches pruned above 2 GB, leaving 2 GB of the 4 GB for a target dir
MIN_FREE_BYTES = 6 * 1024 ** 3
HARD_LIMIT = 1200 + 600 + 600 + 300        # build + Clippy + front end + copy/validation slack (s)
SCRIPT_VERSION = "1.0"

COLS = ["order", "unit_key", "slug", "commit", "build_outcome", "first_error", "build_s", "extraction_s",
        "wall_s", "peak_mb", "files_seen", "files_analysed", "files_failed", "files_not_in_build",
        "candidate_sites", "facts_invalid", "extraction_outcome", "extraction_error", "needs_platform",
        "declared_toolchain", "jobs", "manifests", "started"]

PLATFORM_RE = re.compile(r"(windows|macos|mac os|\bios\b|android|wasm32|target_os|only (supported|available) on|"
                         r"unsupported (platform|target|os)|not supported on this platform|cfg\(unix\)|"
                         r"linux only|requires? (a )?(gpu|cuda))", re.I)


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def log(msg):
    print("[%s] %s" % (now(), msg), flush=True)


def du(path):
    tot = 0
    for d, _, files in os.walk(path):
        for f in files:
            try:
                tot += os.lstat(os.path.join(d, f)).st_size
            except OSError:
                pass
    return tot


def cache_bytes():
    return du(os.path.join(CARGO_HOME, "registry")) + du(os.path.join(CARGO_HOME, "git")) + du(SCRATCH)


def prune_caches(force=False):
    """registry/src (unpacked sources, re-created from registry/cache) first, then the downloaded crates and git
    checkouts; the registry index is kept."""
    t0 = time.time()
    before = cache_bytes()
    if before <= CACHE_PRUNE_BYTES and not force:
        return before, before
    for sub in (("registry", "src"), ("git", "checkouts")):
        shutil.rmtree(os.path.join(CARGO_HOME, *sub), ignore_errors=True)
    if cache_bytes() > CACHE_PRUNE_BYTES or force:
        for sub in (("registry", "cache"), ("git", "db")):
            shutil.rmtree(os.path.join(CARGO_HOME, *sub), ignore_errors=True)
    after = cache_bytes()
    log("caches pruned: %.2f GB -> %.2f GB (%.0f s)" % (before / 1024 ** 3, after / 1024 ** 3, time.time() - t0))
    return before, after


def free_bytes():
    st = os.statvfs(OUT_DIR)
    return st.f_bavail * st.f_frsize


def other_engine_running():
    r = subprocess.run(["pgrep", "-f", "engine --facts"], capture_output=True, text=True)
    return bool(r.stdout.strip())


def validate_facts(gz):
    with tempfile.NamedTemporaryFile(suffix=".jsonl", delete=False) as tf:
        with gzip.open(gz, "rb") as fi:
            shutil.copyfileobj(fi, tf)
        p = tf.name
    try:
        r = subprocess.run([sys.executable, "-m", "engine.validate_ir", p], cwd=COMMON, capture_output=True, text=True)
    finally:
        os.remove(p)
    m = re.search(r"(\d+) facts, (\d+) invalid", r.stdout + r.stderr)
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def load_state():
    return json.load(open(STATE)) if os.path.exists(STATE) else {}


def save_state(state):
    tmp = STATE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=1)
    os.replace(tmp, STATE)


def write_status(rows, state):
    os.makedirs(os.path.dirname(STATUS_CSV), exist_ok=True)
    tmp = STATUS_CSV + ".tmp"
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for row in rows:
            st = state.get(row["slug"])
            if st:
                w.writerow({c: st.get(c, "") for c in COLS})
    os.replace(tmp, STATUS_CSV)


def steps(meta, name):
    return [x for x in meta.get("log", []) if x.get("step") == name]


def run_unit(row, jobs, budget_left):
    """Returns (record, cut_by_budget)."""
    slug = row["slug"]
    src = os.path.join(UNITS_DIR, slug)
    od = os.path.join(OUT_DIR, slug, "F")
    shutil.rmtree(od, ignore_errors=True)
    os.makedirs(od)
    work = os.path.join(SCRATCH, slug)
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    os.symlink(DRIVER_TARGET, os.path.join(work, "driver-target"))   # the frozen driver; never rebuilt per unit
    run_json = os.path.join(od, "run.json")
    cmd = [os.path.join(HERE, "analyze"), "--level", "F", "--repo", src, "--facts-dir", od, "--run-meta", run_json,
           "--repo-id", row["unit_key"], "--commit", row["commit"], "--work", work, "--jobs", str(jobs),
           "--timeout", "1200", "--frontend-time-limit", "600"]
    limit = min(HARD_LIMIT, budget_left)
    t0 = time.time()
    started = now()
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    killed = False
    try:
        out, err = p.communicate(timeout=limit)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        out, err = p.communicate()
        killed = True
    wall = round(time.time() - t0, 2)
    shutil.rmtree(work, ignore_errors=True)          # copy, target dir and any leftovers of a killed run
    if killed and limit < HARD_LIMIT:
        shutil.rmtree(os.path.join(OUT_DIR, slug, "F"), ignore_errors=True)
        return None, True

    meta = json.load(open(run_json)) if os.path.exists(run_json) else {}
    build = meta.get("build") or {}
    outcome = build.get("outcome")
    first = build.get("first_error")
    if killed:
        outcome, first = "timeout", "unit exceeded the overall hard limit of %d s (build + Clippy + front end)" % HARD_LIMIT
        meta.setdefault("build", {}).update(outcome=outcome, first_error=first)
    if not outcome:
        outcome = "other"
        first = first or "analyze exited (rc %s) without a build outcome: %s" % (p.returncode, (err or "")[-300:])
        meta.setdefault("build", {}).update(outcome=outcome, first_error=first)

    facts = os.path.join(od, "facts.jsonl.gz")
    partial = os.path.join(od, "partial-facts.jsonl.gz")
    errs = steps(meta, "error")
    fe = steps(meta, "frontend")
    notes = []
    if outcome not in ("ok", "partial"):
        # no level-F facts for a failed build, and no lower-level fallback stored beside them
        for pth in (facts, partial):
            if os.path.exists(pth):
                os.remove(pth)
                notes.append("deleted %s (build outcome %s: no F facts)" % (os.path.basename(pth), outcome))
        meta["facts_file"] = None
        meta["partial_facts_file"] = None
        extraction, xerr = "not_run", ""
    elif killed or errs:
        msg = errs[0]["error"] if errs else first
        extraction, xerr = "failed", msg
        for pth in (facts, partial):
            if os.path.exists(pth):
                os.remove(pth)
                notes.append("deleted %s (extraction failed)" % os.path.basename(pth))
        meta["facts_file"] = None
    elif not os.path.exists(facts):
        extraction, xerr = "failed", "no facts written (rc %s): %s" % (p.returncode, (err or "")[-300:])
    else:
        skipped = (meta.get("frontend_stats") or {}).get("skipped") or {}
        extraction = "time_limit" if skipped.get("time_limit") else "ok"
        xerr = "%d files not reached in 600 s" % skipped["time_limit"] if skipped.get("time_limit") else ""
    n_invalid = None
    if os.path.exists(facts):
        n, n_invalid = validate_facts(facts)
        meta["ir_validation"] = {"facts.jsonl.gz": {"facts": n, "invalid": n_invalid}}

    fetch_s = sum(x.get("seconds") or 0 for x in steps(meta, "cargo-fetch"))
    check_s = sum(x.get("seconds") or 0 for x in steps(meta, "cargo-check"))
    clippy_s = sum(x.get("seconds") or 0 for x in steps(meta, "cargo-clippy"))
    fe_s = (meta.get("frontend_stats") or {}).get("seconds") or 0
    stats = meta.get("frontend_stats") or {}
    plat = ""
    if outcome == "platform-unsupported":
        plat = "yes"
    elif outcome not in ("ok",) and first and PLATFORM_RE.search(first):
        plat = "likely (first error names a platform)"
    elif outcome != "ok":
        plat = "no evidence"
    else:
        plat = "no"
    meta["full_arm"] = {"script": "analyzers/rust/run_full_arm.py", "version": SCRIPT_VERSION, "started": started,
                        "jobs": jobs, "outer_wall_seconds": wall, "killed_by_hard_limit": killed,
                        "analyze_rc": p.returncode, "analyze_stderr_tail": (err or "")[-2000:],
                        "build_seconds": round(fetch_s + check_s, 2),
                        "extraction_seconds": round(clippy_s + fe_s, 2),
                        "extraction_outcome": extraction, "extraction_error": xerr, "notes": notes}
    with open(run_json, "w") as f:
        json.dump(meta, f, indent=1)
    if not os.path.exists(os.path.join(od, "build.log")):
        with open(os.path.join(od, "build.log"), "w") as f:
            f.write("=== analyze wrote no build log\n%s\n" % (err or "")[-5000:])
    man = build.get("manifests") or []
    rec = {"order": row["order"], "unit_key": row["unit_key"], "slug": slug, "commit": row["commit"],
           "build_outcome": outcome, "first_error": (first or "").replace("\n", " ")[:300],
           "build_s": round(fetch_s + check_s, 1), "extraction_s": round(clippy_s + fe_s, 1), "wall_s": round(wall, 1),
           "peak_mb": meta.get("peak_memory_mb"), "files_seen": meta.get("files_seen"),
           "files_analysed": meta.get("files_analysed"), "files_failed": meta.get("files_failed"),
           "files_not_in_build": stats.get("files_not_in_build", 0) if os.path.exists(facts) else "",
           "candidate_sites": meta.get("candidate_facts") if os.path.exists(facts) else "",
           "facts_invalid": n_invalid if n_invalid is not None else "",
           "extraction_outcome": extraction, "extraction_error": (xerr or "").replace("\n", " ")[:300],
           "needs_platform": plat,
           "declared_toolchain": ("%s: %s" % (meta["declared_toolchain"].get("file"), meta["declared_toolchain"].get("channel"))
                                  if meta.get("declared_toolchain") else ""),
           "jobs": jobs, "manifests": len(man) if isinstance(man, list) else "", "started": started}
    return rec, False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget-hours", type=float, required=True)
    ap.add_argument("--max-units", type=int, default=0)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    t_end = time.time() + a.budget_hours * 3600
    os.environ["RUSTUP_TOOLCHAIN"] = "stable"
    rows = [r for r in csv.DictReader(open(ORDER_CSV)) if r["language"] == "rust"]
    rows.sort(key=lambda r: int(r["order"]))
    os.makedirs(SCRATCH, exist_ok=True)
    state = load_state()
    done_now = 0
    for row in rows:
        if a.only and row["slug"] not in a.only:
            continue
        if row["slug"] in state:
            continue
        if a.max_units and done_now >= a.max_units:
            break
        if time.time() >= t_end:
            log("budget used up; stopping before order %s" % row["order"])
            break
        prune_caches()
        while free_bytes() < MIN_FREE_BYTES:
            prune_caches(force=True)
            if free_bytes() >= MIN_FREE_BYTES:
                break
            log("free disk %.1f GB < 6 GB: pausing" % (free_bytes() / 1024 ** 3))
            if time.time() + 300 >= t_end:
                log("budget used up while paused; stopping")
                write_status(rows, state)
                return
            time.sleep(300)
        log("free disk %.1f GB, caches %.2f GB" % (free_bytes() / 1024 ** 3, cache_bytes() / 1024 ** 3))
        jobs = 1 if other_engine_running() else 2
        log("order %s %s (-j %d)" % (row["order"], row["slug"], jobs))
        rec, cut = run_unit(row, jobs, t_end - time.time())
        if cut:
            log("budget used up during order %s; unit discarded, stopping" % row["order"])
            break
        state[row["slug"]] = rec
        save_state(state)
        write_status(rows, state)
        done_now += 1
        log("  -> %s build %.0fs extract %.0fs sites %s %s" % (rec["build_outcome"], rec["build_s"], rec["extraction_s"],
                                                             rec["candidate_sites"], rec["first_error"][:120]))
    write_status(rows, state)
    prune_caches()
    log("finished: %d units recorded in total" % len(state))


if __name__ == "__main__":
    main()
