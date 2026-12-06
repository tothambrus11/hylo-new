"""Estimators for the main study (stratified two-stage design; D-018, D-019, D-024).

Design: repositories i are drawn in strata h (frame domain x popularity tier, plus a take-all
stratum) with weight w_i = 1/pi_i; inside repository i, code regions r are drawn (optionally in
proxy-defined region strata g) with conditional inclusion probability pi_r; every site in a
sampled region is labelled. For an outcome a region contributes y_r (sites with the property)
and n_r (sites in the denominator population, e.g. traversal sites).

Repository level (Horvitz-Thompson inside the repository):
    Yhat_i = sum_r y_r / pi_r,  Nhat_i = sum_r n_r / pi_r,  phat_i = Yhat_i / Nhat_i.
Estimands (sampling/design.md 1.2), all Hajek / ratio forms with a_i the weighting variable:
    per repository     a_i = 1         theta = sum w a phat / sum w a   (repositories with Nhat_i > 0)
    per line of code   a_i = L_i
    per dependents     a_i = D_i
    pooled per site    theta = sum w Yhat / sum w Nhat
Variance: linearisation at repository level (ultimate cluster), stratified, with-replacement
approximation inside strata; where a stratum's sampling fraction f_h exceeds 0.05 (always for
the take-all stratum, f_h = 1) the first-stage term carries (1 - f_h) and the second-stage
term sum_i w_i v(u_i) is added (Saerndal, Swensson and Wretman 1992, result 4.3.1, two-stage
variance estimator; **unverified** citation from memory, the formula is pinned down by the
planted tests). A Rao-Wu rescaling bootstrap over repositories within strata is the check
(regions are resampled within repositories in take-all strata).

Standard library only (numpy is not needed). All functions take plain dicts:

    repos   = {repo_id: {"stratum": h, "w": w_i, "L": L_i, "D": D_i, "N_h": N_h, "n_h": n_h,
                         "certainty": bool, optional covariates ...}}
    regions = [{"repo": repo_id, "g": region stratum (optional), "pi": pi_r,
                "y": y_r, "n": n_r, "x": [aux...] (optional)}]

Repositories with no sampled region still belong in `repos` (they count in strata sizes).
"""
import math
import random
from collections import defaultdict

Z95 = 1.959963984540054
GREG_TOL = 1e-9      # model-assisted repository totals at or below this are zero (rounding residue)


# ---------------------------------------------------------------------------
# repository-level totals
# ---------------------------------------------------------------------------

def repo_totals(repos, regions, yk="y", nk="n", resid=None):
    """Per repository: Yhat, Nhat and the within-repository variance pieces needed for the
    second-stage term. `resid` (optional) maps a region to (ey, en): residuals used in place
    of (y, n) for the within-repository variance (model-assisted estimator).
    Returns {repo: {"Y", "N", "regs": [(g, y/pi, n/pi, ey/pi, en/pi)], "m"}}."""
    out = {i: {"Y": 0.0, "N": 0.0, "regs": [], "m": 0} for i in repos}
    for r in regions:
        i = r["repo"]
        if i not in out:
            raise KeyError(f"region of unknown repository {i}")
        pi = float(r["pi"])
        y, n = float(r[yk]), float(r[nk])
        ey, en = resid(r) if resid else (y, n)
        o = out[i]
        o["Y"] += y / pi
        o["N"] += n / pi
        o["regs"].append((r.get("g", "_"), y / pi, n / pi, ey / pi, en / pi))
        o["m"] += 1
    return out


def _within_var_ratio(o, p):
    """With-replacement approximation of V(phat_i | i) through d_r = (ey - p en)/pi over the
    region strata g; strata with one region are pooled with the rest of the repository."""
    if o["N"] <= 0 or o["m"] < 2:
        return 0.0
    byg = defaultdict(list)
    for g, _, _, ey, en in o["regs"]:
        byg[g].append(ey - p * en)
    # pool singleton strata
    single = [k for k, v in byg.items() if len(v) < 2]
    if single:
        pooled = []
        for k in single:
            pooled += byg.pop(k)
        if len(pooled) >= 2:
            byg["_pooled"] = pooled
        elif byg:
            k0 = next(iter(byg))
            byg[k0] += pooled
        else:
            return 0.0
    v = 0.0
    for d in byg.values():
        m = len(d)
        # d already holds the HT-expanded value of each draw; with m draws in stratum g the
        # stratum total estimate is sum d, its WR variance m/(m-1) sum (d - mean)^2
        mean = sum(d) / m
        v += m / (m - 1) * sum((x - mean) ** 2 for x in d)
    return v / o["N"] ** 2


def _strata_var(z, repos, use_fpc=True):
    """Stratified with-replacement variance of sum_i z_i with optional fpc where f_h > 0.05.
    Returns (variance, list of strata with a single repository, fpc factor by stratum)."""
    byh = defaultdict(list)
    for i, zi in z.items():
        byh[repos[i]["stratum"]].append(zi)
    v, singles, fpc = 0.0, [], {}
    for h, zs in byh.items():
        n = len(zs)
        rep = next(i for i in z if repos[i]["stratum"] == h)
        Nh = repos[rep].get("N_h")
        f = (n / Nh) if (Nh and Nh > 0) else 0.0
        if repos[rep].get("certainty"):
            f = 1.0
        fac = (1 - f) if (use_fpc and f > 0.05) else 1.0
        fpc[h] = (fac, f)
        if n < 2:
            singles.append(h)
            continue
        mean = sum(zs) / n
        v += fac * n / (n - 1) * sum((x - mean) ** 2 for x in zs)
    return v, singles, fpc


# ---------------------------------------------------------------------------
# shares under the three weightings
# ---------------------------------------------------------------------------

def _aval(rep, weighting):
    if weighting == "repo":
        return 1.0
    if weighting == "loc":
        return float(rep.get("L") or 0.0)
    if weighting == "dep":
        return float(rep.get("D") or 0.0)
    raise ValueError(weighting)


def share(repos, regions, weighting="repo", domain=None, yk="y", nk="n", resid=None, totals=None,
          use_fpc=True):
    """Point estimate and linearisation variance of a share.
    weighting: 'repo', 'loc', 'dep' (Hajek over repositories with Nhat_i > 0) or 'site'
    (ratio of totals). domain: optional predicate on the repository dict (domain estimation:
    repositories outside the domain keep their stratum and contribute z_i = 0).
    Returns dict(est, se, var, var1, var2, n_repos, n_used, singles)."""
    tot = totals if totals is not None else repo_totals(repos, regions, yk, nk, resid)
    ind = {i: (1.0 if (domain is None or domain(repos[i])) else 0.0) for i in repos}
    if weighting == "site":
        num = sum(repos[i]["w"] * ind[i] * tot[i]["Y"] for i in repos)
        den = sum(repos[i]["w"] * ind[i] * tot[i]["N"] for i in repos)
        if den <= 0:
            return {"est": float("nan"), "se": float("nan"), "n_repos": len(repos), "n_used": 0}
        R = num / den
        z = {i: repos[i]["w"] * ind[i] * (tot[i]["Y"] - R * tot[i]["N"]) / den for i in repos}
        v1, singles, fpc = _strata_var(z, repos, use_fpc)
        v2 = 0.0
        for i in repos:
            fac, f = fpc[repos[i]["stratum"]]
            if fac < 1.0 and ind[i]:
                o = tot[i]
                pv = _within_var_ratio(o, R) * o["N"] ** 2   # variance of sum (ey - R en)/pi
                v2 += repos[i]["w"] * pv / den ** 2
        used = sum(1 for i in repos if ind[i] and tot[i]["N"] > 0)
        return {"est": R, "var1": v1, "var2": v2, "var": v1 + v2, "se": math.sqrt(v1 + v2),
                "n_repos": len(repos), "n_used": used, "singles": singles}
    used = [i for i in repos if ind[i] and tot[i]["N"] > 0 and _aval(repos[i], weighting) > 0]
    T = sum(repos[i]["w"] * _aval(repos[i], weighting) for i in used)
    if T <= 0:
        return {"est": float("nan"), "se": float("nan"), "n_repos": len(repos), "n_used": 0}
    p = {i: tot[i]["Y"] / tot[i]["N"] for i in used}
    est = sum(repos[i]["w"] * _aval(repos[i], weighting) * p[i] for i in used) / T
    z = {i: 0.0 for i in repos}
    for i in used:
        z[i] = repos[i]["w"] * _aval(repos[i], weighting) * (p[i] - est) / T
    v1, singles, fpc = _strata_var(z, repos, use_fpc)
    v2 = 0.0
    for i in used:
        fac, f = fpc[repos[i]["stratum"]]
        if fac < 1.0:
            # second-stage term sum_i w_i * V(u_i), u_i = a_i (phat_i - theta)/T without w_i
            wv = _within_var_ratio(tot[i], p[i])
            v2 += repos[i]["w"] * (_aval(repos[i], weighting) / T) ** 2 * wv
    return {"est": est, "var1": v1, "var2": v2, "var": v1 + v2, "se": math.sqrt(v1 + v2),
            "n_repos": len(repos), "n_used": len(used), "singles": singles}


def ci(res, z=Z95, clip=True):
    lo, hi = res["est"] - z * res["se"], res["est"] + z * res["se"]
    if clip:
        lo, hi = max(0.0, lo), min(1.0, hi)
    return lo, hi


# ---------------------------------------------------------------------------
# Rao-Wu rescaling bootstrap over repositories within strata
# ---------------------------------------------------------------------------

def bootstrap(repos, regions, weighting="repo", B=1000, seed="main-study-bootstrap", domain=None,
              yk="y", nk="n", stat=None):
    """Rao and Wu (1988) rescaling bootstrap (**unverified** citation from memory): in each
    stratum with n_h >= 2 repositories draw n_h - 1 with replacement and multiply their weights
    by n_h/(n_h - 1) times the draw count; take-all strata (certainty) instead resample the
    regions of each repository with replacement. Returns dict(est, se, lo, hi, reps)."""
    rng = random.Random(seed)
    stat = stat or (lambda rp, rg: share(rp, rg, weighting, domain, yk, nk)["est"])
    byh = defaultdict(list)
    for i, r in repos.items():
        byh[r["stratum"]].append(i)
    regs_by_repo = defaultdict(list)
    for r in regions:
        regs_by_repo[r["repo"]].append(r)
    reps = []
    for _ in range(B):
        rp, rg = {}, []
        for h, ids in byh.items():
            cert = repos[ids[0]].get("certainty")
            if cert or len(ids) < 2:
                for i in ids:
                    rp[i] = dict(repos[i])
                    rr = regs_by_repo[i]
                    if cert and len(rr) >= 2:
                        rg += [rr[rng.randrange(len(rr))] for _ in rr]
                    else:
                        rg += rr
                continue
            n = len(ids)
            cnt = defaultdict(int)
            for _ in range(n - 1):
                cnt[ids[rng.randrange(n)]] += 1
            for i in ids:
                d = dict(repos[i])
                d["w"] = repos[i]["w"] * n / (n - 1) * cnt[i]
                rp[i] = d
                if cnt[i]:
                    rg += regs_by_repo[i]
        v = stat(rp, rg)
        if v == v:  # not nan
            reps.append(v)
    reps.sort()
    m = sum(reps) / len(reps)
    se = math.sqrt(sum((x - m) ** 2 for x in reps) / (len(reps) - 1))
    lo = reps[int(0.025 * (len(reps) - 1))]
    hi = reps[int(math.ceil(0.975 * (len(reps) - 1)))]
    return {"est": stat(repos, regions), "se": se, "lo": lo, "hi": hi, "B": len(reps)}


# ---------------------------------------------------------------------------
# model-assisted (GREG) variant with proxy auxiliaries
# ---------------------------------------------------------------------------

def _solve(A, b):
    n = len(b)
    M = [row[:] + [b[k]] for k, row in enumerate(A)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(M[r][c]))
        if abs(M[piv][c]) < 1e-12:
            raise ValueError("singular design matrix for the GREG fit")
        M[c], M[piv] = M[piv], M[c]
        for r in range(n):
            if r != c:
                fct = M[r][c] / M[c][c]
                for k in range(c, n + 1):
                    M[r][k] -= fct * M[c][k]
    return [M[k][n] / M[k][k] for k in range(n)]


def fit_beta(repos, regions, target):
    """Weighted least squares of a region value (target 'y' or 'n') on the auxiliary vector x
    with weights w_i / pi_r (survey-weighted population fit)."""
    k = len(regions[0]["x"])
    A = [[0.0] * k for _ in range(k)]
    b = [0.0] * k
    for r in regions:
        wt = repos[r["repo"]]["w"] / r["pi"]
        x = r["x"]
        for a in range(k):
            b[a] += wt * x[a] * r[target]
            for c in range(k):
                A[a][c] += wt * x[a] * x[c]
    return _solve(A, b)


def greg_totals(repos, regions, Xtot, beta_y=None, beta_n=None):
    """Model-assisted repository totals: Yhat_i = X_i' B + sum_r (y_r - x_r' B)/pi_r, with X_i
    the known total of the auxiliaries over all regions of repository i (the region frame
    carries the proxy counts of every region). Returns totals in the repo_totals format, with
    residuals used for the within-repository variance."""
    by = beta_y or fit_beta(repos, regions, "y")
    bn = beta_n or fit_beta(repos, regions, "n")

    def dot(b, x):
        return sum(p * q for p, q in zip(b, x))

    def resid(r):
        return (r["y"] - dot(by, r["x"]), r["n"] - dot(bn, r["x"]))

    tot = repo_totals(repos, regions, resid=resid)
    for i, o in tot.items():
        X = Xtot.get(i)
        if X is None:
            continue
        ey = sum(e for _, _, _, e, _ in o["regs"])
        en = sum(e for _, _, _, _, e in o["regs"])
        o["Y"] = dot(by, X) + ey
        o["N"] = dot(bn, X) + en
        # a repository labelled whole has X_i = sum_r x_r, so its totals equal sum y and sum n up to
        # rounding; a residue such as 2e-16 for a repository without any site made it "used" with
        # Nhat_i ~ 0 and a second-stage variance of order 1e30 (fixed 2026-12-06): snap to 0
        o["Y"] = o["Y"] if o["Y"] > GREG_TOL else 0.0
        o["N"] = o["N"] if o["N"] > GREG_TOL else 0.0
        # the two totals are regressed separately, so Yhat_i > Nhat_i (a repository share above
        # 1, up to 2.9 on synthetic data, replicate estimates up to 1.5) was possible; clipped like
        # the lower bound (fixed 2026-12-06)
        o["Y"] = min(o["Y"], o["N"])
    return tot, by, bn


def share_greg(repos, regions, Xtot, weighting="repo", domain=None):
    tot, by, bn = greg_totals(repos, regions, Xtot)
    res = share(repos, regions, weighting, domain, totals=tot)
    res["beta_y"], res["beta_n"] = by, bn
    return res


def two_phase_regression(phase1, phase2, weighting_key="w"):
    """Double-sampling regression estimator of a per-repository mean (design.md 7.1 and the
    two-phase question of sampling-plan.md): phase 1 = repositories with the proxy auxiliary
    z_i (weights w1), phase 2 = labelled subsample with the label-based phat_i (weights w2 =
    w1 / pi_{2|1}). theta = mean_1(z) b + mean_2(p - z b) with a common slope b (Hajek forms).
    phase1: {i: {"w1", "z", "stratum"}}; phase2: {i: {"w2", "p"}} (subset of phase 1 keys).
    Variance: v = v_1(fitted) + v_2(residuals), the usual two-phase approximation, each
    computed as a stratified with-replacement variance of linearised scores."""
    W1 = sum(u["w1"] for u in phase1.values())
    W2 = sum(phase2[i]["w2"] for i in phase2)
    zb2 = sum(phase2[i]["w2"] * phase1[i]["z"] for i in phase2) / W2
    pb2 = sum(phase2[i]["w2"] * phase2[i]["p"] for i in phase2) / W2
    sxy = sum(phase2[i]["w2"] * (phase1[i]["z"] - zb2) * (phase2[i]["p"] - pb2) for i in phase2)
    sxx = sum(phase2[i]["w2"] * (phase1[i]["z"] - zb2) ** 2 for i in phase2)
    b = sxy / sxx if sxx > 0 else 0.0
    zb1 = sum(u["w1"] * u["z"] for u in phase1.values()) / W1
    est = pb2 + b * (zb1 - zb2)
    # scores
    z1 = {i: u["w1"] * (pb2 + b * (u["z"] - zb2) - est) / W1 for i, u in phase1.items()}
    e2 = {i: phase2[i]["w2"] * (phase2[i]["p"] - pb2 - b * (phase1[i]["z"] - zb2)) / W2 for i in phase2}
    reps1 = {i: {"stratum": phase1[i].get("stratum", "_")} for i in phase1}
    v1, _, _ = _strata_var(z1, reps1, use_fpc=False)
    v2, _, _ = _strata_var(e2, {i: reps1[i] for i in phase2}, use_fpc=False)
    return {"est": est, "b": b, "var": v1 + v2, "se": math.sqrt(v1 + v2), "v1": v1, "v2": v2}


# ---------------------------------------------------------------------------
# domain estimates by covariate with false-discovery control
# ---------------------------------------------------------------------------

def bh(pvals, q=0.05):
    """Benjamini-Hochberg step-up: returns (rejected flags, adjusted p-values) in input order."""
    m = len(pvals)
    order = sorted(range(m), key=lambda k: pvals[k])
    adj = [0.0] * m
    prev = 1.0
    for rank in range(m, 0, -1):
        k = order[rank - 1]
        prev = min(prev, pvals[k] * m / rank)
        adj[k] = prev
    return [a <= q for a in adj], adj


def _norm_sf(x):
    return 0.5 * math.erfc(x / math.sqrt(2))


def domain_contrasts(repos, regions, covariate, weighting="repo", q=0.05, min_repos=5):
    """For each level of a repository covariate: domain estimate, and the contrast with the
    rest of the population (difference of two domain shares, linearised jointly so that the
    shared strata enter the variance). Two-sided normal p-values, Benjamini-Hochberg over all
    levels tested. Levels with fewer than `min_repos` used repositories are reported, not
    tested."""
    tot = repo_totals(repos, regions)
    levels = sorted({str(r.get(covariate)) for r in repos.values()})
    rows, pv, idx = [], [], []
    for lev in levels:
        din = (lambda r, lev=lev: str(r.get(covariate)) == lev)
        dout = (lambda r, lev=lev: str(r.get(covariate)) != lev)
        a = share(repos, regions, weighting, din, totals=tot)
        b = share(repos, regions, weighting, dout, totals=tot)
        row = {"level": lev, "est": a["est"], "se": a.get("se"), "n_used": a.get("n_used", 0),
               "rest": b["est"], "diff": a["est"] - b["est"] if a.get("n_used") and b.get("n_used") else float("nan")}
        if a.get("n_used", 0) >= min_repos and b.get("n_used", 0) >= min_repos:
            # joint linearisation: z_diff = z_in - z_out
            zd = _domain_scores(repos, tot, weighting, din)
            zo = _domain_scores(repos, tot, weighting, dout)
            z = {i: zd[i] - zo[i] for i in repos}
            v, _, _ = _strata_var(z, repos)
            # second-stage term where f_h > 0.05 (take-all and census strata), as in share();
            # without it a contrast inside such strata had no variance at all (fixed 2026-12-06)
            v += _domain_v2(repos, tot, weighting, din) + _domain_v2(repos, tot, weighting, dout)
            se = math.sqrt(v) if v > 0 else float("nan")
            row["diff_se"] = se
            row["p"] = 2 * _norm_sf(abs(row["diff"]) / se) if se == se and se > 0 else 1.0
            pv.append(row["p"])
            idx.append(len(rows))
        rows.append(row)
    if pv:
        rej, adj = bh(pv, q)
        for k, j in enumerate(idx):
            rows[j]["p_bh"] = adj[k]
            rows[j]["discovery"] = rej[k]
    return rows


def _domain_v2(repos, tot, weighting, dom):
    """Second-stage variance term of one domain's linearised score, summed over repositories
    of strata with f_h > 0.05 (the term share() adds). The two domains of a contrast are
    complements, so each repository contributes to one of them only and the terms add."""
    _, _, fpc = _strata_var({i: 0.0 for i in repos}, repos)
    ind = {i: 1.0 if dom(repos[i]) else 0.0 for i in repos}
    v2 = 0.0
    if weighting == "site":
        den = sum(repos[i]["w"] * ind[i] * tot[i]["N"] for i in repos)
        if den <= 0:
            return 0.0
        R = sum(repos[i]["w"] * ind[i] * tot[i]["Y"] for i in repos) / den
        for i in repos:
            if ind[i] and fpc[repos[i]["stratum"]][0] < 1.0 and tot[i]["N"] > 0:
                v2 += repos[i]["w"] * _within_var_ratio(tot[i], R) * tot[i]["N"] ** 2 / den ** 2
        return v2
    used = [i for i in repos if ind[i] and tot[i]["N"] > 0 and _aval(repos[i], weighting) > 0]
    T = sum(repos[i]["w"] * _aval(repos[i], weighting) for i in used)
    if T <= 0:
        return 0.0
    for i in used:
        if fpc[repos[i]["stratum"]][0] < 1.0:
            p = tot[i]["Y"] / tot[i]["N"]
            v2 += repos[i]["w"] * (_aval(repos[i], weighting) / T) ** 2 * _within_var_ratio(tot[i], p)
    return v2


def _domain_scores(repos, tot, weighting, dom):
    ind = {i: 1.0 if dom(repos[i]) else 0.0 for i in repos}
    if weighting == "site":
        den = sum(repos[i]["w"] * ind[i] * tot[i]["N"] for i in repos)
        R = sum(repos[i]["w"] * ind[i] * tot[i]["Y"] for i in repos) / den
        return {i: repos[i]["w"] * ind[i] * (tot[i]["Y"] - R * tot[i]["N"]) / den for i in repos}
    used = [i for i in repos if ind[i] and tot[i]["N"] > 0 and _aval(repos[i], weighting) > 0]
    T = sum(repos[i]["w"] * _aval(repos[i], weighting) for i in used)
    est = sum(repos[i]["w"] * _aval(repos[i], weighting) * tot[i]["Y"] / tot[i]["N"] for i in used) / T
    z = {i: 0.0 for i in repos}
    for i in used:
        z[i] = repos[i]["w"] * _aval(repos[i], weighting) * (tot[i]["Y"] / tot[i]["N"] - est) / T
    return z


# ---------------------------------------------------------------------------
# label error: double-labelled quarter (D-024)
# ---------------------------------------------------------------------------

CATS = ("none", "y0", "y1")   # candidate is no site / site without / with the property


def error_model(pairs):
    """pairs: [(observed category of the single labeller, adjudicated category, weight)] from
    the double-labelled regions, categories in CATS ('none' on one side = the site exists only
    on the other side). Returns P(true | observed) for observed in {'y0','y1'} and the rate of
    sites missed by a single labeller per observed site, by true category."""
    cnt = defaultdict(float)
    for o, t, w in pairs:
        cnt[(o, t)] += w
    post = {}
    for o in ("y0", "y1"):
        tot = sum(cnt[(o, t)] for t in CATS)
        post[o] = {t: (cnt[(o, t)] / tot if tot else (1.0 if t == o else 0.0)) for t in CATS}
    obs_sites = sum(cnt[(o, t)] for o in ("y0", "y1") for t in CATS)
    miss = {t: (cnt[("none", t)] / obs_sites if obs_sites else 0.0) for t in ("y0", "y1")}
    sens = cnt[("y1", "y1")] / max(1e-12, sum(cnt[(o, "y1")] for o in CATS))
    spec = cnt[("y0", "y0")] / max(1e-12, sum(cnt[(o, "y0")] for o in CATS))
    return {"post": post, "miss": miss, "sens": sens, "spec": spec, "counts": dict(cnt)}


def rogan_gladen(theta_obs, sens, spec):
    """Corrected prevalence (theta_obs + spec - 1)/(sens + spec - 1), clipped to [0, 1]."""
    d = sens + spec - 1
    if d <= 0:
        return float("nan")
    return min(1.0, max(0.0, (theta_obs + spec - 1) / d))


def correct_region(r, sens, spec, rn):
    """Matrix (Rogan-Gladen) correction of one single-labelled region's counts: the property
    among observed sites, y_c = (y - (1 - spec) n)/(sens + spec - 1) clipped to [0, n], then both
    counts scaled by rn = true sites / sites seen by a single labeller (site-existence errors,
    assumed independent of the property)."""
    d = sens + spec - 1
    y = r["y"]
    n = r["n"]
    yc = (y - (1 - spec) * n) / d if d > 0 else y
    return dict(r, y=yc * rn, n=n * rn)      # not clipped here: clipping is per repository


def _share_corrected(repos, regions, weighting):
    tot = repo_totals(repos, regions)
    for o in tot.values():
        o["Y"] = min(max(o["Y"], 0.0), o["N"])
    return share(repos, regions, weighting, totals=tot)


def label_error_sensitivity(repos, regions, pairs, weighting="repo", K=200, seed="label-error"):
    """Sensitivity of an estimate to label error, from the double-labelled quarter (D-024).
    pairs: [(observed category of the single labeller, adjudicated category, repo)] over the
    double-labelled regions (categories in CATS). Regions with r['double'] true already carry
    adjudicated counts and are left alone; the others are corrected with correct_region using
    sensitivity, specificity and the site-existence factor estimated from the pairs; corrected
    repository totals are clipped to 0 <= Yhat_i <= Nhat_i.
    Uncertainty: K cluster-bootstrap replicates of the pairs (resampling repositories) give K
    error models; Rubin's rules combine the K corrected estimates (within = mean linearised
    variance, between = variance of the corrected estimates). Sensitivity and specificity are
    transportable across strata of different prevalence; predictive values are not, which is
    why they are not used to impute."""
    rng = random.Random(seed)

    def model_of(pp):
        m = error_model([(o, t, 1.0) for o, t, _ in pp])
        seen = sum(1 for o, t, _ in pp if o != "none")
        true = sum(1 for o, t, _ in pp if t != "none")
        m["rn"] = true / seen if seen else 1.0
        return m

    base = share(repos, regions, weighting)
    m0 = model_of(pairs)
    point = _share_corrected(repos, [r if r.get("double") else correct_region(r, m0["sens"], m0["spec"], m0["rn"]) for r in regions], weighting)
    byrepo = defaultdict(list)
    for p in pairs:
        byrepo[p[2]].append(p)
    keys = list(byrepo)
    ests, vars_ = [], []
    for _ in range(K):
        pp = []
        for _ in keys:
            pp += byrepo[keys[rng.randrange(len(keys))]]
        m = model_of(pp)
        res = _share_corrected(repos, [r if r.get("double") else correct_region(r, m["sens"], m["spec"], m["rn"]) for r in regions], weighting)
        if res["est"] == res["est"]:
            ests.append(res["est"])
            vars_.append(res["var"])
    K2 = len(ests)
    qbar = sum(ests) / K2
    W = sum(vars_) / K2
    Bv = sum((e - qbar) ** 2 for e in ests) / (K2 - 1) if K2 > 1 else 0.0
    T = W + (1 + 1 / K2) * Bv
    return {"observed": base["est"], "observed_se": base["se"], "est": point["est"], "se": math.sqrt(T),
            "within": W, "between": Bv, "K": K2, "sens": m0["sens"], "spec": m0["spec"], "rn": m0["rn"]}


def _poisson(rng, lam):
    if lam <= 0:
        return 0
    L, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= L:
            return k
        k += 1


# ---------------------------------------------------------------------------
# undetermined sites (D-021)
# ---------------------------------------------------------------------------

def undetermined_bounds(repos, regions, weighting="repo"):
    """Regions carry y, n (determined sites) and yu, nu (undetermined candidates, with their
    labelled property where the labeller recorded one). Returns the estimate with undetermined
    candidates excluded, included as labelled, and the worst-case bounds (all undetermined
    candidates counted as sites with / without the property)."""
    ex = share(repos, regions, weighting)
    inc = share(repos, [dict(r, y=r["y"] + r.get("yu", 0), n=r["n"] + r.get("nu", 0)) for r in regions], weighting)
    lo = share(repos, [dict(r, n=r["n"] + r.get("nu", 0)) for r in regions], weighting)
    hi = share(repos, [dict(r, y=r["y"] + r.get("nu", 0), n=r["n"] + r.get("nu", 0)) for r in regions], weighting)
    return {"excluded": ex, "included": inc, "lower": lo["est"], "upper": hi["est"]}


# ---------------------------------------------------------------------------
# agreement in the double-labelled quarter: reuse analyzers/common/metrics.py
# ---------------------------------------------------------------------------

def double_label_agreement(pairs, clusters=None, categories=None, B=0, seed=20261206):
    """Raw agreement, kappa, AC1 and per-class agreement of the two labellers on the
    double-labelled regions (D-024), with a repository-cluster bootstrap; this is
    analyzers/common/metrics.agreement unchanged (pairs: list of (labeller 1, labeller 2))."""
    import os
    import sys
    here = os.path.dirname(os.path.abspath(__file__))
    common = os.path.join(os.path.dirname(os.path.dirname(here)), "analyzers", "common")
    if common not in sys.path:
        sys.path.insert(0, common)
    import metrics  # noqa: E402
    return metrics.agreement(pairs, categories=categories, clusters=clusters, B=B, seed=seed)
