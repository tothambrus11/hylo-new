#!/usr/bin/env python3
"""Merge the covariate pieces into main-study/covariates.csv (one row per unit).

Pipeline (see covariates.md section 1):
  history.py 0..3 4 -> checkout.py -> domain.py -> fetch_owners.py -> orgtype.py
  -> refs.py -> link.py -> assemble.py
Committed hand-made inputs: data/domain_judgement.csv, data/domain_double_labels.csv,
data/orgtype_judgement.csv.
"""
import csv, glob, os

ROOT = "/home/user/research"
WORK = "/home/user/research-work/covariates-work"
DATA = os.path.join(ROOT, "main-study/covariates/data")
OUT = os.path.join(ROOT, "main-study/covariates.csv")

COLS = ["language", "unit_key", "slug",
        "build_systems", "build_other",
        "dep_itertools", "dep_rayon", "dep_swift_algorithms", "dep_swift_collections",
        "dep_transducers", "dep_rangev3", "dep_boost", "dep_abseil",
        "plat_apple_imports", "plat_os_conditional", "plat_windows_build", "platform_class",
        "lang_era", "lang_era_source", "rust_edition", "rust_version", "swift_tools_version",
        "swift_xcode_version", "julia_compat_lb", "cxx_standard",
        "size_class", "lib_app_manifest",
        "domain_rule", "domain_rule_id", "domain_rule_source", "domain_frame",
        "domain_judgement", "domain_judgement_confidence", "domain_judgement_basis", "domain_covariate",
        "org_type", "org_type_basis",
        "hist_status", "pin_date", "first_commit_date", "commits_3y", "authors_3y", "main_contributors_n",
        "flag_committee", "flag_proposal", "flag_speaker", "flag_expert_any", "linkage_confidence"]

LANG_ONLY = {"rust_edition": "rust", "rust_version": "rust", "swift_tools_version": "swift",
             "swift_xcode_version": "swift", "julia_compat_lb": "julia", "cxx_standard": "cpp"}


def load(path, key="unit_key"):
    return {r[key]: r for r in csv.DictReader(open(path))} if os.path.exists(path) else {}


def main():
    units = list(csv.DictReader(open(os.path.join(ROOT, "main-study/units-final.csv"))))
    hist = {}
    for p in sorted(glob.glob(os.path.join(WORK, "history.csv.*"))):
        hist.update(load(p))
    co = load(os.path.join(WORK, "checkout.csv"))
    dr = load(os.path.join(WORK, "domain_rules.csv"))
    dj = load(os.path.join(DATA, "domain_judgement.csv"))
    ot = load(os.path.join(WORK, "orgtype.csv"))
    ex = load(os.path.join(WORK, "expert.csv"))
    rows = []
    for u in units:
        k, lang = u["unit_key"], u["language"]
        r = {"language": lang, "unit_key": k, "slug": u["slug"]}
        for src in (co.get(k, {}), dr.get(k, {}), dj.get(k, {}), ot.get(k, {}), ex.get(k, {})):
            for c, v in src.items():
                if c in COLS and c not in ("language", "unit_key", "slug"):
                    r[c] = v
        h = hist.get(k, {})
        r["hist_status"] = h.get("hist_status", "unknown:not-processed")
        ok = r["hist_status"] == "ok"
        for c in ("pin_date", "first_commit_date", "commits_3y", "authors_3y", "main_contributors_n"):
            r[c] = h.get(c) if ok else "unknown"
        for c, l in LANG_ONLY.items():
            if lang != l:
                r[c] = "na"
        if lang != "swift":
            r["lang_era_source"] = "manifest"
        if "plat_apple_imports" in r:
            pass
        r.setdefault("domain_judgement", "")
        rule = r.get("domain_rule", "unknown")
        r["domain_covariate"] = rule if rule != "unknown" else (r.get("domain_judgement") or "unknown")
        for c in COLS:
            r.setdefault(c, "")
        rows.append(r)
    with open(OUT, "w", newline="") as fo:
        w = csv.DictWriter(fo, COLS, extrasaction="ignore")
        w.writeheader(); w.writerows(rows)
    print(len(rows), "rows ->", OUT)


if __name__ == "__main__":
    main()
