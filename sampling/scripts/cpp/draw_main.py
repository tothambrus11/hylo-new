#!/usr/bin/env python3
"""Main-study draw of the C++ repository sample (main-study/sampling-plan.md 4, 9;
decisions D-008, D-010, D-012, D-025; design.md v3 rulings R1-R6).

Inputs (frames built 2026-12-06 by the scripts in this directory, see frames/cpp.md):
  UNION_TSV, DEPS_TSV, FRAMES_DIR, HOST_TSV  as for draw_pilot.py
  H2_TSV  output of ../host/h2_sample.py (optional; '-' for none)
  OUTDIR  main-study/sample/
Writes cpp-takeall.csv, cpp-R.csv, cpp-D.csv, cpp-A.csv, cpp-H.csv, cpp-U.csv in the
common schema (design.md 6.5) and prints the allocation to stderr.

Steps
1. Units: registry packages are aggregated to repository units by canonical URL
   (union_frame.py); D_i = distinct (registry, dependent) pairs over the unit's
   packages, dependents with the same repository owner excluded (design 1.3).
2. Pre-rules: processed pilot units (the 160 rows of pilot/units.csv, D-026) removed by
   canonical URL, except that a pilot unit falling in the take-all stratum stays as a
   certainty unit with pilot_overlap = 1; E11; E1 (fork flag); E5 (last push before
   2011-09-01); E6-v2 on repository and package NAMES only (D-008); language screen
   (D-010): positive other-language and C labels out, unknown language to U. Where
   sources declare both C and C++ (72 union units, e.g. zlib: Spack cxx, Conan C-only),
   the GitHub label decides (deviation from union_frame.py's "C++ wins" rule).
3. Take-all: R units ranked by D_i (ties by PRN); K50 = smallest K holding 50% of
   total D over the eligible R frame; K = min(K50, int(0.15 * (194 + 30))) = min(K50, 33)
   (the plan's cap formula, sampling_plan.py line 342). Written whole.
4. Tiers within frame domain by common.assign_tiers (R: D_i, stars tie-break; A, H1:
   2022 stars); D by catalogue.
5. Allocation of n_free = 227 - K: the plan's table 4.1 (power q = 0.75, at least 5);
   H goes to H1 in full (D-027). H2 is a supplementary stratum (frame domain H2,
   supplementary = 1): every eligible unit of the H2 measurement sample, written to
   cpp-H2.csv. C-labelled check stratum CHK (20 units) in cpp-CHK.csv.
6. Each stratum: units in PRN order (common.prn with SEED), first 3*n_h written
   (whole stratum if smaller), pi = n_h / N_h before the walk (the walk corrects N_h).
   U: 20 units (plan 4.1), weighted, kept if eligible.

Usage: python3 -I draw_main.py UNION_TSV DEPS_TSV FRAMES_DIR HOST_TSV H2_TSV OUTDIR
"""
import csv
import math
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from common import assign_tiers  # noqa: E402
from main_common import (SEED, prn, canon, e6_name, pilot_keys, power_allocation, write_stratum_rows,  # noqa: E402
                         write_csv, sha256_file)
from domain_rules import label  # noqa: E402

LANG = "cpp"
R_SRC, D_SRC = ["conan", "vcpkg"], ["spack", "ros2-jazzy", "arduino"]
A_SRC = ["homebrew", "debian-stable", "flathub", "osgameclones", "kde", "joss"]
E11 = {"https://github.com/llvm/llvm-project", "https://github.com/gcc-mirror/gcc", "https://github.com/microsoft/stl",
       "https://github.com/llvm-mirror/libcxx", "https://github.com/llvm/llvm-project-release-prs"}
N_LABELLED = 227
CAP_K = int(0.15 * (194 + 30))
N_U = 20
N_CHK = 20
PLAN_ALLOC = {"R|T1": 5, "R|T2": 5, "R|T3": 5, "R|T4": 5, "D|arduino": 8, "D|ros2-jazzy": 5, "D|spack": 5,
              "A|T1": 5, "A|T2": 5, "A|T3": 5, "A|T4": 5, "H1|T1": 5, "H1|T2": 17, "H1|T3": 56, "H1|T4": 58}
CONFLICTS = Counter()
EXTRA = ["x_lang_class", "x_gh_language_2022", "x_pkg_types", "x_in_awesome_cpp", "x_D_i", "x_stars_2022",
         "x_pi_note", "x_h2_period", "x_apple_only_imports"]


def lib_app(pkg_types, dom):
    if "application" in pkg_types:
        return "app"
    if any(x in pkg_types for x in ("library", "header-library", "static-library", "shared-library")):
        return "lib"
    return "app" if dom == "A" else ""


def main():
    union_p, deps_p, fdir, host_p, h2_p, outdir = sys.argv[1:7]
    os.makedirs(outdir, exist_ok=True)
    pilot = pilot_keys()
    # ---- dependents on repository units
    pkg_repo, pkg_names = {}, defaultdict(list)
    for src in ("vcpkg", "conan"):
        for r in csv.DictReader(open(os.path.join(fdir, src + ".tsv")), delimiter="\t"):
            if r["repo_url"]:
                cu = canon(r["repo_url"])
                pkg_repo[(src, r["name"])] = cu
                pkg_names[cu].append(r["name"])
    owner = lambda cu: "/".join(cu.split("/")[:4])
    d_sets = defaultdict(set)
    for r in csv.DictReader(open(deps_p), delimiter="\t"):
        cu = pkg_repo.get((r["registry"], r["package"]))
        if not cu:
            continue
        for dn in filter(None, r["dependent_names"].split(",")):
            dcu = pkg_repo.get((r["registry"], dn), "")
            if dcu and owner(dcu) == owner(cu):
                continue
            d_sets[cu].add((r["registry"], dn))
    host = {}
    for line in open(host_p, encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        if len(f) >= 10:
            host[canon("https://github.com/" + f[0])] = f
    # ---- units
    units = {}
    for r in csv.DictReader(open(union_p), delimiter="\t"):
        cu = canon(r["repo_url"])
        if not cu:
            continue
        srcs = r["sources"].split(",")
        dom = "R" if any(s in R_SRC for s in srcs) else "D" if any(s in D_SRC for s in srcs) else \
            "A" if any(s in A_SRC for s in srcs) else None
        if dom is None:
            continue
        if cu in units:
            units[cu]["sources"] = sorted(set(units[cu]["sources"]) | set(srcs))
            continue
        stars = int(r["stars_2022"]) if r["stars_2022"] else None
        if stars is None and "kde" in srcs:
            m = host.get("https://github.com/kde/" + cu.rsplit("/", 1)[-1])
            stars = int(m[1]) if m else None
        names = [x.split(":", 1)[1] for x in r["names"].split(";") if ":" in x]
        cls = r["cls"]
        decl = set(r["decl"].split(",")) - {""}
        if {"c", "cpp"} <= decl:
            # conflicting declarations (e.g. Spack declares cxx, Conan drops libcxx): the
            # GitHub label decides; without one the unit stays cpp-declared
            gl = r["gh_language"]
            cls = {"C++": "cpp-gh", "Cuda": "cpp-gh", "Objective-C++": "cpp-gh", "C": "c-gh", "": "cpp-declared"}.get(gl, "other-gh")
            CONFLICTS[cls] += 1
        units[cu] = dict(unit_key=cu, domain=dom, sources=srcs, names=names, cls=cls, stars=stars,
                         fork=r["fork"], pushed=r["pushed_at_2022"], pkg_types=r["pkg_types"],
                         min_cppstd=r["min_cppstd"], gh_language=r["gh_language"],
                         D=len(d_sets.get(cu, ())) if dom == "R" else 0, awesome="awesome-cpp" in srcs,
                         desc=(host[cu][9] if cu in host else ""), topics=(host[cu][8] if cu in host else ""))
    for cu, f in host.items():
        if cu not in units:
            units[cu] = dict(unit_key=cu, domain="H1", sources=["clickhouse-repos-2022"], names=[], cls="cpp-gh",
                             stars=int(f[1]), fork="false", pushed=f[5], pkg_types="", min_cppstd="", gh_language="C++",
                             D=0, awesome=False, desc=f[9], topics=f[8])
    # ---- pre-rules
    excl = Counter()
    elig, unknown, clab = [], [], []
    for u in units.values():
        d = u["domain"]
        if u["unit_key"] in pilot:
            if d == "R":
                u["pilot_overlap"] = 1   # kept only if it falls in the take-all stratum (D-026)
            else:
                excl[(d, "PILOT")] += 1
                continue
        if u["unit_key"] in E11:
            excl[(d, "E11")] += 1
            continue
        if str(u["fork"]).lower() == "true":
            excl[(d, "E1")] += 1
            continue
        if u["pushed"] and "1971" < u["pushed"][:4] and u["pushed"][:10] < "2011-09-01":
            excl[(d, "E5")] += 1
            continue
        if e6_name(u["unit_key"].rsplit("/", 1)[-1], *u["names"]):
            excl[(d, "E6-v2-names")] += 1
            continue
        if u["cls"] in ("other-gh", "c-gh", "c-declared", "unknown") and u.get("pilot_overlap"):
            excl[(d, "PILOT")] += 1
            continue
        if u["cls"] == "other-gh":
            excl[(d, "screen:other-gh")] += 1
            continue
        if u["cls"] in ("c-gh", "c-declared"):
            excl[(d, "screen:" + u["cls"] + "->CHK")] += 1
            clab.append(u)
            continue
        if u["cls"] == "unknown":
            excl[(d, "screen:unknown->U")] += 1
            unknown.append(u)
            continue
        elig.append(u)
    # ---- take-all
    R = [u for u in elig if u["domain"] == "R"]
    R.sort(key=lambda u: (-u["D"], prn(SEED, LANG, u["unit_key"])))
    Dtot = sum(u["D"] for u in R)
    cum, K50 = 0, 0
    for i, u in enumerate(R, 1):
        cum += u["D"]
        if cum >= 0.5 * Dtot:
            K50 = i
            break
    K = min(K50, CAP_K)
    take = R[:K]
    # D-026: processed pilot units stay in the take-all stratum (flagged); elsewhere excluded
    pilot_in_take = [u["unit_key"] for u in take if u.get("pilot_overlap")]
    for u in R[K:]:
        if u.get("pilot_overlap"):
            excl[("R", "PILOT")] += 1
    elig = [u for u in elig if not (u.get("pilot_overlap") and u["unit_key"] not in {t["unit_key"] for t in take})]
    R = [u for u in R if not (u.get("pilot_overlap") and u["unit_key"] not in {t["unit_key"] for t in take})]
    take_share = sum(u["D"] for u in take) / Dtot
    take_keys = {u["unit_key"] for u in take}
    print(f"# take-all: R repository units {len(R)}, total D {Dtot}, K50 {K50}, cap {CAP_K}, K {K}, "
          f"share of D {take_share:.3f}, largest unit share {R[0]['D'] / Dtot:.3f}", file=sys.stderr)
    print(f"# take-all units that were processed pilot units (pilot_overlap=1): {pilot_in_take}", file=sys.stderr)
    # ---- tiers and strata
    for u in elig + unknown:
        u["s"] = u["stars"] or 0
    Rrest = [u for u in R if u["unit_key"] not in take_keys]
    assign_tiers(Rrest, "D", "s")
    for d in ("A", "H1"):
        assign_tiers([u for u in elig if u["domain"] == d], "s")
    for u in elig:
        if u["domain"] == "D":
            u["stratum"] = "D|" + next(s for s in D_SRC if s in u["sources"])
        elif u["unit_key"] in take_keys:
            u["stratum"] = "TA|D"
        else:
            u["stratum"] = f"{u['domain']}|{u['tier']}"
    # tiers recorded (not strata) for D, U and take-all units: stars over the pooled frame
    pool_t = [dict(s=u["s"]) for u in elig + unknown]
    assign_tiers(pool_t, "s")
    for u, t in zip(elig + unknown, pool_t):
        if u["domain"] == "D" or u["unit_key"] in take_keys or u.get("cls") == "unknown":
            u["tier"] = t["tier"]
    N = Counter(u["stratum"] for u in elig if u["stratum"] != "TA|D")
    # ---- H2
    h2_units, h2_meta = [], {}
    if h2_p != "-" and os.path.exists(h2_p):
        rows = list(csv.DictReader(open(h2_p, encoding="utf-8"), delimiter="\t"))
        per = {}
        for r in rows:
            per.setdefault(r["period"], {"U": int(r["U_p"]), "n": int(r["n_p"]), "e": 0, "pi": float(r["pi_name"])})
        known = set(units)
        for r in rows:
            ok = (r["language"] == LANG and r["status"] in ("eco", "noeco:exists", "eco+exists")
                  and str(r["fork"]).lower() != "true" and r["unit_key"] not in pilot and r["unit_key"] not in known
                  and not e6_name(r["unit_key"].rsplit("/", 1)[-1]))
            if ok:
                per[r["period"]]["e"] += 1
                h2_units.append(dict(unit_key=r["unit_key"], domain="H2", sources=["gharchive-create-2022-2025"],
                                     names=[], cls="h2:" + r["status"], stars=int(r["stars"]) if r["stars"] not in ("", "None") else None,
                                     pkg_types="", min_cppstd="", gh_language=r["label"], D=0, awesome=False, desc="",
                                     topics="", tier="", stratum="H2|all", period=r["period"], pi_name=float(r["pi_name"]),
                                     head=r["head"]))
        Nhat_H2 = sum(p["U"] * p["e"] / p["n"] for p in per.values())
        h2_meta = dict(per=per, Nhat=Nhat_H2, e=len(h2_units))
    # ---- allocation
    # D-027: primary frame R, D, A, H1 with the plan's table 4.1 allocation (H to H1 in
    # full); H2 is a supplementary stratum (all eligible units found, supplementary = 1).
    n_free = N_LABELLED - K
    alloc = {k: min(v, N.get(k, 0)) for k, v in PLAN_ALLOC.items()}
    assert sum(PLAN_ALLOC.values()) == n_free, (sum(PLAN_ALLOC.values()), n_free)
    h2_n = 0
    if h2_meta and h2_meta["e"] > 0:
        h2_n = h2_meta["e"]
        alloc["H2|all"] = h2_n
        N["H2|all"] = round(h2_meta["Nhat"])
    print("# C/C++ declaration conflicts resolved by GitHub label:", dict(CONFLICTS), file=sys.stderr)
    print("# exclusions:", dict(excl), file=sys.stderr)
    print("# N_h:", dict(N), file=sys.stderr)
    print("# allocation:", dict(alloc), "sum", sum(alloc.values()) + K, file=sys.stderr)
    if h2_meta:
        print(f"# H2: eligible found {h2_meta['e']}, Nhat {h2_meta['Nhat']:.0f}, n {h2_n}, periods {h2_meta['per']}",
              file=sys.stderr)
    fsha = ";".join(sha256_file(p) for p in (union_p, host_p, deps_p))

    def prep(u, measure):
        dom, _ = label(keywords=[x for x in (u["topics"] or "").split(",") if x], description=u["desc"] or "",
                       name=u["unit_key"].rsplit("/", 1)[-1])
        u.update(frame_source=next((s for s in R_SRC + D_SRC + A_SRC if s in u["sources"]), u["sources"][0]),
                 all_sources=",".join(u["sources"]),
                 package_names=";".join(sorted(set(pkg_names.get(u["unit_key"], []) or
                                                   (u["names"] if u["domain"] in ("R", "D") else []))))[:200],
                 popularity_measure=measure,
                 popularity_value=(u["D"] if measure == "D_i" else ("" if u["stars"] is None else u["stars"])),
                 domain_prov=dom, era=f"C++{u['min_cppstd']}(min,declared)" if u["min_cppstd"] else "",
                 lib_app_hint=lib_app(u["pkg_types"], u["domain"]), x_lang_class=u["cls"],
                 x_gh_language_2022=u["gh_language"], x_pkg_types=u["pkg_types"][:80], x_in_awesome_cpp=u["awesome"],
                 x_D_i=u["D"], x_stars_2022="" if u["stars"] is None else u["stars"])
        return u

    out = defaultdict(list)
    # take-all (whole, pi = 1)
    for u in take:
        prep(u, "D_i")
    out["takeall"] = write_stratum_rows(take, LANG, "R", "TA|D", K, K, fsha, EXTRA, whole=True, pi_override=1.0)
    for r in out["takeall"]:
        r["x_pi_note"] = "take-all census; not walked, ineligible units recorded and not replaced"
    for st in sorted(N):
        n_h = alloc.get(st, 0)
        if st == "H2|all":
            us = [prep(u, "none") for u in h2_units]
            for u in us:
                u["supplementary"] = 1
            rows = write_stratum_rows(us, LANG, "H2", st, N[st], n_h, fsha + ";" + sha256_file(h2_p), EXTRA, whole=True)
            for r, u in zip(rows, sorted(us, key=lambda x: x["_prn"])):
                pi = u["pi_name"] * n_h / h2_meta["e"]
                r.update(pi_i=f"{pi:.6g}", w_i=f"{1 / pi:.6g}", x_h2_period=u["period"],
                         x_pi_note=("supplementary (D-027); two-phase: (n_p/U_p) x (n_H2 / eligible H2 units found); "
                                    "N_h = sum over periods of U_p x eligible_p / n_p"))
            out["H2"] += rows
            continue
        us = [prep(u, "D_i" if st.startswith("R|") else "stars_2022") for u in elig if u["stratum"] == st]
        dom = st.split("|")[0]
        rows = write_stratum_rows(us, LANG, "H" if dom == "H1" else dom, st, N[st], n_h, fsha, EXTRA,
                                  whole=(N[st] <= 3 * n_h))
        for r in rows:
            r["x_pi_note"] = "n_h/N_h before the walk; corrected by the walk's eligible share (plan 9)"
        out[{"R": "R", "D": "D", "A": "A", "H1": "H"}[dom]] += rows
    # U check stratum
    for u in unknown:
        u["stratum"] = "U|unknown"
        prep(u, "stars_2022")
    out["U"] = write_stratum_rows(unknown, LANG, "U", "U|unknown", len(unknown), N_U, fsha, EXTRA)
    for r in out["U"]:
        r["x_pi_note"] = "check stratum: classified after drawing, kept and weighted if eligible (INEL-E12 otherwise)"
    # C-labelled check stratum (D-010, coordinator ruling 2026-12-06): 20 units
    pool_c = [dict(s=u["stars"] or 0) for u in clab]
    assign_tiers(pool_c, "s")
    for u, t in zip(clab, pool_c):
        u["stratum"], u["tier"] = "CHK|c-labelled", t["tier"]
        prep(u, "stars_2022")
    rows = write_stratum_rows(clab, LANG, "CHK", "CHK|c-labelled", len(clab), N_CHK, fsha, EXTRA)
    for r, u in zip(rows, sorted(clab, key=lambda x: x["_prn"])):
        r["frame_domain"] = u["domain"]
        r["x_pi_note"] = ("C-labelled check stratum: frame_domain = owning domain; classified after drawing, "
                          "kept and weighted if C++ >= L_min (INEL-E12 otherwise)")
    out["CHK"] = rows
    for part, rows in out.items():
        write_csv(os.path.join(outdir, f"cpp-{part}.csv"), rows, EXTRA)
        print(f"# wrote cpp-{part}.csv: {len(rows)} rows", file=sys.stderr)


if __name__ == "__main__":
    main()
