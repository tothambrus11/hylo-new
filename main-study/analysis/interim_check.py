#!/usr/bin/env python3
"""Interim design check of preregistration section 9, and nothing more.

  python3 -I main-study/analysis/interim_check.py --lang rust --batches b001 b002 ...
          [--labels-root main-study/labels] [--manifest-dir DIR] [--out FILE.json]

Reads only the regions of the finished batches given. Reports, per language:
  * the progress (share of the language's drawn regions labelled in the finished batches; the
    check is due at 40%);
  * the number of labelled traversal sites per region (`site_status = site`, kind family
    library, loop or recursion), in the primary scope (`code_role = src`, the scope of the
    estimates) and in all scopes, with its distribution over regions;
  * the same per repository of three regions (3 x sites per region) against the planning value
    (C++ 4.2, Rust 4.4, Swift 4.0, Julia 8.0; sampling-plan.md 2) and the rule: reallocation is
    considered if sites per region are below 60% of the planning value (primary scope decides);
  * the share of repositories without a traversal site, among repositories whose drawn regions
    are all labelled in the finished batches, against the planning value (C++ 0.07, Rust 0.03,
    Swift 0.12, Julia 0.04).
It computes no outcome share: it never reads a needed class, a capability axis, a structure class
or any field other than site_status, kind / kind_family and context.code_role. Counts are
unweighted, as the planning values are. A region counts once: copy 1 if its batch is finished,
else copy 2.
"""
import argparse
import json
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
MS = os.path.dirname(HERE)
ROOT = os.path.dirname(MS)
for _p in (os.path.join(ROOT, "analyzers", "common"), os.path.join(MS, "tools"), MS):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import toolkit as K  # noqa: E402
V = K.V

PLAN_SITES_PER_REPO = {"cpp": 4.2, "rust": 4.4, "swift": 4.0, "julia": 8.0}
PLAN_NO_SITE_SHARE = {"cpp": 0.07, "rust": 0.03, "swift": 0.12, "julia": 0.04}
RULE = 0.60
REGIONS_PER_REPO = 3
ALLOWED_FIELDS = ("site_status", "kind", "kind_family", "context.code_role")   # documented, enforced by tests


def is_traversal_site(rec):
    fam = rec.get("kind_family") or V.KIND_FAMILY.get(rec.get("kind"))
    return V.counted(rec) and V.site_status(rec) == "site" and fam in V.TRAVERSAL_FAMILIES


def role(rec):
    return (rec.get("context") or {}).get("code_role")


def check(lang, labels_root, manifest_dir, batches):
    regions, tasks = K.load_manifest(manifest_dir)
    fin = set(batches)
    chosen = {}
    for t in sorted(tasks, key=lambda t: t["copy"]):
        if t["batch"] in fin and t["region_key"] not in chosen:
            chosen[t["region_key"]] = t
    sel = list(chosen.values())
    lbt = K.labels_by_task(labels_root, lang, regions, sel)
    per_region, unanswered, skipped = {}, 0, 0
    for rk, t in chosen.items():
        recs, ans, _ = lbt[t["task_id"]]
        if ans is None:
            unanswered += 1
            continue
        if ans.get("status") == "skipped":
            skipped += 1
            continue
        seen, src, allsc = set(), 0, 0
        for r in recs:
            k = V.anchor_key(r.get("anchor") or {})
            if k in seen or not is_traversal_site(r):
                continue
            seen.add(k)
            allsc += 1
            src += role(r) == "src"
        per_region[rk] = (src, allsc)
    n = len(per_region)
    out = {"language": lang, "finished_batches": sorted(fin), "regions_drawn": len(regions),
           "regions_in_finished_batches": len(chosen), "regions_labelled": n, "regions_unanswered": unanswered,
           "regions_skipped": skipped, "progress": (n / len(regions)) if regions else None, "check_due_at": 0.40}
    plan = PLAN_SITES_PER_REPO[lang]
    for j, sc in ((0, "primary_scope"), (1, "all_scopes")):
        vals = [v[j] for v in per_region.values()]
        spr = (sum(vals) / n) if n else None
        out[sc] = {"traversal_sites": sum(vals), "sites_per_region": spr,
                   "sites_per_repository_of_3_regions": (REGIONS_PER_REPO * spr) if spr is not None else None,
                   "planning_value_per_repository": plan,
                   "ratio_to_planning": (REGIONS_PER_REPO * spr / plan) if spr is not None else None,
                   "distribution_sites_per_region": dict(sorted(Counter(vals).items()))}
    by_repo = defaultdict(list)
    for rk, reg in regions.items():
        by_repo[reg["repo"]].append(rk)
    complete = [r for r, rks in by_repo.items() if all(k in per_region for k in rks)]
    for j, sc in ((0, "primary_scope"), (1, "all_scopes")):
        none = sum(1 for r in complete if sum(per_region[k][j] for k in by_repo[r]) == 0)
        out[sc]["repositories_complete"] = len(complete)
        out[sc]["repositories_without_traversal_site"] = none
        out[sc]["share_without_traversal_site"] = (none / len(complete)) if complete else None
        out[sc]["planning_share_without_site"] = PLAN_NO_SITE_SHARE[lang]
    r = out["primary_scope"]["ratio_to_planning"]
    out["rule"] = {"threshold": RULE, "decided_on": "primary_scope",
                   "reallocation_to_be_considered": (r is not None and r < RULE),
                   "text": "reallocation across languages by the minimax rule of sampling_plan.py is considered if "
                           "labelled traversal sites per region are below 60% of the planning value"}
    return out


def render(o):
    p, a = o["primary_scope"], o["all_scopes"]

    def f(x, d=3):
        return "–" if x is None else (f"{x:.{d}f}" if isinstance(x, float) else str(x))
    L = [f"Interim design check, {o['language']} (preregistration 9)",
         f"  finished batches: {len(o['finished_batches'])}; regions labelled {o['regions_labelled']} of "
         f"{o['regions_drawn']} drawn (progress {f(o['progress'])}; check due at 0.40); unanswered "
         f"{o['regions_unanswered']}, skipped {o['regions_skipped']}"]
    for name, x in (("primary scope", p), ("all scopes", a)):
        L.append(f"  {name}: {x['traversal_sites']} traversal sites, {f(x['sites_per_region'])} per region, "
                 f"{f(x['sites_per_repository_of_3_regions'])} per repository of 3 regions (planning "
                 f"{x['planning_value_per_repository']}; ratio {f(x['ratio_to_planning'])}); repositories without a "
                 f"traversal site {x['repositories_without_traversal_site']} of {x['repositories_complete']} complete "
                 f"(share {f(x['share_without_traversal_site'])}; planning {x['planning_share_without_site']})")
        L.append(f"    sites per region: {x['distribution_sites_per_region']}")
    L.append("  rule: reallocation " + ("TO BE CONSIDERED" if o["rule"]["reallocation_to_be_considered"] else
                                        "not indicated") + " (primary-scope sites per region against 60% of plan)")
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--lang", required=True, choices=K.LANGS)
    ap.add_argument("--batches", nargs="+", required=True)
    ap.add_argument("--labels-root", default=os.path.join(MS, "labels"))
    ap.add_argument("--manifest-dir")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    md = a.manifest_dir or os.path.join(a.labels_root, "_manifests", a.lang)
    o = check(a.lang, a.labels_root, md, a.batches)
    print(render(o))
    if a.out:
        K.write_json(a.out, o)
    return 0


if __name__ == "__main__":
    sys.exit(main())
