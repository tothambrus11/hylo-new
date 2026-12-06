#!/usr/bin/env python3
"""Draw the site samples for double labelling (sampling/design.md 7.2) and write
labelling task files.

Sample A (proxy-detected sites; precision and the confusion matrix):
  population  site records of the syntax-tree proxy rung (P1) in the given records files,
              in primary scope (design.md 5.1: vendored and generated files excluded; test
              code included, its role recorded); --include-vendored keeps everything
  strata      repository x proxy-predicted needed class c in {single, multipass,
              bidirectional, random, unknown} (validate.needed_class); build status is a
              repository property and is recorded with every site
  allocation  k sites per repository (default 10; all if fewer), spread equally over the
              classes present, capped at the class size with the surplus re-spread, any
              remainder to the classes with most sites
  selection   smallest PRN u = sha256("{seed}|siteA|{language}|{url}|{site_id}") / 2^256
              within each repository x class cell
  probability pi_{j|i} = k_ic / M_ic; pi_j = pi_i * pi_{j|i}; weight 1 / pi_j, with pi_i from
              the repository sample files (sampling/pilot-sample/*.csv)

Sample B (random code regions; recall), only with --checkouts: r = 3 in-scope non-blank
lines per repository by smallest PRN sha256("{seed}|siteB|{language}|{url}|{path}:{line}");
the labelling unit is the enclosing function from --function-spans, else the aligned
50-line block containing the line; inclusion probability 1 - C(L_i - len_f, 3) / C(L_i, 3).

Outputs in --out-dir:
  manifest_A.csv / manifest_B.csv  every drawn unit with strata, PRN and probabilities
                                    (for the analyst; never shown to labellers)
  tasks.jsonl                       one task per drawn unit in a seeded random order: file,
                                    line, anchor (sample A) or line range (sample B) and a
                                    label skeleton; no analyzer field values, no predicted
                                    class, no build status (design.md 7.2 "Labelling protocol")
  draw.json                         parameters, counts and warnings

Usage:
  python3 -I analyzers/common/sample_sites.py --records P1/*.jsonl --sample sampling/pilot-sample/rust.csv
      --build-status build.csv --out-dir DIR [--seed D3-pilot-2026-12-06] [--k 10]
      [--checkouts checkouts.csv] [--function-spans spans.jsonl] [--sample-b] [--r 3]
"""
import argparse
import csv
import hashlib
import json
import math
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import validate as V  # noqa: E402
import metrics as M   # noqa: E402

PILOT_SEED = "D3-pilot-2026-12-06"
VENDOR_SEGMENTS = {"vendor", "third_party", "third-party", "thirdparty", "external", "extern", "deps",
                   "node_modules", "Pods", "Carthage"}          # codebook R-CTX-VENDOR (path part)
GEN_DIRS = {"build", "target", ".build", "out"}                  # codebook R-CTX-GEN (path part)


def prn(s):
    return int(hashlib.sha256(s.encode("utf-8")).hexdigest(), 16) / 2 ** 256


def allocate(counts, k, class_order=V.CLASSES):
    """Equal allocation of k over the classes present, capped by class size; surplus re-spread
    equally; a remainder smaller than the number of open classes goes to the classes with the
    most sites (ties: class order). Returns {class: k_c}."""
    present = [c for c in class_order if counts.get(c, 0) > 0] + \
              sorted(c for c in counts if c not in class_order and counts[c] > 0)
    alloc = {c: 0 for c in present}
    remaining = min(k, sum(counts[c] for c in present))
    active = list(present)
    while remaining > 0 and active:
        share = remaining // len(active)
        if share == 0:
            rank = sorted(active, key=lambda c: (-counts[c], present.index(c)))
            for c in rank[:remaining]:
                alloc[c] += 1
            remaining = 0
            break
        for c in active:
            give = min(share, counts[c] - alloc[c])
            alloc[c] += give
            remaining -= give
        active = [c for c in active if alloc[c] < counts[c]]
    return alloc


def in_primary_scope(rec):
    ctx = rec.get("context") or {}
    return not ctx.get("vendored") and not ctx.get("generated")


def byte_offset(text_bytes_lines, line, col):
    """0-based byte offset of (line, col) given the list of line byte lengths incl. LF."""
    return sum(text_bytes_lines[:line - 1]) + (col - 1)


def _line_lengths(path):
    try:
        with open(path, "rb") as f:
            return [len(x) for x in f.read().split(b"\n")]
    except OSError:
        return None


def draw_sample_a(records, weights, build, seed, k, checkouts=None, include_vendored=False, warnings=None):
    warnings = warnings if warnings is not None else []
    by_repo = defaultdict(list)
    for r in records:
        if r.get("record_type") != "site":
            continue
        if not include_vendored and not in_primary_scope(r):
            continue
        by_repo[r.get("repo")].append(r)
    drawn = []
    cache = {}
    for repo in sorted(by_repo, key=str):
        recs = by_repo[repo]
        lang = recs[0].get("language")
        url = M.canonical_repo(repo)
        info = weights.get(url)
        if info is None:
            warnings.append(f"{repo}: no inclusion probability in the sample files; pi_i left empty")
        cells = defaultdict(list)
        for r in recs:
            a = r.get("anchor") or {}
            an = r.get("analyzer") or {}
            pver = f"{an.get('name')}@{an.get('version')}"
            off = None
            if checkouts and repo in checkouts:
                p = os.path.join(checkouts[repo], a.get("path", ""))
                if p not in cache:
                    cache[p] = _line_lengths(p)
                if cache[p] is not None and a.get("line"):
                    off = byte_offset(cache[p], a["line"], a.get("col") or 1)
            if off is not None:
                site_id = f"{a.get('path')}:{off}:{pver}"
            else:
                site_id = f"{a.get('path')}:{a.get('line')}:{a.get('col')}:{a.get('ordinal', 0) or 0}:{pver}"
            c = V.needed_class(r)
            cells[c].append((prn(f"{seed}|siteA|{lang}|{url}|{site_id}"), site_id, r))
        alloc = allocate({c: len(v) for c, v in cells.items()}, k)
        for c, lst in cells.items():
            lst.sort(key=lambda x: x[0])
            kc = alloc.get(c, 0)
            for u, sid, r in lst[:kc]:
                pij = kc / len(lst)
                pi = info["pi"] if info else None
                drawn.append({"sample": "A", "repo": repo, "commit": r.get("commit"), "language": lang,
                              "site_id": sid, "anchor": r.get("anchor"), "function": r.get("function"),
                              "code_role": (r.get("context") or {}).get("code_role"),
                              "proxy_class": c, "build_status": build.get(url, "unknown"),
                              "stratum_repo": info["stratum"] if info else "",
                              "M_ic": len(lst), "k_ic": kc, "pi_i": pi, "pi_j_given_i": pij,
                              "pi_j": pi * pij if pi else None, "weight": 1 / (pi * pij) if pi else None,
                              "prn": u, "proxy": (r.get("analyzer") or {}).get("name"),
                              "proxy_level": (r.get("analyzer") or {}).get("level")})
    return drawn


def _in_scope_file(rel, lang):
    parts = rel.split("/")
    if any(p in VENDOR_SEGMENTS for p in parts[:-1]) or any(p in GEN_DIRS or p.startswith("cmake-build-")
                                                             for p in parts[:-1]):
        return False
    return rel.lower().endswith(V.LANG_EXT.get(lang, ()))


def comb(n, r):
    return math.comb(n, r) if n >= r >= 0 else 0


def draw_sample_b(repos, checkouts, weights, build, seed, r=3, spans=None, block=50, warnings=None):
    """repos: {repo: language}. spans: {(repo, path): [(start, end, name)]}."""
    warnings = warnings if warnings is not None else []
    drawn = []
    for repo in sorted(repos, key=str):
        lang = repos[repo]
        root = checkouts.get(repo)
        if not root:
            warnings.append(f"{repo}: no checkout; sample B skipped")
            continue
        url = M.canonical_repo(repo)
        lines = []   # (path, line)
        for dp, dns, fs in os.walk(root):
            dns[:] = sorted(d for d in dns if d != ".git")
            for f in sorted(fs):
                rel = os.path.relpath(os.path.join(dp, f), root).replace(os.sep, "/")
                if not _in_scope_file(rel, lang):
                    continue
                try:
                    with open(os.path.join(dp, f), encoding="utf-8", errors="replace") as fh:
                        for n, txt in enumerate(fh, 1):
                            if txt.strip():
                                lines.append((rel, n))
                except OSError:
                    continue
        L = len(lines)
        if L == 0:
            warnings.append(f"{repo}: no in-scope lines")
            continue
        nonblank = defaultdict(set)
        for p, n in lines:
            nonblank[p].add(n)
        ranked = sorted(lines, key=lambda x: prn(f"{seed}|siteB|{lang}|{url}|{x[0]}:{x[1]}"))[:r]
        units = {}
        for p, n in ranked:
            unit = None
            for s, e, name in (spans or {}).get((repo, p), []):
                if s <= n <= e and (unit is None or e - s < unit[1] - unit[0]):
                    unit = (s, e, name)
            if unit is None:
                s = ((n - 1) // block) * block + 1
                unit = (s, s + block - 1, None)
            key = (p, unit[0], unit[1])
            units.setdefault(key, {"name": unit[2], "drawn_lines": []})["drawn_lines"].append(n)
        info = weights.get(url)
        for (p, s, e), u in units.items():
            lenf = sum(1 for n in nonblank[p] if s <= n <= e)
            pin = 1 - comb(L - lenf, r) / comb(L, r) if L >= r else 1.0
            pi = info["pi"] if info else None
            drawn.append({"sample": "B", "repo": repo, "language": lang, "path": p, "start_line": s, "end_line": e,
                          "unit": "function" if u["name"] else f"{block}-line block", "function": u["name"],
                          "drawn_lines": sorted(u["drawn_lines"]), "len_f": lenf, "L_i": L,
                          "build_status": build.get(url, "unknown"), "pi_i": pi, "pi_f_given_i": pin,
                          "pi_f": pi * pin if pi else None, "weight": 1 / (pi * pin) if pi else None})
    return drawn


def make_tasks(drawn, seed, labeller_ids=("labeller-1", "labeller-2")):
    """Tasks hide every analyzer field value, the proxy class and the build status."""
    tasks = []
    for d in drawn:
        if d["sample"] == "A":
            key = f"{d['repo']}|{d['site_id']}"
        else:
            key = f"{d['repo']}|{d['path']}:{d['start_line']}-{d['end_line']}"
        tid = "T" + hashlib.sha256(f"{seed}|task|{key}".encode()).hexdigest()[:12]
        d["task_id"] = tid
        t = {"task_id": tid, "sample": d["sample"], "repo": d["repo"], "commit": d.get("commit"),
             "language": d["language"]}
        if d["sample"] == "A":
            a = d["anchor"] or {}
            t.update({"path": a.get("path"), "line": a.get("line"),
                      "anchor": {k: a[k] for k in ("path", "line", "col", "token", "ordinal") if k in a},
                      "instruction": "Label the site whose anchor token is at this position (labelling-guide.md "
                                     "section 3). If there is no site there, answer with a NOSITE label.",
                      "label_skeleton": {"schema_version": "0", "record_type": "site",
                                         "anchor": {k: a[k] for k in ("path", "line", "col", "ordinal") if k in a},
                                         "repo": d["repo"], "commit": d.get("commit"), "language": d["language"],
                                         "analyzer": {"name": "<labeller id>", "version": "codebook-v0",
                                                      "level": "L"}}})
        else:
            t.update({"path": d["path"], "start_line": d["start_line"], "end_line": d["end_line"],
                      "instruction": "Mark every traversal site whose anchor token lies in this line range "
                                     "(labelling-guide.md section 3, sample B)."})
        tasks.append(t)
    tasks.sort(key=lambda t: prn(f"{seed}|order|{t['task_id']}"))
    return tasks


MANIFEST_A = ["task_id", "repo", "commit", "language", "site_id", "path", "line", "col", "ordinal", "token",
              "function", "code_role", "proxy", "proxy_level", "proxy_class", "build_status", "stratum_repo",
              "M_ic", "k_ic", "pi_i", "pi_j_given_i", "pi_j", "weight", "prn"]
MANIFEST_B = ["task_id", "repo", "language", "path", "start_line", "end_line", "unit", "function", "drawn_lines",
              "len_f", "L_i", "build_status", "pi_i", "pi_f_given_i", "pi_f", "weight"]


def write_manifest(path, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for d in rows:
            row = dict(d)
            a = d.get("anchor") or {}
            for k in ("path", "line", "col", "ordinal", "token"):
                if k in a:
                    row[k] = a[k]
            if "drawn_lines" in row:
                row["drawn_lines"] = ";".join(map(str, row["drawn_lines"]))
            w.writerow(row)


def _read_map(path, key="repo", val="dir"):
    with open(path, newline="", encoding="utf-8") as f:
        return {r[key]: r[val] for r in csv.DictReader(f)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--records", nargs="+", required=True, help="P1 (syntax-tree proxy) records files")
    ap.add_argument("--sample", nargs="+", required=True, help="sampling/pilot-sample/*.csv (pi_i)")
    ap.add_argument("--build-status", help="CSV repo,build_status (BUILD-OK / BUILD-FAIL)")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--seed", default=PILOT_SEED)
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--include-vendored", action="store_true")
    ap.add_argument("--checkouts", help="CSV repo,dir: checkouts (byte offsets for site ids; sample B)")
    ap.add_argument("--sample-b", action="store_true")
    ap.add_argument("--r", type=int, default=3)
    ap.add_argument("--function-spans", help="JSONL {repo,path,start,end,name} from an analyzer")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    warnings = []
    recs = []
    for p in a.records:
        recs += V.load_records(p)
    weights = M.load_sample_weights(a.sample)
    build = {}
    if a.build_status:
        build = {M.canonical_repo(k): v for k, v in _read_map(a.build_status, "repo", "build_status").items()}
    else:
        warnings.append("no --build-status: every repository recorded as build_status unknown")
    checkouts = _read_map(a.checkouts) if a.checkouts else None
    A = draw_sample_a(recs, weights, build, a.seed, a.k, checkouts, a.include_vendored, warnings)
    B = []
    if a.sample_b:
        if not checkouts:
            ap.error("--sample-b needs --checkouts")
        spans = defaultdict(list)
        if a.function_spans:
            for s in V.load_records(a.function_spans):
                spans[(s["repo"], s["path"])].append((s["start"], s["end"], s.get("name") or "function"))
        repos = {r.get("repo"): r.get("language") for r in recs if r.get("record_type") == "site"}
        B = draw_sample_b(repos, checkouts, weights, build, a.seed, a.r, spans, warnings=warnings)
    tasks = make_tasks(A + B, a.seed)
    write_manifest(os.path.join(a.out_dir, "manifest_A.csv"), A, MANIFEST_A)
    if a.sample_b:
        write_manifest(os.path.join(a.out_dir, "manifest_B.csv"), B, MANIFEST_B)
    with open(os.path.join(a.out_dir, "tasks.jsonl"), "w", encoding="utf-8") as f:
        for t in tasks:
            f.write(json.dumps(t) + "\n")
    cls = defaultdict(int)
    for d in A:
        cls[d["proxy_class"]] += 1
    info = {"seed": a.seed, "k": a.k, "r": a.r, "records_files": a.records, "sample_files": a.sample,
            "sample_A": len(A), "sample_B": len(B), "sample_A_by_class": dict(cls),
            "repos_A": len({d["repo"] for d in A}), "warnings": warnings}
    with open(os.path.join(a.out_dir, "draw.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, indent=1)
    print(json.dumps({k: v for k, v in info.items() if k != "warnings"}), file=sys.stderr)
    for w in warnings:
        print("warning:", w, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
