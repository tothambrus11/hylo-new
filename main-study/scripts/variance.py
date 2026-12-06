"""Quantities that size the main study (main-study/variance.md).

Reads the pilot (adjudicated reference, manifests, units-status, answers) and the region frame
written by region_frame.py. Writes main-study/out/variance.json.
Run after region_frame.py: python3 -I main-study/scripts/variance.py
"""
import gzip
import json
import math
import os
import statistics as st
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import pilot_estimates as PE  # noqa: E402
from analysis import estimators as E  # noqa: E402
from analysis import design as DS  # noqa: E402

REGION_DIR = os.path.join(C.WORK, "regions")
ABOVE = ("multipass", "bidirectional", "random")

OUTCOMES = {
    "above_single": (lambda s: s["cls"] in ABOVE, lambda s: s["traversal"]),
    "multipass": (lambda s: s["cls"] == "multipass", lambda s: s["traversal"]),
    "random": (lambda s: s["cls"] == "random", lambda s: s["traversal"]),
    "bidirectional": (lambda s: s["cls"] == "bidirectional", lambda s: s["traversal"]),
    "index_loop_forward": (lambda s: s["cls"] == "single", lambda s: s["traversal"] and s["kind"] == "index_loop"),
    "struct_contiguous": (lambda s: s["struct"] == "contiguous_growable", lambda s: s["traversal"]),
    "access_constant_index": (lambda s: s["subkind"] == "constant_index", lambda s: s["family"] == "access"),
    "traversal_share_of_sites": (lambda s: s["traversal"], lambda s: True),
}


def load_frame(lang, slug):
    p = os.path.join(REGION_DIR, lang, slug + ".json.gz")
    if not os.path.exists(p):
        return None
    with gzip.open(p, "rt") as f:
        return json.load(f)


def pairwise_icc(groups_sites, ypred):
    """groups_sites: {repo: {region: [y,...]}}. Returns (p, rho_region, rho_repo, n_pairs) with
    each repository (for rho_repo) and each region (for rho_region) given equal pair weight."""
    ys = [y for g in groups_sites.values() for r in g.values() for y in r]
    if len(ys) < 3:
        return None
    p = sum(ys) / len(ys)
    s2 = p * (1 - p)
    if s2 == 0:
        return {"p": p, "rho_region": None, "rho_repo": None}
    num_r = den_r = 0.0
    num_b = den_b = 0.0
    for g in groups_sites.values():
        for r in g.values():
            n = len(r)
            if n >= 2:
                s = sum((a - p) * (b - p) for k, a in enumerate(r) for b in r[k + 1:])
                num_r += s / (n * (n - 1) / 2)
                den_r += 1
        regs = list(g.values())
        if len(regs) >= 2:
            s, cnt = 0.0, 0
            for k in range(len(regs)):
                for l in range(k + 1, len(regs)):
                    for a in regs[k]:
                        for b in regs[l]:
                            s += (a - p) * (b - p)
                            cnt += 1
            if cnt:
                num_b += s / cnt
                den_b += 1
    return {"p": p, "rho_region": (num_r / den_r / s2) if den_r else None, "n_regions_pairs": den_r,
            "rho_repo": (num_b / den_b / s2) if den_b else None, "n_repo_pairs": den_b}


def anova_icc(clusters):
    """One-way ANOVA ICC for a binary outcome, clusters = list of lists (unweighted)."""
    clusters = [c for c in clusters if c]
    k = len(clusters)
    N = sum(len(c) for c in clusters)
    if k < 2 or N <= k:
        return None
    gm = sum(sum(c) for c in clusters) / N
    ssb = sum(len(c) * (sum(c) / len(c) - gm) ** 2 for c in clusters)
    ssw = sum(sum((y - sum(c) / len(c)) ** 2 for y in c) for c in clusters)
    msb, msw = ssb / (k - 1), ssw / (N - k)
    m0 = (N - sum(len(c) ** 2 for c in clusters) / N) / (k - 1)
    den = msb + (m0 - 1) * msw
    return {"icc": (msb - msw) / den if den > 0 else None, "m0": m0, "k": k, "N": N}


def corr(xs, ys):
    n = len(xs)
    if n < 3:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    sy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if sx == 0 or sy == 0:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sx * sy)


def rank(v):
    o = sorted(range(len(v)), key=lambda k: v[k])
    r = [0.0] * len(v)
    i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
            j += 1
        for k in range(i, j + 1):
            r[o[k]] = (i + j) / 2
        i = j + 1
    return r


def spearman(xs, ys):
    return corr(rank(xs), rank(ys)) if len(xs) >= 3 else None


def q(xs, p):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    return xs[min(len(xs) - 1, int(p * (len(xs) - 1) + 0.5))]


def run_lang(lang):
    d = C.load_language(lang)
    units = d["units"]
    repos = PE.build_design(d)
    res = {"lang": lang}
    frames = {k: load_frame(lang, u["slug"]) for k, u in units.items() if u["eligible"]}
    # ---------------------------------------------------------------- eligibility and checkout
    el = Counter()
    for u in units.values():
        el[(u["frame_domain"], u["checkout"] or "?", u["eligibility"] or "?")] += 1
    res["eligibility"] = {"|".join(k): v for k, v in sorted(el.items())}
    byfd = defaultdict(lambda: [0, 0, 0])
    for u in units.values():
        b = byfd[u["frame_domain"]]
        b[0] += 1
        b[1] += u["checkout"] == "OK"
        b[2] += u["eligible"]
    res["eligibility_rates"] = {fd: {"processed": v[0], "checkout_ok": v[1], "eligible": v[2],
                                     "rate": v[2] / v[0]} for fd, v in byfd.items()}
    # ---------------------------------------------------------------- per-outcome variance pieces
    regs_by_repo = defaultdict(list)
    for r in d["regions"]:
        if r["repo"] in repos:
            regs_by_repo[r["repo"]].append(r)
    out_v = {}
    for name, (yp, npred) in OUTCOMES.items():
        groups = defaultdict(dict)
        for r in d["regions"]:
            if r["repo"] not in repos:
                continue
            ys = [1 if yp(s) else 0 for s in r["sites"] if npred(s)]
            if ys:
                groups[r["repo"]][r["task_id"]] = ys
        pw = pairwise_icc(groups, None)
        an = anova_icc([[y for rr in g.values() for y in rr] for g in groups.values()])
        anr = anova_icc([rr for g in groups.values() for rr in g.values()])
        # repository shares and within variance (HT, two regions)
        regs = PE.regions_for(d, repos, yp, npred)
        tot = E.repo_totals(repos, regs)
        ph, vw, nsites, strata = [], [], [], []
        for i, o in tot.items():
            if o["N"] > 0:
                p = o["Y"] / o["N"]
                ph.append(p)
                ns = sum(r["n"] for r in regs if r["repo"] == i)
                nsites.append(ns)
                vw.append(p * (1 - p) / ns if ns else 0.0)
                strata.append((repos[i]["frame_domain"], repos[i]["tier"], i))
        var_ph = st.pvariance(ph) if len(ph) >= 2 else None
        pbar_ = pw["p"] if pw else None
        rr = max(0.0, (pw or {}).get("rho_region") or 0.0)
        nreg_with = [len(g) for g in groups.values()]
        tbar = (sum(len(x) for g in groups.values() for x in g.values()) / max(1, sum(nreg_with))) if groups else 1.0
        Vw_pooled = (sum(pbar_ * (1 - pbar_) / n for n in nsites if n) / max(1, len(nsites)) * (1 + (tbar - 1) * rr)) if (pbar_ is not None and nsites) else None
        mean_vw = sum(vw) / len(vw) if vw else None
        Sb2_mom = max(0.0, var_ph - mean_vw) if var_ph is not None else None
        sig2 = pw["p"] * (1 - pw["p"]) if pw else None
        Sb2_pair = (pw["rho_repo"] * sig2) if (pw and pw.get("rho_repo") is not None) else None
        # by frame domain and tier (empirical variance of phat and mean binomial within var)
        grp = defaultdict(list)
        for (fd, tier, i), p, v in zip(strata, ph, vw):
            grp[("fd", fd)].append((p, v))
            grp[("tier", tier)].append((p, v))
            grp[("fd_tier", f"{fd}|{tier}")].append((p, v))
        by = {}
        for (kind, lev), lst in sorted(grp.items()):
            ps = [p for p, _ in lst]
            by[f"{kind}:{lev}"] = {"n": len(ps), "mean": sum(ps) / len(ps),
                                   "var_phat": st.pvariance(ps) if len(ps) >= 2 else None,
                                   "mean_within": sum(v for _, v in lst) / len(lst),
                                   "Sb2_mom": (max(0.0, st.pvariance(ps) - sum(v for _, v in lst) / len(lst)) if len(ps) >= 2 else None)}
        # design effects from the linearised variances
        deff = {}
        for w in ("repo", "loc", "site"):
            s = E.share(repos, regs, w)
            if s.get("n_used", 0) >= 2 and s["est"] == s["est"]:
                n_sites = sum(r["n"] for r in regs)
                p = s["est"]
                srs_sites = p * (1 - p) / n_sites if n_sites and 0 < p < 1 else None
                srs_repos = (st.pvariance(ph) / len(ph)) if len(ph) >= 2 else None
                used_w = [repos[i]["w"] * (PE.E._aval(repos[i], w) if w != "site" else 1.0) for i in tot if tot[i]["N"] > 0]
                deff[w] = {"est": p, "se": s["se"], "deff_vs_srs_sites": (s["var"] / srs_sites) if srs_sites else None,
                           "deff_vs_srs_repos": (s["var"] / srs_repos) if srs_repos else None,
                           "kish_weights": DS.kish_deff(used_w), "n_sites": n_sites, "n_repos": s["n_used"]}
        out_v[name] = {"pairwise": pw, "anova_repo": an, "anova_region": anr, "n_repos_with_sites": len(ph),
                       "var_phat": var_ph, "mean_within_binomial": mean_vw, "Vw_pooled": Vw_pooled,
                       "Sb2_split": (max(0.0, var_ph - Vw_pooled) if (var_ph is not None and Vw_pooled is not None) else None),
                       "share_repos_without_sites": 1 - len(ph) / max(1, len(repos)), "sites_per_region_with": tbar, "Sb2_mom": Sb2_mom, "Sb2_pairwise": Sb2_pair,
                       "mean_sites_per_repo": (sum(nsites) / len(nsites)) if nsites else None, "by": by, "deff": deff}
    res["outcomes"] = out_v
    # ---------------------------------------------------------------- sites per region
    rs = [r for r in d["regions"] if r["repo"] in repos]
    nt = [sum(1 for s in r["sites"] if s["traversal"]) for r in rs]
    na = [sum(1 for s in r["sites"] if s["family"] == "access") for r in rs]
    ln = [r["len"] for r in rs]
    res["sites_per_region"] = {
        "regions": len(rs), "mean_sites": sum(len(r["sites"]) for r in rs) / len(rs),
        "mean_traversal": sum(nt) / len(rs), "mean_access": sum(na) / len(rs),
        "share_no_traversal": sum(1 for x in nt if x == 0) / len(rs),
        "mean_nonblank_lines": sum(ln) / len(rs),
        "traversal_given_any": (sum(nt) / sum(1 for x in nt if x)) if any(nt) else None,
        "max_traversal": max(nt), "q90_traversal": q(nt, 0.9),
    }
    # weighted traversal density per 1,000 non-blank lines (HT within repo, per repository mean)
    dens = []
    for i, lst in regs_by_repo.items():
        Y = sum(sum(1 for s in r["sites"] if s["traversal"]) / r["pi_r"] for r in lst)
        L = lst[0]["L_i"]
        dens.append((repos[i]["w"], 1000 * Y / L if L else 0.0))
    res["traversal_per_kloc_repo_mean"] = sum(w * x for w, x in dens) / sum(w for w, _ in dens)
    # ---------------------------------------------------------------- proxy informativeness
    # (a) region level: pilot 50-line blocks with label counts and P1 counts
    rows = []
    for r in rs:
        fr = frames.get(r["repo"])
        if not fr:
            continue
        b = next((x for x in fr["blocks50"] if x["path"] == r["path"] and x["start"] == r["start"]), None)
        if b is None:
            b = {"p_trav": 0, "p_above": 0, "p_rare": 0, "p_access": 0, "stratum": "N"}
        rows.append({"repo": r["repo"], "pi_r": r["pi_r"], "stratum": b["stratum"], "p_trav": b["p_trav"],
                     "p_above": b["p_above"], "p_rare": b["p_rare"], "p_access": b["p_access"],
                     "l_trav": sum(1 for s in r["sites"] if s["traversal"]),
                     "l_above": sum(1 for s in r["sites"] if s["traversal"] and s["cls"] in ABOVE),
                     "l_rare": sum(1 for s in r["sites"] if s["traversal"] and s["cls"] in ("multipass", "bidirectional")),
                     "l_access": sum(1 for s in r["sites"] if s["family"] == "access"),
                     "l_sites": len(r["sites"])})
    res["proxy_region"] = {
        "n_regions": len(rows),
        "corr_trav": corr([x["p_trav"] for x in rows], [x["l_trav"] for x in rows]),
        "spearman_trav": spearman([x["p_trav"] for x in rows], [x["l_trav"] for x in rows]),
        "corr_above": corr([x["p_above"] for x in rows], [x["l_above"] for x in rows]),
        "spearman_above": spearman([x["p_above"] for x in rows], [x["l_above"] for x in rows]),
        "corr_rare": corr([x["p_rare"] for x in rows], [x["l_rare"] for x in rows]),
        "corr_all_sites": corr([x["p_trav"] + x["p_access"] for x in rows], [x["l_sites"] for x in rows]),
    }
    # stratum means and the variance reduction from proxy strata
    W = Counter()
    nrep = 0
    for k, fr in frames.items():
        if not fr or k not in repos:
            continue
        tot_b = len(fr["blocks50"]) or 1
        c = Counter(b["stratum"] for b in fr["blocks50"])
        for g in "RTAN":
            W[g] += c[g] / tot_b
        nrep += 1
    Wg = {g: W[g] / nrep for g in "RTAN"} if nrep else {}
    pbar = sum(x["l_above"] for x in rows) / max(1, sum(x["l_trav"] for x in rows))
    st_rows = defaultdict(list)
    for x in rows:
        st_rows[x["stratum"]].append(x)

    def svar(vals):
        return st.pvariance(vals) if len(vals) >= 2 else 0.0

    per = {}
    for g in "RTAN":
        lst = st_rows.get(g, [])
        dd = [x["l_above"] - pbar * x["l_trav"] for x in lst]
        per[g] = {"W": Wg.get(g), "n_sampled": len(lst),
                  "mean_l_trav": (sum(x["l_trav"] for x in lst) / len(lst)) if lst else None,
                  "mean_l_above": (sum(x["l_above"] for x in lst) / len(lst)) if lst else None,
                  "share_with_trav": (sum(1 for x in lst if x["l_trav"]) / len(lst)) if lst else None,
                  "S2_d": svar(dd) if lst else None, "S2_trav": svar([x["l_trav"] for x in lst]) if lst else None}
    alld = [x["l_above"] - pbar * x["l_trav"] for x in rows]
    S2 = svar(alld)
    S2t = svar([x["l_trav"] for x in rows])
    okg = [g for g in "RTAN" if per[g]["S2_d"] is not None and per[g]["W"]]
    vprop = sum(per[g]["W"] * per[g]["S2_d"] for g in okg)
    vney = sum(per[g]["W"] * math.sqrt(per[g]["S2_d"]) for g in okg) ** 2
    vprop_t = sum(per[g]["W"] * per[g]["S2_trav"] for g in okg)
    res["proxy_strata"] = {"W": Wg, "per_stratum": per, "pbar": pbar, "S2_d_srs": S2,
                           "rel_var_proportional": (vprop / S2) if S2 else None,
                           "rel_var_neyman": (vney / S2) if S2 else None,
                           "rel_var_trav_proportional": (vprop_t / S2t) if S2t else None,
                           "note": "relative variance of the linearised region total d = y - pbar n; < 1 means the strata help"}
    # (b) repository level: proxy share (whole repository, P1) vs label share
    xs, ys, ws, ns = [], [], [], []
    regs = PE.regions_for(d, repos, *OUTCOMES["above_single"])
    tot = E.repo_totals(repos, regs)
    zrep = {}
    for i, fr in frames.items():
        if not fr or i not in repos:
            continue
        pt = sum(r["p_trav"] for r in fr["regions"])
        pa = sum(r["p_above"] for r in fr["regions"])
        if pt:
            zrep[i] = {"z_share": pa / pt, "z_dens": 1000 * pt / max(1, fr["code_lines"])}
    for i, o in tot.items():
        if o["N"] > 0 and i in zrep:
            xs.append(zrep[i]["z_share"])
            ys.append(o["Y"] / o["N"])
            ns.append(sum(r["n"] for r in regs if r["repo"] == i))
    r_obs = corr(xs, ys)
    ov = out_v["above_single"]
    Sb2 = ov["Sb2_pairwise"] if ov["Sb2_pairwise"] is not None else ov["Sb2_mom"]
    Sb2 = max(0.0, Sb2) if Sb2 is not None else None
    rel = (Sb2 / (Sb2 + ov["mean_within_binomial"])) if (Sb2 and ov["mean_within_binomial"]) else None
    res["proxy_repo"] = {"n": len(xs), "corr_share": r_obs, "spearman_share": spearman(xs, ys),
                         "reliability_phat": rel,
                         "corr_share_disattenuated": (min(1.0, r_obs / math.sqrt(rel)) if (r_obs is not None and rel and rel > 0) else None),
                         "corr_share_weighted_by_sites": _wcorr(xs, ys, ns)}
    # density correlation (traversal sites per KLOC, proxy vs label)
    lx, ly = [], []
    for i, lst in regs_by_repo.items():
        if i in zrep:
            Y = sum(sum(1 for s in r["sites"] if s["traversal"]) / r["pi_r"] for r in lst)
            lx.append(zrep[i]["z_dens"])
            ly.append(1000 * Y / lst[0]["L_i"])
    res["proxy_repo"]["corr_density"] = corr(lx, ly)
    res["proxy_repo"]["spearman_density"] = spearman(lx, ly)
    # ---------------------------------------------------------------- costs
    cost = defaultdict(list)
    for k, u in units.items():
        if not u["eligible"]:
            continue
        s = u["status_row"]
        L = u["L"] or 0
        for lv in ("P0", "P1", "P2", "P3", "F"):
            w = s.get(f"{lv}_wall_s")
            c = s.get(f"{lv}_cpu_s")
            if w not in (None, ""):
                cost[f"{lv}_wall"].append(float(w))
            if c not in (None, ""):
                cost[f"{lv}_cpu"].append(float(c))
                if L:
                    cost[f"{lv}_cpu_per_kloc"].append(1000 * float(c) / L)
        if s.get("F_ci_job_minutes"):
            try:
                cost["F_ci_minutes"].append(float(s["F_ci_job_minutes"]))
            except ValueError:
                pass
        cost["L"].append(L)
    res["costs"] = {k: {"n": len(v), "mean": sum(v) / len(v), "median": q(v, 0.5), "q90": q(v, 0.9), "max": max(v),
                        "sum": sum(v)} for k, v in cost.items() if v}
    # labelling minutes
    mins = C.answer_minutes(lang)
    nsites_task = {}
    for r in d["regions"]:
        nsites_task[r["task_id"]] = (len(r["sites"]), r["len"])
    bmin, amin, pairs = [], [], []
    for tid, lab, part, m, stt, nl in mins:
        if m is None:
            continue
        t = d["tasks"].get(tid)
        if not t:
            continue
        if t["sample"] == "B":
            bmin.append(m)
            ns_, ln_ = nsites_task.get(tid, (0, 0))
            pairs.append((ns_, m))
        else:
            amin.append(m)
    # least squares minutes = a + b * sites
    a_, b_ = _ols(pairs)
    res["labelling"] = {"B_tasks": len(bmin), "B_mean_min": sum(bmin) / len(bmin), "B_median": q(bmin, 0.5),
                        "B_q90": q(bmin, 0.9), "A_tasks": len(amin), "A_mean_min": sum(amin) / len(amin),
                        "A_median": q(amin, 0.5), "B_fit_intercept_min": a_, "B_fit_per_site_min": b_,
                        "B_mean_sites": sum(p for p, _ in pairs) / len(pairs)}
    # undetermined proxy (D-021): sample-A candidates the reference rejected on receiver grounds
    und = 0
    for t in d["a_tasks"]:
        if t["status"] == "nosite":
            a = d["ref"]["answers"].get(t["task_id"]) or {}
            txt = json.dumps(a).lower()
            if "r-excl-7" in txt or "receiver" in txt or "unconfirmed" in txt:
                und += 1
    res["undetermined_proxy_A"] = {"nosite_receiver_grounds": und, "A_tasks": len(d["a_tasks"])}
    # ---------------------------------------------------------------- label error (single labeller vs reference)
    res["label_error"] = label_error(lang, d)
    # ---------------------------------------------------------------- function-region frame facts
    fr_sizes, fr_counts, fr_trav = [], [], defaultdict(list)
    for i, fr in frames.items():
        if not fr or i not in repos:
            continue
        fr_counts.append(len(fr["regions"]))
        for r in fr["regions"]:
            fr_sizes.append(r["code_lines"])
            fr_trav[r["stratum"]].append((r["code_lines"], r["p_trav"], r["p_above"]))
    res["function_frame"] = {"regions_per_repo_median": q(fr_counts, 0.5), "regions_per_repo_q10": q(fr_counts, 0.1),
                             "regions_per_repo_q90": q(fr_counts, 0.9), "region_code_lines_mean": sum(fr_sizes) / len(fr_sizes),
                             "by_stratum": {g: {"n": len(v), "mean_code_lines": sum(a for a, _, _ in v) / len(v),
                                                "mean_p_trav": sum(b for _, b, _ in v) / len(v),
                                                "mean_p_above": sum(c for _, _, c in v) / len(v)} for g, v in fr_trav.items() if v}}
    # calibration: label traversal sites per proxy traversal site in pilot blocks, per stratum
    calib = {}
    for g in "RTAN":
        lst = st_rows.get(g, [])
        pt = sum(x["p_trav"] for x in lst)
        calib[g] = {"label_trav_per_block": (sum(x["l_trav"] for x in lst) / len(lst)) if lst else None,
                    "proxy_trav_per_block": (pt / len(lst)) if lst else None,
                    "label_above_per_block": (sum(x["l_above"] for x in lst) / len(lst)) if lst else None}
    res["block_calibration"] = calib
    return res


def label_error(lang, d):
    """Each pilot labeller against the adjudicated reference on the sample-B regions: the
    single-labeller error that the double-labelled quarter (D-024) will estimate in the main
    study. Categories per anchor: none / y0 / y1 for traversal sites (y1 = needed class above
    single); access sites and non-sites count as none."""
    pdl = C.PD.load_language(lang)
    out = {}
    refsites = {}
    for r in d["regions"]:
        for s in r["sites"]:
            refsites[(r["repo"],) + s["anchor"]] = s
    for lab in ("L1", "L2"):
        L = pdl["labellers"].get(lab)
        if not L:
            continue
        pairs = []
        for r in d["regions"]:
            asg = L["assign"].get(r["task_id"]) or {}
            mine = {}
            for rec in asg.get("labels", []):
                sv = C.site_vars(rec)
                mine[(r["repo"],) + sv["anchor"]] = sv
            keys = set(mine) | {(r["repo"],) + s["anchor"] for s in r["sites"]}
            for k in keys:
                def cat(s):
                    if s is None or not s["traversal"]:
                        return "none"
                    return "y1" if s["cls"] in ABOVE else "y0"
                o, t = cat(mine.get(k)), cat(refsites.get(k))
                if o == "none" and t == "none":
                    continue
                pairs.append((o, t, r["repo"]))
        m = E.error_model([(o, t, 1.0) for o, t, _ in pairs])
        seen = sum(1 for o, _, _ in pairs if o != "none")
        true = sum(1 for _, t, _ in pairs if t != "none")
        out[lab] = {"pairs": len(pairs), "sens": m["sens"], "spec": m["spec"], "rn": true / seen if seen else None,
                    "counts": {f"{a}->{b}": v for (a, b), v in m["counts"].items()}}
    return out


def _wcorr(xs, ys, ws):
    if len(xs) < 3:
        return None
    W = sum(ws)
    mx = sum(w * x for w, x in zip(ws, xs)) / W
    my = sum(w * y for w, y in zip(ws, ys)) / W
    sxy = sum(w * (x - mx) * (y - my) for w, x, y in zip(ws, xs, ys))
    sxx = sum(w * (x - mx) ** 2 for w, x in zip(ws, xs))
    syy = sum(w * (y - my) ** 2 for w, y in zip(ws, ys))
    return sxy / math.sqrt(sxx * syy) if sxx > 0 and syy > 0 else None


def _ols(pairs):
    n = len(pairs)
    if n < 3:
        return None, None
    mx = sum(x for x, _ in pairs) / n
    my = sum(y for _, y in pairs) / n
    sxx = sum((x - mx) ** 2 for x, _ in pairs)
    b = sum((x - mx) * (y - my) for x, y in pairs) / sxx if sxx else 0.0
    return my - b * mx, b


def main():
    out = {l: run_lang(l) for l in C.LANGS}
    C.dump("variance.json", out)
    for l, r in out.items():
        o = r["outcomes"]["above_single"]
        print(l, "p", round(o["pairwise"]["p"], 3), "rho_reg", o["pairwise"]["rho_region"], "rho_repo", o["pairwise"]["rho_repo"],
              "Sb2_mom", o["Sb2_mom"], "Sb2_pair", o["Sb2_pairwise"], "var_phat", o["var_phat"])
        print("   strata", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r["proxy_strata"].items() if k.startswith("rel")},
              "region corr", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in r["proxy_region"].items()})
        print("   repo", r["proxy_repo"])
        print("   sites/region", r["sites_per_region"], "lab", r["labelling"])


if __name__ == "__main__":
    main()
