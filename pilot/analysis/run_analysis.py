#!/usr/bin/env python3
"""Pilot label agreement and analyzer accuracy (PLAN.md D5; decisions D-001, D-011..D-016).

Re-runnable per language as labels arrive; runs on incomplete data and reports what is
missing. Reads labels, tasks, manifests, units-status and engine records; writes only under
pilot/analysis/.

Usage (from the repository root):
  python3 -I pilot/analysis/run_analysis.py [--langs swift rust] [--bootstrap 1000]
         [--permutations 999] [--no-records] [--no-full]

Outputs: pilot/analysis/out/<language>/*.csv|*.json, pilot/analysis/out/pooled/*,
pilot/analysis/adjudication/<language>/items.jsonl|items.md, and pilot/analysis/README.md
(regenerated: tables plus fixed text on what each number estimates and its limits).
"""
import argparse
import csv
import json
import math
import os
import random
import re
import sys
import time
from collections import defaultdict, Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pilot_data as D  # noqa: E402
import validate as V    # noqa: E402
import compare as C     # noqa: E402
import metrics as M     # noqa: E402

OUT = os.path.join(HERE, "out")
ADJ = os.path.join(HERE, "adjudication")
NAN = float("nan")

AXES9 = V.AXES
CORE_AXES = ["passes", "direction", "access", "size", "position", "mutation"]   # analyzers/README.md core tier
AGREE_FIELDS = (["anchor", "kind_family", "kind", "stages.ops", "sources.count", "sources.role",
                 "sources.structure.class"] + [f"sources.required.{a}" for a in AXES9] +
                ["required.all_axes", "needed_class", "consumption.mode", "early_exit", "mutation", "escapes",
                 "context.code_role"])
CORE_FIELDS = (["kind_family", "kind", "stages.ops", "sources.count", "sources.role", "sources.structure.class"] +
               [f"sources.required.{a}" for a in CORE_AXES] + [f"sources.provided.{a}" for a in CORE_AXES] +
               ["required.core_axes", "needed_class", "consumption.mode", "early_exit", "mutation", "escapes",
                "context.code_role", "context.vendored", "context.generated", "context.generic.in_generic_definition"])
HEADLINE_FIELDS = ["kind_family", "stages.ops", "needed_class", "required.core_axes", "sources.structure.class"]
BREAKDOWN_FIELDS = ["kind_family", "stages.ops", "needed_class", "required.all_axes", "all_listed"]


def fmt(x, d=3):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "n/a"
    return f"{x:.{d}f}"


def fci(est, lo, hi, d=3):
    if est is None or (isinstance(est, float) and math.isnan(est)):
        return "n/a"
    if lo is None or (isinstance(lo, float) and math.isnan(lo)):
        return fmt(est, d)
    return f"{fmt(est, d)} [{fmt(lo, d)}, {fmt(hi, d)}]"


def cell(x, est="est", lo="lo", hi="hi"):
    """Compact cell: site-weighted [CI] · repository-weighted [CI] · unweighted · n (top repository's weight share)."""
    if not x or not x.get("n"):
        return "n/a"
    return (f"site {fci(x[est], x[lo], x[hi])} · repo {fci(x['repo_est'], x['repo_lo'], x['repo_hi'])} · "
            f"unw {fmt(x['unweighted'])} · n={x['n']}/{x['clusters']}r (top {fmt(x['top_share'], 2)})")


def write_csv(path, rows, cols=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    cols = cols or (list(rows[0].keys()) if rows else ["empty"])
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: (fmt(v, 4) if isinstance(v, float) else v) for k, v in r.items()})


def md_table(rows, cols, heads=None):
    heads = heads or cols
    L = ["| " + " | ".join(heads) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        L.append("| " + " | ".join(str(r.get(c, "")) for c in cols) + " |")
    return "\n".join(L)


# ====================================================================== pair fields
def pair_fields(r1, r2):
    """field -> (v1, v2) for one pair of site records (labels or label vs analyzer record):
    site fields, and source fields over the optimal source pairing (lists, one per pair)."""
    out = defaultdict(list)
    f1, f2 = C.site_fields(r1), C.site_fields(r2)
    for k in f1:
        out[k].append((f1[k], f2[k]))
    out["anchor"].append(("same", "same" if D.anchor_key(r1) == D.anchor_key(r2) else "different"))
    s1, s2 = r1.get("sources") or [], r2.get("sources") or []
    pairs, u1, u2 = C.pair_sources(s1, s2, ("required", "provided"))
    allax, coreax = True, True
    for i, j in pairs:
        a, b = C.source_fields(s1[i]), C.source_fields(s2[j])
        for k in a:
            out[f"sources.{k}"].append((a[k], b[k]))
        for ax in AXES9:
            if a[f"required.{ax}"] != b[f"required.{ax}"]:
                allax = False
                if ax in CORE_AXES:
                    coreax = False
    for i in u1:
        for k, v in C.source_fields(s1[i]).items():
            out[f"sources.{k}"].append((v, "(no source)"))
    for j in u2:
        for k, v in C.source_fields(s2[j]).items():
            out[f"sources.{k}"].append(("(no source)", v))
    same_n = len(s1) == len(s2)
    out["required.all_axes"].append(("agree", "agree" if (allax and same_n) else "differ"))
    out["required.core_axes"].append(("agree", "agree" if (coreax and same_n) else "differ"))
    return out


EXAMPLE_DIRS = {"Examples", "Example", "Demo", "Demos", "Samples", "Sample"}


def known_split(r1, r2, pf):
    """Systematic splits the coordinator identified as codebook defects (tabulated separately).
    Returns a list of split names that explain a disagreement of this pair."""
    out = []

    def differs(f):
        return any(v1 != v2 for v1, v2 in pf.get(f, []))
    path = (r1.get("anchor") or {}).get("path") or ""
    if differs("context.code_role") and EXAMPLE_DIRS & set(path.split("/")[:-1]):
        out.append("code role: capitalised Examples/Example/Demo directory (Swift)")
    ops1 = [s.get("op") for s in r1.get("stages") or []]
    ops2 = [s.get("op") for s in r2.get("stages") or []]
    if differs("early_exit") and ("slice" in ops1 or "slice" in ops2) and (len(ops1) <= 2 or len(ops2) <= 2):
        out.append("early exit of a standalone slice with a variable bound, R-EXIT vs R-OP slice (Julia)")
    rules = set(r1.get("rules") or []) | set(r2.get("rules") or [])
    if (differs("early_exit") or differs("sources.required.size")) and r1.get("kind_family") == "loop" \
            and r2.get("kind_family") == "loop" and any(x.startswith("R-LOOP-4") for x in rules):
        out.append("loop bound that is not a size query (raw buffers), R-LOOP-4 (C++)")
    return out


def present(v):
    return v not in (C.ABSENT, "(no source)")


# ====================================================================== weighted ratios with cluster bootstrap
def wratio(rows, B, seed=20261206, level=0.95):
    """rows: (cluster, weight, y[, repo weight]). Returns
      est        site-weighted Hajek ratio sum w y / sum w (w = 1/pi_j: the population of sites;
                 large repositories dominate),
      repo_est   per-repository estimand (design.md 1.2): sum_i wi p_i / sum_i wi with p_i the
                 site-weighted ratio within repository i and wi = 1/pi_i,
      unweighted share of the sample, top_share = largest repository's share of sum w,
    with percentile bootstrap intervals over clusters for est and repo_est."""
    if not rows:
        return {"est": NAN, "lo": NAN, "hi": NAN, "n": 0, "clusters": 0, "unweighted": NAN,
                "repo_est": NAN, "repo_lo": NAN, "repo_hi": NAN, "top_share": NAN}
    cl = defaultdict(lambda: [0.0, 0.0, 0.0])
    for row in rows:
        c, w, y = row[0], row[1], row[2]
        wi = row[3] if len(row) > 3 and row[3] else 1.0
        cl[c][0] += w * y
        cl[c][1] += w
        cl[c][2] = wi
    keys = sorted(cl, key=str)

    def stats(ks):
        n = sum(cl[k][0] for k in ks)
        d = sum(cl[k][1] for k in ks)
        rn = sum(cl[k][2] * cl[k][0] / cl[k][1] for k in ks if cl[k][1])
        rd = sum(cl[k][2] for k in ks if cl[k][1])
        return (n / d if d else NAN), (rn / rd if rd else NAN)
    est, rest = stats(keys)
    den = sum(cl[k][1] for k in keys)
    unw = sum(r[2] for r in rows) / len(rows)
    lo = hi = rlo = rhi = NAN
    if B and len(keys) > 1:
        rng = random.Random(seed)
        v1, v2 = [], []
        for _ in range(B):
            ks = [keys[rng.randrange(len(keys))] for _ in keys]
            a1, a2 = stats(ks)
            v1.append(a1)
            v2.append(a2)
        lo, hi = M.percentile_ci(v1, level)
        rlo, rhi = M.percentile_ci(v2, level)
    return {"est": est, "lo": lo, "hi": hi, "n": len(rows), "clusters": len(keys), "unweighted": unw,
            "repo_est": rest, "repo_lo": rlo, "repo_hi": rhi,
            "top_share": max(cl[k][1] for k in keys) / den if den else NAN}


# ====================================================================== agreement
def agreement_data(ld, lang):
    """Per-language agreement items: A detection pairs, A field pairs, B regions."""
    tasks = ld["tasks"]
    L1, L2 = ld["labellers"].get("L1"), ld["labellers"].get("L2")
    det, fpairs, regions = [], [], []
    if not (L1 and L2):
        return det, fpairs, regions
    for tid, t in sorted(tasks.items()):
        a1, a2 = L1["assign"][tid], L2["assign"][tid]
        if a1["status"] not in ("site", "nosite") or a2["status"] not in ("site", "nosite"):
            continue
        cl = f"{lang}|{t['repo']}"
        if t["sample"] == "A":
            det.append({"lang": lang, "cluster": cl, "task": tid, "s1": a1["status"], "s2": a2["status"]})
            if a1["labels"] and a2["labels"]:
                r1, r2 = a1["labels"][0], a2["labels"][0]
                c1, c2 = D.label_conf(r1), D.label_conf(r2)
                conf = min([c for c in (c1, c2) if c], key=lambda c: D.CONF_RANK[c]) if (c1 or c2) else "none"
                pf = pair_fields(r1, r2)
                fpairs.append({"lang": lang, "cluster": cl, "task": tid, "r1": r1, "r2": r2, "conf": conf,
                               "J": sorted(D.label_jcases(r1) | D.label_jcases(r2)),
                               "fam": r1.get("kind_family"), "splits": known_split(r1, r2, pf), "fields": pf})
        else:
            l1, l2 = a1["labels"], a2["labels"]
            ex, near, u1, u2, _, _ = C.match_records(l1, l2)
            regions.append({"lang": lang, "cluster": cl, "task": tid, "n1": len(l1), "n2": len(l2),
                            "exact": len(ex), "near": len(near), "only1": len(u1), "only2": len(u2),
                            "exact_pairs": ex, "near_pairs": near, "u1": u1, "u2": u2})
    return det, fpairs, regions


def agreement_tables(det, fpairs, regions, B):
    out = {}
    pairs = [(d["s1"], d["s2"]) for d in det]
    ag = M.agreement(pairs, categories=["site", "nosite"], clusters=[d["cluster"] for d in det], B=B) if pairs else None
    out["detection"] = ag
    rows = []
    for f in AGREE_FIELDS:
        obs, cl = [], []
        for p in fpairs:
            for v1, v2 in p["fields"].get(f, []):
                if present(v1) and present(v2):
                    obs.append((v1, v2))
                    cl.append(p["cluster"])
        if not obs:
            rows.append({"field": f, "n": 0})
            continue
        a = M.agreement(obs, clusters=cl, B=B)
        o = a["overall"]
        if f in ("anchor", "required.all_axes", "required.core_axes"):   # one-sided encoding: only raw is meaningful
            for k in ("kappa", "ac1"):
                o[k] = {"est": NAN, "ci": [NAN, NAN]}
        rows.append({"field": f, "n": len(obs), "clusters": len(set(cl)),
                     "raw": o["raw"]["est"], "raw_lo": o["raw"].get("ci", [NAN, NAN])[0],
                     "raw_hi": o["raw"].get("ci", [NAN, NAN])[1],
                     "kappa": o["kappa"]["est"], "kappa_lo": o["kappa"].get("ci", [NAN, NAN])[0],
                     "kappa_hi": o["kappa"].get("ci", [NAN, NAN])[1],
                     "ac1": o["ac1"]["est"], "ac1_lo": o["ac1"].get("ci", [NAN, NAN])[0],
                     "ac1_hi": o["ac1"].get("ci", [NAN, NAN])[1],
                     "unknown_L1": sum(1 for x, _ in obs if x == "unknown") / len(obs),
                     "unknown_L2": sum(1 for _, y in obs if y == "unknown") / len(obs)})
    out["fields"] = rows
    # breakdown by confidence and judgement case (raw agreement on composite outcomes)
    def outcome(p, f):
        if f == "all_listed":
            return all(v1 == v2 for g in AGREE_FIELDS if g not in ("anchor",) for v1, v2 in p["fields"].get(g, []))
        vs = p["fields"].get(f, [])
        return all(v1 == v2 for v1, v2 in vs) if vs else None
    groups = defaultdict(list)
    for p in fpairs:
        groups[("kind family (L1)", p["fam"])].append(p)
        groups[("kind family (L1)", "all except access")].append(p) if p["fam"] != "access" else None
        groups[("known systematic split", "none")].append(p) if not p["splits"] else None
        for sp in p["splits"]:
            groups[("known systematic split", sp)].append(p)
        groups[("confidence (lower of the two)", p["conf"])].append(p)
        groups[("judgement case flagged", "any J" if p["J"] else "none")].append(p)
        for j in p["J"]:
            groups[("judgement case", j)].append(p)
    br = []
    for (dim, val), ps in sorted(groups.items(), key=lambda kv: (kv[0][0], str(kv[0][1]))):
        row = {"dimension": dim, "value": val, "n_pairs": len(ps), "clusters": len({p["cluster"] for p in ps})}
        for f in BREAKDOWN_FIELDS:
            vals = [outcome(p, f) for p in ps]
            vals = [v for v in vals if v is not None]
            row[f] = sum(vals) / len(vals) if vals else NAN
        br.append(row)
    out["breakdown"] = br
    # sample B: which sites exist
    E = sum(r["exact"] for r in regions)
    N1 = sum(r["n1"] for r in regions)
    N2 = sum(r["n2"] for r in regions)
    Nn = sum(r["near"] for r in regions)
    dice_rows = [(r["cluster"], 1.0, 0.0) for r in regions]
    cl = defaultdict(lambda: [0, 0])
    for r in regions:
        cl[r["cluster"]][0] += 2 * r["exact"]
        cl[r["cluster"]][1] += r["n1"] + r["n2"]
    keys = sorted(cl)
    lo = hi = NAN
    if B and len(keys) > 1 and (N1 + N2):
        rng = random.Random(7)
        vals = []
        for _ in range(B):
            a = b = 0
            for _ in keys:
                k = keys[rng.randrange(len(keys))]
                a += cl[k][0]
                b += cl[k][1]
            if b:
                vals.append(a / b)
        lo, hi = M.percentile_ci(vals)
    split_b = Counter()
    for r in regions:
        for x, y in r["exact_pairs"]:
            for sp in known_split(x, y, pair_fields(x, y)):
                split_b[sp] += 1
    split_a = Counter(sp for p in fpairs for sp in p["splits"])
    expl = {}
    for f in ("required.all_axes", "all_listed"):
        dis = [p for p in fpairs if outcome(p, f) is False]
        expl[f] = {"disagreeing_pairs": len(dis), "explained_by_known_splits": sum(1 for p in dis if p["splits"])}
    out["splits_explained"] = expl
    out["splits"] = {"A_pairs": dict(split_a), "B_exact_pairs": dict(split_b)}
    out["B"] = {"regions": len(regions), "regions_with_sites_either": sum(1 for r in regions if r["n1"] or r["n2"]),
                "regions_identical_sets": sum(1 for r in regions if r["only1"] == r["only2"] == r["near"] == 0),
                "sites_L1": N1, "sites_L2": N2, "exact": E, "near": Nn,
                "only_L1": sum(r["only1"] for r in regions), "only_L2": sum(r["only2"] for r in regions),
                "dice": (2 * E / (N1 + N2)) if (N1 + N2) else NAN, "dice_lo": lo, "dice_hi": hi}
    del dice_rows
    return out


def corpus_comparison():
    """L1-vs-L2 agreement column of pilot/labels/conformance/agreement-v1.md, per language."""
    p = os.path.join(D.ROOT, "pilot", "labels", "conformance", "agreement-v1.md")
    res = {}
    if not os.path.exists(p):
        return res
    lang = None
    for line in open(p):
        m = re.match(r"## (\w+)", line)
        if m:
            lang = m.group(1)
            res[lang] = {}
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if lang and len(cells) >= 3 and re.match(r"^[0-9.]+$", cells[2] or "x"):
            res[lang][cells[0]] = (int(cells[1]), float(cells[2]))
    return res


CORPUS_NAME = {"kind_family": "kind_family", "kind": "kind", "stages.ops": "ops", "sources.count": "sources_n",
               "sources.role": "src.role", "sources.structure.class": "src.class", "consumption.mode": "consumption",
               "early_exit": "early_exit", "mutation": "mutation", "escapes": "escapes",
               "required.all_axes": "required.ALL_AXES"}
CORPUS_NAME.update({f"sources.required.{a}": f"required.{a}" for a in AXES9})


# ====================================================================== adjudication items
def adjudication_items(ld, lang, det, fpairs, regions):
    tasks = ld["tasks"]
    L1, L2 = ld["labellers"]["L1"], ld["labellers"]["L2"]
    fp = {p["task"]: p for p in fpairs}
    rg = {r["task"]: r for r in regions}
    items = []

    def strip(r):
        return {k: v for k, v in r.items() if not k.startswith("_")}
    for d in det:
        tid = d["task"]
        t = tasks[tid]
        disputed = []
        if d["s1"] != d["s2"]:
            disputed.append({"group": "detection", "field": "site?", "L1": d["s1"], "L2": d["s2"]})
        elif tid in fp:
            for f in AGREE_FIELDS:
                for v1, v2 in fp[tid]["fields"].get(f, []):
                    if v1 != v2:
                        grp = ("anchor" if f == "anchor" else "required" if f.startswith(("sources.required", "required"))
                               else "sources" if f.startswith("sources") else
                               "kind/stages" if f in ("kind", "kind_family", "stages.ops") else
                               "context" if f.startswith("context") else "site fields")
                        disputed.append({"group": grp, "field": f, "L1": v1, "L2": v2})
                        break
        if not disputed:
            continue
        a1, a2 = L1["assign"][tid], L2["assign"][tid]
        items.append({"item_id": f"{lang}-{tid}", "language": lang, "task_id": tid, "sample": "A",
                      "repo": t["repo"], "commit": ld["status"].get(t["repo"], {}).get("head_sha"),
                      "path": t["path"], "line": t["line"], "task_anchor": t["anchor"],
                      "question": "Is there a site at the task anchor, and which label is right on the disputed fields?",
                      "groups_in_dispute": sorted({x["group"] for x in disputed}), "disputed": disputed,
                      "L1": {"status": a1["status"], "match": a1["match"], "answer": {k: v for k, v in (a1["answer"] or {}).items() if not k.startswith("_")},
                             "labels": [strip(r) for r in a1["labels"]]},
                      "L2": {"status": a2["status"], "match": a2["match"], "answer": {k: v for k, v in (a2["answer"] or {}).items() if not k.startswith("_")},
                             "labels": [strip(r) for r in a2["labels"]]},
                      "decision_template": {"item_id": f"{lang}-{tid}", "choose": "L1 | L2 | custom",
                                            "status": "site | nosite (custom only)", "labels": "[records] (custom only)",
                                            "notes": ""}})
    for tid, r in rg.items():
        t = tasks[tid]
        disputed = []
        for x in r["u1"]:
            disputed.append({"group": "detection", "field": "site only in L1", "anchor": x["anchor"]})
        for x in r["u2"]:
            disputed.append({"group": "detection", "field": "site only in L2", "anchor": x["anchor"]})
        for x, y, dcol in r["near_pairs"]:
            disputed.append({"group": "anchor", "field": "same line, different anchor", "L1": x["anchor"], "L2": y["anchor"]})
        for x, y in r["exact_pairs"]:
            pf = pair_fields(x, y)
            for f in AGREE_FIELDS:
                for v1, v2 in pf.get(f, []):
                    if v1 != v2:
                        disputed.append({"group": "fields", "field": f, "anchor": x["anchor"], "L1": v1, "L2": v2})
                        break
        if not disputed:
            continue
        a1, a2 = L1["assign"][tid], L2["assign"][tid]
        items.append({"item_id": f"{lang}-{tid}", "language": lang, "task_id": tid, "sample": "B",
                      "repo": t["repo"], "commit": ld["status"].get(t["repo"], {}).get("head_sha"),
                      "path": t["path"], "start_line": t["start_line"], "end_line": t["end_line"],
                      "question": "Which traversal sites have their anchor in this range, and which label is right?",
                      "groups_in_dispute": sorted({x["group"] for x in disputed}), "disputed": disputed,
                      "L1": {"status": a1["status"], "labels": [strip(x) for x in a1["labels"]]},
                      "L2": {"status": a2["status"], "labels": [strip(x) for x in a2["labels"]]},
                      "decision_template": {"item_id": f"{lang}-{tid}", "choose": "L1 | L2 | custom",
                                            "labels": "[records] (custom only)", "notes": ""}})
    items.sort(key=lambda i: (i["repo"], i["path"], int(i.get("line") or i.get("start_line") or 0), i["task_id"]))
    d = os.path.join(ADJ, lang)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "items.jsonl"), "w") as f:
        for i in items:
            f.write(json.dumps(i, default=str) + "\n")
    L = [f"# Adjudication items, {lang}", "",
         f"{len(items)} items (one per task with any disagreement), ordered by repository, file and line. "
         "Full content in `items.jsonl`; record decisions in `decisions.jsonl` (one line per item: "
         "`{\"item_id\", \"choose\": \"L1\"|\"L2\"|\"custom\", \"status\", \"labels\", \"notes\"}`) and run "
         "`python3 -I pilot/analysis/apply_adjudication.py " + lang + "`.", "",
         "| # | item | sample | location | groups in dispute | first disputed fields |", "|---|---|---|---|---|---|"]
    for n, i in enumerate(items, 1):
        loc = f"{i['path']}:{i.get('line') or str(i.get('start_line')) + '-' + str(i.get('end_line'))}"
        first = "; ".join(f"{x['field']}: {x.get('L1', '')} / {x.get('L2', '')}" for x in i["disputed"][:3])
        L.append(f"| {n} | `{i['item_id']}` | {i['sample']} | `{i['repo'].split('/', 3)[-1]}` `{loc}` | "
                 f"{', '.join(i['groups_in_dispute'])} | {first.replace('|', '/')[:200]} |")
    with open(os.path.join(d, "items.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    return items


# ====================================================================== accuracy against labels
def ref_sets(ld):
    refs = {}
    for lab in ("L1", "L2"):
        if ld["labellers"].get(lab):
            refs[lab] = ld["labellers"][lab]
    adj = D.load_reference(ld["lang"], ld["tasks"])
    if adj:
        refs["ADJ"] = adj
    return refs


def load_records_for(ld, lang):
    """unit -> level -> (anchors, primary anchors, kept records)."""
    tasks = ld["tasks"]
    a_keys = defaultdict(set)
    b_ranges = defaultdict(list)
    for t in tasks.values():
        if t["sample"] == "A":
            a_keys[t["repo"]].add(t["akey"])
        else:
            b_ranges[t["repo"]].append((t["path"], int(t["start_line"]), int(t["end_line"])))
    out = {}
    for repo in sorted(set(a_keys) | set(b_ranges)):
        u = ld["status"].get(repo)
        if not u or not u["eligible"]:
            continue
        out[repo] = {}
        for lv in D.LEVELS:
            if lv == "F" and u["build"] != "ok":
                continue
            if lv != "F" and not u["levels"].get(lv):
                continue
            out[repo][lv] = D.load_level_records(lang, u, lv, a_keys[repo], b_ranges[repo])
    return out


def accuracy_items(ld, lang, recs, ref):
    tasks, status = ld["tasks"], ld["status"]
    A = ref["assign"]
    precA, recB, precB, fields, diff_cls = [], [], [], [], []
    for tid, t in tasks.items():
        repo = t["repo"]
        if repo not in recs:
            continue
        u = status[repo]
        a = A.get(tid)
        if not a or a["status"] not in ("site", "nosite"):
            continue
        meta = {"lang": lang, "cluster": f"{lang}|{repo}", "build": u["build"], "domain": u["frame_domain"],
                "w": t["weight"] or 0.0, "wi": t.get("wi") or 0.0}
        if t["sample"] == "A":
            hit = a["status"] == "site" and a["match"] == "exact"
            near = a["status"] == "site" and a["match"] in ("exact", "line")
            for lv, (anch, prim, kept) in recs[repo].items():
                if t["akey"] not in anch:
                    continue
                p1rec = recs[repo].get("P1", (None, None, {}))[2].get(t["akey"])
                fam = (a["labels"][0].get("kind_family") if a["labels"] else None) or \
                      (p1rec or kept.get(t["akey"]) or {}).get("kind_family")
                precA.append(dict(meta, level=lv, task=tid, hit=hit, near=near, fam=fam))
                if hit:
                    rec = kept.get(t["akey"])
                    if rec is not None:
                        pf = pair_fields(a["labels"][0], rec)
                        fields.append(dict(meta, level=lv, task=tid, fields=pf, fam=a["labels"][0].get("kind_family")))
        else:
            ref_sites = a["labels"] if a["status"] == "site" else []
            ref_keys = {D.anchor_key(r) for r in ref_sites}
            ref_lines = {(r["anchor"]["path"], r["anchor"]["line"]) for r in ref_sites}
            lo, hi = int(t["start_line"]), int(t["end_line"])
            for lv, (anch, prim, kept) in recs[repo].items():
                lines = {(k[0], k[1]) for k in anch if k[0] == t["path"] and lo <= (k[1] or 0) <= hi}
                for r in ref_sites:
                    k = D.anchor_key(r)
                    recB.append(dict(meta, level=lv, task=tid, hit=k in anch,
                                     near=(k in anch) or (k[0], k[1]) in lines, fam=r.get("kind_family")))
                for k in anch:
                    if k[0] == t["path"] and lo <= (k[1] or 0) <= hi:
                        precB.append(dict(meta, level=lv, task=tid, hit=k in ref_keys, near=(k[0], k[1]) in ref_lines,
                                          fam=kept[k].get("kind_family") if k in kept else None))
    return precA, recB, precB, fields


def subgroup_iter(rows):
    yield ("all", "all"), rows
    yield ("excluding access sites", "kind_family != access"), [r for r in rows if r.get("fam") != "access"]
    for dim in ("build", "domain"):
        vals = sorted({r[dim] for r in rows})
        for v in vals:
            yield (dim, v), [r for r in rows if r[dim] == v]


def accuracy_tables(precA, recB, precB, fields, B, levels):
    det_rows, fld_rows, conf_rows = [], [], []
    for lv in levels:
        for name, rows, key in (("precision_A (exact anchor)", precA, "hit"), ("precision_A (same line)", precA, "near"),
                                ("recall_B (exact anchor)", recB, "hit"), ("recall_B (same line)", recB, "near"),
                                ("precision_B (exact anchor)", precB, "hit")):
            lr = [r for r in rows if r["level"] == lv]
            for (dim, val), sub in subgroup_iter(lr):
                w = wratio([(r["cluster"], r["w"], 1.0 if r[key] else 0.0, r.get("wi")) for r in sub], B)
                det_rows.append({"level": lv, "measure": name, "subgroup": dim, "value": val, "est": w["est"],
                                 "lo": w["lo"], "hi": w["hi"], "repo_est": w["repo_est"], "repo_lo": w["repo_lo"],
                                 "repo_hi": w["repo_hi"], "unweighted": w["unweighted"], "top_share": w["top_share"],
                                 "n": w["n"], "clusters": w["clusters"]})
        lf = [r for r in fields if r["level"] == lv]
        for (dim, val), sub in subgroup_iter(lf):
            for f in CORE_FIELDS if dim == "all" else HEADLINE_FIELDS:
                rows, unk, conf = [], 0, Counter()
                for r in sub:
                    for v_ref, v_test in r["fields"].get(f, []):
                        if not present(v_ref):
                            continue
                        rows.append((r["cluster"], r["w"], 1.0 if v_ref == v_test else 0.0, r.get("wi")))
                        unk += v_test == "unknown"
                        conf[(v_ref, v_test)] += 1
                if not rows:
                    continue
                w = wratio(rows, B)
                fld_rows.append({"level": lv, "field": f, "subgroup": dim, "value": val, "accuracy": w["est"],
                                 "lo": w["lo"], "hi": w["hi"], "n": w["n"], "clusters": w["clusters"],
                                 "repo_est": w["repo_est"], "repo_lo": w["repo_lo"], "repo_hi": w["repo_hi"],
                                 "unweighted": w["unweighted"], "top_share": w["top_share"],
                                 "test_unknown_share": unk / len(rows)})
                if dim == "all":
                    for (a, b), n in sorted(conf.items(), key=str):
                        conf_rows.append({"level": lv, "field": f, "reference": a, "test": b, "count": n})
    return det_rows, fld_rows, conf_rows


def differential(precA, fields, levels, perms):
    out = []
    for lv in levels:
        rows = [r for r in precA if r["level"] == lv]
        if len({r["build"] for r in rows}) >= 2:
            mw = sum(r["w"] for r in rows) / len(rows) or 1.0
            calib = [{"cluster": r["cluster"], "truth": "hit", "proxy": "hit" if r["hit"] else "miss",
                      "weight": r["w"] / mw, "build": r["build"]} for r in rows]
            d = M.differential_error(calib, "build", permutations=perms)
            out.append({"level": lv, "outcome": "precision_A (hit vs miss)", "groups": "/".join(d["groups"]),
                        "statistic": d["statistic"], "p_value": d["p_value"], "n": len(rows),  # weights normalised to mean 1
                        "by_group": "; ".join(f"{g}: miss rate {fmt(v['error_rate'])} (n={v['n']})"
                                              for g, v in d["by_group"].items())})
        frows = [r for r in fields if r["level"] == lv]
        calib = []
        for r in frows:
            for v_ref, v_test in r["fields"].get("needed_class", []):
                if present(v_ref) and present(v_test):
                    calib.append({"cluster": r["cluster"], "truth": v_ref, "proxy": v_test, "weight": r["w"],
                                  "build": r["build"]})
        if calib:
            mw = sum(c["weight"] for c in calib) / len(calib) or 1.0
            for c in calib:
                c["weight"] /= mw
        if len({c["build"] for c in calib}) >= 2:
            d = M.differential_error(calib, "build", permutations=perms)
            out.append({"level": lv, "outcome": "needed_class (proxy vs reference)", "groups": "/".join(d["groups"]),
                        "statistic": d["statistic"], "p_value": d["p_value"], "n": len(calib),
                        "by_group": "; ".join(f"{g}: error {fmt(v['error_rate'])} (n={v['n']})"
                                              for g, v in d["by_group"].items())})
    return out


def subset_shares(ld, recs):
    """Per level: weighted share of its primary-scope detections that are also P1 primary
    detections (the population sample-A precision speaks for), with weights 1/pi_i."""
    pi = {}
    for t in ld["tasks"].values():
        if t["sample"] == "A" and t.get("weight"):
            pass
    man = os.path.join(D.LABEL_DIR, ld["lang"], "manifest_A.csv")
    with open(man, newline="") as f:
        for r in csv.DictReader(f):
            if r.get("pi_i"):
                pi[r["repo"]] = float(r["pi_i"])
    tot = defaultdict(lambda: [0.0, 0.0, 0, 0])
    for repo, lvls in recs.items():
        if "P1" not in lvls or repo not in pi:
            continue
        p1 = lvls["P1"][1]
        w = 1 / pi[repo]
        for lv, (anch, prim, kept) in lvls.items():
            inter = len(prim & p1)
            tot[lv][0] += w * inter
            tot[lv][1] += w * len(prim)
            tot[lv][2] += inter
            tot[lv][3] += len(prim)
    return {lv: {"share_in_P1": (v[0] / v[1]) if v[1] else NAN, "detections": v[3], "in_P1": v[2]}
            for lv, v in tot.items()}


# ====================================================================== access sites with literal indices
CHECKOUTS = "/home/user/research-work/pilot-units"
_LINES = {}
LIT = re.compile(r"^\s*-?\d+(\s*,\s*-?\d+)*\s*$")
ENDREL = re.compile(r"^\s*(end|begin|startIndex|endIndex)(\s*[-+]\s*\d+)?\s*$")


def index_kind(lang, slug, rec):
    """Category of an access site's index: `literal` (integer literal(s), e.g. sp[1], T[1,1]),
    `end-relative constant` (end, end-1, ...), `other subscript`, `method` (no subscript:
    front/back/size/push...), `text unavailable`."""
    a = rec.get("anchor") or {}
    if a.get("token") not in ("[", None) and not (rec.get("stages") and rec["stages"][-1].get("syntax") == "subscript"):
        return "method"
    path = os.path.join(CHECKOUTS, lang, slug, a.get("path") or "")
    if path not in _LINES:
        try:
            with open(path, "rb") as f:
                _LINES[path] = f.read().split(b"\n")
        except OSError:
            _LINES[path] = None
    lines = _LINES[path]
    if not lines or not a.get("line") or a["line"] > len(lines):
        return "text unavailable"
    line = lines[a["line"] - 1]
    i = (a.get("col") or 1) - 1
    if i >= len(line) or line[i:i + 1] != b"[":
        j = line.find(b"[", i)
        if j < 0:
            return "method"
        i = j
    depth, k = 0, i
    while k < len(line):
        ch = line[k:k + 1]
        if ch == b"[":
            depth += 1
        elif ch == b"]":
            depth -= 1
            if depth == 0:
                break
        k += 1
    inner = line[i + 1:k].decode("utf-8", "replace")
    if LIT.match(inner):
        return "literal"
    if ENDREL.match(inner):
        return "end-relative constant"
    return "other subscript"


def access_literal_table(ld, lang):
    rows = []
    for lab in ("L1", "L2"):
        L = ld["labellers"].get(lab)
        if not L:
            continue
        cnt, tot = Counter(), 0
        seen = set()
        for recs in L["labels"].values():
            for r in recs:
                k = (r.get("repo"),) + D.anchor_key(r)
                if k in seen:
                    continue
                seen.add(k)
                tot += 1
                if r.get("kind_family") == "access":
                    u = ld["status"].get(r.get("repo"))
                    cnt[index_kind(lang, u["slug"], r) if u else "text unavailable"] += 1
        acc = sum(cnt.values())
        rows.append({"lang": lang, "source": f"labels {lab} (all labelled sites)", "sites": tot, "access_sites": acc,
                     "access_share": acc / tot if tot else NAN, **{f"idx_{k}": v for k, v in cnt.items()},
                     "literal_share_of_access": cnt["literal"] / acc if acc else NAN})
    man = {}
    with open(os.path.join(D.LABEL_DIR, lang, "manifest_A.csv"), newline="") as f:
        for r in csv.DictReader(f):
            if r.get("pi_i"):
                man[r["repo"]] = 1 / float(r["pi_i"])
    cnt, tot, wcnt, wtot, wacc = Counter(), 0, 0.0, 0.0, 0.0
    for repo, u in ld["status"].items():
        if not u["eligible"] or not u["levels"].get("P1"):
            continue
        w = man.get(repo, 0.0)
        for r in D.iter_records(lang, u["slug"], "P1"):
            ctx = r.get("context") or {}
            if ctx.get("vendored") or ctx.get("generated"):
                continue
            tot += 1
            wtot += w
            if r.get("kind_family") == "access":
                k = index_kind(lang, u["slug"], r)
                cnt[k] += 1
                wacc += w
                if k == "literal":
                    wcnt += w
    acc = sum(cnt.values())
    rows.append({"lang": lang, "source": "P1 records (primary scope, all eligible units)", "sites": tot,
                 "access_sites": acc, "access_share": acc / tot if tot else NAN,
                 **{f"idx_{k}": v for k, v in cnt.items()}, "literal_share_of_access": cnt["literal"] / acc if acc else NAN,
                 "weighted_access_share": wacc / wtot if wtot else NAN,
                 "weighted_literal_share_of_access": wcnt / wacc if wacc else NAN})
    return rows


# ====================================================================== proxy versus full
def proxy_vs_full(ld, lang, B):
    rows = []
    units = [u for u in ld["status"].values() if u["eligible"] and u["build"] == "ok"]
    F = []
    lv_recs = defaultdict(list)
    for u in units:
        F += list(D.iter_records(lang, u["slug"], "F"))
        for lv in ("P0", "P1", "P2", "P3"):
            if u["levels"].get(lv):
                lv_recs[lv] += list(D.iter_records(lang, u["slug"], lv))
    for lv, T in lv_recs.items():
        res = C.pairwise(F, T, B=B)
        for sc in ("all", "primary"):
            p = res["scopes"][sc]["pooled"]
            rows.append({"lang": lang, "level": lv, "scope": sc, "units": res["repos_compared"], "F_sites": p["ref"],
                         "level_sites": p["test"], "exact": p["exact"], "near": p["near"],
                         "precision": p["precision"], "precision_lo": (p.get("precision_ci") or [NAN])[0],
                         "precision_hi": (p.get("precision_ci") or [NAN, NAN])[1],
                         "recall": p["recall"], "recall_lo": (p.get("recall_ci") or [NAN])[0],
                         "recall_hi": (p.get("recall_ci") or [NAN, NAN])[1]})
        for f in CORE_FIELDS:
            e = res["fields"].get(f)
            if not e or not e.get("n_both_present"):
                continue
            rows.append({"lang": lang, "level": lv, "scope": "fields", "field": f, "n": e["n_both_present"],
                         "raw": e["raw"]["est"], "kappa": e["kappa"]["est"], "ac1": e["ac1"]["est"],
                         "test_unknown_share": e["test_unknown_share"], "F_unknown_share": e["ref_unknown_share"]})
    return rows, len(units)


# ====================================================================== completeness
def completeness(ld):
    tasks = ld["tasks"]
    nA = sum(1 for t in tasks.values() if t["sample"] == "A")
    nB = len(tasks) - nA
    info = {"tasks_A": nA, "tasks_B": nB, "labellers": {}}
    for lab in ("L1", "L2"):
        L = ld["labellers"].get(lab)
        if not L:
            info["labellers"][lab] = {"present": False}
            continue
        A = L["assign"]
        st = Counter((tasks[t]["sample"], v["status"]) for t, v in A.items())
        match = Counter(v["match"] for t, v in A.items() if tasks[t]["sample"] == "A" and v["status"] == "site")
        ad_labels = sum(1 for recs in L["labels"].values() for r in recs if "anchor-differs" in (r.get("notes") or ""))
        ad_answers = sum(1 for a in L["answers"].values() if "anchor-differs" in (a.get("notes") or ""))
        parts = {}
        for part, recs in L["labels"].items():
            parts[part] = {"labels": len(recs), "answers": sum(1 for a in L["answers"].values() if a["_part"] == part)}
        # within-labeller consistency: the same anchor written in both parts
        seen, dup, dup_agree = {}, 0, 0
        for part, recs in L["labels"].items():
            for r in recs:
                k = (r.get("repo"),) + D.anchor_key(r)
                if k in seen and seen[k]["_part"] != part:
                    dup += 1
                    pf = pair_fields(seen[k], r)
                    dup_agree += all(v1 == v2 for g in AGREE_FIELDS if g != "anchor" for v1, v2 in pf.get(g, []))
                seen.setdefault(k, r)
        info["labellers"][lab] = {"present": True, "parts": parts,
                                  "answered": {s: sum(v for (smp, x), v in st.items() if smp == s and x != "missing")
                                               for s in ("A", "B")},
                                  "missing": {s: st.get((s, "missing"), 0) for s in ("A", "B")},
                                  "status": {f"{a}:{b}": v for (a, b), v in sorted(st.items())},
                                  "A_site_match": dict(match), "anchor_differs_labels": ad_labels,
                                  "anchor_differs_answers": ad_answers, "issues": L["issues"],
                                  "same_site_in_both_parts": dup, "same_site_in_both_parts_identical": dup_agree}
    return info


# ====================================================================== report
STATIC_TEXT = """
## What each number estimates

- **Labeller agreement, sample A** (tasks = proxy-detected P1 sites, D-015): first whether each
  labeller says there is a site at the task, then, over tasks where both wrote a label, field by
  field. Raw agreement, Cohen's kappa and Gwet's AC1 (`analyzers/common/metrics.py`); intervals are
  percentile bootstraps over repositories. Unweighted: these describe the labelled sample, not the
  population of sites. `required.all_axes` = all nine required axes equal on every paired source and
  the same number of sources; `needed_class` = schema §4.5 class.
- **Labeller agreement, sample B** (random code regions): which sites exist, matched by exact anchor;
  near matches (same line and family, other column) separately. Dice = 2·exact/(sites L1 + sites L2).
- **Analyzer accuracy** is computed against each labeller separately (`ref` L1, L2, and ADJ once
  adjudication decisions exist), so the sensitivity to the choice of reference is visible.
  - `precision_A`: weighted share (weights 1/pi_j from `manifest_A.csv`) of sampled P1 sites at which
    the reference has a site at the exact anchor (`same line` also counts labels on the task's line).
    **Population:** primary-scope (non-vendored, non-generated) sites detected by P1 in the eligible
    pilot repositories. For another level L the estimate is restricted to sampled sites that L also
    detects, i.e. it is the precision of L **on L ∩ P1**; detections of L that P1 does not make are not
    represented in sample A (their share is in the subset table) and their precision is estimated only
    from sample B (`precision_B`).
  - `recall_B`: weighted share (weights 1/pi_f from `manifest_B.csv`) of reference sites in sampled
    regions whose exact anchor the level reports. F only over repositories where F built.
  - `precision_B`: share of the level's records in sampled regions that are reference sites (all
    detections of the level, not only those shared with P1; small n).
  - Field accuracy: over sample-A tasks where the level reports the task anchor and the reference has a
    site at exactly that anchor; weighted share of agreeing values, `unknown` is a category of its own
    (it counts as an error) and its share is reported. Fields are the core tier of
    `analyzers/README.md`; `required.core_axes` = the six core required axes all equal on every source.
  - Differential error by build status: permutation test over repositories (metrics.differential_error)
    for (a) the miss rate in sample A and (b) the needed-class confusion.
  - Proxy versus full: every record of P0-P3 against F on the units where F built (ok or partial), with
    the matching rule of schema §2.3 (no labels involved).

## Limitations

- **Labellers are automated agents of the same model family as the codebook author** (D-002, D-011):
  agreement is an upper bound for human agreement. The independence audit (D-016) found a shared
  scratch folder. The batch audit after all sixteen runs (`pilot/labels/pilot-sites/independence-audit.md`,
  script `pilot/labels/audit_independence.py`) found output integrity for every run and no run
  referencing the output of the labeller on the same tasks; one Julia run saw the name of a forbidden
  input (`build.csv`) in a directory listing without opening it, and the two labellers of the first
  half of the Rust tasks wrote helpers (formatting only, no labels) to the same path (`lab.py`).
  A log search is evidence against copying, not proof.
- **Reduced labelling budget** (D-015): 4 sample-A sites and 2 regions per repository instead of 10 and
  3, so subgroup cells (build status x domain) hold few sites and few repositories; the `n` and
  `clusters` columns must be read with every estimate. Intervals with fewer than about 10 clusters are
  unreliable; percentile bootstraps with very few clusters understate uncertainty.
- Sample-A weights are dominated by the repository inclusion probability; the pilot sample is
  provisional and exploratory (`sampling/design.md` §10).
- F is available only where the build succeeded; F figures describe buildable repositories (D-001).
- Labels at a different anchor from the task's (`anchor-differs`) count as a miss for exact precision
  and as a hit for `same line` only when they are on the task's line; relocated labels (another line)
  are linked to the task for labeller agreement but count as a miss in precision.
- Sample-B commits were filled from `units-status.csv`; sites written once for an A task and a B
  region serve both; when a labeller wrote the same site in both parts, each task uses the label of
  the part that answered it (within-labeller consistency of these duplicates is reported).
"""


def summarize_language(lang, comp, agt, corpus, acc, subset, diffs, pvf, n_full_units, items, lit=()):
    L = [f"## {lang}", ""]
    for lab, c in comp["labellers"].items():
        if not c.get("present"):
            L.append(f"- {lab}: no labels yet.")
            continue
        miss = c["missing"]
        L.append(f"- {lab}: parts {', '.join(f'{p} ({v['labels']} labels, {v['answers']} answers)' for p, v in c['parts'].items())}; "
                 f"tasks missing: A {miss['A']} of {comp['tasks_A']}, B {miss['B']} of {comp['tasks_B']}; sample-A site matches "
                 f"{c['A_site_match']}; anchor-differs notes: {c['anchor_differs_labels']} labels, {c['anchor_differs_answers']} answers; "
                 f"same site in both parts: {c['same_site_in_both_parts']} ({c['same_site_in_both_parts_identical']} identical on all compared fields); "
                 f"data fixes: {c['issues'] or 'none'}.")
    L.append("")
    if agt and agt.get("detection"):
        d = agt["detection"]
        o = d["overall"]
        L += ["### Labeller agreement, sample A", "",
              f"Site versus no site over {d['n_pairs']} tasks answered by both: raw {fci(o['raw']['est'], *o['raw'].get('ci', [NAN, NAN]))}, "
              f"kappa {fci(o['kappa']['est'], *o['kappa'].get('ci', [NAN, NAN]))}, AC1 {fci(o['ac1']['est'], *o['ac1'].get('ci', [NAN, NAN]))}; "
              f"confusion (rows L1, columns L2) {json.dumps(d['confusion'])}.", ""]
        rows = []
        cp = corpus.get(lang) or {}
        for r in agt["fields"]:
            if not r.get("n"):
                continue
            cn = CORPUS_NAME.get(r["field"])
            rows.append({"field": f"`{r['field']}`", "n": r["n"], "clusters": r["clusters"],
                         "raw": fci(r["raw"], r["raw_lo"], r["raw_hi"]), "kappa": fci(r["kappa"], r["kappa_lo"], r["kappa_hi"], 2),
                         "ac1": fci(r["ac1"], r["ac1_lo"], r["ac1_hi"], 2),
                         "corpus": fmt(cp[cn][1]) if cn and cn in cp else "–"})
        L += [md_table(rows, ["field", "n", "clusters", "raw", "kappa", "ac1", "corpus"],
                       ["field", "n", "repos", "raw agreement [95% CI]", "kappa", "AC1", "corpus L1 vs L2 (agreement-v1.md)"]), ""]
        br = [dict(r, **{f: fmt(r[f]) for f in BREAKDOWN_FIELDS}) for r in agt["breakdown"]]
        L += ["Raw agreement by confidence and by flagged judgement case (pairs where both labelled):", "",
              md_table(br, ["dimension", "value", "n_pairs", "clusters"] + BREAKDOWN_FIELDS), ""]
        b = agt["B"]
        L += ["### Labeller agreement, sample B", "",
              f"{b['regions']} regions answered by both ({b['regions_with_sites_either']} with a site from either; "
              f"{b['regions_identical_sets']} with identical site sets). Sites: L1 {b['sites_L1']}, L2 {b['sites_L2']}; exact "
              f"matches {b['exact']}, near matches {b['near']}, only L1 {b['only_L1']}, only L2 {b['only_L2']}; "
              f"Dice {fci(b['dice'], b['dice_lo'], b['dice_hi'])}.", ""]
        sp = agt.get("splits", {})
        if sp.get("A_pairs") or sp.get("B_exact_pairs"):
            L += ["Known systematic splits (codebook defects, not labeller error): " + "; ".join(
                f"{k}: {v} sample-A pairs" for k, v in sp.get("A_pairs", {}).items()) +
                "; of the disagreeing sample-A pairs, explained by these splits: " + "; ".join(
                f"{k} {v['explained_by_known_splits']}/{v['disagreeing_pairs']}" for k, v in agt["splits_explained"].items()) +
                ("; sample-B exact pairs: " + "; ".join(f"{k}: {v}" for k, v in sp["B_exact_pairs"].items())
                 if sp.get("B_exact_pairs") else "") + ". Agreement without them: rows `known systematic split = none` above.", ""]
        L += [f"Adjudication items: {items} (`adjudication/{lang}/items.md`).", ""]
    if acc:
        L += ["### Analyzer accuracy against the labels (headline)", ""]
        rows = []
        for ref, (det, fld) in acc.items():
            for lv in D.LEVELS:
                def g(measure, sub="all"):
                    x = [r for r in det if r["level"] == lv and r["measure"] == measure and r["subgroup"] == sub]
                    return cell(x[0]) if x else "n/a"

                def h(field):
                    x = [r for r in fld if r["level"] == lv and r["field"] == field and r["subgroup"] == "all"]
                    return cell(x[0], "accuracy") if x else "n/a"
                if not any(r["level"] == lv for r in det):
                    continue
                ex = "excluding access sites"
                rows.append({"ref": ref, "level": lv, "pA": g("precision_A (exact anchor)"), "rB": g("recall_B (exact anchor)"),
                             "pB": g("precision_B (exact anchor)"), "pAx": g("precision_A (exact anchor)", ex),
                             "rBx": g("recall_B (exact anchor)", ex), "nc": h("needed_class"), "rq": h("required.core_axes"),
                             "ops": h("stages.ops")})
        L += ["Each cell: `site` = site-weighted estimate (weights 1/pi_j; the population of sites, dominated by "
              "large repositories) [95% repository-bootstrap interval] · `repo` = per-repository estimand (mean over "
              "repositories weighted 1/pi_i) [interval] · `unw` = unweighted share of the sample · n = sites/repositories "
              "(top = largest repository's share of the site weights).", "",
              md_table(rows, ["ref", "level", "pA", "rB", "pB", "pAx", "rBx"],
                       ["reference", "level", "precision A (on L∩P1)", "recall B", "precision B",
                        "precision A, no access sites", "recall B, no access sites"]), "",
              md_table(rows, ["ref", "level", "nc", "rq", "ops"],
                       ["reference", "level", "needed class", "required core axes", "op sequence"]), ""]
        if subset:
            L += ["Share of each level's primary-scope detections that P1 also detects (weighted by 1/pi_i; the "
                  "population that precision A speaks for): " + "; ".join(
                      f"{lv} {fmt(v['share_in_P1'])} ({v['in_P1']}/{v['detections']})" for lv, v in sorted(subset.items())) + ".", ""]
        if diffs:
            L += ["Differential error by build status (permutation over repositories):", "",
                  md_table([dict(r, statistic=fmt(r["statistic"], 2), p_value=fmt(r["p_value"])) for r in diffs],
                           ["ref", "level", "outcome", "groups", "n", "statistic", "p_value", "by_group"]), ""]
        L += [f"Subgroups (build status, frame domain), all core fields and confusion matrices: "
              f"`out/{lang}/accuracy_detection.csv`, `accuracy_fields.csv`, `confusion.csv`.", ""]
    if lit:
        L += ["### Access sites and literal indices (unit-definition question)", "",
              md_table([dict(r, access_share=fmt(r["access_share"]), literal_share_of_access=fmt(r["literal_share_of_access"]),
                             weighted=fmt(r.get("weighted_literal_share_of_access"))) for r in lit],
                       ["source", "sites", "access_sites", "access_share", "idx_literal", "idx_end-relative constant",
                        "idx_other subscript", "idx_method", "literal_share_of_access", "weighted"],
                       ["source", "sites", "access sites", "access share", "literal index", "end-relative", "other subscript",
                        "method (no subscript)", "literal share of access", "weighted (1/pi_i)"]), ""]
    if pvf:
        L += [f"### Proxy versus full ({n_full_units} units where F built)", ""]
        rows = [r for r in pvf if r["scope"] in ("all", "primary")]
        L += [md_table([dict(r, precision=fci(r["precision"], r["precision_lo"], r["precision_hi"]),
                             recall=fci(r["recall"], r["recall_lo"], r["recall_hi"])) for r in rows],
                       ["level", "scope", "units", "F_sites", "level_sites", "exact", "near", "precision", "recall"]), ""]
        fr = [r for r in pvf if r["scope"] == "fields" and r["field"] in HEADLINE_FIELDS]
        L += [md_table([dict(r, raw=fmt(r["raw"]), kappa=fmt(r["kappa"], 2), test_unknown_share=fmt(r["test_unknown_share"]))
                        for r in fr], ["level", "field", "n", "raw", "kappa", "test_unknown_share"]), ""]
    return "\n".join(L)


# ====================================================================== main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--langs", nargs="+", default=D.LANGS)
    ap.add_argument("--bootstrap", type=int, default=1000)
    ap.add_argument("--permutations", type=int, default=999)
    ap.add_argument("--no-records", action="store_true")
    ap.add_argument("--no-full", action="store_true")
    a = ap.parse_args(argv)
    t0 = time.time()
    corpus = corpus_comparison()
    pooled = {"det": [], "fpairs": [], "regions": [], "acc": defaultdict(lambda: [[], [], [], []]), "pvf": []}
    sections, status_lines = [], []
    for lang in a.langs:
        ld = D.load_language(lang)
        od = os.path.join(OUT, lang)
        os.makedirs(od, exist_ok=True)
        comp = completeness(ld)
        with open(os.path.join(od, "completeness.json"), "w") as f:
            json.dump(comp, f, indent=1)
        both = all(comp["labellers"][x].get("present") for x in ("L1", "L2"))
        miss = {x: comp["labellers"][x].get("missing") for x in ("L1", "L2")}
        status_lines.append(f"| {lang} | {comp['tasks_A']} / {comp['tasks_B']} | " + " | ".join(
            (f"A {comp['tasks_A'] - miss[x]['A']}, B {comp['tasks_B'] - miss[x]['B']}" if miss[x] else "none")
            for x in ("L1", "L2")) + " |")
        agt, items = None, 0
        det, fpairs, regions = agreement_data(ld, lang)
        if both and det:
            agt = agreement_tables(det, fpairs, regions, a.bootstrap)
            write_csv(os.path.join(od, "agreement_A_fields.csv"), agt["fields"])
            write_csv(os.path.join(od, "agreement_breakdown.csv"), agt["breakdown"])
            with open(os.path.join(od, "agreement.json"), "w") as f:
                json.dump({"detection": agt["detection"], "B": agt["B"]}, f, indent=1, default=str)
            write_csv(os.path.join(od, "agreement_B_regions.csv"),
                      [{k: v for k, v in r.items() if k not in ("exact_pairs", "near_pairs", "u1", "u2")} for r in regions])
            items = len(adjudication_items(ld, lang, det, fpairs, regions))
            pooled["det"] += det
            pooled["fpairs"] += fpairs
            pooled["regions"] += regions
        acc, subset, diffs, pvf, nfu = {}, {}, [], [], 0
        if not a.no_records:
            recs = load_records_for(ld, lang)
            subset = subset_shares(ld, recs)
            all_det, all_fld, all_conf = [], [], []
            for ref_name, ref in ref_sets(ld).items():
                precA, recB, precB, fields = accuracy_items(ld, lang, recs, ref)
                for k, v in zip(range(4), (precA, recB, precB, fields)):
                    pooled["acc"][ref_name][k] += v
                levels = [lv for lv in D.LEVELS if any(r["level"] == lv for r in precA + recB)]
                det_rows, fld_rows, conf_rows = accuracy_tables(precA, recB, precB, fields, a.bootstrap, levels)
                for r in det_rows + fld_rows + conf_rows:
                    r["ref"] = ref_name
                all_det += det_rows
                all_fld += fld_rows
                all_conf += conf_rows
                acc[ref_name] = (det_rows, fld_rows)
                for r in differential(precA, fields, levels, a.permutations):
                    r["ref"] = ref_name
                    diffs.append(r)
            write_csv(os.path.join(od, "accuracy_detection.csv"), all_det,
                      ["ref", "level", "measure", "subgroup", "value", "est", "lo", "hi", "repo_est", "repo_lo", "repo_hi",
                       "unweighted", "top_share", "n", "clusters"])
            write_csv(os.path.join(od, "accuracy_fields.csv"), all_fld,
                      ["ref", "level", "field", "subgroup", "value", "accuracy", "lo", "hi", "repo_est", "repo_lo", "repo_hi",
                       "unweighted", "top_share", "n", "clusters", "test_unknown_share"])
            write_csv(os.path.join(od, "confusion.csv"), all_conf, ["ref", "level", "field", "reference", "test", "count"])
            write_csv(os.path.join(od, "differential.csv"), diffs,
                      ["ref", "level", "outcome", "groups", "n", "statistic", "p_value", "by_group"])
            with open(os.path.join(od, "subset_shares.json"), "w") as f:
                json.dump(subset, f, indent=1)
            if not a.no_full:
                pvf, nfu = proxy_vs_full(ld, lang, min(a.bootstrap, 500))
                write_csv(os.path.join(od, "proxy_vs_full.csv"), pvf,
                          ["lang", "level", "scope", "units", "F_sites", "level_sites", "exact", "near", "precision",
                           "precision_lo", "precision_hi", "recall", "recall_lo", "recall_hi", "field", "n", "raw", "kappa",
                           "ac1", "test_unknown_share", "F_unknown_share"])
                pooled["pvf"] += pvf
        lit = access_literal_table(ld, lang) if not a.no_records else []
        write_csv(os.path.join(od, "access_literal.csv"), lit,
                  ["lang", "source", "sites", "access_sites", "access_share", "idx_literal", "idx_end-relative constant",
                   "idx_other subscript", "idx_method", "idx_text unavailable", "literal_share_of_access",
                   "weighted_access_share", "weighted_literal_share_of_access"])
        pooled.setdefault("lit", []).extend(lit)
        sec = summarize_language(lang, comp, agt, corpus, acc, subset, diffs, pvf, nfu, items, lit)
        with open(os.path.join(od, "summary.md"), "w") as f:
            f.write(sec + "\n")
        sections.append(sec)
        print(f"[{lang}] done at {time.time() - t0:.0f}s", file=sys.stderr)
    # pooled
    od = os.path.join(OUT, "pooled")
    os.makedirs(od, exist_ok=True)
    psec = ["## Pooled over " + ", ".join(sorted({d['lang'] for d in pooled['det']})), ""]
    if pooled["det"]:
        agt = agreement_tables(pooled["det"], pooled["fpairs"], pooled["regions"], a.bootstrap)
        write_csv(os.path.join(od, "agreement_A_fields.csv"), agt["fields"])
        write_csv(os.path.join(od, "agreement_breakdown.csv"), agt["breakdown"])
        with open(os.path.join(od, "agreement.json"), "w") as f:
            json.dump({"detection": agt["detection"], "B": agt["B"]}, f, indent=1, default=str)
        o = agt["detection"]["overall"]
        psec += [f"Sample A site versus no site: {agt['detection']['n_pairs']} tasks, raw {fci(o['raw']['est'], *o['raw'].get('ci', [NAN, NAN]))}, "
                 f"kappa {fci(o['kappa']['est'], *o['kappa'].get('ci', [NAN, NAN]))}, AC1 {fci(o['ac1']['est'], *o['ac1'].get('ci', [NAN, NAN]))}.", "",
                 md_table([{"field": f"`{r['field']}`", "n": r["n"], "clusters": r.get("clusters"),
                            "raw": fci(r.get("raw"), r.get("raw_lo"), r.get("raw_hi")),
                            "kappa": fci(r.get("kappa"), r.get("kappa_lo"), r.get("kappa_hi"), 2),
                            "ac1": fci(r.get("ac1"), r.get("ac1_lo"), r.get("ac1_hi"), 2)} for r in agt["fields"] if r.get("n")],
                          ["field", "n", "clusters", "raw", "kappa", "ac1"]), "",
                 f"Sample B: Dice {fci(agt['B']['dice'], agt['B']['dice_lo'], agt['B']['dice_hi'])} over {agt['B']['regions']} regions "
                 f"(exact {agt['B']['exact']}, near {agt['B']['near']}, only L1 {agt['B']['only_L1']}, only L2 {agt['B']['only_L2']}).", ""]
    if pooled["acc"]:
        rows, allp = [], []
        for ref, (precA, recB, precB, fields) in pooled["acc"].items():
            # language-balanced: weights rescaled so that every language has total weight 1 in each table
            for rowsx in (precA, recB, precB, fields):
                tw, twi = defaultdict(float), defaultdict(lambda: defaultdict(float))
                for r in rowsx:
                    tw[(r["lang"], r["level"])] += r["w"]
                    twi[(r["lang"], r["level"])][r["cluster"]] = r["wi"]
                for r in rowsx:
                    k = (r["lang"], r["level"])
                    r["w"] = r["w"] / tw[k] if tw[k] else 0.0
                    s_wi = sum(twi[k].values())
                    r["wi"] = r["wi"] / s_wi if s_wi else 0.0
            levels = [lv for lv in D.LEVELS if any(r["level"] == lv for r in precA + recB)]
            det_rows, fld_rows, conf_rows = accuracy_tables(precA, recB, precB, fields, a.bootstrap, levels)
            for r in det_rows + fld_rows:
                r["ref"] = ref
            allp += det_rows
            write_csv(os.path.join(od, f"accuracy_fields_{ref}.csv"), fld_rows)
            for lv in levels:
                def g(m):
                    x = [r for r in det_rows if r["level"] == lv and r["measure"] == m and r["subgroup"] == "all"]
                    return cell(x[0]) if x else "n/a"

                def h(f):
                    x = [r for r in fld_rows if r["level"] == lv and r["field"] == f and r["subgroup"] == "all"]
                    return cell(x[0], "accuracy") if x else "n/a"
                rows.append({"ref": ref, "level": lv, "pA": g("precision_A (exact anchor)"), "rB": g("recall_B (exact anchor)"),
                             "nc": h("needed_class"), "rq": h("required.core_axes")})
        write_csv(os.path.join(od, "accuracy_detection.csv"), allp)
        psec += ["Analyzer accuracy, pooled. Weights are rescaled so that each language counts equally (the four "
                 "populations are different, so a design-weighted pooled figure over languages has no target); "
                 "clusters = repositories. Cells as in the language sections.", "",
                 md_table(rows, ["ref", "level", "pA", "rB", "nc", "rq"],
                          ["reference", "level", "precision A (on L∩P1)", "recall B", "needed class", "required core axes"]), ""]
    if pooled["pvf"]:
        write_csv(os.path.join(od, "proxy_vs_full.csv"), pooled["pvf"])
    with open(os.path.join(od, "summary.md"), "w") as f:
        f.write("\n".join(psec) + "\n")
    # README
    readme = ["# Pilot analysis: label agreement and analyzer accuracy", "",
              "Generated by `python3 -I pilot/analysis/run_analysis.py` on " + time.strftime("%Y-%m-%d %H:%M") +
              f" (languages: {', '.join(a.langs)}; bootstrap B = {a.bootstrap}, permutations = {a.permutations}). "
              "Re-run as labels arrive; every table states its n. Adjudication: `adjudication/<language>/items.md`, "
              "`apply_adjudication.py`. Engine records: version 1.1.0+2026-12-06.4726eeb08697 (D-014).", "",
              "## Data status", "", "| language | tasks A / B | L1 answered | L2 answered |", "|---|---|---|---|"] + status_lines + \
             ["", STATIC_TEXT.strip(), ""] + sections + ["\n".join(psec)]
    with open(os.path.join(HERE, "README.md"), "w") as f:
        f.write("\n".join(readme) + "\n")
    print(f"done in {time.time() - t0:.0f}s", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
