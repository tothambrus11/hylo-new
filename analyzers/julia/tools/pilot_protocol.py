"""The Julia pilot under pilot/run-protocol.md: checkout, eligibility, P0-P3 on eligible units, F on eligible
phase-2 candidates, outputs in the protocol's layout, then pilot/runs/julia/units-status.csv and summary figures.

    python3 pilot_protocol.py checkout | eligibility | levels [P0 P1 P2 P3] | full | status | all

State (per unit) is kept in /home/user/research-work/pilot-runs/julia/_state.json. Run with the analyzer's venv Python.
"""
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
import time

HERE = os.path.dirname(os.path.abspath(__file__))
JL = os.path.abspath(os.path.join(HERE, ".."))
ROOT = os.path.abspath(os.path.join(JL, "..", ".."))
COMMON = os.path.join(ROOT, "analyzers", "common")
UNITS = os.path.join(ROOT, "pilot", "units.csv")
CO = "/home/user/research-work/pilot-units/julia"
OUT = "/home/user/research-work/pilot-runs/julia"
WORK = "/home/user/research-work/analyzers-julia/pilot-work"
DEPOT = "/home/user/research-work/analyzers-julia/pilot-depot"
STATE = os.path.join(OUT, "_state.json")
SCHEMA = os.path.join(COMMON, "ir.schema.json")
sys.path.insert(0, COMMON)


def units():
    rows = [r for r in csv.DictReader(open(UNITS)) if r["language"] == "julia"]
    for r in rows:
        url = r["repository_url"].rstrip("/")
        r["slug"] = "__".join(url.split("/")[-2:])
    return rows


def load_state():
    return json.load(open(STATE)) if os.path.exists(STATE) else {}


def save_state(st):
    os.makedirs(OUT, exist_ok=True)
    tmp = STATE + ".tmp"
    json.dump(st, open(tmp, "w"), indent=1)
    os.replace(tmp, STATE)


def git(args, cwd=None, timeout=900):
    r = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True, timeout=timeout,
                       env=dict(os.environ, GIT_LFS_SKIP_SMUDGE="1", GIT_TERMINAL_PROMPT="0"))
    return r.returncode, (r.stdout + r.stderr)


# ------------------------------------------------------------------ 1. checkout
def checkout(st):
    os.makedirs(CO, exist_ok=True)
    for r in units():
        s = st.setdefault(r["slug"], {"unit_key": r["unit_key"], "slug": r["slug"]})
        if s.get("checkout") == "OK":
            continue
        d = os.path.join(CO, r["slug"])
        sha = r["head_sha"]
        s["commit"] = sha
        msg = ""
        try:
            if not os.path.exists(os.path.join(d, ".git")):
                code, msg = git(["clone", "-q", "--depth", "1", "--no-recurse-submodules", r["repository_url"], d])
                if code != 0:
                    raise RuntimeError(msg)
            code, head = git(["rev-parse", "HEAD"], cwd=d)
            if head.strip() != sha:
                code, msg = git(["fetch", "-q", "--depth", "1", "origin", sha], cwd=d)
                if code != 0:
                    raise RuntimeError(msg)
                code, msg = git(["-c", "advice.detachedHead=false", "checkout", "-q", "--detach", "FETCH_HEAD"], cwd=d)
                if code != 0:
                    raise RuntimeError(msg)
                code, head = git(["rev-parse", "HEAD"], cwd=d)
            if head.strip() != sha:
                raise RuntimeError(f"HEAD {head.strip()} != pinned {sha}")
            s["checkout"] = "OK"
        except Exception as e:  # noqa: BLE001
            s["checkout"] = "NR-clone"
            s["checkout_error"] = str(e).strip().splitlines()[-1][:300] if str(e).strip() else "clone failed"
        print(r["slug"], s["checkout"], s.get("checkout_error", ""), flush=True)
        save_state(st)


# ------------------------------------------------------------------ 2. eligibility
class _Res:
    def use(self, *a, **k):
        pass


def norm_hash(data):
    lines = [re.sub(rb"\s+", b" ", l).strip() for l in data.split(b"\n")]
    return hashlib.sha256(b"\n".join(l for l in lines if l)).hexdigest()


def eligibility(st):
    from engine import context
    seen_hashes = []      # (slug, set of hashes) of eligible-so-far units, in units.csv order
    for r in units():
        s = st[r["slug"]]
        if s.get("checkout") != "OK":
            s["eligibility"] = "NR-clone"
            continue
        d = os.path.join(CO, r["slug"])
        # file facts for the context rules: path and the comments of the first 20 lines (ir.md section 4), taken
        # lexically as the shared P0 front end does (its full run is far slower on very large generated files)
        ff = {}
        files, lines, vend, gen, hashes = 0, 0, 0, 0, set()
        for dp, dn, fn in os.walk(d):
            dn[:] = [x for x in dn if not x.startswith(".")]
            for f in fn:
                if not f.endswith(".jl"):
                    continue
                full = os.path.join(dp, f)
                if os.path.islink(full):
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
                fact = {"path": rel, "head_comments": heads}
                v = context.vendored(rel, fact, set(), _Res())
                g = context.generated(rel, fact, set(), _Res())
                if v:
                    vend += n
                elif g:
                    gen += n
                else:
                    hashes.add(norm_hash(data))
        s.update(files=files, lines=lines, vendored_share=round(vend / lines, 4) if lines else 0.0,
                 generated_share=round(gen / lines, 4) if lines else 0.0, lines_after_e7=lines - vend - gen)
        if files == 0:
            s["eligibility"] = "INEL-E12"
        elif s["lines_after_e7"] < 300:
            s["eligibility"] = "INEL-E4"
        else:
            dup = None
            for other, hs in seen_hashes:
                if hashes and hs and len(hashes & hs) / len(hashes | hs) >= 0.8:
                    dup = other
                    break
            if dup:
                s["eligibility"] = "INEL-E3"
                s["duplicate_of"] = dup
            else:
                s["eligibility"] = "OK"
                seen_hashes.append((r["slug"], hashes))
        s["e1"] = "not tested"
        print(r["slug"], s["eligibility"], s["files"], s["lines"], s["lines_after_e7"], flush=True)
    save_state(st)


# ------------------------------------------------------------------ 3. levels
def validate_facts(path):
    import jsonschema
    v = jsonschema.Draft202012Validator(json.load(open(SCHEMA)))
    bad, n = 0, 0
    first = None
    with open(path) as f:
        for i, line in enumerate(f, 1):
            n += 1
            errs = list(v.iter_errors(json.loads(line)))
            if errs:
                bad += 1
                first = first or f"line {i}: {errs[0].message[:200]}"
    return {"lines": n, "invalid": bad, "first_error": first}


def run_level(r, level, env=None):
    slug = r["slug"]
    d = os.path.join(CO, slug)
    od = os.path.join(OUT, slug, level)
    os.makedirs(od, exist_ok=True)
    work = os.path.join(WORK, slug, level)
    facts = os.path.join(work, "facts.out.jsonl")
    os.makedirs(work, exist_ok=True)
    cmd = [os.path.join(JL, "analyze"), "--level", level, "--repo", d, "--repo-id", r["unit_key"], "--commit", r["head_sha"],
           "--out", os.path.join(work, "records.unused.jsonl"), "--run-meta", os.path.join(od, "run.json"),
           "--work", work, "--no-engine", "--facts-out", facts]
    t0 = time.time()
    try:
        # outer guard only: the analyzer itself enforces the 20-minute build limit for F
        subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=40 * 60)
    except subprocess.TimeoutExpired:
        subprocess.run(["pkill", "-f", work])
        json.dump({"analyzer": {"level": level}, "repo": r["unit_key"], "commit": r["head_sha"], "wall_seconds": round(time.time() - t0, 1),
                   "error": "analyzer exceeded the 40-minute outer limit", "build": {"outcome": "timeout"} if level in ("P3", "F") else None},
                  open(os.path.join(od, "run.json"), "w"), indent=1)
    meta = json.load(open(os.path.join(od, "run.json")))
    outcome = (meta.get("build") or {}).get("outcome")
    keep = level in ("P0", "P1", "P2") or outcome in ("ok", "partial")
    if level == "P3" and outcome == "ok":
        keep = True
    gz = os.path.join(od, "facts.jsonl.gz")
    if os.path.exists(gz):
        os.remove(gz)
    if keep and os.path.exists(facts):
        meta["facts_validation"] = validate_facts(facts)
        meta["candidate_sites"] = sum(1 for l in open(facts) if '"fact": "site"' in l)
        with open(facts, "rb") as fi, gzip.open(gz, "wb") as fo:
            shutil.copyfileobj(fi, fo)
        meta["facts_file"] = gz
    else:
        meta["facts_file"] = None
        meta["facts_note"] = "no facts file: the level's outcome is neither ok nor partial"
    if level in ("P3", "F") and os.path.exists(os.path.join(work, "log.txt")):
        shutil.copyfile(os.path.join(work, "log.txt"), os.path.join(od, "build.log"))
    meta["engine_note"] = "facts only; the shared engine is run centrally (decision D-014)"
    json.dump(meta, open(os.path.join(od, "run.json"), "w"), indent=1, ensure_ascii=False)
    for x in ("facts.out.jsonl", "facts.jsonl", "facts.syntax.jsonl", "records.unused.jsonl", "typed.jsonl"):
        p = os.path.join(work, x)
        if os.path.exists(p) and x != "typed.jsonl":
            os.remove(p)
    print(slug, level, outcome, round(time.time() - t0, 1), "s", flush=True)
    return meta


def levels(st, lv):
    for r in units():
        if st[r["slug"]].get("eligibility") != "OK":
            continue
        for L in lv:
            run_level(r, L)


def full(st):
    todo = [r for r in units() if st[r["slug"]].get("eligibility") == "OK" and r["phase2_candidate"] == "1"]
    env = dict(os.environ, JULIA_DEPOT_PATH=DEPOT, JULIA_NUM_PRECOMPILE_TASKS="1")
    os.makedirs(DEPOT, exist_ok=True)
    with cf.ThreadPoolExecutor(max_workers=int(os.environ.get("PILOT_F_WORKERS", "2"))) as ex:
        list(ex.map(lambda r: run_level(r, "F", env), todo))


def main():
    st = load_state()
    cmd = sys.argv[1]
    if cmd in ("checkout", "all"):
        checkout(st)
    if cmd in ("eligibility", "all"):
        eligibility(st)
    if cmd == "levels" or cmd == "all":
        levels(st, sys.argv[2:] or ["P0", "P1", "P2", "P3"])
    if cmd in ("full", "all"):
        full(st)


if __name__ == "__main__":
    main()
