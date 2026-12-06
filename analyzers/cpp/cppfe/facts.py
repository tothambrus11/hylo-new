"""Produce a site-facts file (ir.md) for a repository at one level."""
import json
import os
import sys
import time

from . import NAME, VERSION
from .repo import list_files, submodule_paths, in_submodule, include_graph
from .syntax import Extractor, file_fact


def read_file(repo, rel):
    with open(os.path.join(repo, rel), "rb") as f:
        return f.read()


def extract(repo, level, sem=None, files=None, only=None, log=None, max_file_bytes=2_000_000, time_budget=None):
    """Return (facts list, stats). `sem` is a semantic oracle for P3/F (else None).

    only: optional set of relative paths to analyse (F: files reached by a translation unit).
    """
    t0 = time.time()
    files = files if files is not None else list_files(repo)
    subs = submodule_paths(repo)
    cache = {}

    def rd(rel):
        if rel not in cache:
            cache[rel] = read_file(repo, rel)
        return cache[rel]

    included_by, _ = include_graph(repo, files, rd)
    facts = [{"fact": "run", "ir_version": "1", "front_end": {"name": f"{NAME}-{level.lower()}", "version": VERSION},
              "language": "cpp", "level": level}]
    stats = {"files_seen": len(files), "files_analysed": 0, "files_failed": 0, "files_skipped": 0, "sites": 0,
             "site_errors": 0, "errors": []}
    used = set()
    stats["budget_exhausted"] = False
    for rel in files:
        if time_budget is not None and time.time() - t0 > time_budget:
            stats["budget_exhausted"] = True
            stats["files_skipped"] += 1
            continue
        if only is not None and rel not in only:
            stats["files_skipped"] += 1
            continue
        data = rd(rel)
        if len(data) > max_file_bytes:
            stats["files_skipped"] += 1
            stats["errors"].append(f"{rel}: skipped, {len(data)} bytes")
            continue
        try:
            ff = file_fact(rel, data, included_by.get(rel), in_submodule(rel, subs))
            if sem is not None:
                br = sem.build_role(rel) if hasattr(sem, "build_role") else None
                if br:
                    ff["build_role"] = {"value": br, "lvl": level}
            ex = Extractor(rel, data, level, sem)
            site_facts = ex.run()
        except Exception as e:      # a file that cannot be processed is data, not a crash
            stats["files_failed"] += 1
            stats["errors"].append(f"{rel}: {type(e).__name__}: {e}")
            continue
        # ids must be unique within the facts file: prefix with a file number
        fno = len(used)
        used.add(rel)
        site_facts = _prefix_ids(site_facts, f"f{fno}.")
        facts.append(ff)
        facts.extend(site_facts)
        stats["files_analysed"] += 1
        stats["sites"] += len(site_facts)
        stats["site_errors"] += ex.stats["site_errors"]
        for e in ex.errors[:20]:
            stats["errors"].append(f"{rel}: {e}")
    stats["seconds"] = round(time.time() - t0, 3)
    return facts, stats


def _prefix_ids(facts, prefix):
    s = json.dumps(facts)
    import re
    s = re.sub(r'"(id|site|compared_with|in_loop_header)": "((?:M[A-Za-z0-9_]+_)?[LCR]\d+)"',
               lambda m: f'"{m.group(1)}": "{prefix}{m.group(2)}"', s)
    s = re.sub(r'"body_sites": \[([^\]]*)\]',
               lambda m: '"body_sites": [' + ", ".join(
                   f'"{prefix}{x.strip().strip(chr(34))}"' for x in m.group(1).split(",") if x.strip()) + "]", s)
    s = re.sub(r'"stage": "((?:M[A-Za-z0-9_]+_)?[LCR]\d+)"', lambda m: f'"stage": "{prefix}{m.group(1)}"', s)
    return json.loads(s)


def write(facts, path):
    with open(path, "w") as f:
        for x in facts:
            f.write(json.dumps(x, separators=(",", ":")) + "\n")


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="C++ site facts (P1/P2 syntax front end)")
    ap.add_argument("--level", choices=["P1", "P2"], required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    facts, stats = extract(a.repo, a.level)
    write(facts, a.out)
    json.dump({k: v for k, v in stats.items() if k != "errors"}, sys.stderr)
    return 0
