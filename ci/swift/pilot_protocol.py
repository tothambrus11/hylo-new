"""Pilot run protocol for Swift (pilot/run-protocol.md): checkout, eligibility, P0-P3 locally,
F locally for phase-2 units that build on Linux; writes the bulk layout

    /home/user/research-work/pilot-runs/swift/<slug>/<LEVEL>/{facts.jsonl.gz, run.json, build.log}

and a work file `units.json` (checkout, eligibility, platform) used by `status.py`.

    python3 ci/swift/pilot_protocol.py [--units KEY...] [--levels P0 P1 P2 P3 F] [--skip-checkout]

Environment: SWIFTFE_VENV (tree-sitter venv), SWIFT_TOOLCHAIN_BIN (Swift 6.3.2), PATH with it.
"""
import argparse
import csv
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.abspath(os.path.join(HERE, "..", ".."))
SWIFT = os.path.join(RESEARCH, "analyzers", "swift")
COMMON = os.path.join(RESEARCH, "analyzers", "common")
UNITS_DIR = "/home/user/research-work/pilot-units/swift"
OUT = "/home/user/research-work/pilot-runs/swift"
sys.path.insert(0, COMMON)
sys.path.insert(0, SWIFT)


def slug_of(url):
    p = url.rstrip("/").split("/")
    return f"{p[-2]}__{p[-1]}".lower()


def checkout(url, sha, dst):
    if os.path.isdir(os.path.join(dst, ".git")):
        r = subprocess.run(["git", "-C", dst, "rev-parse", "HEAD"], capture_output=True, text=True)
        if r.stdout.strip() == sha:
            return "OK", None
        shutil.rmtree(dst)
    os.makedirs(dst, exist_ok=True)
    env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1", GIT_TERMINAL_PROMPT="0")
    steps = [["git", "init", "-q", dst], ["git", "-C", dst, "remote", "add", "origin", url],
             ["git", "-C", dst, "fetch", "-q", "--depth", "1", "origin", sha],
             ["git", "-C", dst, "-c", "advice.detachedHead=false", "checkout", "-q", "FETCH_HEAD"]]
    for s in steps:
        r = subprocess.run(s, capture_output=True, text=True, env=env, timeout=1200)
        if r.returncode != 0:
            return "NR-clone", (r.stderr.strip().splitlines() or ["?"])[-1][:300]
    return "OK", None


def swift_files(repo):
    out = []
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d != ".git"]
        for f in files:
            if f.endswith(".swift"):
                p = os.path.join(root, f)
                if os.path.isfile(p):
                    out.append(os.path.relpath(p, repo).replace(os.sep, "/"))
    return sorted(out)


def eligibility(repo):
    """E12, E7 (context rules of the shared engine applied to the front end's file facts), E4."""
    from engine import context as ctx
    from swiftfe import syntax
    fe = syntax.SyntaxFE()
    files = swift_files(repo)
    info = {"files": len(files), "lines": 0, "vendored_lines": 0, "generated_lines": 0, "hashes": []}
    if not files:
        info["outcome"] = "INEL-E12"
        return info
    for i, rel in enumerate(files):
        try:
            with open(os.path.join(repo, rel), "rb") as fh:
                src = fh.read()
        except OSError:
            continue
        n = src.count(b"\n") + (1 if src and not src.endswith(b"\n") else 0)
        ff = syntax.FileFE(fe, rel, src, i, repo)
        fact = ff.file_fact()
        fact["_lvl"] = "P0"
        rules, res = set(), _Res()
        v = bool(ctx.vendored(rel, fact, rules, res))
        g = bool(ctx.generated(rel, fact, rules, res))
        info["lines"] += n
        if v:
            info["vendored_lines"] += n
        elif g:
            info["generated_lines"] += n
        norm = b"\n".join(l.strip() for l in src.splitlines() if l.strip())
        info["hashes"].append(hashlib.sha1(norm).hexdigest())
    kept = info["lines"] - info["vendored_lines"] - info["generated_lines"]
    info["lines_after_e7"] = kept
    info["outcome"] = "OK" if kept >= 300 else "INEL-E4"
    return info


class _Res:
    def use(self, *a, **k):
        pass

    def get(self, *a, **k):
        return "P0"


def run_level(level, repo, url, sha, slug):
    d = os.path.join(OUT, slug, level)
    os.makedirs(d, exist_ok=True)
    work = os.path.join("/home/user/research-work/analyzers-swift/pilot-work", slug, level)
    if os.path.exists(work):
        shutil.rmtree(work)
    os.makedirs(work)
    facts = os.path.join(work, "facts.jsonl")
    cmd = [os.path.join(SWIFT, "analyze"), "--level", level, "--repo", repo, "--repo-id", url, "--commit", sha,
           "--out", os.path.join(work, "records.jsonl"), "--run-meta", os.path.join(d, "run.json"),
           "--facts-out", facts, "--work", work, "--facts-only", "--jobs", "2", "--timeout", "1200"]
    if level == "F":
        cmd.append("--allow-network")
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True)
    if os.path.exists(facts):
        with open(facts, "rb") as fi, gzip.open(os.path.join(d, "facts.jsonl.gz"), "wb") as fo:
            shutil.copyfileobj(fi, fo)
    if os.path.exists(os.path.join(work, "build.log")):
        shutil.copy(os.path.join(work, "build.log"), os.path.join(d, "build.log"))
    shutil.rmtree(work, ignore_errors=True)
    return r.returncode, round(time.time() - t0, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--units", nargs="*")
    ap.add_argument("--levels", nargs="*", default=["P0", "P1", "P2", "P3", "F"])
    ap.add_argument("--skip-checkout", action="store_true")
    a = ap.parse_args()
    from swiftfe import platform as plat
    rows = [r for r in csv.DictReader(open(os.path.join(RESEARCH, "pilot", "units.csv"))) if r["language"] == "swift"]
    os.makedirs(OUT, exist_ok=True)
    state_p = os.path.join(OUT, "units.json")
    state = json.load(open(state_p)) if os.path.exists(state_p) else {}
    earlier = []   # (slug, hash set) in draw order (row order of units.csv)
    for r in rows:
        url, sha = r["repository_url"], r["head_sha"]
        slug = slug_of(url)
        st = state.get(slug, {"unit_key": r["unit_key"], "slug": slug, "sha": sha})
        dst = os.path.join(UNITS_DIR, slug)
        selected = not a.units or slug in a.units or r["unit_key"] in a.units
        if selected and not a.skip_checkout:
            st["checkout"], st["checkout_error"] = checkout(url, sha, dst)
        if st.get("checkout") == "OK" and (selected or "eligibility" not in st):
            info = eligibility(dst)
            hs = set(info.pop("hashes"))
            dup = None
            for s2, h2 in earlier:
                if hs and h2 and len(hs & h2) / len(hs | h2) >= 0.8:
                    dup = s2
                    break
            if info["outcome"] == "OK" and dup:
                info["outcome"] = "INEL-E3"
                info["duplicate_of"] = dup
            st["eligibility"] = info
            st["platform"] = plat.scan(dst)
            earlier.append((slug, hs))
        elif st.get("checkout") == "OK":
            earlier.append((slug, set()))
        state[slug] = st
        json.dump(state, open(state_p, "w"), indent=1)
        if not selected or st.get("checkout") != "OK" or st["eligibility"]["outcome"] != "OK":
            continue
        for L in a.levels:
            if L == "F":
                if r["phase2_candidate"] != "1":
                    continue
                if st["platform"]["needs_apple_platform"]:
                    st.setdefault("ci", True)
                    continue
            rc, secs = run_level(L, dst, url, sha, slug)
            print(f"{slug} {L} rc={rc} {secs}s", flush=True)
        json.dump(state, open(state_p, "w"), indent=1)


if __name__ == "__main__":
    main()
