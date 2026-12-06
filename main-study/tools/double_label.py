#!/usr/bin/env python3
"""Agreement on the doubly labelled quarter (D-024), disagreement items for adjudication, and
the label-error input of the statistician's sensitivity analysis.

  python3 -I main-study/tools/double_label.py --lang rust [--labels-root main-study/labels]
          [--manifest-dir main-study/labels/_manifests/rust] [--out-dir main-study/labels/_adjudication/rust]
          [--reference DIR] [--B 1000] [--property above_single]

Step 1 (no --reference): for every doubled region, copy 1 and copy 2 (two labellers in two
batches) are compared with the matching rule of schema.md 2.3 inside the region:
  * candidate status per anchor over the union of both labellers' anchors (site,
    undetermined, absent; not_site counts as absent): raw agreement, kappa, AC1, alpha
    (analyzers/common/metrics.agreement, repository-clustered bootstrap);
  * site existence (counted versus absent) the same way;
  * fields over exact matches that are `site` for both (compare.field_observations): needed class,
    kind family, operations, structure class, the core required axes, consumption, early exit,
    mutation, escapes, access class; needed class also through
    main-study/analysis/estimators.double_label_agreement;
  * a region with any disagreement (a site on one side only, a near match, a status or a field
    difference) becomes an item in items.jsonl, in the format of pilot/analysis (choose L1 = copy
    1, L2 = copy 2, or custom); decide them in decisions.jsonl and run apply_adjudication.py.
Step 2 (--reference DIR, the output of apply_adjudication.py): pairs (category of the single
labeller = copy 1, adjudicated category, repository) over the union of their anchors, with the
categories of estimators.CATS: `none` (not a traversal site with status site on that side), `y0`,
`y1` (y1 = needed class above single for --property above_single; `unknown` class counts as y0).
These pairs are what estimators.label_error_sensitivity takes; error_model gives sensitivity,
specificity and the site-existence factor. Written to label_error.json.
"""
import argparse
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import toolkit as K  # noqa: E402
import compare as C  # noqa: E402
import metrics as M  # noqa: E402
from analysis import estimators as E  # noqa: E402
V = K.V

KEY_FIELDS = ["needed_class", "kind_family", "kind", "stages.ops", "sources.structure.class", "sources.required.passes",
              "sources.required.direction", "sources.required.access", "sources.required.size",
              "sources.required.position", "sources.required.mutation", "consumption.mode", "early_exit", "mutation",
              "escapes", "access_class"]
ABOVE = ("multipass", "bidirectional", "random")


def status_cat(rec):
    return "absent" if rec is None or not V.counted(rec) else V.site_status(rec)


def compare_region(l1, l2):
    """One doubled region: status pairs over the union of anchors, exact and near matches,
    field observations over site/site exact matches."""
    a1 = {V.anchor_key(r.get("anchor") or {}): r for r in l1 if V.counted(r)}
    a2 = {V.anchor_key(r.get("anchor") or {}): r for r in l2 if V.counted(r)}
    status = [(status_cat(a1.get(k)), status_cat(a2.get(k)), k) for k in sorted(set(a1) | set(a2), key=str)]
    exact, near, u1, u2, _, _ = C.match_records(list(a1.values()), list(a2.values()))
    ss = [(x, y) for x, y in exact if V.site_status(x) == "site" and V.site_status(y) == "site"]
    obs = C.field_observations(ss)
    return {"status": status, "exact": exact, "near": near, "only1": u1, "only2": u2, "obs": obs}


def disputed(cmp):
    out = []
    for r in cmp["only1"]:
        out.append({"group": "detection", "field": "site only in L1", "anchor": r["anchor"]})
    for r in cmp["only2"]:
        out.append({"group": "detection", "field": "site only in L2", "anchor": r["anchor"]})
    for x, y, d in cmp["near"]:
        out.append({"group": "anchor", "field": "same line, different anchor", "L1": x["anchor"], "L2": y["anchor"]})
    for x, y in cmp["exact"]:
        if V.site_status(x) != V.site_status(y):
            out.append({"group": "status", "field": "site_status", "anchor": x["anchor"],
                        "L1": V.site_status(x), "L2": V.site_status(y)})
    for x, y in cmp["exact"]:
        if V.site_status(x) == V.site_status(y) == "site":
            o = C.field_observations([(x, y)])
            for f in KEY_FIELDS:
                for ff, v1, v2, _ in o:
                    if ff == f and v1 != v2:
                        out.append({"group": "required" if f.startswith("sources.required") else "fields", "field": f,
                                    "anchor": x["anchor"], "L1": v1, "L2": v2})
                        break
    return out


def run(lang, labels_root, manifest_dir, out_dir, B=0, seed=20261206):
    regions, tasks = K.load_manifest(manifest_dir)
    lbt = K.labels_by_task(labels_root, lang, regions, tasks)
    by_region = defaultdict(dict)
    for t in tasks:
        by_region[t["region_key"]][t["copy"]] = t
    status_pairs, exist_pairs, field_pairs = [], [], defaultdict(list)
    items, per_region = [], []
    counts = Counter()
    for rk, copies in sorted(by_region.items()):
        if 2 not in copies:
            continue
        reg = regions[rk]
        t1, t2 = copies[1], copies[2]
        l1, ans1, n1 = lbt[t1["task_id"]]
        l2, ans2, n2 = lbt[t2["task_id"]]
        if ans1 is None or ans2 is None:
            counts["doubled regions not answered by both"] += 1
            continue
        counts["doubled regions compared"] += 1
        cmp = compare_region(l1, l2)
        for s1, s2, _ in cmp["status"]:
            status_pairs.append((s1, s2, reg["repo"]))
            exist_pairs.append((s1 != "absent", s2 != "absent", reg["repo"]))
        for f, v1, v2, repo in cmp["obs"]:
            if f in KEY_FIELDS and v1 not in (C.ABSENT, "(no source)") and v2 not in (C.ABSENT, "(no source)"):
                field_pairs[f].append((v1, v2, repo))
        dis = disputed(cmp)
        per_region.append({"region_key": rk, "repo": reg["repo"], "sites_L1": sum(1 for r in l1 if V.counted(r)),
                           "sites_L2": sum(1 for r in l2 if V.counted(r)), "exact": len(cmp["exact"]),
                           "disputed": len(dis)})
        if dis:
            def side(t, recs, ans, name):
                return {"task_id": t["task_id"], "batch": t["batch"], "labeller": name,
                        "status": (ans or {}).get("status"), "labels": [{k: v for k, v in r.items() if not k.startswith("_")}
                                                                       for r in recs]}
            items.append({"item_id": f"{lang}-{K.opaque_id(rk, prefix='R')}", "language": lang,
                          "task_id": t1["task_id"], "task_ids": [t1["task_id"], t2["task_id"]], "region_key": rk,
                          "sample": "region", "repo": reg["repo"], "commit": reg["commit"], "path": reg["path"],
                          "start_line": int(reg["start"]), "end_line": int(reg["end"]), "line_ranges": reg["ranges"],
                          "question": "Which sites have their anchor in this region, and which label is right?",
                          "groups_in_dispute": sorted({d["group"] for d in dis}), "disputed": dis,
                          "L1": side(t1, l1, ans1, n1), "L2": side(t2, l2, ans2, n2),
                          "decision_template": {"item_id": "", "choose": "L1 | L2 | custom",
                                                "labels": "[records] (custom only)", "notes": ""}})
            items[-1]["decision_template"]["item_id"] = items[-1]["item_id"]
    def agr(pairs):
        if not pairs:
            return None
        res = M.agreement([(a, b) for a, b, _ in pairs], clusters=[c for _, _, c in pairs], B=B, seed=seed)
        return {"n": res["n_pairs"], "raw": res["overall"]["raw"], "kappa": res["overall"]["kappa"],
                "ac1": res["overall"]["ac1"], "alpha": res["overall"]["alpha"], "confusion": res["confusion"]}
    res = {"language": lang, "counts": dict(counts), "status": agr(status_pairs), "site_existence": agr(exist_pairs),
           "fields": {f: agr(p) for f, p in field_pairs.items()}, "items": len(items), "regions": per_region}
    nc = field_pairs.get("needed_class") or []
    if nc:
        d = E.double_label_agreement([(a, b) for a, b, _ in nc], clusters=[c for _, _, c in nc], B=B, seed=seed)
        res["needed_class_estimators"] = {"raw": d["overall"]["raw"], "kappa": d["overall"]["kappa"],
                                          "ac1": d["overall"]["ac1"], "per_class": d["per_class"]}
    if out_dir:
        K.write_jsonl(os.path.join(out_dir, "items.jsonl"), items)
        K.write_json(os.path.join(out_dir, "agreement.json"), res)
        with open(os.path.join(out_dir, "items.md"), "w") as f:
            f.write(items_markdown(lang, items))
    return res, items


def items_markdown(lang, items):
    L = [f"# Adjudication items, {lang} (doubly labelled regions)", "",
         f"{len(items)} items, one per doubled region with any disagreement. Record decisions in `decisions.jsonl` "
         "(one line per item: `{\"item_id\", \"choose\": \"L1\"|\"L2\"|\"custom\", \"labels\", \"notes\"}`; L1 = copy 1, "
         f"L2 = copy 2) and run `python3 -I main-study/tools/apply_adjudication.py --lang {lang}`.", "",
         "| # | item | location | groups in dispute | first disputed fields |", "|---|---|---|---|---|"]
    for n, i in enumerate(items, 1):
        first = "; ".join(f"{x['field']}: {x.get('L1', '')} / {x.get('L2', '')}" for x in i["disputed"][:3])
        L.append(f"| {n} | `{i['item_id']}` | `{i['path']}:{i['start_line']}-{i['end_line']}` | "
                 f"{', '.join(i['groups_in_dispute'])} | {first.replace('|', '/')[:200]} |")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------------- label error (step 2)
def category(rec, prop="above_single"):
    """estimators.CATS category of one anchor on one side."""
    if rec is None or V.site_status(rec) != "site" or rec.get("kind_family") not in V.TRAVERSAL_FAMILIES:
        return "none"
    if prop == "above_single":
        return "y1" if V.needed_class(rec) in ABOVE else "y0"
    raise ValueError(prop)


def error_pairs(first, reference, repo, prop="above_single"):
    f = {V.anchor_key(r.get("anchor") or {}): r for r in first if V.counted(r)}
    g = {V.anchor_key(r.get("anchor") or {}): r for r in reference if V.counted(r)}
    out = []
    for k in sorted(set(f) | set(g), key=str):
        o, t = category(f.get(k), prop), category(g.get(k), prop)
        if o == "none" and t == "none":
            continue
        out.append((o, t, repo))
    return out


def label_error(lang, labels_root, manifest_dir, ref_dir, out_dir, prop="above_single", B=0, seed=20261206):
    regions, tasks = K.load_manifest(manifest_dir)
    lbt = K.labels_by_task(labels_root, lang, regions, tasks)
    ref = K.read_jsonl(os.path.join(ref_dir, "labels.jsonl"))
    ref_ans = {a.get("region_key"): a for a in K.read_jsonl(os.path.join(ref_dir, "answers.jsonl"))}
    pairs = []
    n_reg = 0
    for t in tasks:
        if t["copy"] != 1:
            continue
        reg = regions[t["region_key"]]
        if not reg["double"] or t["region_key"] not in ref_ans:
            continue
        n_reg += 1
        first = lbt[t["task_id"]][0]
        rr = [r for r in ref if r.get("repo") == reg["repo"] and (r.get("anchor") or {}).get("path") == reg["path"]
              and K.in_ranges((r.get("anchor") or {}).get("line"), reg["ranges"])]
        pairs += error_pairs(first, rr, reg["repo"], prop)
    em = E.error_model([(o, t, 1.0) for o, t, _ in pairs]) if pairs else None
    if em:
        em["counts"] = {f"{o}->{t}": v for (o, t), v in em["counts"].items()}
    seen = sum(1 for o, _, _ in pairs if o != "none")
    true = sum(1 for _, t, _ in pairs if t != "none")
    err = [int(o != t) for o, t, _ in pairs]
    out = {"language": lang, "property": prop, "regions": n_reg, "pairs": [list(p) for p in pairs],
           "error_model": em, "site_existence_factor_rn": (true / seen) if seen else None,
           "disagreement_rate": (sum(err) / len(err)) if err else None,
           "usage": "estimators.label_error_sensitivity(repos, regions, [tuple(p) for p in pairs])"}
    out["categories"] = {f"{o}->{t}": v for (o, t), v in Counter((o, t) for o, t, _ in pairs).items()}
    if B and pairs:
        idx = list(range(len(pairs)))
        boot = M.cluster_bootstrap(len(idx), lambda ii: {"rate": sum(err[i] for i in ii) / len(ii)},
                                   [p[2] for p in pairs], None, B, seed)
        out["disagreement_rate_ci"] = list(M.percentile_ci(boot["rate"]))
    if out_dir:
        K.write_json(os.path.join(out_dir, "label_error.json"), out)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--lang", required=True, choices=K.LANGS)
    ap.add_argument("--labels-root", default=os.path.join(K.MS, "labels"))
    ap.add_argument("--manifest-dir")
    ap.add_argument("--out-dir")
    ap.add_argument("--reference", help="adjudicated reference directory (apply_adjudication.py output)")
    ap.add_argument("--property", default="above_single")
    ap.add_argument("--B", type=int, default=0)
    a = ap.parse_args(argv)
    md = a.manifest_dir or os.path.join(a.labels_root, "_manifests", a.lang)
    od = a.out_dir or os.path.join(a.labels_root, "_adjudication", a.lang)
    if a.reference:
        out = label_error(a.lang, a.labels_root, md, a.reference, od, a.property, a.B)
        print(f"{a.lang}: {len(out['pairs'])} pairs from {out['regions']} regions; disagreement "
              f"{out['disagreement_rate']}", file=sys.stderr)
    else:
        res, items = run(a.lang, a.labels_root, md, od, a.B)
        print(f"{a.lang}: {res['counts']}; {len(items)} items", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
