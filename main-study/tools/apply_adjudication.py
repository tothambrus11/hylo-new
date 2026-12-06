#!/usr/bin/env python3
"""Reference labels of the doubly labelled regions from the two labellers and the adjudicator's
decisions, generalised from pilot/analysis/apply_adjudication.py to the region design (D-024).

  python3 -I main-study/tools/apply_adjudication.py --lang rust [--labels-root main-study/labels]
          [--manifest-dir DIR] [--adjudication-dir DIR] [--decisions FILE]

Inputs: <adjudication-dir>/items.jsonl (double_label.py) and decisions.jsonl, one line per
decided item, in the pilot format:
    {"item_id": "...", "choose": "L1" | "L2" | "custom", "labels": [records] (custom), "notes": "..."}
(L1 = the labeller of copy 1, L2 = copy 2; a custom decision with no labels means the region
holds no site.) Rule (as in the pilot): a doubled region without an item (both labellers agree
on every compared field) takes copy 1's labels; a region with an item takes the decision; an
item without a decision is unresolved and its region is left out of the reference (listed).
Outputs in <adjudication-dir>/reference/: labels.jsonl (analyzer name `adjudicated`, level L),
answers.jsonl (one line per region: region_key, task_id of copy 1, status labelled/nosite,
labels), summary.json. Single-labelled regions are not touched: their copy-1 labels are used
directly by the estimates.
"""
import argparse
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import toolkit as K  # noqa: E402
V = K.V


def strip(r):
    return {k: v for k, v in r.items() if not k.startswith("_")}


def apply(lang, labels_root, manifest_dir, adj_dir, decisions_path=None):
    regions, tasks = K.load_manifest(manifest_dir)
    lbt = K.labels_by_task(labels_root, lang, regions, tasks)
    items = {i["region_key"]: i for i in K.read_jsonl(os.path.join(adj_dir, "items.jsonl"))}
    dec = {d["item_id"]: d for d in K.read_jsonl(decisions_path or os.path.join(adj_dir, "decisions.jsonl"))}
    copies = defaultdict(dict)
    for t in tasks:
        copies[t["region_key"]][t["copy"]] = t
    labels, answers, unresolved, invalid = {}, [], [], []
    counts = {"agreed": 0, "decided": 0, "unresolved": 0, "not answered by both": 0}
    for rk, cp in sorted(copies.items()):
        if 2 not in cp:
            continue
        l1, a1, _ = lbt[cp[1]["task_id"]]
        l2, a2, _ = lbt[cp[2]["task_id"]]
        if a1 is None or a2 is None:
            counts["not answered by both"] += 1
            continue
        if rk not in items:
            recs = l1
            counts["agreed"] += 1
        else:
            it = items[rk]
            x = dec.get(it["item_id"])
            if x is None:
                unresolved.append(it["item_id"])
                counts["unresolved"] += 1
                continue
            ch = x.get("choose")
            if ch == "L1":
                recs = l1
            elif ch == "L2":
                recs = l2
            elif ch == "custom":
                recs = x.get("labels") or []
            else:
                invalid.append(it["item_id"])
                continue
            counts["decided"] += 1
        n = 0
        for r in recs:
            r = strip(r)
            r["analyzer"] = {"name": "adjudicated", "version": (r.get("analyzer") or {}).get("version", "codebook-v2"),
                             "level": "L"}
            labels[(r.get("repo"), r.get("commit")) + V.anchor_key(r.get("anchor") or {})] = r
            n += V.counted(r)
        answers.append({"region_key": rk, "task_id": cp[1]["task_id"], "status": "labelled" if n else "nosite",
                        "labels": n})
    out = os.path.join(adj_dir, "reference")
    K.write_jsonl(os.path.join(out, "labels.jsonl"), list(labels.values()))
    K.write_jsonl(os.path.join(out, "answers.jsonl"), answers)
    summ = {"language": lang, "counts": counts, "unresolved_items": unresolved, "invalid_decisions": invalid}
    K.write_json(os.path.join(out, "summary.json"), summ)
    return summ


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--lang", required=True, choices=K.LANGS)
    ap.add_argument("--labels-root", default=os.path.join(K.MS, "labels"))
    ap.add_argument("--manifest-dir")
    ap.add_argument("--adjudication-dir")
    ap.add_argument("--decisions")
    a = ap.parse_args(argv)
    md = a.manifest_dir or os.path.join(a.labels_root, "_manifests", a.lang)
    ad = a.adjudication_dir or os.path.join(a.labels_root, "_adjudication", a.lang)
    s = apply(a.lang, a.labels_root, md, ad, a.decisions)
    print(s["counts"], file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
