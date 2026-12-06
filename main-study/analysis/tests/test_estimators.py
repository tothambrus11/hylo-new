"""Tests for main-study/analysis on planted data. Expected values are computed by hand in the
comments or established by simulation with a fixed seed.
Run: python3 -I -m unittest discover -s main-study/analysis/tests -v
"""
import math
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
MS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, MS)
sys.path.insert(0, os.path.join(os.path.dirname(MS), "analyzers", "common"))
from analysis import estimators as E  # noqa: E402
from analysis import design as DS  # noqa: E402
import metrics  # noqa: E402


def tiny():
    # two strata: h1 (N=10, n=2, f=0.2 > 0.05: fpc and second-stage term), h2 (N=100, n=2)
    repos = {"a": {"stratum": "h1", "w": 5, "L": 100, "D": 0, "N_h": 10},
             "b": {"stratum": "h1", "w": 5, "L": 300, "D": 10, "N_h": 10},
             "c": {"stratum": "h2", "w": 50, "L": 200, "D": 0, "N_h": 100},
             "d": {"stratum": "h2", "w": 50, "L": 100, "D": 0, "N_h": 100}}
    regs = [{"repo": "a", "pi": .5, "y": 1, "n": 2}, {"repo": "a", "pi": .5, "y": 0, "n": 2},
            {"repo": "b", "pi": 1, "y": 3, "n": 4}, {"repo": "c", "pi": .25, "y": 1, "n": 1},
            {"repo": "d", "pi": .5, "y": 0, "n": 3}, {"repo": "d", "pi": .5, "y": 1, "n": 1}]
    return repos, regs


class HandComputed(unittest.TestCase):
    def test_repo_totals(self):
        repos, regs = tiny()
        t = E.repo_totals(repos, regs)
        # a: Y = 1/.5 + 0 = 2, N = 2/.5 + 2/.5 = 8; c: Y = 4, N = 4; d: Y = 2, N = 8
        self.assertAlmostEqual(t["a"]["Y"], 2)
        self.assertAlmostEqual(t["a"]["N"], 8)
        self.assertAlmostEqual(t["c"]["Y"], 4)
        self.assertAlmostEqual(t["d"]["N"], 8)

    def test_per_repository(self):
        repos, regs = tiny()
        r = E.share(repos, regs, "repo")
        # p = .25, .75, 1, .25; theta = (5*.25 + 5*.75 + 50*1 + 50*.25)/110 = 67.5/110
        self.assertAlmostEqual(r["est"], 67.5 / 110, places=12)
        # z = w (p - theta)/110: a -0.0165289, b 0.0061983, c 0.1756198, d -0.1652893
        # h1: 0.8 * 2 * 2 * 0.0113636^2 = 0.00041322; h2: 2 * 2 * 0.1704545^2 = 0.1162190
        self.assertAlmostEqual(r["var1"], 0.00041322 + 0.1162190, places=6)
        # second stage (h1 only): a has d_r = (1 - .25*2)/.5 = 1 and (0 - .5)/.5 = -1, so
        # V(phat_a) = 2 * 2 / 8^2 = 0.0625; term 5 * (1/110)^2 * 0.0625 = 2.5826e-5; b has one region
        self.assertAlmostEqual(r["var2"], 5 * 0.0625 / 110 ** 2, places=10)

    def test_per_site_loc_dep(self):
        repos, regs = tiny()
        r = E.share(repos, regs, "site")
        # (5*2 + 5*3 + 50*4 + 50*2)/(5*8 + 5*4 + 50*4 + 50*8) = 325/660
        self.assertAlmostEqual(r["est"], 325 / 660, places=12)
        # v1 = 0.8*2*2*0.0112489^2 + 2*2*0.1503673^2 = 0.000404918 + 0.0904414
        self.assertAlmostEqual(r["var1"], 0.000404918 + 0.0904414, places=6)
        # v2 = 5 * 4 / 660^2 (a's regions give (1-0.98485)/.5 = 0.0303 and -1.9697: 2*2*1^2 = 4)
        self.assertAlmostEqual(r["var2"], 20 / 660 ** 2, places=10)
        l = E.share(repos, regs, "loc")
        # (500*.25 + 1500*.75 + 10000*1 + 5000*.25)/17000 = 12500/17000
        self.assertAlmostEqual(l["est"], 12500 / 17000, places=12)
        d = E.share(repos, regs, "dep")
        self.assertAlmostEqual(d["est"], 0.75)       # only b has D > 0
        self.assertEqual(d["n_used"], 1)

    def test_census_regions_match_metrics(self):
        # with every region taken (pi = 1) the two-stage estimator is metrics.weighted_shares
        repos, regs = tiny()
        regs1 = [dict(r, pi=1.0) for r in regs]
        mine = E.share(repos, regs1, "repo")
        tot = E.repo_totals(repos, regs1)
        rows = [{"repo": i, "stratum": repos[i]["stratum"], "w": repos[i]["w"], "N_h": repos[i]["N_h"], "L": repos[i]["L"],
                 "D": repos[i]["D"], "counts": {"y": tot[i]["Y"], "no": tot[i]["N"] - tot[i]["Y"]}} for i in repos]
        ref = metrics.weighted_shares(rows, ["y"], weightings=("repo", "site"))
        self.assertAlmostEqual(mine["est"], ref["estimates"]["repo"]["y"]["est"], places=12)
        self.assertAlmostEqual(math.sqrt(mine["var1"]), ref["estimates"]["repo"]["y"]["se_linearised"], places=12)
        s = E.share(repos, regs1, "site")
        self.assertAlmostEqual(s["est"], ref["estimates"]["site"]["y"]["est"], places=12)

    def test_domain_estimate(self):
        repos, regs = tiny()
        repos["a"]["lib"] = "yes"
        repos["b"]["lib"] = "yes"
        repos["c"]["lib"] = "no"
        repos["d"]["lib"] = "no"
        r = E.share(repos, regs, "repo", domain=lambda x: x["lib"] == "yes")
        self.assertAlmostEqual(r["est"], 0.5)        # (5*.25 + 5*.75)/10

    def test_domain_contrast_variance_in_take_all_stratum(self):
        # all repositories in one take-all stratum: the first-stage term is 0, so the contrast's
        # variance is the second-stage term alone; the domains are disjoint, hence
        # V(diff) = V(in) + V(out) with each V the share() variance of the domain (defect fixed
        # 2026-12-06: the contrast had no second-stage term, so diff_se was nan here)
        repos = {k: {"stratum": "T", "w": 1.0, "N_h": 4, "certainty": True, "lev": lev}
                 for k, lev in (("a", "x"), ("b", "x"), ("c", "y"), ("d", "y"))}
        regs = []
        for k, ys in (("a", (1, 0, 2)), ("b", (0, 0, 1)), ("c", (2, 1, 0)), ("d", (1, 1, 1))):
            for j, y in enumerate(ys):
                regs.append({"repo": k, "g": "_", "pi": 0.5, "y": y, "n": 2 + j})
        for w in ("repo", "site"):
            rows = E.domain_contrasts(repos, regs, "lev", w, min_repos=1)
            x = next(r for r in rows if r["level"] == "x")
            vin = E.share(repos, regs, w, domain=lambda r: r["lev"] == "x")["var"]
            vout = E.share(repos, regs, w, domain=lambda r: r["lev"] == "y")["var"]
            self.assertGreater(vin, 0)
            self.assertAlmostEqual(x["diff_se"] ** 2, vin + vout, places=12)

    def test_undetermined_bounds(self):
        repos = {"a": {"stratum": "h", "w": 1, "N_h": 1000}, "b": {"stratum": "h", "w": 1, "N_h": 1000}}
        regs = [{"repo": "a", "pi": 1, "y": 1, "n": 2, "yu": 1, "nu": 2}, {"repo": "b", "pi": 1, "y": 0, "n": 2}]
        r = E.undetermined_bounds(repos, regs, "repo")
        self.assertAlmostEqual(r["excluded"]["est"], 0.25)   # (0.5 + 0)/2
        self.assertAlmostEqual(r["included"]["est"], 0.25)   # (2/4 + 0)/2
        self.assertAlmostEqual(r["lower"], (1 / 4 + 0) / 2)
        self.assertAlmostEqual(r["upper"], (3 / 4 + 0) / 2)

    def test_bh(self):
        # p = .01 .04 .03 .20, m = 4: sorted .01 .03 .04 .20 -> .04, .06, .0533, .20 -> step-up
        # adjusted .04, .0533, .0533, .20
        rej, adj = E.bh([0.01, 0.04, 0.03, 0.20], q=0.05)
        self.assertEqual(rej, [True, False, False, False])
        for a, b in zip(adj, [0.04, 0.04 * 4 / 3, 0.04 * 4 / 3, 0.20]):
            self.assertAlmostEqual(a, b)

    def test_rogan_gladen(self):
        # observed 0.30, sensitivity 0.9, specificity 0.95: (0.30 + 0.95 - 1)/(0.85) = 0.294118
        self.assertAlmostEqual(E.rogan_gladen(0.30, 0.9, 0.95), 0.25 / 0.85)

    def test_error_model(self):
        pairs = [("y1", "y1", 8), ("y1", "y0", 2), ("y0", "y0", 18), ("y0", "y1", 1), ("y0", "none", 1), ("none", "y1", 2)]
        m = E.error_model(pairs)
        self.assertAlmostEqual(m["post"]["y1"]["y1"], 0.8)
        self.assertAlmostEqual(m["post"]["y0"]["none"], 1 / 20)
        self.assertAlmostEqual(m["miss"]["y1"], 2 / 30)     # 2 missed per 30 observed sites
        self.assertAlmostEqual(m["sens"], 8 / 11)           # 8 of the 11 true y1 seen as y1
        self.assertAlmostEqual(m["spec"], 18 / 20)

    def test_greg_exact_under_linear_model(self):
        # y_r = 0.5 x_r and n_r = 2 x_r exactly: residuals vanish, so the GREG totals equal
        # B'X_i with X_i the known frame totals, whatever the sampled regions
        repos = {"a": {"stratum": "h", "w": 2, "N_h": 1000}, "b": {"stratum": "h", "w": 3, "N_h": 1000}}
        regs = [{"repo": "a", "pi": 0.1, "x": [2.0], "y": 1.0, "n": 4.0},
                {"repo": "a", "pi": 0.1, "x": [4.0], "y": 2.0, "n": 8.0},
                {"repo": "b", "pi": 0.2, "x": [6.0], "y": 3.0, "n": 12.0}]
        tot, by, bn = E.greg_totals(repos, regs, {"a": [100.0], "b": [40.0]})
        self.assertAlmostEqual(by[0], 0.5)
        self.assertAlmostEqual(bn[0], 2.0)
        self.assertAlmostEqual(tot["a"]["Y"], 50.0)
        self.assertAlmostEqual(tot["b"]["N"], 80.0)
        self.assertAlmostEqual(E.share_greg(repos, regs, {"a": [100.0], "b": [40.0]}, "repo")["est"], 0.25)

    def test_greg_repository_labelled_whole_without_site(self):
        # repository z is labelled whole (pi = 1, X_z = sum of its x) and holds no site, so its
        # model-assisted totals are 0 exactly; in floating point X'B + sum(n - x'B) left 8.9e-16,
        # z counted as a used repository with Nhat ~ 0 and the second-stage term (f = 0.5 here)
        # exploded to an se of 9.6e13 (defect fixed 2026-12-06 with GREG_TOL)
        regs = [{"repo": "r0", "pi": 0.25, "x": [1.0, 1.0, 0.0], "y": 1, "n": 2},
                {"repo": "r1", "pi": 0.25, "x": [1.0, 3.0, 3.0], "y": 1, "n": 4},
                {"repo": "r2", "pi": 0.25, "x": [1.0, 3.0, 1.0], "y": 0, "n": 3},
                {"repo": "r3", "pi": 0.25, "x": [1.0, 0.0, 3.0], "y": 1, "n": 4},
                {"repo": "r0", "pi": 0.25, "x": [1.0, 0.0, 3.0], "y": 1, "n": 4},
                {"repo": "r1", "pi": 0.25, "x": [1.0, 1.0, 0.0], "y": 1, "n": 2},
                {"repo": "r2", "pi": 0.25, "x": [1.0, 0.0, 0.0], "y": 2, "n": 4},
                {"repo": "r3", "pi": 0.25, "x": [1.0, 0.0, 3.0], "y": 2, "n": 2},
                {"repo": "z", "pi": 1.0, "x": [1.0, 3.0, 1.0], "y": 0, "n": 0},
                {"repo": "z", "pi": 1.0, "x": [1.0, 2.0, 2.0], "y": 0, "n": 0},
                {"repo": "z", "pi": 1.0, "x": [1.0, 1.0, 0.0], "y": 0, "n": 0}]
        repos = {r: {"stratum": "h", "w": 2.0, "N_h": 10} for r in ("r0", "r1", "r2", "r3", "z")}
        Xtot = {"z": [3.0, 6.0, 3.0]}       # the others keep their HT totals
        tot, _, _ = E.greg_totals(repos, regs, Xtot)
        self.assertEqual(tot["z"]["N"], 0.0)
        r = E.share_greg(repos, regs, Xtot, "repo")
        self.assertEqual(r["n_used"], 4)
        self.assertLess(r["se"], 1.0)

    def test_greg_repository_share_bounded(self):
        # B_y = (0, 1) and B_n = (1, 0.5) fit the regions exactly (residuals 0); repository a with
        # frame totals X = (2, 20) gets Yhat = 20 and Nhat = 2 + 10 = 12, a share of 1.67 before
        # the fix; the repository share must stay in [0, 1] (defect fixed 2026-12-06)
        repos = {"a": {"stratum": "h", "w": 1.0, "N_h": 1000}, "b": {"stratum": "h", "w": 1.0, "N_h": 1000}}
        regs = [{"repo": "a", "pi": 0.5, "x": [1.0, 0.0], "y": 0.0, "n": 1.0},
                {"repo": "a", "pi": 0.5, "x": [1.0, 2.0], "y": 2.0, "n": 2.0},
                {"repo": "b", "pi": 0.5, "x": [1.0, 4.0], "y": 4.0, "n": 3.0},
                {"repo": "b", "pi": 0.5, "x": [1.0, 0.0], "y": 0.0, "n": 1.0}]
        tot, by, bn = E.greg_totals(repos, regs, {"a": [2.0, 20.0], "b": [2.0, 4.0]})
        for o in tot.values():
            self.assertLessEqual(o["Y"], o["N"] + 1e-12)
        self.assertLessEqual(E.share_greg(repos, regs, {"a": [2.0, 20.0], "b": [2.0, 4.0]}, "repo")["est"], 1.0)

    def test_two_phase_exact(self):
        # p_i = 0.1 + 0.5 z_i exactly: the estimator returns 0.1 + 0.5 * mean_1(z), residual variance 0
        ph1 = {i: {"w1": 1.0, "z": z, "stratum": "h"} for i, z in enumerate([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])}
        ph2 = {i: {"w2": 3.0, "p": 0.1 + 0.5 * ph1[i]["z"]} for i in (0, 2, 5)}
        r = E.two_phase_regression(ph1, ph2)
        self.assertAlmostEqual(r["b"], 0.5)
        self.assertAlmostEqual(r["est"], 0.1 + 0.5 * 0.5)
        self.assertAlmostEqual(r["v2"], 0.0)


class Design(unittest.TestCase):
    def test_n_for_half_width(self):
        # S2 = 0.14, e = 0.05: n0 = 1.96^2 * 0.14 / 0.0025 = 215.1
        self.assertAlmostEqual(DS.n_for_half_width(0.14, 0.05), 1.959963984540054 ** 2 * 0.14 / 0.0025)

    def test_kish_and_cluster(self):
        self.assertAlmostEqual(DS.kish_deff([1, 1, 2, 2]), 4 * 10 / 36)
        self.assertAlmostEqual(DS.cluster_deff(5, 0.1), 1.4)

    def test_allocate(self):
        st = {"a": {"W": 0.8, "S2": 1.0, "N": 1000}, "b": {"W": 0.2, "S2": 1.0, "N": 1000}}
        a = DS.allocate(st, 100, q=1.0, use_S=False)
        self.assertAlmostEqual(a["a"], 80)
        a = DS.allocate(st, 100, q=0.5, use_S=False)
        self.assertAlmostEqual(a["a"], 100 * math.sqrt(0.8) / (math.sqrt(0.8) + math.sqrt(0.2)))
        a = DS.allocate(st, 100, q=1.0, use_S=False, n_min=30)
        self.assertAlmostEqual(a["b"], 30)
        self.assertAlmostEqual(a["a"], 70)

    def test_two_phase_formula(self):
        r = DS.two_phase(1.0, 0.5, 1, 1, n2=100, n1_max=400)
        # V = 0.5/100 + 0.5/400 = 0.00625 against 0.01
        self.assertAlmostEqual(r["var"], 0.00625)
        self.assertAlmostEqual(r["gain"], 0.375)

    def test_take_all(self):
        self.assertEqual(DS.take_all_K([50, 30, 10, 5, 5], 0.5), (1, 0.5))
        self.assertEqual(DS.take_all_K([50, 30, 10, 5, 5], 0.6)[0], 2)


def planted_population(seed=1):
    """Strata h1 (40 repositories), h2 (400), take-all T (5). Repository share p_i ~ Beta-like,
    regions per repository 10 to 40, sites per region Poisson with mean depending on a proxy
    stratum; site outcome Bernoulli(p_i)."""
    rng = random.Random(seed)
    pop = {}
    for h, N in (("h1", 40), ("h2", 400), ("T", 5)):
        for k in range(N):
            p = min(0.95, max(0.02, rng.gauss(0.35 if h != "h1" else 0.6, 0.15)))
            regs = []
            for r in range(rng.randint(10, 40)):
                g = "T" if rng.random() < 0.3 else "N"
                n = sum(1 for _ in range(6) if rng.random() < (0.5 if g == "T" else 0.05))
                y = sum(1 for _ in range(n) if rng.random() < p)
                regs.append({"g": g, "n": n, "y": y})
            pop[f"{h}{k}"] = {"stratum": h, "regs": regs, "L": rng.randint(300, 30000), "D": (1000 * (5 - k) if h == "T" else 0)}
    return pop


def truth(pop, weighting):
    num = den = 0.0
    for i, u in pop.items():
        Y = sum(r["y"] for r in u["regs"])
        N = sum(r["n"] for r in u["regs"])
        if weighting == "site":
            num += Y
            den += N
        elif N > 0:
            a = 1.0 if weighting == "repo" else (u["L"] if weighting == "loc" else u["D"])
            num += a * Y / N
            den += a
    return num / den


def draw(pop, rng, n_h={"h1": 8, "h2": 20, "T": 5}, m_g={"T": 2, "N": 2}):
    byh = {}
    for i, u in pop.items():
        byh.setdefault(u["stratum"], []).append(i)
    repos, regs = {}, []
    for h, ids in byh.items():
        s = rng.sample(ids, n_h[h])
        for i in s:
            u = pop[i]
            repos[i] = {"stratum": h, "w": len(ids) / n_h[h], "N_h": len(ids), "L": u["L"], "D": u["D"], "certainty": h == "T"}
            for g in ("T", "N"):
                rr = [r for r in u["regs"] if r["g"] == g]
                if not rr:
                    continue
                k = min(m_g[g], len(rr))
                for r in rng.sample(rr, k):
                    regs.append({"repo": i, "g": g, "pi": k / len(rr), "y": r["y"], "n": r["n"]})
    return repos, regs


class Simulation(unittest.TestCase):
    """Repeated stratified two-stage draws from a planted population: the per-site (ratio of
    HT totals) estimator is approximately unbiased and its linearised 95% interval covers the
    true value at close to the nominal rate; the per-repository estimator carries the small
    ratio bias of phat_i with few regions, which is checked to be under 0.02 here."""

    @classmethod
    def setUpClass(cls):
        cls.pop = planted_population()
        cls.rng = random.Random(7)
        cls.reps = 400
        cls.res = {w: [] for w in ("repo", "site", "loc", "dep")}
        for _ in range(cls.reps):
            repos, regs = draw(cls.pop, cls.rng)
            for w in cls.res:
                r = E.share(repos, regs, w)
                cls.res[w].append((r["est"], r["se"]))

    def _check(self, w, bias_tol, cov_lo):
        t = truth(self.pop, w)
        est = [e for e, _ in self.res[w]]
        mean = sum(est) / len(est)
        cover = sum(1 for e, s in self.res[w] if abs(e - t) <= 1.96 * s) / len(est)
        emp_sd = math.sqrt(sum((e - mean) ** 2 for e in est) / (len(est) - 1))
        mean_se = sum(s for _, s in self.res[w]) / len(est)
        self.assertLess(abs(mean - t), bias_tol, f"{w}: mean {mean:.4f} truth {t:.4f}")
        self.assertGreater(cover, cov_lo, f"{w}: coverage {cover:.3f}")
        self.assertLess(abs(mean_se / emp_sd - 1), 0.3, f"{w}: se {mean_se:.4f} vs sd {emp_sd:.4f}")

    def test_site(self):
        self._check("site", 0.01, 0.90)

    def test_repo(self):
        self._check("repo", 0.02, 0.88)

    def test_loc(self):
        self._check("loc", 0.02, 0.87)

    def test_dep_take_all_only(self):
        # D > 0 only in the take-all stratum: the variance is the second-stage term alone
        self._check("dep", 0.02, 0.85)

    def test_bootstrap_close_to_linearisation(self):
        repos, regs = draw(self.pop, random.Random(11), n_h={"h1": 20, "h2": 60, "T": 5})
        lin = E.share(repos, regs, "site")
        bt = E.bootstrap(repos, regs, "site", B=400, seed="t")
        self.assertLess(abs(bt["se"] / lin["se"] - 1), 0.25)

    def test_domain_contrasts_detects_planted_difference(self):
        # h1 has p around 0.6, h2 around 0.35: covariate = stratum; one contrast, BH trivially
        repos, regs = draw(self.pop, random.Random(3), n_h={"h1": 20, "h2": 60, "T": 5})
        for i in repos:
            repos[i]["grp"] = "hi" if repos[i]["stratum"] == "h1" else "lo"
        rows = E.domain_contrasts(repos, regs, "grp", "repo", min_repos=5)
        hi = next(r for r in rows if r["level"] == "hi")
        self.assertTrue(hi["discovery"])
        self.assertGreater(hi["diff"], 0.1)

    def test_domain_contrasts_null(self):
        # a covariate assigned at random: discoveries in at most 2 of 20 replications (FDR 0.05)
        rng = random.Random(5)
        disc = 0
        for _ in range(20):
            repos, regs = draw(self.pop, rng)
            for i in repos:
                repos[i]["rnd"] = rng.choice("abc")
            rows = E.domain_contrasts(repos, regs, "rnd", "site", min_repos=5)
            disc += any(r.get("discovery") for r in rows)
        self.assertLessEqual(disc, 3)

    def test_label_error_sensitivity_moves_towards_truth(self):
        # planted labeller error in every region: 20% of true y1 sites recorded as y0 and 5% of
        # true y0 recorded as y1 (sensitivity 0.8, specificity 0.95); every fourth region is
        # double labelled and adjudicated (truth kept, pairs recorded). Over five draws the
        # corrected estimate's mean absolute error against the full-truth estimate is below 0.6
        # of the observed one's (simulation: about 0.38), and its se is always larger.
        err_obs, err_cor = [], []
        for seed in range(5):
            rng = random.Random(100 + seed)
            repos, regs = draw(self.pop, rng, n_h={"h1": 20, "h2": 60, "T": 5})
            true_est = E.share(repos, regs, "site")["est"]
            pairs, obs = [], []
            for k, r in enumerate(regs):
                y1, y0 = int(r["y"]), int(r["n"] - r["y"])
                k11 = sum(1 for _ in range(y1) if rng.random() > 0.2)
                k01 = sum(1 for _ in range(y0) if rng.random() < 0.05)
                if k % 4 == 0:
                    pairs += [("y1", "y1", r["repo"])] * k11 + [("y0", "y1", r["repo"])] * (y1 - k11)
                    pairs += [("y1", "y0", r["repo"])] * k01 + [("y0", "y0", r["repo"])] * (y0 - k01)
                    obs.append(dict(r, double=True))
                else:
                    obs.append(dict(r, y=k11 + k01))
            res = E.label_error_sensitivity(repos, obs, pairs, "site", K=50, seed="x")
            err_obs.append(abs(res["observed"] - true_est))
            err_cor.append(abs(res["est"] - true_est))
            self.assertGreaterEqual(res["se"], res["observed_se"] - 1e-12)
        self.assertLess(sum(err_cor), 0.6 * sum(err_obs))

    def test_double_label_agreement_reuses_metrics(self):
        pairs = [("a", "a")] * 8 + [("a", "b")] * 2
        r = E.double_label_agreement(pairs)
        self.assertAlmostEqual(r["overall"]["raw"]["est"], 0.8)


if __name__ == "__main__":
    unittest.main()
