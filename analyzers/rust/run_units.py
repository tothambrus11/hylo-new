#!/usr/bin/env python3
"""Main-study walk for Rust (main-study/sampling-plan.md 4.3, sample/README.md "Walk", pilot/run-protocol.md 2).

For each Rust stratum of main-study/units.csv, units are processed in `stratum_rank` order until `n_h_planned`
units are eligible and checked out (take-all strata: every unit, never replaced):

  1. checkout: a repository is fetched at its pinned commit (provisional pin; a unit without one is pinned to
     the remote HEAD at the walk, recorded); a registry unit (`crate:<name>`) is downloaded from static.crates.io,
     its SHA-256 checked against the pin (or, without a pin, against the crates.io index checksum of the frame's
     default version) and unpacked. Source only: the .git directory is removed. Submodules are not fetched.
     Checkouts: /home/user/research-work/main-units/rust/<slug>/
  2. a source tree above 300 MB is recorded as not processed for size (`NR-clone`, note size-cap) and replaced;
  3. eligibility of pilot/run-protocol.md section 2 in order E12, E7, E4, E3 (E3 against every unit checked out
     earlier in this walk; E1 not tested); ineligible units are recorded and replaced (take-all: recorded only);
  4. a failed fetch is replaced by the next rank and retried once after the walk; a unit that fails again is
     `NR-clone` (E10, two failures 24 h apart, cannot be tested inside the walk). If a retry succeeds and the unit
     is eligible, it takes its rank's place and the highest-ranked OK unit beyond n_h becomes `OK-SURPLUS`
     (processed, not in the sample);
  5. P1 and P2 for every eligible unit (`analyze --facts-dir`, facts only; the coordinator runs the engine):
     /home/user/research-work/main-runs/rust/<slug>/<LEVEL>/{facts.jsonl.gz,run.json}; P1 and P2 share a
     5-minute limit;
  6. main-study/runs/rust/units-status.csv (one row per processed unit) and _state.json for resuming.

Usage: run_units.py [--strata TA R|T1 ...] [--resume] [--max-units N] [--no-retry]
"""
import argparse
import concurrent.futures as cf
import csv
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
COMMON = os.path.join(ROOT, "analyzers", "common")
UNITS_CSV = os.path.join(ROOT, "main-study", "units.csv")
PILOT_CSV = os.path.join(ROOT, "pilot", "units.csv")
FRAME_CSV = "/home/user/research-work/sampling/main/frames/rust-frame.csv"
CRATE_CACHE = "/home/user/research-work/sampling/main/crates"
UNITS_DIR = "/home/user/research-work/main-units/rust"
OUT_DIR = "/home/user/research-work/main-runs/rust"
WORK = "/home/user/research-work/main-rust"
STATUS_DIR = os.path.join(ROOT, "main-study", "runs", "rust")
STATUS_CSV = os.path.join(STATUS_DIR, "units-status.csv")
STATE = os.path.join(WORK, "walk-state.json")
LEVELS = ["P1", "P2"]
SIZE_CAP = 300 * 1024 * 1024
SYNTAX_LIMIT = 300.0          # seconds for P1 and P2 together
VENV_PY = "/home/user/research-work/analyzers-rust/venv/bin/python"
UA = {"User-Agent": "research-study-analyzer (crates.io tarball fetch)"}

sys.path.insert(0, HERE)


def slug_of(row):
    url = row["repository_url"]
    if url:
        parts = url.rstrip("/").split("/")
        return re.sub(r"[^A-Za-z0-9_.-]", "_", "%s__%s" % (parts[-2], parts[-1]))
    return "crate__" + row["unit_key"].split(":", 1)[1]


def sh(cmd, cwd=None, timeout=900):
    env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1", GIT_TERMINAL_PROMPT="0")
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)


def tree_bytes(d):
    tot = 0
    for r, ds, fs in os.walk(d):
        for f in fs:
            p = os.path.join(r, f)
            if not os.path.islink(p):
                try:
                    tot += os.path.getsize(p)
                except OSError:
                    pass
    return tot


# ------------------------------------------------------------------------------------------- checkout
def fetch_repo(row, d):
    """Fetch the pinned commit only (depth 1); returns (ok, pin, note). The .git directory is removed."""
    url = row["repository_url"]
    pin = row["provisional_pin"] if re.fullmatch(r"[0-9a-f]{40}", row["provisional_pin"] or "") else None
    note = ""
    shutil.rmtree(d, ignore_errors=True)
    try:
        if pin is None:
            r = sh(["git", "ls-remote", url, "HEAD"], timeout=120)
            m = re.match(r"([0-9a-f]{40})", r.stdout)
            if r.returncode != 0 or not m:
                return False, None, "ls-remote failed: " + (r.stderr.strip()[-200:] or "no HEAD")
            pin, note = m.group(1), "no provisional pin: pinned to remote HEAD at the walk"
        os.makedirs(d)
        for cmd in (["git", "init", "-q"], ["git", "remote", "add", "origin", url]):
            sh(cmd, cwd=d)
        r = sh(["git", "fetch", "-q", "--depth", "1", "--no-recurse-submodules", "origin", pin], cwd=d, timeout=1200)
        if r.returncode != 0:
            # some hosts refuse fetching by commit id: shallow clone of HEAD, accepted only if HEAD is the pin
            shutil.rmtree(d, ignore_errors=True)
            r2 = sh(["git", "clone", "-q", "--depth", "1", "--no-recurse-submodules", url, d], timeout=1200)
            if r2.returncode != 0:
                return False, pin, "fetch failed: " + (r.stderr.strip() or r2.stderr.strip())[-250:]
            head = sh(["git", "rev-parse", "HEAD"], cwd=d).stdout.strip()
            if head != pin:
                return False, pin, "pinned commit not reachable (HEAD is %s)" % head[:12]
            note = (note + "; " if note else "") + "shallow clone of HEAD (= pin)"
        else:
            r = sh(["git", "checkout", "-q", "--detach", "FETCH_HEAD"], cwd=d)
            if r.returncode != 0:
                return False, pin, "checkout failed: " + r.stderr.strip()[-200:]
    except subprocess.TimeoutExpired:
        shutil.rmtree(d, ignore_errors=True)
        return False, pin, "fetch timed out"
    shutil.rmtree(os.path.join(d, ".git"), ignore_errors=True)
    return True, pin, note or "fetched pinned commit (depth 1)"


_FRAME = None


def frame_version(name):
    global _FRAME
    if _FRAME is None:
        _FRAME = {}
        with open(FRAME_CSV, newline="") as f:
            for r in csv.DictReader(f):
                if r["unit_key"].startswith("crate:"):
                    _FRAME[r["unit_key"][6:]] = r["default_version"]
    return _FRAME.get(name)


def index_checksum(name, version):
    n = name.lower()
    pre = {1: "1", 2: "2", 3: "3/" + n[0]}.get(len(n), n[:2] + "/" + n[2:4])
    req = urllib.request.Request("https://index.crates.io/%s/%s" % (pre, n), headers=UA)
    with urllib.request.urlopen(req, timeout=120) as resp:
        for line in resp.read().decode().splitlines():
            o = json.loads(line)
            if o.get("vers") == version:
                return o.get("cksum")
    return None


def fetch_crate(row, d):
    name = row["unit_key"].split(":", 1)[1]
    m = re.match(r"([^@]+)@(\S+)\s+sha256=([0-9a-f]{64})", row["provisional_pin"] or "")
    note = ""
    if m:
        name, ver, want = m.groups()
    else:
        ver = frame_version(name)
        if not ver:
            return False, None, "no version in the frame"
        try:
            want = index_checksum(name, ver)
        except Exception as e:
            return False, None, "index lookup failed: %s" % str(e)[:150]
        if not want:
            return False, None, "version %s not in the crates.io index" % ver
        note = "no provisional pin: frame default version, checksum from the crates.io index"
    pin = "%s@%s sha256=%s" % (name, ver, want)
    shutil.rmtree(d, ignore_errors=True)
    tmp = tempfile.mkdtemp(dir=WORK)
    try:
        p = os.path.join(tmp, "x.crate")
        cached = os.path.join(CRATE_CACHE, "%s-%s.crate" % (name, ver))
        if os.path.exists(cached):
            shutil.copy(cached, p)
        else:
            req = urllib.request.Request("https://static.crates.io/crates/%s/%s-%s.crate" % (name, name, ver), headers=UA)
            with urllib.request.urlopen(req, timeout=300) as resp, open(p, "wb") as f:
                shutil.copyfileobj(resp, f)
        got = hashlib.sha256(open(p, "rb").read()).hexdigest()
        if got != want:
            return False, pin, "SHA-256 mismatch %s" % got
        with tarfile.open(p) as t:
            t.extractall(os.path.join(tmp, "x"), filter="data")
        top = os.path.join(tmp, "x", "%s-%s" % (name, ver))
        if not os.path.isdir(top):
            subs = os.listdir(os.path.join(tmp, "x"))
            top = os.path.join(tmp, "x", subs[0])
        shutil.move(top, d)
        return True, pin, (note + "; " if note else "") + "static.crates.io tarball, SHA-256 verified"
    except Exception as e:
        return False, pin, "%s: %s" % (type(e).__name__, str(e)[:200])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def checkout(row, slug):
    d = os.path.join(UNITS_DIR, slug)
    if row["repository_url"]:
        ok, pin, note = fetch_repo(row, d)
    else:
        ok, pin, note = fetch_crate(row, d)
    if not ok:
        shutil.rmtree(d, ignore_errors=True)
        return {"fetched": False, "pin": pin, "note": note}
    size = tree_bytes(d)
    for tdir in ("target",):                     # never keep build output
        for r, ds, fs in os.walk(d):
            if tdir in ds and os.path.exists(os.path.join(r, tdir, "CACHEDIR.TAG")):
                shutil.rmtree(os.path.join(r, tdir), ignore_errors=True)
    return {"fetched": True, "pin": pin, "note": note, "bytes": size, "dir": d}


# ------------------------------------------------------------------------------------------- eligibility
def norm_hashes(d, files):
    hs = set()
    for p in files:
        try:
            b = open(os.path.join(d, p), "rb").read()
        except OSError:
            continue
        hs.add(hashlib.sha1(re.sub(rb"\s+", b" ", b).strip()).hexdigest())
    return hs


def eligibility(d, earlier):
    """pilot/run-protocol.md section 2 (E12, E7, E4, E3), as in the pilot (run_pilot_protocol.py)."""
    from frontend.files import rust_files
    sys.path.insert(0, COMMON)
    from engine import context as ctxrules
    from engine.common import Res
    files = rust_files(d)
    info = {"files": len(files), "lines": 0, "vendored_share": 0.0, "generated_share": 0.0, "lines_after_e7": 0}
    if not files:
        return "INEL-E12", info, set()
    fp = os.path.join(WORK, "scratch", "p0-%d.jsonl" % os.getpid())
    subprocess.run([sys.executable, "-m", "p0", "--language", "rust", "--repo", d, "--out", fp], cwd=COMMON,
                   capture_output=True, text=True, timeout=600)
    ffacts = {}
    if os.path.exists(fp):
        for line in open(fp, encoding="utf-8", errors="replace"):
            if '"fact": "file"' in line:
                o = json.loads(line)
                ffacts[o["path"]] = o
        os.remove(fp)
    tot = ven = gen = 0
    for p in files:
        try:
            n = sum(1 for _ in open(os.path.join(d, p), "rb"))
        except OSError:
            n = 0
        tot += n
        ff = ffacts.get(p, {"path": p, "head_comments": []})
        v = ctxrules.vendored(p, ff, set(), Res("P0"))
        g = ctxrules.generated(p, ff, set(), Res("P0"))
        ven += n if v else 0
        gen += n if (g and not v) else 0
    info.update(lines=tot, vendored_share=round(ven / tot, 4) if tot else 0.0,
                generated_share=round(gen / tot, 4) if tot else 0.0, lines_after_e7=tot - ven - gen)
    hs = norm_hashes(d, files)
    if tot - ven - gen < 300:
        return "INEL-E4", info, hs
    for other, ohs in earlier:
        if hs and ohs and len(hs & ohs) / len(hs | ohs) >= 0.8:
            info["duplicate_of"] = other
            return "INEL-E3", info, hs
    return "OK", info, hs


# ------------------------------------------------------------------------------------------- levels
def validate_facts(gz):
    p = os.path.join(WORK, "scratch", "val-%d.jsonl" % os.getpid())
    with gzip.open(gz, "rb") as fi, open(p, "wb") as fo:
        shutil.copyfileobj(fi, fo)
    r = subprocess.run([sys.executable, "-m", "engine.validate_ir", p], cwd=COMMON, capture_output=True, text=True)
    os.remove(p)
    m = re.search(r"(\d+) facts, (\d+) invalid", r.stdout + r.stderr)
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def run_levels(row, slug, d, pin, reuse=False):
    out = {}
    budget = SYNTAX_LIMIT
    for L in LEVELS:
        od = os.path.join(OUT_DIR, slug, L)
        if reuse:
            out[L] = level_summary(od)
            continue
        os.makedirs(od, exist_ok=True)
        commit = pin if re.fullmatch(r"[0-9a-f]{40}", pin or "") else "sha256:" + (pin or "").split("sha256=")[-1]
        t0 = time.time()
        cmd = [os.path.join(HERE, "analyze"), "--level", L, "--repo", d, "--facts-dir", od, "--run-meta",
               os.path.join(od, "run.json"), "--repo-id", row["unit_key"], "--commit", commit,
               "--work", WORK, "--frontend-time-limit", str(max(5, int(budget)))]
        try:
            subprocess.run(cmd, capture_output=True, text=True, timeout=budget + 120)
        except subprocess.TimeoutExpired:
            pass
        budget -= time.time() - t0
        mp = os.path.join(od, "run.json")
        meta = json.load(open(mp)) if os.path.exists(mp) else {"error": "no run.json (hard timeout)"}
        gz = os.path.join(od, "facts.jsonl.gz")
        if os.path.exists(gz):
            n, bad = validate_facts(gz)
            meta["ir_validation"] = {"facts": n, "invalid": bad}
            json.dump(meta, open(mp, "w"), indent=1)
        out[L] = level_summary(od)
    return out


def level_summary(od):
    if True:
        mp = os.path.join(od, "run.json")
        meta = json.load(open(mp)) if os.path.exists(mp) else {"error": "no run.json (hard timeout)"}
        gz = os.path.join(od, "facts.jsonl.gz")
        fs = meta.get("frontend_stats") or {}
        skipped = fs.get("skipped") or {}
        if not os.path.exists(gz):
            oc = "failed"
        elif skipped.get("time_limit"):
            oc = "time_limit"
        else:
            oc = "ok"
        return {"outcome": oc, "wall_s": meta.get("wall_seconds"), "cpu_s": meta.get("cpu_seconds"),
                  "peak_mb": meta.get("peak_memory_mb"), "files_seen": meta.get("files_seen"),
                  "files_analysed": meta.get("files_analysed"), "files_failed": meta.get("files_failed"),
                  "files_skipped": sum(skipped.values()) if skipped else 0,
                  "skipped": ";".join("%s=%d" % kv for kv in sorted(skipped.items())),
                  "sites": meta.get("candidate_facts"), "functions": fs.get("functions"),
                  "invalid": (meta.get("ir_validation") or {}).get("invalid")}


# ------------------------------------------------------------------------------------------- walk
def load_rows():
    rows = [r for r in csv.DictReader(open(UNITS_CSV, newline="")) if r["language"] == "rust"]
    strata = {}
    for r in rows:
        strata.setdefault(r["stratum"], []).append(r)
    for s in strata.values():
        s.sort(key=lambda r: int(r["stratum_rank"]))
    return strata


def pilot_keys():
    try:
        return {r["unit_key"] for r in csv.DictReader(open(PILOT_CSV, newline="")) if r["language"] == "rust"}
    except Exception:
        return set()


def process(row, st, earlier, pkeys):
    """One unit, from checkout to levels; returns the state record."""
    slug = slug_of(row)
    rec = {"unit_key": row["unit_key"], "slug": slug, "stratum": row["stratum"], "rank": int(row["stratum_rank"]),
           "takeall": row["takeall"], "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    if row["unit_key"] in pkeys:
        rec.update(outcome="PILOT", note="unit processed in the pilot")
        return rec
    t0 = time.time()
    co = checkout(row, slug)
    rec["checkout_s"] = round(time.time() - t0, 1)
    rec["pin"] = co.get("pin") or ""
    rec["checkout_note"] = co.get("note", "")
    if not co["fetched"]:
        rec.update(outcome="NR-clone", fetch_failed=True)
        return rec
    d = co["dir"]
    rec["source_mb"] = round(co["bytes"] / 1048576.0, 1)
    if co["bytes"] > SIZE_CAP:
        shutil.rmtree(d, ignore_errors=True)
        rec.update(outcome="NR-clone", size_capped=True, note="source above 300 MB: not processed (size cap)")
        return rec
    el, info, hs = eligibility(d, earlier)
    rec.update(info)
    rec["eligibility"] = el
    if el != "OK":
        rec["outcome"] = el
        shutil.rmtree(d, ignore_errors=True)      # ineligible checkouts are not kept (disk)
        return rec
    earlier.append((slug, hs))
    rec["levels"] = run_levels(row, slug, d, rec["pin"])
    rec["outcome"] = "OK"
    rec["seconds"] = round(time.time() - t0, 1)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strata", nargs="*")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--no-retry", action="store_true")
    ap.add_argument("--max-units", type=int, default=0, help="stop after this many processed units (testing)")
    ap.add_argument("--since", type=float, default=0, help="with --rerun-levels: reuse run.json files written after "
                    "this epoch time instead of running again")
    ap.add_argument("--rerun-levels", action="store_true", help="re-run P1/P2 on every OK unit of the state (after a "
                    "front-end change) and rewrite the status; no checkout or eligibility step")
    a = ap.parse_args()
    if a.rerun_levels:
        strata = load_rows()
        state = json.load(open(STATE))
        rows = {r["unit_key"]: r for s in strata.values() for r in s}
        for k, rec in state["units"].items():
            if rec.get("outcome") in ("OK", "OK-SURPLUS"):
                fresh = a.since and all(os.path.exists(os.path.join(OUT_DIR, rec["slug"], L, "run.json")) and
                                        os.path.getmtime(os.path.join(OUT_DIR, rec["slug"], L, "run.json")) > a.since
                                        for L in LEVELS)
                rec["levels"] = run_levels(rows[k], rec["slug"], os.path.join(UNITS_DIR, rec["slug"]), rec["pin"],
                                           reuse=bool(fresh))
                json.dump(state, open(STATE + ".tmp", "w"), indent=1)
                os.replace(STATE + ".tmp", STATE)
                rec["levels_rerun"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                print("rerun", k, {L: (v["outcome"], v["sites"]) for L, v in rec["levels"].items()}, flush=True)
        json.dump(state, open(STATE, "w"), indent=1)
        write_status(strata, state)
        return
    for p in (UNITS_DIR, OUT_DIR, STATUS_DIR, os.path.join(WORK, "scratch")):
        os.makedirs(p, exist_ok=True)
    strata = load_rows()
    order = ["TA"] + sorted(s for s in strata if s != "TA")
    if a.strata:
        order = [s for s in order if s in a.strata]
    state = json.load(open(STATE)) if (a.resume and os.path.exists(STATE)) else {"units": {}, "started": time.time()}
    pkeys = pilot_keys()
    earlier = []
    for k, rec in state["units"].items():           # E3 reference set from earlier checkouts
        if rec.get("outcome") in ("OK", "OK-SURPLUS") and os.path.isdir(os.path.join(UNITS_DIR, rec["slug"])):
            from frontend.files import rust_files
            dd = os.path.join(UNITS_DIR, rec["slug"])
            earlier.append((rec["slug"], norm_hashes(dd, rust_files(dd))))
    n_done = [0]

    def save():
        state["updated"] = time.time()
        json.dump(state, open(STATE + ".tmp", "w"), indent=1)
        os.replace(STATE + ".tmp", STATE)
        write_status(strata, state)

    for sname in order:
        rows = strata[sname]
        n_h = int(rows[0]["n_h_planned"])
        take_all = rows[0]["takeall"] == "1" or sname == "TA"
        print("== stratum %s: n_h %d, listed %d%s" % (sname, n_h, len(rows), " (take-all)" if take_all else ""), flush=True)
        ok = sum(1 for r in rows if state["units"].get(r["unit_key"], {}).get("outcome") == "OK")
        for row in rows:
            if not take_all and ok >= n_h:
                break
            if row["unit_key"] in state["units"]:
                continue
            if a.max_units and n_done[0] >= a.max_units:
                save()
                return
            rec = process(row, None, earlier, pkeys)
            n_done[0] += 1
            state["units"][row["unit_key"]] = rec
            if rec["outcome"] == "OK":
                ok += 1
            print("   %4s %-60s %s %s" % (row["stratum_rank"], row["unit_key"][:60], rec["outcome"],
                                         rec.get("note") or rec.get("checkout_note", "")[:60]), flush=True)
            save()
        if not take_all and ok < n_h:
            print("   stratum %s ran out of listed units: %d of %d" % (sname, ok, n_h), flush=True)
    # retry failed fetches once, then settle the strata
    if not a.no_retry:
        for sname in order:
            rows = strata[sname]
            for row in rows:
                rec = state["units"].get(row["unit_key"])
                if not rec or not rec.get("fetch_failed") or rec.get("retried"):
                    continue
                print("   retry %s" % row["unit_key"], flush=True)
                new = process(row, None, earlier, pkeys)
                new["retried"] = True
                new["first_attempt"] = {"note": rec.get("checkout_note"), "started": rec.get("started")}
                if new["outcome"] == "NR-clone" and new.get("fetch_failed"):
                    new["note"] = "fetch failed twice (walk and end-of-walk retry); E10 (24 h apart) not testable"
                state["units"][row["unit_key"]] = new
                save()
        for sname in order:
            rows = strata[sname]
            if rows[0]["takeall"] == "1" or sname == "TA":
                continue
            n_h = int(rows[0]["n_h_planned"])
            oks = [r for r in rows if state["units"].get(r["unit_key"], {}).get("outcome") == "OK"]
            for r in oks[n_h:]:
                state["units"][r["unit_key"]]["outcome"] = "OK-SURPLUS"
                state["units"][r["unit_key"]]["note"] = "eligible, but beyond n_h after a retried lower rank succeeded"
    save()


def write_status(strata, state):
    os.makedirs(STATUS_DIR, exist_ok=True)
    base = ["stratum", "rank", "takeall", "unit_key", "slug", "outcome", "pin", "checkout_note", "source_mb",
            "rust_lines", "rust_files", "vendored_share", "generated_share", "lines_after_e7", "eligibility_note",
            "e1_forks", "retried", "note"]
    per = ["outcome", "wall_s", "cpu_s", "peak_mb", "files_seen", "files_analysed", "files_failed", "files_skipped",
           "skipped", "sites", "functions", "invalid"]
    cols = base + ["%s_%s" % (L, c) for L in LEVELS for c in per]
    with open(STATUS_CSV, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for sname in ["TA"] + sorted(s for s in strata if s != "TA"):
            for row in strata[sname]:
                rec = state["units"].get(row["unit_key"])
                if not rec:
                    continue
                o = {"stratum": sname, "rank": row["stratum_rank"], "takeall": row["takeall"],
                     "unit_key": row["unit_key"], "slug": rec.get("slug"), "outcome": rec.get("outcome"),
                     "pin": rec.get("pin", ""), "checkout_note": rec.get("checkout_note", ""),
                     "source_mb": rec.get("source_mb", ""), "rust_lines": rec.get("lines", ""),
                     "rust_files": rec.get("files", ""), "vendored_share": rec.get("vendored_share", ""),
                     "generated_share": rec.get("generated_share", ""), "lines_after_e7": rec.get("lines_after_e7", ""),
                     "eligibility_note": ("duplicate of " + rec["duplicate_of"]) if rec.get("duplicate_of") else "",
                     "e1_forks": "not tested", "retried": 1 if rec.get("retried") else 0, "note": rec.get("note", "")}
                for L in LEVELS:
                    lv = (rec.get("levels") or {}).get(L) or {}
                    for c in per:
                        o["%s_%s" % (L, c)] = lv.get(c, "")
                w.writerow(o)


if __name__ == "__main__":
    main()
