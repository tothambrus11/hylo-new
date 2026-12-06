"""Synthetic populations, samples and label directories with known parameters, for the tests of
run_main.py and interim_check.py. Nothing here reads real labels.

A population is a set of strata of repositories; each repository has a region frame whose regions
hold true sites drawn from known parameters (a repository share p_i of traversal sites above
single, class mix, kinds and source classes), and noisy proxy counts that define the region
strata R, T, A, N exactly as build_regions.stratum_of does. Samples are drawn with the frozen
region tool (sample_regions.draw_repo / run) so that the manifests have the real layout.
"""
import csv
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AN = os.path.dirname(HERE)
MS = os.path.dirname(AN)
ROOT = os.path.dirname(MS)
for _p in (os.path.join(ROOT, "analyzers", "common"), os.path.join(MS, "tools"), MS, AN):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import toolkit as K  # noqa: E402
import sample_regions as SR  # noqa: E402

COMMIT = "c" * 40
BASE = {"passes": "single", "direction": "forward", "access": "sequential", "size": "finite", "position": "none",
        "stability": "none", "mutation": [], "element": "value", "order": "none"}
UNIT_COLS = ["language", "unit_key", "slug", "commit", "stratum", "frame_domain", "tier", "takeall", "supplementary",
             "check_stratum", "pilot_overlap", "ok_number", "full_arm", "N_h", "Nhat_h_elig", "se_Nhat_h", "n_h_planned",
             "n_h_realised", "pi_i", "w_i", "pi_full_i", "L_i", "D_i", "stratum_rank", "facts_partial",
             "files_analysed_P1", "files_seen_P1"]


def poisson(rng, lam):
    L, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= L:
            return k
        k += 1


def label(repo, path, line, col=5, fam="loop", needed="single", role="src", status="site",
          sclass="contiguous_growable", kind=None, labeller="lab-1", lang="rust", sort=False):
    req = dict(BASE)
    if needed == "multipass":
        req["passes"] = "multi"
    elif needed == "bidirectional":
        req["direction"] = "double_ended"
    elif needed == "random":
        req["access"] = "random"
    elif needed == "unknown":
        req["access"] = "unknown"
    kind = kind or {"library": "call", "loop": "foreach_loop", "access": "access", "recursion": "recursion"}[fam]
    if fam == "access":
        stages = [{"op": "index_read", "form": "terminal", "args": {"k": "variable"}}]
    elif fam == "library":
        stages = [{"op": "sort" if sort else "fold", "form": "in_place" if sort else "terminal"}]
    else:
        stages = [{"op": "for_each", "form": "terminal"}]
    r = {"schema_version": "2", "record_type": "site", "site_status": status,
         "anchor": {"path": path, "line": line, "col": col, "ordinal": 0}, "repo": repo, "commit": COMMIT,
         "language": lang, "analyzer": {"name": labeller, "version": "codebook-v2", "level": "L"}, "function": "f",
         "kind": kind, "kind_family": fam, "stages": stages,
         "sources": [{"id": "s0", "role": "input", "expr": "v", "structure": {"class": sclass}, "required": req}],
         "consumption": {"mode": "loop" if fam == "loop" else "scalar", "into": None}, "early_exit": "none",
         "mutation": "none", "execution": "sequential", "escapes": False, "retraversal_with": [],
         "context": {"code_role": role, "macro": "none", "vendored": False, "generated": False},
         "confidence": "high"}
    if status == "undetermined":
        r["status_basis"] = "external_type"
        r["status_checked"] = ["declaration", "repository", "uses", "tables"]
    if fam == "access":
        r["access_class"] = "computed_index"
    return r


# ----------------------------------------------------------------------------- population
DEFAULT_STRATA = (("A|T1", 40, 10, False), ("A|T2", 400, 25, False), ("TA", 12, 12, True))


def make_population(seed=1, strata=DEFAULT_STRATA, p_mean=None, lang="rust", empty_share=0.05,
                    line_ranges_share=0.1):
    """{repo: {"stratum", "takeall", "N_h", "n_h", "p", "L", "D", "regions": [frame regions with
    "sites": [site dicts]]}}. p_i ~ clipped normal around the stratum mean; empty_share of the
    repositories hold no traversal site at all."""
    rng = random.Random(seed)
    p_mean = p_mean or {"A|T1": 0.55, "A|T2": 0.35, "TA": 0.45}
    pop = {}
    for h, N, n, ta in strata:
        for k in range(N):
            repo = f"https://example.org/{h.replace('|', '-').lower()}/r{k}"
            p = min(0.95, max(0.03, rng.gauss(p_mean.get(h, 0.4), 0.15)))
            empty = rng.random() < empty_share
            regions = []
            line = 1
            for j in range(rng.randint(4, 24)):
                path = f"{'tests' if rng.random() < 0.15 else 'src'}/m{j % 5}.rs"
                kind_r = "function"
                start, end = line, line + rng.randint(5, 40)
                ranges = [[start, end]]
                if rng.random() < line_ranges_share:
                    mid = (start + end) // 2
                    ranges = [[start, mid - 2], [mid + 2, end]] if mid - 2 > start and mid + 2 < end else ranges
                    kind_r = "block"
                line = end + 3
                typ = rng.random()
                lam = 0.0 if empty else (2.2 if typ < 0.25 else (1.2 if typ < 0.6 else 0.25))
                role = "test" if path.startswith("tests") else "src"
                sites = []
                for _ in range(poisson(rng, lam)):
                    above = rng.random() < p
                    u = rng.random()
                    needed = ("single" if not above else ("random" if u < 0.55 else ("multipass" if u < 0.9 else
                                                                                       "bidirectional")))
                    if rng.random() < 0.03:
                        needed = "unknown"
                    v = rng.random()
                    sclass = "contiguous_growable" if v < 0.7 else ("hash_map" if v < 0.9 else "linked_list")
                    fam = "loop" if rng.random() < 0.6 else "library"
                    kind = None
                    if fam == "loop" and rng.random() < 0.4:
                        kind = "index_loop"
                    status = "undetermined" if rng.random() < 0.06 else "site"
                    sites.append({"fam": fam, "needed": needed, "role": role, "status": status, "sclass": sclass,
                                  "kind": kind, "sort": fam == "library" and rng.random() < 0.1})
                for _ in range(poisson(rng, 0.0 if empty else 0.6)):
                    sites.append({"fam": "access", "needed": "random", "role": role, "status": "site",
                                  "sclass": "contiguous_growable", "kind": None, "sort": False})
                lines = [x for a, b in ranges for x in range(a, b + 1)]
                for s, ln in zip(sites, rng.sample(lines, min(len(lines), len(sites)))):
                    s["line"] = ln
                sites = [s for s in sites if "line" in s]
                trav = [s for s in sites if s["fam"] != "access"]
                p_trav = max(0, len(trav) + (1 if rng.random() < 0.15 else 0) - (1 if trav and rng.random() < 0.2 else 0))
                rare = sum(1 for s in trav if s["needed"] in ("multipass", "bidirectional"))
                p_rare = min(p_trav, rare if rng.random() < 0.8 else 0)
                p_above = min(p_trav, sum(1 for s in trav if s["needed"] in ("multipass", "bidirectional", "random")))
                p_access = sum(1 for s in sites if s["fam"] == "access")
                st = "R" if p_rare else ("T" if p_trav else ("A" if p_access else "N"))
                regions.append({"region_id": f"{path}:{start}-{end}", "path": path, "kind": kind_r, "start": start,
                                "end": end, "ranges": ranges, "code_lines": end - start + 1, "stratum": st,
                                "p_trav": p_trav, "p_above": p_above, "p_rare": p_rare, "p_access": p_access,
                                "p_undetermined": 0, "sites": sites})
            pop[repo] = {"stratum": h, "takeall": ta, "N_h": N, "n_h": n, "p": p, "L": rng.randint(500, 50000),
                         "D": (rng.randint(100, 5000) if ta else 0), "regions": regions}
    return pop


def truth(pop, num, den=lambda s: s["fam"] != "access", scope=("src",), weighting="repo"):
    """Finite-population value of a share over determined sites in the scope."""
    a = b = 0.0
    for u in pop.values():
        Y = N = 0
        for r in u["regions"]:
            for s in r["sites"]:
                if s["status"] == "site" and s["role"] in scope and den(s):
                    N += 1
                    Y += bool(num(s))
        if weighting == "site":
            a += Y
            b += N
        elif N > 0:
            a += Y / N
            b += 1
    return a / b


def sample_units(pop, rng):
    by = {}
    for repo, u in pop.items():
        by.setdefault(u["stratum"], []).append(repo)
    out = {}
    for h, ids in by.items():
        n = pop[ids[0]]["n_h"]
        for repo in sorted(rng.sample(sorted(ids), n)):
            out[repo] = pop[repo]
    return out


def units_rows(sample, lang="rust"):
    rows = []
    for k, (repo, u) in enumerate(sorted(sample.items())):
        N, n = u["N_h"], u["n_h"]
        rows.append({"language": lang, "unit_key": repo, "slug": K.slug_of(repo), "commit": COMMIT,
                     "stratum": u["stratum"], "frame_domain": u["stratum"].split("|")[0],
                     "tier": u["stratum"].split("|")[1] if "|" in u["stratum"] else "",
                     "takeall": int(u["takeall"]), "supplementary": int(u.get("supplementary", 0)),
                     "check_stratum": int(u.get("check", 0)), "pilot_overlap": int(u.get("pilot_overlap", 0)),
                     "ok_number": k + 1, "full_arm": k % 2, "N_h": N, "Nhat_h_elig": f"{N:.3f}", "se_Nhat_h": 0,
                     "n_h_planned": n, "n_h_realised": n, "pi_i": n / N, "w_i": N / n, "pi_full_i": "",
                     "L_i": u["L"], "D_i": u["D"], "stratum_rank": k + 1,
                     "facts_partial": int(u.get("facts_partial", 0)), "files_analysed_P1": 1, "files_seen_P1": 1})
    return rows


def write_units(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=UNIT_COLS)
        w.writeheader()
        for r in rows:
            w.writerow(r)


def write_units_md(path, lang, strata_alt):
    """strata_alt: {stratum: (N, n, Nhat_alt)}: the table columns run_main reads."""
    L = ["# synthetic units", "", f"## {lang}", "",
         "| stratum | role | N_h | planned n_h | listed | walked | outcomes | realised n_h | Nhat_h (elig.) | SE | "
         "Nhat if unreachable were eligible | w_i | arm |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for h, (N, n, alt) in strata_alt.items():
        L.append(f"| {h.replace('|', chr(92) + '|')} | primary | {N:,} | {n} | {n} | {n} | OK {n} | {n} | {N:.1f} | 0 | "
                 f"{alt:.1f} | {N / n:.2f} | 0 |")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


# ----------------------------------------------------------------------------- in-memory draw
def draw_regions_inmemory(sample, seed, lang="rust", whole=False):
    """Region draw with the frozen tool's per-repository rule (or every region with pi = 1 when
    whole); returns run_main-style region dicts (single-labelled, labels = truth)."""
    import run_main as RM
    tv = RM.class_vectors(lang)
    out = []
    for repo, u in sample.items():
        if whole:
            regs = [dict(r, draw_stratum=SR.draw_stratum(r["stratum"]), pi_r_given_i=1.0) for r in u["regions"]]
        else:
            regs, M, m = SR.draw_repo({"regions": u["regions"]}, repo, lang, seed)
        for r in regs:
            recs = [label(repo, r["path"], s["line"], fam=s["fam"], needed=s["needed"], role=s["role"],
                          status=s["status"], sclass=s["sclass"], kind=s["kind"], sort=s["sort"]) for s in r["sites"]]
            out.append({"region_key": f"{repo}|{r['region_id']}", "repo": repo, "g": r["draw_stratum"],
                        "pi_given": r["pi_r_given_i"], "pi": r["pi_r_given_i"],
                        "x": [1.0, float(r["p_trav"]), float(r["p_above"])], "double": False, "source": "copy1",
                        "status": "labelled" if recs else "nosite", "records": recs, "copy1": recs,
                        "feats": [RM.features(x, tv) for x in recs]})
    return out


def units_dict(sample, lang="rust"):
    import run_main as RM
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "u.csv")
        write_units(p, units_rows(sample, lang))
        units, _ = RM.load_units(p, None, lang)
    return units


# ----------------------------------------------------------------------------- label directories
def flip(needed, rng, err):
    if rng.random() >= err:
        return needed
    return "single" if needed != "single" else "random"


def write_labels_root(root, sample, lang="rust", seed="SYN-SEED", batch_size=20, double_share=0.25,
                      err=0.0, err_seed=5, missing_tasks=0, write_reference=True, gap_labels=True):
    """Manifests and batches through sample_regions.run, then labels.jsonl / answers.jsonl per batch
    (copy 1 and copy 2 with independent label error `err` on the needed class; the adjudicated
    reference = truth). `missing_tasks` copy-1 tasks get no answer (an unfinished labeller). With
    gap_labels a decoy label is written on a skipped line of every line_ranges region (it belongs
    to another region and must not be counted)."""
    rng = random.Random(err_seed)
    repos = {repo: {"repo": repo, "commit": COMMIT, "stratum": u["stratum"], "pi_i": u["n_h"] / u["N_h"],
                    "w_i": u["N_h"] / u["n_h"], "frame_domain": "", "build_status": "", "full_arm": "", "N_h": "",
                    "n_h": "", "L_i": "", "D_i": "", "takeall": "", "slug": ""} for repo, u in sample.items()}
    frames = [{"repo": repo, "commit": COMMIT, "regions": [{k: v for k, v in r.items() if k != "sites"}
                                                            for r in u["regions"]], "span_source": "facts"}
              for repo, u in sample.items()]
    res, drawn, tasks, batch = SR.run(lang, repos, frames, seed, root, batch_size, double_share)
    truth_by = {f"{repo}|{r['region_id']}": r for repo, u in sample.items() for r in u["regions"]}
    regions, task_rows = K.load_manifest(os.path.join(root, "_manifests", lang))
    per_batch = {}
    ref_labels, ref_answers = [], []
    skip = {t["task_id"] for t in [t for t in task_rows if t["copy"] == 1][:missing_tasks]}
    for t in task_rows:
        reg = regions[t["region_key"]]
        tr = truth_by[t["region_key"]]
        lab = f"lab-{t['batch']}"
        recs = []
        for s in tr["sites"]:
            recs.append(label(reg["repo"], reg["path"], s["line"], fam=s["fam"],
                              needed=flip(s["needed"], rng, err) if s["fam"] != "access" else s["needed"],
                              role=s["role"], status=s["status"], sclass=s["sclass"], kind=s["kind"], labeller=lab,
                              lang=lang, sort=s["sort"]))
        if gap_labels and len(reg["ranges"]) > 1:
            gap = reg["ranges"][0][1] + 1
            recs.append(label(reg["repo"], reg["path"], gap, col=1, fam="loop", needed="random", labeller=lab, lang=lang))
        b = per_batch.setdefault(t["batch"], {"labels": [], "answers": []})
        if t["task_id"] in skip:
            continue
        b["labels"] += recs
        n_site = sum(1 for s in tr["sites"] if s["status"] == "site")
        b["answers"].append({"task_id": t["task_id"], "status": "labelled" if tr["sites"] else "nosite",
                             "sites": n_site, "undetermined": len(tr["sites"]) - n_site, "minutes": 3})
        if t["copy"] == 1 and reg["double"]:
            rr = [label(reg["repo"], reg["path"], s["line"], fam=s["fam"], needed=s["needed"], role=s["role"],
                        status=s["status"], sclass=s["sclass"], kind=s["kind"], labeller="adjudicated", lang=lang,
                        sort=s["sort"]) for s in tr["sites"]]
            ref_labels += rr
            ref_answers.append({"region_key": t["region_key"], "task_id": t["task_id"],
                                "status": "labelled" if rr else "nosite", "labels": len(rr)})
    for b, v in per_batch.items():
        K.write_jsonl(os.path.join(root, lang, b, "labels.jsonl"), v["labels"])
        K.write_jsonl(os.path.join(root, lang, b, "answers.jsonl"), v["answers"])
    ref_dir = os.path.join(root, "_adjudication", lang, "reference")
    if write_reference:
        K.write_jsonl(os.path.join(ref_dir, "labels.jsonl"), ref_labels)
        K.write_jsonl(os.path.join(ref_dir, "answers.jsonl"), ref_answers)
    return {"draw": res, "reference": ref_dir if write_reference else None, "regions": regions, "tasks": task_rows}


def write_dataset(d, seed=3, lang="rust", strata=DEFAULT_STRATA, **kw):
    """A complete synthetic analysis input under d: population sample, units CSV and table, labels."""
    os.makedirs(d, exist_ok=True)
    pop = make_population(seed, strata=strata, lang=lang)
    sample = sample_units(pop, random.Random(seed))
    units_csv, units_md = os.path.join(d, "units.csv"), os.path.join(d, "units.md")
    write_units(units_csv, units_rows(sample, lang))
    write_units_md(units_md, lang, {h: (N, n, N * 1.2 if not ta else N) for h, N, n, ta in strata})
    root = os.path.join(d, "labels")
    info = write_labels_root(root, sample, lang=lang, **kw)
    info.update(pop=pop, sample=sample, units_csv=units_csv, units_md=units_md, root=root)
    return info


def dump_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f)
