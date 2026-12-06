#!/usr/bin/env python3
"""Build the reference labels of one language from the two labellers and an adjudicator's
decisions (PLAN.md D5: "Disagreements are adjudicated and the adjudicated label is the
reference").

Usage: python3 -I pilot/analysis/apply_adjudication.py <language> [--decisions FILE]

Inputs:
  pilot/analysis/adjudication/<lang>/items.jsonl      written by run_analysis.py
  pilot/analysis/adjudication/<lang>/decisions.jsonl  one line per decided item:
      {"item_id": "...", "choose": "L1" | "L2" | "custom",
       "status": "site" | "nosite"          (custom, sample A),
       "labels": [records]                  (custom; compact label format),
       "notes": "..."}
Rule: a task without an item (the labellers agree on site versus no site and on every
compared field) takes L1's label(s) as the common label (L1 and L2 are identical on the
compared fields; other fields are L1's). A task with an item takes the decision; an item
without a decision is unresolved and its task is left out of the reference (listed).
Outputs in pilot/analysis/adjudication/<lang>/reference/: labels.jsonl, answers.jsonl,
summary.json. run_analysis.py then adds an `ADJ` reference to every accuracy table.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pilot_data as D  # noqa: E402


def strip(r):
    return {k: v for k, v in r.items() if not k.startswith("_")}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("lang")
    ap.add_argument("--decisions")
    a = ap.parse_args(argv)
    d = os.path.join(HERE, "adjudication", a.lang)
    with open(os.path.join(d, "items.jsonl")) as f:
        items = {json.loads(l)["task_id"]: json.loads(l) for l in f if l.strip()}
    dec = {}
    dp = a.decisions or os.path.join(d, "decisions.jsonl")
    if os.path.exists(dp):
        with open(dp) as f:
            for l in f:
                if l.strip():
                    x = json.loads(l)
                    dec[x["item_id"]] = x
    ld = D.load_language(a.lang)
    L1, L2 = ld["labellers"]["L1"], ld["labellers"]["L2"]
    labels, answers, unresolved, bad = {}, [], [], []
    counts = {"agreed": 0, "decided": 0, "unresolved": 0, "not answered by both": 0}
    for tid, t in sorted(ld["tasks"].items()):
        a1, a2 = L1["assign"][tid], L2["assign"][tid]
        if a1["status"] not in ("site", "nosite") or a2["status"] not in ("site", "nosite"):
            counts["not answered by both"] += 1
            continue
        if tid not in items:
            status, recs = a1["status"], a1["labels"]
            counts["agreed"] += 1
        else:
            it = items[tid]
            x = dec.get(it["item_id"])
            if x is None:
                unresolved.append(it["item_id"])
                counts["unresolved"] += 1
                continue
            ch = x.get("choose")
            if ch == "L1":
                status, recs = a1["status"], a1["labels"]
            elif ch == "L2":
                status, recs = a2["status"], a2["labels"]
            elif ch == "custom":
                recs = x.get("labels") or []
                status = x.get("status") or ("site" if recs else "nosite")
            else:
                bad.append(it["item_id"])
                continue
            counts["decided"] += 1
        for r in recs:
            r = strip(r)
            r["analyzer"] = {"name": "adjudicated", "version": "codebook-v1", "level": "L"}
            labels[(r.get("repo"),) + D.anchor_key(r)] = r
        answers.append({"task_id": tid, "status": "labelled" if status == "site" else "nosite", "labels": len(recs)})
    out = os.path.join(d, "reference")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "labels.jsonl"), "w") as f:
        for r in labels.values():
            f.write(json.dumps(r) + "\n")
    with open(os.path.join(out, "answers.jsonl"), "w") as f:
        for x in answers:
            f.write(json.dumps(x) + "\n")
    summ = {"language": a.lang, "counts": counts, "unresolved_items": unresolved, "invalid_decisions": bad,
            "decisions_file": dp if os.path.exists(dp) else None}
    with open(os.path.join(out, "summary.json"), "w") as f:
        json.dump(summ, f, indent=1)
    print(json.dumps(counts), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
