"""Checkout of the C++ pilot units at their pinned commits (pilot/run-protocol.md section 1).

  python3 -I checkout_units.py [--units pilot/units.csv] [--dest /home/user/research-work/pilot-units/cpp]

Shallow clone of the default branch; if HEAD is not the pinned commit, the pinned commit is fetched
with depth 1 and checked out (in the unit's own clone, outside the research repository). Submodules are
not fetched. A clone that fails is retried once (design 6.4: NR-clone). Writes checkout.tsv in dest.
"""
import argparse
import csv
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))


def slug_of(url):
    parts = url.rstrip("/").split("/")
    return f"{parts[-2]}__{parts[-1]}".lower()


def head_of(d):
    g = os.path.join(d, ".git")
    try:
        h = open(os.path.join(g, "HEAD")).read().strip()
    except OSError:
        return None
    if re.fullmatch(r"[0-9a-f]{40}", h):
        return h
    ref = h.split()[-1]
    p = os.path.join(g, ref)
    if os.path.exists(p):
        return open(p).read().strip()
    pr = os.path.join(g, "packed-refs")
    if os.path.exists(pr):
        for line in open(pr):
            if line.strip().endswith(" " + ref):
                return line.split()[0]
    return None


def git(args, cwd=None, timeout=1200):
    env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1", GIT_TERMINAL_PROMPT="0")
    try:
        r = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)
        return r.returncode, (r.stderr or "").strip().splitlines()[-1:] if r.stderr else []
    except subprocess.TimeoutExpired:
        return -1, ["timeout"]


def checkout(url, sha, d):
    if os.path.isdir(d) and head_of(d) == sha:
        return "OK", ""
    err = ""
    for attempt in (1, 2):
        if os.path.isdir(d):
            subprocess.run(["rm", "-rf", d])
        rc, e = git(["clone", "-q", "--depth", "1", "--no-recurse-submodules", url, d])
        if rc == 0:
            break
        err = " ".join(e)
    else:
        return "NR-clone", err
    if head_of(d) != sha:
        rc, e = git(["fetch", "-q", "--depth", "1", "origin", sha], cwd=d)
        if rc != 0:
            return "NR-clone", "pinned commit not fetchable: " + " ".join(e)
        rc, e = git(["-c", "advice.detachedHead=false", "checkout", "-q", sha], cwd=d)
        if rc != 0 or head_of(d) != sha:
            return "NR-clone", "pinned commit not checked out: " + " ".join(e)
    return "OK", ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--units", default=os.path.join(ROOT, "pilot", "units.csv"))
    ap.add_argument("--dest", default="/home/user/research-work/pilot-units/cpp")
    a = ap.parse_args()
    os.makedirs(a.dest, exist_ok=True)
    rows = [r for r in csv.DictReader(open(a.units)) if r["language"] == "cpp"]
    out = open(os.path.join(a.dest, "checkout.tsv"), "w")
    out.write("unit_key\tslug\thead_sha\toutcome\terror\n")
    for r in sorted(rows, key=lambda r: int(r["draw_order"])):
        slug = slug_of(r["repository_url"])
        res, err = checkout(r["repository_url"], r["head_sha"], os.path.join(a.dest, slug))
        out.write(f"{r['unit_key']}\t{slug}\t{r['head_sha']}\t{res}\t{err}\n")
        out.flush()
        print(slug, res, err, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
