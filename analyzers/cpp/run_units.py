"""Main-study walk for C++ (main-study/sampling-plan.md 4.3; pilot/run-protocol.md 1-2 with the v2 language rule).

  <venv>/bin/python -I analyzers/cpp/run_units.py walk      # checkout + eligibility, stratum by stratum, rank order
  <venv>/bin/python -I analyzers/cpp/run_units.py analyze   # P1 and P2 facts for every selected eligible unit
  <venv>/bin/python -I analyzers/cpp/run_units.py status    # main-study/runs/cpp/units-status.csv and summary.json
  <venv>/bin/python -I analyzers/cpp/run_units.py all

Walk rules (from the coordinator's brief and the plan):
* strata are read from main-study/units.csv (language cpp), rows in `stratum_rank` order;
* take-all, supplementary and check strata are processed whole (every listed row, no replacement);
* every other stratum is walked until `n_h_planned` units are eligible and checked out; ineligible
  (INEL-E12, INEL-E4, INEL-E3), unreachable (NR-clone) and size-capped (NP-size: source above 300 MiB)
  units are recorded and replaced by the next rank;
* a URL that fails is retried once at the end, then recorded as unreachable; a retried unit that turns
  out eligible takes its place in rank order (a later replacement then becomes SURPLUS: kept, flagged);
* checkout: `git fetch --depth 1` of the pinned commit (provisional pin; rows without a pin get the
  remote HEAD at walk time), no submodules, then the .git directory is removed (source only);
* eligibility (run-protocol section 2, in this order): E12 no C++ file by R-LANG (v2: extension table and
  the .h rule); E7 lines of vendored or generated files (codebook v2 R-CTX-VENDOR / R-CTX-GEN, path and
  head-comment rules) are not counted; E4 at least 300 non-blank C++ lines remain; E3 Jaccard similarity
  of normalised content hashes >= 0.8 with an eligible unit earlier in walk order (strata in file order,
  then rank). E1 is not tested (no host API);
* checkouts of ineligible and size-capped units are deleted (disk), eligible ones kept.

State per unit: /home/user/research-work/main-cpp/state/<slug>.json (resumable).
"""
import argparse
import concurrent.futures as cf
import csv
import datetime as dt
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)

from cppfe import filectx as FC  # noqa: E402

UNITS_CSV = os.path.join(ROOT, "main-study", "units.csv")
WORK = "/home/user/research-work/main-cpp"
STATE = os.path.join(WORK, "state")
UNITS_DIR = "/home/user/research-work/main-units/cpp"
RUNS_DIR = "/home/user/research-work/main-runs/cpp"
OUT_DIR = os.path.join(ROOT, "main-study", "runs", "cpp")
SIZE_CAP = 300 * 2 ** 20          # source bytes after .git removal
TRANSFER_CAP = 900 * 2 ** 20      # abort a fetch whose .git grows beyond 3 x the cap
L_MIN = 300
E3_MIN = 0.8
MIN_FREE = 6 * 2 ** 30            # stop fetching when the disk has less free space than this
LOCK = threading.Lock()
STRATUM_ORDER = ["TA", "R", "D", "A", "H1", "H2", "U", "CHK"]


def log(*a):
    msg = dt.datetime.now(dt.timezone.utc).strftime("%H:%M:%S ") + " ".join(str(x) for x in a)
    with LOCK:
        print(msg, flush=True)
        with open(os.path.join(WORK, "walk.log"), "a") as f:
            f.write(msg + "\n")


# ------------------------------------------------------------------ units
def slug_of(url):
    parts = [p for p in url.rstrip("/").split("/") if p]
    return f"{parts[-2]}__{parts[-1]}".lower().removesuffix(".git")


def load_units():
    rows = [r for r in csv.DictReader(open(UNITS_CSV)) if r["language"] == "cpp"]
    seen = {}
    for r in rows:
        s = slug_of(r["repository_url"])
        if s in seen and seen[s] != r["repository_url"]:
            s = r["repository_url"].split("/")[2].split(".")[0] + "__" + s
        seen[s] = r["repository_url"]
        r["slug"] = s
        r["rank"] = int(r["stratum_rank"])
        r["n_h"] = int(r["n_h_planned"])
        r["whole"] = r["takeall"] == "1" or r["supplementary"] == "1" or r["check_stratum"] == "1"
    strata = {}
    for r in rows:
        strata.setdefault(r["stratum"], []).append(r)
    for v in strata.values():
        v.sort(key=lambda r: r["rank"])
    order = sorted(strata, key=lambda s: (STRATUM_ORDER.index(s.split("|")[0]) if s.split("|")[0] in STRATUM_ORDER
                                          else 99, s))
    return [(s, strata[s]) for s in order]


def state_path(slug):
    return os.path.join(STATE, slug + ".json")


def get_state(slug):
    p = state_path(slug)
    if os.path.exists(p):
        return json.load(open(p))
    return None


def put_state(slug, st):
    tmp = state_path(slug) + ".tmp"
    with open(tmp, "w") as f:
        json.dump(st, f, indent=1)
    os.replace(tmp, state_path(slug))


# ------------------------------------------------------------------ git (fetching only)
def git(args, cwd=None, timeout=1800, watch=None):
    env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1", GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="true")
    p = subprocess.Popen(["git"] + args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
    t0 = time.time()
    while True:
        try:
            out, err = p.communicate(timeout=5)
            break
        except subprocess.TimeoutExpired:
            if time.time() - t0 > timeout:
                p.kill()
                p.communicate()
                return -1, "", "timeout"
            if watch and dir_bytes(watch) > TRANSFER_CAP:
                p.kill()
                p.communicate()
                return -2, "", "transfer above cap"
    return p.returncode, out, (err or "").strip().splitlines()[-1] if err and err.strip() else ""


def dir_bytes(d):
    tot = 0
    for dp, dn, fn in os.walk(d):
        for f in fn:
            try:
                tot += os.lstat(os.path.join(dp, f)).st_size
            except OSError:
                pass
    return tot


def resolve_head(url):
    rc, out, err = git(["ls-remote", url, "HEAD"], timeout=120)
    if rc == 0 and out.strip():
        return out.split()[0], ""
    return None, err or "ls-remote returned nothing"


def fetch(url, pin, dest):
    """Shallow fetch of `pin` into dest; .git removed afterwards. Returns (ok, commit, note, error)."""
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest)
    note = ""
    rc, _, err = git(["init", "-q"], cwd=dest, timeout=60)
    if rc != 0:
        return False, None, note, "git init: " + err
    git(["remote", "add", "origin", url], cwd=dest, timeout=60)
    rc, _, err = git(["fetch", "-q", "--depth", "1", "--no-tags", "origin", pin], cwd=dest,
                     watch=os.path.join(dest, ".git"))
    commit = pin
    if rc == -2:
        return False, None, note, "SIZE"
    if rc != 0:
        # pinned commit not fetchable by id (moved, or the server refuses unadvertised objects): default branch
        e1 = err
        head, e2 = resolve_head(url)
        if head is None:
            return False, None, note, f"fetch pin: {e1}; ls-remote: {e2}"
        rc, _, err = git(["fetch", "-q", "--depth", "1", "--no-tags", "origin", head], cwd=dest,
                         watch=os.path.join(dest, ".git"))
        if rc == -2:
            return False, None, note, "SIZE"
        if rc != 0:
            return False, None, note, f"fetch pin: {e1}; fetch HEAD: {err}"
        commit = head
        note = f"pinned commit {pin[:12]} not fetchable ({e1}); remote HEAD {head[:12]} used"
    rc, _, err = git(["-c", "advice.detachedHead=false", "checkout", "-q", "FETCH_HEAD"], cwd=dest, timeout=1800)
    if rc != 0:
        return False, None, note, "checkout: " + err
    shutil.rmtree(os.path.join(dest, ".git"), ignore_errors=True)
    return True, commit, note, ""


# ------------------------------------------------------------------ eligibility screen
def norm_hash(data):
    t = re.sub(rb"/\*.*?\*/", b"", data, flags=re.S)
    t = re.sub(rb"//[^\n]*", b"", t)
    t = re.sub(rb"\s+", b"", t)
    return hashlib.sha256(t).hexdigest()[:20]


def screen(co):
    files = FC.list_candidate_files(co)
    has_c = FC.repo_has_c_files(files)
    subs = submodule_paths(co)
    out = {"files": 0, "lines": 0, "code_lines": 0, "vendored_lines": 0, "generated_lines": 0, "hashes": [],
           "repo_has_c_files": has_c, "lang_files": {}, "h_as_c": 0, "files_over_1mb": 0}
    hashes = set()
    for rel in files:
        full = os.path.join(co, rel)
        try:
            if os.path.getsize(full) > 64 * 2 ** 20:
                out["lang_files"]["skipped_huge"] = out["lang_files"].get("skipped_huge", 0) + 1
                continue
            data = open(full, "rb").read()
        except OSError:
            continue
        lang, basis = FC.language_of(rel, data if rel.lower().endswith(".h") else None, has_c)
        out["lang_files"][lang] = out["lang_files"].get(lang, 0) + 1
        if lang != "cpp":
            if rel.lower().endswith(".h"):
                out["h_as_c"] += 1
            continue
        ctx = FC.file_context(rel, data, has_c, FC_in_sub(rel, subs))
        n = ctx["nonblank_lines"]
        out["files"] += 1
        out["lines"] += n
        out["code_lines"] += len(ctx["code_lines"])
        if len(data) > 2 ** 20:
            out["files_over_1mb"] += 1
        if ctx["vendored"]:
            out["vendored_lines"] += n
        elif ctx["generated"]:
            out["generated_lines"] += n
        else:
            hashes.add(norm_hash(data))
    out["kept_lines"] = out["lines"] - out["vendored_lines"] - out["generated_lines"]
    out["hashes"] = sorted(hashes)
    return out


def submodule_paths(repo):
    p = os.path.join(repo, ".gitmodules")
    res = []
    if os.path.exists(p):
        for line in open(p, errors="replace"):
            m = re.match(r"\s*path\s*=\s*(.+?)\s*$", line)
            if m:
                res.append(m.group(1).strip().rstrip("/"))
    return res


def FC_in_sub(rel, subs):
    return any(rel == s or rel.startswith(s + "/") for s in subs)


def jaccard(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if (a or b) else 0.0


# ------------------------------------------------------------------ one unit
def process_unit(r, retry=False):
    """Checkout and screen one unit; writes and returns its state."""
    slug = r["slug"]
    st = get_state(slug) or {}
    if st.get("outcome") and not (retry and st["outcome"] == "NR-clone" and not st.get("retried")):
        return st
    while shutil.disk_usage(WORK).free < MIN_FREE:
        log("disk low, waiting", slug)
        time.sleep(120)
    t0 = time.time()
    st.update({"slug": slug, "unit_key": r["unit_key"], "url": r["repository_url"], "stratum": r["stratum"],
               "rank": r["rank"], "time_start": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")})
    if retry:
        st["retried"] = True
        st["first_error"] = st.get("error")
    pin = r["provisional_pin"] or None
    st["pin_basis"] = "provisional" if pin else "remote HEAD at walk time"
    dest = os.path.join(UNITS_DIR, slug)
    if not pin:
        pin, err = resolve_head(r["repository_url"])
        if not pin:
            st.update({"outcome": "NR-clone", "error": "no pin and remote HEAD not resolvable: " + err,
                       "fetch_seconds": round(time.time() - t0, 1)})
            put_state(slug, st)
            log(slug, r["stratum"], r["rank"], st["outcome"], st["error"][:120])
            return st
    st["pin_requested"] = pin
    ok, commit, note, err = fetch(r["repository_url"], pin, dest)
    st["fetch_seconds"] = round(time.time() - t0, 1)
    if not ok:
        shutil.rmtree(dest, ignore_errors=True)
        if err == "SIZE":
            st.update({"outcome": "NP-size", "error": "fetch transfer above 900 MiB (3 x the 300 MiB source cap)"})
        else:
            st.update({"outcome": "NR-clone", "error": err})
        put_state(slug, st)
        log(slug, r["stratum"], r["rank"], st["outcome"], err[:120])
        return st
    st["pin"] = commit
    st["pin_note"] = note
    size = dir_bytes(dest)
    st["source_bytes"] = size
    if size > SIZE_CAP:
        shutil.rmtree(dest, ignore_errors=True)
        st.update({"outcome": "NP-size", "error": f"source {size / 2**20:.0f} MiB above the 300 MiB cap"})
        put_state(slug, st)
        log(slug, r["stratum"], r["rank"], st["outcome"], st["error"])
        return st
    s = screen(dest)
    st["screen"] = {k: v for k, v in s.items() if k != "hashes"}
    st["hashes"] = s["hashes"]
    if s["files"] == 0:
        st["outcome"] = "INEL-E12"
    elif s["kept_lines"] < L_MIN:
        st["outcome"] = "INEL-E4"
    else:
        st["outcome"] = "SCREENED"          # E3 is decided in walk order afterwards
    if st["outcome"] != "SCREENED":
        shutil.rmtree(dest, ignore_errors=True)
        st["checkout_deleted"] = True
    st["screen_seconds"] = round(time.time() - t0 - st["fetch_seconds"], 1)
    put_state(slug, st)
    log(slug, r["stratum"], r["rank"], st["outcome"], f"{size / 2**20:.1f} MiB", f"{s['lines']} lines",
        f"kept {s['kept_lines']}")
    return st


def e3_pass(strata):
    """E3 in walk order over every screened unit; returns the slugs whose outcome changed."""
    earlier = []
    changed = []
    for _, rows in strata:
        for r in rows:
            st = get_state(r["slug"])
            if not st or st.get("outcome") not in ("SCREENED", "OK", "INEL-E3"):
                continue
            best, who = 0.0, None
            for (s2, h2) in earlier:
                j = jaccard(st.get("hashes", []), h2)
                if j > best:
                    best, who = j, s2
            new = "INEL-E3" if best >= E3_MIN else "OK"
            st["e3_max_jaccard"] = round(best, 3)
            st["e3_with"] = who
            if st["outcome"] != new:
                changed.append(r["slug"])
                st["outcome"] = new
                if new == "INEL-E3":
                    shutil.rmtree(os.path.join(UNITS_DIR, r["slug"]), ignore_errors=True)
                    st["checkout_deleted"] = True
            put_state(r["slug"], st)
            if new == "OK":
                earlier.append((r["slug"], st.get("hashes", [])))
    return changed


def walk_stratum(name, rows, retry=False):
    n_h = rows[0]["n_h"]
    whole = rows[0]["whole"]
    for r in rows:
        if not whole:
            ok = sum(1 for x in rows if (get_state(x["slug"]) or {}).get("outcome") in ("SCREENED", "OK"))
            if ok >= n_h:
                break
        process_unit(r, retry=False)
    return name


def walk(a):
    os.makedirs(STATE, exist_ok=True)
    os.makedirs(UNITS_DIR, exist_ok=True)
    strata = load_units()
    if a.strata:
        want = set(a.strata.split(","))
        strata = [(s, rows) for s, rows in strata if s in want]
    for it in range(6):
        with cf.ThreadPoolExecutor(max_workers=a.jobs) as ex:
            list(ex.map(lambda sr: walk_stratum(*sr), strata))
        changed = e3_pass(load_units())
        log("pass", it, "E3 changes:", changed)
        if not changed:
            break
    # retry every failed URL once, at the end
    failed = [r for _, rows in strata for r in rows
              if (get_state(r["slug"]) or {}).get("outcome") == "NR-clone" and not get_state(r["slug"]).get("retried")]
    log("retrying", len(failed), "unreachable units")
    with cf.ThreadPoolExecutor(max_workers=a.jobs) as ex:
        list(ex.map(lambda r: process_unit(r, retry=True), failed))
    for it in range(6):
        changed = e3_pass(load_units())
        short = False
        for s, rows in strata:
            if rows[0]["whole"]:
                continue
            ok = sum(1 for x in rows if (get_state(x["slug"]) or {}).get("outcome") in ("OK", "SCREENED"))
            if ok < rows[0]["n_h"]:
                short = True
        if not changed and not short:
            break
        with cf.ThreadPoolExecutor(max_workers=a.jobs) as ex:
            list(ex.map(lambda sr: walk_stratum(*sr), strata))
    mark_selection(load_units())


def mark_selection(strata):
    """In walked strata the first n_h eligible units in rank order are selected; later eligible ones are
    SURPLUS (possible only after a successful retry). Whole strata: every eligible unit is selected."""
    for s, rows in strata:
        n_h, whole = rows[0]["n_h"], rows[0]["whole"]
        k = 0
        for r in rows:
            st = get_state(r["slug"])
            if not st:
                continue
            if st.get("outcome") in ("OK", "SURPLUS"):
                k += 1
                sel = whole or k <= n_h
                st["selected"] = sel
                st["outcome"] = "OK" if sel else "SURPLUS"
            else:
                st["selected"] = False
            put_state(r["slug"], st)


# ------------------------------------------------------------------ analysis (P1 and P2)
def analyze(a):
    strata = load_units()
    todo = []
    for s_, rows in strata:
        for r in rows:
            st = get_state(r["slug"])
            if st and st.get("outcome") == "OK" and st.get("selected"):
                todo.append((r, st, os.path.join(UNITS_DIR, r["slug"])))
    run_p1p2(todo, RUNS_DIR, a)


# ------------------------------------------------------------------ status
COLS = ["stratum", "stratum_rank", "unit_key", "slug", "takeall", "supplementary", "check_stratum", "pilot_overlap",
        "full_arm_slot_selected", "outcome", "selected", "pin", "pin_basis", "pin_note", "error", "retried",
        "source_mib", "cpp_files", "cpp_lines", "cpp_code_lines", "kept_lines", "vendored_line_share",
        "generated_line_share", "repo_has_c_files", "h_files_as_c", "files_over_1mb", "e3_max_jaccard", "e3_with"]
for _L in ("P1", "P2"):
    COLS += [f"{_L}_outcome", f"{_L}_wall_s", f"{_L}_cpu_s", f"{_L}_peak_mb", f"{_L}_files_seen",
             f"{_L}_files_analysed", f"{_L}_files_not_analysed", f"{_L}_candidate_sites", f"{_L}_first_error"]


def status(a):
    os.makedirs(OUT_DIR, exist_ok=True)
    strata = load_units()
    out = []
    summ = {}
    for s, rows in strata:
        S = summ.setdefault(s, {"n_h_planned": rows[0]["n_h"], "whole": rows[0]["whole"], "listed": len(rows),
                                "walked": 0, "eligible_selected": 0, "surplus": 0, "INEL-E12": 0, "INEL-E4": 0,
                                "INEL-E3": 0, "NR-clone": 0, "NP-size": 0, "pending": 0, "source_mib": 0.0,
                                "first_rank_not_walked": None})
        for r in rows:
            st = get_state(r["slug"])
            if not st or not st.get("outcome"):
                if S["first_rank_not_walked"] is None:
                    S["first_rank_not_walked"] = r["rank"]
                continue
            S["walked"] += 1
            o = st["outcome"]
            if o == "OK":
                S["eligible_selected"] += 1
                S["source_mib"] += st.get("source_bytes", 0) / 2 ** 20
            elif o == "SURPLUS":
                S["surplus"] += 1
            elif o in S:
                S[o] += 1
            else:
                S["pending"] += 1
            sc = st.get("screen") or {}
            lines = sc.get("lines") or 0
            row = {"stratum": s, "stratum_rank": r["rank"], "unit_key": r["unit_key"], "slug": r["slug"],
                   "takeall": r["takeall"], "supplementary": r["supplementary"], "check_stratum": r["check_stratum"],
                   "pilot_overlap": r["pilot_overlap"], "full_arm_slot_selected": r["full_arm_slot_selected"],
                   "outcome": o, "selected": int(bool(st.get("selected"))), "pin": st.get("pin", ""),
                   "pin_basis": st.get("pin_basis", ""), "pin_note": st.get("pin_note", ""),
                   "error": (st.get("error") or "")[:200], "retried": int(bool(st.get("retried"))),
                   "source_mib": round(st.get("source_bytes", 0) / 2 ** 20, 1) if st.get("source_bytes") else "",
                   "cpp_files": sc.get("files", ""), "cpp_lines": sc.get("lines", ""),
                   "cpp_code_lines": sc.get("code_lines", ""), "kept_lines": sc.get("kept_lines", ""),
                   "vendored_line_share": f"{sc['vendored_lines'] / lines:.3f}" if lines else "",
                   "generated_line_share": f"{sc['generated_lines'] / lines:.3f}" if lines else "",
                   "repo_has_c_files": int(bool(sc.get("repo_has_c_files"))) if sc else "",
                   "h_files_as_c": sc.get("h_as_c", ""), "files_over_1mb": sc.get("files_over_1mb", ""),
                   "e3_max_jaccard": st.get("e3_max_jaccard", ""), "e3_with": st.get("e3_with") or ""}
            for L in ("P1", "P2"):
                mp = os.path.join(RUNS_DIR, r["slug"], L, "run.json")
                if os.path.exists(mp):
                    m = json.load(open(mp))
                    row.update({f"{L}_outcome": m.get("outcome", "ok" if not m.get("error") else "error"),
                                f"{L}_wall_s": m.get("wall_seconds"), f"{L}_cpu_s": m.get("cpu_seconds"),
                                f"{L}_peak_mb": m.get("peak_memory_mb"), f"{L}_files_seen": m.get("files_seen"),
                                f"{L}_files_analysed": m.get("files_analysed"),
                                f"{L}_files_not_analysed": m.get("files_not_analysed"),
                                f"{L}_candidate_sites": m.get("candidate_facts"),
                                f"{L}_first_error": (m.get("error") or (m.get("front_end_errors_sample") or [""])[0]
                                                     or "")[:160]})
            out.append(row)
    with open(os.path.join(OUT_DIR, "units-status.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, extrasaction="ignore")
        w.writeheader()
        for row in out:
            w.writerow(row)
    for S in summ.values():
        S["source_mib"] = round(S["source_mib"], 1)
    json.dump(summ, open(os.path.join(OUT_DIR, "summary.json"), "w"), indent=1)
    print(json.dumps(summ, indent=1))


def pilot(a):
    """In-sample check: P1 and P2 (repaired front end) on the eligible pilot checkouts, pilot layout
    (/home/user/research-work/pilot-runs-v2/cpp/<slug>/<LEVEL>/facts.jsonl.gz, run.json)."""
    rows = list(csv.DictReader(open(os.path.join(ROOT, "pilot", "runs", "cpp", "units-status.csv"))))
    todo = []
    for r in rows:
        if r.get("eligibility") != "OK":
            continue
        co = os.path.join(a.pilot_units, r["slug"])
        if os.path.isdir(co):
            todo.append(({"slug": r["slug"], "unit_key": r["unit_key"], "stratum": r.get("frame_domain", ""),
                          "rank": 0}, {"pin": r["head_sha"]}, co))
    run_p1p2(todo, a.pilot_out, a)


def run_p1p2(todo, out_root, a):
    py = os.path.join(os.environ.get("CPPFE_VENV", "/home/user/research-work/analyzers-cpp/venv"), "bin", "python")
    if not os.path.exists(py):
        py = sys.executable

    def one(item):
        r, st, co = item
        slug = r["slug"]
        done = all(os.path.exists(os.path.join(out_root, slug, L, "run.json")) for L in ("P1", "P2"))
        if done and not a.force:
            return
        work = os.path.join(WORK, "awork", slug)
        shutil.rmtree(work, ignore_errors=True)
        os.makedirs(work)
        cmd = [py, "-I", os.path.join(HERE, "cppfe", "run.py"), "--level", "P1", "--also-level", "P2",
               "--repo", co, "--repo-id", r["unit_key"], "--commit", st["pin"],
               "--out", os.path.join(work, "unused.jsonl"), "--run-meta", os.path.join(work, "run.P1.json"),
               "--work", work, "--facts-only", "--time-limit", str(a.time_limit)]
        t0 = time.time()
        try:
            subprocess.run(cmd, timeout=a.time_limit + 60, capture_output=True)
            hard = False
        except subprocess.TimeoutExpired:
            hard = True
        for L in ("P1", "P2"):
            d = os.path.join(out_root, slug, L)
            os.makedirs(d, exist_ok=True)
            mp = os.path.join(work, f"run.{L}.json")
            meta = json.load(open(mp)) if os.path.exists(mp) and not hard else {
                "level": L, "error": "analyzer killed at the hard time limit" if hard else "analyzer did not finish",
                "outcome": "timeout" if hard else "error", "wall_seconds": round(time.time() - t0, 1)}
            fp = os.path.join(work, f"facts.{L}.jsonl")
            if os.path.exists(fp) and not hard:
                with open(fp, "rb") as fi, gzip.open(os.path.join(d, "facts.jsonl.gz"), "wb") as fo:
                    shutil.copyfileobj(fi, fo)
                meta["facts_sha256"] = hashlib.sha256(open(fp, "rb").read()).hexdigest()
            meta.update({"unit_key": r["unit_key"], "stratum": r["stratum"], "stratum_rank": r["rank"],
                         "work_dir": "(deleted)"})
            with open(os.path.join(d, "run.json"), "w") as f:
                json.dump(meta, f, indent=2)
        shutil.rmtree(work, ignore_errors=True)
        log("analysed", slug, f"{time.time() - t0:.0f}s", "(hard kill)" if hard else "")

    with cf.ThreadPoolExecutor(max_workers=a.jobs) as ex:
        list(ex.map(one, todo))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["walk", "analyze", "status", "all", "pilot"])
    ap.add_argument("--pilot-units", default="/home/user/research-work/pilot-units/cpp")
    ap.add_argument("--pilot-out", default="/home/user/research-work/pilot-runs-v2/cpp")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--strata", default=None, help="comma-separated strata (default: all C++ strata)")
    ap.add_argument("--time-limit", type=int, default=300, help="seconds for P1 and P2 together per unit")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    os.makedirs(WORK, exist_ok=True)
    if a.cmd in ("walk", "all"):
        walk(a)
    if a.cmd in ("analyze", "all"):
        a.jobs = min(a.jobs, 2)
        analyze(a)
    if a.cmd in ("status", "all"):
        status(a)
    if a.cmd == "pilot":
        a.jobs = min(a.jobs, 2)
        pilot(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
