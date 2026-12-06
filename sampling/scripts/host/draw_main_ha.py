#!/usr/bin/env python3
"""Main-study draw of the application (A) and host-level (H) components for Rust,
Swift and Julia (main-study/sampling-plan.md 4.1, 4.3, 9; D-008, D-010).

Frames as in the pilot (draw_ha.py, frames/applications.md, frames/host-level.md),
snapshot 2026-12-06:
  A  homebrew, debian-stable, flathub (GitHub label L), JOSS / macOS-app list /
     iOS-app list (Swift) / RSD (declared L); units in L's registry frame removed
     (priority R > A); the curated lists' own repositories removed.
  H1 ClickHouse `repos` snapshot, label L, non-fork, minus registry and A units.
  H2 GH Archive creation-event sample 2022-07-19 .. 2025-09 (h2_sample.py output),
     language L, minus registry/A/H1 units.
Pre-rules: pilot units (main_common.pilot_keys), E11, E1, E5, E6-v2 on names only
(D-008). Strata: A and H1 by 2022-stars tier (common.assign_tiers), H2 one stratum.
Planned n_h from the plan's table 4.1; H's total is split between H1 and H2 in
proportion to N_H1 : Nhat_H2 when H2 has at least 5 eligible units (then at least 5
in H2), otherwise H2 is a coverage gap. Rows per stratum: PRN order
(common.prn(SEED, language, unit_key)), first 3*n_h (whole stratum if smaller).

Usage: python3 -I draw_main_ha.py LANG H2_TSV OUTDIR
"""
import csv
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from common import assign_tiers  # noqa: E402
from main_common import (SEED, prn, canon, e6_name, pilot_keys, power_allocation, write_stratum_rows,  # noqa: E402
                         write_csv, sha256_file)
from domain_rules import label  # noqa: E402
from clickhouse import lookup_repos  # noqa: E402
from draw_ha import a_sources, LABEL, STABLE, E11, LIST_SELF, WORK, REG  # noqa: E402

PLAN_A = {"T1": 5, "T2": 5, "T3": 5, "T4": 5}
PLAN_H = {"rust": {"T1": 5, "T2": 5, "T3": 15, "T4": 12},
          "swift": {"T1": 5, "T2": 16, "T3": 52, "T4": 52},
          "julia": {"T1": 5, "T2": 5, "T3": 17, "T4": 14}}
H2_LANG = {"rust": "rust", "swift": "swift", "julia": "julia"}
EXTRA = ["x_lang_evidence", "x_gh_language_2022", "x_names", "x_pi_note", "x_h2_period", "x_apple_only_imports"]


def main():
    lang, h2_p, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
    L = LABEL[lang]
    pilot = pilot_keys()
    reg_p = f"{REG}/{lang}-frame.csv"
    reg_keys = {r["unit_key"] for r in csv.DictReader(open(reg_p, encoding="utf-8"))}
    host_p = f"{WORK}/host_{L}.tsv"
    host = {}
    for line in open(host_p, encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        if len(f) >= 10:
            host[canon("https://github.com/" + f[0])] = f
    A = {}
    for src, url, decl, name in a_sources(lang):
        cu = canon(url)
        if not cu:
            continue
        u = A.setdefault(cu, {"sources": [], "decl": set(), "names": []})
        if src not in u["sources"]:
            u["sources"].append(src)
        u["names"].append(f"{src}:{name}"[:60])
        if decl is not None:
            u["decl"].add(decl)
    gh = [k.split("github.com/", 1)[1] for k in A if k.startswith("https://github.com/")]
    meta = lookup_repos(gh, cols="full_name, language, stargazers_count, fork, pushed_at, arrayStringConcat(topics, ','), "
                                 "replaceRegexpAll(description, '[\\t\\n\\r]', ' ')")
    excl = Counter()
    units = []
    for cu, u in A.items():
        m = meta.get(cu.split("github.com/", 1)[1]) if cu.startswith("https://github.com/") else None
        lab = m[1] if m else ""
        if True in u["decl"]:
            ev = "declared:" + ",".join(s for s in u["sources"] if s in ("joss", "osmacapps", "osiosapps", "rsd"))
        elif lab == L:
            ev = "gh-label-2022"
        else:
            continue
        if cu in reg_keys:
            excl["A:in-registry(priority)"] += 1
            continue
        if cu in LIST_SELF:
            excl["A:list-self-reference"] += 1
            continue
        units.append(dict(unit_key=cu, domain="A", sources=u["sources"], names=";".join(u["names"])[:200],
                          app_names=[n.split(":", 1)[1] for n in u["names"]],
                          stars=int(m[2]) if m else None, fork=(m[3] if m else "false"), pushed=(m[4] if m else ""),
                          topics=(m[5] if m else ""), desc=(m[6] if m else ""), lab=lab, ev=ev))
    a_keys = {u["unit_key"] for u in units}
    for cu, f in host.items():
        if cu in LIST_SELF or cu in reg_keys or cu in a_keys:
            excl["H1:priority/list"] += 1
            continue
        units.append(dict(unit_key=cu, domain="H1", sources=["clickhouse-repos-2022"], names=f[0], app_names=[],
                          stars=int(f[1]), fork="false", pushed=f[5], topics=f[8], desc=f[9], lab=L, ev="gh-label-2022"))
    elig = []
    for u in units:
        d = u["domain"]
        if u["unit_key"] in pilot:
            excl[f"{d}:PILOT"] += 1
            continue
        if u["unit_key"] in E11[lang]:
            excl[f"{d}:E11"] += 1
            continue
        if str(u["fork"]).lower() == "true":
            excl[f"{d}:E1"] += 1
            continue
        if u["pushed"] and u["pushed"][:4] > "1971" and u["pushed"][:10] < STABLE[lang]:
            excl[f"{d}:E5"] += 1
            continue
        if e6_name(u["unit_key"].rsplit("/", 1)[-1], *u["app_names"]):
            excl[f"{d}:E6-v2-names"] += 1
            continue
        elig.append(u)
    for d in ("A", "H1"):
        us = [u for u in elig if u["domain"] == d]
        for u in us:
            u["s"] = u["stars"] or 0
        assign_tiers(us, "s")
        for u in us:
            u["stratum"] = f"{d}|{u['tier']}"
    N = Counter(u["stratum"] for u in elig)
    alloc = {f"A|{t}": min(n, N.get(f"A|{t}", 0)) for t, n in PLAN_A.items()}
    alloc.update({f"H1|{t}": n for t, n in PLAN_H[lang].items()})
    # ---- H2
    h2_units, h2_meta = [], None
    if h2_p != "-" and os.path.exists(h2_p):
        rows = list(csv.DictReader(open(h2_p, encoding="utf-8"), delimiter="\t"))
        per = {}
        for r in rows:
            per.setdefault(r["period"], {"U": int(r["U_p"]), "n": int(r["n_p"]), "e": 0, "lang": 0})
        known = {u["unit_key"] for u in units} | reg_keys
        for r in rows:
            if r["language"] != H2_LANG[lang]:
                continue
            per[r["period"]]["lang"] += 1
            ok = (r["status"] in ("eco", "noeco:exists", "eco+exists") and str(r["fork"]).lower() != "true"
                  and r["unit_key"] not in pilot and r["unit_key"] not in known
                  and not e6_name(r["unit_key"].rsplit("/", 1)[-1]))
            if ok:
                per[r["period"]]["e"] += 1
                h2_units.append(dict(unit_key=r["unit_key"], domain="H2", sources=["gharchive-create-2022-2025"],
                                     names=r["repo"], stars=int(r["stars"]) if r["stars"] not in ("", "None") else None,
                                     topics="", desc="", lab=r["label"], ev="h2:" + r["status"], period=r["period"],
                                     pi_name=float(r["pi_name"]), stratum="H2|all", tier=""))
        h2_meta = dict(per=per, e=len(h2_units), Nhat=sum(p["U"] * p["e"] / p["n"] for p in per.values()))
    nH = sum(PLAN_H[lang].values())
    NH1 = sum(v for k, v in N.items() if k.startswith("H1|"))
    h2_n = 0
    if h2_meta and h2_meta["e"] >= 5:
        h2_n = min(h2_meta["e"], max(5, round(nH * h2_meta["Nhat"] / (NH1 + h2_meta["Nhat"]))))
        alloc.update(power_allocation({k: v for k, v in N.items() if k.startswith("H1|")}, nH - h2_n))
        alloc["H2|all"] = h2_n
        N["H2|all"] = round(h2_meta["Nhat"])
    print(f"# {lang} exclusions {dict(excl)}", file=sys.stderr)
    print(f"# {lang} N_h {dict(N)}", file=sys.stderr)
    print(f"# {lang} allocation {alloc}", file=sys.stderr)
    if h2_meta:
        print(f"# {lang} H2: eligible {h2_meta['e']}, Nhat {h2_meta['Nhat']:.0f}, n {h2_n}, per {h2_meta['per']}",
              file=sys.stderr)
    a_file = f"{WORK}/main/{lang}-A-frame.tsv"
    with open(a_file, "w", encoding="utf-8") as fh:
        fh.write("unit_key\tsources\tevidence\tstars_2022\tgh_language_2022\n")
        for u in sorted((x for x in units if x["domain"] == "A"), key=lambda x: x["unit_key"]):
            fh.write(f"{u['unit_key']}\t{','.join(u['sources'])}\t{u['ev']}\t{u['stars']}\t{u['lab']}\n")
    fsha = {"A": sha256_file(a_file) + ";" + sha256_file(reg_p),
            "H1": sha256_file(host_p) + ";" + sha256_file(reg_p) + ";" + sha256_file(a_file)}
    if h2_meta:
        fsha["H2"] = sha256_file(h2_p)

    def prep(u):
        dom, _ = label(keywords=[x for x in (u["topics"] or "").split(",") if x], description=u["desc"] or "",
                       name=u["unit_key"].rsplit("/", 1)[-1])
        u.update(frame_source=u["sources"][0], all_sources=",".join(u["sources"]), package_names="",
                 popularity_measure="stars_2022" if u["domain"] != "H2" else "none",
                 popularity_value="" if u["stars"] is None else u["stars"], domain_prov=dom, era="",
                 lib_app_hint=("research" if lang == "julia" else "app") if u["domain"] == "A" else "",
                 x_lang_evidence=u["ev"], x_gh_language_2022=u["lab"], x_names=str(u["names"])[:150])
        return u

    out = {"A": [], "H": []}
    for st in sorted(alloc):
        n_h = alloc[st]
        if st == "H2|all":
            us = [prep(u) for u in h2_units]
            rows = write_stratum_rows(us, lang, "H", st, N[st], n_h, fsha["H2"], EXTRA, whole=True)
            for r, u in zip(rows, sorted(us, key=lambda x: x["_prn"])):
                pi = u["pi_name"] * n_h / h2_meta["e"]
                r.update(pi_i=f"{pi:.6g}", w_i=f"{1 / pi:.6g}", x_h2_period=u["period"],
                         x_pi_note="two-phase: (n_p/U_p) x (n_H2 / eligible H2 units found); N_h estimated")
            out["H"] += rows
            continue
        d = st.split("|")[0]
        us = [prep(u) for u in elig if u["stratum"] == st]
        rows = write_stratum_rows(us, lang, "H" if d == "H1" else d, st, N[st], n_h, fsha[d], EXTRA,
                                  whole=(N[st] <= 3 * n_h))
        for r in rows:
            r["x_pi_note"] = ("stratum taken whole (certainty)" if N[st] <= n_h else
                              "n_h/N_h before the walk; corrected by the walk's eligible share (plan 9)")
        out["A" if d == "A" else "H"] += rows
    for part, rows in out.items():
        write_csv(os.path.join(outdir, f"{lang}-{part}.csv"), rows, EXTRA)
        print(f"# {lang}: wrote {lang}-{part}.csv ({len(rows)} rows)", file=sys.stderr)


if __name__ == "__main__":
    main()
