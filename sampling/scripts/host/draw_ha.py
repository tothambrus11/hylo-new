#!/usr/bin/env python3
"""Pilot draw of the application (A) and host-level (H) components for Rust, Swift
and Julia (design.md v3: 6.2-6.5, rulings R1, R2, R4, R6).

The registry component (R) is NOT drawn here: it is pilot-sample/<lang>.csv
(draw_sample.py). Units in the language's registry frame are removed from A and H
by the priority rule R > D > A > H (D is empty for these languages, ruling R1).

A frame (applications.md section 2), per language L, built from the per-source
files of the C++ work plus app lists:
  homebrew, debian-stable, flathub   (frames/*.tsv from scripts/cpp/build_frames.py;
                                      language = GitHub label in the 2022 snapshot)
  joss                               (declared language list contains L)
  open-source-mac-os-apps            (declared `languages` contains L)
  open-source-ios-apps               (Swift only: tag `swift`)
  research-software-directory        (repository language bytes: L >= 10%)
A unit is in L's A frame if a source declares L, or (no declaration) its GitHub
label is L. Units of other or unknown language are not (ruling R4: the unknown pool
is shared by all languages and is measured by the C++ U stratum).
H frame: ClickHouse `repos` snapshot rows with language label L, non-fork
(host-level.md 2.1), minus registry and A units.

Pre-rules: E1 (fork flag), E5 (last push before the language's stability date),
E6-v2 (common.E6_PATTERN on repository name and description), E11 (language
implementations). Strata: popularity tier by 2022 stars (common.assign_tiers);
allocation per domain T1 2, T2 2, T3 3, T4 3 (10). Short strata: all units taken,
shortfall recorded, no reallocation. PRN: common.prn(seed, language, unit_key).
Every unit is URL-checked with draw_sample.resolve (git ls-remote); failures are
INEL-E10 and replaced by the next in PRN order.

Usage: python3 -I draw_ha.py LANG OUT_CSV
  (paths of inputs are fixed below; see pilot/README.md)
"""
import csv
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from common import canonical_url, prn, E6_PATTERN, assign_tiers  # noqa: E402
from draw_sample import resolve, CORE  # noqa: E402
from domain_rules import label  # noqa: E402
from clickhouse import lookup_repos  # noqa: E402

SEED = "D3-pilot-2026-12-06"
WORK = "/home/user/research-work/sampling-cpp"
REG = "/home/user/research-work/sampling/frames"
LABEL = {"rust": "Rust", "swift": "Swift", "julia": "Julia"}
STABLE = {"rust": "2015-05-15", "swift": "2016-09-13", "julia": "2018-08-08"}
E11 = {"rust": {"https://github.com/rust-lang/rust"},
       "swift": {"https://github.com/apple/swift", "https://github.com/swiftlang/swift"},
       "julia": {"https://github.com/julialang/julia"}}
ALLOC = {"T1": 2, "T2": 2, "T3": 3, "T4": 3}
# Frame cleaning: the curated lists' own repositories appear as entries of themselves.
LIST_SELF = {"https://github.com/dkhamsing/open-source-ios-apps",
             "https://github.com/serhii-londar/open-source-mac-os-apps"}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def canon(u):
    return canonical_url(u)[0] or ""


def a_sources(lang):
    """Yield (source, url, declared_bool_or_None, name)."""
    L = LABEL[lang]
    for src in ("homebrew", "debian-stable", "flathub"):
        for r in csv.DictReader(open(f"{WORK}/frames/{src}.tsv", encoding="utf-8"), delimiter="\t"):
            yield src, r["repo_url"], None, r["name"]
    for r in csv.DictReader(open(f"{WORK}/frames/joss.tsv", encoding="utf-8"), delimiter="\t"):
        langs = r["lang_signal"][len("declared:"):].split(",")
        yield "joss", r["repo_url"], (L in langs), r["name"]
    mac = json.load(open(f"{WORK}/data/raw/mac_apps.json", encoding="utf-8"))
    for a in mac["applications"]:
        yield "osmacapps", a.get("repo_url", ""), (L.lower() in (a.get("languages") or [])), a.get("title", "")
    if lang == "swift":
        ios = json.load(open(f"{WORK}/data/raw/ios_apps.json", encoding="utf-8"))
        for p in ios["projects"]:
            yield "osiosapps", p.get("source", ""), ("swift" in (p.get("tags") or [])), p.get("title", "")
    rsd = json.load(open(f"{WORK}/data/raw/rsd.json", encoding="utf-8"))
    for s in rsd:
        for r in s.get("repository_url") or []:
            langs = r.get("languages") or {}
            tot = sum(langs.values()) or 1
            yield "rsd", r.get("url", ""), (langs.get(L, 0) / tot >= 0.10) if langs else None, s.get("brand_name", "")


def main():
    lang, out_p = sys.argv[1], sys.argv[2]
    L = LABEL[lang]
    reg_p = f"{REG}/{lang}-frame.csv"
    reg_keys = {r["unit_key"] for r in csv.DictReader(open(reg_p, encoding="utf-8"))}
    host_p = f"{WORK}/host_{L}.tsv"
    host = {}
    for line in open(host_p, encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        if len(f) >= 10:
            host[canon("https://github.com/" + f[0])] = f
    # ---- A frame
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
    afr, excl = [], Counter()
    for cu, u in A.items():
        m = meta.get(cu.split("github.com/", 1)[1]) if cu.startswith("https://github.com/") else None
        lab = m[1] if m else ""
        if True in u["decl"]:
            ev = "declared:" + ",".join(s for s in u["sources"] if s in ("joss", "osmacapps", "osiosapps", "rsd"))
        elif lab == L:
            ev = "gh-label-2022"
        else:
            continue  # not L (or unknown language)
        unit = dict(unit_key=cu, domain="A", sources=u["sources"], names=";".join(u["names"])[:200],
                    stars=int(m[2]) if m else None, fork=(m[3] if m else "false"), pushed=(m[4] if m else ""),
                    topics=(m[5] if m else ""), desc=(m[6] if m else ""), lab=lab, ev=ev)
        if cu in reg_keys:
            excl["A:in-registry(priority)"] += 1
            continue
        if cu in LIST_SELF:
            excl["A:list-self-reference"] += 1
            continue
        afr.append(unit)
    # ---- H frame
    a_keys = {u["unit_key"] for u in afr}
    hfr = []
    for cu, f in host.items():
        if cu in LIST_SELF:
            excl["H:list-self-reference"] += 1
            continue
        if cu in reg_keys:
            excl["H:in-registry(priority)"] += 1
            continue
        if cu in a_keys:
            excl["H:in-A(priority)"] += 1
            continue
        hfr.append(dict(unit_key=cu, domain="H", sources=["clickhouse-repos-2022"], names=f[0],
                        stars=int(f[1]), fork="false", pushed=f[5], topics=f[8], desc=f[9], lab=L,
                        ev="gh-label-2022"))
    # ---- pre-rules
    elig = []
    for u in afr + hfr:
        d = u["domain"]
        if u["unit_key"] in E11[lang]:
            excl[f"{d}:E11"] += 1
            continue
        if str(u["fork"]).lower() == "true":
            excl[f"{d}:E1"] += 1
            continue
        if u["pushed"] and u["pushed"][:4] > "1971" and u["pushed"][:10] < STABLE[lang]:
            excl[f"{d}:E5"] += 1
            continue
        if E6_PATTERN.search(u["unit_key"].rsplit("/", 1)[-1]) or E6_PATTERN.search(u["desc"] or ""):
            excl[f"{d}:E6-v2"] += 1
            continue
        elig.append(u)
    # A frame file (for the hash)
    a_file = f"{WORK}/pilot/{lang}-A-frame.tsv"
    os.makedirs(os.path.dirname(a_file), exist_ok=True)
    with open(a_file, "w", encoding="utf-8") as fh:
        fh.write("unit_key\tsources\tevidence\tstars_2022\tgh_language_2022\n")
        for u in sorted(afr, key=lambda x: x["unit_key"]):
            fh.write(f"{u['unit_key']}\t{','.join(u['sources'])}\t{u['ev']}\t{u['stars']}\t{u['lab']}\n")
    fsha = {"A": sha(a_file) + ";" + sha(reg_p), "H": sha(host_p) + ";" + sha(reg_p) + ";" + sha(a_file)}
    for d in ("A", "H"):
        us = [u for u in elig if u["domain"] == d]
        for u in us:
            u["s"] = u["stars"] or 0
        assign_tiers(us, "s")
    print(f"# {lang}: A frame {len(afr)} (before pre-rules), H frame {len(hfr)}; exclusions {dict(excl)}", file=sys.stderr)
    rows, order, shortfall = [], 0, []
    for d in ("A", "H"):
        for t, n in ALLOC.items():
            us = sorted((u for u in elig if u["domain"] == d and u["tier"] == t),
                        key=lambda u: prn(SEED, lang, u["unit_key"]))
            N = len(us)
            n_h = min(n, N)
            if n_h < n:
                shortfall.append(f"{d}|{t}: N_h={N} < {n}")
            got = 0
            for rank, u in enumerate(us, 1):
                if got >= n_h:
                    break
                ok, detail = resolve(u)
                outcome = "SELECTED" if ok else "INEL-E10"
                got += bool(ok)
                order += 1
                dom, rule = label(keywords=[x for x in u["topics"].split(",") if x], description=u["desc"] or "",
                                  name=u["unit_key"].rsplit("/", 1)[-1])
                rows.append({
                    "provisional": "yes", "language": lang, "frame_domain": d,
                    "frame_source": u["sources"][0], "all_sources": ",".join(u["sources"]),
                    "unit_key": u["unit_key"], "repository_url": u["unit_key"], "package_names": "",
                    "stratum": f"{d}|{t}", "tier": t, "popularity_measure": "stars_2022",
                    "popularity_value": "" if u["stars"] is None else u["stars"],
                    "domain_prov": dom, "era": "",
                    "lib_app_hint": ("research" if lang == "julia" else "app") if d == "A" else "",
                    "N_h": N, "n_h": n_h,
                    "pi_i": f"{n_h / N:.6g}" if ok else "", "w_i": f"{N / n_h:.6g}" if ok else "",
                    "prn": f"{prn(SEED, lang, u['unit_key']):.12f}", "seed": SEED, "stratum_rank": rank,
                    "draw_order": order, "outcome": outcome,
                    "head_sha": detail[5:] if detail.startswith("head=") else "", "url_check": detail,
                    "frame_file_sha256": fsha[d],
                    "x_lang_evidence": u["ev"], "x_gh_language_2022": u["lab"], "x_names": u["names"][:150],
                    "x_domain_rule": rule,
                })
    with open(out_p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=CORE + ["x_lang_evidence", "x_gh_language_2022", "x_names", "x_domain_rule"])
        w.writeheader()
        w.writerows(rows)
    print(f"# {lang}: N_h " + str(dict(Counter((u['domain'], u['tier']) for u in elig))), file=sys.stderr)
    print(f"# {lang}: shortfall {shortfall or 'none'}", file=sys.stderr)


if __name__ == "__main__":
    main()
