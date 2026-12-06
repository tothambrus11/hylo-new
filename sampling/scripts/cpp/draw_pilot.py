#!/usr/bin/env python3
"""C++ pilot draw (design.md v3: 6.2-6.5, rulings R1, R4, R5, R6).

Inputs (built by the other scripts in this directory):
  UNION_TSV     union_frame.py output (registry/domain/application sources)
  DEPS_TSV      dependents.py output (D for vcpkg ports and Conan recipes)
  FRAMES_DIR    build_frames.py output (per-source package names -> repo)
  HOST_TSV      ClickHouse `repos` snapshot rows with language = 'C++', non-fork
Output: CSV in the common schema (design.md 6.5) to stdout; stratum table to stderr.

Frame domains, disjoint by priority R > D > A > H (ruling R1):
  R  conan, vcpkg                 D  spack, ros2-jazzy, arduino (stratum = source)
  A  homebrew, debian-stable, flathub, osgameclones, kde, joss
  H  ClickHouse GitHub `repos` snapshot (language C++), not in R/D/A
  U  language-unknown check stratum (ruling R5): R/D/A units with union class
     `unknown`; 10 drawn, classified after drawing (x_check_census).
Check sample CHK (ruling R5): 10 units from R/D/A positively labelled C
  (`c-gh`, `c-declared`); stratum `CHK|c-labelled`, frame_domain = the unit's domain.
awesome-cpp membership is a covariate only.

Pre-clone rules: positive other-language classification excluded (classes
other-gh; C-labelled units leave the main strata and feed CHK); E1 forks; E5 last
push before 2011-09-01 where known; E6-v2 (common.E6_PATTERN) on repository name
and description in every frame domain; E11 language implementations.
Allocation (40 main units): R 12 = 3 per popularity tier (D_i, same-owner
dependents excluded); D 8 = spack 3, arduino 3, ros2 2; A 10 and H 10 = tiers by
2022 stars 2/2/3/3; plus U 10 and CHK 10. Within a stratum: PRN order
(common.prn), first n_h units whose URL resolves (draw_sample.resolve, git
ls-remote) are taken; pi = n_h / N_h (N_h after pre-rules).

Tier function: kept from the first C++ draw (value cut-offs at the 1/10/50%
order statistics, zero -> T4), not common.assign_tiers, so that R/A/H strata stay
as drawn on 2026-12-06; see pilot/README.md.

Usage: python3 -I draw_pilot.py UNION_TSV DEPS_TSV FRAMES_DIR HOST_TSV [--no-verify] > cpp.csv
"""
import csv
import hashlib
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from common import canonical_url as _canon, prn as _prn, E6_PATTERN  # noqa: E402
from draw_sample import resolve, CORE  # noqa: E402
from domain_rules import label  # noqa: E402

SEED = "D3-pilot-2026-12-06"
LANG = "cpp"
R_SRC, D_SRC = ["conan", "vcpkg"], ["spack", "ros2-jazzy", "arduino"]
A_SRC = ["homebrew", "debian-stable", "flathub", "osgameclones", "kde", "joss"]
E11 = {"https://github.com/llvm/llvm-project", "https://github.com/gcc-mirror/gcc", "https://github.com/microsoft/stl",
       "https://github.com/llvm-mirror/libcxx", "https://github.com/llvm/llvm-project-release-prs"}
ALLOC = {
    ("R", "T1"): 3, ("R", "T2"): 3, ("R", "T3"): 3, ("R", "T4"): 3,
    ("D", "spack"): 3, ("D", "arduino"): 3, ("D", "ros2-jazzy"): 2,
    ("A", "T1"): 2, ("A", "T2"): 2, ("A", "T3"): 3, ("A", "T4"): 3,
    ("H", "T1"): 2, ("H", "T2"): 2, ("H", "T3"): 3, ("H", "T4"): 3,
    ("U", "unknown"): 10, ("CHK", "c-labelled"): 10,
}
EXTRA = ["x_lang_class", "x_gh_language_2022", "x_pkg_types", "x_in_awesome_cpp", "x_domain_hint",
         "x_domain_rule", "x_check_census"]


def canonical_url(u):
    c, _ = _canon(u)
    return c or ""


def prn(key):
    return _prn(SEED, LANG, key)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def tiers(values):
    """T1 top 1%, T2 1-10%, T3 10-50%, T4 bottom 50% (ties at zero -> T4)."""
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


def era_of(min_cppstd):
    return f"C++{min_cppstd}(min,declared)" if min_cppstd else ""


def lib_app(u):
    p = u["pkg_types"]
    if "application" in p:
        return "app"
    if any(x in p for x in ("library", "header-library", "static-library", "shared-library")):
        return "lib"
    if u["domain"] == "A":
        return "app"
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
    host = {}
    for line in open(host_p, encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        if len(f) < 10:
            continue
        host[canonical_url("https://github.com/" + f[0])] = f
    units = {}
    for r in csv.DictReader(open(union_p), delimiter="\t"):
        cu = canonical_url(r["repo_url"])
        if not cu:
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
        hm = host.get(cu)
        if cu in units:  # two raw URLs with the same canonical key: merge sources
            units[cu]["sources"] = sorted(set(units[cu]["sources"]) | set(srcs))
            continue
        units[cu] = dict(url=cu, domain=dom, sources=srcs, names=r["names"], cls=r["cls"], stars=stars,
                         fork=r["fork"], pushed=r["pushed_at_2022"], pkg_types=r["pkg_types"],
                         min_cppstd=r["min_cppstd"], domains=r["domains"], gh_language=r["gh_language"],
                         D=d_repo.get(cu, 0) if dom == "R" else None, awesome="awesome-cpp" in srcs,
                         desc=(hm[9] if hm else ""), topics=(hm[8] if hm else ""))
    for cu, f in host.items():
        if cu in units:
            continue
        units[cu] = dict(url=cu, domain="H", sources=["clickhouse-repos-2022"], names=f[0], cls="cpp-gh",
                         stars=int(f[1]), fork="false", pushed=f[5], pkg_types="", min_cppstd="",
                         domains="", gh_language="C++", D=None, awesome=False, desc=f[9], topics=f[8])
    excl = Counter()
    elig, unknown, clab = [], [], []
    for u in units.values():
        d = u["domain"]
        if u["url"] in E11:
            excl[(d, "E11")] += 1
            continue
        if u["fork"].lower() == "true":
            excl[(d, "E1")] += 1
            continue
        if u["pushed"] and "1971" < u["pushed"][:4] and u["pushed"][:10] < "2011-09-01":
            excl[(d, "E5")] += 1
            continue
        if E6_PATTERN.search(u["url"].rsplit("/", 1)[-1]) or E6_PATTERN.search(u["desc"] or ""):
            excl[(d, "E6-v2")] += 1
            continue
        if u["cls"] == "other-gh":
            excl[(d, "lang:other")] += 1
            continue
        if u["cls"] in ("c-gh", "c-declared"):
            excl[(d, "lang:C->CHK pool")] += 1
            clab.append(u)
            continue
        if u["cls"] == "unknown":
            excl[(d, "lang:unknown->U pool")] += 1
            unknown.append(u)
            continue
        elig.append(u)
    for dom in ("R", "A", "H"):
        us = [u for u in elig if u["domain"] == dom]
        meas = "D" if dom == "R" else "stars"
        t, cut = tiers([u[meas] or 0 for u in us])
        print(f"# domain {dom}: tier cut-offs on {meas} (T1>=, T2>=, T3>): {cut}", file=sys.stderr)
        for u in us:
            u["stratum"], u["measure"], u["tier"] = t(u[meas]), meas, t(u[meas])
    for u in elig:
        if u["domain"] == "D":
            u["stratum"], u["measure"], u["tier"] = next(s for s in D_SRC if s in u["sources"]), "stars", ""
    # tiers for D, U and CHK units: recorded only (stars, within the pooled frame)
    t_all, _ = tiers([u["stars"] or 0 for u in elig + unknown + clab])
    for u in [x for x in elig if x["domain"] == "D"] + unknown + clab:
        u["tier"] = t_all(u["stars"])
        u.setdefault("measure", "stars")
    for u in unknown:
        u["stratum_dom"], u["stratum"] = "U", "unknown"
    for u in clab:
        u["stratum_dom"], u["stratum"] = "CHK", "c-labelled"
    for u in elig:
        u["stratum_dom"] = u["domain"]
    pool = elig + unknown + clab
    N = Counter((u["stratum_dom"], u["stratum"]) for u in pool)
    print("# exclusions:", dict(excl), file=sys.stderr)
    print("# N_h:", dict(N), file=sys.stderr)
    fsha = ";".join(sha(p) for p in (union_p, host_p, deps_p))
    w = csv.DictWriter(sys.stdout, fieldnames=CORE + EXTRA)
    w.writeheader()
    order = 0
    for (sd, st), n_h in ALLOC.items():
        us = sorted((u for u in pool if u["stratum_dom"] == sd and u["stratum"] == st), key=lambda u: prn(u["url"]))
        taken = 0
        Nh = N[(sd, st)]
        for rank, u in enumerate(us, 1):
            if taken >= n_h:
                break
            order += 1
            if verify:
                ok, detail = resolve({"unit_key": u["url"]})
            else:
                ok, detail = True, "unverified"
            outcome = "SELECTED" if ok else "INEL-E10"
            taken += bool(ok)
            first = next((s for s in (R_SRC + D_SRC + A_SRC) if s in u["sources"]), u["sources"][0])
            val = u["D"] if u.get("measure") == "D" else u["stars"]
            dom, rule = label(keywords=[x for x in (u["topics"] or "").split(",") if x],
                              description=(u["desc"] or "") + " " + (u["domains"] or ""),
                              name=u["url"].rsplit("/", 1)[-1])
            w.writerow({
                "provisional": "yes", "language": LANG, "frame_domain": u["domain"] if sd == "CHK" else sd,
                "frame_source": first, "all_sources": ",".join(u["sources"]), "unit_key": u["url"],
                "repository_url": u["url"],
                "package_names": ";".join(x.split(":", 1)[1] for x in u["names"].split(";") if ":" in x
                                          and x.split(":", 1)[0] in R_SRC + D_SRC)[:200] if u["domain"] in "RD" else "",
                "stratum": f"{sd}|{st}", "tier": u["tier"], "popularity_measure": u.get("measure", "stars"),
                "popularity_value": "" if val is None else val, "domain_prov": dom, "era": era_of(u["min_cppstd"]),
                "lib_app_hint": lib_app(u), "N_h": Nh, "n_h": n_h,
                "pi_i": f"{n_h / Nh:.6g}" if ok else "", "w_i": f"{Nh / n_h:.6g}" if ok else "",
                "prn": f"{prn(u['url']):.12f}", "seed": SEED, "stratum_rank": rank, "draw_order": order,
                "outcome": outcome, "head_sha": detail[5:] if detail.startswith("head=") else "",
                "url_check": detail, "frame_file_sha256": fsha,
                "x_lang_class": u["cls"], "x_gh_language_2022": u["gh_language"], "x_pkg_types": u["pkg_types"][:80],
                "x_in_awesome_cpp": u["awesome"], "x_domain_hint": u["domains"][:60], "x_domain_rule": rule,
                "x_check_census": "",
            })


if __name__ == "__main__":
    main()
