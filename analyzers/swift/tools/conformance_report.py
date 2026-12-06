"""Run every level of the Swift analyzer on spec/conformance/swift and write
analyzers/swift/conformance-results.md (plus the P2/P3/F facts under analyzers/swift/conformance/).

    python3 analyzers/swift/tools/conformance_report.py --work DIR [--venv VENV]

Needs: the venv of analyzers/swift/requirements.txt (tree-sitter), a Swift toolchain on PATH or in
SWIFT_TOOLCHAIN_BIN (P3, F).  F builds the corpus as one synthesized SwiftPM target
(`--synth-package`): the corpus has no build system of its own.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SWIFT = os.path.dirname(HERE)
RESEARCH = os.path.abspath(os.path.join(SWIFT, "..", ".."))
COMMON = os.path.join(RESEARCH, "analyzers", "common")
CORPUS = os.path.join(RESEARCH, "spec", "conformance", "swift")
LEVELS = ["P0", "P1", "P2", "P3", "F"]

# Cause of each failure, decided by reading the facts and the engine's record (engine-issues.md,
# ir-requests.md).  Keys: idiom -> (cause, note); a level-specific override is keyed "Ixx@P2".
FE, IR, TAB, ENG, EXP, LVL = ("missing fact (front end)", "IR gap", "table gap", "engine issue",
                              "suspected error in the expected record", "inherent to the level")
CAUSES = {
    "I12": (ENG, "E17: required_min drops `sequenced` (may be the R-REQ-MIN conflict of D-011)"),
    "I30": (ENG, "E16: size `finite` instead of `none` for `prefix(10)` of an infinite range"),
    "I33": (ENG, "E7: `consumption.into` not taken from the stage `result_type` (P3/F); below P3 the eager `map`'s Array result is library knowledge the table lacks"),
    "I37": (ENG, "E4: R-CANON-10 not applied to `literal_list`"),
    "I38": (ENG, "E7 (as I33)"),
    "I39": (ENG, "E2: R-UNIT-2 multi-use binding not merged"),
    "I40": (ENG, "E15: lazy map indexed: `random` not derived"),
    "I41": (ENG, "E11: `reversed()` on a lazy receiver: the resolved declaration (P3/F) is not consulted; at P2 the receiver's direction is genuinely unknown"),
    "I42": (ENG, "E3: R-UNIT-2 single-use binding not merged"),
    "I43": (ENG, "E6: lazy map after `.lazy` treated as eager"),
    "I44": (ENG, "E6 (as I43); at F also an instantiation record of the generic helper `projectHelper` instantiated here, which R-CTX-GENERIC 4 prescribes but the expected records omit (suspected omission in the expected records)"),
    "I45": (ENG, "E5: element type not propagated through the lazy stage (order)"),
    "I56": (ENG, "E8: order of a loop nest whose update is in the inner loop"),
    "I57": (ENG, "E9: `bound.from_size_of` not used"),
    "I58": (ENG, "E9"),
    "I68": (ENG, "E1: engine crash (`pos_used`)"),
    "I69": (IR, "R3: the closure passes the buffer to a project function (`x_passes_param_to`)"),
    "I72": (ENG, "E13: the searched literal is not made a second source; consumption `position`"),
    "I79": (ENG, "E14: `idiom: map` for a read-modify-write loop"),
    "I81": (ENG, "E5 (as I45)"),
    "I91": (ENG, "E12: the stream value of a `while let` loop is not used as the source (table addition supplies class io)"),
    "I94": (LVL, "the instantiation record I94.i is emitted only at F (ir.md §5.5)"),
    "I101": (IR, "R1: a written subscript outside loops (`x_mode`)"),
    "I103": (ENG, "E10: subscript with a range argument mapped to `index_read`"),
    "I109": (ENG, "E8 (as I56)"),
}


def sh(cmd, env=None, cwd=None):
    r = subprocess.run(cmd, env=env, cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout[-2000:], r.stderr[-2000:], file=sys.stderr)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--venv")
    a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True)
    env = dict(os.environ)
    if a.venv:
        env["SWIFTFE_VENV"] = a.venv
    res = {}
    for L in LEVELS:
        out = os.path.join(a.work, f"{L}.records.jsonl")
        meta = os.path.join(a.work, f"{L}.run.json")
        facts = os.path.join(a.work, f"{L}.facts.jsonl")
        cmd = [os.path.join(SWIFT, "analyze"), "--level", L, "--repo", CORPUS, "--out", out, "--run-meta", meta,
               "--facts-out", facts, "--repo-id", "spec/conformance/swift", "--commit", "0" * 40,
               "--work", os.path.join(a.work, "work-" + L)]
        if L == "F":
            cmd.append("--synth-package")
        sh(cmd, env=env)
        sh([sys.executable, "-I", "compare.py", "conformance", "--lang", "swift", "--records", out, "--md",
            os.path.join(a.work, f"{L}.md"), "--json", os.path.join(a.work, f"{L}.json")], cwd=COMMON)
        with open(os.path.join(a.work, f"{L}.json")) as fh:
            res[L] = json.load(fh)
        with open(meta) as fh:
            res[L]["_meta"] = json.load(fh)
        if L in ("P2", "P3", "F"):
            os.makedirs(os.path.join(SWIFT, "conformance"), exist_ok=True)
            shutil.copy(facts, os.path.join(SWIFT, "conformance", f"{L}.facts.jsonl"))
    write_md(res, a.work)


def pct(x):
    return f"{100 * x:.1f}%" if x is not None else "n/a"


def write_md(res, work):
    lines = ["# Swift analyzers: conformance results", "",
             "Generated by `analyzers/swift/tools/conformance_report.py` (do not edit the tables by hand; the "
             "cause column is curated in that script). Comparator: `analyzers/common/compare.py conformance` "
             "against `spec/conformance/expected.jsonl` (schema.md §8). Engine: `analyzers/common/engine` as of "
             "the run date. Facts of P2, P3 and F: `analyzers/swift/conformance/`.", "",
             "Front ends: P0 = shared lexical front end (`analyzers/common/p0`); P1/P2 = tree-sitter front end "
             "(`swiftfe/syntax.py`, one fact file, P2 objects dropped by the engine at P1); P3 = typed AST of the "
             "Swift 6.3.2 compiler without a build (`swiftfe/driver.py` P3); F = typed AST replayed from the "
             "SwiftPM build of the corpus as one synthesized target (the corpus has no manifest).", "",
             "## Summary per level", "",
             "Detection over the corpus's marker lines: recall = expected records found on their `SITE` line / "
             "expected records; precision (strict) = found / (found + extra records on `SITE` lines + records on "
             "`NOSITE` lines + records on unmarked lines); precision (marked) leaves out records on unmarked lines "
             "(those are sites of lines the corpus does not mark, e.g. `let n = a.count` absorbed into a loop, "
             "and helper code).", "",
             "| Level | idioms passed | pass rate | records found / expected | recall | precision (strict) | "
             "precision (marked) | extra on SITE lines | on NOSITE lines | on unmarked lines | wall s |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for L in LEVELS:
        r = res[L]
        c = r["counts"]
        found = c["found"]
        tot = found + c["extra_on_site_lines"] + c["nosite_violations"] + c["unmarked"]
        marked = found + c["extra_on_site_lines"] + c["nosite_violations"]
        lines.append(f"| {L} | {r['idioms_passed']} / {r['idioms_total']} | {pct(r['idioms_passed'] / r['idioms_total'])} | "
                     f"{found} / {c['expected_records']} | {pct(found / c['expected_records'])} | "
                     f"{pct(found / tot if tot else None)} | {pct(found / marked if marked else None)} | "
                     f"{c['extra_on_site_lines']} | {c['nosite_violations']} | {c['unmarked']} | "
                     f"{r['_meta'].get('wall_seconds')} |")
    # per-field agreement table, levels side by side
    fields = [f for f, _ in res["F"]["fields"]] if isinstance(res["F"]["fields"], list) else list(res["F"]["fields"])
    lines += ["", "## Per-field agreement and unknown share", "",
              "Agreement over matched records where the expected record defines the field (`unknown` counts as "
              "disagreement); unknown share in brackets. Full tables with counts are in the per-level sections below.", "",
              "| Field | " + " | ".join(LEVELS) + " |", "|---|" + "---|" * len(LEVELS)]
    for f in fields:
        row = [f]
        for L in LEVELS:
            fd = dict(res[L]["fields"]) if isinstance(res[L]["fields"], list) else res[L]["fields"]
            x = fd.get(f)
            if not x or not x.get("expected"):
                row.append("–")
            else:
                row.append(f"{pct(x['agreement_present'])} ({pct(x['unknown_share'])})")
        lines.append("| " + " | ".join(row) + " |")
    # failures and causes
    lines += ["", "## Failures and their causes", "",
              "P0 and P1 fail every idiom for one reason that is inherent to the level: without types the "
              "structure class of every source is `unknown` (and with it `provided` and every rule that needs "
              "it), while every expected record names a class. Their per-field agreement above is the result. "
              "From P2 on, each failing idiom is listed with its cause (categories of the brief: missing fact in "
              "the front end, IR gap, table gap, engine issue, suspected error in the expected record).", "",
              "| Idiom | failing at | failing fields (F, or the highest failing level) | cause | note |",
              "|---|---|---|---|---|"]
    fails = {}
    for L in ("P2", "P3", "F"):
        for k, v in res[L]["idioms"].items():
            if not v["pass"]:
                fails.setdefault(k, []).append((L, v["failures"]))
    for k in sorted(fails, key=lambda x: int(x[1:])):
        lv = [L for L, _ in fails[k]]
        fl = fails[k][-1][1]
        cause, note = CAUSES.get(k, (FE, "not yet classified"))
        lines.append(f"| {k} | {', '.join(lv)} | {'; '.join(fl)[:160]} | {cause} | {note} |")
    from collections import Counter
    cnt = Counter(CAUSES.get(k, (FE, ""))[0] for k in fails if "F" in [L for L, _ in fails[k]])
    lines += ["", "Failures at F by cause: " + ", ".join(f"{c}: {n}" for c, n in cnt.most_common()) + ".", ""]
    lines += ["## What changes between levels (observed)", "",
              "- P0 → P1: the syntax tree removes P0's spurious candidates (records on unmarked lines drop from "
              f"{res['P0']['counts']['unmarked']} to {res['P1']['counts']['unmarked']}) and fixes kinds and "
              "stage sequences; classes stay unknown.",
              "- P1 → P2: declared types of parameters and locals give classes and element types, which decide "
              "R-EXCL-1/2 (the two traps pass only from P2 on), R-ORDER-2 and most `provided` vectors.",
              "- P2 → P3/F: the compiler adds resolved declarations (`decl.qualified`, `origin`), stage result "
              "types and the types of values that have no declaration in the file; on this corpus every value "
              "already has a declared type, so the gain is small; the F-only gain is the instantiation record "
              "(I94.i). On real code the gain is larger (see `pilot-runs/README.md`).", ""]
    for L in LEVELS:
        with open(os.path.join(work, f"{L}.md")) as fh:
            lines += ["", fh.read().replace("\n## ", "\n### ").replace("## swift", "## Level " + L + ": swift", 1)]
    with open(os.path.join(SWIFT, "conformance-results.md"), "w") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
