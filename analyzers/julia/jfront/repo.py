"""Run the syntax front end over a checkout: file discovery, include graph, submodules, level filter.

Reads the checkout only; writes nothing inside it; runs no project code; needs no network.
"""
import json
import os
import re
import time

from .syntax import analyse_file, FRONT_END
from .table import JTable

LEVELS = ["P0", "P1", "P2", "P3", "F"]
RANK = {l: i for i, l in enumerate(LEVELS)}
SKIP_DIRS = {".git", ".svn", ".hg", "node_modules", ".julia"}


def find_files(repo):
    out = []
    for dp, dns, fns in os.walk(repo, followlinks=False):
        dns[:] = sorted(d for d in dns if d not in SKIP_DIRS and not os.path.islink(os.path.join(dp, d)))
        for fn in sorted(fns):
            if fn.endswith(".jl"):
                full = os.path.join(dp, fn)
                if os.path.islink(full):
                    continue
                out.append(os.path.relpath(full, repo).replace(os.sep, "/"))
    return out


def submodule_paths(repo):
    p = os.path.join(repo, ".gitmodules")
    if not os.path.exists(p):
        return []
    out = []
    with open(p, errors="replace") as f:
        for line in f:
            m = re.match(r"\s*path\s*=\s*(.+?)\s*$", line)
            if m:
                out.append(m.group(1).strip("/"))
    return out


INCLUDE_RE = re.compile(rb'^\s*include\(\s*"([^"]+)"\s*\)', re.M)


def include_graph(repo, files):
    """included path -> [including paths], from lexical `include("...")` lines (relative to the includer)."""
    fset = set(files)
    inc = {}
    for f in files:
        try:
            data = open(os.path.join(repo, f), "rb").read()
        except OSError:
            continue
        for m in INCLUDE_RE.finditer(data):
            target = os.path.normpath(os.path.join(os.path.dirname(f), m.group(1).decode("utf-8", "replace"))).replace(os.sep, "/")
            if target in fset:
                inc.setdefault(target, []).append(f)
    return inc


def level_filter(obj, inherited, level):
    """The engine's level filter (ir.md section 3), applied when writing a single-level facts file."""
    if isinstance(obj, dict):
        lv = obj.get("lvl", inherited)
        if lv is not None and RANK[lv] > RANK[level]:
            return None
        out = {}
        for k, v in obj.items():
            fv = level_filter(v, lv, level)
            if fv is None and isinstance(v, dict):
                continue
            out[k] = fv
        return out
    if isinstance(obj, list):
        res = []
        for x in obj:
            fx = level_filter(x, inherited, level)
            if fx is None and isinstance(x, dict):
                continue
            res.append(fx)
        return res
    return obj


def run_repo(repo, out_path, level, max_file_bytes=2_000_000):
    """Write the facts file for `repo` at `level` (P1 or P2). Returns statistics."""
    table = JTable()
    files = find_files(repo)
    subs = submodule_paths(repo)
    inc = include_graph(repo, files)
    stats = {"files_seen": len(files), "files_analysed": 0, "files_failed": 0, "files_with_parse_errors": 0,
             "error_nodes": 0, "sites": 0, "failures": [], "parse_error_files": []}
    t0 = time.time()
    with open(out_path, "w") as out:
        out.write(json.dumps({"fact": "run", "ir_version": "1", "front_end": FRONT_END, "language": "julia",
                              "level": level}) + "\n")
        for k, f in enumerate(files):
            full = os.path.join(repo, f)
            try:
                if os.path.getsize(full) > max_file_bytes:
                    stats["files_failed"] += 1
                    stats["failures"].append({"path": f, "error": "file larger than limit"})
                    continue
                data = open(full, "rb").read()
                facts, fa = analyse_file(f, data, table, k, any(f == s or f.startswith(s + "/") for s in subs),
                                         inc.get(f, []))
            except Exception as e:  # noqa: BLE001 - failures are data
                stats["files_failed"] += 1
                stats["failures"].append({"path": f, "error": f"{type(e).__name__}: {e}"[:300]})
                continue
            stats["files_analysed"] += 1
            if fa.stats["error_nodes"]:
                stats["files_with_parse_errors"] += 1
                stats["error_nodes"] += fa.stats["error_nodes"]
                stats["parse_error_files"].append({"path": f, "error_nodes": fa.stats["error_nodes"],
                                                   "lines": sorted({e.start_point[0] + 1 for e in fa.src.error_nodes()})[:20]})
            for fact in facts:
                ff = level_filter(fact, fact.get("lvl", "P0"), level)
                if ff is None:
                    continue
                if ff.get("fact") == "site":
                    stats["sites"] += 1
                out.write(json.dumps(ff, ensure_ascii=False) + "\n")
    stats["seconds"] = round(time.time() - t0, 3)
    return stats
