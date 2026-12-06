#!/usr/bin/env python3
"""Covariate group 2: provisional domain by the design's rule table (design 4.1).

Uses sampling/scripts/domain_rules.py (rules-v1) unchanged. Text sources are tried in
this fixed order, first source that yields a domain wins (within a source the rule
table's precedence applies):
  1 registry categories (crates.io)            -> label(categories=...)
  2 registry keywords / topics                 -> label(keywords=...)
  3 registry description                       -> label(description=...)
  4 README first paragraph (see first_paragraph) -> label(description=...)
  5 package / repository name                  -> label(name=...)
  6 top-level directory names, minus the structural names in STRUCTURAL
Output: covariates-work/domain_rules.csv (unit_key, domain_rule, domain_rule_id,
domain_rule_source, domain_frame) and covariates-work/domain_sheets.jsonl (the text
shown to the human-judgement passes; no rule label in it).
"""
import csv, json, os, re, sys

sys.path.insert(0, "/home/user/research/sampling/scripts")
import domain_rules  # noqa: E402

ROOT = "/home/user/research"
UNITS = os.path.join(ROOT, "main-study/units-final.csv")
CO = "/home/user/research-work/main-units"
FR = "/home/user/research-work/sampling/main/frames"
WORK = "/home/user/research-work/covariates-work"
STRUCTURAL = {"src", "source", "sources", "lib", "libs", "include", "test", "tests", "testing",
              "doc", "docs", "documentation", "example", "examples", "bench", "benches",
              "benchmark", "benchmarks", "scripts", "script", "tools", "tool", "build", "cmake",
              "ci", "assets", "resources", "res", "data", "config", "configs", "dist", "bin",
              "util", "utils", "misc", "contrib", "packaging", "deploy", "images", "img",
              "static", "public", "app", "apps", "demo", "demos", "sample", "samples", "ext",
              "extensions", "modules", "pkg", "packages", "crates", "fuzz", "xtask", "tutorials",
              "notebooks", "playground", "main", "core", "common", "shared", "support",
              "tests-integration", "t", "m4", "po", "man", "licenses", "license", "projects",
              "sources-ios", "frameworks", "pods", "plugins", "plugin", "third_party", "vendor",
              "external", "deps", "gen", "generated", "templates", "template", "web", "site"}


def first_paragraph(path):
    """First block (blank-line separated) of the README that, after removing markup,
    has >= 6 words and is not a heading, badge, image or link list."""
    try:
        t = open(path, errors="replace").read(60000)
    except OSError:
        return ""
    t = re.sub(r"<!--.*?-->", " ", t, flags=re.S)
    t = re.sub(r"```.*?```", " ", t, flags=re.S)
    for block in re.split(r"\n\s*\n", t):
        b = block.strip()
        if not b or re.match(r"^(#|=+$|-+$|\.\. |\[!\[|!\[|<img|<p align|<h\d|\|)", b):
            continue
        b = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", b)
        b = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", b)
        b = re.sub(r"<[^>]+>", " ", b)
        b = re.sub(r"[*_`>#|]", " ", b)
        b = re.sub(r"\s+", " ", b).strip()
        if len(re.findall(r"[A-Za-z]{2,}", b)) >= 6:
            return b[:600]
    return ""


def load_frames():
    reg = {}
    for lang, fn in (("rust", "rust-frame.csv"), ("swift", "swift-frame.csv"), ("julia", "julia-frame.csv")):
        p = os.path.join(FR, fn)
        csv.field_size_limit(10**8)
        for r in csv.DictReader(open(p, errors="replace")):
            reg[(lang, r["unit_key"])] = r
    return reg


def frame_labels():
    out = {}
    d = os.path.join(ROOT, "main-study/sample")
    for fn in os.listdir(d):
        if fn.endswith(".csv") and "-" in fn and not fn.startswith("full-arm"):
            for r in csv.DictReader(open(os.path.join(d, fn))):
                if r.get("unit_key") and r.get("domain_prov"):
                    out.setdefault(r["unit_key"], r["domain_prov"])
    return out


def main():
    units = list(csv.DictReader(open(UNITS)))
    reg = load_frames()
    fl = frame_labels()
    co = {r["unit_key"]: r for r in csv.DictReader(open(os.path.join(WORK, "checkout.csv")))}
    rows, sheets = [], []
    for u in units:
        k, lang = u["unit_key"], u["language"]
        f = reg.get((lang, k), {})
        cats = [c for c in (f.get("categories") or "").split(";") if c]
        kws = [c for c in (f.get("keywords") or "").split(";") if c]
        desc = f.get("description") or ""
        c = co.get(k, {})
        rp = c.get("_readme") or ""
        para = first_paragraph(os.path.join(CO, lang, u["slug"], rp)) if rp else ""
        name = f.get("lead_package") or f.get("package") or k.rstrip("/").split("/")[-1].split(":")[-1]
        dirs = [x for x in (c.get("_top_dirs") or "").split(";") if x and x.lower() not in STRUCTURAL]
        dom, rid, src = "unknown", "none", ""
        for s, kw in (("categories", dict(categories=cats)), ("keywords", dict(keywords=kws)),
                      ("description", dict(description=desc)), ("readme", dict(description=para)),
                      ("name", dict(name=name)),
                      ("topdirs", dict(description=" ".join(domain_rules.split_name(x) for x in dirs)))):
            if not any(kw.values()):
                continue
            dd, rr = domain_rules.label(**kw)
            if dd != "unknown":
                dom, rid, src = dd, rr, s
                break
        rows.append({"unit_key": k, "domain_rule": dom, "domain_rule_id": rid,
                     "domain_rule_source": src or "none", "domain_frame": fl.get(k, "")})
        sheets.append({"unit_key": k, "language": lang, "name": name, "description": desc,
                       "keywords": ";".join(kws), "categories": ";".join(cats),
                       "readme": para, "top_dirs": c.get("_top_dirs", "")})
    with open(os.path.join(WORK, "domain_rules.csv"), "w", newline="") as fo:
        w = csv.DictWriter(fo, list(rows[0])); w.writeheader(); w.writerows(rows)
    with open(os.path.join(WORK, "domain_sheets.jsonl"), "w") as fo:
        for s in sheets:
            fo.write(json.dumps(s) + "\n")


if __name__ == "__main__":
    main()
