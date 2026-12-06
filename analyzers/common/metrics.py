#!/usr/bin/env python3
"""Statistics for proxy validation (PLAN.md D5; sampling/design.md 1.2 and 7.2;
prior-work/methods-lessons.md S2-S9). Standard library only.

Library functions (formulas in analyzers/common/docs/validation.md section 5):
  agreement(...)            raw agreement, Cohen's kappa, Gwet's AC1, Krippendorff's alpha
                            (nominal), overall and per class, cluster-bootstrap intervals (S5, S9)
  krippendorff_alpha(...)   nominal alpha for any number of coders with missing values
  correct_shares(...)       misclassification correction of proxy class shares from a labelled
                            calibration sample, stratified by a covariate (S3): the calibration
                            (inverse, predictive-value) estimator and the matrix
                            (generalised Rogan-Gladen) estimator
  correct_shares_ci(...)    the same with a cluster bootstrap over repositories (S5, S6)
  weighted_shares(...)      design-weighted class shares under the per-repository, per-LOC and
                            per-dependents weightings and the pooled per-site share
                            (design.md 1.2), Taylor-linearisation variance for the Hajek
                            ratio with strata and fpc, and a stratified cluster bootstrap
  differential_error(...)   test of differential proxy error across a covariate (PLAN D5,
                            methods-lessons risk 5): weighted homogeneity statistic of
                            P(proxy | truth, group) with a cluster permutation p-value, and
                            error-rate differences with cluster-bootstrap intervals
  load_sample_weights(...)  inclusion probabilities and strata from sampling/pilot-sample/*.csv

Command line: python3 -I analyzers/common/metrics.py {agreement,correct,shares,differential} -h
"""
import argparse
import csv
import json
import math
import os
import random
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import validate as V  # noqa: E402

NAN = float("nan")


def _isnan(x):
    return isinstance(x, float) and math.isnan(x)


# ====================================================================== agreement
def confusion(pairs, weights=None):
    """pairs: list of (a, b). Returns {(a, b): weighted count}."""
    t = defaultdict(float)
    for i, (a, b) in enumerate(pairs):
        t[(a, b)] += 1.0 if weights is None else weights[i]
    return dict(t)


def _kappa_ac1(table, cats):
    """table {(a,b): w} over categories cats. Returns (n, raw, kappa, ac1).
    raw   p_a = sum_k n_kk / n
    kappa (p_a - p_e) / (1 - p_e),  p_e = sum_k p_k. p_.k              (Cohen 1960)
    AC1   (p_a - p_e) / (1 - p_e),  p_e = sum_k pi_k (1 - pi_k) / (q - 1),
          pi_k = (p_k. + p_.k) / 2, q = number of categories          (Gwet 2008)"""
    n = sum(table.values())
    if n <= 0:
        return 0.0, NAN, NAN, NAN
    pa = sum(table.get((k, k), 0.0) for k in cats) / n
    row = {k: sum(table.get((k, j), 0.0) for j in cats) / n for k in cats}
    col = {k: sum(table.get((j, k), 0.0) for j in cats) / n for k in cats}
    pe = sum(row[k] * col[k] for k in cats)
    kappa = (pa - pe) / (1 - pe) if pe < 1 - 1e-12 else NAN
    q = len(cats)
    if q < 2:
        ac1 = NAN
    else:
        pe2 = sum(((row[k] + col[k]) / 2) * (1 - (row[k] + col[k]) / 2) for k in cats) / (q - 1)
        ac1 = (pa - pe2) / (1 - pe2) if pe2 < 1 - 1e-12 else NAN
    return n, pa, kappa, ac1


def krippendorff_alpha(units, weights=None):
    """Nominal Krippendorff's alpha. units: list of lists of values (None = missing), one
    list per unit (site), one value per coder. Units with fewer than two values are not
    pairable and are dropped. Coincidence matrix o_ck = sum_u w_u * (pairs (c,k) in u) /
    (m_u - 1); n_c = sum_k o_ck; n = sum_c n_c;
    alpha = 1 - (n - 1) * sum_{c != k} o_ck / sum_{c != k} n_c n_k   (Krippendorff 2004, ch. 11).
    With weights the (n - 1) small-sample factor uses the weighted n (an approximation)."""
    o = defaultdict(float)
    for i, u in enumerate(units):
        vals = [v for v in u if v is not None]
        m = len(vals)
        if m < 2:
            continue
        w = 1.0 if weights is None else weights[i]
        for x in range(m):
            for y in range(m):
                if x != y:
                    o[(vals[x], vals[y])] += w / (m - 1)
    cats = sorted({c for c, _ in o} | {k for _, k in o}, key=str)
    nc = {c: sum(o.get((c, k), 0.0) for k in cats) for c in cats}
    n = sum(nc.values())
    if n <= 1:
        return NAN
    do = sum(v for (c, k), v in o.items() if c != k)
    de = sum(nc[c] * nc[k] for c in cats for k in cats if c != k)
    if de <= 0:
        return NAN   # one category only: alpha undefined
    return 1 - (n - 1) * do / de


def _per_class(table, cats):
    """One-versus-rest 2x2 tables per class c: a = n_cc, b = n_c. - a, c = n_.c - a, d = rest.
    specific agreement (positive) = 2a / (2a + b + c)   (Fleiss 1975; Cicchetti & Feinstein 1990)."""
    out = {}
    for c in cats:
        bt = defaultdict(float)
        for (a, b), w in table.items():
            bt[(a == c, b == c)] += w
        a = bt[(True, True)]
        b = bt[(True, False)]
        cc = bt[(False, True)]
        n, raw, kappa, ac1 = _kappa_ac1(dict(bt), [True, False])
        out[c] = {"n_rater_a": a + b, "n_rater_b": a + cc, "both": a,
                  "specific_agreement": (2 * a / (2 * a + b + cc)) if (2 * a + b + cc) > 0 else NAN,
                  "kappa": kappa, "ac1": ac1}
    return out


def _agreement_point(pairs, cats, weights):
    table = confusion(pairs, weights)
    n, raw, kappa, ac1 = _kappa_ac1(table, cats)
    alpha = krippendorff_alpha([[a, b] for a, b in pairs], weights)
    return table, {"n": n, "raw": raw, "kappa": kappa, "ac1": ac1, "alpha": alpha}, _per_class(table, cats)


def cluster_bootstrap(n_items, stat, clusters=None, strata=None, B=1000, seed=20261206):
    """Resample clusters with replacement (within strata if given), keeping all items of a
    drawn cluster; `stat(indices)` returns a dict of named numbers. Returns {name: [values]}.
    clusters=None: every item is its own cluster (ordinary bootstrap)."""
    rng = random.Random(seed)
    clusters = list(range(n_items)) if clusters is None else clusters
    strata = [0] * n_items if strata is None else strata
    members = defaultdict(list)
    cl_stratum = {}
    for i in range(n_items):
        members[clusters[i]].append(i)
        cl_stratum.setdefault(clusters[i], strata[i])
    by_stratum = defaultdict(list)
    for c, h in cl_stratum.items():
        by_stratum[h].append(c)
    for h in by_stratum:
        by_stratum[h].sort(key=str)
    out = defaultdict(list)
    for _ in range(B):
        idx = []
        for h in sorted(by_stratum, key=str):
            cl = by_stratum[h]
            for _ in range(len(cl)):
                idx.extend(members[cl[rng.randrange(len(cl))]])
        for k, v in stat(idx).items():
            out[k].append(v)
    return dict(out)


def percentile_ci(values, level=0.95):
    v = sorted(x for x in values if x is not None and not _isnan(x))
    if not v:
        return NAN, NAN
    lo_q, hi_q = (1 - level) / 2, 1 - (1 - level) / 2

    def q(p):
        pos = p * (len(v) - 1)
        i = int(math.floor(pos))
        j = min(i + 1, len(v) - 1)
        return v[i] + (v[j] - v[i]) * (pos - i)
    return q(lo_q), q(hi_q)


def agreement(pairs, categories=None, weights=None, clusters=None, strata=None, B=0, seed=20261206, level=0.95):
    """Agreement between two raters (or a proxy and a reference) on a nominal field.
    pairs: list of (a, b); unknown is an ordinary category (schema.md 2.3 rule 4).
    categories: the scale (q for AC1 depends on it); default the observed union.
    weights: design weights per pair (optional). clusters: repository per pair, for the
    cluster bootstrap (methods-lessons S5). B: bootstrap replicates (0 = no intervals)."""
    cats = list(categories) if categories else sorted({a for a, _ in pairs} | {b for _, b in pairs}, key=str)
    table, overall, per = _agreement_point(pairs, cats, weights)
    res = {"n_pairs": len(pairs), "categories": cats, "confusion": _table_nested(table, cats),
           "overall": {k: {"est": v} for k, v in overall.items() if k != "n"}, "per_class": per,
           "weighted": weights is not None,
           "interval": None}
    res["overall"]["n"] = overall["n"]
    if B and pairs:
        def stat(idx):
            p = [pairs[i] for i in idx]
            w = None if weights is None else [weights[i] for i in idx]
            _, ov, pc = _agreement_point(p, cats, w)
            d = {("overall", k): v for k, v in ov.items() if k != "n"}
            for c, s in pc.items():
                for k in ("specific_agreement", "kappa", "ac1"):
                    d[("class", c, k)] = s[k]
            return d
        boot = cluster_bootstrap(len(pairs), stat, clusters, strata, B, seed)
        for k, vals in boot.items():
            lo, hi = percentile_ci(vals, level)
            if k[0] == "overall":
                res["overall"][k[1]]["ci"] = [lo, hi]
            else:
                res["per_class"][k[1]][k[2] + "_ci"] = [lo, hi]
        res["interval"] = {"method": "cluster percentile bootstrap" if clusters is not None else
                           "percentile bootstrap (sites independent)", "B": B, "level": level, "seed": seed}
    return res


def _table_nested(table, cats):
    return {str(a): {str(b): table.get((a, b), 0.0) for b in cats if table.get((a, b), 0.0)} for a in cats}


# ====================================================================== linear algebra
def solve(A, b):
    """Gaussian elimination with partial pivoting; A square (list of rows)."""
    n = len(A)
    M = [list(map(float, A[i])) + [float(b[i])] for i in range(n)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        if abs(M[p][c]) < 1e-14:
            raise ZeroDivisionError("singular matrix")
        M[c], M[p] = M[p], M[c]
        for r in range(n):
            if r != c:
                f = M[r][c] / M[c][c]
                if f:
                    for k in range(c, n + 1):
                        M[r][k] -= f * M[c][k]
    return [M[i][n] / M[i][i] for i in range(n)]


def inverse(A):
    n = len(A)
    cols = [solve(A, [1.0 if i == j else 0.0 for i in range(n)]) for j in range(n)]
    return [[cols[j][i] for j in range(n)] for i in range(n)]


def norm1(A):
    return max(sum(abs(A[i][j]) for i in range(len(A))) for j in range(len(A[0])))


def cond1(A):
    try:
        return norm1(A) * norm1(inverse(A))
    except ZeroDivisionError:
        return math.inf


# ====================================================================== misclassification correction
def _weighted_cells(calib):
    cells = defaultdict(float)
    for s in calib:
        cells[(s["proxy"], s["truth"])] += s.get("weight", 1.0)
    return cells


def _calibration_estimate(proxy_tot, calib, classes, fallback_cells=None):
    """Inverse (calibration / predictive-value) estimator within one stratum:
       pi_c = sum_j p_j * P(truth = c | proxy = j),  p_j = proxy share of class j,
       P(c | j) = sum w [proxy=j, truth=c] / sum w [proxy=j]  (design-weighted).
    Proxy classes with no calibration sites fall back to the pooled cells (warning)."""
    cells = _weighted_cells(calib)
    warns = []
    N = sum(proxy_tot.values())
    est = {c: 0.0 for c in classes}
    for j, Nj in proxy_tot.items():
        if Nj <= 0:
            continue
        src = cells
        den = sum(cells.get((j, c), 0.0) for c in classes)
        if den <= 0 and fallback_cells is not None:
            src = fallback_cells
            den = sum(fallback_cells.get((j, c), 0.0) for c in classes)
            warns.append(f"proxy class {j}: no calibration sites in stratum, pooled P(truth|proxy) used")
        if den <= 0:
            warns.append(f"proxy class {j}: no calibration sites at all; its {Nj:g} sites are dropped")
            N -= Nj
            continue
        for c in classes:
            est[c] += Nj * src.get((j, c), 0.0) / den
    shares = {c: (est[c] / N if N > 0 else NAN) for c in classes}
    return shares, N, warns


def _matrix_estimate(proxy_tot, calib, classes, proxy_classes):
    """Matrix (generalised Rogan-Gladen) estimator within one stratum:
       M[c][j] = P(proxy = j | truth = c) = sum w [truth=c, proxy=j] / sum w [truth=c]
       solve  sum_c M[c][j] pi_c = p_j  for all j  (square: exact; proxy has extra classes such
       as `unknown`: least squares through the normal equations). Returns the raw solution
       (may leave [0, 1]) and the solution clipped at 0 and renormalised, with the 1-norm
       condition number of the system (methods-lessons S3 warns about rare classes)."""
    cells = _weighted_cells(calib)
    warns = []
    N = sum(proxy_tot.values())
    p = [proxy_tot.get(j, 0.0) / N if N > 0 else 0.0 for j in proxy_classes]
    M = []
    for c in classes:
        den = sum(cells.get((j, c), 0.0) for j in proxy_classes)
        if den <= 0:
            warns.append(f"true class {c}: absent from calibration; matrix row set to identity")
            M.append([1.0 if j == c else 0.0 for j in proxy_classes])
        else:
            M.append([cells.get((j, c), 0.0) / den for j in proxy_classes])
    A = [[M[ci][ji] for ci in range(len(classes))] for ji in range(len(proxy_classes))]   # J x C
    try:
        if len(proxy_classes) == len(classes):
            raw = solve(A, p)
            cond = cond1(A)
        else:
            AtA = [[sum(A[k][i] * A[k][j] for k in range(len(A))) for j in range(len(classes))]
                   for i in range(len(classes))]
            Atp = [sum(A[k][i] * p[k] for k in range(len(A))) for i in range(len(classes))]
            raw = solve(AtA, Atp)
            cond = cond1(AtA)
    except ZeroDivisionError:
        warns.append("misclassification matrix is singular; matrix estimator undefined")
        return {c: NAN for c in classes}, {c: NAN for c in classes}, math.inf, N, warns
    clipped = [max(0.0, x) for x in raw]
    s = sum(clipped)
    if any(x < -1e-9 or x > 1 + 1e-9 for x in raw):
        warns.append("matrix estimate left [0,1]; clipped and renormalised")
    return ({c: raw[i] for i, c in enumerate(classes)},
            {c: (clipped[i] / s if s > 0 else NAN) for i, c in enumerate(classes)}, cond, N, warns)


def correct_shares(proxy, calib, classes, proxy_classes=None, method="calibration", stratify=True):
    """Corrected shares of the true classes among proxy-detected sites.
    proxy: list of {"stratum", "proxy", "weight"} (one per proxy-detected site; weight = the
           site's population weight, e.g. 1 / pi_i of its repository; default 1).
    calib: list of {"stratum", "proxy", "truth", "weight"} (labelled sites; weight =
           1 / pi_j from the label sample, so the weighted calibration sample represents the
           proxy-detected sites).
    method: "calibration" (inverse) or "matrix"; stratify: estimate the error structure
    within each stratum and combine with the stratum's proxy totals (methods-lessons S3).
    Returns {"shares", "naive" (uncorrected proxy shares), "by_stratum", "warnings"}."""
    proxy_classes = list(proxy_classes) if proxy_classes else sorted({s["proxy"] for s in proxy} |
                                                                     {s["proxy"] for s in calib}, key=str)
    strata = sorted({s.get("stratum", "_") for s in proxy}, key=str) if stratify else ["_all"]
    pooled_cells = _weighted_cells(calib)
    by = {}
    total = {c: 0.0 for c in classes}
    Ntot = 0.0
    warns = []
    naive = defaultdict(float)
    for s in proxy:
        naive[s["proxy"]] += s.get("weight", 1.0)
    nsum = sum(naive.values())
    for h in strata:
        ph = [s for s in proxy if not stratify or s.get("stratum", "_") == h]
        ch = [s for s in calib if not stratify or s.get("stratum", "_") == h]
        tot = defaultdict(float)
        for s in ph:
            tot[s["proxy"]] += s.get("weight", 1.0)
        if method == "calibration":
            sh, N, w = _calibration_estimate(tot, ch, classes, pooled_cells if stratify else None)
            by[h] = {"shares": sh, "N": N}
        elif method == "matrix":
            raw, sh, cond, N, w = _matrix_estimate(tot, ch, classes, proxy_classes)
            by[h] = {"shares": sh, "raw": raw, "condition_1norm": cond, "N": N}
        else:
            raise ValueError(method)
        warns += [f"[{h}] {x}" for x in w]
        if not any(_isnan(v) for v in sh.values()):
            for c in classes:
                total[c] += N * sh[c]
            Ntot += N
    return {"method": method, "stratified": stratify, "classes": list(classes), "proxy_classes": proxy_classes,
            "shares": {c: (total[c] / Ntot if Ntot > 0 else NAN) for c in classes},
            "naive": {j: naive[j] / nsum for j in proxy_classes} if nsum else {},
            "by_stratum": by, "warnings": warns}


def correct_shares_ci(proxy, calib, classes, proxy_classes=None, method="calibration", stratify=True,
                      B=1000, seed=20261206, level=0.95):
    """correct_shares plus a cluster bootstrap: repositories (key "cluster") are resampled
    with replacement within strata, carrying both their proxy sites and their calibration
    sites, so the interval includes calibration and sampling error (methods-lessons S5,
    S6). A repository must belong to one stratum."""
    point = correct_shares(proxy, calib, classes, proxy_classes, method, stratify)
    pc = point["proxy_classes"]
    clusters = sorted({s["cluster"] for s in proxy} | {s["cluster"] for s in calib}, key=str)
    cl_stratum = {}
    for s in proxy + calib:
        cl_stratum.setdefault(s["cluster"], s.get("stratum", "_"))
    p_by = defaultdict(list)
    c_by = defaultdict(list)
    for s in proxy:
        p_by[s["cluster"]].append(s)
    for s in calib:
        c_by[s["cluster"]].append(s)
    rng = random.Random(seed)
    groups = defaultdict(list)
    for c in clusters:
        groups[cl_stratum[c]].append(c)
    boots = defaultdict(list)
    for _ in range(B):
        P, C = [], []
        for h in sorted(groups, key=str):
            g = groups[h]
            for _ in range(len(g)):
                c = g[rng.randrange(len(g))]
                P += p_by[c]
                C += c_by[c]
        r = correct_shares(P, C, classes, pc, method, stratify)
        for k, v in r["shares"].items():
            boots[k].append(v)
    point["ci"] = {k: list(percentile_ci(v, level)) for k, v in boots.items()}
    point["interval"] = {"method": "stratified cluster percentile bootstrap", "B": B, "level": level, "seed": seed}
    return point


# ====================================================================== design-weighted shares
def canonical_repo(u):
    """Light canonicalisation for matching record `repo` to sample rows (lower case, no
    scheme differences, no trailing '/' or '.git'). sampling/scripts/common.py has the
    authoritative version; this one only needs to make equal URLs compare equal."""
    u = (u or "").strip()
    low = u.lower()
    for p in ("https://", "http://"):
        if low.startswith(p):
            low = low[len(p):]
    low = low.removeprefix("www.").rstrip("/")
    if low.endswith(".git"):
        low = low[:-4]
    return low


def load_sample_weights(paths, outcomes=("SELECTED", "OK", "BUILD-FAIL"), pi_column="pi_i"):
    """Reads sampling/pilot-sample/*.csv or pilot/units.csv (design.md 6.5 columns). Returns
    {canonical repo: {"pi", "w", "stratum", "N_h", "n_h", "language", "file"}} for rows with an
    inclusion probability and an outcome in `outcomes`. pi_column="phase2_pi" (pilot/units.csv)
    gives the phase-2 (full analyzer) inclusion probability pi_i * m_h / n_h (design.md 7.1);
    the weight is then 1 / phase2_pi."""
    out = {}
    for p in paths:
        with open(p, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("outcome") not in outcomes or not row.get(pi_column):
                    continue
                pi = float(row[pi_column])
                info = {"pi": pi, "w": float(row["w_i"]) if (row.get("w_i") and pi_column == "pi_i") else 1 / pi,
                        "stratum": f"{row.get('language')}|{row.get('stratum')}",
                        "N_h": float(row["N_h"]) if row.get("N_h") else None,
                        "n_h": float(row["n_h"]) if row.get("n_h") else None,
                        "language": row.get("language"), "file": os.path.basename(p)}
                for k in ("unit_key", "repository_url"):
                    if row.get(k):
                        out[canonical_repo(row[k])] = info
    return out


WEIGHTINGS = ("repo", "loc", "dependents", "site")


def _ratio_terms(r, c, weighting):
    n = sum(r["counts"].values())
    y = r["counts"].get(c, 0.0)
    if weighting == "repo":
        return (y / n if n else 0.0), (1.0 if n else 0.0)
    if weighting == "loc":
        L = r.get("L")
        return (L * y / n if n else 0.0), (L if n else 0.0)
    if weighting == "dependents":
        D = r.get("D")
        return (D * y / n if n else 0.0), (D if n else 0.0)
    if weighting == "site":
        return y, n
    raise ValueError(weighting)


def _hajek(repos, c, weighting):
    num = den = 0.0
    for r in repos:
        y, x = _ratio_terms(r, c, weighting)
        num += r["w"] * y
        den += r["w"] * x
    return num / den if den > 0 else NAN, den


def weighted_shares(repos, classes, weightings=WEIGHTINGS, B=0, seed=20261206, level=0.95, fpc_threshold=0.05):
    """Design-weighted class shares (sampling/design.md 1.2, Hajek / ratio form):
      repo:       sum_s w_i p_i / sum_s w_i              (repos with n_i > 0), p_i = y_ic / n_i
      loc:        sum_s w_i L_i p_i / sum_s w_i L_i
      dependents: sum_s w_i D_i p_i / sum_s w_i D_i
      site:       sum_s w_i y_ic / sum_s w_i n_i          (pooled per-site, secondary)
    repos: list of {"repo", "stratum", "w", "N_h" (optional), "L", "D", "counts": {class: y}}.
    `counts` may be fractional (corrected counts from correct_repo_counts).
    Variance: Taylor linearisation, z_i = w_i (y_i - R x_i) / sum w x, stratified
    with-replacement approximation var = sum_h (1 - f_h) n_h/(n_h - 1) sum_i (z_i - zbar_h)^2,
    f_h = n_h / N_h applied only where it exceeds `fpc_threshold` (design.md 1.2). Strata
    with one sampled repository contribute nothing and are listed in `warnings`.
    B > 0 adds a stratified cluster (repository) bootstrap percentile interval."""
    res = {"classes": list(classes), "estimates": {}, "warnings": []}
    strata = defaultdict(list)
    for r in repos:
        strata[r.get("stratum", "_")].append(r)
    singles = [h for h, rs in strata.items() if len(rs) < 2]
    if singles:
        res["warnings"].append(f"strata with one sampled repository (no variance contribution): {sorted(singles, key=str)}")
    for wt in weightings:
        if wt == "loc" and any(r.get("L") is None for r in repos):
            res["warnings"].append("weighting loc skipped: some repositories lack L")
            continue
        if wt == "dependents" and any(r.get("D") is None for r in repos):
            res["warnings"].append("weighting dependents skipped: some repositories lack D")
            continue
        est = {}
        for c in classes:
            R, den = _hajek(repos, c, wt)
            var = 0.0
            if den > 0:
                for h, rs in strata.items():
                    nh = len(rs)
                    if nh < 2:
                        continue
                    z = []
                    for r in rs:
                        y, x = _ratio_terms(r, c, wt)
                        z.append(r["w"] * (y - R * x) / den)
                    zb = sum(z) / nh
                    Nh = rs[0].get("N_h")
                    f = nh / Nh if Nh else 0.0
                    if f <= fpc_threshold:
                        f = 0.0
                    var += (1 - f) * nh / (nh - 1) * sum((zi - zb) ** 2 for zi in z)
            est[c] = {"est": R, "se_linearised": math.sqrt(var) if den > 0 else NAN}
        res["estimates"][wt] = est
    if B:
        idx_cl = [r["repo"] for r in repos]
        idx_st = [r.get("stratum", "_") for r in repos]

        def stat(idx):
            sub = [repos[i] for i in idx]
            d = {}
            for wt in res["estimates"]:
                for c in classes:
                    d[f"{wt}|{c}"] = _hajek(sub, c, wt)[0]
            return d
        boot = cluster_bootstrap(len(repos), stat, idx_cl, idx_st, B, seed)
        for k, v in boot.items():
            wt, c = k.split("|", 1)
            res["estimates"][wt][c]["ci_bootstrap"] = list(percentile_ci(v, level))
        res["interval"] = {"method": "stratified cluster percentile bootstrap", "B": B, "level": level, "seed": seed}
    return res


def correct_repo_counts(repo_proxy_counts, calib, classes, stratum_of, method="calibration"):
    """Corrected per-repository class counts: y_ic = sum_j M_ij P_h(i)(truth=c | proxy=j),
    with P estimated from the calibration sample within the repository's stratum h(i)
    (pooled where a cell is empty). The result feeds weighted_shares, so the correction
    composes with every weighting. Only the calibration method is supported here."""
    if method != "calibration":
        raise ValueError("correct_repo_counts supports method='calibration' only")
    pooled = _weighted_cells(calib)
    by_h = defaultdict(list)
    for s in calib:
        by_h[s.get("stratum", "_")].append(s)
    cells_h = {h: _weighted_cells(v) for h, v in by_h.items()}
    out = {}
    for repo, counts in repo_proxy_counts.items():
        cells = cells_h.get(stratum_of(repo), {})
        y = {c: 0.0 for c in classes}
        for j, m in counts.items():
            src = cells
            den = sum(cells.get((j, c), 0.0) for c in classes)
            if den <= 0:
                src = pooled
                den = sum(pooled.get((j, c), 0.0) for c in classes)
            if den <= 0:
                continue
            for c in classes:
                y[c] += m * src.get((j, c), 0.0) / den
        out[repo] = y
    return out


# ====================================================================== differential error
def _homogeneity_stat(sites, groups):
    """T = sum over true classes c of the chi-square homogeneity statistic of the
    (group x proxy class) table of weighted counts among sites with truth c:
    sum_g sum_j (O_gcj - E_gcj)^2 / E_gcj, E_gcj = O_gc. O_.cj / O_..c"""
    O = defaultdict(float)
    for s, g in zip(sites, groups):
        O[(g, s["truth"], s["proxy"])] += s.get("weight", 1.0)
    T = 0.0
    truths = {t for _, t, _ in O}
    gs = sorted({g for g, _, _ in O}, key=str)
    js = sorted({j for _, _, j in O}, key=str)
    for c in truths:
        tot = sum(O[(g, c, j)] for g in gs for j in js)
        if tot <= 0:
            continue
        for g in gs:
            rg = sum(O[(g, c, j)] for j in js)
            for j in js:
                cj = sum(O[(gg, c, j)] for gg in gs)
                E = rg * cj / tot
                if E > 0:
                    T += (O[(g, c, j)] - E) ** 2 / E
    return T


def _error_rate(sites):
    w = sum(s.get("weight", 1.0) for s in sites)
    e = sum(s.get("weight", 1.0) for s in sites if s["proxy"] != s["truth"])
    return e / w if w > 0 else NAN


def differential_error(calib, covariate="stratum", permutations=2000, B=0, seed=20261206, level=0.95,
                       cluster_level=True):
    """Does proxy error differ across a covariate (PLAN.md D5, last bullet)?
    calib: labelled sites {"cluster", "proxy", "truth", "weight", <covariate>}.
    Statistic: _homogeneity_stat, i.e. H0: P(proxy | truth, group) is the same in every
    group. p-value: permutation of the covariate over repositories (cluster_level=True,
    requires a repository-level covariate such as build status), which keeps sites of a
    repository together and so respects clustering; cluster_level=False permutes sites
    (only valid if sites are independent). Also reports the weighted error rate
    P(proxy != truth) and per-class sensitivity per group, and with B > 0 a cluster-bootstrap
    interval for the difference of error rates between the first two groups."""
    rng = random.Random(seed)
    groups = [s[covariate] for s in calib]
    gs = sorted(set(groups), key=str)
    T_obs = _homogeneity_stat(calib, groups)
    res = {"covariate": covariate, "groups": gs, "statistic": T_obs, "n_sites": len(calib)}
    if cluster_level:
        cl_g = {}
        for s in calib:
            if cl_g.setdefault(s["cluster"], s[covariate]) != s[covariate]:
                raise ValueError("covariate varies within a repository; use cluster_level=False")
        cls = sorted(cl_g, key=str)
        labels = [cl_g[c] for c in cls]
        hits = 0
        for _ in range(permutations):
            perm = labels[:]
            rng.shuffle(perm)
            m = dict(zip(cls, perm))
            if _homogeneity_stat(calib, [m[s["cluster"]] for s in calib]) >= T_obs - 1e-12:
                hits += 1
        res["permutation"] = "repositories"
    else:
        hits = 0
        for _ in range(permutations):
            perm = groups[:]
            rng.shuffle(perm)
            if _homogeneity_stat(calib, perm) >= T_obs - 1e-12:
                hits += 1
        res["permutation"] = "sites (assumes independence)"
    res["p_value"] = (hits + 1) / (permutations + 1)
    res["permutations"] = permutations
    res["by_group"] = {}
    for g in gs:
        sub = [s for s in calib if s[covariate] == g]
        sens = {}
        for c in sorted({s["truth"] for s in sub}, key=str):
            sc = [s for s in sub if s["truth"] == c]
            w = sum(s.get("weight", 1.0) for s in sc)
            sens[c] = sum(s.get("weight", 1.0) for s in sc if s["proxy"] == c) / w if w else NAN
        res["by_group"][g] = {"n": len(sub), "error_rate": _error_rate(sub), "sensitivity": sens}
    if B and len(gs) >= 2:
        g0, g1 = gs[0], gs[1]

        def stat(idx):
            sub = [calib[i] for i in idx]
            return {"diff": _error_rate([s for s in sub if s[covariate] == g1]) -
                    _error_rate([s for s in sub if s[covariate] == g0])}
        boot = cluster_bootstrap(len(calib), stat, [s["cluster"] for s in calib], groups if cluster_level else None,
                                 B, seed)
        res["error_rate_difference"] = {"groups": [g1, g0],
                                        "est": res["by_group"][g1]["error_rate"] - res["by_group"][g0]["error_rate"],
                                        "ci": list(percentile_ci(boot["diff"], level)), "B": B}
    return res


# ====================================================================== command line
def _read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _num(x, default=1.0):
    return float(x) if x not in (None, "") else default


def _dump(obj, out):
    txt = json.dumps(obj, indent=1, default=lambda o: None if _isnan(o) else str(o),
                     allow_nan=True).replace("NaN", "null").replace("Infinity", "null")
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(txt + "\n")
    else:
        print(txt)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("agreement", help="agreement between two raters on one field")
    a.add_argument("--pairs", help="CSV with columns a,b and optional cluster,weight,stratum")
    a.add_argument("--records-a", help="records/labels file A (matched to B by exact anchor)")
    a.add_argument("--records-b")
    a.add_argument("--field", default="needed_class",
                   help="with --records-*: a field id of compare.py pairwise mode, e.g. needed_class, "
                        "required.access, consumption.mode")
    a.add_argument("--categories", help="comma-separated scale (sets q for AC1)")
    a.add_argument("--bootstrap", type=int, default=1000)
    a.add_argument("--seed", type=int, default=20261206)
    a.add_argument("--out")
    c = sub.add_parser("correct", help="misclassification-corrected class shares")
    c.add_argument("--proxy", required=True, help="CSV: cluster,stratum,proxy[,weight] (one row per proxy site)")
    c.add_argument("--calib", required=True, help="CSV: cluster,stratum,proxy,truth[,weight]")
    c.add_argument("--classes", help="comma-separated true classes (default: observed truths)")
    c.add_argument("--method", choices=["calibration", "matrix", "both"], default="both")
    c.add_argument("--no-stratify", action="store_true")
    c.add_argument("--bootstrap", type=int, default=1000)
    c.add_argument("--seed", type=int, default=20261206)
    c.add_argument("--out")
    s = sub.add_parser("shares", help="design-weighted class shares under the three weightings")
    s.add_argument("--counts", help="CSV: repo,class,count")
    s.add_argument("--records", nargs="*", help="records files; class = needed class of each site")
    s.add_argument("--primary", action="store_true", help="with --records: only src, non-vendored, non-generated")
    s.add_argument("--sample", nargs="+", required=True, help="sampling/pilot-sample/*.csv")
    s.add_argument("--pi-column", default="pi_i", help="pi_i, or phase2_pi with pilot/units.csv")
    s.add_argument("--covariates", help="CSV: repo,L,D (lines of code, dependents)")
    s.add_argument("--bootstrap", type=int, default=1000)
    s.add_argument("--seed", type=int, default=20261206)
    s.add_argument("--out")
    d = sub.add_parser("differential", help="test for differential proxy error across a covariate")
    d.add_argument("--calib", required=True, help="CSV: cluster,proxy,truth[,weight],<covariate>")
    d.add_argument("--covariate", required=True)
    d.add_argument("--site-level", action="store_true", help="covariate varies within repositories")
    d.add_argument("--permutations", type=int, default=2000)
    d.add_argument("--bootstrap", type=int, default=1000)
    d.add_argument("--seed", type=int, default=20261206)
    d.add_argument("--out")
    args = ap.parse_args(argv)

    if args.cmd == "agreement":
        cats = args.categories.split(",") if args.categories else None
        if args.pairs:
            rows = _read_csv(args.pairs)
            pairs = [(r["a"], r["b"]) for r in rows]
            w = [_num(r.get("weight")) for r in rows] if rows and "weight" in rows[0] else None
            cl = [r["cluster"] for r in rows] if rows and "cluster" in rows[0] else None
            st = [r["stratum"] for r in rows] if rows and "stratum" in rows[0] else None
        else:
            import compare as C
            A, Bv = V.load_records(args.records_a), V.load_records(args.records_b)
            pairs, cl = C.field_pairs(A, Bv, args.field)
            w = st = None
        _dump(agreement(pairs, cats, w, cl, st, args.bootstrap, args.seed), args.out)
    elif args.cmd == "correct":
        P = [{"cluster": r["cluster"], "stratum": r.get("stratum", "_"), "proxy": r["proxy"],
              "weight": _num(r.get("weight"))} for r in _read_csv(args.proxy)]
        Cb = [{"cluster": r["cluster"], "stratum": r.get("stratum", "_"), "proxy": r["proxy"], "truth": r["truth"],
               "weight": _num(r.get("weight"))} for r in _read_csv(args.calib)]
        classes = args.classes.split(",") if args.classes else sorted({x["truth"] for x in Cb})
        methods = ["calibration", "matrix"] if args.method == "both" else [args.method]
        out = {}
        for m in methods:
            if args.bootstrap:
                out[m] = correct_shares_ci(P, Cb, classes, None, m, not args.no_stratify, args.bootstrap, args.seed)
            else:
                out[m] = correct_shares(P, Cb, classes, None, m, not args.no_stratify)
        _dump(out, args.out)
    elif args.cmd == "shares":
        wmap = load_sample_weights(args.sample, pi_column=args.pi_column)
        counts = defaultdict(lambda: defaultdict(float))
        if args.counts:
            for r in _read_csv(args.counts):
                counts[canonical_repo(r["repo"])][r["class"]] += float(r["count"])
        for p in args.records or []:
            for rec in V.load_records(p):
                if rec.get("record_type") != "site":
                    continue
                ctx = rec.get("context") or {}
                if args.primary and (ctx.get("code_role", "src") != "src" or ctx.get("vendored") or ctx.get("generated")):
                    continue
                counts[canonical_repo(rec.get("repo"))][V.needed_class(rec)] += 1
        cov = {canonical_repo(r["repo"]): r for r in _read_csv(args.covariates)} if args.covariates else {}
        repos, missing = [], []
        for repo, cnt in counts.items():
            info = wmap.get(repo)
            if info is None:
                missing.append(repo)
                continue
            cv = cov.get(repo, {})
            repos.append({"repo": repo, "stratum": info["stratum"], "w": info["w"], "N_h": info["N_h"],
                          "L": _num(cv.get("L"), None), "D": _num(cv.get("D"), None), "counts": dict(cnt)})
        classes = sorted({c for r in repos for c in r["counts"]}, key=lambda c: V.CLASSES.index(c)
                         if c in V.CLASSES else 99)
        res = weighted_shares(repos, classes, B=args.bootstrap, seed=args.seed)
        res["repos_without_weight"] = missing
        _dump(res, args.out)
    elif args.cmd == "differential":
        rows = _read_csv(args.calib)
        Cb = [{"cluster": r["cluster"], "proxy": r["proxy"], "truth": r["truth"], "weight": _num(r.get("weight")),
               args.covariate: r[args.covariate]} for r in rows]
        _dump(differential_error(Cb, args.covariate, args.permutations, args.bootstrap, args.seed,
                                 cluster_level=not args.site_level), args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
