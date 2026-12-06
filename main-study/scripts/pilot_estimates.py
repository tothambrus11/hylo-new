"""Exploratory pilot estimates against the adjudicated reference (main-study/pilot-estimates.md).

Population estimates use sample B (random 50-line regions, D-015): every reference site in a
sampled region, weights 1/(pi_i * pi_r|i). Sample A (proxy-detected P1 sites) estimates the
same quantities for the population of P1-detected sites only; it is shown beside B to say what
the proxy-stratified part adds (D-019).

Run: python3 -I main-study/scripts/pilot_estimates.py  (writes main-study/out/pilot_estimates.json
and main-study/out/pilot_estimates_tables.md)
"""
import json
import math
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from analysis import estimators as E  # noqa: E402

WEIGHTINGS = ["repo", "loc", "dep", "site"]
ABOVE_SINGLE = ("multipass", "bidirectional", "random")
STRUCTS = ["contiguous_growable", "fixed_array", "slice_view", "string", "integer_range", "hash_map", "hash_set",
           "sorted_map", "sorted_set", "multidim_array", "lazy_adaptor", "generator", "io", "deque", "linked_list",
           "bit_array", "heap", "insertion_ordered_map", "insertion_ordered_set", "user_defined", "unknown"]
SUBKINDS = ["constant_index", "computed_index", "slice", "size_query", "structural", "other"]
THIN_REPOS, THIN_SITES = 10, 30


def provided_map(lang):
    t = json.load(open(os.path.join(C.ROOT, "spec", "tables", f"{lang}.json")))
    out = {}
    for row in t.get("types", []):
        c = row.get("class")
        if c and c not in out and row.get("std") and isinstance(row.get("provided"), dict):
            out[c] = row["provided"]
    return out


def prov_class(vec):
    if not vec:
        return None
    acc, d, p = vec.get("access"), vec.get("direction"), vec.get("passes")
    if acc in ("random", "contiguous"):
        return "random"
    if d in ("reverse_only", "double_ended", "reverse_step"):
        return "bidirectional"
    if p in ("restartable", "multi"):
        return "multipass"
    if p == "single":
        return "single"
    return None


RANK = {"single": 0, "multipass": 1, "bidirectional": 2, "random": 3}


def build_design(d, eligible_only=True):
    repos = {}
    for k, u in d["units"].items():
        if eligible_only and not u["eligible"]:
            continue
        repos[k] = {"stratum": u["stratum"], "w": u["w_i"], "L": u["L"], "D": u["D"], "N_h": u["N_h"],
                    "frame_domain": u["frame_domain"], "tier": u["tier"], "build": u["build"],
                    "domain_prov": u["domain_prov"], "certainty": False}
    # realised n_h among eligible units is what the variance uses (ineligibles not replaced, D-012)
    return repos


def regions_for(d, repos, ypred, npred):
    out = []
    for r in d["regions"]:
        if r["repo"] not in repos:
            continue
        y = sum(1 for s in r["sites"] if npred(s) and ypred(s))
        n = sum(1 for s in r["sites"] if npred(s))
        out.append({"repo": r["repo"], "pi": r["pi_r"], "y": y, "n": n, "g": "_"})
    return out


def a_regions(d, repos, ypred, npred):
    out = []
    for t in d["a_tasks"]:
        if t["repo"] not in repos:
            continue
        s = t["site"] if t["status"] == "site" else None
        n = 1 if (s and npred(s)) else 0
        y = 1 if (s and npred(s) and ypred(s)) else 0
        out.append({"repo": t["repo"], "pi": t["pi_j_given_i"], "y": y, "n": n, "g": t["proxy_class"]})
    return out


def cell(repos, regs, weighting):
    res = E.share(repos, regs, weighting)
    if res.get("n_used", 0) == 0 or res["est"] != res["est"]:
        return {"est": None, "se": None, "lo": None, "hi": None, "n_repos": 0, "n_sites": 0, "n_y": 0, "thin": True}
    lo, hi = E.ci(res)
    if weighting == "dep":
        used = [i for i in repos if repos[i]["D"] and repos[i]["D"] > 0]
    else:
        used = list(repos)
    n_sites = sum(r["n"] for r in regs if r["repo"] in used)
    n_y = sum(r["y"] for r in regs if r["repo"] in used)
    return {"est": res["est"], "se": res["se"], "lo": lo, "hi": hi, "n_repos": res["n_used"],
            "n_sites": n_sites, "n_y": n_y, "thin": res["n_used"] < THIN_REPOS or n_sites < THIN_SITES}


def run_lang(lang, boot=500):
    d = C.load_language(lang)
    repos = build_design(d)
    pm = provided_map(lang)
    trav = lambda s: s["traversal"]  # noqa: E731
    acc = lambda s: s["family"] == "access"  # noqa: E731
    out = {"lang": lang, "n_repos_eligible": len(repos)}
    allsites = [s for r in d["regions"] if r["repo"] in repos for s in r["sites"]]
    out["counts"] = {
        "regions": sum(1 for r in d["regions"] if r["repo"] in repos),
        "repos_with_regions": len({r["repo"] for r in d["regions"] if r["repo"] in repos}),
        "sites": len(allsites), "traversal": sum(1 for s in allsites if s["traversal"]),
        "access": sum(1 for s in allsites if s["family"] == "access"),
        "regions_with_traversal": sum(1 for r in d["regions"] if r["repo"] in repos and any(s["traversal"] for s in r["sites"])),
        "repos_with_traversal": len({r["repo"] for r in d["regions"] if r["repo"] in repos and any(s["traversal"] for s in r["sites"])}),
        "class_counts": dict(Counter(s["cls"] for s in allsites if s["traversal"])),
        "kind_counts": dict(Counter(s["kind"] for s in allsites if s["traversal"])),
    }
    tabs = {}

    def add(name, ypred, npred, sample="B"):
        regs = regions_for(d, repos, ypred, npred) if sample == "B" else a_regions(d, repos, ypred, npred)
        tabs[name] = {w: cell(repos, regs, w) for w in WEIGHTINGS}

    # primary outcome
    add("primary: needed class above single (traversal)", lambda s: s["cls"] in ABOVE_SINGLE, trav)
    for c in C.CLASSES:
        add(f"class={c} (traversal)", lambda s, c=c: s["cls"] == c, trav)
    for ax in C.CORE_AXES:
        for v in C.ORDERS[ax][1:] + ["unknown"]:
            add(f"{ax}={v} (traversal)", lambda s, ax=ax, v=v: s["axes"].get(ax) == v, trav)
    for k in SUBKINDS:
        add(f"access subkind={k}", lambda s, k=k: s["subkind"] == k, acc)
    for c in C.CLASSES[:4]:
        add(f"access class={c}", lambda s, c=c: s["cls"] == c, acc)
    add("index loops needing only a forward pass", lambda s: s["cls"] == "single",
        lambda s: s["traversal"] and s["kind"] == "index_loop")
    add("foreach loops needing only a forward pass", lambda s: s["cls"] == "single",
        lambda s: s["traversal"] and s["kind"] == "foreach_loop")
    for c in STRUCTS:
        add(f"structure={c} (traversal)", lambda s, c=c: s["struct"] == c, trav)
    known = lambda s: s["traversal"] and s["struct"] in pm and prov_class(pm[s["struct"]]) and s["cls"] in RANK  # noqa: E731
    add("gap: provided class above needed class (traversal, class known)",
        lambda s: RANK[prov_class(pm[s["struct"]])] > RANK[s["cls"]], known)
    add("gap: random access provided, sequential needed (traversal, class known)",
        lambda s: pm[s["struct"]].get("access") in ("random", "contiguous") and s["axes"]["access"] == "sequential", known)
    add("gap: required above provided on some core axis (traversal, class known)",
        lambda s: any(_above(s["axes"].get(ax), pm[s["struct"]].get(ax), ax) for ax in ("passes", "direction", "access", "size", "position")), known)
    # sample A (proxy-detected population)
    add("A: needed class above single (traversal, P1-detected population)", lambda s: s["cls"] in ABOVE_SINGLE, trav, "A")
    for c in C.CLASSES[:4]:
        add(f"A: class={c} (traversal)", lambda s, c=c: s["cls"] == c, trav, "A")
    add("A: traversal share of true sites", lambda s: s["traversal"], lambda s: True, "A")
    out["tables"] = tabs
    # cross-tab of provided class x needed class (counts, unweighted, B)
    xt = Counter()
    for s in allsites:
        if known(s):
            xt[(prov_class(pm[s["struct"]]), s["cls"])] += 1
    out["gap_crosstab_counts"] = {f"{a}->{b}": v for (a, b), v in sorted(xt.items())}
    out["struct_known_share"] = (sum(1 for s in allsites if known(s)) / max(1, out["counts"]["traversal"]))
    # bootstrap check of the primary outcome
    regs = regions_for(d, repos, lambda s: s["cls"] in ABOVE_SINGLE, trav)
    out["primary_bootstrap"] = {w: E.bootstrap(repos, regs, w, B=boot, seed=f"pilot-{lang}-{w}") for w in WEIGHTINGS
                                if tabs["primary: needed class above single (traversal)"][w]["est"] is not None}
    # model-assisted (GREG) variant of the primary outcome, auxiliaries from the P1 records of
    # every pilot 50-line block (region frame of region_frame.py): x = [1, P1 traversal, P1 above single]
    try:
        import gzip as _gz
        Xtot, bx = {}, {}
        for k, u in d["units"].items():
            if k not in repos:
                continue
            pth = os.path.join(C.WORK, "regions", lang, u["slug"] + ".json.gz")
            if not os.path.exists(pth):
                continue
            fr = json.load(_gz.open(pth, "rt"))
            Xtot[k] = [float(len(fr["blocks50"])), float(sum(b["p_trav"] for b in fr["blocks50"])),
                       float(sum(b["p_above"] for b in fr["blocks50"]))]
            for b in fr["blocks50"]:
                bx[(k, b["path"], b["start"])] = [1.0, float(b["p_trav"]), float(b["p_above"])]
        gregs = []
        for r in d["regions"]:
            if r["repo"] not in repos:
                continue
            x = bx.get((r["repo"], r["path"], r["start"]), [1.0, 0.0, 0.0])
            gregs.append({"repo": r["repo"], "pi": r["pi_r"], "x": x,
                          "y": sum(1 for s in r["sites"] if s["traversal"] and s["cls"] in ABOVE_SINGLE),
                          "n": sum(1 for s in r["sites"] if s["traversal"])})
        out["primary_greg"] = {}
        for w in WEIGHTINGS:
            g = E.share_greg(repos, gregs, Xtot, w)
            if g.get("n_used"):
                out["primary_greg"][w] = {"est": g["est"], "se": g["se"], "n_repos": g["n_used"]}
    except Exception as ex:  # noqa: BLE001
        out["primary_greg"] = {"error": str(ex)}
    # A sample sizes per class
    out["A_class_counts"] = dict(Counter(t["site"]["cls"] for t in d["a_tasks"] if t["repo"] in repos and t["site"] and t["site"]["traversal"]))
    # sites per test/src
    out["code_role_counts"] = dict(Counter(s["code_role"] for s in allsites if s["traversal"]))
    out["escape_share_traversal"] = (sum(1 for s in allsites if s["traversal"] and s["escapes"] is True) / max(1, out["counts"]["traversal"]))
    return out


def _above(req, prov, ax):
    o = C.ORDERS[ax]
    if req not in o or prov not in o:
        return False
    return o.index(req) > o.index(prov)


def fmt(c, pct=True):
    if c["est"] is None:
        return "–"
    s = f"{c['est']:.2f} [{c['lo']:.2f}, {c['hi']:.2f}] ({c['n_y']}/{c['n_sites']}; {c['n_repos']}r)"
    return ("*" + s + "*") if c["thin"] else s


def write_tables(results, path):
    L = []
    for res in results:
        lang = res["lang"]
        L.append(f"\n## {lang}\n")
        c = res["counts"]
        L.append(f"Eligible repositories {res['n_repos_eligible']}; sample-B regions {c['regions']} in "
                 f"{c['repos_with_regions']} repositories; reference sites {c['sites']} (traversal {c['traversal']}, "
                 f"access {c['access']}); regions with a traversal site {c['regions_with_traversal']}; repositories "
                 f"with a traversal site in their regions {c['repos_with_traversal']}. Structure class known for "
                 f"{res['struct_known_share']:.2f} of traversal sites.\n")
        L.append("| quantity | per repository | per line of code | per dependents | pooled per site |")
        L.append("|---|---|---|---|---|")
        for name, row in res["tables"].items():
            if all(row[w]["est"] is None or (row[w]["n_y"] == 0 and not name.startswith("primary")) for w in WEIGHTINGS):
                continue
            L.append(f"| {name} | " + " | ".join(fmt(row[w]) for w in WEIGHTINGS) + " |")
        pb = res.get("primary_bootstrap", {})
        if pb:
            L.append("\nPrimary outcome, Rao-Wu bootstrap (B = 500) check: " + "; ".join(
                f"{w} se {v['se']:.3f} [{v['lo']:.2f}, {v['hi']:.2f}]" for w, v in pb.items()))
        pg = res.get("primary_greg", {})
        if pg and "error" not in pg:
            L.append("\nPrimary outcome, model-assisted (GREG, auxiliaries 1, P1 traversal and P1 above-single counts per block): " + "; ".join(
                f"{w} {v['est']:.2f} (se {v['se']:.3f}, {v['n_repos']}r)" for w, v in pg.items()))
        L.append(f"\nProvided class -> needed class (traversal, unweighted counts): {res['gap_crosstab_counts']}")
        L.append(f"\nSample-A traversal sites by class (unweighted): {res['A_class_counts']}; sample-B: {c['class_counts']}")
    with open(path, "w") as f:
        f.write("\n".join(L) + "\n")


def main():
    results = [run_lang(l) for l in C.LANGS]
    C.dump("pilot_estimates.json", results)
    write_tables(results, os.path.join(C.OUT, "pilot_estimates_tables.md"))
    for r in results:
        p = r["tables"]["primary: needed class above single (traversal)"]
        print(r["lang"], {w: (round(p[w]["est"], 3) if p[w]["est"] is not None else None, p[w]["n_repos"]) for w in WEIGHTINGS})


if __name__ == "__main__":
    main()
