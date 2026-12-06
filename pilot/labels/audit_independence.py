#!/usr/bin/env python3
"""Independence audit of a labelling batch (decision D-016).

(a) Output integrity: each labels file holds only its own labeller's records, no
    duplicate anchors, and no record or answer outside its own task set.
(b) Session logs: each labeller's log is searched for references to the other
    labeller's output directory for the same tasks, to the forbidden inputs, and
    to scratch files that the labeller of the same tasks also referenced.

A log search finds files opened by name; it cannot show a file read through a
wildcard. Usage:
  python3 -I audit_independence.py <labels root> <tasks root> <logs.json> <log dir> <scratch dir name>
logs.json maps "<language>-<L1|L2>-part<n>" to the log file stem.
"""
import collections
import json
import re
import sys
from pathlib import Path

labels_root, tasks_root, logs_json, log_dir, scratch = sys.argv[1:6]
logs = json.loads(Path(logs_json).read_text())
FORBIDDEN = [rb"manifest_[AB]\.csv", rb"pilot-records", rb"pilot-runs", rb"/p1/",
             rb"build\.csv", rb"draw\.json", rb"units-status\.csv", rb"engine-run"]
spat = re.compile(scratch.encode() + rb"/([A-Za-z0-9_.\-]+(?:/[A-Za-z0-9_.\-]+)*)")

print("| Labeller | Records | Foreign ids | Duplicate anchors | Outside own tasks | "
      "Refs to counterpart output | Forbidden-input refs beyond the instructions | "
      "Scratch files shared with counterpart |")
print("|---|---|---|---|---|---|---|---|")
scratch_refs = {}
rows = {}
for key, stem in sorted(logs.items()):
    lang, lab, part = key.split("-")
    n = part[-1]
    tasks = {}
    for p in ("1", "2"):
        for line in open(Path(tasks_root) / lang / f"tasks_part{p}.jsonl"):
            t = json.loads(line)
            tasks[t["task_id"]] = (p, t["repo"])
    own_repos = {r for p, r in tasks.values() if p == n}
    d = Path(labels_root) / lang / lab / part
    recs = [json.loads(x) for x in (d / "labels.jsonl").read_text().splitlines() if x.strip()]
    names = {(r.get("analyzer") or {}).get("name") for r in recs}
    expected = f"{lab}-{lang}-p{n}"
    foreign = len(names - {expected})
    anchors = collections.Counter((r["repo"], r["anchor"]["path"], r["anchor"]["line"],
                                   r["anchor"].get("col"), r["anchor"].get("ordinal", 0)) for r in recs)
    dup = sum(1 for v in anchors.values() if v > 1)
    outside = sum(1 for r in recs if r.get("repo") not in own_repos)
    ans = [json.loads(x) for x in (d / "answers.jsonl").read_text().splitlines() if x.strip()]
    outside += sum(1 for a in ans if a.get("task_id") not in tasks or tasks[a["task_id"]][0] != n)
    data = (Path(log_dir) / f"{stem}.output").read_bytes()
    other = "L2" if lab == "L1" else "L1"
    cp = len(re.findall(f"pilot-sites/{lang}/{other}/part{n}".encode(), data))
    forb = {p.decode(): len(re.findall(p, data)) for p in FORBIDDEN}
    scratch_refs[key] = {m.group(1).decode() for m in spat.finditer(data)}
    rows[key] = [expected, len(recs), foreign, dup, outside, cp, forb]
# The instructions and the labelling guide name the forbidden inputs, so every log
# contains them a fixed number of times; only references beyond the count common to
# all labellers are reported.
base = {k: min(r[6].get(k, 0) for r in rows.values()) for k in rows[next(iter(rows))][6]}
for key, row in sorted(rows.items()):
    row[6] = {k: v - base[k] for k, v in row[6].items() if v - base[k] > 0}
    lang, lab, part = key.split("-")
    other = f"{lang}-{'L2' if lab == 'L1' else 'L1'}-{part}"
    shared = sorted(x for x in scratch_refs[key] & scratch_refs.get(other, set())
                    if not x.endswith("/") and "." in x.split("/")[-1])
    forb = "; ".join(f"{k}: {v}" for k, v in row[6].items()) or "none"
    print(f"| {row[0]} | {row[1]} | {row[2]} | {row[3]} | {row[4]} | {row[5]} | {forb} | "
          f"{', '.join(shared) or 'none'} |")
