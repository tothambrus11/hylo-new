"""Regression tests for engine and table defects of the pilot root-cause analyses (codebook-issues.md §H).

Each case is the real stored pilot facts of one error-analysis case (tests/extract_case.py), run through the engine at
the case's level; the expectation is the v2 reading. Run from analyzers/common:  python3 tests/run_regressions.py
Exit status 1 if any case fails.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
COMMON = os.path.dirname(HERE)
R2 = os.path.join(HERE, "regressions", "v2")

# (defect, file, language, level, line, col, expectation); expectation keys: present (bool), ops, kind, access_class,
# site_status, n_sources, src<i>.<field>[.<axis>], rule (in rules), early_exit, consumption
CASES = [
    ("E-CANON12W", "cpp_T0705dcaee7db", "cpp", "P2", 45, 19, {"ops": ["front"], "access_class": "const_index",
                                                               "src0.role": "sink", "src0.required.mutation": ["assign"]}),
    ("E-RETRAV", "cpp_T39e50e776fae", "cpp", "P2", 92, 3, {"src0.required.passes": "single", "retraversal_group": None}),
    ("E-SLICE (C++)", "cpp_T423bf66f2a4a", "cpp", "P2", 132, 15, {"ops": ["slice"], "access_class": "slice",
                                                                  "src0.required.access": "sequential"}),
    ("E-ATLIT", "cpp_T6547a6dcf53b", "cpp", "P2", 90, 36, {"ops": ["index_read"], "access_class": "const_index",
                                                           "src0.required.access": "sequential"}),
    ("C-EXCL7 / R-STATUS (C++)", "cpp_T1ca791893ba2", "cpp", "P2", 520, 6, {"site_status": "undetermined"}),
    ("E-UNQUAL", "cpp_T414dc87d8e7f", "cpp", "P2", 30, 3, {"present": False}),
    ("E-LOOPKEYED", "cpp_T462231989995", "cpp", "P2", 53, 5, {"present": False}),
    ("E-RUSTIDX", "rust_T05a93e6f9e22", "rust", "P2", 417, 30, {"ops": ["front"], "access_class": "const_index",
                                                                "src0.required.access": "sequential"}),
    ("E-SCOPETEXT", "rust_T03714429f7eb", "rust", "P2", 833, 33, {"ops": ["search_subseq"], "n_sources": 2}),
    ("E-SETDIFF", "rust_Tc388b84175b6", "rust", "P2", 732, 47, {"ops": ["merge"], "n_sources": 2}),
    ("C-ASSERTEXIT", "rust_Tea26ebfc1e9f", "rust", "P2", 1267, 17, {"early_exit": "none", "src0.required.size": "finite"}),
    ("E-SLICE (Rust)", "rust_Tfec7b724381e", "rust", "P2", 67, 36, {"ops": ["slice"], "access_class": "slice",
                                                                    "src0.required.access": "sequential", "early_exit": "none"}),
    ("C-EXCL7 / R-STATUS (Rust Cell)", "rust_T085c0be6625a", "rust", "P2", 57, 16, {"site_status": "undetermined"}),
    ("T-ARITY", "rust_T1b32de49b7d4", "rust", "P2", 183, 71, {"present": False}),
    ("E-EXCL8RANGE", "rust_T63878c2245d0", "rust", "P2", 216, 9, {"present": False}),
    ("C-FULLSLICE", "rust_T83df15b3dbd8", "rust", "P2", 52, 44, {"present": False}),
    ("E-CANON5", "rust_T2a2b548b5ae9", "rust", "P2", 176, 62, {"ops": ["collect"], "consumption.into": "sorted_set"}),
    ("ENG-excl1-string-key", "swift_T133965fae69d", "swift", "P2", 38, 42, {"present": False}),
    ("ENG-zero-arity-subscript", "julia_T5db2b1298c67", "julia", "P2", 255, 39, {"present": False}),
    ("ENG-scope-text-contains (Julia occursin)", "julia_Tc43811915513", "julia", "P2", 420, 20,
     {"ops": ["search_subseq"], "n_sources": 2}),
]


def get(rec, path):
    if path.startswith("src"):
        i, rest = path[3:].split(".", 1)
        cur = rec["sources"][int(i)]
        for p in rest.split("."):
            cur = cur.get(p) if isinstance(cur, dict) else None
        return cur
    cur = rec
    for p in path.split("."):
        cur = cur.get(p) if isinstance(cur, dict) else None
    return cur


def check(rec, exp):
    bad = []
    for k, v in exp.items():
        if k == "present":
            if (rec is not None) != v:
                bad.append(f"present={rec is not None}")
            continue
        if rec is None:
            bad.append("no record")
            break
        if k == "ops":
            got = [s["op"] for s in rec["stages"]]
        elif k == "n_sources":
            got = len(rec["sources"])
        elif k == "rule":
            got = v if v in rec.get("rules", []) else None
        else:
            got = get(rec, k)
        if got != v:
            bad.append(f"{k}: {got!r} != {v!r}")
    return bad


def main():
    fails = 0
    for name, f, lang, level, line, col, exp in CASES:
        path = os.path.join(R2, f + ".jsonl")
        out = tempfile.mktemp(suffix=".jsonl")
        subprocess.run([sys.executable, "-m", "engine", "--facts", path, "--language", lang, "--level", level, "--repo", "r",
                        "--commit", "0", "--out", out], cwd=COMMON, capture_output=True)
        rec = None
        for l in open(out):
            r = json.loads(l)
            if r["record_type"] == "site" and r["anchor"]["line"] == line and r["anchor"]["col"] == col:
                rec = r
        bad = check(rec, exp)
        os.unlink(out)
        print(("PASS " if not bad else "FAIL ") + f"{name} ({f}:{line}:{col})" + ("" if not bad else ": " + "; ".join(bad)))
        fails += bool(bad)
    # v1 regressions (front-end teams' engine issues): no internal error, schema-valid
    for f in sorted(os.listdir(os.path.join(HERE, "regressions"))):
        if not f.endswith(".jsonl"):
            continue
        lang = f.split("_")[0] if f.split("_")[0] in ("cpp", "rust", "swift", "julia") else "cpp"
        out = tempfile.mktemp(suffix=".jsonl")
        summ = out + ".json"
        subprocess.run([sys.executable, "-m", "engine", "--facts", os.path.join(HERE, "regressions", f), "--language", lang,
                        "--level", "F", "--repo", "r", "--commit", "0", "--out", out, "--summary", summ], cwd=COMMON,
                       capture_output=True)
        s = json.load(open(summ))
        ok = s.get("internal_errors", 1) == 0 or (f == "broken.jsonl" and s.get("site_records", 0) >= 1)   # malformed on purpose
        print(("PASS " if ok else "FAIL ") + f"v1 regression {f}: {s.get('site_records')} site records, {s.get('internal_errors')} internal errors")
        fails += not ok
    print(f"{len(CASES)} v2 cases; failures: {fails}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
