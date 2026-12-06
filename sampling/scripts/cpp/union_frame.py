#!/usr/bin/env python3
"""Union of the per-source C/C++ frames, deduplicated on normalised repository
URL, annotated with GitHub primary language from the ClickHouse `repos`
snapshot (2022) and a combined C/C++ classification.

Usage: python3 -I union_frame.py FRAMES_DIR OUT_TSV

Classification (column `cls`), first rule that fires wins:
  cpp-declared   a source declares C++ (Conan languages/min_cppstd, Spack cxx dep,
                 osgameclones/JOSS lang list contains C++, KDE languages API >= 10% C++,
                 Arduino library)
  c-declared     a source declares C only (Spack c without cxx, Conan drops libcxx,
                 Conan languages=C, lang list has C but not C++)
  cpp-gh         GitHub primary language C++ (or Cuda / Objective-C++)
  c-gh           GitHub primary language C
  other-gh       GitHub primary language is something else
  unknown        no signal (not on GitHub, or not in the 2022 snapshot)
`cls` is a frame-level screen only; the analyzer's file census decides
eligibility (see frames/cpp.md, "C versus C++").
"""
import csv
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "host"))
from clickhouse import lookup_repos  # noqa: E402

CPP_GH = {"C++", "Cuda", "Objective-C++"}


def key(url):
    u = url.lower().rstrip("/")
    return u[len("https://"):] if u.startswith("https://") else ""


def declared(src, r):
    s = r["lang_signal"]
    if src == "arduino":
        return "cpp"
    if src == "conan":
        if "min_cppstd" in s or ("declared:" in s and "C++" in s):
            return "cpp"
        if "drops-libcxx" in s or s.startswith("declared:C"):
            return "c"
    if src == "spack" and s.startswith("langs:"):
        langs = s[6:].split(",")
        if "cxx" in langs:
            return "cpp"
        if "c" in langs:
            return "c"
        return "other"
    if src in ("osgameclones", "joss", "kde") and s.startswith("declared:"):
        ll = s[9:].split(",")
        if "C++" in ll:
            return "cpp"
        if "C" in ll:
            return "c"
        return "other"
    return ""


def main():
    fdir, out = sys.argv[1], sys.argv[2]
    union = {}
    for fn in sorted(os.listdir(fdir)):
        if not fn.endswith(".tsv"):
            continue
        src = fn[:-4]
        for r in csv.DictReader(open(os.path.join(fdir, fn), encoding="utf-8"), delimiter="\t"):
            k = key(r["repo_url"])
            if not k:
                continue
            u = union.setdefault(k, {"repo_url": r["repo_url"], "sources": [], "names": [], "decl": set(),
                                     "pkg_types": set(), "min_cppstd": set(), "domains": set()})
            if src not in u["sources"]:
                u["sources"].append(src)
            u["names"].append(f"{src}:{r['name']}")
            d = declared(src, r)
            if d:
                u["decl"].add(d)
            if r["pkg_type"]:
                u["pkg_types"].add(f"{src}:{r['pkg_type']}")
            if r["min_cppstd"]:
                u["min_cppstd"].add(r["min_cppstd"])
            if r["domain_hint"]:
                u["domains"].add(r["domain_hint"][:40])
    gh = [k[len("github.com/"):] for k in union if k.startswith("github.com/")]
    meta = lookup_repos(gh)
    cols = ["repo_url", "n_sources", "sources", "names", "cls", "gh_language", "stars_2022", "forks_2022",
            "size_kb_2022", "created_at", "pushed_at_2022", "fork", "archived", "decl", "pkg_types", "min_cppstd", "domains"]
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\t".join(cols) + "\n")
        for k, u in sorted(union.items()):
            m = meta.get(k[len("github.com/"):]) if k.startswith("github.com/") else None
            lang = m[1] if m else ""
            dec = u["decl"]
            if "cpp" in dec:
                cls = "cpp-declared"
            elif "c" in dec:
                cls = "c-declared"
            elif lang in CPP_GH:
                cls = "cpp-gh"
            elif lang == "C":
                cls = "c-gh"
            elif lang:
                cls = "other-gh"
            else:
                cls = "unknown"
            vals = [u["repo_url"], str(len(u["sources"])), ",".join(u["sources"]), ";".join(u["names"])[:300], cls, lang,
                    m[2] if m else "", m[3] if m else "", m[4] if m else "", m[5] if m else "", m[6] if m else "",
                    m[7] if m else "", m[8] if m else "", ",".join(sorted(dec)), ";".join(sorted(u["pkg_types"]))[:200],
                    ",".join(sorted(u["min_cppstd"])), ";".join(sorted(u["domains"]))[:120]]
            fh.write("\t".join(v.replace("\t", " ") for v in vals) + "\n")


if __name__ == "__main__":
    main()
