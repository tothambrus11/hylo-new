"""Sample-size and allocation calculations for the main study (sampling-plan.md).

Variance model for a per-repository share in one language (variance components, sites within
regions within repositories):

    V(theta_R) ~= sum_h W_h^2 [ (1 - f_h) S_b,h^2 + Vw_h(m) ] / n_h * deff_w

    S_b,h^2   between-repository variance of the true repository share p_i in stratum h
    Vw_h(m)   expected within-repository variance of phat_i when m regions are labelled:
              Vw(m) = p(1-p) / (m * t) * (1 + (t - 1) rho_r)
              with t traversal sites per labelled region and rho_r the intra-region correlation
    W_h       stratum share of the weighting variable (N_h / N for per repository)
    deff_w    extra design effect from unequal weights inside strata (Kish), 1 for SRS strata

Standard library only."""
import math

Z95 = 1.959963984540054


def within_var(p, m, t, rho_r=0.0):
    """Expected V(phat_i | i) with m regions, t traversal sites per region on average."""
    if m <= 0 or t <= 0:
        return float("inf")
    return p * (1 - p) / (m * t) * (1 + (t - 1) * rho_r)


def p_no_site(m, q0):
    """Probability that none of m labelled regions holds a traversal site, q0 being the
    share of regions without one (independent draws)."""
    return q0 ** m


def unit_var(Sb2, p, m, t, rho_r=0.0):
    return Sb2 + within_var(p, m, t, rho_r)


def half_width(var, z=Z95):
    return z * math.sqrt(var)


def n_for_half_width(S2, e, z=Z95, N=None, deff=1.0):
    """Simple random sample size so that z * sqrt(deff * S2 / n (1 - n/N)) <= e."""
    n0 = z * z * S2 * deff / (e * e)
    if N:
        return n0 / (1 + n0 / N)
    return n0


def stratified_var(strata, n_alloc, weighting="W"):
    """strata: {h: {"W": W_h, "S2": unit variance, "N": N_h (optional), "certainty": bool}}.
    n_alloc: {h: n_h}. Variance of the stratified mean with fpc on the between part where
    "S2b" is given separately (then S2 = S2b + Vw)."""
    v = 0.0
    for h, s in strata.items():
        n = n_alloc.get(h, 0)
        if n <= 0:
            continue
        S2b = s.get("S2b", s["S2"])
        Vw = s["S2"] - S2b
        N = s.get("N")
        f = min(1.0, n / N) if N else 0.0
        v += s["W"] ** 2 * ((1 - f) * S2b + Vw) / n
    return v


def allocate(strata, n_total, q=1.0, use_S=True, n_min=0, certainty=None):
    """Power allocation n_h proportional to W_h^q S_h (Bankier 1988, **unverified** citation
    from memory; q = 1 with S gives Neyman allocation, q = 1 without S proportional,
    q = 0.5 the compromise of sampling/design.md 6.3). Certainty strata get N_h. A minimum
    per stratum and the cap n_h <= N_h are honoured by iterative reallocation."""
    alloc = {}
    rest = dict(strata)
    total = n_total
    if certainty:
        for h in certainty:
            alloc[h] = int(strata[h]["N"])
            total -= alloc[h]
            rest.pop(h)
    fixed = {}
    for _ in range(50):
        free = {h: s for h, s in rest.items() if h not in fixed}
        rem = total - sum(fixed.values())
        sc = {h: (s["W"] ** q) * (math.sqrt(s["S2"]) if use_S else 1.0) for h, s in free.items()}
        tot = sum(sc.values())
        changed = False
        prop = {h: rem * sc[h] / tot if tot > 0 else rem / len(free) for h in free}
        for h, v in prop.items():
            N = rest[h].get("N")
            if v < n_min:
                fixed[h] = n_min
                changed = True
            elif N and v > N:
                fixed[h] = N
                changed = True
        if not changed:
            for h, v in prop.items():
                fixed[h] = v
            break
    alloc.update(fixed)
    return alloc


def round_alloc(alloc):
    """Integer allocation keeping the total (largest remainder)."""
    fl = {h: int(math.floor(v)) for h, v in alloc.items()}
    rem = int(round(sum(alloc.values()))) - sum(fl.values())
    order = sorted(alloc, key=lambda h: alloc[h] - fl[h], reverse=True)
    for h in order[:max(0, rem)]:
        fl[h] += 1
    return fl


def kish_deff(weights):
    n = len(weights)
    s1 = sum(weights)
    s2 = sum(w * w for w in weights)
    return n * s2 / (s1 * s1) if s1 else float("nan")


def cluster_deff(mbar, icc, cv_m=0.0):
    """Design effect of a share estimated from clusters of mean size mbar: 1 + ((1 + cv^2)
    mbar - 1) icc (Kish's approximation with variable cluster sizes)."""
    return 1 + ((1 + cv_m ** 2) * mbar - 1) * icc


def two_phase(S2, rho2, c1, c2, budget=None, n2=None, n1_max=None):
    """Double sampling with a regression estimator: V = S2 [ (1 - rho2)/n2 + rho2/n1 ].
    With a budget c1 n1 + c2 n2 = C (c1 per phase-1 unit, c2 extra per phase-2 unit) the
    optimum ratio is n1/n2 = sqrt(c2 rho2 / (c1 (1 - rho2))) (Lagrange; Cochran 1977 ch. 12,
    **unverified** citation from memory); with n2 fixed (labelling capped) returns V for the
    largest n1 allowed. "gain" = 1 - V / V(labels on the same budget without phase 1)."""
    if n2 is not None:
        n1 = n1_max if n1_max else n2
        v = S2 * ((1 - rho2) / n2 + rho2 / n1)
        return {"n1": n1, "n2": n2, "var": v, "var_single": S2 / n2, "gain": 1 - v / (S2 / n2)}
    if budget is None:
        raise ValueError("budget or n2")
    if rho2 <= 0:
        n2 = budget / (c1 + c2)
        return {"n1": n2, "n2": n2, "var": S2 / n2, "var_single": S2 / n2, "gain": 0.0}
    k = math.sqrt(c2 * rho2 / (c1 * (1 - rho2))) if rho2 < 1 else float("inf")   # n1 / n2
    n2 = budget / (c1 * k + c2)
    n1 = k * n2
    if n1 < n2:
        n1 = n2 = budget / (c1 + c2)
    v = S2 * ((1 - rho2) / n2 + rho2 / n1)
    ns = budget / (c1 + c2)
    return {"n1": n1, "n2": n2, "var": v, "var_single": S2 / ns, "gain": 1 - v / (S2 / ns)}


def take_all_K(D_values, share_target=0.5, cap=None):
    """Smallest K such that the top K units hold at least share_target of total D; with a cap
    the K is limited and the share actually held is returned."""
    d = sorted((x for x in D_values if x > 0), reverse=True)
    tot = sum(d)
    acc = 0.0
    for k, x in enumerate(d, 1):
        acc += x
        if cap is not None and k >= cap:
            return k, acc / tot
        if acc >= share_target * tot:
            return k, acc / tot
    return len(d), 1.0 if tot else 0.0
