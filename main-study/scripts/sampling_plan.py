"""Calculations behind main-study/sampling-plan.md.

Inputs: pilot/units.csv (frame stratum sizes N_h), the registry frames (dependents D_i, for the
take-all stratum and the per-dependents variance), main-study/out/variance.json and
main-study/out/region_frame.json (pilot-based planning values). Writes
main-study/out/sampling_plan.json.
Run: python3 -I main-study/scripts/sampling_plan.py
"""
import csv
import json
import math
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from analysis import design as DS  # noqa: E402

Z = 1.959963984540054
TASK_CAP = 3000
PHASE1_CAP = 500
DOUBLE = 0.25
M_REG = 3                      # regions per repository: one each from R, T, Q (Q = A u N)
M_TAKE = 3                     # regions per take-all repository (6 was tested: no gain, sampling-plan.md 4.4)
Q_POWER = 0.75                 # power allocation exponent over frame strata
TAKEALL_SHARE, TAKEALL_CAP = 0.5, 0.15
# planning values (sampling-plan.md section 2 gives the reasons)
SB2 = 0.10                     # between-repository variance of p_i (largest pilot moment estimate, biased up)
RHO_R = 0.5                    # intra-region correlation of the outcome (pilot 0.08 to 0.68)
P_PLAN = 0.40                  # outcome share used in the within-repository variance
ELIG = {"R": 0.875, "D": 0.75, "A": 0.97, "H": 0.80, "U": 0.10}   # pooled pilot rates (variance.json)
NR_CLONE = 0.02                # pilot 0 of 160; rule-of-three upper bound 0.019


def frame_strata(lang):
    st = {}
    with open(os.path.join(C.ROOT, "pilot", "units.csv"), newline="") as f:
        for r in csv.DictReader(f):
            if r["language"] == lang and r["frame_domain"] != "U":
                st[r["stratum"]] = {"N": float(r["N_h"]), "fd": r["frame_domain"], "tier": r["tier"]}
    return st


def frame_D(lang):
    """List of (tier, D_i) over eligible registry units."""
    out = []
    if lang == "cpp":
        p = "/home/user/research-work/sampling-cpp/dependents.tsv"
        with open(p, newline="") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                out.append((None, float(r["dependents"] or 0)))
        return out
    fr = {"rust": "rust-frame.csv", "julia": "julia-frame.csv", "swift": "swift-frame.csv"}[lang]
    col = "dependent_packages" if lang == "swift" else "dependents"
    with open(os.path.join("/home/user/research-work/sampling/frames", fr), newline="") as f:
        for r in csv.DictReader(f):
            if r.get("eligible_pre", "1") in ("1", "True", "true"):
                try:
                    out.append((r.get("tier"), float(r.get(col) or 0)))
                except ValueError:
                    out.append((r.get("tier"), 0.0))
    return out


def L_by_fd(lang):
    """Mean and CV^2 of lines L_i among eligible pilot units, by frame domain."""
    u = C.load_units(lang)
    g = defaultdict(list)
    for x in u.values():
        if x["eligible"] and x["L"]:
            g[x["frame_domain"]].append(x["L"])
    out = {}
    for fd, v in g.items():
        m = sum(v) / len(v)
        var = sum((a - m) ** 2 for a in v) / max(1, len(v) - 1)
        out[fd] = {"mean": m, "cv2": var / m / m, "n": len(v)}
    return out


def stratum_means(vv):
    """Expected label traversal sites per sampled function region, by proxy stratum R, T, A, N:
    R and T from the proxy count of the function region times the label/proxy ratio in pilot
    blocks of those strata; A and N from the label traversal rate per code line in pilot
    blocks of that stratum (a 50-line block holds about 0.85 x 50 code lines) times the mean
    code lines of the function regions of the stratum."""
    cal = vv["block_calibration"]
    ff = vv["function_frame"]["by_stratum"]
    per = vv["proxy_strata"]["per_stratum"]
    lt = sum((cal[g]["label_trav_per_block"] or 0) * (per[g]["n_sampled"] or 0) for g in "RT")
    pt = sum((cal[g]["proxy_trav_per_block"] or 0) * (per[g]["n_sampled"] or 0) for g in "RT")
    ratio = lt / pt if pt else 1.0
    mu = {g: ratio * ff.get(g, {}).get("mean_p_trav", 0) for g in "RT"}
    for g in "AN":
        rate = (per[g]["mean_l_trav"] or 0) / (0.85 * 50) if per[g]["n_sampled"] else 0.0
        mu[g] = rate * ff.get(g, {}).get("mean_code_lines", 0)
    return mu, ratio


def var_d(mu):
    # variance of the linearised region value d = y - p n with y | n binomial and an
    # overdispersed count n (intra-region correlation RHO_R)
    return P_PLAN * (1 - P_PLAN) * mu * (1 + max(0.0, mu - 1) * RHO_R)


def repo_vw(Mg, mu, alloc):
    Ntot = sum(Mg[g] * mu[g] for g in Mg)
    if Ntot <= 0:
        return None
    v = 0.0
    for g, m in alloc.items():
        if Mg[g] == 0:
            continue
        if m == 0:
            return float("inf")          # a stratum with sites but no sampled region: biased; excluded
        f = min(1.0, m / Mg[g])
        v += Mg[g] ** 2 * (1 - f) * var_d(mu[g]) / m
    return v / Ntot ** 2


def schemes(Mg, mu, m):
    gs = [g for g in "RTAN" if Mg[g] > 0]
    out = {}
    # simple random sample of m regions, no strata (equal probabilities)
    M = sum(Mg.values())
    mbar = sum(Mg[g] * mu[g] for g in gs) / M
    vbar = sum(Mg[g] * (var_d(mu[g]) + P_PLAN ** 2 * 0 + (mu[g] - mbar) ** 2 * 0) for g in gs) / M
    # between-stratum part of the variance of d is zero when d is centred on p in every stratum
    Ntot = sum(Mg[g] * mu[g] for g in gs)
    out["srs"] = (M ** 2 * (1 - min(1, m / M)) * vbar / m) / Ntot ** 2 if Ntot else None
    # 1-1-1 over R, T, Q (Q = A u N treated as one stratum)
    Mq = {"R": Mg["R"], "T": Mg["T"], "Q": Mg["A"] + Mg["N"]}
    muq = {"R": mu["R"], "T": mu["T"], "Q": (Mg["A"] * mu["A"] + Mg["N"] * mu["N"]) / max(1, Mg["A"] + Mg["N"])}
    a = region_alloc(Mq, m)
    out["RTQ"] = repo_vw(Mq, muq, a)
    # optimal integer allocation over R, T, A, N (greedy on the variance), at least one
    # region in every non-empty stratum when m allows
    alloc = {g: (1 if Mg[g] > 0 else 0) for g in "RTAN"}
    if sum(alloc.values()) > m:
        out["opt4"] = None
    else:
        while sum(alloc.values()) < m:
            best, bv = None, None
            for g in gs:
                if alloc[g] >= Mg[g]:
                    continue
                t = dict(alloc)
                t[g] += 1
                vv_ = repo_vw(Mg, mu, t)
                if vv_ is not None and (bv is None or vv_ < bv):
                    best, bv = g, vv_
            if best is None:
                break
            alloc[best] += 1
        out["opt4"] = repo_vw(Mg, mu, alloc)
        out["opt4_alloc"] = alloc
    return out


def within_var_design(lang, rf, vv, m=M_REG):
    mu, ratio = stratum_means(vv)
    acc = defaultdict(list)
    sites, p0s = [], []
    for repo, pr in rf["per_repo"].items():
        Mg = {g: pr["strata"].get(g, 0) for g in "RTAN"}
        if sum(Mg[g] * mu[g] for g in Mg) <= 0:
            continue
        sc = schemes(Mg, mu, m)
        for k, x in sc.items():
            if k.endswith("_alloc"):
                acc[k].append(x)
            elif x is not None and x != float("inf"):
                acc[k].append(x)
        muQ = (Mg["A"] * mu["A"] + Mg["N"] * mu["N"]) / max(1, Mg["A"] + Mg["N"])
        if m == 2:
            # two regions: one from P = R u T (equal probabilities inside P), one from Q
            MP = Mg["R"] + Mg["T"]
            muP = (Mg["R"] * mu["R"] + Mg["T"] * mu["T"]) / max(1, MP)
            Mq = {"P": MP, "Q": Mg["A"] + Mg["N"]}
            muq = {"P": muP, "Q": muQ}
            a = {g: (1 if Mq[g] > 0 else 0) for g in Mq}
            if sum(a.values()) < 2:
                for g in Mq:
                    a[g] = min(Mq[g], 2) if Mq[g] else 0
            v2 = repo_vw(Mq, muq, a)
            if v2 is not None and v2 != float("inf"):
                acc["PQ"].append(v2)
        else:
            Mq = {"R": Mg["R"], "T": Mg["T"], "Q": Mg["A"] + Mg["N"]}
            a = region_alloc(Mq, m)
            muq = {"R": mu["R"], "T": mu["T"], "Q": muQ}
        sites.append(sum(a[g] * muq[g] for g in a))
        p0 = 1.0
        for g, k in a.items():
            p0 *= math.exp(-muq[g]) ** k if g == "Q" else (1 - min(0.9, 1 - math.exp(-muq[g]))) ** k
        p0s.append(p0)
    med = {k: sorted(v)[len(v) // 2] for k, v in acc.items() if not k.endswith("_alloc") and v}
    alloc_mean = {}
    if acc.get("opt4_alloc"):
        for g in "RTAN":
            alloc_mean[g] = sum(a[g] for a in acc["opt4_alloc"]) / len(acc["opt4_alloc"])
    return {"Vw_median": med.get("RTQ"), "Vw_by_scheme_median": med, "opt4_mean_alloc": alloc_mean, "mu": mu,
            "ratio_label_proxy": ratio, "sites_per_repo_mean": sum(sites) / len(sites),
            "p_no_site_mean": sum(p0s) / len(p0s), "n_repos": len(sites), "m": m}


def region_alloc(Mg, m=M_REG):
    """One region from each of R, T, Q; an empty stratum's slot goes to T, then Q, then R;
    never more than the stratum holds."""
    a = {"R": 0, "T": 0, "Q": 0}
    order = ["R", "T", "Q"]
    for g in order:
        if Mg[g] > 0:
            a[g] = 1
    left = m - sum(a.values())
    for g in ["T", "Q", "R"]:
        while left > 0 and a[g] < Mg[g]:
            a[g] += 1
            left -= 1
    return a


def allocation(lang, n_total, q, fd_split=None, takeall=0):
    st = frame_strata(lang)
    strata = {h: {"W": s["N"], "S2": 1.0, "N": s["N"]} for h, s in st.items()}
    tot = sum(s["W"] for s in strata.values())
    for s in strata.values():
        s["W"] /= tot
    n_free = n_total - takeall
    if fd_split:
        alloc = {}
        for fd, share in fd_split.items():
            sub = {h: s for h, s in strata.items() if st[h]["fd"] == fd}
            if not sub:
                continue
            a = DS.allocate(sub, n_free * share, q=q, use_S=False, n_min=5)
            alloc.update(a)
    else:
        alloc = DS.allocate(strata, n_free, q=q, use_S=False, n_min=5)
    return st, strata, alloc


def deff_repo(strata, alloc):
    n = sum(alloc.values())
    return n * sum(strata[h]["W"] ** 2 / alloc[h] for h in alloc if alloc[h] > 0)


def deff_loc(lang, st, alloc, Lfd):
    # W_Lh proportional to N_h * mean L of the frame domain; within-stratum CV^2 of L enters
    # as (1 + cv2) (a_i p_i with a_i independent of p_i)
    w = {h: st[h]["N"] * Lfd.get(st[h]["fd"], {"mean": 1})["mean"] for h in alloc}
    T = sum(w.values())
    n = sum(alloc.values())
    return n * sum((w[h] / T) ** 2 * (1 + Lfd.get(st[h]["fd"], {"cv2": 1})["cv2"]) / alloc[h] for h in alloc if alloc[h] > 0)


def dep_variance(lang, alloc, st, K, S2u, Vw_take):
    """Per-dependents estimand: take-all units contribute only their within-repository
    variance Vw_take; sampled registry strata contribute N_h^2 E[D^2] S2u / (n_h Dtot^2)."""
    D = frame_D(lang)
    Ds = sorted((d for _, d in D), reverse=True)
    Dtot = sum(Ds)
    if Dtot == 0:
        return None
    top = Ds[:K]
    v_take = sum(d * d for d in top) * Vw_take / Dtot ** 2
    cut = Ds[K - 1] if K else float("inf")
    byt = defaultdict(list)
    removed = 0
    for t, d in D:
        if removed < K and d >= cut:
            removed += 1
            continue
        byt[t or "R"].append(d)
    v = 0.0
    for h, n in alloc.items():
        if st[h]["fd"] != "R":
            continue
        t = st[h]["tier"]
        lst = byt.get(t) if lang != "cpp" else byt.get("R")
        if not lst:
            continue
        Nh = len(lst) if lang != "cpp" else st[h]["N"]
        share_tier = 1.0 if lang != "cpp" else st[h]["N"] / sum(st[k]["N"] for k in st if st[k]["fd"] == "R")
        ED2 = sum(d * d for d in lst) / len(lst)
        v += (Nh ** 2) * ED2 * S2u / (n * Dtot ** 2) * (share_tier if lang == "cpp" else 1.0)
    return {"var": v + v_take, "hw": Z * math.sqrt(v + v_take), "v_take": v_take, "v_sampled": v,
            "take_share": sum(top) / Dtot, "K": K, "max_unit_share": Ds[0] / Dtot}


def s2u_conservative(sites):
    return SB2 + P_PLAN * (1 - P_PLAN) * (1 + RHO_R) / max(sites, 1e-9)


def main():
    vv = json.load(open(os.path.join(C.OUT, "variance.json")))
    rf = json.load(open(os.path.join(C.OUT, "region_frame.json")))
    regions_total = TASK_CAP / (1 + DOUBLE)
    out = {"constants": {"TASK_CAP": TASK_CAP, "PHASE1_CAP": PHASE1_CAP, "M_REG": M_REG, "M_TAKE": M_TAKE, "SB2": SB2,
                         "RHO_R": RHO_R, "P_PLAN": P_PLAN, "ELIG": ELIG, "NR_CLONE": NR_CLONE, "Q_POWER": Q_POWER,
                         "regions_total": regions_total}}
    # ------------------------------------------------ per-language planning inputs
    pre = {}
    for lang in C.LANGS:
        v = vv[lang]
        w3 = within_var_design(lang, rf[lang], v, M_REG)
        w2 = within_var_design(lang, rf[lang], v, 2)
        w4 = within_var_design(lang, rf[lang], v, 4)
        w6 = within_var_design(lang, rf[lang], v, M_TAKE)
        D = frame_D(lang)
        K50, _ = DS.take_all_K([d for _, d in D], TAKEALL_SHARE)
        pre[lang] = {"w": {2: w2, 3: w3, 4: w4, 6: w6}, "K50": K50,
                     "S2u_cons": s2u_conservative(w3["sites_per_repo_mean"]),
                     "S2u_central": v["outcomes"]["above_single"]["var_phat"],
                     "Vw_take": P_PLAN * (1 - P_PLAN) * (1 + RHO_R) / w6["sites_per_repo_mean"]}
    # ------------------------------------------------ m comparison at a fixed number of regions
    mcomp = {}
    for lang in C.LANGS:
        rows = {}
        for m in (2, 3, 4):
            w = pre[lang]["w"][m]
            n = 600 / m
            neff = n * (1 - w["p_no_site_mean"])
            for sb2 in (0.03, 0.06, 0.10):
                vw = min(0.24, P_PLAN * (1 - P_PLAN) * (1 + RHO_R) / w["sites_per_repo_mean"])
                rows[f"m={m},Sb2={sb2}"] = {"var_x1e4": 1e4 * (sb2 + vw) / neff, "n": n, "p_zero": w["p_no_site_mean"],
                                            "sites": w["sites_per_repo_mean"]}
        mcomp[lang] = rows
    out["m_comparison"] = mcomp
    # ------------------------------------------------ allocation of labelled repositories over languages
    # minimax: equalise the conservative half-width of the primary outcome; regions = 3 n + (6-3) K
    a = {}
    K = {}
    for lang in C.LANGS:
        st, strata, al = allocation(lang, 200, Q_POWER, None, takeall=30)
        al = {h: max(1, x) for h, x in DS.round_alloc(al).items()}
        a[lang] = pre[lang]["S2u_cons"] * deff_repo(strata, al) / (1 - pre[lang]["w"][3]["p_no_site_mean"])
    # iterate: n_l (non-take-all) proportional to a_l, K_l = min(K50, 15% of n_l + K_l)
    nfree = {l: 150.0 for l in C.LANGS}
    for _ in range(20):
        for l in C.LANGS:
            K[l] = min(pre[l]["K50"], int(TAKEALL_CAP * (nfree[l] + 30)))
            st_, strata_, al_ = allocation(l, int(round(nfree[l])) + K[l], Q_POWER, None, takeall=K[l])
            al_ = {h: max(1, x) for h, x in DS.round_alloc(al_).items()}
            a[l] = pre[l]["S2u_cons"] * deff_repo(strata_, al_) / (1 - pre[l]["w"][3]["p_no_site_mean"])
        reg_take = sum(K[l] * M_TAKE for l in C.LANGS)
        tot_free = (regions_total - reg_take) / M_REG
        sa = sum(a.values())
        nfree = {l: tot_free * a[l] / sa for l in C.LANGS}
    plan = {}
    for lang in C.LANGS:
        nf = int(round(nfree[lang]))
        st, strata, al = allocation(lang, nf + K[lang], Q_POWER, None, takeall=K[lang])
        al = {h: max(1, x) for h, x in DS.round_alloc(al).items()}
        nf = sum(al.values())
        dr = deff_repo(strata, al)
        Lfd = L_by_fd(lang)
        dl = deff_loc(lang, st, al, Lfd)
        p0 = pre[lang]["w"][3]["p_no_site_mean"]
        neff = nf * (1 - p0)
        S2c, S2m = pre[lang]["S2u_cons"], pre[lang]["S2u_central"]
        hw_c = Z * math.sqrt(S2c * dr / neff)
        hw_m = Z * math.sqrt(S2m * dr / neff)
        hw_l = Z * math.sqrt(S2c * dl / neff)
        dep3 = dep_variance(lang, al, st, K[lang], S2c, P_PLAN * (1 - P_PLAN) * (1 + RHO_R) / pre[lang]["w"][3]["sites_per_repo_mean"])
        dep6 = dep_variance(lang, al, st, K[lang], S2c, P_PLAN * (1 - P_PLAN) * (1 + RHO_R) / pre[lang]["w"][6]["sites_per_repo_mean"])
        draws = {h: math.ceil(x / ELIG.get(st[h]["fd"], 0.85) / (1 - NR_CLONE)) for h, x in al.items()}
        need = {}
        for e in (0.05, 0.03):
            nn = Z * Z * S2c * dr / (e * e) / (1 - p0)
            need[str(e)] = {"n_labelled": nn + K[lang], "regions": M_REG * nn + M_TAKE * K[lang],
                            "draws": (nn + K[lang]) / 0.87 / (1 - NR_CLONE)}
            nn_m = Z * Z * S2m * dr / (e * e) / (1 - p0)
            need[str(e) + "_central"] = {"n_labelled": nn_m + K[lang], "regions": M_REG * nn_m + M_TAKE * K[lang]}
        other = {}
        for o, frac in {"above_single": 1.0, "multipass": 1.0, "random": 1.0, "bidirectional": 1.0,
                        "struct_contiguous": 1.0, "access_constant_index": 1.0, "traversal_share_of_sites": 1.0,
                        "index_loop_forward": 0.35}.items():
            vals = [vv[l]["outcomes"][o]["var_phat"] for l in C.LANGS if vv[l]["outcomes"][o]["var_phat"]]
            s2 = max(vals) if vals else 0.25
            other[o] = {"S2u_plan": s2, "n_eff": neff * frac, "hw_repo": Z * math.sqrt(s2 * dr / (neff * frac))}
        # two-phase with the proxy share as repository auxiliary
        pr = vv[lang]["proxy_repo"]
        rho = max(0.0, pr.get("corr_share_disattenuated") or pr.get("corr_share") or 0.0)
        tp = {}
        for r in sorted({round(rho, 2), 0.5, 0.7}):
            rho2_eff = (r ** 2) * min(1.0, SB2 / S2c)
            x = DS.two_phase(1.0, rho2_eff, 1, 1, n2=nf, n1_max=PHASE1_CAP)
            tp[f"{r:.2f}"] = {"rho2_eff": rho2_eff, "hw_ratio": math.sqrt(1 - x["gain"])}
        plan[lang] = {"n_free": nf, "K": K[lang], "K50": pre[lang]["K50"], "n_labelled": nf + K[lang],
                      "regions": M_REG * nf + M_TAKE * K[lang], "alloc": al, "draws_expected": draws,
                      "draws_total": sum(draws.values()) + K[lang], "deff_repo": dr, "deff_loc": dl, "p_zero": p0,
                      "sites_per_repo": pre[lang]["w"][3]["sites_per_repo_mean"], "mu": pre[lang]["w"][3]["mu"],
                      "S2u_cons": S2c, "S2u_central": S2m, "hw_primary_cons": hw_c, "hw_primary_central": hw_m,
                      "hw_primary_loc_cons": hw_l, "dep_m3": dep3, "dep_m6": dep6, "need": need, "other": other,
                      "two_phase": {"rho_pilot": rho, "table": tp},
                      "share_by_fd": {fd: sum(x for h, x in al.items() if st[h]["fd"] == fd) / nf for fd in "RDAH"},
                      "L_by_fd": Lfd}
        print(lang, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in plan[lang].items()
                     if k in ("n_free", "K", "K50", "regions", "draws_total", "deff_repo", "deff_loc", "p_zero", "sites_per_repo",
                              "S2u_cons", "S2u_central", "hw_primary_cons", "hw_primary_central", "hw_primary_loc_cons")})
        print("   dep", dep3 and round(dep3["hw"], 3), dep6 and round(dep6["hw"], 3), dep6 and round(dep6["take_share"], 3),
              "need .05", round(need["0.05"]["n_labelled"]), round(need["0.05"]["regions"]), "central", round(need["0.05_central"]["regions"]),
              "need .03", round(need["0.03"]["n_labelled"]), round(need["0.03"]["regions"]), "tp", tp)
        print("   other", {o: round(x["hw_repo"], 3) for o, x in other.items()}, plan[lang]["share_by_fd"])
    out["plan"] = plan
    out["total_regions"] = sum(p["regions"] for p in plan.values())
    out["total_tasks"] = out["total_regions"] * (1 + DOUBLE)
    print("regions", out["total_regions"], "tasks", out["total_tasks"])
    # equal split for comparison
    C.dump("sampling_plan.json", out)


if __name__ == "__main__":
    main()
