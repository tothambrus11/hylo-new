#!/usr/bin/env python3
"""Post-draw language census for check strata (design.md ruling R5).

For each row of a pilot-sample CSV whose stratum starts with one of the given
prefixes (default U| and CHK|), make a depth-1, blob-less clone (tree only, no file
contents), list the files at HEAD and count source files by language family. The
counts go into column x_check_census as "cpp=N;c=N;h=N;rust=N;swift=N;julia=N;other_src=N".
`.h` is counted separately (ambiguous, F11). This is a pre-clone screen only;
E12 (C++ lines >= L_min) is decided at the phase-1 clone. Nothing is executed.

Usage: python3 -I tree_census.py IN_CSV OUT_CSV WORKDIR [PREFIX ...]
"""
import csv
import os
import shutil
import subprocess
import sys

EXT = {
    "cpp": (".cc", ".cpp", ".cxx", ".c++", ".hpp", ".hh", ".hxx", ".ipp", ".tpp", ".cppm", ".ixx", ".inl"),
    "c": (".c",), "h": (".h",), "rust": (".rs",), "swift": (".swift",), "julia": (".jl",),
    "other_src": (".py", ".go", ".java", ".kt", ".js", ".ts", ".rb", ".php", ".cs", ".m", ".mm", ".vala", ".r", ".R"),
}


def census(url, work):
    d = os.path.join(work, "tc")
    shutil.rmtree(d, ignore_errors=True)
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_LFS_SKIP_SMUDGE="1")
    try:
        r = subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout", url, d],
                           capture_output=True, text=True, timeout=300, env=env)
        if r.returncode != 0:
            return "clone-failed"
        files = subprocess.run(["git", "ls-tree", "-r", "--name-only", "HEAD"], cwd=d, capture_output=True,
                               text=True, timeout=120).stdout.splitlines()
    except subprocess.TimeoutExpired:
        return "timeout"
    finally:
        pass
    shutil.rmtree(d, ignore_errors=True)
    c = {k: 0 for k in EXT}
    for f in files:
        low = f.lower()
        for k, exts in EXT.items():
            if f.endswith(exts) or low.endswith(tuple(e.lower() for e in exts)):
                c[k] += 1
                break
    return ";".join(f"{k}={v}" for k, v in c.items())


def main():
    inp, out, work = sys.argv[1:4]
    prefixes = tuple(sys.argv[4:]) or ("U|", "CHK|")
    os.makedirs(work, exist_ok=True)
    rows = list(csv.DictReader(open(inp, newline="", encoding="utf-8")))
    for r in rows:
        if r["stratum"].startswith(prefixes) and r["outcome"] == "SELECTED":
            r["x_check_census"] = census(r["repository_url"], work)
            print(r["unit_key"], r["x_check_census"], file=sys.stderr)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
