#!/usr/bin/env python3
"""Main-study walk for Julia (main-study/sampling-plan.md section 4.3, main-study/sample/README.md "Walk").

    analyzers/julia/run_units.py [--jobs 3] [--strata 'R|T1' ...] [--status-only]

For every Julia stratum of main-study/units.csv, units are processed in `stratum_rank` order until the planned number
`n_h_planned` are eligible and checked out (take-all strata, and strata listed whole, are processed whole):

1. pin: the provisional pin of units.csv, or (rows the URL check did not reach) the remote HEAD (`git ls-remote`);
2. fetch at the pin (`git init`, `git fetch --depth 1 <url> <sha>`, checkout of FETCH_HEAD; submodules are not fetched)
   into /home/user/research-work/main-units/julia/<slug>/, then the .git directory is removed (source only);
   a unit whose source exceeds 300 MB is recorded `NR-size`, its source deleted, and replaced;
3. eligibility, pilot/run-protocol.md section 2 in order: E12 (no .jl file), E7 (vendored and generated lines excluded,
   detector: the shared engine's context rules R-CTX-VENDOR / R-CTX-GEN on path and head comments), E4 (at least 300
   lines of Julia after E7), E3 (near-duplicate, Jaccard >= 0.8 of normalised file-content hashes, of an eligible unit
   processed earlier in this walk); E1 is not tested;
4. eligible units: P1 and P2 from one syntax pass (analyze --level P2 --p1-out), facts and run.json in
   /home/user/research-work/main-runs/julia/<slug>/<LEVEL>/ (facts.jsonl.gz, run.json); the engine is run centrally;
5. ineligible (INEL-Ek), size-capped (NR-size) and unreachable units are replaced by the next rank; a fetch that fails is
   retried once after the walk; if it fails again the unit is `NR-clone` (E10: two failures, the second at the end).

Outputs: main-study/runs/julia/units-status.csv and the state file /home/user/research-work/main-runs/julia/_state.json.
Batches never overshoot: a stratum that needs k more units processes at most its next k ranks at once.
Run with the analyzer's venv Python (re-executed automatically).
"""
import argparse
import concurrent.futures as cf
import csv
import datetime
import gzip
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
VENV_PYTHON = os.environ.get("JULIA_ANALYZER_PYTHON", "/home/user/research-work/analyzers-julia/venv/bin/python")
try:
    import tree_sitter  # noqa: F401
except ImportError:
    if os.path.exists(VENV_PYTHON) and os.path.abspath(sys.executable) != os.path.abspath(VENV_PYTHON):
        os.execv(VENV_PYTHON, [VENV_PYTHON, os.path.abspath(__file__)] + sys.argv[1:])
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
COMMON = os.path.join(ROOT, "analyzers", "common")
UNITS = os.path.join(ROOT, "main-study", "units.csv")
SLOTS = os.path.join(ROOT, "main-study", "sample", "full-arm-slots.csv")
STATUS_DIR = os.path.join(ROOT, "main-study", "runs", "julia")
CO = "/home/user/research-work/main-units/julia"
OUT = "/home/user/research-work/main-runs/julia"
WORK = "/home/user/research-work/main-julia/work/walk"
STATE = os.path.join(OUT, "_state.json")
SIZE_CAP = 300 * 1024 * 1024
FETCH_TIMEOUT = 1800
sys.path.insert(0, COMMON)
sys.path.insert(0, HERE)
LOCK = threading.Lock()


# ------------------------------------------------------------------ helpers
def slug_of(url):
    u = url.rstrip("/")
    if u.endswith(".git"):
        u = u[:-4]
    parts = u.split("/")
    host = parts[2]
    if host in ("github.com", "gitlab.com") or len(parts) >= 5 and "datasets" not in parts:
        return "__".join(parts[-2:]).lower()
    return (host + "__" + parts[-1]).lower()


def git(args, cwd=None, timeout=FETCH_TIMEOUT):
    env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1", GIT_TERMINAL_PROMPT="0")
    try:
        r = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)
        return r.returncode, (r.stdout + r.stderr)
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def dir_size(d):
    tot = 0
    for dp, dns, fns in os.walk(d):
        for f in fns:
            p = os.path.join(dp, f)
            try:
                if not os.path.islink(p):
                    tot += os.path.getsize(p)
            except OSError:
                pass
    return tot


def load_state():
    return json.load(open(STATE)) if os.path.exists(STATE) else {}


def save_state(st):
    os.makedirs(OUT, exist_ok=True)
    with LOCK:
        tmp = STATE + ".tmp"
        with open(tmp, "w") as f:
            json.dump(st, f, indent=1)
        os.replace(tmp, STATE)


def units():
    rows = [r for r in csv.DictReader(open(UNITS)) if r["language"] == "julia"]
    by = {}
    for r in rows:
        r["slug"] = slug_of(r["repository_url"])
        by.setdefault(r["stratum"], []).append(r)
    for k in by:
        by[k].sort(key=lambda r: int(r["stratum_rank"]))
    return by


# ------------------------------------------------------------------ 1-2. pin and fetch
def resolve_pin(r):
    if r["provisional_pin"]:
        return r["provisional_pin"], "units.csv"
    code, out = git(["ls-remote", r["repository_url"], "HEAD"], timeout=300)
    if code == 0:
        m = re.match(r"^([0-9a-f]{40})\s+HEAD", out.strip())
        if m:
            return m.group(1), "ls-remote HEAD (walk time)"
    return None, (out or "").strip().splitlines()[-1][:300] if out.strip() else "ls-remote failed"


def fetch(r, s):
    d = os.path.join(CO, r["slug"])
    pin_file = d + ".pin"
    pin, src = resolve_pin(r)
    s["pin_source"] = src
    if pin is None:
        return False, f"no pin: {src}"
    s["pin"] = pin
    if os.path.isdir(d) and os.path.exists(pin_file) and open(pin_file).read().strip() == pin:
        return True, "reused"
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    code, out = git(["init", "-q"], cwd=d)
    if code == 0:
        code, out = git(["fetch", "-q", "--depth", "1", "--no-recurse-submodules", r["repository_url"], pin], cwd=d)
    if code == 0:
        code, out = git(["-c", "advice.detachedHead=false", "checkout", "-q", "FETCH_HEAD"], cwd=d)
    if code == 0:
        code2, head = git(["rev-parse", "HEAD"], cwd=d)
        if head.strip() != pin:
            code, out = 1, f"HEAD {head.strip()} != pin {pin}"
    shutil.rmtree(os.path.join(d, ".git"), ignore_errors=True)
    if code != 0:
        shutil.rmtree(d, ignore_errors=True)
        lines = [l for l in (out or "").strip().splitlines() if l.strip()]
        return False, (lines[-1][:300] if lines else "fetch failed")
    with open(pin_file, "w") as f:
        f.write(pin + "\n")
    return True, "fetched"


# ------------------------------------------------------------------ 3. eligibility
class _Res:
    def use(self, *a, **k):
        pass


def norm_hash(data):
    lines = [re.sub(rb"\s+", b" ", l).strip() for l in data.split(b"\n")]
    return hashlib.sha256(b"\n".join(l for l in lines if l)).hexdigest()


def measure(d):
    """Files and lines of Julia (R-LANG-1: `.jl`), vendored and generated lines (shared engine's R-CTX-VENDOR,
    R-CTX-GEN on path and the comments of the first 20 lines), and the normalised content hashes for E3."""
    from engine import context
    from jfront.repo import submodule_paths
    subs = submodule_paths(d)
    files = lines = vend = gen = 0
    hashes = set()
    for dp, dn, fn in os.walk(d):
        dn[:] = sorted(x for x in dn if not x.startswith(".") and not os.path.islink(os.path.join(dp, x)))
        for f in fn:
            if not f.lower().endswith(".jl"):
                continue
            full = os.path.join(dp, f)
            if os.path.islink(full) or not os.path.isfile(full):
                continue
            rel = os.path.relpath(full, d).replace(os.sep, "/")
            data = open(full, "rb").read()
            n = data.count(b"\n") + (0 if data.endswith(b"\n") or not data else 1)
            files += 1
            lines += n
            heads = []
            for ln in data.split(b"\n")[:20]:
                m = re.search(rb"#=?(.*)$", ln)
                if m and not ln.lstrip().startswith(b'"'):
                    heads.append(m.group(1).decode("utf-8", "replace").strip())
            fact = {"path": rel, "head_comments": heads,
                    "is_submodule": any(rel == s or rel.startswith(s + "/") for s in subs)}
            if context.vendored(rel, fact, set(), _Res()):
                vend += n
            elif context.generated(rel, fact, set(), _Res()):
                gen += n
            else:
                hashes.add(norm_hash(data))
    return {"files": files, "lines": lines, "vendored_lines": vend, "generated_lines": gen,
            "vendored_share": round(vend / lines, 4) if lines else 0.0,
            "generated_share": round(gen / lines, 4) if lines else 0.0, "lines_after_e7": lines - vend - gen}, hashes


# ------------------------------------------------------------------ 4. P1 and P2
def analyse(r, s):
    d = os.path.join(CO, r["slug"])
    work = os.path.join(WORK, r["slug"])
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    d1, d2 = os.path.join(OUT, r["slug"], "P1"), os.path.join(OUT, r["slug"], "P2")
    os.makedirs(d1, exist_ok=True)
    os.makedirs(d2, exist_ok=True)
    f1, f2 = os.path.join(work, "p1.jsonl"), os.path.join(work, "p2.jsonl")
    cmd = [sys.executable, os.path.join(HERE, "analyze"), "--level", "P2", "--repo", d, "--repo-id", r["unit_key"],
           "--commit", s["pin"], "--out", os.path.join(work, "records.jsonl"), "--run-meta", os.path.join(d2, "run.json"),
           "--no-engine", "--facts-out", f2, "--p1-out", f1, "--p1-run-meta", os.path.join(d1, "run.json"),
           "--work", work]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=420)
        code, err = p.returncode, p.stderr
    except subprocess.TimeoutExpired:
        code, err = 124, "analyze exceeded 420 s"
    res = {"exit": code, "seconds": round(time.time() - t0, 2)}
    for lv, f, dd in (("P1", f1, d1), ("P2", f2, d2)):
        rj = os.path.join(dd, "run.json")
        if not os.path.exists(f) or not os.path.exists(rj):
            res[lv] = {"outcome": "failed", "error": (err or "")[-300:]}
            continue
        with open(f, "rb") as src, gzip.open(os.path.join(dd, "facts.jsonl.gz"), "wb") as dst:
            shutil.copyfileobj(src, dst)
        m = json.load(open(rj))
        code_lines = 0
        with open(f) as fh:
            for line in fh:
                if '"fact": "file"' in line:
                    ff = json.loads(line)
                    code_lines += sum(c for _, c in ff.get("code_lines_rle", []) or [])
        m["facts_file"] = os.path.join(dd, "facts.jsonl.gz")
        m["engine_note"] = "facts only; the shared engine is run centrally (decision D-014)"
        m["unit"] = {"stratum": r["stratum"], "rank": int(r["stratum_rank"]), "unit_key": r["unit_key"],
                     "pin": s["pin"], "pin_source": s.get("pin_source")}
        m["code_lines_analysed"] = code_lines
        with open(rj, "w") as fh:
            json.dump(m, fh, indent=1)
        hit = (m.get("time_limit") or {}).get("hit")
        out = "partial" if hit or (m.get("files") or {}).get("failed") else ("ok" if not m.get("error") else "failed")
        res[lv] = {"outcome": out, "sites": m.get("candidate_facts"), "functions": (m.get("fact_counts") or {}).get("function"),
                   "wall": m.get("wall_seconds"), "cpu": m.get("cpu_seconds"), "mem": m.get("peak_memory_mb"),
                   "files_skipped": (m.get("files") or {}).get("skipped"), "files_failed": (m.get("files") or {}).get("failed"),
                   "time_limit_hit": bool(hit), "code_lines": code_lines, "error": m.get("error")}
    shutil.rmtree(work, ignore_errors=True)
    return res


# ------------------------------------------------------------------ one unit
def process(r, st, seen):
    """Fetch, size check, eligibility (E3 against `seen`, decided later in walk order), analysis. Returns the state."""
    s = st.setdefault(r["slug"], {})
    s.update(stratum=r["stratum"], rank=int(r["stratum_rank"]), unit_key=r["unit_key"], url=r["repository_url"],
             takeall=r["takeall"] == "1", pilot_overlap=r["pilot_overlap"] == "1", slug=r["slug"])
    s["started"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    t0 = time.time()
    ok, msg = fetch(r, s)
    s["fetch_seconds"] = round(time.time() - t0, 1)
    s["fetch_attempts"] = s.get("fetch_attempts", 0) + 1
    if not ok:
        s["outcome"] = "NR-pending"
        s["fetch_error"] = msg
        return s
    s.pop("fetch_error", None)
    d = os.path.join(CO, r["slug"])
    size = dir_size(d)
    s["source_bytes"] = size
    if size > SIZE_CAP:
        shutil.rmtree(d, ignore_errors=True)
        try:
            os.remove(d + ".pin")
        except OSError:
            pass
        s["outcome"] = "NR-size"
        return s
    m, hashes = measure(d)
    s.update(m)
    s["_hashes"] = sorted(hashes)
    if m["files"] == 0:
        s["outcome"] = "INEL-E12"
    elif m["lines_after_e7"] < 300:
        s["outcome"] = "INEL-E4"
    else:
        s["outcome"] = "E3-pending"
    return s


def decide_e3(s, seen):
    hs = set(s.get("_hashes") or [])
    for other, ohs in seen:
        if hs and ohs and len(hs & ohs) / len(hs | ohs) >= 0.8:
            s["outcome"] = "INEL-E3"
            s["duplicate_of"] = other
            return False
    s["outcome"] = "OK"
    return True


# ------------------------------------------------------------------ walk
def walk(a):
    from engine import context  # noqa: F401 - fail fast if the shared engine cannot be imported (E7 needs it)
    st = load_state()
    by = units()
    strata = [k for k in by if not a.strata or k in a.strata]
    seen_path = os.path.join(OUT, "_hashes.json")
    seen = [(k, set(v)) for k, v in (json.load(open(seen_path)) if os.path.exists(seen_path) else [])]

    def need(k):
        rows = by[k]
        if rows[0]["takeall"] == "1":
            return None                       # census: every listed unit
        return int(rows[0]["n_h_planned"])

    def ok_count(k):
        return sum(1 for r in by[k] if st.get(r["slug"], {}).get("outcome") == "OK")

    def next_batch(k):
        n = need(k)
        pending = [r for r in by[k] if st.get(r["slug"], {}).get("outcome") in (None, "NEW")]
        if n is None:
            return pending
        k_left = n - ok_count(k)
        return pending[:max(0, k_left)] if k_left > 0 else []

    with cf.ThreadPoolExecutor(a.jobs) as ex:
        while True:
            batch = []
            for k in strata:
                batch += next_batch(k)
            if not batch:
                break
            futs = {ex.submit(process, r, st, seen): r for r in batch}
            done = []
            for fu in cf.as_completed(futs):
                r = futs[fu]
                try:
                    s = fu.result()
                except Exception as e:  # noqa: BLE001 - a failure of the driver is an outcome, not a crash
                    s = st.setdefault(r["slug"], {})
                    s.update(outcome="NR-pending", fetch_error=f"driver: {type(e).__name__}: {e}"[:300],
                             stratum=r["stratum"], rank=int(r["stratum_rank"]), unit_key=r["unit_key"], slug=r["slug"])
                done.append(r)
            # E3 and analysis in walk order (stratum order of units.csv, then rank)
            order = {kk: i for i, kk in enumerate(by)}
            done.sort(key=lambda r: (order[r["stratum"]], int(r["stratum_rank"])))
            to_analyse = []
            for r in done:
                s = st[r["slug"]]
                if s["outcome"] == "E3-pending":
                    if decide_e3(s, seen):
                        seen.append((r["slug"], set(s["_hashes"])))
                        to_analyse.append(r)
                if s["outcome"] not in ("OK",):
                    # source-only checkouts are kept for eligible units only (disk)
                    if s["outcome"].startswith("INEL") or s["outcome"] == "NR-size":
                        shutil.rmtree(os.path.join(CO, r["slug"]), ignore_errors=True)
                        try:
                            os.remove(os.path.join(CO, r["slug"]) + ".pin")
                        except OSError:
                            pass
                s.pop("_hashes", None)
            for r, res in zip(to_analyse, ex.map(lambda r: analyse(r, st[r["slug"]]), to_analyse)):
                st[r["slug"]]["levels"] = res
            # an unreachable unit is replaced now; it is retried once after the walk
            for r in done:
                if st[r["slug"]]["outcome"] == "NR-pending":
                    st[r["slug"]]["outcome"] = "NR-retry"
            json.dump([(k, sorted(v)) for k, v in seen], open(seen_path, "w"))
            save_state(st)
            print(time.strftime("%H:%M:%S"), " ".join(f"{r['stratum']}#{r['stratum_rank']}:{st[r['slug']]['outcome']}"
                                                      for r in done), flush=True)
        # retry unreachable units once at the end
        retry = [r for k in strata for r in by[k] if st.get(r["slug"], {}).get("outcome") == "NR-retry"]
        if retry and not a.no_retry:
            time.sleep(60)
            for r in retry:
                s = process(r, st, seen)
                if s["outcome"] == "NR-pending":
                    s["outcome"] = "NR-clone"
                    continue
                if s["outcome"] == "E3-pending":
                    if decide_e3(s, seen):
                        seen.append((r["slug"], set(s["_hashes"])))
                        s["levels"] = analyse(r, s)
                        s["note"] = "reachable at the end-of-walk retry"
                        # the unit precedes its replacement in rank order: the last-ranked OK unit of the stratum is
                        # surplus (recorded, not counted), unless the stratum is a census
                        n = need(r["stratum"])
                        oks = [x for x in by[r["stratum"]] if st.get(x["slug"], {}).get("outcome") == "OK"]
                        if n is not None and len(oks) > n:
                            last = max(oks, key=lambda x: int(x["stratum_rank"]))
                            st[last["slug"]]["outcome"] = "SURPLUS"
                            st[last["slug"]]["note"] = f"displaced by {r['slug']} (rank {r['stratum_rank']}), reachable at retry"
                s.pop("_hashes", None)
                save_state(st)
        json.dump([(k, sorted(v)) for k, v in seen], open(seen_path, "w"))
    save_state(st)
    return st


# ------------------------------------------------------------------ outputs
def arm_slots():
    sel = {}
    for row in csv.DictReader(open(SLOTS)):
        if row["language"] == "julia":
            sel[(row["stratum"], int(row["slot"]))] = row["full_arm"] == "1"
    return sel


def write_status(st):
    by = units()
    sel = arm_slots()
    os.makedirs(STATUS_DIR, exist_ok=True)
    cols = ["language", "stratum", "stratum_rank", "unit_key", "slug", "takeall", "pilot_overlap", "outcome", "pin",
            "pin_source", "source_mb", "files_jl", "lines_jl", "lines_after_e7", "code_lines_jl", "vendored_share",
            "generated_share", "duplicate_of", "fetch_error", "fetch_seconds", "ok_number", "full_arm",
            "P1_outcome", "P1_wall_s", "P1_cpu_s", "P1_peak_mb", "P1_sites", "P2_outcome", "P2_wall_s", "P2_cpu_s",
            "P2_peak_mb", "P2_sites", "files_skipped", "files_failed", "functions", "note"]
    rows = []
    for k, lst in by.items():
        okn = 0
        takeall = lst[0]["takeall"] == "1"
        for r in lst:
            s = st.get(r["slug"])
            if not s or s.get("outcome") in (None, "NEW"):
                continue
            arm = ""
            if s["outcome"] == "OK":
                okn += 1
                arm = r["full_arm_provisional"] if takeall else ("1" if sel.get((k, okn)) else "0")
            lv = s.get("levels") or {}
            p1, p2 = lv.get("P1") or {}, lv.get("P2") or {}
            rows.append({"language": "julia", "stratum": k, "stratum_rank": r["stratum_rank"], "unit_key": r["unit_key"],
                         "slug": r["slug"], "takeall": r["takeall"], "pilot_overlap": r["pilot_overlap"],
                         "outcome": s["outcome"], "pin": s.get("pin", ""), "pin_source": s.get("pin_source", ""),
                         "source_mb": round(s.get("source_bytes", 0) / 1e6, 2) if s.get("source_bytes") is not None else "",
                         "files_jl": s.get("files", ""), "lines_jl": s.get("lines", ""),
                         "lines_after_e7": s.get("lines_after_e7", ""), "code_lines_jl": p2.get("code_lines", ""),
                         "vendored_share": s.get("vendored_share", ""), "generated_share": s.get("generated_share", ""),
                         "duplicate_of": s.get("duplicate_of", ""), "fetch_error": s.get("fetch_error", ""),
                         "fetch_seconds": s.get("fetch_seconds", ""), "ok_number": okn if s["outcome"] == "OK" else "",
                         "full_arm": arm,
                         "P1_outcome": p1.get("outcome", ""), "P1_wall_s": p1.get("wall", ""), "P1_cpu_s": p1.get("cpu", ""),
                         "P1_peak_mb": p1.get("mem", ""), "P1_sites": p1.get("sites", ""),
                         "P2_outcome": p2.get("outcome", ""), "P2_wall_s": p2.get("wall", ""), "P2_cpu_s": p2.get("cpu", ""),
                         "P2_peak_mb": p2.get("mem", ""), "P2_sites": p2.get("sites", ""),
                         "files_skipped": p2.get("files_skipped", ""), "files_failed": p2.get("files_failed", ""),
                         "functions": p2.get("functions", ""), "note": s.get("note", "")})
    with open(os.path.join(STATUS_DIR, "units-status.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    return rows


def summary(st):
    """Counts per stratum for main-study/runs/julia/README.md (written to main-runs/julia/summary.json)."""
    by = units()
    out = {"strata": {}, "totals": {}}
    tot = {}
    for k, lst in by.items():
        c = {"planned": None if lst[0]["takeall"] == "1" else int(lst[0]["n_h_planned"]), "listed": len(lst),
             "N_h": int(lst[0]["N_h"]), "takeall": lst[0]["takeall"] == "1"}
        for r in lst:
            o = (st.get(r["slug"]) or {}).get("outcome")
            if o in (None, "NEW"):
                continue
            c["processed"] = c.get("processed", 0) + 1
            c[o] = c.get(o, 0) + 1
            tot[o] = tot.get(o, 0) + 1
        c["eligible_ok"] = c.get("OK", 0)
        c["ran_out"] = c["planned"] is not None and c["eligible_ok"] < c["planned"]
        out["strata"][k] = c
    oks = [v for v in st.values() if v.get("outcome") == "OK"]
    out["totals"] = dict(tot, processed=sum(tot.values()), source_mb_kept=round(sum(v.get("source_bytes", 0) for v in oks) / 1e6, 1),
                         lines_jl=sum(v.get("lines", 0) for v in oks), files_jl=sum(v.get("files", 0) for v in oks),
                         p2_wall_s=round(sum(((v.get("levels") or {}).get("P2") or {}).get("wall") or 0 for v in oks), 1),
                         fetch_s=round(sum(v.get("fetch_seconds") or 0 for v in st.values()), 1),
                         p2_sites=sum(((v.get("levels") or {}).get("P2") or {}).get("sites") or 0 for v in oks),
                         p1_sites=sum(((v.get("levels") or {}).get("P1") or {}).get("sites") or 0 for v in oks))
    with open(os.path.join(OUT, "summary.json"), "w") as f:
        json.dump(out, f, indent=1)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--strata", nargs="*")
    ap.add_argument("--status-only", action="store_true")
    ap.add_argument("--no-retry", action="store_true", help="skip the end-of-walk retry (for a partial run)")
    ap.add_argument("--reanalyse", action="store_true",
                    help="re-run P1/P2 on every OK unit from its kept source (same pins; e.g. after a front-end fix)")
    a = ap.parse_args()
    os.makedirs(CO, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    if a.reanalyse:
        st = load_state()
        by = units()
        todo = [r for k in by for r in by[k] if st.get(r["slug"], {}).get("outcome") == "OK"]
        with cf.ThreadPoolExecutor(a.jobs) as ex:
            for r, res in zip(todo, ex.map(lambda r: analyse(r, st[r["slug"]]), todo)):
                st[r["slug"]]["levels"] = res
                st[r["slug"]]["analysed_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
                print(r["stratum"], r["stratum_rank"], r["slug"], res.get("P2", {}).get("outcome"), flush=True)
        save_state(st)
    else:
        st = load_state() if a.status_only else walk(a)
    rows = write_status(st)
    summary(st)
    print(f"{len(rows)} rows written to {os.path.join(STATUS_DIR, 'units-status.csv')}")


if __name__ == "__main__":
    main()
