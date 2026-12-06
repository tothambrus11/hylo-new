"""Parse-failure rate of tree-sitter-julia on real Julia code, checked against Julia's own parser.

    python parse_rate.py DIR [DIR...] --julia JULIA --out summary.json

For every .jl file: tree-sitter ERROR/MISSING nodes (count, lines) and whether Julia's parser
accepts the file. A tree-sitter failure on a file Julia accepts is a grammar failure; on a file
Julia rejects it is invalid input. Reports file-, line- and statement-level rates."""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from jfront import cst  # noqa: E402
from jfront.repo import find_files  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--julia", default="/home/user/research-work/toolchains/julia/bin/julia")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = []
    for d in a.dirs:
        for f in find_files(d):
            p = os.path.join(d, f)
            try:
                data = open(p, "rb").read()
            except OSError:
                continue
            if len(data) > 2_000_000:
                continue
            s = cst.Source(f, data)
            errs = s.error_nodes()
            top = [c for c in s.root.children if c.is_named]
            bad_top = [c for c in top if c.has_error]
            err_lines = set()
            for e in errs:
                err_lines |= set(range(e.start_point[0] + 1, e.end_point[0] + 2))
            rows.append({"repo": os.path.basename(d.rstrip("/")), "path": p, "lines": data.count(b"\n") + 1,
                         "error_nodes": len(errs), "error_lines": len(err_lines), "top_statements": len(top),
                         "top_statements_with_error": len(bad_top)})
    jl = os.path.join(os.path.dirname(os.path.abspath(__file__)), "julia_parse_check.jl")
    r = subprocess.run([a.julia, "--startup-file=no", jl], input="\n".join(x["path"] for x in rows), capture_output=True,
                       text=True, env=dict(os.environ, JULIA_DEPOT_PATH=os.environ.get("JULIA_DEPOT_PATH", "/tmp/jd")))
    verdict = {}
    for line in r.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2:
            verdict[parts[1]] = parts[0]
    for x in rows:
        x["julia"] = verdict.get(x["path"], "unknown")
    n = len(rows)
    ts_fail = [x for x in rows if x["error_nodes"]]
    valid = [x for x in rows if x["julia"] == "ok"]
    grammar_fail = [x for x in valid if x["error_nodes"]]
    summary = {
        "repos": len({x["repo"] for x in rows}), "files": n, "lines": sum(x["lines"] for x in rows),
        "files_julia_ok": len(valid), "files_julia_error": sum(1 for x in rows if x["julia"] == "error"),
        "files_treesitter_error": len(ts_fail), "files_treesitter_error_on_valid_julia": len(grammar_fail),
        "share_valid_files_with_treesitter_error": round(len(grammar_fail) / max(1, len(valid)), 4),
        "error_nodes_on_valid_files": sum(x["error_nodes"] for x in grammar_fail),
        "error_lines_on_valid_files": sum(x["error_lines"] for x in grammar_fail),
        "share_lines_in_error_on_valid_files": round(sum(x["error_lines"] for x in grammar_fail) / max(1, sum(x["lines"] for x in valid)), 5),
        "top_statements_on_valid_files": sum(x["top_statements"] for x in valid),
        "top_statements_with_error_on_valid_files": sum(x["top_statements_with_error"] for x in valid),
        "repos_with_any_grammar_failure": len({x["repo"] for x in grammar_fail}),
    }
    with open(a.out, "w") as f:
        json.dump({"summary": summary, "files_with_errors": [x for x in rows if x["error_nodes"]]}, f, indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
