#!/usr/bin/env python3
"""Independence audit of labelling batches (decisions D-016, D-024), generalised from
pilot/labels/audit_independence.py to the batch layout of sample_regions.py.

  python3 -I main-study/tools/audit_labels.py --lang rust [--labels-root main-study/labels]
          [--assignments assignments.csv] [--logs logs.json] [--md audit.md] [--json audit.json]
          [--validate]

Layout: <labels-root>/<language>/<batch>/tasks.jsonl (written by sample_regions.py) and the
labeller's outputs labels.jsonl, answers.jsonl, gaps.md in the same directory.
--assignments: CSV language,batch,labeller,workdir[,log]: the labeller id that must appear in
  `analyzer.name`, its private working directory, and its session log.
--logs: JSON {"<language>/<batch>": "path of the session log"} (alternative to the log column).

(a) Output integrity, per batch: records whose analyzer.name is not the batch's labeller
    (with no assignment: names beyond the most frequent one); duplicate anchors among counted
    records; records outside the batch's tasks (repository, commit and path of a task, anchor
    line in its range); answers for task ids outside the batch, duplicate answers, tasks
    without an answer; records whose commit differs from the task's; with --validate, errors of
    validate.py --profile compact.
(b) Session log, per batch: references to other batches' directories (`<language>/<batch>/`
    of another batch), to the analyst's manifests (`_manifests`, manifest files), to analyzer
    output (records files, facts, run summaries, region frames, pilot records and runs, build
    status files), and to other labellers' working directories. The instructions name the
    forbidden inputs, so every log contains some of these names a fixed number of times: only
    counts above the smallest count over all batches are reported (as in the pilot audit).
A log search finds files opened by name; it cannot show a file read through a wildcard or a
directory listing: it is evidence against copying, not proof (D-016 "Limit").
Exit status 1 when any batch fails (a non-zero integrity count or a reference beyond the baseline).
"""
import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import toolkit as K  # noqa: E402
V = K.V

ANALYZER_PATTERNS = [r"records\.jsonl", r"facts\.jsonl", r"run-summary\.json", r"pilot-records", r"pilot-runs",
                     r"main-design/regions", r"regions\.json", r"units-status\.csv", r"build[_-]status",
                     r"build\.csv", r"/P[0-3]/", r"/F/records", r"engine-run"]
MANIFEST_PATTERNS = [r"_manifests", r"manifest[_A-Za-z]*\.csv", r"regions\.csv", r"frame_totals\.csv", r"draw\.json"]


def task_index(tasks):
    by = defaultdict(list)
    for t in tasks:
        ranges = t.get("line_ranges") or [[t["start_line"], t["end_line"]]]
        by[(t["repo"], t["path"])].append((t, ranges))
    return by


def integrity(batch_dir, labeller=None, validate=False):
    tasks = K.read_jsonl(os.path.join(batch_dir, "tasks.jsonl"))
    recs = K.read_jsonl(os.path.join(batch_dir, "labels.jsonl"))
    answers = K.read_jsonl(os.path.join(batch_dir, "answers.jsonl"))
    tid = {t["task_id"]: t for t in tasks}
    idx = task_index(tasks)
    names = Counter((r.get("analyzer") or {}).get("name") for r in recs)
    if labeller:
        foreign = sum(v for k, v in names.items() if k != labeller)
    else:
        top = names.most_common(1)[0][0] if names else None
        foreign = sum(v for k, v in names.items() if k != top)
    keys = Counter((r.get("repo"), r.get("commit")) + V.anchor_key(r.get("anchor") or {}) for r in recs if V.counted(r))
    dup = sum(v - 1 for v in keys.values() if v > 1)
    outside, commit_bad = 0, 0
    for r in recs:
        a = r.get("anchor") or {}
        hits = [t for t, rg in idx.get((r.get("repo"), a.get("path")), []) if K.in_ranges(a.get("line"), rg)]
        if not hits:
            outside += 1
        elif all(r.get("commit") != t["commit"] for t in hits):
            commit_bad += 1
    ans_ids = Counter(x.get("task_id") for x in answers)
    ans_outside = sum(v for k, v in ans_ids.items() if k not in tid)
    ans_dup = sum(v - 1 for v in ans_ids.values() if v > 1)
    unanswered = sum(1 for k in tid if k not in ans_ids)
    out = {"tasks": len(tasks), "records": len(recs), "answers": len(answers), "labeller_names": dict(names),
           "foreign_ids": foreign, "duplicate_anchors": dup, "records_outside_tasks": outside,
           "answers_outside_tasks": ans_outside, "duplicate_answers": ans_dup, "unanswered_tasks": unanswered,
           "commit_mismatches": commit_bad, "gaps_md": os.path.exists(os.path.join(batch_dir, "gaps.md"))}
    if validate and recs:
        rep = V.validate_file(os.path.join(batch_dir, "labels.jsonl"), profile="compact")
        out["validator_errors"] = rep["errors"]
    return out


def log_refs(data, lang, batch, all_batches, workdirs):
    """Counts of references in one session log (bytes)."""
    other = [b for b in all_batches if b != batch]
    ob = sum(len(re.findall(rf"{re.escape(lang)}/{re.escape(b)}(?:/|\b)".encode(), data)) for b in other)
    man = {p: len(re.findall(p.encode(), data)) for p in MANIFEST_PATTERNS}
    ana = {p: len(re.findall(p.encode(), data)) for p in ANALYZER_PATTERNS}
    wd = sum(data.count(w.encode()) for b, w in workdirs.items() if b != batch and w)
    return {"other_batches": ob, "manifests": man, "analyzer_output": ana, "other_workdirs": wd}


def audit(labels_root, lang, assignments=None, logs=None, validate=False):
    root = os.path.join(labels_root, lang)
    batches = sorted(d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d)) and
                     os.path.exists(os.path.join(root, d, "tasks.jsonl"))) if os.path.isdir(root) else []
    assignments = assignments or {}
    workdirs = {b: (assignments.get(b) or {}).get("workdir", "") for b in batches}
    rows = {}
    for b in batches:
        asg = assignments.get(b) or {}
        rows[b] = {"batch": b, "labeller": asg.get("labeller") or "", **integrity(os.path.join(root, b),
                                                                                   asg.get("labeller"), validate)}
        lp = (logs or {}).get(f"{lang}/{b}") or asg.get("log")
        if lp and os.path.exists(lp):
            with open(lp, "rb") as f:
                rows[b]["log"] = log_refs(f.read(), lang, b, batches, workdirs)
        else:
            rows[b]["log"] = None
    with_logs = [r["log"] for r in rows.values() if r["log"]]
    base = {}
    if with_logs:
        for grp in ("manifests", "analyzer_output"):
            base[grp] = {p: min(lg[grp][p] for lg in with_logs) for p in with_logs[0][grp]}
    for r in rows.values():
        lg = r["log"]
        if lg:
            for grp in ("manifests", "analyzer_output"):
                lg[grp + "_beyond_baseline"] = {p: v - base[grp][p] for p, v in lg[grp].items() if v - base[grp][p] > 0}
        bad_int = any(r[k] for k in ("foreign_ids", "duplicate_anchors", "records_outside_tasks", "answers_outside_tasks",
                                     "duplicate_answers", "unanswered_tasks", "commit_mismatches")) or \
            r.get("validator_errors", 0) > 0
        bad_log = bool(lg and (lg["other_batches"] or lg["other_workdirs"] or lg["manifests_beyond_baseline"] or
                               lg["analyzer_output_beyond_baseline"]))
        r["verdict"] = "fail" if (bad_int or bad_log) else ("pass" if lg else "pass (no log searched)")
    return {"language": lang, "batches": rows, "baseline": base}


def markdown(res):
    L = [f"## Independence audit, {res['language']} (D-016)", "",
         "Integrity: foreign ids, duplicate anchors, records and answers outside the batch's tasks, duplicate "
         "answers, unanswered tasks, commit mismatches. Log: references to other batches' directories, manifests, "
         "analyzer output and other labellers' working directories, beyond the count common to all logs. A log "
         "search finds files opened by name, not files read through a wildcard.", "",
         "| Batch | Labeller | Tasks | Records | Answers | Foreign ids | Dup. anchors | Outside tasks (records / answers) | "
         "Dup. answers | Unanswered | Commit mismatches | Validator errors | Other batches | Manifests | Analyzer output | "
         "Other work dirs | Verdict |", "|---" * 17 + "|"]
    for b, r in sorted(res["batches"].items()):
        lg = r["log"]

        def fmt(d):
            return "; ".join(f"{k}: {v}" for k, v in d.items()) or "none"
        L.append(f"| {b} | {r['labeller'] or ', '.join(map(str, r['labeller_names']))} | {r['tasks']} | {r['records']} | "
                 f"{r['answers']} | {r['foreign_ids']} | {r['duplicate_anchors']} | {r['records_outside_tasks']} / "
                 f"{r['answers_outside_tasks']} | {r['duplicate_answers']} | {r['unanswered_tasks']} | "
                 f"{r['commit_mismatches']} | {r.get('validator_errors', 'n/a')} | "
                 f"{lg['other_batches'] if lg else 'no log'} | {fmt(lg['manifests_beyond_baseline']) if lg else 'no log'} | "
                 f"{fmt(lg['analyzer_output_beyond_baseline']) if lg else 'no log'} | "
                 f"{lg['other_workdirs'] if lg else 'no log'} | {r['verdict']} |")
    return "\n".join(L) + "\n"


def load_assignments(path, lang):
    out = {}
    if path:
        for row in K.read_csv(path):
            if row.get("language", lang) == lang:
                out[row["batch"]] = row
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--lang", required=True, choices=K.LANGS)
    ap.add_argument("--labels-root", default=os.path.join(K.MS, "labels"))
    ap.add_argument("--assignments")
    ap.add_argument("--logs")
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--md")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    logs = json.load(open(a.logs)) if a.logs else None
    res = audit(a.labels_root, a.lang, load_assignments(a.assignments, a.lang), logs, a.validate)
    md = markdown(res)
    if a.md:
        os.makedirs(os.path.dirname(os.path.abspath(a.md)), exist_ok=True)
        with open(a.md, "w") as f:
            f.write(md)
    else:
        print(md)
    if a.json:
        K.write_json(a.json, res)
    return 1 if any(r["verdict"] == "fail" for r in res["batches"].values()) else 0


if __name__ == "__main__":
    sys.exit(main())
