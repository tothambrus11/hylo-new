#!/usr/bin/env python3
"""Region sample of one language (sampling-plan.md sections 5, 7 and 9) and labelling task files.

  python3 -I main-study/tools/sample_regions.py --lang rust --repos repos.csv
          --regions DIR_or_FILES... [--seed MAIN-2026-12-06] [--out-root main-study/labels]
          [--batch-size 50] [--double-share 0.25]

Inputs
  --regions  region frames written by build_regions.py (one JSON per repository, .json or
             .json.gz; a directory is searched for them).
  --repos    one row per labelled repository: `repo` (or `unit_key` / `repository_url`: the
             canonical key used in every PRN), `commit` (or `head_sha`; required: a task always
             carries its commit), `stratum`, `pi_i` (or `w_i`), and optionally `frame_domain`,
             `build_status`, `full_arm` (or `full_arm_provisional`), `N_h`, `n_h`, `L_i`, `D_i`,
             `takeall`. main-study/sample/<language>-*.csv rows can be given directly.

Draw (per repository, strata of the frame: R, T and Q = A u N)
  slots      one region from each of R, T, Q; a slot of an empty stratum goes to T then Q (for
             R), to Q then R (for T), to T then R (for Q: an assumption, the plan does not say);
             a stratum receives a moved slot only while it has undrawn regions; a repository
             with three regions or fewer is labelled whole
  selection  the m_g regions with the smallest prn(S, language, f"{repo}|{region_id}", "region")
  probability pi_r|i = m_g / M_g; pi_r = pi_i * pi_r|i; site weight w_i / pi_r|i
  doubles    the round(0.25 n) regions of the language with the smallest
             prn(S, language, f"{repo}|{region_id}", "double") are labelled twice (D-024)
Tasks and batches
  A task shows only: task_id (opaque), repo, commit, path, start_line, end_line, and for a block
  whose lines skip a function region, line_ranges. No analyzer value, stratum, probability or
  build status. Tasks (first copies of every region plus second copies of the doubles) are put
  in a seeded random order (prn of the task id, salt "batch") and cut into batches of about
  --batch-size; the two copies of a doubled region are always in different batches (at least
  two batches when there is a double).
Outputs
  <out-root>/<language>/<batch>/tasks.jsonl         one directory per labeller batch
  <out-root>/_manifests/<language>/regions.csv      every drawn region: strata, M_g, m_g, PRNs,
                                                    probabilities, double flag, task ids, batches
  <out-root>/_manifests/<language>/tasks.csv        task -> region, copy, batch
  <out-root>/_manifests/<language>/frame_totals.csv per repository: regions and proxy totals of
                                                    the whole frame (auxiliaries of share_greg)
  <out-root>/_manifests/<language>/draw.json        parameters, counts, batch pairs that share a
                                                    region (they must go to different labellers)
"""
import argparse
import glob
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import toolkit as K  # noqa: E402

DRAW_STRATA = ("R", "T", "Q")
FALLBACK = {"R": ("R", "T", "Q"), "T": ("T", "Q", "R"), "Q": ("Q", "T", "R")}


def draw_stratum(region_stratum):
    return "Q" if region_stratum in ("A", "N") else region_stratum


def allocate_slots(M):
    """M: {R, T, Q: number of regions}. Returns m: regions to draw per stratum (sampling-plan 5)."""
    if sum(M.values()) <= 3:
        return dict(M)
    m = {g: 0 for g in DRAW_STRATA}
    for g in DRAW_STRATA:
        for h in FALLBACK[g]:
            if m[h] < M.get(h, 0):
                m[h] += 1
                break
    return m


def draw_repo(frame, repo, lang, seed):
    """Drawn regions of one repository with their within-repository probabilities."""
    by = defaultdict(list)
    for r in frame["regions"]:
        by[draw_stratum(r["stratum"])].append(r)
    M = {g: len(by[g]) for g in DRAW_STRATA}
    m = allocate_slots(M)
    out = []
    for g in DRAW_STRATA:
        if not m[g]:
            continue
        ranked = sorted(by[g], key=lambda r: (K.prn(seed, lang, f"{repo}|{r['region_id']}", "region"), r["region_id"]))
        for r in ranked[:m[g]]:
            out.append(dict(r, draw_stratum=g, M_g=M[g], m_g=m[g], pi_r_given_i=m[g] / M[g],
                            prn_region=K.prn(seed, lang, f"{repo}|{r['region_id']}", "region")))
    return out, M, m


def repo_key(row):
    return row.get("repo") or row.get("unit_key") or row.get("repository_url")


def load_repos(paths):
    out = {}
    for p in paths:
        for row in K.read_csv(p):
            k = repo_key(row)
            if not k:
                continue
            pi = K.fnum(row.get("pi_i"))
            w = K.fnum(row.get("w_i"))
            if pi is None and w:
                pi = 1 / w
            out[k] = {"repo": k, "commit": row.get("commit") or row.get("head_sha") or "",
                      "stratum": row.get("stratum", ""), "pi_i": pi, "w_i": (1 / pi) if pi else None,
                      "frame_domain": row.get("frame_domain", ""), "build_status": row.get("build_status", ""),
                      "full_arm": row.get("full_arm", row.get("full_arm_provisional", "")),
                      "N_h": row.get("N_h", ""), "n_h": row.get("n_h", ""), "L_i": row.get("L_i", ""),
                      "D_i": row.get("D_i", ""), "takeall": row.get("takeall", ""), "slug": row.get("slug", "")}
    return out


def load_frames(paths):
    files = []
    for p in paths:
        if os.path.isdir(p):
            files += sorted(glob.glob(os.path.join(p, "*.json")) + glob.glob(os.path.join(p, "*.json.gz")))
        else:
            files.append(p)
    return [K.read_json(f) for f in files]


def make_batches(tasks, lang, seed, size, pairs):
    """tasks: [task dicts with task_id, region_key]; pairs: region keys labelled twice.
    Returns {task_id: batch index}."""
    order = sorted(tasks, key=lambda t: (K.prn(seed, lang, t["task_id"], "batch"), t["task_id"]))
    n = len(order)
    nb = max(1, int(n / size + 0.5)) if size else 1
    if pairs and nb < 2:
        nb = 2
    nb = min(nb, n) if n else 1
    bounds = [round(i * n / nb) for i in range(nb + 1)]
    batch = {}
    for b in range(nb):
        for t in order[bounds[b]:bounds[b + 1]]:
            batch[t["task_id"]] = b
    # the two copies of a doubled region go to different batches
    by_region = defaultdict(list)
    for t in order:
        by_region[t["region_key"]].append(t["task_id"])

    def conflicts(tid, b):
        rk = next(t["region_key"] for t in order if t["task_id"] == tid)
        return any(batch[o] == b for o in by_region[rk] if o != tid)
    for rk in sorted(pairs):
        t1, t2 = by_region[rk][:2]
        if batch[t1] != batch[t2]:
            continue
        b0 = batch[t2]
        moved = False
        for step in range(1, nb):
            b = (b0 + step) % nb
            for o in [t["task_id"] for t in order if batch[t["task_id"]] == b]:
                if o in (t1, t2) or conflicts(o, b0) or conflicts(t2, b):
                    continue
                batch[o], batch[t2] = b0, b
                moved = True
                break
            if moved:
                break
        if not moved:
            raise RuntimeError(f"cannot separate the copies of region {rk}")
    return batch, nb


def run(lang, repos, frames, seed=K.MAIN_SEED, out_root=None, batch_size=50, double_share=0.25):
    drawn, frame_rows, warnings = [], [], []
    for fr in sorted(frames, key=lambda f: f["repo"]):
        repo = fr["repo"]
        info = repos.get(repo)
        if info is None:
            warnings.append(f"frame of {repo} has no row in --repos: not drawn")
            continue
        if not info["commit"]:
            raise SystemExit(f"{repo}: no commit in --repos (every task must carry its commit)")
        if fr.get("commit") and fr["commit"] != info["commit"]:
            warnings.append(f"{repo}: frame built at commit {fr['commit']}, --repos says {info['commit']}")
        regs, M, m = draw_repo(fr, repo, lang, seed)
        sc = Counter(r["stratum"] for r in fr["regions"])
        frame_rows.append({"repo": repo, "regions": len(fr["regions"]), "M_R": M["R"], "M_T": M["T"], "M_Q": M["Q"],
                           "M_A": sc.get("A", 0), "M_N": sc.get("N", 0), "m_R": m["R"], "m_T": m["T"], "m_Q": m["Q"],
                           "p_trav_total": sum(r.get("p_trav", 0) for r in fr["regions"]),
                           "p_above_total": sum(r.get("p_above", 0) for r in fr["regions"]),
                           "span_source": fr.get("span_source"), "labelled_whole": int(sum(M.values()) <= 3)})
        for r in regs:
            pi_i = info["pi_i"]
            drawn.append(dict(r, language=lang, repo=repo, commit=info["commit"], stratum=info["stratum"],
                              region_stratum=r["stratum"], pi_i=pi_i, w_i=info["w_i"],
                              pi_r=(pi_i * r["pi_r_given_i"]) if pi_i else None,
                              site_weight=(info["w_i"] / r["pi_r_given_i"]) if info["w_i"] else None,
                              frame_domain=info["frame_domain"], build_status=info["build_status"],
                              full_arm=info["full_arm"], span_source=fr.get("span_source")))
    for r in repos:
        if r not in {f["repo"] for f in frames}:
            warnings.append(f"{r}: no region frame given")
    # doubles (D-024)
    n = len(drawn)
    k = int(double_share * n + 0.5)
    for r in drawn:
        r["region_key"] = f"{r['repo']}|{r['region_id']}"
        r["prn_double"] = K.prn(seed, lang, r["region_key"], "double")
    ranked = sorted(drawn, key=lambda r: (r["prn_double"], r["region_key"]))
    dbl = {r["region_key"] for r in ranked[:k]}
    tasks = []
    for r in drawn:
        r["double"] = int(r["region_key"] in dbl)
        r["pi_double_given_r"] = (k / n) if n else None
        r["task_ids"] = []
        for copy in ((1, 2) if r["double"] else (1,)):
            tid = K.opaque_id(seed, "task", lang, r["region_key"], copy)
            r["task_ids"].append(tid)
            t = {"task_id": tid, "repo": r["repo"], "commit": r["commit"], "path": r["path"],
                 "start_line": r["start"], "end_line": r["end"]}
            if len(r["ranges"]) > 1:
                t["line_ranges"] = r["ranges"]
            tasks.append({"task": t, "task_id": tid, "region_key": r["region_key"], "copy": copy})
    batch, nb = make_batches(tasks, lang, seed, batch_size, dbl)
    names = {b: f"b{b + 1:03d}" for b in range(nb)}
    per_batch = defaultdict(list)
    for t in sorted(tasks, key=lambda t: (K.prn(seed, lang, t["task_id"], "batch"), t["task_id"])):
        per_batch[batch[t["task_id"]]].append(t)
    for r in drawn:
        r["batches"] = [names[batch[t]] for t in r["task_ids"]]
    pairs = sorted({tuple(sorted(r["batches"])) for r in drawn if r["double"]})
    res = {"language": lang, "seed": seed, "repositories": len(frame_rows), "regions": n, "doubles": k,
           "tasks": len(tasks), "batches": {names[b]: len(v) for b, v in per_batch.items()},
           "batch_pairs_sharing_a_region": [list(p) for p in pairs],
           "draw_strata": dict(Counter(r["draw_stratum"] for r in drawn)),
           "region_strata": dict(Counter(r["region_stratum"] for r in drawn)),
           "span_sources": dict(Counter(f["span_source"] for f in frame_rows)),
           "parameters": {"batch_size": batch_size, "double_share": double_share,
                          "prn": "sha256(f'{seed}|{salt}|{language}|{key}')/2^256; region key "
                                 "'{repo}|{region_id}' salt region; double salt double; batch order salt batch "
                                 "with key task_id"},
           "warnings": warnings}
    if out_root:
        for b, lst in per_batch.items():
            K.write_jsonl(os.path.join(out_root, lang, names[b], "tasks.jsonl"), [t["task"] for t in lst])
        md = os.path.join(out_root, "_manifests", lang)
        cols = ["language", "repo", "commit", "stratum", "pi_i", "w_i", "frame_domain", "build_status", "full_arm",
                "region_id", "region_key", "path", "kind", "start", "end", "ranges", "code_lines", "region_stratum",
                "draw_stratum", "M_g", "m_g", "pi_r_given_i", "pi_r", "site_weight", "prn_region", "double",
                "prn_double", "pi_double_given_r", "task_ids", "batches", "p_trav", "p_above", "p_rare", "p_access",
                "p_undetermined", "span_source"]
        K.write_csv(os.path.join(md, "regions.csv"), drawn, cols)
        K.write_csv(os.path.join(md, "tasks.csv"),
                    [{"task_id": t["task_id"], "region_key": t["region_key"], "copy": t["copy"],
                      "batch": names[batch[t["task_id"]]]} for t in tasks],
                    ["task_id", "region_key", "copy", "batch"])
        K.write_csv(os.path.join(md, "frame_totals.csv"), frame_rows,
                    ["repo", "regions", "M_R", "M_T", "M_Q", "M_A", "M_N", "m_R", "m_T", "m_Q", "p_trav_total",
                     "p_above_total", "span_source", "labelled_whole"])
        K.write_json(os.path.join(md, "draw.json"), res)
    return res, drawn, tasks, batch


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--lang", required=True, choices=K.LANGS)
    ap.add_argument("--repos", nargs="+", required=True)
    ap.add_argument("--regions", nargs="+", required=True)
    ap.add_argument("--seed", default=K.MAIN_SEED)
    ap.add_argument("--out-root", default=os.path.join(K.MS, "labels"))
    ap.add_argument("--batch-size", type=int, default=50)
    ap.add_argument("--double-share", type=float, default=0.25)
    a = ap.parse_args(argv)
    res, _, _, _ = run(a.lang, load_repos(a.repos), load_frames(a.regions), a.seed, a.out_root, a.batch_size,
                       a.double_share)
    print(f"{a.lang}: {res['regions']} regions in {res['repositories']} repositories, {res['doubles']} doubled, "
          f"{res['tasks']} tasks in {len(res['batches'])} batches", file=sys.stderr)
    for w in res["warnings"]:
        print("WARNING " + w, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
