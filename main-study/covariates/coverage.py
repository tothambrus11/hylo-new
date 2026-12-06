#!/usr/bin/env python3
"""Coverage table for covariates.md: share of rows whose value is unknown/empty,
per column and language (columns marked na for a language are skipped there)."""
import csv, collections, sys

rows = list(csv.DictReader(open("/home/user/research/main-study/covariates.csv")))
langs = ["cpp", "rust", "swift", "julia"]
cols = [c for c in rows[0] if c not in ("language", "unit_key", "slug")]


def is_unknown(c, v):
    if v in ("", "unknown") or v.startswith("unknown"):
        return c not in ("build_other", "domain_judgement", "domain_judgement_confidence",
                         "domain_judgement_basis", "swift_xcode_version", "lang_era_source")
    if c == "domain_rule" and v == "unknown":
        return True
    if c == "build_systems" and v == "none":
        return True
    return False


print("| column | " + " | ".join(langs) + " | all |")
print("|---|" + "---|" * (len(langs) + 1))
for c in cols:
    cells, tot_u, tot_n = [], 0, 0
    for l in langs:
        rs = [r for r in rows if r["language"] == l and r[c] != "na"]
        if not rs:
            cells.append("na"); continue
        u = sum(is_unknown(c, r[c]) for r in rs)
        tot_u += u; tot_n += len(rs)
        cells.append("%.2f" % (u / len(rs)))
    print("| %s | %s | %s |" % (c, " | ".join(cells), "%.2f" % (tot_u / tot_n) if tot_n else "na"))

if len(sys.argv) > 1:
    for c in sys.argv[1:]:
        d = collections.defaultdict(collections.Counter)
        for r in rows:
            d[r["language"]][r[c]] += 1
        print("\n" + c)
        for l in langs:
            print("  ", l, dict(d[l].most_common()))
