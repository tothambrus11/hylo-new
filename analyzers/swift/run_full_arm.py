"""Full-level arm of the main study for Swift (main-study/full-arm-brief.md, deviation DV-1).

    python3 analyzers/swift/run_full_arm.py run --budget-hours H [--batch 15] [--no-ci] [--only-local]
    python3 analyzers/swift/run_full_arm.py status        # rewrite full-arm-status.csv from the outputs
    python3 analyzers/swift/run_full_arm.py collect RUN   # collect a finished CI run (normally automatic)

Units: the `swift` rows of main-study/full-arm-order.csv, taken in `order`.  The build platform is the
one the walk recorded with the frozen D-009 rule (`platform` in main-study/runs/swift/units-status.csv).

- Linux units are run here, one at a time, in arm order: a scratch copy of the checkout, then the
  frozen F front end (`analyze --level F --facts-only --allow-network`, build limit 20 minutes inside
  the front end; the wrapper kills the whole unit after 20 + 10 minutes + 2 minutes of slack, which is
  then recorded as `timeout`).  Two compile jobs, one while another process (`engine --facts`) holds
  most of the machine.
- Apple-platform units go, in arm order and in batches, to the GitHub macOS runners through the
  workflow on the CI branch (ci/swift/swift-analyzer-ci.yml, ci/swift/run_unit.sh: the same front end,
  20-minute build limit, 30-minute job limit, as in the pilot).  The two streams run side by side.
  If the CI route stops working the remaining Apple-platform units are recorded as needing a platform
  this machine does not have.

Outputs per unit: /home/user/research-work/main-runs/swift/<slug>/F/{facts.jsonl.gz, run.json, build.log}.
facts.jsonl.gz is written only when the build outcome is ok or partial and the extraction succeeded.
A unit whose F/run.json carries `arm.recorded: true` is not run again (resumable).  The summary table
main-study/runs/swift/full-arm-status.csv is rewritten after every unit.  No new unit is started once
the wall-clock budget is used up; a unit still running then is stopped and left unattempted.
"""
import argparse
import csv
import datetime as dt
import gzip
import io
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.abspath(os.path.join(HERE, "..", ".."))
WORK_ROOT = "/home/user/research-work"
UNITS_DIR = f"{WORK_ROOT}/main-units/swift"
RUNS_DIR = f"{WORK_ROOT}/main-runs/swift"
HELPER = f"{WORK_ROOT}/main-swift/fullarm"
SCRATCH = f"{HELPER}/scratch"
STATE = f"{HELPER}/state.json"
LOG = f"{HELPER}/run.log"
CI_WT = f"{HELPER}/ci-wt"
CI_BRANCH = "claude/collection-usage-research-swift-ci"
CI_REPO = "tothambrus11/hylo-new"
ORDER_CSV = os.path.join(RESEARCH, "main-study", "full-arm-order.csv")
WALK_CSV = os.path.join(RESEARCH, "main-study", "runs", "swift", "units-status.csv")
STATUS_CSV = os.path.join(RESEARCH, "main-study", "runs", "swift", "full-arm-status.csv")
TOOLCHAIN = f"{WORK_ROOT}/toolchains/swift/usr/bin"
VENV = f"{WORK_ROOT}/analyzers-swift/venv"
SWIFTPM_CACHES = [os.path.expanduser("~/.cache/org.swift.swiftpm"), os.path.expanduser("~/.swiftpm/cache")]
BUILD_LIMIT = 1200
EXTRACT_LIMIT = 600
SLACK = 120
MIN_FREE = 6 * 1024 ** 3
CACHE_CAP = 4 * 1024 ** 3
CI_JOB_LIMIT_MIN = 30
NEEDS_PLATFORM = "needs a platform this machine does not have"
COMMIT_TRAILER = ("Co-Authored-By: Claude Mythos 5.2 <noreply@anthropic.com>\n"
                  "Claude-Session: https://claude.ai/code/session_011CH6tHooj4xokYYRaYGyWY")

LOCK = threading.Lock()
STOP = threading.Event()


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def log(msg):
    line = f"{now()} {msg}"
    print(line, flush=True)
    with LOCK:
        with open(LOG, "a") as fh:
            fh.write(line + "\n")


def load_units():
    walk = {r["slug"]: r for r in csv.DictReader(open(WALK_CSV))}
    rows = [r for r in csv.DictReader(open(ORDER_CSV)) if r["language"] == "swift"]
    rows.sort(key=lambda r: int(r["order"]))
    for r in rows:
        r["platform"] = walk.get(r["slug"], {}).get("platform", "")
    return rows


def load_state():
    if os.path.exists(STATE):
        with open(STATE) as fh:
            return json.load(fh)
    return {"ci_runs": [], "ci_active": None, "ci_broken": None, "started": now(), "sessions": []}


def save_state(st):
    with LOCK:
        tmp = STATE + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(st, fh, indent=1)
        os.replace(tmp, STATE)


def out_dir(slug):
    return os.path.join(RUNS_DIR, slug, "F")


def recorded(slug):
    p = os.path.join(out_dir(slug), "run.json")
    if not os.path.exists(p):
        return False
    try:
        with open(p) as fh:
            return bool(json.load(fh).get("arm", {}).get("recorded"))
    except ValueError:
        return False


def free_bytes():
    s = os.statvfs(WORK_ROOT)
    return s.f_bavail * s.f_frsize


def du(path):
    tot = 0
    for root, dirs, files in os.walk(path):
        for f in files:
            try:
                tot += os.lstat(os.path.join(root, f)).st_size
            except OSError:
                pass
    return tot


def prune_caches():
    size = sum(du(p) for p in SWIFTPM_CACHES if os.path.exists(p))
    if size > CACHE_CAP:
        log(f"SwiftPM caches {size / 1e9:.2f} GB > 4 GB: pruned")
        for p in SWIFTPM_CACHES:
            for sub in ("repositories", "manifests", "artifacts", "registry"):
                shutil.rmtree(os.path.join(p, sub), ignore_errors=True)


def count_facts(facts_path):
    n = {"sites": 0, "sites_f": 0, "files": 0}
    op = gzip.open if facts_path.endswith(".gz") else open
    with op(facts_path, "rt") as fh:
        for line in fh:
            try:
                f = json.loads(line)
            except ValueError:
                continue
            k = f.get("fact")
            if k == "site":
                n["sites"] += 1
            elif k == "file":
                n["files"] += 1
    return n


def jobs_now():
    r = subprocess.run(["pgrep", "-f", "engine --facts"], capture_output=True, text=True)
    return 1 if r.stdout.strip() else 2


def finish_unit(row, meta, facts_src, log_src, arm):
    """Write F/{run.json, facts.jsonl.gz, build.log} for one unit; facts only for ok/partial."""
    d = out_dir(row["slug"])
    os.makedirs(d, exist_ok=True)
    for f in ("facts.jsonl.gz", "build.log"):
        p = os.path.join(d, f)
        if os.path.exists(p):
            os.remove(p)
    bo = meta.get("build_outcome") or "other"
    meta["build_outcome"] = bo
    write_facts = bo in ("ok", "partial") and arm.get("extraction") == "ok" and facts_src and os.path.exists(facts_src)
    if bo in ("ok", "partial") and arm.get("extraction") == "ok" and not write_facts:
        arm["extraction"] = "failed"
        arm["extraction_error"] = arm.get("extraction_error") or "no facts file"
    if write_facts:
        dst = os.path.join(d, "facts.jsonl.gz")
        if facts_src.endswith(".gz"):
            shutil.copyfile(facts_src, dst)
        else:
            with open(facts_src, "rb") as fi, gzip.open(dst, "wb") as fo:
                shutil.copyfileobj(fi, fo)
        c = count_facts(dst)
        arm["candidate_sites"] = c["sites"]
        meta["facts"] = "facts.jsonl.gz"
    else:
        arm["candidate_sites"] = None
        meta["facts"] = None
        meta["facts_note"] = "no F facts: build outcome not ok/partial or extraction failed (no lower-level fallback)"
    if log_src and os.path.exists(log_src):
        shutil.copyfile(log_src, os.path.join(d, "build.log"))
    else:
        with open(os.path.join(d, "build.log"), "w") as fh:
            fh.write("(no build log)\n")
    arm.update({"order": int(row["order"]), "unit_key": row["unit_key"], "slug": row["slug"],
                "commit": row["commit"], "stratum": row["stratum"], "platform": row["platform"],
                "recorded": True, "recorded_at": now()})
    meta["arm"] = arm
    meta["level"] = "F"
    meta.setdefault("repo", row["unit_key"])
    meta.setdefault("commit", row["commit"])
    with open(os.path.join(d, "run.json"), "w") as fh:
        json.dump(meta, fh, indent=1)
    write_status()


# ============================================================================ local (Linux) units
def run_local(row, deadline):
    slug = row["slug"]
    base = os.path.join(SCRATCH, slug)
    shutil.rmtree(base, ignore_errors=True)
    os.makedirs(base)
    src = os.path.join(base, "src")
    work = os.path.join(base, "work")
    t0 = time.time()
    shutil.copytree(os.path.join(UNITS_DIR, slug), src, symlinks=True)
    copy_s = round(time.time() - t0, 2)
    jobs = jobs_now()
    facts = os.path.join(base, "F.facts.jsonl")
    meta_p = os.path.join(base, "F.run.json")
    env = dict(os.environ)
    env["SWIFT_TOOLCHAIN_BIN"] = TOOLCHAIN
    env["PATH"] = TOOLCHAIN + os.pathsep + env.get("PATH", "")
    env["SWIFTFE_VENV"] = VENV
    cmd = [os.path.join(HERE, "analyze"), "--level", "F", "--repo", src, "--repo-id", row["unit_key"],
           "--commit", row["commit"], "--out", os.path.join(base, "F.records.jsonl"), "--run-meta", meta_p,
           "--facts-out", facts, "--work", work, "--allow-network", "--facts-only", "--jobs", str(jobs),
           "--timeout", str(BUILD_LIMIT)]
    log(f"local start order={row['order']} {slug} jobs={jobs}")
    t1 = time.time()
    p = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         start_new_session=True)
    hard = BUILD_LIMIT + EXTRACT_LIMIT + SLACK
    killed = None
    while True:
        try:
            so, se = p.communicate(timeout=10)
            break
        except subprocess.TimeoutExpired:
            if time.time() - t1 > hard:
                killed = "limit"
            elif time.time() > deadline or STOP.is_set():
                killed = "budget"
            if killed:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                so, se = p.communicate()
                break
    wall = round(time.time() - t1, 2)
    if killed == "budget":
        log(f"local {slug}: stopped at the end of the budget, not recorded")
        shutil.rmtree(base, ignore_errors=True)
        return False
    meta = {}
    if os.path.exists(meta_p):
        with open(meta_p) as fh:
            meta = json.load(fh)
    arm = {"where": "local-linux", "jobs": jobs, "copy_seconds": copy_s, "wrapper_wall_seconds": wall,
           "needs_other_platform": False}
    if killed == "limit":
        meta.setdefault("analyzer", {})
        meta["build_outcome"] = "timeout"
        meta["first_error"] = f"unit killed after {hard} s (20-minute build + 10-minute extraction limit + slack)"
        arm["extraction"] = "timeout"
        arm["extraction_error"] = meta["first_error"]
    elif p.returncode != 0 or not os.path.exists(facts):
        if not meta.get("build_outcome"):
            meta["build_outcome"] = "other"
        msg = (meta.get("front_end_error") or se or "").strip()[-600:]
        if meta.get("build_outcome") in ("ok", "partial"):
            arm["extraction"] = "failed"
            arm["extraction_error"] = msg or f"front end exit status {p.returncode}"
        else:
            arm["extraction"] = "n/a"
            meta["first_error"] = meta.get("first_error") or msg[:400] or f"front end exit status {p.returncode}"
    else:
        arm["extraction"] = "ok" if meta.get("build_outcome") in ("ok", "partial") else "n/a"
    finish_unit(row, meta, facts, os.path.join(work, "build.log"), arm)
    shutil.rmtree(base, ignore_errors=True)
    log(f"local done order={row['order']} {slug} outcome={meta.get('build_outcome')} "
        f"extraction={arm['extraction']} sites={arm.get('candidate_sites')} wall={wall}s")
    return True


def local_loop(units, deadline):
    for row in units:
        if row["platform"] != "linux" or recorded(row["slug"]):
            continue
        while free_bytes() < MIN_FREE and time.time() < deadline and not STOP.is_set():
            log(f"free disk {free_bytes() / 1e9:.1f} GB < 6 GB: pausing")
            time.sleep(300)
        if time.time() >= deadline or STOP.is_set():
            log("local: budget used up")
            return
        prune_caches()
        try:
            run_local(row, deadline)
        except Exception as ex:   # a wrapper failure must not stop the arm; recorded as `other`
            log(f"local {row['slug']}: wrapper error {ex!r}")
            shutil.rmtree(os.path.join(SCRATCH, row["slug"]), ignore_errors=True)
            finish_unit(row, {"build_outcome": "other", "first_error": f"wrapper error: {ex!r}"[:400]}, None, None,
                        {"where": "local-linux", "extraction": "n/a", "needs_other_platform": False})
    log("local: all Linux units done")


# ============================================================================ CI (macOS) units
def git_ci(*args, check=True):
    r = subprocess.run(["git", "-C", CI_WT] + list(args), capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()[-400:]}")
    return r.stdout.strip()


def gh(path, raw=False, method=None):
    cmd = ["gh", "api", path] + (["-X", method] if method else [])
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode()[:300])
    return r.stdout if raw else (json.loads(r.stdout) if r.stdout.strip() else {})


def write_matrix(batch):
    wf = os.path.join(CI_WT, ".github", "workflows", "swift-analyzer-ci.yml")
    with open(wf) as fh:
        text = fh.read()
    head, rest = text.split("        unit:\n", 1)
    tail = rest[rest.index("    steps:"):]
    items = "".join(f"          - {{key: {r['slug']}, url: \"{r['unit_key']}\", sha: {r['commit']}}}\n" for r in batch)
    with open(wf, "w") as fh:
        fh.write(head + "        unit:\n" + items + tail)
    with open(os.path.join(CI_WT, "ci", "swift", "units.json"), "w") as fh:
        json.dump([{"key": r["slug"], "url": r["unit_key"], "sha": r["commit"], "order": int(r["order"])}
                   for r in batch], fh, indent=1)


def ci_push(batch, st):
    write_matrix(batch)
    git_ci("add", "-A", ".github/workflows/swift-analyzer-ci.yml", "ci/swift/units.json")
    orders = f"{batch[0]['order']}-{batch[-1]['order']}"
    git_ci("commit", "-q", "-m", f"Swift full-level arm: macOS batch, arm order {orders} ({len(batch)} units)\n\n"
           + COMMIT_TRAILER)
    sha = git_ci("rev-parse", "HEAD")
    git_ci("push", "-q", "origin", f"HEAD:refs/heads/{CI_BRANCH}")
    run_id = None
    for _ in range(40):
        time.sleep(15)
        runs = gh(f"repos/{CI_REPO}/actions/runs?branch={CI_BRANCH}&head_sha={sha}&per_page=5").get("workflow_runs", [])
        if runs:
            run_id = runs[0]["id"]
            break
    if run_id is None:
        raise RuntimeError(f"no workflow run started for {sha} within 10 minutes")
    st["ci_active"] = {"run_id": run_id, "sha": sha, "slugs": [r["slug"] for r in batch], "pushed": now()}
    save_state(st)
    log(f"CI batch pushed: run {run_id}, commit {sha[:8]}, orders {orders}")
    return run_id


def ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def ci_collect(run_id, rows_by_slug, slugs=None):
    jobs = []
    page = 1
    while True:
        js = gh(f"repos/{CI_REPO}/actions/runs/{run_id}/jobs?per_page=100&page={page}")["jobs"]
        jobs += js
        if len(js) < 100:
            break
        page += 1
    info = {}
    for j in jobs:
        key = j["name"].split(" ", 1)[1] if " " in j["name"] else j["name"]
        m = None
        if j.get("completed_at") and j.get("started_at"):
            m = round((ts(j["completed_at"]) - ts(j["started_at"])).total_seconds() / 60, 2)
        info[key] = {"job_minutes": m, "conclusion": j.get("conclusion"), "job_id": j["id"]}
    arts = gh(f"repos/{CI_REPO}/actions/runs/{run_id}/artifacts?per_page=100")["artifacts"]
    done = set()
    tmp = os.path.join(HELPER, f"ci-{run_id}")
    os.makedirs(tmp, exist_ok=True)
    for a in arts:
        slug = a["name"][len("swift-F-"):]
        row = rows_by_slug.get(slug)
        if row is None or (slugs is not None and slug not in slugs) or recorded(slug):
            continue
        z = zipfile.ZipFile(io.BytesIO(gh(f"repos/{CI_REPO}/actions/artifacts/{a['id']}/zip", raw=True)))
        names = set(z.namelist())
        meta = json.loads(z.read("F.run.json")) if "F.run.json" in names else {}
        stats = json.loads(z.read("F.facts.jsonl.stats.json")) if "F.facts.jsonl.stats.json" in names else {}
        if not meta.get("build_outcome"):
            meta["build_outcome"] = stats.get("build_outcome") or "other"
        if not meta.get("first_error"):
            meta["first_error"] = stats.get("first_error")
        for k in ("files_seen", "files_analysed", "files_failed"):
            if meta.get(k) is None:
                meta[k] = stats.get(k)
        ji = info.get(slug, {})
        meta["ci"] = {"run_id": run_id, "repository": CI_REPO, "branch": CI_BRANCH, "job_id": ji.get("job_id"),
                      "job_minutes": ji.get("job_minutes"), "conclusion": ji.get("conclusion"),
                      "runner_wall_seconds_incl_setup": stats.get("ci_wall_seconds")}
        facts = None
        if "F.facts.jsonl" in names:
            facts = os.path.join(tmp, slug + ".facts.jsonl")
            with z.open("F.facts.jsonl") as fi, open(facts, "wb") as fo:
                shutil.copyfileobj(fi, fo)
        blog = None
        if "build.log.gz" in names:
            blog = os.path.join(tmp, slug + ".build.log")
            with z.open("build.log.gz") as fi, gzip.open(fi) as g, open(blog, "wb") as fo:
                shutil.copyfileobj(g, fo)
        if "env.txt" in names:
            meta["ci"]["env"] = z.read("env.txt").decode("utf-8", "replace")
        arm = {"where": "ci-macos", "jobs": 3, "needs_other_platform": True,
               "wrapper_wall_seconds": stats.get("ci_wall_seconds")}
        if meta["build_outcome"] in ("ok", "partial"):
            if facts and meta.get("front_end_error") is None:
                arm["extraction"] = "ok"
            else:
                arm["extraction"] = "failed"
                arm["extraction_error"] = (meta.get("front_end_error") or "no facts file in the artifact")[-600:]
        else:
            arm["extraction"] = "n/a"
        finish_unit(row, meta, facts, blog, arm)
        done.add(slug)
        log(f"CI done order={row['order']} {slug} outcome={meta['build_outcome']} extraction={arm['extraction']} "
            f"sites={arm.get('candidate_sites')} job={ji.get('job_minutes')} min")
    # jobs without an artifact (job limit hit, cancelled, or runner failure)
    for slug, ji in info.items():
        row = rows_by_slug.get(slug)
        if row is None or slug in done or recorded(slug) or (slugs is not None and slug not in slugs):
            continue
        if ji["conclusion"] in (None, "skipped"):
            continue   # never ran (run cancelled at the end of the budget): not attempted
        if ji["conclusion"] == "cancelled" and (ji.get("job_minutes") or 0) < CI_JOB_LIMIT_MIN - 1:
            continue   # cancelled by us, not by the job limit: not attempted
        to = ji["conclusion"] == "cancelled" or (ji.get("job_minutes") or 0) >= CI_JOB_LIMIT_MIN - 1
        meta = {"build_outcome": "timeout" if to else "other",
                "first_error": f"CI job {ji['conclusion']} without artifact"
                               + (f" (job limit {CI_JOB_LIMIT_MIN} minutes)" if to else ""),
                "ci": {"run_id": run_id, "job_id": ji.get("job_id"), "job_minutes": ji.get("job_minutes"),
                       "conclusion": ji["conclusion"]}}
        finish_unit(row, meta, None, None, {"where": "ci-macos", "jobs": 3, "needs_other_platform": True,
                                            "extraction": "timeout" if to else "n/a"})
        log(f"CI done order={row['order']} {slug} outcome={meta['build_outcome']} (no artifact)")
    shutil.rmtree(tmp, ignore_errors=True)


def record_needs_platform(row, reason):
    finish_unit(row, {"build_outcome": "platform-unsupported",
                      "first_error": f"{NEEDS_PLATFORM} (macOS CI route not available: {reason})"[:400]},
                None, None, {"where": "not-run", "extraction": "n/a", "needs_other_platform": True,
                             "ci_unavailable": reason})


def ci_loop(units, deadline, batch_size, st):
    rows_by_slug = {r["slug"]: r for r in units}
    mac = [r for r in units if r["platform"] != "linux"]
    while not STOP.is_set():
        act = st.get("ci_active")
        if act:
            try:
                run = gh(f"repos/{CI_REPO}/actions/runs/{act['run_id']}")
            except RuntimeError as ex:
                log(f"CI poll error {ex}; retrying")
                time.sleep(60)
                continue
            if run.get("status") != "completed":
                if time.time() > deadline:
                    log(f"CI: budget used up, cancelling run {act['run_id']}")
                    try:
                        gh(f"repos/{CI_REPO}/actions/runs/{act['run_id']}/cancel", method="POST")
                    except RuntimeError as ex:
                        log(f"cancel failed: {ex}")
                    for _ in range(30):
                        time.sleep(20)
                        if gh(f"repos/{CI_REPO}/actions/runs/{act['run_id']}").get("status") == "completed":
                            break
                else:
                    time.sleep(60)
                    continue
            try:
                ci_collect(act["run_id"], rows_by_slug, set(act["slugs"]))
            except Exception as ex:
                log(f"CI collect error for run {act['run_id']}: {ex!r}; retrying in 2 minutes")
                time.sleep(120)
                continue
            st["ci_runs"].append(dict(act, completed=now(), conclusion=run.get("conclusion")))
            st["ci_active"] = None
            save_state(st)
            # the route is broken when a whole batch produced no artifact at all
            got = [s for s in act["slugs"] if recorded(s) and
                   json.load(open(os.path.join(out_dir(s), "run.json"))).get("ci", {}).get("conclusion") == "success"]
            if not got and run.get("conclusion") not in ("cancelled",):
                st["ci_broken"] = f"run {act['run_id']} ({run.get('conclusion')}) produced no successful job"
                save_state(st)
                log("CI route broken: " + st["ci_broken"])
            continue
        if time.time() > deadline:
            log("CI: budget used up")
            return
        todo = [r for r in mac if not recorded(r["slug"])]
        if not todo:
            log("CI: all Apple-platform units done")
            return
        if st.get("ci_broken"):
            for r in todo:
                record_needs_platform(r, st["ci_broken"])
            log(f"CI: {len(todo)} units recorded as '{NEEDS_PLATFORM}'")
            return
        if deadline - time.time() < 40 * 60:
            log("CI: under 40 minutes of budget left, no new batch")
            return
        batch = todo[:batch_size]
        try:
            ci_push(batch, st)
        except Exception as ex:
            st["ci_broken"] = f"push/trigger failed: {ex}"[:300]
            save_state(st)
            log("CI route broken: " + st["ci_broken"])


# ============================================================================ status table
STATUS_COLS = ["order", "unit_key", "slug", "commit", "stratum", "platform", "where", "build_outcome",
               "first_error", "extraction", "extraction_error", "build_seconds", "extraction_seconds",
               "wall_seconds", "peak_memory_mb", "files_seen", "files_analysed", "files_failed",
               "files_typechecked", "typed_share", "candidate_sites", "needs_other_platform", "jobs",
               "ci_run_id", "ci_job_minutes", "recorded_at"]


def write_status():
    rows = []
    for r in load_units():
        p = os.path.join(out_dir(r["slug"]), "run.json")
        if not os.path.exists(p):
            continue
        try:
            m = json.load(open(p))
        except ValueError:
            continue
        a = m.get("arm") or {}
        if not a.get("recorded"):
            continue
        ci = m.get("ci") or {}
        fe = m.get("front_end_seconds")
        bs = m.get("build_seconds")
        ext = m.get("dump_seconds")
        rows.append({
            "order": r["order"], "unit_key": r["unit_key"], "slug": r["slug"], "commit": r["commit"],
            "stratum": r["stratum"], "platform": r["platform"], "where": a.get("where"),
            "build_outcome": m.get("build_outcome"),
            "first_error": (m.get("first_error") or "").replace("\n", " ")[:300],
            "extraction": a.get("extraction"),
            "extraction_error": (a.get("extraction_error") or "").replace("\n", " ")[:300],
            "build_seconds": bs if bs is not None else "",
            "extraction_seconds": ext if ext is not None else "",
            "wall_seconds": a.get("wrapper_wall_seconds") if a.get("wrapper_wall_seconds") is not None else (fe or ""),
            "peak_memory_mb": m.get("peak_memory_mb", ""),
            "files_seen": m.get("files_seen", ""), "files_analysed": m.get("files_analysed", ""),
            "files_failed": m.get("files_failed", ""), "files_typechecked": m.get("files_typechecked", ""),
            "typed_share": m.get("typed_share", ""),
            "candidate_sites": a.get("candidate_sites") if a.get("candidate_sites") is not None else "",
            "needs_other_platform": "yes" if a.get("needs_other_platform") else "no",
            "jobs": a.get("jobs", ""), "ci_run_id": ci.get("run_id", ""), "ci_job_minutes": ci.get("job_minutes", ""),
            "recorded_at": a.get("recorded_at", ""),
        })
    with LOCK:
        tmp = STATUS_CSV + ".tmp"
        with open(tmp, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=STATUS_COLS)
            w.writeheader()
            for x in rows:
                w.writerow({k: ("" if x.get(k) is None else x.get(k)) for k in STATUS_COLS})
        os.replace(tmp, STATUS_CSV)


# ============================================================================ main
def cmd_run(a):
    os.makedirs(SCRATCH, exist_ok=True)
    t_start = time.time()
    deadline = t_start + a.budget_hours * 3600
    st = load_state()
    st.setdefault("sessions", []).append({"start": now(), "budget_hours": a.budget_hours,
                                          "deadline": dt.datetime.fromtimestamp(deadline, dt.timezone.utc).isoformat()})
    save_state(st)
    units = load_units()
    if a.limit_orders:
        units = [u for u in units if int(u["order"]) <= a.limit_orders]
    log(f"run: budget {a.budget_hours} h, {len(units)} units, free {free_bytes() / 1e9:.1f} GB")

    def handler(signum, frame):
        STOP.set()
    signal.signal(signal.SIGTERM, handler)
    threads = [threading.Thread(target=local_loop, args=(units, deadline), name="local")]
    if not a.no_ci:
        threads.append(threading.Thread(target=ci_loop, args=(units, deadline, a.batch, st), name="ci"))
    for t in threads:
        t.start()
    for t in threads:
        while t.is_alive():
            t.join(5)
    st = load_state() if a.no_ci else st
    st["sessions"][-1]["end"] = now()
    st["sessions"][-1]["wall_hours"] = round((time.time() - t_start) / 3600, 3)
    save_state(st)
    write_status()
    log("run: finished")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--budget-hours", type=float, required=True)
    r.add_argument("--batch", type=int, default=15)
    r.add_argument("--no-ci", action="store_true", help="Linux units only")
    r.add_argument("--limit-orders", type=int, default=0, help="only units with order <= N (testing)")
    sub.add_parser("status")
    c = sub.add_parser("collect")
    c.add_argument("run_id")
    a = ap.parse_args()
    os.makedirs(HELPER, exist_ok=True)
    if a.cmd == "run":
        cmd_run(a)
    elif a.cmd == "status":
        write_status()
    elif a.cmd == "collect":
        ci_collect(a.run_id, {r["slug"]: r for r in load_units()})


if __name__ == "__main__":
    main()
