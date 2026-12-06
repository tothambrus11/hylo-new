"""Full-level (F) comparison arm of the main study, C++ (main-study/full-arm-brief.md).

  python3 -I analyzers/cpp/run_full_arm.py --budget-hours H [--max-units N] [--only slug,...]

Takes the C++ units of main-study/full-arm-order.csv in `order` and runs, one unit at a time, the pilot's
generic F procedure (analyzers/cpp/build-env.md section 3: copy, submodules, registry recipe for Conan/vcpkg
units, the project's own build system, compile database, the clang-based front end) through the frozen
contract command line `analyzers/cpp/analyze --level F ... --facts-only`, exactly as the pilot's wrapper
(pilot-runs/pilot_cpp.py) called it. No per-unit fix of any kind.

* Resumable: a unit whose F/run.json exists is not run again.
* Stops cleanly when the wall-clock budget is used up: no unit starts after the deadline; a unit still running
  at the deadline is aborted, its scratch copy deleted and nothing recorded (it counts as not attempted).
* Works on a scratch copy of the checkout (the checkout is never written). The checkouts are source only
  (`.git` removed by the walk); for units with `.gitmodules` the copy gets the git metadata of the pinned commit
  (trees only, `git fetch --depth 1 --filter=blob:none`) so that the pilot's submodule step can run. The time this
  takes counts against the unit's 20-minute build limit.
* Parallel jobs: 1 while another process runs the syntax-level engine (`pgrep -f "engine --facts"`), else 2.
* Disk: pauses while less than 6 GB is free; prunes this language's package caches above 4 GB.

Outputs: /home/user/research-work/main-runs/cpp/<slug>/F/{facts.jsonl.gz (only for build outcome ok/partial),
run.json, build.log}; main-study/runs/cpp/full-arm-status.csv rewritten after every unit.
"""
import argparse
import csv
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
ANALYZE = os.path.join(HERE, "analyze")
ORDER = os.path.join(ROOT, "main-study", "full-arm-order.csv")
UNITS = os.path.join(ROOT, "main-study", "units.csv")
STATUS = os.path.join(ROOT, "main-study", "runs", "cpp", "full-arm-status.csv")
CHECKOUTS = "/home/user/research-work/main-units/cpp"
OUT = "/home/user/research-work/main-runs/cpp"
SCRATCH = "/home/user/research-work/analyzers-cpp/scratch/full-arm"
TOOLS = "/home/user/research-work/analyzers-cpp/tools"
CACHES = [os.path.join(TOOLS, "conan-home", "p"), os.path.join(TOOLS, "vcpkg-installed"),
          os.path.join(TOOLS, "vcpkg", "buildtrees"), os.path.join(TOOLS, "vcpkg", "downloads"),
          os.path.join(TOOLS, "vcpkg", "packages"), os.path.expanduser("~/.cache/vcpkg")]
BUILD_LIMIT = 1200        # dependency resolution and build
EXTRACT_LIMIT = 600       # compiler pass and extraction (--extract-budget, as in the pilot)
CACHE_CAP = 4 * 2 ** 30
MIN_FREE = 6 * 2 ** 30
OK_OUTCOMES = ("ok", "partial")
FIELDS = ["order", "unit_key", "slug", "commit", "stratum", "frame_source", "build_system", "build_outcome",
          "first_error", "build_seconds", "extraction_seconds", "wall_seconds", "peak_memory_mb", "jobs",
          "files_seen", "files_analysed", "files_failed", "files_not_reached", "candidate_sites",
          "registry_attempt", "submodules", "needs_unavailable_platform", "note"]
PLATFORM_RE = [
    (r"fatal error: '?(windows|Windows|winsock2|WinSock2|tchar|conio|direct|d3d\d*|dxgi|atlbase|afx\w*)\.h'?", "Windows"),
    (r"fatal error: '?(Cocoa/Cocoa|UIKit/UIKit|Foundation/Foundation|CoreFoundation/CoreFoundation|AppKit/AppKit)\.h'?",
     "Apple"),
    (r"fatal error: '?(Arduino|avr/\w+|esp_\w+|freertos/\w+|WiFi|ESP8266WiFi)\.h'?|avr-g\+\+|arduino-cli", "Arduino/MCU"),
    (r"ament_cmake|rclcpp|catkin|Could not find a package configuration file provided by \"ament", "ROS"),
    (r"only supported on (Windows|macOS)|MSVC only", "Windows/macOS"),
]


CURRENT = {"proc": None, "work": None, "outdir": None}


def on_signal(signum, frame):
    """Terminated from outside: kill the running unit, delete its scratch copy, record nothing for it."""
    pr = CURRENT["proc"]
    if pr is not None and pr.poll() is None:
        try:
            os.killpg(pr.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        pr.wait()
    if CURRENT["work"]:
        shutil.rmtree(CURRENT["work"], ignore_errors=True)
    if CURRENT["outdir"] and not os.path.exists(os.path.join(CURRENT["outdir"], "run.json")):
        shutil.rmtree(CURRENT["outdir"], ignore_errors=True)
    log(f"terminated by signal {signum}; the running unit was aborted and not recorded")
    sys.exit(1)


def log(msg):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), msg, flush=True)


def du(path):
    n = 0
    for root, dirs, files in os.walk(path):
        for f in files:
            try:
                n += os.lstat(os.path.join(root, f)).st_size
            except OSError:
                pass
    return n


def cache_size():
    return sum(du(p) for p in CACHES if os.path.exists(p))


def prune_caches():
    size = cache_size()
    if size <= CACHE_CAP:
        return size, False
    for p in CACHES:
        if os.path.exists(p):
            shutil.rmtree(p, ignore_errors=True)
    log(f"caches pruned ({size / 2 ** 30:.2f} GB > 4 GB)")
    return cache_size(), True


def free_bytes():
    st = os.statvfs("/home/user")
    return st.f_bavail * st.f_frsize


def engine_busy():
    return subprocess.run(["pgrep", "-f", "engine --facts"], capture_output=True).returncode == 0


def run_cmd(cmd, cwd, logf, timeout):
    t = time.time()
    with open(logf, "a") as lf:
        lf.write(f"\n$ {' '.join(cmd)}\n")
        lf.flush()
        try:
            r = subprocess.run(cmd, cwd=cwd, stdout=lf, stderr=subprocess.STDOUT, timeout=max(1, timeout))
            return r.returncode, time.time() - t
        except subprocess.TimeoutExpired:
            lf.write("[full-arm] timeout\n")
            return -1, time.time() - t


def restore_git(copy, url, commit, logf, timeout):
    """Git metadata of the pinned commit (trees only) in the scratch copy, so that `git submodule update` works."""
    t0 = time.time()
    steps = [["git", "init", "-q"], ["git", "remote", "add", "origin", url],
             ["git", "fetch", "-q", "--depth", "1", "--filter=blob:none", "--no-tags", "origin", commit],
             ["git", "update-ref", "HEAD", "FETCH_HEAD"], ["git", "read-tree", "HEAD"]]
    for c in steps:
        rc, _ = run_cmd(c, copy, logf, timeout - (time.time() - t0))
        if rc != 0:
            return {"ok": False, "seconds": round(time.time() - t0, 1), "failed_step": " ".join(c[:3])}
    return {"ok": True, "seconds": round(time.time() - t0, 1)}


def project_files_hint(copy):
    """Platform-specific project files at depth <= 2 (used only when no supported build system ran)."""
    found = set()
    base = copy.rstrip("/").count("/")
    for root, dirs, files in os.walk(copy):
        dirs[:] = [x for x in dirs if not x.startswith(".")] if root.count("/") - base < 2 else []
        for x in dirs + files:
            if x.endswith((".vcxproj", ".vcproj", ".sln")):
                found.add("Windows (Visual Studio project)")
            elif x.endswith(".xcodeproj"):
                found.add("Apple (Xcode project)")
            elif x.endswith(".ino") or x == "platformio.ini":
                found.add("Arduino/MCU")
            elif x == "package.xml":
                found.add("ROS")
    return sorted(found)


def platform_need(text, outcome, copy, system):
    if outcome in OK_OUTCOMES:
        return ""
    for pat, name in PLATFORM_RE:
        if re.search(pat, text):
            return f"yes ({name})"
    if outcome == "platform-unsupported":
        return "yes"
    if outcome == "other" and system in (None, "", "arduino", "qmake"):
        hints = project_files_hint(copy)
        if hints:
            return "yes (" + "; ".join(hints) + ")"
    return "no"


def status_row(u, d):
    rj = os.path.join(d, "run.json")
    m = json.load(open(rj))
    b = m.get("build", {})
    wall = m.get("wall_seconds")
    bs = b.get("build_seconds")
    prep = (m.get("full_arm") or {}).get("git_restore_seconds") or 0
    bsec = round((bs or 0) + prep, 1) if bs is not None or prep else None
    ext = round(wall - (bs or 0), 1) if (wall is not None and b.get("outcome") in OK_OUTCOMES) else ""
    fa = m.get("full_arm", {})
    ra = b.get("registry_attempt")
    return {"order": u["order"], "unit_key": u["unit_key"], "slug": u["slug"], "commit": u["commit"],
            "stratum": u["stratum"], "frame_source": u.get("frame_source", ""), "build_system": b.get("system") or "",
            "build_outcome": b.get("outcome") or "", "first_error": (b.get("first_error") or m.get("error") or "")[:200],
            "build_seconds": bsec if bsec is not None else "", "extraction_seconds": ext,
            "wall_seconds": fa.get("unit_wall_seconds", wall), "peak_memory_mb": m.get("peak_memory_mb", ""),
            "jobs": fa.get("jobs", ""), "files_seen": m.get("files_seen", ""),
            "files_analysed": m.get("files_analysed", "") if b.get("outcome") in OK_OUTCOMES else 0,
            "files_failed": m.get("files_failed", ""), "files_not_reached": m.get("files_not_reached", ""),
            "candidate_sites": (m.get("candidate_facts") or 0) if b.get("outcome") in OK_OUTCOMES else 0,
            "registry_attempt": (f"{ra.get('system')}: {ra.get('outcome')}" if ra else (b.get("recipe") or "")),
            "submodules": fa.get("submodules", ""), "needs_unavailable_platform": fa.get("needs_unavailable_platform", ""),
            "note": fa.get("note", "")}


def write_status(units):
    rows = []
    for u in units:
        d = os.path.join(OUT, u["slug"], "F")
        if os.path.exists(os.path.join(d, "run.json")):
            rows.append(status_row(u, d))
    os.makedirs(os.path.dirname(STATUS), exist_ok=True)
    tmp = STATUS + ".tmp"
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, STATUS)


def copy_log(src, dst, cap=20 * 2 ** 20):
    if not os.path.exists(src):
        open(dst, "w").close()
        return
    if os.path.getsize(src) <= cap:
        shutil.copy(src, dst)
        return
    with open(src, "rb") as fi, open(dst, "wb") as fo:
        fo.write(fi.read(cap // 2))
        fo.write(b"\n\n[full-arm] ... log truncated (middle part removed, size cap 20 MiB) ...\n\n")
        fi.seek(-cap // 2, 2)
        fo.write(fi.read())


def run_unit(u, deadline):
    slug = u["slug"]
    d = os.path.join(OUT, slug, "F")
    co = os.path.join(CHECKOUTS, slug)
    work = os.path.join(SCRATCH, slug)
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    os.makedirs(d, exist_ok=True)
    t0 = time.time()
    jobs = 1 if engine_busy() else 2
    prelog = os.path.join(work, "prep.log")
    copy = os.path.join(work, "checkout")
    shutil.copytree(co, copy, symlinks=True)
    fa = {"order": int(u["order"]), "jobs": jobs, "checkout_copy": "scratch copy, deleted after the unit",
          "submodules": "no"}
    budget = BUILD_LIMIT
    if os.path.exists(os.path.join(copy, ".gitmodules")):
        g = restore_git(copy, u["unit_key"], u["commit"], prelog, 300)
        fa["git_restore"] = g
        fa["git_restore_seconds"] = g["seconds"]
        fa["submodules"] = "metadata restored" if g["ok"] else "metadata restore failed"
        budget = max(60, int(BUILD_LIMIT - g["seconds"]))
    aw = os.path.join(work, "analyze")
    facts = os.path.join(aw, "facts.keep.jsonl")
    meta_tmp = os.path.join(work, "run.json.tmp")
    cmd = [ANALYZE, "--level", "F", "--repo", copy, "--repo-id", u["unit_key"], "--commit", u["commit"],
           "--out", os.path.join(aw, "unused.jsonl"), "--run-meta", meta_tmp, "--work", aw, "--keep-facts", facts,
           "--facts-only", "--jobs", str(jobs), "--build-timeout", str(budget), "--extract-budget", str(EXTRACT_LIMIT)]
    if u.get("frame_source") in ("conan", "vcpkg") and u.get("package_names"):
        cmd += ["--registry", u["frame_source"], "--packages", u["package_names"]]
    hard = budget + 2 * EXTRACT_LIMIT + 300     # backstop: build + compiler pass + facts + slack
    os.makedirs(aw, exist_ok=True)
    p = subprocess.Popen(cmd, stdout=open(os.path.join(work, "analyze.out"), "w"), stderr=subprocess.STDOUT,
                         start_new_session=True)
    CURRENT.update(proc=p, work=work, outdir=d)
    killed = None
    while p.poll() is None:
        time.sleep(5)
        if time.time() > deadline:
            killed = "budget"
        elif time.time() - t0 > hard:
            killed = "hard-limit"
        if killed:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.wait()
            break
    if killed == "budget":
        shutil.rmtree(work, ignore_errors=True)
        shutil.rmtree(d, ignore_errors=True)
        try:
            os.rmdir(os.path.dirname(d))
        except OSError:
            pass
        return None
    if os.path.exists(meta_tmp) and not killed:
        meta = json.load(open(meta_tmp))
    else:
        meta = {"analyzer": {"name": "cpp-frontend-f", "level": "F"}, "level": "F", "repo": u["unit_key"],
                "commit": u["commit"], "error": ("killed at the per-unit backstop limit" if killed else
                                                 "analyzer did not finish (no run.json)"),
                "build": {"outcome": "timeout" if killed else "other",
                          "first_error": f"unit exceeded {hard} s (build {budget} s + extraction)" if killed else
                          "analyzer ended without run.json"},
                "wall_seconds": round(time.time() - t0, 1)}
        try:
            meta["analyzer_output_tail"] = open(os.path.join(work, "analyze.out"), errors="replace").read()[-2000:]
        except OSError:
            pass
    outcome = meta.get("build", {}).get("outcome")
    blog = os.path.join(aw, "log.F.txt")
    try:
        text = open(blog, errors="replace").read()
    except OSError:
        text = ""
    fa["needs_unavailable_platform"] = platform_need(text, outcome, copy, meta.get("build", {}).get("system"))
    if meta.get("error") and outcome in OK_OUTCOMES:
        fa["note"] = "extraction failure: " + meta["error"][:200]
    if outcome in OK_OUTCOMES and os.path.exists(facts) and not meta.get("error"):
        with open(facts, "rb") as fi, gzip.open(os.path.join(d, "facts.jsonl.gz"), "wb") as fo:
            shutil.copyfileobj(fi, fo)
    elif outcome in OK_OUTCOMES:
        fa["note"] = fa.get("note") or "extraction failure: no facts file"
        fa["extraction_failure"] = True
    # build.log: the wrapper's git-metadata step (if any) followed by the analyzer's build log
    copy_log(blog, os.path.join(d, "build.log"))
    if os.path.exists(prelog):
        with open(os.path.join(d, "build.log"), "rb") as f:
            rest = f.read()
        with open(os.path.join(d, "build.log"), "wb") as f:
            f.write(b"[full-arm] git metadata of the pinned commit for the submodule step\n")
            f.write(open(prelog, "rb").read())
            f.write(b"\n[full-arm] analyzer build log follows\n")
            f.write(rest)
    fa["unit_wall_seconds"] = round(time.time() - t0, 1)
    fa["limits"] = {"build_seconds": budget, "extract_budget_seconds": EXTRACT_LIMIT, "backstop_seconds": hard}
    meta["full_arm"] = fa
    meta["unit_key"] = u["unit_key"]
    meta["work_dir"] = "(deleted)"
    with open(os.path.join(d, "run.json"), "w") as f:
        json.dump(meta, f, indent=2)
    shutil.rmtree(work, ignore_errors=True)
    CURRENT.update(proc=None, work=None, outdir=None)
    return outcome


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget-hours", type=float, required=True)
    ap.add_argument("--max-units", type=int, default=None, help="stop after this many units attempted in this call")
    ap.add_argument("--only", default=None)
    a = ap.parse_args()
    deadline = time.time() + a.budget_hours * 3600
    signal.signal(signal.SIGTERM, on_signal)
    signal.signal(signal.SIGINT, on_signal)
    extra = {r["unit_key"]: r for r in csv.DictReader(open(UNITS)) if r["language"] == "cpp"}
    units = sorted([r for r in csv.DictReader(open(ORDER)) if r["language"] == "cpp"], key=lambda r: int(r["order"]))
    for u in units:
        e = extra.get(u["unit_key"], {})
        u["frame_source"], u["package_names"] = e.get("frame_source", ""), e.get("package_names", "")
    only = set(a.only.split(",")) if a.only else None
    os.makedirs(SCRATCH, exist_ok=True)
    done = 0
    write_status(units)
    for u in units:
        if only and u["slug"] not in only:
            continue
        if os.path.exists(os.path.join(OUT, u["slug"], "F", "run.json")):
            continue
        if a.max_units is not None and done >= a.max_units:
            break
        if time.time() > deadline:
            log("budget used up; stopping before the next unit")
            break
        prune_caches()
        while free_bytes() < MIN_FREE:
            log(f"less than 6 GB free ({free_bytes() / 2 ** 30:.1f} GB); pausing")
            time.sleep(120)
            if time.time() > deadline:
                break
        if time.time() > deadline:
            log("budget used up; stopping before the next unit")
            break
        log(f"start {u['order']} {u['slug']}")
        res = run_unit(u, deadline)
        if res is None:
            log(f"aborted {u['slug']} at the budget deadline (not recorded)")
            break
        done += 1
        write_status(units)
        log(f"done {u['order']} {u['slug']}: {res}; caches {cache_size() / 2 ** 30:.2f} GB, free {free_bytes() / 2 ** 30:.1f} GB")
    write_status(units)
    log("FULL ARM STOP")
    return 0


if __name__ == "__main__":
    sys.exit(main())
