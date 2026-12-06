#!/usr/bin/env python3
"""Labeller-model trial (main-study/model-trial/protocol.md): compare the trial labeller with
the two main labellers on the trial regions, and, once the doubled quarter is adjudicated,
score all three against the reference and apply the decision rule.

  python3 -I main-study/model-trial/trial_compare.py --lang swift [--reference DIR] [--B 2000]
          [--out-dir main-study/model-trial/results]

Interim (no --reference): over trial regions answered by the trial labeller (T) and both main
copies (M1, M2), agreement for the pairs M1-M2, T-M1, T-M2 on: candidate status per anchor
(site / undetermined / absent), site existence, and, over traversal sites that are `site` on
both sides and matched exactly, needed class and "all nine required axes identical".
Descriptive only; protocol: no decision is taken on these figures.

Reference (--reference DIR, the output directory of apply_adjudication.py, whose answers.jsonl
holds the reference labels per region): for each labeller L in (T, M1, M2) against the
reference R, over traversal sites in primary scope (`context.code_role = src`):
  detection F1 in the site_only view (undetermined removed on both sides), precision, recall;
  needed-class accuracy over exact matches that are `site` on both sides;
  above-single sensitivity and specificity over the same matches;
  all nine required axes identical over the same matches;
  P1-share bias: share above single among L's traversal sites minus R's (unweighted, pooled).
Paired differences T - M1 with a repository-clustered bootstrap (percentile 95% intervals),
and the decision rule of the protocol.
"""
import argparse
import csv
import json
import os
import random
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "main-study", "tools"))
sys.path.insert(0, os.path.join(ROOT, "main-study"))
import toolkit as K  # noqa: E402
import compare as C  # noqa: E402
import metrics as M  # noqa: E402
V = K.V

AXES = ["passes", "direction", "access", "size", "position", "stability", "mutation", "element", "order"]
ABOVE = ("multipass", "bidirectional", "random")
MARGIN = 0.05


def is_trav(r):
    return r.get("kind_family") in V.TRAVERSAL_FAMILIES


def is_src(r):
    return (r.get("context") or {}).get("code_role", "src") == "src"


def status_cat(r):
    return "absent" if r is None or not V.counted(r) else V.site_status(r)


def nine_same(x, y):
    sx, sy = x.get("sources") or [], y.get("sources") or []
    if len(sx) != len(sy):
        return False
    pairs, ux, uy = C.pair_sources(sx, sy, fields=("required",))
    if ux or uy:
        return False
    for i, j in pairs:
        a, b = sx[i].get("required") or {}, sy[j].get("required") or {}
        for ax in AXES:
            va, vb = a.get(ax), b.get(ax)
            if isinstance(va, list):
                va = sorted(map(str, va))
            if isinstance(vb, list):
                vb = sorted(map(str, vb))
            if va != vb:
                return False
    return True


def load(lang, trial_root, main_root, reference):
    regions, tasks = K.load_manifest(os.path.join(main_root, "_manifests", lang))
    trial = list(csv.DictReader(open(os.path.join(trial_root, "_manifests", lang, "trial-tasks.csv"), newline="")))
    ttasks = [{"task_id": t["trial_task_id"], "batch": t["batch"], "region_key": t["region_key"], "copy": 3}
              for t in trial]
    mtasks = [t for t in tasks if t["region_key"] in {x["region_key"] for x in ttasks}]
    lt = K.labels_by_task(trial_root, lang, regions, ttasks)
    lm = K.labels_by_task(main_root, lang, regions, mtasks)
    ref = {}
    if reference:
        for a in K.read_jsonl(os.path.join(reference, "answers.jsonl")):
            ref[a["region_key"]] = [r for r in (a.get("labels") or []) if r.get("record_type") == "site"]
    out = []
    for t in ttasks:
        rk = t["region_key"]
        copies = {m["copy"]: m for m in mtasks if m["region_key"] == rk}
        T = lt[t["task_id"]]
        M1 = lm[copies[1]["task_id"]] if 1 in copies else (None, None, None)
        M2 = lm[copies[2]["task_id"]] if 2 in copies else (None, None, None)
        out.append({"region_key": rk, "repo": regions[rk]["repo"],
                    "T": T[0] if T[1] else None, "M1": M1[0] if M1[1] else None, "M2": M2[0] if M2[1] else None,
                    "R": ref.get(rk)})
    return out


def pair_obs(A, B):
    a = {V.anchor_key(r.get("anchor") or {}): r for r in A if V.counted(r)}
    b = {V.anchor_key(r.get("anchor") or {}): r for r in B if V.counted(r)}
    status = [(status_cat(a.get(k)), status_cat(b.get(k))) for k in set(a) | set(b)]
    nc, nine = [], []
    for k in set(a) & set(b):
        x, y = a[k], b[k]
        if V.site_status(x) == V.site_status(y) == "site" and is_trav(x) and is_trav(y):
            nc.append((V.needed_class(x), V.needed_class(y)))
            nine.append(("same", "same" if nine_same(x, y) else "differ"))
    return status, nc, nine


def interim(rows, B, seed):
    res = {}
    full = [r for r in rows if r["T"] is not None and r["M1"] is not None and r["M2"] is not None]
    res["regions_with_all_three"] = len(full)
    res["regions_total"] = len(rows)
    for name, (p, q) in {"M1-M2": ("M1", "M2"), "T-M1": ("T", "M1"), "T-M2": ("T", "M2")}.items():
        st, ex, nc, nine = [], [], [], []
        for r in full:
            s, n, nn = pair_obs(r[p], r[q])
            st += [(x, y, r["repo"]) for x, y in s]
            ex += [(x != "absent", y != "absent", r["repo"]) for x, y in s]
            nc += [(x, y, r["repo"]) for x, y in n]
            nine += [(x, y, r["repo"]) for x, y in nn]
        out = {}
        for k, pairs in (("status", st), ("site_existence", ex), ("needed_class", nc), ("nine_axes", nine)):
            if not pairs:
                out[k] = None
                continue
            if k == "nine_axes":
                out[k] = {"n": len(pairs), "share_identical": sum(1 for _, y, _ in pairs if y == "same") / len(pairs)}
                continue
            a = M.agreement([(x, y) for x, y, _ in pairs], clusters=[c for _, _, c in pairs], B=B, seed=seed)
            out[k] = {"n": a["n_pairs"], "raw": a["overall"]["raw"], "kappa": a["overall"]["kappa"],
                      "ac1": a["overall"]["ac1"]}
        res[name] = out
    return res


def counts(L, R):
    """Per-region counts of labeller L against reference R (traversal, primary scope)."""
    Ls = [r for r in L if V.counted(r) and V.site_status(r) == "site" and is_trav(r) and is_src(r)]
    Rs = [r for r in R if V.counted(r) and V.site_status(r) == "site" and is_trav(r) and is_src(r)]
    exact, _, _, _, _, _ = C.match_records(Rs, Ls)
    c = defaultdict(float)
    c["tp"], c["n_lab"], c["n_ref"] = len(exact), len(Ls), len(Rs)
    for rr, ll in exact:
        cr, cl = V.needed_class(rr), V.needed_class(ll)
        c["cls_n"] += 1
        c["cls_ok"] += cr == cl
        c["nine_ok"] += nine_same(rr, ll)
        if cr in ABOVE:
            c["pos"] += 1
            c["tp_above"] += cl in ABOVE
        elif cr != "unknown":
            c["neg"] += 1
            c["tn_above"] += cl not in ABOVE and cl != "unknown"
    c["lab_above"] = sum(1 for r in Ls if V.needed_class(r) in ABOVE)
    c["ref_above"] = sum(1 for r in Rs if V.needed_class(r) in ABOVE)
    return c


def stats(c):
    def ratio(a, b):
        return a / b if b else None
    p, r = ratio(c["tp"], c["n_lab"]), ratio(c["tp"], c["n_ref"])
    f1 = 2 * p * r / (p + r) if p and r else (0.0 if p is not None and r is not None else None)
    la, ra = ratio(c["lab_above"], c["n_lab"]), ratio(c["ref_above"], c["n_ref"])
    return {"precision": p, "recall": r, "f1": f1, "class_acc": ratio(c["cls_ok"], c["cls_n"]),
            "nine_axes": ratio(c["nine_ok"], c["cls_n"]), "sens_above": ratio(c["tp_above"], c["pos"]),
            "spec_above": ratio(c["tn_above"], c["neg"]),
            "p1_bias": (la - ra) if la is not None and ra is not None else None,
            "n_ref_sites": c["n_ref"], "n_matched": c["cls_n"]}


def reference_stage(rows, B, seed):
    full = [r for r in rows if r["R"] is not None and r["T"] is not None and r["M1"] is not None
            and r["M2"] is not None]
    by_repo = defaultdict(lambda: {k: defaultdict(float) for k in ("T", "M1", "M2")})
    for r in full:
        for k in ("T", "M1", "M2"):
            for f, v in counts(r[k], r["R"]).items():
                by_repo[r["repo"]][k][f] += v
    repos = sorted(by_repo)

    def agg(sample):
        tot = {k: defaultdict(float) for k in ("T", "M1", "M2")}
        for repo in sample:
            for k in tot:
                for f, v in by_repo[repo][k].items():
                    tot[k][f] += v
        return {k: stats(v) for k, v in tot.items()}
    point = agg(repos)
    rng = random.Random(f"{seed}|trial")
    boots = []
    for _ in range(B):
        boots.append(agg([rng.choice(repos) for _ in repos]))

    def interval(fn):
        vals = sorted(v for v in (fn(b) for b in boots) if v is not None)
        if not vals:
            return None
        return [vals[int(0.025 * (len(vals) - 1))], vals[int(0.975 * (len(vals) - 1))]]
    diff = {}
    for m in ("f1", "class_acc", "nine_axes", "sens_above", "spec_above"):
        est = (point["T"][m] - point["M1"][m]) if point["T"][m] is not None and point["M1"][m] is not None else None
        diff[m] = {"est": est, "ci": interval(lambda b, m=m: (b["T"][m] - b["M1"][m])
                                              if b["T"][m] is not None and b["M1"][m] is not None else None)}
    bias = {"est": point["T"]["p1_bias"], "ci": interval(lambda b: b["T"]["p1_bias"])}
    ok_f1 = diff["f1"]["ci"] is not None and diff["f1"]["ci"][0] > -MARGIN
    ok_cls = diff["class_acc"]["ci"] is not None and diff["class_acc"]["ci"][0] > -MARGIN
    ok_bias = bias["ci"] is not None and -MARGIN <= bias["ci"][0] and bias["ci"][1] <= MARGIN

    def inconclusive(ci):
        return ci is not None and ci[0] <= -MARGIN and ci[1] >= 0
    if ok_f1 and ok_cls and ok_bias:
        verdict = "accurate enough"
    elif inconclusive(diff["f1"]["ci"]) or inconclusive(diff["class_acc"]["ci"]) or \
            (bias["ci"] is not None and (bias["ci"][0] < -MARGIN <= 0 <= bias["ci"][1] or
                                         bias["ci"][0] <= 0 <= MARGIN < bias["ci"][1])):
        verdict = "inconclusive"
    else:
        verdict = "not accurate enough"
    return {"regions": len(full), "repositories": len(repos), "point": point, "paired_T_minus_M1": diff,
            "p1_bias_T": bias, "decision": {"f1": ok_f1, "class_acc": ok_cls, "bias": ok_bias, "verdict": verdict}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", required=True)
    ap.add_argument("--trial-root", default=os.path.join(ROOT, "main-study", "labels-model-trial"))
    ap.add_argument("--main-root", default=os.path.join(ROOT, "main-study", "labels"))
    ap.add_argument("--reference")
    ap.add_argument("--B", type=int, default=2000)
    ap.add_argument("--seed", default=K.MAIN_SEED)
    ap.add_argument("--out-dir", default=os.path.join(ROOT, "main-study", "model-trial", "results"))
    a = ap.parse_args()
    rows = load(a.lang, a.trial_root, a.main_root, a.reference)
    res = {"language": a.lang, "interim": interim(rows, min(a.B, 1000), a.seed)}
    if a.reference:
        res["reference"] = reference_stage(rows, a.B, a.seed)
    os.makedirs(a.out_dir, exist_ok=True)
    with open(os.path.join(a.out_dir, f"{a.lang}.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    print(json.dumps(res, indent=1, default=str)[:4000])


if __name__ == "__main__":
    main()
