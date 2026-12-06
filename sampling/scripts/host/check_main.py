#!/usr/bin/env python3
"""URL check, provisional pin and (Swift) Apple-only import scan for main-study
sample files (main-study brief, 2026-12-06, item 4).

For every row with stratum_rank <= ceil(1.5 * n_h) (take-all strata, n_h = N_h: all
rows), `git ls-remote --symref <url> HEAD` (draw_sample.resolve); the HEAD SHA is the
provisional pin (`head_sha`, raw result in `url_check`); a failure sets outcome
`INEL-E10-precheck` (the walk replaces it). Results are cached in CACHE_JSON so that
re-drawn files reuse them.

Swift rows that resolve: depth-1, blob-less, sparse checkout of `*.swift` only, then
every Swift file is scanned for imports of Apple-only frameworks (regex of
swift_platform_probe.py), tracking `#if` / `#elseif` / `#else` / `#endif` nesting:
an import outside any `#if` block is unconditional; one inside a block is guarded
(e.g. `#if canImport(UIKit)`, `#if os(iOS)`), which compiles away on Linux.
Column x_apple_only_imports: `unconditional:<frameworks>`, `guarded-only:<frameworks>`,
`none`, or `not-scanned:<reason>` (left to the checkout step). Unconditional imports
mean macOS under D-009; guarded-only units are Linux candidates.

Usage: python3 -I check_main.py CACHE_JSON WORKDIR FILE.csv [FILE.csv ...]
"""
import concurrent.futures as cf
import csv
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from draw_sample import resolve  # noqa: E402
from swift_platform_probe import APPLE  # noqa: E402

IF_RE = re.compile(r"^\s*#\s*(if|elseif|else|endif)\b")
_lock = threading.Lock()


def scan_swift(url, work):
    d = os.path.join(work, re.sub(r"[^A-Za-z0-9]+", "_", url)[-80:])
    shutil.rmtree(d, ignore_errors=True)
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="/bin/true", GIT_LFS_SKIP_SMUDGE="1")
    try:
        r = subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse", url, d],
                           capture_output=True, text=True, timeout=300, env=env)
        if r.returncode != 0:
            return "not-scanned:clone-failed"
        r = subprocess.run(["git", "sparse-checkout", "set", "--no-cone", "*.swift"], cwd=d, capture_output=True,
                           text=True, timeout=900, env=env)
        if r.returncode != 0:
            return "not-scanned:sparse-checkout-failed"
    except subprocess.TimeoutExpired:
        shutil.rmtree(d, ignore_errors=True)
        return "not-scanned:timeout"
    unc, gua, nfiles = set(), set(), 0
    for root, dirs, files in os.walk(d):
        if ".git" in dirs:
            dirs.remove(".git")
        for fn in files:
            if not fn.endswith(".swift"):
                continue
            nfiles += 1
            depth = 0
            try:
                text = open(os.path.join(root, fn), encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            for line in text.splitlines():
                m = IF_RE.match(line)
                if m:
                    k = m.group(1)
                    if k == "if":
                        depth += 1
                    elif k == "endif":
                        depth = max(0, depth - 1)
                    continue
                for fw in APPLE.findall(line):
                    (gua if depth else unc).add(fw)
    shutil.rmtree(d, ignore_errors=True)
    if nfiles == 0:
        return "none(no-swift-files)"
    if unc:
        return "unconditional:" + ",".join(sorted(unc)) + (";guarded:" + ",".join(sorted(gua)) if gua else "")
    if gua:
        return "guarded-only:" + ",".join(sorted(gua))
    return "none"


def main():
    cache_p, work = sys.argv[1], sys.argv[2]
    files = sys.argv[3:]
    os.makedirs(work, exist_ok=True)
    cache = json.load(open(cache_p)) if os.path.exists(cache_p) else {}
    todo = []
    tables = {}
    for p in files:
        rows = list(csv.DictReader(open(p, newline="", encoding="utf-8")))
        tables[p] = rows
        for r in rows:
            n_h, rank = int(r["n_h"] or 0), int(r["stratum_rank"])
            limit = int(r["N_h"]) if r["stratum"].startswith("TA|") else math.ceil(1.5 * n_h)
            if rank <= limit:
                r["_check"] = True
                todo.append((r["unit_key"], r["language"]))

    def work_one(item):
        key, lang = item
        with _lock:
            c = cache.get(key)
        if c is None or ("ok" not in c):
            ok, detail = resolve({"unit_key": key})
            c = {"ok": bool(ok), "detail": detail}
        if lang == "swift" and c["ok"] and "apple" not in c:
            c["apple"] = scan_swift(key, work)
        with _lock:
            cache[key] = c
        return key

    uniq = list(dict.fromkeys(todo))
    with cf.ThreadPoolExecutor(8) as ex:
        for i, _ in enumerate(ex.map(work_one, uniq), 1):
            if i % 50 == 0:
                print(f"checked {i}/{len(uniq)}", file=sys.stderr, flush=True)
                json.dump(cache, open(cache_p, "w"))
    json.dump(cache, open(cache_p, "w"))
    for p, rows in tables.items():
        for r in rows:
            if not r.pop("_check", False):
                continue
            c = cache[r["unit_key"]]
            r["url_check"] = c["detail"]
            r["head_sha"] = c["detail"][5:] if c["detail"].startswith("head=") else ""
            if not c["ok"]:
                r["outcome"] = "INEL-E10-precheck"
            if r["language"] == "swift":
                r["x_apple_only_imports"] = c.get("apple", "not-scanned:url-failed")
        for r in rows:
            r.pop("_check", None)
            if r["language"] == "swift" and not r.get("x_apple_only_imports"):
                r["x_apple_only_imports"] = "not-scanned:beyond-1.5n_h(left to checkout step)"
        with open(p, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        bad = sum(1 for r in rows if r["outcome"] == "INEL-E10-precheck")
        print(f"{os.path.basename(p)}: {len(rows)} rows, E10 precheck {bad}", file=sys.stderr)


if __name__ == "__main__":
    main()
