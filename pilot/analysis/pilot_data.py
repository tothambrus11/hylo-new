"""Loading and linking of the pilot's labelling data (D-015) for pilot/analysis.

Everything here reads files; nothing is written back to labels, records or manifests.

Data defects handled in code (coordinator's brief, 2026-12-06):
- sample-B tasks carry no commit, so labels hold "unknown" or a copied commit: every label's
  commit is replaced by the pinned commit (`head_sha`) of its repository from
  pilot/runs/<language>/units-status.csv (mismatches are counted);
- a site that lies in a sample-A task and in a sample-B region was written once: region
  membership is decided by the label's anchor line, so one label serves both tasks;
- the same site written in both parts of one labeller (one part had it as an A task, the
  other inside a B region): a task takes its labels from the part that answered it;
- labels at a different anchor from the task's ("anchor-differs"): linked to the task as
  `line` (same line, other token) or `relocated` (another line; the label or the answer
  says anchor-differs), see assign_a().
"""
import csv
import glob
import gzip
import json
import os
import re
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COMMON = os.path.join(ROOT, "analyzers", "common")
if COMMON not in sys.path:
    sys.path.insert(0, COMMON)
import validate as V  # noqa: E402

LABEL_DIR = os.path.join(ROOT, "pilot", "labels", "pilot-sites")
RUNS_DIR = os.path.join(ROOT, "pilot", "runs")
RECORDS_DIR = "/home/user/research-work/pilot-records"
LANGS = ["cpp", "rust", "swift", "julia"]
LEVELS = ["P0", "P1", "P2", "P3", "F"]
LABELLERS = ["L1", "L2"]
CONF_RANK = {"low": 0, "medium": 1, "high": 2}


def _truthy(x):
    return str(x).strip().lower() in ("1", "yes", "true")


def load_status(lang):
    """repo (unit_key) -> unit info: slug, head_sha, frame_domain, eligible, build
    (`ok` = F outcome ok or partial; `failed` = F attempted otherwise; `not attempted`)."""
    out = {}
    with open(os.path.join(RUNS_DIR, lang, "units-status.csv"), newline="") as f:
        for r in csv.DictReader(f):
            att = _truthy(r.get("F_attempted", ""))
            outc = (r.get("F_outcome") or "").strip()
            build = "not attempted" if not att else ("ok" if outc in ("ok", "partial") else "failed")
            out[r["unit_key"]] = {"repo": r["unit_key"], "slug": r["slug"], "head_sha": r.get("head_sha") or r.get("pinned_commit") or r.get("commit") or "",
                                  "frame_domain": r.get("frame_domain", ""), "eligible": r.get("eligibility") == "OK",
                                  "build": build, "F_outcome": outc,
                                  "levels": {lv: _truthy(r.get(f"{lv}_attempted", "")) and
                                             (r.get(f"{lv}_outcome") or "") in ("ok", "partial") for lv in LEVELS}}
    return out


def load_tasks(lang):
    d = os.path.join(LABEL_DIR, lang)
    tasks = {}
    with open(os.path.join(d, "tasks.jsonl")) as f:
        for l in f:
            if l.strip():
                t = json.loads(l)
                tasks[t["task_id"]] = t
    man = {}
    for s in ("A", "B"):
        p = os.path.join(d, f"manifest_{s}.csv")
        if os.path.exists(p):
            with open(p, newline="") as f:
                for r in csv.DictReader(f):
                    man[r["task_id"]] = r
    for tid, t in tasks.items():
        m = man.get(tid, {})
        t["weight"] = float(m["weight"]) if m.get("weight") else None
        t["wi"] = 1 / float(m["pi_i"]) if m.get("pi_i") else None   # repository weight 1/pi_i
        t["proxy_class"] = m.get("proxy_class")
        if t["sample"] == "A":
            a = t["anchor"]
            t["akey"] = (a["path"], int(a["line"]), int(a["col"]), int(a.get("ordinal") or 0))
    return tasks


def anchor_key(rec):
    a = rec.get("anchor") or {}
    return (a.get("path"), a.get("line"), a.get("col"), a.get("ordinal", 0) or 0)


def load_labeller(lang, lab, status):
    """Returns (labels by part {part: [records]}, answers {task_id: answer+part}, issues)."""
    d = os.path.join(LABEL_DIR, lang, lab)
    labels, answers, issues = {}, {}, defaultdict(int)
    for pdir in sorted(glob.glob(os.path.join(d, "part*"))):
        part = os.path.basename(pdir)
        recs = []
        lp = os.path.join(pdir, "labels.jsonl")
        if os.path.exists(lp):
            with open(lp) as f:
                for l in f:
                    if not l.strip():
                        continue
                    try:
                        r = json.loads(l)
                    except json.JSONDecodeError:
                        issues["unparseable label lines"] += 1
                        continue
                    st = status.get(r.get("repo"))
                    if st:
                        if r.get("commit") != st["head_sha"]:
                            if re.fullmatch(r"[0-9a-f]{40}", str(r.get("commit"))):
                                issues["label commit differs from the pinned commit (replaced)"] += 1
                            else:
                                issues["label commit missing or 'unknown' (filled from units-status)"] += 1
                            r["commit"] = st["head_sha"]
                    else:
                        issues["label repo not in units-status"] += 1
                    r["_part"] = part
                    r["_labeller"] = lab
                    recs.append(r)
        labels[part] = recs
        ap = os.path.join(pdir, "answers.jsonl")
        if os.path.exists(ap):
            with open(ap) as f:
                for l in f:
                    if l.strip():
                        a = json.loads(l)
                        a["_part"] = part
                        if a["task_id"] in answers:
                            issues["duplicate answers (first kept)"] += 1
                            continue
                        answers[a["task_id"]] = a
    return labels, answers, dict(issues)


def label_conf(r):
    c = r.get("confidence")
    if c in CONF_RANK:
        return c
    m = re.match(r"\s*conf=(high|medium|low)", r.get("notes") or "")
    return m.group(1) if m else None


def label_jcases(r):
    out = set()
    for m in re.findall(r"J=([J0-9 ,]+)", r.get("notes") or ""):
        out |= {x.strip() for x in m.split(",") if x.strip()}
    return out


def anchor_differs(r, ans=None):
    return "anchor-differs" in (r.get("notes") or "") or (ans is not None and "anchor-differs" in (ans.get("notes") or ""))


def assign(tasks, labels, answers, max_reloc=60):
    """Link one labeller's labels to tasks.
    A task: labels from the part that answered it, by
      exact   anchor equal to the task anchor;
      line    same path and line, other column/token;
      relocated  the answer is `labelled` and nothing is on the task line: the nearest label
              (same repo and path, within `max_reloc` lines) marked anchor-differs in its notes
              or in the answer, else the nearest label within 15 lines not exactly at another
              A task's anchor.
    B task: labels of the answering part whose anchor line lies in [start, end] of the same
      repo and path (a site written once under an A task is found in any part).
    Returns {task_id: {"status", "labels": [...], "match": ..., "answer": ...}}."""
    by_part_path = defaultdict(list)
    all_by_path = defaultdict(list)
    for part, recs in labels.items():
        for r in recs:
            a = r.get("anchor") or {}
            by_part_path[(part, r.get("repo"), a.get("path"))].append(r)
            all_by_path[(r.get("repo"), a.get("path"))].append(r)
    a_anchors = {(t["repo"],) + t["akey"] for t in tasks.values() if t["sample"] == "A"}
    out = {}
    for tid, t in tasks.items():
        ans = answers.get(tid)
        if ans is None:
            out[tid] = {"status": "missing", "labels": [], "match": None, "answer": None}
            continue
        status = {"labelled": "site", "nosite": "nosite"}.get(ans.get("status"), "skipped")
        part = ans["_part"]
        cand = by_part_path.get((part, t["repo"], t["path"]), [])
        if t["sample"] == "A":
            ex = [r for r in cand if anchor_key(r) == t["akey"]]
            if not ex:
                ex = [r for r in all_by_path.get((t["repo"], t["path"]), []) if anchor_key(r) == t["akey"]]
            match, got = None, []
            if ex:
                match, got = "exact", ex[:1]
            else:
                ln = [r for r in cand if r["anchor"].get("line") == t["akey"][1]]
                if ln:
                    match, got = "line", sorted(ln, key=lambda r: abs(r["anchor"].get("col", 0) - t["akey"][2]))[:1]
                elif status == "site":
                    near = sorted((abs(r["anchor"]["line"] - t["akey"][1]), r["anchor"]["line"], r["anchor"].get("col", 0), i)
                                  for i, r in enumerate(cand) if abs(r["anchor"]["line"] - t["akey"][1]) <= max_reloc)
                    pick = None
                    for _, _, _, i in near:
                        if anchor_differs(cand[i], ans):
                            pick = cand[i]
                            break
                    if pick is None:
                        for d, _, _, i in near:
                            r = cand[i]
                            if d <= 15 and (t["repo"],) + anchor_key(r) not in a_anchors:
                                pick = r
                                break
                    if pick is not None:
                        match, got = "relocated", [pick]
                    else:
                        match = "unlocated"
            if got and status != "site":
                status = "site"   # a label sits at the task although the answer says otherwise
            out[tid] = {"status": status, "labels": got, "match": match, "answer": ans,
                        "anchor_differs": bool(anchor_differs(got[0], ans)) if got else anchor_differs({}, ans)}
        else:
            lo, hi = int(t["start_line"]), int(t["end_line"])
            inr = [r for r in cand if lo <= r["anchor"].get("line", 0) <= hi]
            keys = {anchor_key(r) for r in inr}
            for r in all_by_path.get((t["repo"], t["path"]), []):
                if lo <= r["anchor"].get("line", 0) <= hi and anchor_key(r) not in keys:
                    inr.append(r)
                    keys.add(anchor_key(r))
            if inr and status != "site":
                status = "site"
            out[tid] = {"status": status, "labels": inr, "match": None, "answer": ans}
    return out


def load_language(lang):
    status = load_status(lang)
    tasks = load_tasks(lang)
    labs = {}
    for lab in LABELLERS:
        d = os.path.join(LABEL_DIR, lang, lab)
        if not os.path.isdir(d):
            labs[lab] = None
            continue
        labels, answers, issues = load_labeller(lang, lab, status)
        labs[lab] = {"labels": labels, "answers": answers, "issues": issues,
                     "assign": assign(tasks, labels, answers),
                     "parts_present": sorted(p for p, v in labels.items() if v or True)}
    return {"lang": lang, "status": status, "tasks": tasks, "labellers": labs}


def load_reference(lang, tasks):
    """Adjudicated reference (apply_adjudication.py output) in the same shape as a labeller,
    or None."""
    d = os.path.join(ROOT, "pilot", "analysis", "adjudication", lang, "reference")
    lp, ap = os.path.join(d, "labels.jsonl"), os.path.join(d, "answers.jsonl")
    if not (os.path.exists(lp) and os.path.exists(ap)):
        return None
    with open(lp) as f:
        recs = [json.loads(l) for l in f if l.strip()]
    for r in recs:
        r["_part"] = "ref"
    with open(ap) as f:
        answers = {}
        for l in f:
            if l.strip():
                a = json.loads(l)
                a["_part"] = "ref"
                answers[a["task_id"]] = a
    labels = {"ref": recs}
    return {"labels": labels, "answers": answers, "issues": {}, "assign": assign(tasks, labels, answers)}


def iter_records(lang, slug, level):
    p = os.path.join(RECORDS_DIR, lang, slug, level, "records.jsonl.gz")
    if not os.path.exists(p):
        return
    with gzip.open(p, "rt") as f:
        for l in f:
            if l.strip():
                r = json.loads(l)
                if r.get("record_type") == "site":
                    yield r


def load_level_records(lang, unit, level, a_keys, b_ranges, keep_all=False):
    """For one unit and level: (anchor set, primary-scope anchor set, records kept) where
    records are kept at sample-A anchors and inside sample-B regions (or all with keep_all)."""
    anchors, prim, kept = set(), set(), {}
    for r in iter_records(lang, unit["slug"], level):
        k = anchor_key(r)
        anchors.add(k)
        ctx = r.get("context") or {}
        if not ctx.get("vendored") and not ctx.get("generated"):
            prim.add(k)
        if keep_all or k in a_keys or any(k[0] == p and lo <= (k[1] or 0) <= hi for p, lo, hi in b_ranges):
            kept[k] = r
    return anchors, prim, kept
