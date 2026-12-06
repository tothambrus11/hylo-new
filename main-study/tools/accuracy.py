#!/usr/bin/env python3
"""Accuracy of each analyzer level against the labels of the region design (D-018, D-019, D-022;
preregistration 7.7: proxy accuracy against fresh labels and the full-level arm are exploratory).

  python3 -I main-study/tools/accuracy.py --lang rust [--labels-root main-study/labels]
          [--manifest-dir DIR] [--reference DIR] --records-root DIR [--levels P1 P2 P3 F]
          [--analysed-files F.json] [--convert-v1] [--out-dir DIR] [--B 0]

Labels: every site anchored in a labelled region is labelled, so inside the labelled regions
both detection precision (matched analyzer records / analyzer records in the regions) and
recall (matched labels / labels in the regions) are direct. A region's labels are the
adjudicated reference where the region was labelled twice and adjudicated (--reference, the
output of apply_adjudication.py), otherwise copy 1's labels. With --convert-v1, v0/v1 labels are
converted by spec/relabel-map.md first (compare.convert_v1_file).
Records: <records-root>/<slug>/<level>/records.jsonl[.gz] (slug = the `slug` column of the
manifest's repository, else owner__name of the URL); only records anchored in a labelled file
are read. Matching: schema.md 2.3 within each region (exact anchor; near matches reported).
Views (schema.md 2.3 item 9): `site_only` (undetermined candidates of either side removed) and
`undetermined_as_site`; plus the 3x3 status table. Coverage (item 10): label sites in files a
level did not analyse (its `file` records, or --analysed-files {repo: [paths]} for the files the
build compiled at F) are reported as outside the level's reach, separately, and are not misses.
Estimates: per-site ratios sum_r y_r / pi_r|i weighted by w_i over repositories
(main-study/analysis/estimators.share, weighting `site`: Horvitz-Thompson inside the repository,
linearised variance clustered at repository level and stratified), with 95% intervals, and the
unweighted ratio; by build status and frame domain as domain estimates. Field accuracy over the
exact matches that are `site` on both sides, for the core fields, with weighted confusion
matrices (rows labels, columns analyzer; weights w_i / pi_r|i). Instantiation records are read
for generic sites (compare.field_observations). Proxy against full: where the full level ran,
each proxy level's accuracy on the same repositories, and its agreement with F inside the
labelled regions (F as the reference).
"""
import argparse
import json
import math
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import toolkit as K  # noqa: E402
import compare as C  # noqa: E402
from analysis import estimators as E  # noqa: E402
V = K.V

CORE_AXES = ["passes", "direction", "access", "size", "position", "mutation"]
CORE_FIELDS = (["site_status", "kind_family", "kind", "access_class", "stages.ops", "needed_class",
                "sources.structure.class"] + [f"sources.required.{a}" for a in CORE_AXES] +
               ["required.core_axes", "consumption.mode", "early_exit", "mutation", "escapes"])
CONFUSION_FIELDS = (["needed_class", "site_status", "kind_family", "access_class", "sources.structure.class"] +
                    [f"sources.required.{a}" for a in CORE_AXES])
# Detection views: (which label statuses count, which analyzer statuses count). The engine reports
# `undetermined` wherever status facts are missing, so recall is read in the views where the
# analyzer's undetermined predictions count as sites (schema.md 2.3 item 9).
VIEWS = ("site_only", "undetermined_as_site", "predicted_undetermined_as_site")
VIEW_SIDES = {"site_only": ("site", "site"), "undetermined_as_site": ("both", "both"),
              "predicted_undetermined_as_site": ("site", "both")}


def in_region(rec, reg):
    a = rec.get("anchor") or {}
    return a.get("path") == reg["path"] and K.in_ranges(a.get("line"), reg["ranges"])


def view_filter(recs, view, side=0):
    """side 0: labels, 1: analyzer records."""
    keep = VIEW_SIDES[view][side]
    return [r for r in recs if V.counted(r) and (keep == "both" or V.site_status(r) == "site")]


def core_axes_obs(r, t):
    rs, ts = r.get("sources") or [], t.get("sources") or []
    pairs, ur, ut = C.pair_sources(rs, ts, ("required", "provided"))
    ok = not ur and not ut
    for i, j in pairs:
        a, b = rs[i].get("required") or {}, ts[j].get("required") or {}
        if any(C.axis_str(ax, a.get(ax)) != C.axis_str(ax, b.get(ax)) for ax in CORE_AXES):
            ok = False
    return "agree" if ok else "differ"


def region_rows(regions, labels, records, level, analysed=None):
    """Per labelled region with records of this level: counts for every measure.
    records: {(repo, level): [records]}. Returns (rows, confusion, status table, counts)."""
    rows = []
    conf = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
    status = defaultdict(lambda: defaultdict(float))
    cnt = Counter()
    cov_cache, inst_cache = {}, {}
    for reg in regions:
        key = (reg["repo"], level)
        if key not in records or reg["region_key"] not in labels:
            continue
        recs = records[key]
        if key not in cov_cache:
            cov_cache[key] = C.coverage_map(recs, {reg["repo"]: analysed[reg["repo"]]}
                                            if analysed and reg["repo"] in analysed else None)
            inst_cache[key] = C.index_instantiations(recs)
        cov = cov_cache[key]
        lab = [r for r in labels[reg["region_key"]] if in_region(r, reg)]
        tst = [t for t in recs if t.get("record_type") == "site" and in_region(t, reg)]
        sw = (reg["w_i"] or 0) / reg["pi_r_given_i"] if reg["pi_r_given_i"] else 0.0
        row = {"region_key": reg["region_key"], "repo": reg["repo"], "pi": reg["pi_r_given_i"], "sw": sw}
        reach = C.covered({"repo": reg["repo"], "commit": reg.get("commit"), "anchor": {"path": reg["path"]}}, cov)
        row["in_reach"] = reach
        row["coverage_mechanism"] = C.coverage_mechanism({"repo": reg["repo"], "commit": reg.get("commit")}, cov)
        for view in VIEWS:
            R, T = view_filter(lab, view, 0), view_filter(tst, view, 1)
            if not reach:
                row[f"{view}.outside"] = len(R)
                R = []
            else:
                row[f"{view}.outside"] = 0
            exact, near, _, _, _, _ = C.match_records(R, T)
            row[f"{view}.prec"] = (len(exact), len(T))
            row[f"{view}.rec"] = (len(exact), len(R))
            row[f"{view}.near"] = len(near)
            row[f"{view}.labels_all"] = len(view_filter(lab, view, 0))
            for pop, test in (("traversal", lambda x: x.get("kind_family") in V.TRAVERSAL_FAMILIES),
                              ("access", lambda x: x.get("kind_family") == "access")):
                row[f"{view}.prec.{pop}"] = (sum(1 for _, t in exact if test(t)), sum(1 for t in T if test(t)))
                row[f"{view}.rec.{pop}"] = (sum(1 for r, _ in exact if test(r)), sum(1 for r in R if test(r)))
            if view == "undetermined_as_site":
                ss = [(r, t) for r, t in exact if V.site_status(r) == "site" and V.site_status(t) == "site"]
                obs = C.field_observations(ss, None, inst_cache[key], cnt)
                fy = defaultdict(lambda: [0, 0])
                for f, a, b, _ in obs:
                    if f in CORE_FIELDS and a not in (C.ABSENT, "(no source)") and b not in (C.ABSENT, "(no source)"):
                        fy[f][0] += a == b
                        fy[f][1] += 1
                    if f in CONFUSION_FIELDS:
                        conf[f][a][b] += sw
                for r, t in ss:
                    v = core_axes_obs(r, t)
                    fy["required.core_axes"][0] += v == "agree"
                    fy["required.core_axes"][1] += 1
                row["fields"] = {f: tuple(v) for f, v in fy.items()}
                if reach:
                    rm = {V.anchor_key(r["anchor"]): r for r in R}
                    tm = {V.anchor_key(t["anchor"]): t for t in T}
                    for k in set(rm) | set(tm):
                        status[C._status_cat(rm.get(k))][C._status_cat(tm.get(k))] += sw
        rows.append(row)
    return rows, conf, status, cnt


def estimate(rows, repos, getter, domain=None):
    """Weighted per-site ratio (estimators.share, weighting site) with a 95% interval, and the
    unweighted ratio. getter(row) -> (y, n) or None."""
    regs = []
    uy = un = 0
    for row in rows:
        v = getter(row)
        if v is None:
            continue
        y, n = v
        if domain is not None and not domain(repos[row["repo"]]):
            continue
        uy, un = uy + y, un + n
        regs.append({"repo": row["repo"], "pi": row["pi"] or 1.0, "y": y, "n": n})
    if un == 0:
        return {"est": None, "lo": None, "hi": None, "unweighted": None, "n": 0, "repos": 0}
    used = {r["repo"] for r in regs}
    # domain estimation over every labelled repository: repositories without regions in this
    # measure's domain keep their stratum and contribute z_i = 0 (estimators.share `domain`)
    res = E.share(repos, regs, weighting="site", domain=lambda x: x["repo"] in used)
    est, se = res.get("est"), res.get("se")
    lo = hi = None
    if est is not None and est == est and se == se:
        lo, hi = E.ci(res)
    return {"est": est if est == est else None, "lo": lo, "hi": hi, "se": se if se == se else None,
            "unweighted": uy / un, "n": un, "repos": len(used), "single_repo_strata": res.get("singles", [])}


def measures(rows, repos, domain=None):
    out = {}
    for view in VIEWS:
        out[f"{view}.precision"] = estimate(rows, repos, lambda r, v=view: r[f"{v}.prec"], domain)
        out[f"{view}.recall"] = estimate(rows, repos, lambda r, v=view: r[f"{v}.rec"], domain)
        for pop in ("traversal", "access"):
            out[f"{view}.precision.{pop}"] = estimate(rows, repos, lambda r, v=view, p=pop: r[f"{v}.prec.{p}"], domain)
            out[f"{view}.recall.{pop}"] = estimate(rows, repos, lambda r, v=view, p=pop: r[f"{v}.rec.{p}"], domain)
        out[f"{view}.outside_reach_share"] = estimate(
            rows, repos, lambda r, v=view: (r[f"{v}.outside"], r[f"{v}.labels_all"]), domain)
    return out


def field_measures(rows, repos, domain=None):
    return {f: estimate(rows, repos, lambda r, f=f: r.get("fields", {}).get(f), domain) for f in CORE_FIELDS}


def proxy_vs_full(regions, records, level, full="F"):
    """Agreement of a proxy level with F inside the labelled regions, F as the reference."""
    rows = []
    for reg in regions:
        kp, kf = (reg["repo"], level), (reg["repo"], full)
        if kp not in records or kf not in records:
            continue
        P = view_filter([t for t in records[kp] if t.get("record_type") == "site" and in_region(t, reg)],
                        "undetermined_as_site", 1)
        F = view_filter([t for t in records[kf] if t.get("record_type") == "site" and in_region(t, reg)],
                        "undetermined_as_site", 1)
        exact, _, _, _, _, _ = C.match_records(F, P)
        nc = [(V.needed_class(f), V.needed_class(p)) for f, p in exact]
        rows.append({"repo": reg["repo"], "pi": reg["pi_r_given_i"], "prec": (len(exact), len(P)),
                     "rec": (len(exact), len(F)), "nc": (sum(a == b for a, b in nc), len(nc))})
    return rows


def run(lang, regions, labels, records, levels, repos, analysed=None, full="F"):
    res = {"language": lang, "levels": {}, "regions_labelled": sum(1 for r in regions if r["region_key"] in labels),
           "repositories": len({r["repo"] for r in regions if r["region_key"] in labels})}
    builds = sorted({repos[r]["build_status"] for r in repos})
    doms = sorted({repos[r]["frame_domain"] for r in repos})
    full_repos = {r for (r, lv) in records if lv == full}
    for lv in levels:
        rows, conf, status, cnt = region_rows(regions, labels, records, lv, analysed if lv == full else None)
        if not rows:
            res["levels"][lv] = {"regions": 0}
            continue
        ent = {"regions": len(rows), "repositories": len({r["repo"] for r in rows}),
               "regions_outside_reach": sum(1 for r in rows if not r["in_reach"]),
               # how the level's reach was known, per repository: file_records (the engine's file
               # records: outside only with analysed false), analysed_files (--analysed-files), none
               "coverage_mechanism": dict(Counter(m for _, m in {(r["repo"], r["coverage_mechanism"])
                                                                for r in rows})),
               "detection": measures(rows, repos), "fields": field_measures(rows, repos),
               "by_build_status": {b: measures(rows, repos, lambda x, b=b: x["build_status"] == b) for b in builds},
               "by_frame_domain": {d: measures(rows, repos, lambda x, d=d: x["frame_domain"] == d) for d in doms},
               "fields_by_build_status": {b: field_measures(rows, repos, lambda x, b=b: x["build_status"] == b)
                                          for b in builds},
               "confusion_weighted": {f: {a: dict(v) for a, v in m.items()} for f, m in conf.items()},
               "status_table_weighted": {a: dict(v) for a, v in status.items()},
               "generic_sites": dict(cnt)}
        if lv != full and full_repos:
            ent["on_full_level_repositories"] = {
                "detection": measures(rows, repos, lambda x: x["repo"] in full_repos),
                "fields": field_measures(rows, repos, lambda x: x["repo"] in full_repos)}
            pv = proxy_vs_full(regions, records, lv, full)
            if pv:
                ent["against_full_level"] = {
                    "precision": estimate(pv, repos, lambda r: r["prec"]),
                    "recall": estimate(pv, repos, lambda r: r["rec"]),
                    "needed_class_agreement": estimate(pv, repos, lambda r: r["nc"]), "regions": len(pv)}
        res["levels"][lv] = ent
    return res


# ---------------------------------------------------------------------- loading (main-study layout)
def repos_from_regions(regions):
    repos = {}
    for r in regions:
        repos.setdefault(r["repo"], {"repo": r["repo"], "stratum": r.get("stratum") or "_", "w": r.get("w_i") or 1.0,
                                     "N_h": K.fnum(r.get("N_h")), "build_status": r.get("build_status") or "",
                                     "frame_domain": r.get("frame_domain") or "", "full_arm": r.get("full_arm"),
                                     "slug": r.get("slug") or ""})
    return repos


def labels_from_layout(lang, labels_root, manifest_dir, ref_dir=None, convert=False):
    regions, tasks = K.load_manifest(manifest_dir)
    lbt = K.labels_by_task(labels_root, lang, regions, tasks)
    ref_ans, ref = {}, []
    if ref_dir:
        ref = K.read_jsonl(os.path.join(ref_dir, "labels.jsonl"))
        ref_ans = {a.get("region_key"): a for a in K.read_jsonl(os.path.join(ref_dir, "answers.jsonl"))}
    labels = {}
    for t in tasks:
        if t["copy"] != 1:
            continue
        reg = regions[t["region_key"]]
        recs, ans, _ = lbt[t["task_id"]]
        if t["region_key"] in ref_ans:
            recs = [r for r in ref if r.get("repo") == reg["repo"] and in_region(r, reg)]
        elif ans is None:
            continue                      # not labelled (yet)
        if convert:
            recs, _, _ = C.convert_v1_file(recs)
        labels[t["region_key"]] = recs
    return list(regions.values()), labels


def load_records(regions, records_root, levels, repos):
    """{(repo, level): records anchored in a labelled file (sites), instantiations of those
    files, and every file record}."""
    paths = defaultdict(set)
    for r in regions:
        paths[r["repo"]].add(r["path"])
    out = {}
    for repo, ps in paths.items():
        slug = repos[repo].get("slug") or K.slug_of(repo)
        for lv in levels:
            base = os.path.join(records_root, slug, lv)
            f = next((os.path.join(base, n) for n in ("records.jsonl.gz", "records.jsonl")
                      if os.path.exists(os.path.join(base, n))), None)
            if not f:
                continue
            keep = []
            with K.open_text(f) as fh:
                for line in fh:
                    if not line.strip():
                        continue
                    if '"record_type": "file"' not in line and not any(p in line for p in ps):
                        continue
                    x = json.loads(line)
                    rt = x.get("record_type")
                    if rt == "file" or (rt == "site" and (x.get("anchor") or {}).get("path") in ps) or \
                            (rt == "instantiation" and (x.get("site_anchor") or {}).get("path") in ps):
                        keep.append(x)
            out[(repo, lv)] = keep
    return out


# ---------------------------------------------------------------------- report
def _c(m):
    if not m or m.get("est") is None:
        return "n/a" if not m or m.get("unweighted") is None else f"n/a (unw. {m['unweighted']:.3f})"
    ci = f" [{m['lo']:.3f}, {m['hi']:.3f}]" if m.get("lo") is not None else ""
    return f"{m['est']:.3f}{ci} (unw. {m['unweighted']:.3f}; n {m['n']}, {m['repos']} repos)"


def markdown(res):
    L = [f"## Analyzer accuracy against labels, {res['language']} (region design)", "",
         f"Labelled regions: {res['regions_labelled']} in {res['repositories']} repositories. Weighted per-site "
         "ratios with 95% intervals (repository-clustered linearisation, estimators.share), unweighted in brackets.",
         "Views: `site_only` (site against site), `undetermined_as_site` (undetermined counted as sites on both "
         "sides), `predicted_undetermined_as_site` (labels: sites; analyzer: sites and undetermined predictions). "
         "Coverage mechanism per level: " + "; ".join(f"{lv} {e.get('coverage_mechanism')}" for lv, e in
                                                     res["levels"].items() if e.get("regions")) + ".",
         "", "### Detection", "", "| Level | View | precision | recall | traversal precision | traversal recall | "
         "access precision | access recall | outside reach (share of label sites) |", "|---|---|---|---|---|---|---|---|---|"]
    for lv, e in res["levels"].items():
        if not e.get("regions"):
            L.append(f"| {lv} | - | no records in the labelled regions | | | | | | |")
            continue
        d = e["detection"]
        for view in VIEWS:
            L.append(f"| {lv} | {view} | {_c(d[view + '.precision'])} | {_c(d[view + '.recall'])} | "
                     f"{_c(d[view + '.precision.traversal'])} | {_c(d[view + '.recall.traversal'])} | "
                     f"{_c(d[view + '.precision.access'])} | {_c(d[view + '.recall.access'])} | "
                     f"{_c(d[view + '.outside_reach_share'])} |")
    L += ["", "### By build status and frame domain (view site_only)", "",
          "| Level | Split | Value | precision | recall | recall, undetermined predictions as sites |", "|---|---|---|---|---|---|"]
    for lv, e in res["levels"].items():
        if not e.get("regions"):
            continue
        for split, key in (("build", "by_build_status"), ("domain", "by_frame_domain")):
            for v, d in e[key].items():
                L.append(f"| {lv} | {split} | {v or '(none)'} | {_c(d['site_only.precision'])} | "
                         f"{_c(d['site_only.recall'])} | {_c(d['predicted_undetermined_as_site.recall'])} |")
    L += ["", "### Field accuracy over site/site exact matches", "", "| Field | " +
          " | ".join(lv for lv, e in res["levels"].items() if e.get("regions")) + " |",
          "|---" * (1 + sum(1 for e in res["levels"].values() if e.get("regions"))) + "|"]
    for f in CORE_FIELDS:
        L.append(f"| `{f}` | " + " | ".join(_c(e["fields"][f]) for e in res["levels"].values() if e.get("regions")) + " |")
    L += ["", "### Proxy against full level", "", "| Level | precision vs F | recall vs F | needed class agreement | "
          "precision vs labels on F repositories | recall vs labels on F repositories |", "|---|---|---|---|---|---|"]
    for lv, e in res["levels"].items():
        if e.get("against_full_level"):
            a, o = e["against_full_level"], e["on_full_level_repositories"]["detection"]
            L.append(f"| {lv} | {_c(a['precision'])} | {_c(a['recall'])} | {_c(a['needed_class_agreement'])} | "
                     f"{_c(o['site_only.precision'])} | {_c(o['site_only.recall'])} |")
    for lv, e in res["levels"].items():
        if not e.get("regions"):
            continue
        L += ["", f"### Weighted confusion matrices, {lv} (rows labels, columns analyzer)", ""]
        for f in ("needed_class", "site_status", "sources.structure.class", "sources.required.access"):
            m = e["confusion_weighted"].get(f)
            if not m:
                continue
            cols = sorted({b for row in m.values() for b in row} | set(m), key=str)
            L += [f"**`{f}`**", "", "| label \\ analyzer | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
            for a in sorted(m, key=str):
                L.append(f"| {a} | " + " | ".join(f"{m[a].get(b, 0):.4g}" for b in cols) + " |")
            L.append("")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--lang", required=True, choices=K.LANGS)
    ap.add_argument("--labels-root", default=os.path.join(K.MS, "labels"))
    ap.add_argument("--manifest-dir")
    ap.add_argument("--reference")
    ap.add_argument("--records-root", required=True)
    ap.add_argument("--levels", nargs="+", default=list(K.LEVELS))
    ap.add_argument("--analysed-files", help="JSON {repo: [paths]}: files the full level analysed (compile database)")
    ap.add_argument("--convert-v1", action="store_true")
    ap.add_argument("--out-dir")
    a = ap.parse_args(argv)
    md = a.manifest_dir or os.path.join(a.labels_root, "_manifests", a.lang)
    regions, labels = labels_from_layout(a.lang, a.labels_root, md, a.reference, a.convert_v1)
    repos = repos_from_regions(regions)
    records = load_records([r for r in regions if r["region_key"] in labels], a.records_root, a.levels, repos)
    analysed = {k: set(v) for k, v in json.load(open(a.analysed_files)).items()} if a.analysed_files else None
    res = run(a.lang, regions, labels, records, a.levels, repos, analysed)
    od = a.out_dir or os.path.join(K.MS, "out", "accuracy", a.lang)
    K.write_json(os.path.join(od, "accuracy.json"), res)
    with open(os.path.join(od, "accuracy.md"), "w") as f:
        f.write(markdown(res))
    print(f"{a.lang}: {res['regions_labelled']} labelled regions; written to {od}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
