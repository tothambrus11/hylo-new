"""Main-study walk for Swift (main-study/sampling-plan.md §4.3, main-study/sample/README.md "Walk",
pilot/run-protocol.md §2): fetch, eligibility, P1/P2 facts, platform for the full level.

    python3 analyzers/swift/run_units.py walk   [--strata S ...] [--jobs 4]
    python3 analyzers/swift/run_units.py retry                 # the end-of-walk retry of failed URLs
    python3 analyzers/swift/run_units.py report                # units-status.csv and the counts
    python3 analyzers/swift/run_units.py refacts               # P1/P2 again on the stored checkouts (no fetch)
    python3 analyzers/swift/run_units.py pilot  [--out DIR]    # P1/P2 again on the pilot checkouts

For each stratum (rows of main-study/units.csv with language swift, in `stratum_rank` order) units are
processed until `n_h_planned` are eligible and checked out; take-all strata are processed whole and an
ineligible take-all unit is recorded, not replaced.  Per unit:

1. fetch at the pinned commit (`provisional_pin`; a unit without a pin gets the remote HEAD at fetch time)
   into /home/user/research-work/main-units/swift/<slug>/ (shallow fetch of the one commit, no
   submodules, LFS objects not downloaded), then remove `.git` (source only);
2. source above 300 MB: outcome `NP-size` (not processed for size), deleted, replaced;
3. eligibility in the order of pilot/run-protocol.md §2: E12 (no .swift file), E7 (lines of vendored and
   generated files removed; the shared engine's context rules on the front end's file facts), E4 (at least
   300 Swift lines remain), E3 (near-duplicate, Jaccard >= 0.8 of normalised file-content hashes, of a
   unit earlier in the same stratum's walk); E1 not tested.  Ineligible units are deleted and replaced;
4. an unreachable URL (`NR-clone`) is replaced at once and retried once at the end of the walk (`retry`);
   if the retry succeeds the unit takes its rank again and the stratum's sample is recomputed as the first
   `n_h` eligible units in rank order (an eligible unit pushed beyond `n_h` becomes `SURPLUS`);
5. P1 and P2 facts with the Swift front end (`analyze --facts-only`; one front-end run, the facts carry
   `lvl` so the engine can be run at P1 and at P2 on the same file), stored as
   /home/user/research-work/main-runs/swift/<slug>/<LEVEL>/{facts.jsonl.gz, run.json};
6. the platform the full level would need (D-009 as frozen with D-023: Apple-only imports outside
   platform-guarded #if branches).

Front ends write facts only; the coordinator runs the engine centrally.  State is kept in
/home/user/research-work/main-swift/walk-state.json so the walk can be resumed.
"""
import argparse
import concurrent.futures as cf
import csv
import datetime as dt
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.abspath(os.path.join(HERE, "..", ".."))
COMMON = os.path.join(RESEARCH, "analyzers", "common")
sys.path.insert(0, HERE)
sys.path.insert(0, COMMON)

WORK_ROOT = "/home/user/research-work"
UNITS_DIR = f"{WORK_ROOT}/main-units/swift"
RUNS_DIR = f"{WORK_ROOT}/main-runs/swift"
HELPER = f"{WORK_ROOT}/main-swift"
STATE = f"{HELPER}/walk-state.json"
UNITS_CSV = os.path.join(RESEARCH, "main-study", "units.csv")
STATUS_DIR = os.path.join(RESEARCH, "main-study", "runs", "swift")
SIZE_CAP = 300 * 1024 * 1024
MIN_LINES = 300
LOCK = threading.Lock()


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def slug_of(url):
    p = url.rstrip("/").split("/")
    return f"{p[-2]}__{p[-1]}".lower().replace(".git", "") if len(p) >= 2 else p[-1].lower()


# ============================================================================ state
def load_state():
    if os.path.exists(STATE):
        with open(STATE) as fh:
            return json.load(fh)
    return {"units": {}, "started": now()}


def save_state(state):
    with LOCK:
        tmp = STATE + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(state, fh, indent=1, sort_keys=True)
        os.replace(tmp, STATE)


# ============================================================================ checkout
def git(args, timeout=900, env=None):
    e = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1", GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="true")
    if env:
        e.update(env)
    return subprocess.run(["git"] + args, capture_output=True, text=True, timeout=timeout, env=e)


def remote_head(url):
    try:
        r = git(["ls-remote", url, "HEAD"], timeout=120)
    except subprocess.TimeoutExpired:
        return None, "ls-remote timeout"
    if r.returncode != 0 or not r.stdout.strip():
        return None, (r.stderr.strip().splitlines() or ["no HEAD"])[-1][:300]
    return r.stdout.split()[0], None


def du_bytes(path):
    total = 0
    for root, dirs, files in os.walk(path):
        for f in files:
            p = os.path.join(root, f)
            try:
                if not os.path.islink(p):
                    total += os.path.getsize(p)
            except OSError:
                pass
    return total


def fetch(url, pin, dst):
    """-> (outcome, pin, pin_source, error).  Source only: `.git` is removed after the checkout."""
    if os.path.exists(dst):
        shutil.rmtree(dst, ignore_errors=True)
    os.makedirs(dst)
    pin_source = "provisional_pin"
    if not pin:
        pin, err = remote_head(url)
        pin_source = "remote HEAD at fetch"
        if not pin:
            shutil.rmtree(dst, ignore_errors=True)
            return "NR-clone", None, pin_source, err
    try:
        steps = [["init", "-q", dst], ["-C", dst, "remote", "add", "origin", url],
                 ["-C", dst, "fetch", "-q", "--depth", "1", "--no-tags", "origin", pin]]
        for s in steps:
            r = git(s, timeout=1200)
            if r.returncode != 0:
                err = (r.stderr.strip().splitlines() or ["?"])[-1][:300]
                # the pinned commit is gone (force-push): the remote HEAD is fetched instead and recorded
                if "fetch" in s and pin_source == "provisional_pin":
                    head, err2 = remote_head(url)
                    if head and head != pin:
                        r2 = git(["-C", dst, "fetch", "-q", "--depth", "1", "--no-tags", "origin", head], timeout=1200)
                        if r2.returncode == 0:
                            pin, pin_source = head, f"remote HEAD (pinned {steps[2][-1][:12]} not fetchable: {err[:120]})"
                            break
                shutil.rmtree(dst, ignore_errors=True)
                return "NR-clone", pin, pin_source, err
        r = git(["-C", dst, "-c", "advice.detachedHead=false", "checkout", "-q", "FETCH_HEAD"], timeout=1200)
        if r.returncode != 0:
            err = (r.stderr.strip().splitlines() or ["?"])[-1][:300]
            shutil.rmtree(dst, ignore_errors=True)
            return "NR-clone", pin, pin_source, "checkout: " + err
    except subprocess.TimeoutExpired:
        shutil.rmtree(dst, ignore_errors=True)
        return "NR-clone", pin, pin_source, "fetch timeout (20 min)"
    shutil.rmtree(os.path.join(dst, ".git"), ignore_errors=True)
    return "OK", pin, pin_source, None


# ============================================================================ eligibility
class _Res:
    def use(self, *a, **k):
        pass


def swift_files(repo):
    out = []
    for root, dirs, files in os.walk(repo):
        dirs[:] = sorted(d for d in dirs if d != ".git")
        for f in sorted(files):
            if f.endswith(".swift"):
                p = os.path.join(root, f)
                if os.path.isfile(p) and not os.path.islink(p):
                    out.append(os.path.relpath(p, repo).replace(os.sep, "/"))
    return out


def eligibility(repo):
    """E12, E7, E4 as pilot/run-protocol.md §2, with the shared engine's context rules (engine/context.py)
    applied to the Swift front end's lexical file facts; plus the hashes for E3."""
    from engine import context as ctx
    from swiftfe import filefacts as FF
    files = swift_files(repo)
    info = {"files": len(files), "lines": 0, "code_lines": 0, "vendored_lines": 0, "generated_lines": 0,
            "files_over_1mb": 0}
    hashes = []
    if not files:
        info["outcome"] = "INEL-E12"
        return info, set()
    for rel in files:
        try:
            with open(os.path.join(repo, rel), "rb") as fh:
                src = fh.read()
        except OSError:
            continue
        n = src.count(b"\n") + (1 if src and not src.endswith(b"\n") else 0)
        if len(src) > 1_000_000:
            info["files_over_1mb"] += 1
            lex = {"head_comments": [], "code_lines": []}
        else:
            lex = FF.scan_lexical(src)
        fact = {"head_comments": lex["head_comments"], "is_submodule": False,
                "sibling_templates": [rel + ".gyb"] if os.path.exists(os.path.join(repo, rel + ".gyb")) else []}
        v = bool(ctx.vendored(rel, fact, set(), _Res()))
        g = bool(ctx.generated(rel, fact, set(), _Res()))
        info["lines"] += n
        info["code_lines"] += sum(b - a + 1 for a, b in lex["code_lines"])
        if v:
            info["vendored_lines"] += n
        elif g:
            info["generated_lines"] += n
        norm = b"\n".join(l.strip() for l in src.splitlines() if l.strip())
        hashes.append(hashlib.sha1(norm).hexdigest())
    kept = info["lines"] - info["vendored_lines"] - info["generated_lines"]
    info["lines_after_e7"] = kept
    info["vendored_share"] = round(info["vendored_lines"] / info["lines"], 4) if info["lines"] else 0.0
    info["generated_share"] = round(info["generated_lines"] / info["lines"], 4) if info["lines"] else 0.0
    info["outcome"] = "OK" if kept >= MIN_LINES else "INEL-E4"
    return info, set(hashes)


# ============================================================================ P1 / P2
def count_sites(facts_path):
    n = {"sites": 0, "sites_p1": 0, "loops": 0, "chains": 0, "recursion": 0, "functions": 0, "files": 0,
         "files_not_analysed": 0}
    with open(facts_path) as fh:
        for line in fh:
            try:
                f = json.loads(line)
            except ValueError:
                continue
            k = f.get("fact")
            if k == "site":
                n["sites"] += 1
                if f.get("lvl", "P1") in ("P0", "P1"):
                    n["sites_p1"] += 1
                c = f.get("construct")
                if c == "loop":
                    n["loops"] += 1
                elif c == "chain":
                    n["chains"] += 1
                elif c == "recursion":
                    n["recursion"] += 1
            elif k == "function":
                n["functions"] += 1
            elif k == "file":
                n["files"] += 1
                if f.get("analysed") is False:
                    n["files_not_analysed"] += 1
    return n


def run_syntax_levels(repo, out_unit, url, sha, work_root):
    """One front-end run at P2 (P1 objects carry lvl P1): facts copied to P1/ and P2/ with a run.json each."""
    slug = os.path.basename(out_unit.rstrip("/"))
    work = os.path.join(work_root, slug)
    if os.path.exists(work):
        shutil.rmtree(work)
    os.makedirs(work)
    facts = os.path.join(work, "facts.jsonl")
    meta = os.path.join(work, "run.json")
    cmd = [os.path.join(HERE, "analyze"), "--level", "P2", "--repo", repo, "--repo-id", url, "--commit", sha or "",
           "--out", os.path.join(work, "records.jsonl"), "--run-meta", meta, "--facts-out", facts,
           "--work", work, "--facts-only", "--syntax-time-limit", "300"]
    t0 = time.time()
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=420)
        rc, err = r.returncode, r.stderr[-600:]
    except subprocess.TimeoutExpired:
        rc, err = -9, "front end killed after 420 s (the 300 s unit limit did not stop it)"
    wall = round(time.time() - t0, 3)
    res = {"rc": rc, "wall_seconds": wall}
    m = {}
    if os.path.exists(meta):
        with open(meta) as fh:
            m = json.load(fh)
    if os.path.exists(facts):
        res.update(count_sites(facts))
    if rc != 0 or not os.path.exists(facts):
        res["outcome"] = "failed"
        res["error"] = (m.get("front_end_error") or err or "")[-400:]
    elif m.get("timed_out"):
        res["outcome"] = "timeout"
    else:
        res["outcome"] = "ok"
    for k in ("cpu_seconds", "peak_memory_mb", "files_seen", "files_analysed", "files_failed", "files_size_cap",
              "files_generated", "files_time_limit", "parse_errors", "parse_error_regions", "functions_failed"):
        res[k] = m.get(k)
    for L in ("P1", "P2"):
        d = os.path.join(out_unit, L)
        os.makedirs(d, exist_ok=True)
        if os.path.exists(facts):
            with open(facts, "rb") as fi, gzip.open(os.path.join(d, "facts.jsonl.gz"), "wb") as fo:
                shutil.copyfileobj(fi, fo)
        mm = dict(m)
        mm["level"] = L
        mm["facts"] = "facts.jsonl.gz"
        mm["facts_shared_with"] = "P2" if L == "P1" else "P1"
        mm["facts_note"] = ("one front-end run serves P1 and P2: every object carries `lvl`; the engine at --level P1 "
                            "deletes the P2 objects (ir.md §3)")
        mm["outcome"] = res["outcome"]
        mm["candidate_sites_level"] = res.get("sites_p1") if L == "P1" else res.get("sites")
        with open(os.path.join(d, "run.json"), "w") as fh:
            json.dump(mm, fh, indent=1)
    shutil.rmtree(work, ignore_errors=True)
    return res


# ============================================================================ the walk
def process_unit(row, state, earlier_hashes, retry=False):
    url = row["repository_url"]
    slug = slug_of(url)
    key = row["unit_key"]
    u = state["units"].get(key, {})
    u.update({"unit_key": key, "slug": slug, "url": url, "stratum": row["stratum"],
              "rank": int(row["stratum_rank"]), "takeall": row["takeall"] == "1",
              "provisional_pin": row["provisional_pin"] or None})
    t0 = time.time()
    dst = os.path.join(UNITS_DIR, slug)
    oc, pin, pin_source, err = fetch(url, row["provisional_pin"] or None, dst)
    u["fetch_seconds"] = round(time.time() - t0, 1)
    u["pin"], u["pin_source"] = pin, pin_source
    u["attempts"] = u.get("attempts", 0) + 1
    u["processed_at"] = now()
    if oc != "OK":
        u["outcome"] = "NR-clone"
        u["error"] = err
        u["retry_pending"] = not retry
        return u, set()
    u.pop("retry_pending", None)
    u.pop("error", None)
    size = du_bytes(dst)
    u["source_mb"] = round(size / 1e6, 1)
    if size > SIZE_CAP:
        shutil.rmtree(dst, ignore_errors=True)
        u["outcome"] = "NP-size"
        return u, set()
    info, hs = eligibility(dst)
    u["eligibility"] = info
    oc = info["outcome"]
    if oc == "OK":
        for k2, h2 in earlier_hashes:
            if hs and h2 and len(hs & h2) / len(hs | h2) >= 0.8:
                oc = "INEL-E3"
                u["duplicate_of"] = k2
                break
    u["outcome"] = oc
    if oc != "OK":
        shutil.rmtree(dst, ignore_errors=True)
        return u, hs
    from swiftfe import platform as plat
    sc = plat.scan(dst)
    u["platform"] = {"build_platform": sc["build_platform"], "apple_imports": sc["apple_imports"],
                     "guarded_apple_imports": sc["guarded_apple_imports"], "has_package_manifest": sc["has_package_manifest"],
                     "manifests": sc["manifests"][:3], "xcode_projects": sc["xcode_projects"][:3]}
    u["levels"] = run_syntax_levels(dst, os.path.join(RUNS_DIR, slug), url, pin, os.path.join(HELPER, "work"))
    # build directories are never created (P1/P2 do not build); scratch removed by run_syntax_levels
    return u, hs


def stratum_rows(rows, stratum):
    return sorted([r for r in rows if r["stratum"] == stratum], key=lambda r: int(r["stratum_rank"]))


def walk_stratum(rows, stratum, state, log):
    srows = stratum_rows(rows, stratum)
    takeall = srows[0]["takeall"] == "1"
    n_h = int(srows[0]["n_h_planned"])
    earlier = []
    ok = 0
    for r in srows:
        key = r["unit_key"]
        u = state["units"].get(key)
        if not takeall and ok >= n_h:
            break
        if u and u.get("outcome") and u.get("walk_done"):
            if u["outcome"] == "OK":
                ok += 1
            if u.get("_hashes"):
                earlier.append((key, set(u["_hashes"])))
            continue
        u, hs = process_unit(r, state, earlier)
        u["walk_done"] = True
        if hs and u.get("outcome") in ("OK", "INEL-E3"):
            earlier.append((key, hs))
            u["_hashes"] = sorted(hs) if u["outcome"] == "OK" else []
        with LOCK:
            state["units"][key] = u
        save_state(state)
        if u["outcome"] == "OK":
            ok += 1
        lv = u.get("levels") or {}
        log(f"{stratum} #{r['stratum_rank']} {u['slug']}: {u['outcome']} "
            f"{(u.get('eligibility') or {}).get('lines_after_e7', '')} lines; P1/P2 {lv.get('outcome', '-')} "
            f"{lv.get('wall_seconds', '')}s sites={lv.get('sites', '')}")
    return stratum, ok, n_h


def cmd_walk(a):
    rows = [r for r in csv.DictReader(open(UNITS_CSV)) if r["language"] == "swift"]
    strata = []
    for r in rows:
        if r["stratum"] not in strata:
            strata.append(r["stratum"])
    if a.strata:
        strata = [s for s in strata if s in a.strata]
    os.makedirs(UNITS_DIR, exist_ok=True)
    os.makedirs(RUNS_DIR, exist_ok=True)
    os.makedirs(HELPER, exist_ok=True)
    state = load_state()
    logf = open(os.path.join(HELPER, "walk.log"), "a")

    def log(msg):
        with LOCK:
            line = f"{now()} {msg}"
            print(line, flush=True)
            logf.write(line + "\n")
            logf.flush()
    # largest strata first so that they do not finish last
    order = sorted(strata, key=lambda s: -int(stratum_rows(rows, s)[0]["n_h_planned"]))
    with cf.ThreadPoolExecutor(max_workers=a.jobs) as ex:
        futs = [ex.submit(walk_stratum, rows, s, state, log) for s in order]
        for f in cf.as_completed(futs):
            s, ok, n_h = f.result()
            log(f"stratum {s}: {ok} eligible of {n_h} planned")
    save_state(state)


def cmd_retry(a):
    """Retry every NR-clone unit once; then recompute each stratum's sample (first n_h eligible in rank order)."""
    rows = [r for r in csv.DictReader(open(UNITS_CSV)) if r["language"] == "swift"]
    by_key = {r["unit_key"]: r for r in rows}
    state = load_state()
    todo = [k for k, u in state["units"].items() if u.get("outcome") == "NR-clone" and u.get("retry_pending")]
    print(f"retrying {len(todo)} units", flush=True)
    for k in todo:
        r = by_key[k]
        st_rows = stratum_rows(rows, r["stratum"])
        earlier = [(x["unit_key"], set(state["units"].get(x["unit_key"], {}).get("_hashes") or []))
                   for x in st_rows if int(x["stratum_rank"]) < int(r["stratum_rank"])
                   and state["units"].get(x["unit_key"], {}).get("outcome") == "OK"]
        u, hs = process_unit(r, state, earlier, retry=True)
        u["walk_done"] = True
        u["retried"] = True
        if u.get("outcome") == "OK":
            u["_hashes"] = sorted(hs)
        state["units"][k] = u
        save_state(state)
        print(f"retry {r['stratum']} #{r['stratum_rank']} {u['slug']}: {u['outcome']}", flush=True)
    # recompute the samples
    for s in {r["stratum"] for r in rows}:
        st_rows = stratum_rows(rows, s)
        n_h = int(st_rows[0]["n_h_planned"])
        takeall = st_rows[0]["takeall"] == "1"
        ok = 0
        for x in st_rows:
            u = state["units"].get(x["unit_key"])
            if not u:
                continue
            if u.get("outcome") in ("OK", "SURPLUS"):
                if takeall or ok < n_h:
                    u["outcome"] = "OK"
                    ok += 1
                else:
                    u["outcome"] = "SURPLUS"
    save_state(state)


def cmd_refacts(a):
    """Run P1/P2 again on the stored source checkouts of the eligible units (no fetch), e.g. after a front-end
    change made before the freeze; the walk's outcomes are unchanged."""
    state = load_state()
    keys = [k for k, u in state["units"].items() if u.get("outcome") in ("OK", "SURPLUS")]

    def one(k):
        u = state["units"][k]
        repo = os.path.join(UNITS_DIR, u["slug"])
        if not os.path.isdir(repo):
            return k, None
        return k, run_syntax_levels(repo, os.path.join(RUNS_DIR, u["slug"]), u["url"], u.get("pin"),
                                    os.path.join(HELPER, "work"))
    with cf.ThreadPoolExecutor(max_workers=a.jobs) as ex:
        for k, res in ex.map(one, keys):
            if res is not None:
                with LOCK:
                    state["units"][k]["levels"] = res
                    state["units"][k]["refacts_at"] = now()
                print(f"{state['units'][k]['slug']}: {res['outcome']} {res['wall_seconds']}s sites={res.get('sites')}",
                      flush=True)
    save_state(state)


# ============================================================================ pilot re-run
def cmd_pilot(a):
    src = f"{WORK_ROOT}/pilot-units/swift"
    out = a.out
    os.makedirs(out, exist_ok=True)
    rows = [r for r in csv.DictReader(open(os.path.join(RESEARCH, "pilot", "runs", "swift", "units-status.csv")))]
    summary = []
    for r in rows:
        if r.get("eligibility") != "OK" or r.get("P1_attempted") != "1":
            continue
        slug = r["slug"]
        repo = os.path.join(src, slug)
        if not os.path.isdir(repo):
            summary.append({"slug": slug, "outcome": "missing checkout"})
            continue
        res = run_syntax_levels(repo, os.path.join(out, slug), r["unit_key"], r["head_sha"],
                                os.path.join(HELPER, "work-pilot"))
        res["slug"] = slug
        res["old_P2_candidate_sites"] = r.get("P2_candidate_sites")
        summary.append(res)
        print(f"{slug}: {res['outcome']} {res.get('wall_seconds')}s sites={res.get('sites')} "
              f"(pilot P2 {r.get('P2_candidate_sites')})", flush=True)
    with open(os.path.join(out, "summary.json"), "w") as fh:
        json.dump(summary, fh, indent=1)


# ============================================================================ report
STATUS_COLS = ["language", "stratum", "rank", "unit_key", "slug", "takeall", "outcome", "outcome_note", "pin",
               "pin_source", "source_mb", "swift_files", "swift_lines", "swift_code_lines", "lines_after_e7",
               "vendored_share", "generated_share", "platform", "apple_imports", "guarded_apple_imports",
               "full_arm", "ok_number",
               "P1_outcome", "P1_wall_s", "P1_cpu_s", "P1_peak_mb", "P1_files_seen", "P1_files_analysed",
               "P1_files_failed", "P1_candidate_sites",
               "P2_outcome", "P2_wall_s", "P2_cpu_s", "P2_peak_mb", "P2_files_seen", "P2_files_analysed",
               "P2_files_failed", "P2_candidate_sites",
               "files_size_cap", "files_generated", "files_time_limit", "parse_error_regions", "fetch_s",
               "attempts", "processed_at"]


def cmd_report(a):
    rows = [r for r in csv.DictReader(open(UNITS_CSV)) if r["language"] == "swift"]
    state = load_state()
    os.makedirs(STATUS_DIR, exist_ok=True)
    out = []
    counts = {}
    strata = []
    for r in rows:
        if r["stratum"] not in strata:
            strata.append(r["stratum"])
    for s in strata:
        st_rows = stratum_rows(rows, s)
        n_h = int(st_rows[0]["n_h_planned"])
        c = {"stratum": s, "N_h": int(st_rows[0]["N_h"]), "planned": n_h, "listed": len(st_rows),
             "takeall": st_rows[0]["takeall"] == "1", "processed": 0, "eligible": 0, "surplus": 0,
             "ineligible": {}, "unreachable": 0, "size_capped": 0, "retried": 0, "source_mb": 0.0}
        okn = 0
        for x in st_rows:
            u = state["units"].get(x["unit_key"])
            if not u or not u.get("outcome"):
                continue
            c["processed"] += 1
            oc = u["outcome"]
            if oc == "OK":
                c["eligible"] += 1
                okn += 1
                c["source_mb"] += u.get("source_mb") or 0
            elif oc == "SURPLUS":
                c["surplus"] += 1
            elif oc.startswith("INEL"):
                c["ineligible"][oc] = c["ineligible"].get(oc, 0) + 1
            elif oc == "NR-clone":
                c["unreachable"] += 1
            elif oc == "NP-size":
                c["size_capped"] += 1
            if u.get("retried"):
                c["retried"] += 1
            el = u.get("eligibility") or {}
            lv = u.get("levels") or {}
            pf = u.get("platform") or {}
            full_arm = ""
            if oc == "OK":
                if x["takeall"] == "1":
                    full_arm = x["full_arm_provisional"]
                else:
                    slot_row = next((y for y in st_rows if int(y["stratum_rank"]) == okn), None)
                    full_arm = slot_row["full_arm_slot_selected"] if slot_row else ""
            note = u.get("error") or (f"duplicate of {u['duplicate_of']}" if u.get("duplicate_of") else "")
            rec = {"language": "swift", "stratum": s, "rank": x["stratum_rank"], "unit_key": x["unit_key"],
                   "slug": u.get("slug"), "takeall": x["takeall"], "outcome": oc, "outcome_note": (note or "")[:200],
                   "pin": u.get("pin") or "", "pin_source": u.get("pin_source") or "",
                   "source_mb": u.get("source_mb", ""), "swift_files": el.get("files", ""),
                   "swift_lines": el.get("lines", ""), "swift_code_lines": el.get("code_lines", ""),
                   "lines_after_e7": el.get("lines_after_e7", ""), "vendored_share": el.get("vendored_share", ""),
                   "generated_share": el.get("generated_share", ""), "platform": pf.get("build_platform", ""),
                   "apple_imports": " ".join(pf.get("apple_imports", [])[:12]),
                   "guarded_apple_imports": " ".join(pf.get("guarded_apple_imports", [])[:12]),
                   "full_arm": full_arm, "ok_number": okn if oc == "OK" else "",
                   "files_size_cap": lv.get("files_size_cap", ""), "files_generated": lv.get("files_generated", ""),
                   "files_time_limit": lv.get("files_time_limit", ""),
                   "parse_error_regions": lv.get("parse_error_regions", ""), "fetch_s": u.get("fetch_seconds", ""),
                   "attempts": u.get("attempts", ""), "processed_at": u.get("processed_at", "")}
            for L in ("P1", "P2"):
                if lv:
                    rec[f"{L}_outcome"] = lv.get("outcome")
                    rec[f"{L}_wall_s"] = lv.get("wall_seconds")
                    rec[f"{L}_cpu_s"] = lv.get("cpu_seconds")
                    rec[f"{L}_peak_mb"] = lv.get("peak_memory_mb")
                    rec[f"{L}_files_seen"] = lv.get("files_seen")
                    rec[f"{L}_files_analysed"] = lv.get("files_analysed")
                    rec[f"{L}_files_failed"] = lv.get("files_failed")
                    rec[f"{L}_candidate_sites"] = lv.get("sites_p1") if L == "P1" else lv.get("sites")
            out.append(rec)
        c["source_mb"] = round(c["source_mb"], 1)
        counts[s] = c
    with open(os.path.join(STATUS_DIR, "units-status.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=STATUS_COLS, extrasaction="ignore")
        w.writeheader()
        for rec in out:
            w.writerow(rec)
    with open(os.path.join(HELPER, "walk-counts.json"), "w") as fh:
        json.dump(counts, fh, indent=1)
    print(json.dumps(counts, indent=1))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    w = sub.add_parser("walk")
    w.add_argument("--strata", nargs="*")
    w.add_argument("--jobs", type=int, default=4)
    sub.add_parser("retry")
    rf = sub.add_parser("refacts")
    rf.add_argument("--jobs", type=int, default=3)
    sub.add_parser("report")
    p = sub.add_parser("pilot")
    p.add_argument("--out", default=f"{WORK_ROOT}/pilot-runs-v2/swift")
    a = ap.parse_args()
    {"walk": cmd_walk, "retry": cmd_retry, "report": cmd_report, "pilot": cmd_pilot, "refacts": cmd_refacts}[a.cmd](a)


if __name__ == "__main__":
    main()
