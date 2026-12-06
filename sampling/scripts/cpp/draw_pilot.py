#!/usr/bin/env python3
"""Provisional C++ pilot draw (design.md sections 3, 4.6, 5, 6.2-6.5).

Inputs (all built by the other scripts in this directory):
  UNION_TSV     union_frame.py output (registry/domain/application sources)
  DEPS_TSV      dependents.py output (D for vcpkg ports and Conan recipes)
  FRAMES_DIR    build_frames.py output (per-source package names -> repo)
  HOST_TSV      ClickHouse `repos` snapshot rows with language = 'C++', non-fork
                (see frames/host-level.md for the query)
Output: CSV to stdout (pilot-sample/cpp.csv), stratum table to stderr.

Frame domains, disjoint by priority (design.md 3; C++-specific split argued in
frames/cpp.md):
  R  general C++ package registries: conan, vcpkg
  D  domain/ecosystem package catalogues: spack, ros2-jazzy, arduino
  A  application and project catalogues: homebrew, debian-stable, flathub,
     osgameclones, kde, joss
  H  host-level: ClickHouse GitHub `repos` snapshot (language C++), not in R/D/A
awesome-cpp membership is a covariate only (curated, popularity-selected).

Pre-clone eligibility: union class cpp-declared or cpp-gh (A, D, R) / GitHub
language C++ (H); E1 forks (H, and A/D when the snapshot says fork); E5 last
push before 2011-09-01 where known; E6 keyword screen (H, A); E11 language
implementations. Pilot allocation (40): R 12 = 3 per popularity tier (D_i);
D 8 = spack 3, arduino 3, ros2 2 (explicit source strata so no catalogue
dominates); A 10 and H 10 = tiers T1..T4 by stars (fallback measure) with
2/2/3/3. PRN order within stratum; first n_h eligible units whose URL resolves
(git ls-remote) are taken; pi = n_h / N_h (N_h after pre-rules).

Usage: python3 -I draw_pilot.py UNION_TSV DEPS_TSV FRAMES_DIR HOST_TSV [--no-verify] > cpp.csv
"""
import csv
import hashlib
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict

SEED = "D3-pilot-2026-12-06"
LANG = "cpp"
R_SRC, D_SRC = ["conan", "vcpkg"], ["spack", "ros2-jazzy", "arduino"]
A_SRC = ["homebrew", "debian-stable", "flathub", "osgameclones", "kde", "joss"]
E6 = re.compile(r"advent-?of-?code|\baoc\b|exercism|leetcode|homework|assignment|course|tutorial|learning-|-examples|\bkata\b|practice|\blab\d|exercise|cs\d{2,3}|dotfiles|solutions|koans|codeforces|competitive-programming", re.I)
E11 = {"github.com/llvm/llvm-project", "github.com/gcc-mirror/gcc", "github.com/microsoft/stl",
       "github.com/llvm-mirror/libcxx", "github.com/llvm/llvm-project-release-prs"}
ALLOC = {
    ("R", "T1"): 3, ("R", "T2"): 3, ("R", "T3"): 3, ("R", "T4"): 3,
    ("D", "spack"): 3, ("D", "arduino"): 3, ("D", "ros2-jazzy"): 2,
    ("A", "T1"): 2, ("A", "T2"): 2, ("A", "T3"): 3, ("A", "T4"): 3,
    ("H", "T1"): 2, ("H", "T2"): 2, ("H", "T3"): 3, ("H", "T4"): 3,
}


def canonical_url(u):
    """design.md 2.1 rules (to be replaced by scripts/common.py:canonical_url once it exists)."""
    u = u.strip()
    u = re.sub(r"^git@([^:]+):", r"https://\1/", u)
    u = re.sub(r"^(git|http)://", "https://", u)
    u = u.split("#")[0]
    u = re.sub(r"/(tree|blob|-/tree)/.*$", "", u)
    u = u.rstrip("/")
    if u.endswith(".git"):
        u = u[:-4]
    u = u.replace("://www.", "://")
    return u.lower()


def prn(curl, salt=""):
    h = hashlib.sha256(f"{SEED}|{salt}{LANG}|{curl}".encode()).hexdigest()
    return int(h, 16) / 2 ** 256


def tiers(values):
    """design.md 4.6: T1 top 1%, T2 1-10%, T3 10-50%, T4 bottom 50% (ties at zero -> T4)."""
    s = sorted(values, reverse=True)
    n = len(s)
    c1, c2, c3 = s[max(0, int(n * .01) - 1)], s[max(0, int(n * .10) - 1)], s[max(0, int(n * .50) - 1)]

    def t(v):
        if v is None or v <= 0:
            return "T4"
        if v >= c1:
            return "T1"
        if v >= c2:
            return "T2"
        if v > c3 or (v >= c3 and c3 > 0):
            return "T3"
        return "T4"
    return t, (c1, c2, c3)


def resolves(url):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    try:
        r = subprocess.run(["git", "ls-remote", url, "HEAD"], capture_output=True, text=True, timeout=60, env=env)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.split()[0]
    except Exception:
        pass
    return ""


def main():
    union_p, deps_p, fdir, host_p = sys.argv[1:5]
    verify = "--no-verify" not in sys.argv
    pkg_repo = {}
    for src in ("vcpkg", "conan"):
        for r in csv.DictReader(open(os.path.join(fdir, src + ".tsv")), delimiter="\t"):
            if r["repo_url"]:
                pkg_repo[(src, r["name"])] = canonical_url(r["repo_url"])
    owner = lambda cu: "/".join(cu.split("/")[:4])
    # repo -> registry D_i: distinct (registry, dependent) pairs, dependents of the same owner excluded
    d_sets = defaultdict(set)
    for r in csv.DictReader(open(deps_p), delimiter="\t"):
        cu = pkg_repo.get((r["registry"], r["package"]))
        if not cu:
            continue
        for dname in filter(None, r["dependent_names"].split(",")):
            dcu = pkg_repo.get((r["registry"], dname), "")
            if dcu and owner(dcu) == owner(cu):
                continue
            d_sets[cu].add((r["registry"], dname))
    d_repo = {k: len(v) for k, v in d_sets.items()}
    # kde mirrors on GitHub for popularity
    host = {}
    for line in open(host_p, encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        if len(f) < 10:
            continue
        host["https://github.com/" + f[0].lower()] = f
    units = {}
    for r in csv.DictReader(open(union_p), delimiter="\t"):
        cu = canonical_url(r["repo_url"])
        if not cu.startswith("https://"):
            continue
        srcs = r["sources"].split(",")
        dom = "R" if any(s in R_SRC for s in srcs) else "D" if any(s in D_SRC for s in srcs) else \
            "A" if any(s in A_SRC for s in srcs) else None
        if dom is None:
            continue  # awesome-cpp-only entries fall to H if in the host snapshot
        stars = int(r["stars_2022"]) if r["stars_2022"] else None
        if stars is None and "kde" in srcs:
            m = host.get("https://github.com/kde/" + cu.rsplit("/", 1)[-1])
            stars = int(m[1]) if m else None
        units[cu] = dict(url=cu, domain=dom, sources=srcs, names=r["names"], cls=r["cls"], stars=stars,
                         fork=r["fork"], pushed=r["pushed_at_2022"], pkg_types=r["pkg_types"],
                         min_cppstd=r["min_cppstd"], domains=r["domains"], gh_language=r["gh_language"],
                         D=d_repo.get(cu, 0) if dom == "R" else None, awesome="awesome-cpp" in srcs)
    for cu, f in host.items():
        if cu in units:
            continue
        units[cu] = dict(url=cu, domain="H", sources=["clickhouse-repos-2022"], names=f[0], cls="cpp-gh",
                         stars=int(f[1]), fork="false", pushed=f[5], pkg_types="", min_cppstd="",
                         domains=f[8][:80], gh_language="C++", D=None, awesome=False, desc=f[9])
    # pre-rules
    excl = Counter()
    elig = []
    for u in units.values():
        if u["url"].replace("https://", "") in E11:
            excl[(u["domain"], "E11")] += 1
            continue
        if u["cls"] not in ("cpp-declared", "cpp-gh"):
            excl[(u["domain"], "lang:" + u["cls"])] += 1
            continue
        if u["fork"].lower() == "true":
            excl[(u["domain"], "E1")] += 1
            continue
        if u["pushed"] and "1971" < u["pushed"][:4] and u["pushed"][:10] < "2011-09-01":
            excl[(u["domain"], "E5")] += 1
            continue
        if u["domain"] in ("H", "A") and E6.search(u["url"] + " " + u.get("desc", "")):
            excl[(u["domain"], "E6")] += 1
            continue
        elig.append(u)
    # strata
    for dom in ("R", "A", "H"):
        us = [u for u in elig if u["domain"] == dom]
        meas = "D" if dom == "R" else "stars"
        t, cut = tiers([u[meas] or 0 for u in us])
        print(f"# domain {dom}: tier cut-offs on {meas} (T1>=, T2>=, T3>): {cut}", file=sys.stderr)
        for u in us:
            u["stratum"] = t(u[meas])
            u["measure"] = meas
    for u in elig:
        if u["domain"] == "D":
            u["stratum"] = next(s for s in D_SRC if s in u["sources"])
            u["measure"] = "stars"
    N = Counter((u["domain"], u["stratum"]) for u in elig)
    print("# exclusions:", dict(excl), file=sys.stderr)
    print("# N_h:", dict(N), file=sys.stderr)
    cols = ["provisional", "language", "frame_domain", "frame_source", "all_sources", "repository_url",
            "package_or_project_names", "stratum_popularity_or_source", "popularity_measure", "popularity_value",
            "lang_class", "gh_language_2022", "pkg_types", "min_cppstd_declared", "domain_hint", "in_awesome_cpp",
            "N_h", "n_h", "pi_i", "w_i", "prn", "seed", "draw_order_in_stratum", "outcome", "head_sha_ls_remote"]
    w = csv.writer(sys.stdout)
    w.writerow(cols)
    for (dom, st), n_h in ALLOC.items():
        us = sorted((u for u in elig if u["domain"] == dom and u["stratum"] == st), key=lambda u: prn(u["url"]))
        taken, order = 0, 0
        for u in us:
            if taken >= n_h:
                break
            order += 1
            sha = resolves(u["url"]) if verify else "unverified"
            outcome = "SELECTED" if sha else "INEL-E10(ls-remote failed)"
            if sha:
                taken += 1
            first = next((s for s in (R_SRC + D_SRC + A_SRC) if s in u["sources"]), u["sources"][0])
            Nh = N[(dom, st)]
            pi = n_h / Nh
            val = u["D"] if u["measure"] == "D" else u["stars"]
            w.writerow(["yes", "C++", dom, first, ",".join(u["sources"]), u["url"], u["names"][:150], st, u["measure"],
                        "" if val is None else val, u["cls"], u["gh_language"], u["pkg_types"][:80], u["min_cppstd"],
                        u["domains"][:60], u["awesome"], Nh, n_h, f"{pi:.6g}", f"{1 / pi:.6g}", f"{prn(u['url']):.12f}",
                        SEED, order, outcome, sha])


if __name__ == "__main__":
    main()
