"""Tests of run_main.py and interim_check.py on synthetic labels generated from known parameters
(tests/synthetic.py). No real label is read.
Run: python3 -I -m unittest discover -s main-study/analysis/tests -p 'test*.py' -v
"""
import contextlib
import io
import json
import math
import os
import random
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
AN = os.path.dirname(HERE)
MS = os.path.dirname(AN)
for _p in (HERE, AN, MS):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import synthetic as S  # noqa: E402
import run_main as RM  # noqa: E402
import interim_check as IC  # noqa: E402
from analysis import estimators as E  # noqa: E402
import toolkit as K  # noqa: E402

ABOVE = ("multipass", "bidirectional", "random")


def run_quiet(argv):
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        code = RM.main(argv + ["--quiet"])
    return code, err.getvalue()


def base_args(info, out, lang="rust", **kw):
    a = ["--lang", lang, "--labels-root", info["root"], "--units", info["units_csv"], "--units-md", info["units_md"],
         "--out-dir", out, "--B", str(kw.get("B", 30)), "--K", str(kw.get("K", 10)),
         "--supplementary-root", kw.get("supp", os.path.join(out, "no-supplementary"))]
    return a


# ------------------------------------------------------------------------------------ unit level
class Features(unittest.TestCase):
    def test_needed_class_ignores_sinks_and_takes_strongest_axis(self):
        r = S.label("r", "src/a.rs", 3, needed="single")
        sink = json.loads(json.dumps(r["sources"][0]))
        sink.update(id="s1", role="sink")
        sink["required"]["access"] = "random"
        sink["required"]["passes"] = "multi"
        r["sources"].append(sink)
        f = RM.features(r, RM.class_vectors("rust"))
        self.assertEqual(f["needed"], "single")          # the sink's random access does not count
        self.assertEqual(f["axes"]["passes"], "single")
        second = json.loads(json.dumps(r["sources"][0]))
        second.update(id="s2")
        second["required"]["direction"] = "reverse_step"
        r["sources"].append(second)
        f = RM.features(r, {})
        self.assertEqual(f["needed"], "bidirectional")
        self.assertEqual(f["axes"]["direction"], "reverse_step")

    def test_unknown_axis_rule(self):
        r = S.label("r", "src/a.rs", 3, needed="single")
        r["sources"][0]["required"]["passes"] = "unknown"
        self.assertEqual(RM.features(r, {})["axes"]["passes"], "unknown")
        r["sources"].append(json.loads(json.dumps(r["sources"][0])))
        r["sources"][1]["required"]["passes"] = "multi"     # the top value: unknown cannot raise it
        self.assertEqual(RM.features(r, {})["axes"]["passes"], "multi")

    def test_table_vectors(self):
        tv = RM.class_vectors("rust")
        self.assertIn(tv["contiguous_growable"]["access"], ("random", "contiguous"))
        self.assertEqual(tv["hash_map"]["access"], "sequential")
        self.assertNotIn("user_defined", tv)
        self.assertEqual(RM.vector_class(tv["hash_map"]), "multipass")
        r = S.label("r", "src/a.rs", 3, fam="loop", kind="index_loop", needed="single", sclass="contiguous_growable")
        f = RM.features(r, tv)
        self.assertEqual(f["prov_cls"], "random")
        self.assertIn(f["t_access"], RM.RANDOM_ACCESS)

    def test_units_md_alternative_weights(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "u.md")
            S.write_units_md(p, "rust", {"A|T1": (40, 10, 50.0), "TA": (12, 12, 12.0)})
            alt = RM.parse_units_md(p)["rust"]
            self.assertAlmostEqual(alt["A|T1"]["Nhat_alt"], 50.0)
            pop = S.make_population(2)
            sample = S.sample_units(pop, random.Random(2))
            S.write_units(os.path.join(d, "u.csv"), S.units_rows(sample))
            units, _ = RM.load_units(os.path.join(d, "u.csv"), p, "rust")
            u = next(v for v in units.values() if v["stratum"] == "A|T1")
            self.assertAlmostEqual(u["w"], 4.0)
            self.assertAlmostEqual(u["w_alt"], 5.0)            # 50 / 10
            ta = next(v for v in units.values() if v["stratum"] == "TA")
            self.assertTrue(ta["certainty"])
            self.assertAlmostEqual(ta["w_alt"], 1.0)

    def test_bootstrap_switching_rule(self):
        lin = {"est": 0.4, "se": 0.05, "lo": 0.302, "hi": 0.498}
        self.assertEqual(RM.primary_interval(lin, {"switch": False})[2], "linearised")
        lo, hi, src = RM.primary_interval(lin, {"switch": True, "lo": 0.25, "hi": 0.55})
        self.assertEqual((lo, hi), (0.25, 0.55))
        self.assertTrue(src.startswith("bootstrap"))


# ------------------------------------------------------------------------------------ simulation
class Recovery(unittest.TestCase):
    """Repeated draws (units by stratified SRS, regions by the frozen region rule with a fresh seed
    per replicate) from one synthetic population, through the feature and estimation code that
    run_main.py uses. Pooled per-site estimates are unbiased; per-repository estimates carry the
    ratio bias of phat_i = Yhat_i / Nhat_i with three regions of unequal probability (the R
    stratum, drawn on the rare classes, is enriched for the property: about +0.04 for P1 in this
    population, 0.65 standard errors), and still cover at close to the nominal rate. Recovery
    with every region taken (pi_r|i = 1) shows the bias is the design's, not the code's."""
    REPS = 300
    WHOLE = False
    figures = {}

    @classmethod
    def setUpClass(cls):
        cls.pop = S.make_population(11)
        cls.targets = {
            "P1": (lambda s: s["needed"] in ABOVE, lambda s: s["fam"] != "access",
                   lambda f: f["needed"] in ABOVE, RM.T, "repo"),
            "P2.random": (lambda s: s["needed"] == "random", lambda s: s["fam"] != "access",
                          lambda f: f["needed"] == "random", RM.T, "repo"),
            "P4": (lambda s: s["needed"] == "single",
                   lambda s: s["fam"] == "loop" and s["kind"] == "index_loop" and s["sclass"] == "contiguous_growable",
                   lambda f: f["needed"] == "single",
                   lambda f: f["trav"] and f["kind"] == "index_loop" and f["t_access"] in RM.RANDOM_ACCESS, "repo"),
            "P1.site": (lambda s: s["needed"] in ABOVE, lambda s: s["fam"] != "access",
                        lambda f: f["needed"] in ABOVE, RM.T, "site"),
        }
        cls.truth = {k: S.truth(cls.pop, t[0], t[1], weighting=t[4]) for k, t in cls.targets.items()}
        cls.res = {k: [] for k in cls.targets}
        rng = random.Random(29)
        for rep in range(cls.REPS):
            sample = S.sample_units(cls.pop, rng)
            repos = RM.estimator_repos(S.units_dict(sample))
            regs = S.draw_regions_inmemory(sample, f"SIM-{rep}", whole=cls.WHOLE)
            for k, (_, _, num, den, w) in cls.targets.items():
                e = RM.estimate(repos, RM.rows_for(regs, den, num), w)
                cls.res[k].append((e["est"], e["se"]))

    def _check(self, k, cover_lo, bias_tol):
        t = self.truth[k]
        r = [(e, s) for e, s in self.res[k] if e is not None]
        cover = sum(1 for e, s in r if abs(e - t) <= E.Z95 * s) / len(r)
        mean = sum(e for e, _ in r) / len(r)
        sd = math.sqrt(sum((e - mean) ** 2 for e, _ in r) / (len(r) - 1))
        mse = sum(s for _, s in r) / len(r)
        tag = ("whole " if self.WHOLE else "") + k
        Recovery.figures[tag] = {"truth": t, "mean": mean, "coverage": cover, "mean_se": mse, "sd": sd}
        sys.stderr.write(f"\n  simulation {tag}: truth {t:.4f} mean {mean:.4f} coverage {cover:.3f} "
                         f"mean se {mse:.4f} sd {sd:.4f} ({len(r)} replicates) ")
        self.assertGreaterEqual(cover, cover_lo)
        self.assertLess(abs(mean - t), bias_tol)
        self.assertLess(abs(mse / sd - 1), 0.3)

    def test_p1_per_repository(self):
        self._check("P1", 0.85, 0.06)

    def test_p2_random_per_repository(self):
        self._check("P2.random", 0.85, 0.03)

    def test_p4_per_repository(self):
        self._check("P4", 0.85, 0.05)

    def test_p1_pooled_per_site(self):
        self._check("P1.site", 0.88, 0.015)


class RecoveryWhole(Recovery):
    """Every region of each sampled repository labelled: the per-repository estimator is unbiased
    and covers at the nominal rate (only the first stage remains)."""
    REPS = 120
    WHOLE = True

    def test_p1_per_repository(self):
        self._check("P1", 0.89, 0.012)

    def test_p2_random_per_repository(self):
        self._check("P2.random", 0.89, 0.012)

    def test_p4_per_repository(self):
        self._check("P4", 0.88, 0.02)

    def test_p1_pooled_per_site(self):
        self._check("P1.site", 0.89, 0.012)


# ------------------------------------------------------------------------------------ files
class EndToEnd(unittest.TestCase):
    """A complete synthetic labels directory (manifests from sample_regions.run, batches, both
    copies of the doubled quarter, the adjudicated reference), units table and stratum table."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = cls.tmp.name
        cls.info = S.write_dataset(os.path.join(d, "ok"), seed=3, err=0.25)
        cls.out = os.path.join(d, "out")
        code, err = run_quiet(base_args(cls.info, cls.out))
        assert code == 0, err
        with open(os.path.join(cls.out, "results.json")) as f:
            cls.res = json.load(f)
        md = os.path.join(cls.info["root"], "_manifests", "rust")
        cls.tv = RM.class_vectors("rust")
        cls.regs, cls.comp = RM.load_regions(cls.info["root"], "rust", md, cls.info["reference"], cls.tv)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def truth_region(self, rk):
        repo, rid = rk.split("|", 1)
        return next(r for r in self.info["sample"][repo]["regions"] if r["region_id"] == rid)

    def test_outputs_and_provenance(self):
        self.assertTrue(os.path.exists(os.path.join(self.out, "results.md")))
        p = self.res["provenance"]
        self.assertEqual(p["seed"], "MAIN-2026-12-06")
        self.assertEqual(len(p["code_hash"]), 64)
        self.assertTrue(any(k.endswith("labels.jsonl") for k in p["inputs"]))
        self.assertFalse(self.res["incomplete"])
        p1 = self.res["results"]["confirmatory"][0]["categories"]["above_single"]
        for k in ("repo", "primary", "bootstrap", "loc", "dep", "dep_takeall", "site", "greg", "undetermined",
                  "label_error", "empty"):
            self.assertIn(k, p1)
        self.assertIsNotNone(p1["repo"]["max_weight_share"])
        with open(os.path.join(self.out, "results.md")) as f:
            md = f.read()
        self.assertIn("## 8. Usage questions of section 4", md)
        self.assertIn("not answered", md)

    def test_doubled_regions_use_the_reference(self):
        dbl = [r for r in self.regs if r["double"]]
        self.assertTrue(dbl)
        self.assertTrue(all(r["source"] == "reference" for r in dbl))
        mism_ref = mism_copy = 0
        for r in self.regs:
            tr = {s["line"]: s["needed"] for s in self.truth_region(r["region_key"])["sites"]}
            got = {x["anchor"]["line"]: (x["_f"] if "_f" in x else RM.features(x, self.tv))["needed"] for x in r["records"]}
            diff = sum(1 for ln, c in got.items() if tr.get(ln) not in (c,) and not (tr.get(ln) == "unknown"))
            if r["double"]:
                mism_ref += diff
            else:
                mism_copy += diff
        self.assertEqual(mism_ref, 0)            # reference = truth
        self.assertGreater(mism_copy, 0)         # copy 1 carries the planted error
        le = self.res["results"]["confirmatory"][0]["categories"]["above_single"]["label_error"]
        self.assertLess(le["sens"], 1.0)
        self.assertGreater(le["pairs"], 0)

    def test_estimate_matches_hand_assembly(self):
        # P1 from results.json equals estimators.share on counts assembled directly from the
        # files: reference labels for doubled regions, copy-1 labels otherwise
        units, _ = RM.load_units(self.info["units_csv"], self.info["units_md"], "rust")
        repos = RM.estimator_repos(units)
        regions, tasks = K.load_manifest(os.path.join(self.info["root"], "_manifests", "rust"))
        ref = K.read_jsonl(os.path.join(self.info["reference"], "labels.jsonl"))
        rows = []
        for t in tasks:
            if t["copy"] != 1:
                continue
            reg = regions[t["region_key"]]
            if reg["double"]:
                recs = [r for r in ref if r["repo"] == reg["repo"] and r["anchor"]["path"] == reg["path"]
                        and K.in_ranges(r["anchor"]["line"], reg["ranges"])]
            else:
                recs = [r for r in K.read_jsonl(os.path.join(self.info["root"], "rust", t["batch"], "labels.jsonl"))
                        if r["analyzer"]["name"] == f"lab-{t['batch']}" and r["repo"] == reg["repo"]
                        and r["anchor"]["path"] == reg["path"] and K.in_ranges(r["anchor"]["line"], reg["ranges"])]
            n = sum(1 for r in recs if r.get("site_status") == "site" and r["kind_family"] != "access"
                    and r["context"]["code_role"] == "src")
            y = sum(1 for r in recs if r.get("site_status") == "site" and r["kind_family"] != "access"
                    and r["context"]["code_role"] == "src" and K.V.needed_class(r) in ABOVE)
            rows.append({"repo": reg["repo"], "g": reg["draw_stratum"], "pi": reg["pi_r_given_i"], "y": y, "n": n})
        exp = E.share(repos, rows, "repo")
        got = self.res["results"]["confirmatory"][0]["categories"]["above_single"]["repo"]
        self.assertAlmostEqual(got["est"], exp["est"], places=12)
        self.assertAlmostEqual(got["se"], exp["se"], places=12)

    def test_line_ranges_regions(self):
        lr = [r for r in self.regs if len(json.loads(json.dumps(self.info["regions"][r["region_key"]]["ranges"]))) > 1]
        self.assertTrue(lr, "the synthetic draw holds regions with line_ranges")
        for r in lr:
            ranges = self.info["regions"][r["region_key"]]["ranges"]
            for x in r["records"]:
                self.assertTrue(K.in_ranges(x["anchor"]["line"], ranges))    # the decoy in the gap is out
            self.assertEqual(len(r["records"]), len(self.truth_region(r["region_key"])["sites"]))
        self.assertEqual(self.res["results"]["design"]["regions_with_line_ranges"],
                         sum(1 for x in self.info["regions"].values() if len(x["ranges"]) > 1))

    def test_empty_repositories(self):
        em = self.res["results"]["confirmatory"][0]["categories"]["above_single"]["empty"]
        empty = 0
        for repo in self.info["sample"]:
            mine = [r for r in self.regs if r["repo"] == repo]
            if not any(f["trav"] and f["status"] == "site" and f["scope"] == "src" for r in mine for f in r["feats"]):
                empty += 1
        self.assertEqual(em["empty"], empty)
        self.assertGreater(empty, 0)
        self.assertEqual(sum(v["empty"] for v in em["by_stratum"].values()), empty)
        self.assertIsNotNone(em["imputed"]["est"])
        p1 = self.res["results"]["confirmatory"][0]["categories"]["above_single"]["repo"]
        self.assertEqual(p1["n_repos"], len(self.info["sample"]) - empty)

    def test_take_all_stratum(self):
        p1 = self.res["results"]["confirmatory"][0]["categories"]["above_single"]
        dta = p1["dep_takeall"]
        # D > 0 only in the take-all stratum (a census): first-stage term 0, second-stage term > 0
        self.assertAlmostEqual(dta["var1"], 0.0, places=15)
        self.assertGreater(dta["var2"], 0.0)
        self.assertAlmostEqual(p1["dep"]["est"], dta["est"], places=12)
        self.assertIn("TA", self.res["results"]["design"]["census_strata"])

    def test_section4_and_domains(self):
        qs = {r["q"]: r for r in self.res["results"]["section4"]}
        for q in ("U14", "Flux Q3 (U12)", "Flux Q17 (U24)", "Flux Q5 (U16)"):
            self.assertEqual(qs[q]["status"], "not answered")
            self.assertFalse(qs[q]["estimates"])
        self.assertIn("counts", qs["U10"]["estimates"][0]["categories"]["reverse_step_non_random"])
        dm = self.res["results"]["domains"]
        tested = [r for r in dm["rows"] if r["tested"]]
        self.assertEqual(dm["contrasts_tested"], len(tested))
        self.assertTrue(all(r["n_repos"] >= 10 for r in tested))
        self.assertTrue(all(r["p_bh"] >= r["p"] - 1e-15 for r in tested))
        self.assertTrue(any(r.get("mirror_of_first_level") for r in dm["rows"]))

    def test_sensitivity_variants(self):
        sv = self.res["results"]["sensitivity"]
        self.assertEqual(set(sv), {"without_facts_partial", "without_pilot_overlap", "unreachable_as_eligible"})
        self.assertEqual(len(sv["unreachable_as_eligible"]["estimates"]), len(RM.confirmatory_specs()))


class StoppingRule(unittest.TestCase):
    def test_refuses_while_regions_unanswered(self):
        with tempfile.TemporaryDirectory() as d:
            info = S.write_dataset(os.path.join(d, "x"), seed=4, missing_tasks=3)
            out = os.path.join(d, "out")
            code, err = run_quiet(base_args(info, out))
            self.assertEqual(code, 3)
            self.assertIn("3 of", err)
            self.assertFalse(os.path.exists(os.path.join(out, "results.json")))
            code, err = run_quiet(base_args(info, out) + ["--allow-incomplete-for-testing"])
            self.assertEqual(code, 0, err)
            with open(os.path.join(out, "results.json")) as f:
                r = json.load(f)
            self.assertTrue(r["incomplete"])
            with open(os.path.join(out, "results.md")) as f:
                self.assertIn("INCOMPLETE DATA", f.read())

    def test_refuses_without_adjudicated_reference(self):
        with tempfile.TemporaryDirectory() as d:
            info = S.write_dataset(os.path.join(d, "x"), seed=4, write_reference=False)
            code, err = run_quiet(base_args(info, os.path.join(d, "out")))
            self.assertEqual(code, 3)
            self.assertIn("adjudicated reference", err)


class Supplementary(unittest.TestCase):
    def test_cpp_supplementary_stratum_added_at_its_weight(self):
        with tempfile.TemporaryDirectory() as d:
            strata = (("A|T1", 40, 10, False), ("A|T2", 300, 15, False), ("TA|D", 10, 10, True))
            info = S.write_dataset(os.path.join(d, "main"), seed=6, lang="cpp", strata=strata)
            spop = S.make_population(7, strata=(("H2|all", 5000, 8, False),), p_mean={"H2|all": 0.8}, lang="cpp")
            ssample = S.sample_units(spop, random.Random(7))
            for u in ssample.values():
                u["supplementary"] = 1
            rows = S.units_rows(info["sample"], "cpp") + S.units_rows(ssample, "cpp")
            S.write_units(info["units_csv"], rows)
            sroot = os.path.join(d, "supp")
            S.write_labels_root(sroot, ssample, lang="cpp", double_share=0.0)
            out = os.path.join(d, "out")
            code, err = run_quiet(base_args(info, out, lang="cpp", supp=sroot))
            self.assertEqual(code, 0, err)
            with open(os.path.join(out, "results.json")) as f:
                r = json.load(f)
            sp = r["results"]["supplementary"]["strata"]["H2|all"]
            self.assertEqual(sp["units"], 8)
            own = sp["own"]["categories"]["above_single"]["repo"]
            comb = sp["added_to_primary"]["categories"]["above_single"]["repo"]
            prim = r["results"]["confirmatory"][0]["categories"]["above_single"]["repo"]
            # the primary estimate is untouched by the supplementary units (0.4)
            self.assertEqual(prim["n_repos"], r["results"]["confirmatory"][0]["categories"]["above_single"]["repo"]["n_repos"])
            self.assertEqual(comb["n_repos"], prim["n_repos"] + own["n_repos"])
            # H2 weights (625) dwarf the primary ones: the combined estimate moves towards H2's
            self.assertLess(abs(comb["est"] - own["est"]), abs(prim["est"] - own["est"]))


class Covariates(unittest.TestCase):
    def test_covariate_file_and_bh_over_all_contrasts(self):
        with tempfile.TemporaryDirectory() as d:
            info = S.write_dataset(os.path.join(d, "x"), seed=8)
            cov = os.path.join(d, "cov.csv")
            with open(cov, "w") as f:
                f.write("unit_key,org_type,build_status\n")
                for k, repo in enumerate(sorted(info["sample"])):
                    f.write(f"{repo},{'company' if k % 3 == 0 else 'individual'},{'ok' if k % 2 else 'failed'}\n")
            out = os.path.join(d, "out")
            code, err = run_quiet(base_args(info, out) + ["--covariates", cov])
            self.assertEqual(code, 0, err)
            with open(os.path.join(out, "results.json")) as f:
                r = json.load(f)
            dm = r["results"]["domains"]
            self.assertIn("org_type", dm["covariates"])
            tested = [x for x in dm["rows"] if x["tested"]]
            raw = sorted(x["p"] for x in tested)
            rej, adj = E.bh(raw)
            self.assertEqual(sorted(x["p_bh"] for x in tested), sorted(adj))
            self.assertTrue(r["results"]["build_status"]["available"])


class Interim(unittest.TestCase):
    def test_interim_check_counts_and_no_outcome(self):
        with tempfile.TemporaryDirectory() as d:
            info = S.write_dataset(os.path.join(d, "x"), seed=9)
            md = os.path.join(info["root"], "_manifests", "rust")
            batches = sorted(info["draw"]["batches"])[:4]
            calls = []
            real = (K.V.needed_class, RM.features)
            K.V.needed_class = lambda *a, **k: calls.append("needed_class")
            try:
                o = IC.check("rust", info["root"], md, batches)
            finally:
                K.V.needed_class = real[0]
            self.assertEqual(calls, [])
            flat = json.dumps(o)
            for word in ("needed", "multipass", "random", "single", "passes", "class"):
                self.assertNotIn(word, flat)
            # expected from the truth of the regions of the finished batches (copy 1 first)
            chosen = {}
            for t in sorted(info["tasks"], key=lambda t: t["copy"]):
                if t["batch"] in batches and t["region_key"] not in chosen:
                    chosen[t["region_key"]] = t
            n_src = 0
            for rk in chosen:
                repo, rid = rk.split("|", 1)
                tr = next(r for r in info["sample"][repo]["regions"] if r["region_id"] == rid)
                n_src += sum(1 for s in tr["sites"] if s["status"] == "site" and s["fam"] != "access" and s["role"] == "src")
            self.assertEqual(o["regions_labelled"], len(chosen))
            self.assertEqual(o["primary_scope"]["traversal_sites"], n_src)
            self.assertAlmostEqual(o["primary_scope"]["sites_per_region"], n_src / len(chosen))
            self.assertAlmostEqual(o["primary_scope"]["ratio_to_planning"], 3 * n_src / len(chosen) / 4.4)
            self.assertEqual(o["rule"]["reallocation_to_be_considered"], o["primary_scope"]["ratio_to_planning"] < 0.6)
            text = IC.render(o)
            self.assertIn("rule: reallocation", text)

    def test_interim_reads_only_finished_batches(self):
        with tempfile.TemporaryDirectory() as d:
            info = S.write_dataset(os.path.join(d, "x"), seed=10)
            md = os.path.join(info["root"], "_manifests", "rust")
            allb = sorted(info["draw"]["batches"])
            # an unfinished batch whose files are garbage must not be read
            with open(os.path.join(info["root"], "rust", allb[-1], "labels.jsonl"), "w") as f:
                f.write("not json at all\n")
            opened = []
            real = K.read_jsonl
            K.read_jsonl = lambda p: (opened.append(p), real(p))[1]
            try:
                o = IC.check("rust", info["root"], md, allb[:-1])
            finally:
                K.read_jsonl = real
            self.assertFalse(any(os.sep + allb[-1] + os.sep in p for p in opened))
            self.assertGreater(o["regions_labelled"], 0)


if __name__ == "__main__":
    unittest.main()
