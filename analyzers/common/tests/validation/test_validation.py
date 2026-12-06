"""Tests for validate.py, compare.py, metrics.py and sample_sites.py.

Run:  python3 -I -m unittest discover -s analyzers/common/tests/validation -v
(from the repository root). Every expected number below is computed by hand in the
comment next to it; none is taken from the code under test.
"""
import copy
import csv
import json
import math
import os
import random
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
COMMON = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, COMMON)
import validate as V  # noqa: E402
import compare as C   # noqa: E402
import metrics as M   # noqa: E402
import sample_sites as S  # noqa: E402

AX = V.AXES
BASE = {"passes": "single", "direction": "forward", "access": "sequential", "size": "none", "position": "none",
        "stability": "none", "mutation": [], "element": "value", "order": "none"}
VEC_STD_VECTOR = {"passes": "multi", "direction": "reverse_step", "access": "contiguous", "size": "exact",
                  "position": "ordered", "stability": "none", "mutation": ["swap", "assign", "append", "structural"],
                  "element": "reference", "order": "sequenced"}


def vec(**kw):
    v = copy.deepcopy(BASE)
    v.update(kw)
    return v


def site(path="src/a.cpp", line=10, col=5, ordinal=0, kind="call", fam="library", level="P2", repo="https://h/o/r",
         commit="a" * 40, ops=(("fold", "terminal"),), required=None, provided=None, code_role="src",
         vendored=False, generated=False, mode="scalar", mutation="none", name="tool", lang="cpp", **extra):
    rec = {"schema_version": "0", "record_type": "site",
           "anchor": {"path": path, "line": line, "col": col, "token": "x", "ordinal": ordinal},
           "repo": repo, "commit": commit, "language": lang,
           "analyzer": {"name": name, "version": "1", "level": level},
           "kind": kind, "kind_family": fam, "stages": [{"op": o, "form": f} for o, f in ops],
           "sources": [{"id": "s0", "role": "input", "structure": {"class": "contiguous_growable"},
                        "provided": provided or copy.deepcopy(VEC_STD_VECTOR),
                        "required": required or vec(size="finite")}],
           "consumption": {"mode": mode, "into": None}, "early_exit": "none", "mutation": mutation,
           "execution": "sequential", "escapes": False,
           "context": {"code_role": code_role, "macro": "none", "vendored": vendored, "generated": generated},
           "resolution": {"kind": "P1", "op": "P1", "structure": "P2", "provided": "P2", "required": "P1",
                          "consumption": "P1", "escapes": "P1", "context": "P0", "early_exit": "P1",
                          "mutation": "P1", "execution": "P1"}}
    if level == "L":
        rec["resolution"] = {k: "L" for k in rec["resolution"]}
    rec.update(extra)
    return rec


def write_jsonl(path, recs):
    with open(path, "w") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")


def codes(rep, severity="error"):
    return sorted({x["code"] for x in rep["findings"] if x["severity"] == severity})


class TmpMixin:
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def validate(self, recs, **kw):
        p = os.path.join(self.d, "r.jsonl")
        write_jsonl(p, recs)
        return V.validate_file(p, **kw)


# ============================================================================ validate.py
class TestValidate(TmpMixin, unittest.TestCase):
    def test_good_record(self):
        rep = self.validate([site()])
        self.assertEqual(rep["errors"], 0, rep["findings"])

    def test_invariants_each_caught(self):
        cases = {
            # value unknown but resolution P1
            "RES-KNOWN-VALUE-UNKNOWN": site(early_exit="unknown"),
            # value determined but resolution unknown
            "RES-UNKNOWN-VALUE-KNOWN": site(resolution={**site()["resolution"], "kind": "unknown"}),
            # P1 analyzer reports P2 (structure, provided)
            "RES-LEVEL-ABOVE-ANALYZER": site(level="P1"),
            "KIND-FAMILY": site(kind="foreach_loop", fam="library"),
            "MUTATION-SUMMARY": site(mutation="assign"),
            "ESCAPE-KINDS": site(escapes=True, mode="lazy_escape"),
            "PROVIDED-ONLY-VALUE": site(required=vec(size="infinite")),
            "KIND-CALL-STAGES": site(ops=(("filter", "lazy"), ("fold", "terminal"))),
            "SCHEMA": site(early_exit="sometimes"),
            "ANCHOR-PATH": site(path="./src/a.cpp"),
        }
        for code, rec in cases.items():
            with self.subTest(code=code):
                rep = self.validate([rec])
                self.assertIn(code, codes(rep), rep["findings"])

    def test_labeller_level(self):
        # an L analyzer may report only L or unknown
        r = site(level="L")
        r["resolution"]["kind"] = "P1"
        self.assertIn("RES-LEVEL-ABOVE-ANALYZER", codes(self.validate([r])))
        self.assertEqual(self.validate([site(level="L")])["errors"], 0)
        # F may report P0..F, never L
        r = site(level="F")
        r["resolution"]["kind"] = "L"
        self.assertIn("RES-LEVEL-ABOVE-ANALYZER", codes(self.validate([r])))

    def test_unknown_requires_resolution_entry(self):
        r = site(early_exit="unknown")
        del r["resolution"]["early_exit"]
        self.assertIn("RES-MISSING-FOR-UNKNOWN", codes(self.validate([r])))
        r["resolution"]["early_exit"] = "unknown"
        self.assertEqual(self.validate([r])["errors"], 0)

    def test_source_level_override(self):
        r = site()
        r["sources"][0]["provided"] = {ax: (["unknown"] if ax == "mutation" else "unknown") for ax in AX}
        self.assertIn("RES-KNOWN-VALUE-UNKNOWN", codes(self.validate([r])))   # site-level provided: P2
        r["sources"][0]["resolution"] = {"provided": "unknown"}
        self.assertEqual(self.validate([r])["errors"], 0)

    def test_duplicate_anchor(self):
        rep = self.validate([site(), site()])
        self.assertIn("ANCHOR-DUP", codes(rep))
        rep = self.validate([site(), site(ordinal=1)])
        self.assertNotIn("ANCHOR-DUP", codes(rep))

    def test_satisfaction_counts(self):
        # provided std::vector vs required: two sources
        # s0 required Δ{finite}: every axis satisfied (9).
        # s1 provided hash-set-like {multi, forward, sequential, exact, none, none, [structural], reference, none}
        #    required Δ{reverse_only, finite, sequenced, swap}: direction no, order no, mutation no (structural
        #    does not satisfy swap); the other 6 yes.
        r = site()
        hs = vec(passes="multi", size="exact", mutation=["structural"], element="reference")
        r["sources"].append({"id": "s1", "role": "input", "structure": {"class": "hash_set"}, "provided": hs,
                             "required": vec(direction="reverse_only", size="finite", order="sequenced",
                                             mutation=["swap"])})
        r["mutation"] = "swap"
        rep = self.validate([r])
        sat = rep["satisfaction_per_axis"]
        self.assertEqual(sum(v["satisfied"] for v in sat.values()), 9 + 6)
        self.assertEqual(sat["direction"]["not_satisfied"], 1)
        self.assertEqual(sat["order"]["not_satisfied"], 1)
        self.assertEqual(sat["mutation"]["not_satisfied"], 1)

    def test_satisfies_rules(self):
        self.assertTrue(V.satisfies("mutation", ["assign"], ["swap"]))       # assign satisfies swap
        self.assertTrue(V.satisfies("mutation", ["structural"], ["append"]))
        self.assertFalse(V.satisfies("mutation", ["swap"], ["assign"]))
        self.assertTrue(V.satisfies("size", "infinite", "none"))
        self.assertFalse(V.satisfies("size", "infinite", "finite"))
        self.assertTrue(V.satisfies("element", "transient", "value"))
        self.assertFalse(V.satisfies("element", "proxy", "reference"))
        self.assertIsNone(V.satisfies("access", "unknown", "random"))

    def test_v1_confidence_field(self):
        self.assertEqual(self.validate([site(schema_version="1", confidence="medium")])["errors"], 0)
        self.assertIn("SCHEMA", codes(self.validate([site(schema_version="1", confidence="sure")])))

    def test_compact_profile(self):
        r = site(level="L")
        del r["resolution"]
        del r["sources"][0]["provided"]
        self.assertIn("SCHEMA", codes(self.validate([r])))
        self.assertEqual(self.validate([r], profile="compact")["errors"], 0)

    def test_labelling_guide_example_is_a_valid_compact_label(self):
        import re
        with open(os.path.join(V.REPO_ROOT, "pilot", "labelling-guide.md")) as f:
            m = re.search(r'```json\n(\{"schema_version".*?)\n```', f.read(), re.S)
        rec = json.loads(m.group(1))
        self.assertEqual(self.validate([rec], profile="compact")["errors"], 0)
        self.assertEqual(V.needed_class(rec), "single")

    def test_minivalidator_agrees_with_jsonschema(self):
        try:
            import jsonschema  # noqa: F401
        except ImportError:
            self.skipTest("jsonschema not installed")
        schema = V.load_schema()
        _, js = V.make_schema_checker(schema, True)
        _, mini = V.make_schema_checker(schema, False)
        recs = [site(), site(early_exit="x"), site(kind=3), {"record_type": "site"}, site(extra_field=1),
                site(required={"passes": "single"}), {"schema_version": "0", "record_type": "instantiation"}]
        r = site()
        r["sources"][0]["provided"]["mutation"] = ["swap", "swap"]
        recs.append(r)
        for i, rec in enumerate(recs):
            with self.subTest(i=i):
                self.assertEqual(bool(js(rec)), bool(mini(rec)))

    def test_needed_class(self):
        self.assertEqual(V.needed_class(site()), "single")
        self.assertEqual(V.needed_class(site(required=vec(access="random"))), "random")
        self.assertEqual(V.needed_class(site(required=vec(passes="multi", direction="double_ended"))), "bidirectional")
        self.assertEqual(V.needed_class(site(required=vec(passes="restartable"))), "multipass")
        self.assertEqual(V.needed_class(site(required=vec(access="unknown"))), "unknown")
        # random already decided: an unknown passes axis cannot raise it
        self.assertEqual(V.needed_class(site(required=vec(access="random", passes="unknown"))), "random")


# ============================================================================ compare.py conformance
class TestConformance(TmpMixin, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = C.expected_rows()

    def test_expected_round_trip_all_languages(self):
        for lang in ("cpp", "rust", "swift", "julia"):
            with self.subTest(lang=lang):
                recs = C.synth_expected(self.rows, lang)
                self.assertTrue(all(r["schema_version"] == "1" for r in recs))
                res = C.conformance(recs, self.rows, lang)
                self.assertEqual(res["idioms_passed"], res["idioms_total"])
                self.assertEqual(res["counts"]["found"], res["counts"]["expected_records"])
                for f, s in res["fields"].items():
                    self.assertEqual(s[C.AGREE], s["expected"], f)
                p = os.path.join(self.d, f"{lang}.jsonl")
                write_jsonl(p, recs)
                self.assertEqual(V.validate_file(p)["errors"], 0)

    def _find(self, recs, idiom_line_pred):
        for i, r in enumerate(recs):
            if idiom_line_pred(r):
                return i
        raise AssertionError("no record")

    def test_perturbed_copy_caught_field_by_field(self):
        for lang in ("cpp", "rust", "swift", "julia"):
            with self.subTest(lang=lang):
                self._perturb(lang)

    def _perturb(self, lang):
        base = C.synth_expected(self.rows, lang)
        sites = [i for i, r in enumerate(base) if r["record_type"] == "site"]
        # (field reported by compare, perturbation, expected status)
        def setk(k, v):
            def f(r):
                r[k] = v
            return f

        def other_kind(r):
            r["kind"] = "pipeline" if r["kind"] != "pipeline" else "call"

        def flip_access(r):
            s = r["sources"][0]["required"]
            s["access"] = "random" if s["access"] != "random" else "sequential"

        def flip_passes(r):
            s = r["sources"][0]["required"]
            s["passes"] = "multi" if s["passes"] != "multi" else "single"

        def unknown_order(r):
            r["sources"][0]["required"]["order"] = "unknown"

        def drop_required_min(r):
            del r["sources"][0]["required_min"]

        def flip_role(r):
            r["sources"][0]["role"] = "sink" if r["sources"][0]["role"] != "sink" else "input"

        def other_op(r):
            r["stages"][0]["op"] = "map" if r["stages"][0]["op"] != "map" else "filter"

        def mode(r):
            r["consumption"]["mode"] = "discarded" if r["consumption"]["mode"] != "discarded" else "scalar"

        def ee(r):
            r["early_exit"] = "data_and_count" if r["early_exit"] != "data_and_count" else "none"

        def vend(r):
            r["context"]["vendored"] = not r["context"]["vendored"]

        def nest(r):
            r["nest_depth"] = 3

        def esc_unknown(r):
            r["escapes"] = "unknown"

        perturb = [("kind", other_kind, C.DISAGREE), ("sources.required.access", flip_access, C.DISAGREE),
                   ("sources.required.passes", flip_passes, C.DISAGREE),
                   ("sources.required.order", unknown_order, C.UNK),
                   ("sources.required_min", drop_required_min, C.ABS),
                   ("sources.role", flip_role, C.DISAGREE), ("stages.ops", other_op, C.DISAGREE),
                   ("consumption.mode", mode, C.DISAGREE), ("early_exit", ee, C.DISAGREE),
                   ("context.vendored", vend, C.DISAGREE), ("nest_depth", nest, C.DISAGREE),
                   ("escapes", esc_unknown, C.UNK)]
        recs = copy.deepcopy(base)
        targets = {}
        for n, (field, fn, st) in enumerate(perturb):
            i = sites[3 * n + 1]
            if field == "kind":
                while "kind" not in self._expected_of(recs[i], lang):
                    i += 1
            fn(recs[i])
            targets[field] = (i, st)
        res = C.conformance(recs, self.rows, lang)
        for field, (i, st) in targets.items():
            with self.subTest(field=field):
                self.assertEqual(res["fields"][field][st], 1, res["fields"][field])
                self.assertEqual(res["fields"][field][C.AGREE], res["fields"][field]["expected"] - 1)
        perturbed_idioms = {self._idiom_of(recs[i], lang) for i, _ in targets.values()}
        failed = {k for k, v in res["idioms"].items() if not v["pass"]}
        self.assertEqual(failed, perturbed_idioms)

    def _marker_index(self, lang):
        site_m, _, _, _ = C.scan_markers(os.path.join(C.CONF_DIR, lang), lang)
        return site_m

    def _idiom_of(self, rec, lang):
        toks = self._marker_index(lang)[(rec["anchor"]["path"], rec["anchor"]["line"])]
        return toks[(rec["anchor"]["col"] - 1) // 10].split(".")[0]

    def _expected_of(self, rec, lang):
        toks = self._marker_index(lang)[(rec["anchor"]["path"], rec["anchor"]["line"])]
        t = toks[(rec["anchor"]["col"] - 1) // 10]
        return next(e for e in C.expected_for_lang(self.rows, lang) if f"{e['idiom']}.{e['record']}" == t)

    def test_missing_extra_nosite_helper_unmarked(self):
        lang = "cpp"
        recs = C.synth_expected(self.rows, lang)
        site_m, helper, nosite, _ = C.scan_markers(os.path.join(C.CONF_DIR, lang), lang)
        removed = recs.pop(0)                                      # missing record
        extra = copy.deepcopy(recs[0])                             # duplicate on a SITE line
        extra["anchor"]["col"] += 3
        hl = sorted(helper)[0]
        nl, trap = sorted(nosite.items())[0]
        on_helper = copy.deepcopy(recs[1])
        on_helper["anchor"].update(path=hl[0], line=hl[1])
        on_nosite = copy.deepcopy(recs[1])
        on_nosite["anchor"].update(path=nl[0], line=nl[1])
        unmarked = copy.deepcopy(recs[1])
        unmarked["anchor"].update(line=1)
        res = C.conformance(recs + [extra, on_helper, on_nosite, unmarked], self.rows, lang)
        c = res["counts"]
        self.assertEqual((c["missing"], c["extra_on_site_lines"], c["helper_ignored"], c["nosite_violations"],
                          c["unmarked"]), (1, 1, 1, 1, 1))
        self.assertFalse(res["idioms"][trap]["pass"])
        self.assertFalse(res["idioms"][self._idiom_of(removed, lang)]["pass"])

    def test_partial_labeller_records(self):
        """A labeller omits required_min and gives unknown structure: present/known agreement split."""
        lang = "swift"
        recs = C.synth_expected(self.rows, lang)
        n_src = 0
        for r in recs:
            if r["record_type"] != "site":
                continue
            for s in r["sources"]:
                s.pop("required_min", None)
                s["structure"]["class"] = "unknown"
                n_src += 1
        res = C.conformance(recs, self.rows, lang)
        f = res["fields"]
        # every paired expected source: required_min absent, class unknown (the expected class is never unknown
        # in the swift records except where the expected record itself says unknown)
        n_exp_unknown_class = sum(1 for e in C.expected_for_lang(self.rows, lang) if e["record_type"] == "site"
                                  for s in e["sources"] if s["structure"]["class"] == "unknown")
        self.assertEqual(f["sources.required_min"][C.ABS], n_src)
        self.assertEqual(f["sources.class"][C.UNK], n_src - n_exp_unknown_class)
        self.assertEqual(f["sources.required"]["agreement_present"], 1.0)
        self.assertAlmostEqual(f["sources.class"]["unknown_share"],
                               (n_src - n_exp_unknown_class) / f["sources.class"]["expected"])


# ============================================================================ compare.py pairwise
class TestPairwise(unittest.TestCase):
    def build(self):
        R = [site(line=10, col=5),                              # r1 exact with t1
             site(line=20, col=9, kind="foreach_loop", fam="loop", ops=(("for_each", "terminal"),), mode="loop"),
             site(line=30, col=10),                              # r3 near with t3 (col 12), not t3b (col 30)
             site(line=40, col=3, required=vec(access="random")),  # exact; required.access disagrees
             site(line=50, col=1)]                               # missed by T
        T = [site(line=10, col=5, name="p1", level="P1"),
             site(line=20, col=9, kind="foreach_loop", fam="loop", ops=(("for_each", "terminal"),), mode="loop",
                  name="p1", level="P1", code_role="test"),
             site(line=30, col=12, name="p1", level="P1"),
             site(line=30, col=30, name="p1", level="P1", kind="index_loop", fam="loop",
                  ops=(("for_each", "terminal"),), mode="loop"),  # same line, other family: not a near match
             site(line=40, col=3, name="p1", level="P1", required=vec(access="unknown"))]
        return R, T

    def test_matching_and_detection(self):
        R, T = self.build()
        res = C.pairwise(R, T)
        p = res["scopes"]["all"]["pooled"]
        # exact: lines 10, 20, 40 -> 3; |T| = 5, |R| = 5
        self.assertEqual((p["exact"], p["near"]), (3, 1))
        self.assertAlmostEqual(p["precision"], 3 / 5)
        self.assertAlmostEqual(p["recall"], 3 / 5)
        lib = res["scopes"]["all"]["per_kind_family"]["library"]
        # library: R has 4 (lines 10,30,40,50), T has 3 (10,30@12,40); exact library 2
        self.assertAlmostEqual(lib["precision"], 2 / 3)
        self.assertAlmostEqual(lib["recall"], 2 / 4)
        loop = res["scopes"]["all"]["per_kind_family"]["loop"]
        self.assertAlmostEqual(loop["precision"], 1 / 2)   # T loop: lines 20 and 30@30
        self.assertAlmostEqual(loop["recall"], 1 / 1)
        # primary scope: T's line-20 record has code_role test and is dropped -> exact 2, |T| 4, |R| 5
        q = res["scopes"]["primary"]["pooled"]
        self.assertEqual(q["exact"], 2)
        self.assertAlmostEqual(q["precision"], 2 / 4)
        self.assertAlmostEqual(q["recall"], 2 / 5)

    def test_planted_anchor_disagreement_is_near_match(self):
        R, T = self.build()
        exact, near, ur, ut, _, _ = C.match_records([r for r in R], [t for t in T])
        self.assertEqual(len(near), 1)
        r, t, d = near[0]
        self.assertEqual((r["anchor"]["line"], r["anchor"]["col"], t["anchor"]["col"], d), (30, 10, 12, 2))
        self.assertEqual(sorted(x["anchor"]["line"] for x in ur), [50])
        self.assertEqual(sorted((x["anchor"]["line"], x["anchor"]["col"]) for x in ut), [(30, 30)])

    def test_near_match_greedy_order(self):
        # r at cols 10 and 20, t at cols 19 and 11: pairs (20,19) d=1 then (10,11) d=1
        R = [site(line=5, col=10), site(line=5, col=20)]
        T = [site(line=5, col=19), site(line=5, col=11)]
        _, near, _, _, _, _ = C.match_records(R, T)
        self.assertEqual(sorted((r["anchor"]["col"], t["anchor"]["col"]) for r, t, _ in near), [(10, 11), (20, 19)])

    def test_field_confusion_with_unknown(self):
        R, T = self.build()
        res = C.pairwise(R, T)
        f = res["fields"]["sources.required.access"]
        # exact matches: lines 10, 20 (sequential/sequential) and 40 (random/unknown)
        self.assertEqual(f["confusion"], {"sequential": {"sequential": 2}, "random": {"unknown": 1}})
        self.assertAlmostEqual(f["raw"]["est"], 2 / 3)
        self.assertAlmostEqual(f["raw_known"], 1.0)
        self.assertAlmostEqual(f["test_unknown_share"], 1 / 3)
        nc = res["fields"]["needed_class"]["confusion"]
        self.assertEqual(nc, {"single": {"single": 2}, "random": {"unknown": 1}})

    def test_compact_label_against_analyzer(self):
        R, _ = self.build()
        lab = site(line=10, col=5, level="L", name="labeller-1")
        del lab["resolution"]
        del lab["sources"][0]["provided"]
        res = C.pairwise(R, [lab])
        self.assertEqual(res["scopes"]["all"]["pooled"]["exact"], 1)
        self.assertEqual(res["fields"]["sources.provided.passes"]["confusion"], {"multi": {"(absent)": 1}})
        self.assertEqual(res["fields"]["sources.required.size"]["n_both_present"], 1)


# ============================================================================ metrics.py
class TestAgreement(unittest.TestCase):
    def test_imbalanced_2x2(self):
        # 100 sites, table [[90, 5], [5, 0]] (rater A rows, rater B columns).
        # p_a = 0.90; p_A1 = p_B1 = 0.95; kappa p_e = 0.95^2 + 0.05^2 = 0.905 -> kappa = -0.005/0.095 = -0.0526316
        # AC1 pi = (0.95, 0.05), p_e = 2 * 0.95 * 0.05 / 1 = 0.095 -> AC1 = 0.805 / 0.905 = 0.8895028
        # alpha: o11 = 180, o12 = o21 = 10, o22 = 0; n = 200; n1 = 190, n2 = 10
        #        alpha = 1 - 199 * 20 / (2 * 190 * 10) = 1 - 3980/3800 = -0.0473684
        pairs = [("s", "s")] * 90 + [("s", "r")] * 5 + [("r", "s")] * 5
        res = M.agreement(pairs, categories=["s", "r"])
        o = res["overall"]
        self.assertAlmostEqual(o["raw"]["est"], 0.9)
        self.assertAlmostEqual(o["kappa"]["est"], -0.005 / 0.095)
        self.assertAlmostEqual(o["ac1"]["est"], 0.805 / 0.905)
        self.assertAlmostEqual(o["alpha"]["est"], 1 - 3980 / 3800)
        # specific agreement for s: 2*90/(180+5+5) = 180/190; for r: 0/(0+5+5) = 0
        self.assertAlmostEqual(res["per_class"]["s"]["specific_agreement"], 180 / 190)
        self.assertAlmostEqual(res["per_class"]["r"]["specific_agreement"], 0.0)

    def test_three_classes(self):
        # rows A, cols B: [[20,5,0],[3,10,2],[0,0,10]], n = 50
        # p_a = 40/50 = 0.8; rows .5 .3 .2; cols .46 .3 .24; p_e = .23 + .09 + .048 = .368
        # kappa = .432/.632 ; pi = .48 .30 .22 ; sum pi(1-pi) = .2496 + .21 + .1716 = .6312 ; p_e = .3156
        # AC1 = .4844/.6844
        t = [[20, 5, 0], [3, 10, 2], [0, 0, 10]]
        cats = ["a", "b", "c"]
        pairs = [(cats[i], cats[j]) for i in range(3) for j in range(3) for _ in range(t[i][j])]
        res = M.agreement(pairs, categories=cats)
        self.assertAlmostEqual(res["overall"]["kappa"]["est"], 0.432 / 0.632)
        self.assertAlmostEqual(res["overall"]["ac1"]["est"], 0.4844 / 0.6844)
        self.assertAlmostEqual(res["per_class"]["a"]["specific_agreement"], 40 / 48)

    def test_alpha_missing_and_three_coders(self):
        # units: (1,1,1) (1,2,None) (2,2,2) ; pairable values: 3+2+3 = 8
        # o: unit1 pairs 1-1 x6 /2 = 3 ; unit2 1-2,2-1 /1 -> o12 = o21 = 1 ; unit3 o22 += 3
        # n1 = 3 + 1 = 4, n2 = 3 + 1 = 4, n = 8 ; D: 1 - 7 * 2 / (2*4*4) = 1 - 14/32 = 0.5625
        self.assertAlmostEqual(M.krippendorff_alpha([[1, 1, 1], [1, 2, None], [2, 2, 2]]), 1 - 14 / 32)

    def test_cluster_bootstrap_interval(self):
        rng = random.Random(1)
        pairs, cl = [], []
        for repo in range(30):
            for _ in range(8):
                a = rng.choice("sssmr")
                pairs.append((a, a if rng.random() < 0.8 else rng.choice("smr")))
                cl.append(repo)
        res = M.agreement(pairs, clusters=cl, B=300)
        lo, hi = res["overall"]["raw"]["ci"]
        self.assertLessEqual(lo, res["overall"]["raw"]["est"])
        self.assertGreaterEqual(hi, res["overall"]["raw"]["est"])
        self.assertIn("ac1_ci", res["per_class"]["s"])


def planted_population():
    """Two build-status strata with known true class counts and misclassification matrices.
    Classes: S(ingle), M(ultipass), R(andom).
    OK:   true (600, 300, 100); P(proxy|true): S -> (.9,.1,0), M -> (.2,.7,.1), R -> (.1,.2,.7)
          proxy counts S = 540+60+10 = 610, M = 60+210+20 = 290, R = 30+70 = 100
    FAIL: true (200, 200, 100); S -> (.6,.4,0), M -> (.4,.5,.1), R -> (0,.2,.8)
          proxy counts S = 120+80 = 200, M = 80+100+20 = 200, R = 20+80 = 100
    Each repository holds 50 proxy sites of one stratum; the calibration sample takes 1/10 of
    the (proxy, true) cells (exact proportions), each site with weight 10."""
    cells = {"OK": {("S", "S"): 540, ("S", "M"): 60, ("M", "S"): 60, ("M", "M"): 210, ("M", "R"): 30,
                    ("R", "S"): 10, ("R", "M"): 20, ("R", "R"): 70},
             "FAIL": {("S", "S"): 120, ("S", "M"): 80, ("M", "S"): 80, ("M", "M"): 100, ("M", "R"): 20,
                      ("R", "M"): 20, ("R", "R"): 80}}
    # key: (true, proxy) -> count
    proxy, calib = [], []
    for h, cc in cells.items():
        sites = []
        for (t, p), n in sorted(cc.items()):
            sites += [(t, p)] * n
        for k, (t, p) in enumerate(sites):
            repo = f"{h}-{k % 20}"
            proxy.append({"cluster": repo, "stratum": h, "proxy": p, "weight": 1.0})
        for (t, p), n in sorted(cc.items()):
            for k in range(n // 10):
                calib.append({"cluster": f"{h}-{k % 20}", "stratum": h, "proxy": p, "truth": t, "weight": 10.0})
    return proxy, calib


class TestCorrection(unittest.TestCase):
    def test_planted_matrix_recovered(self):
        proxy, calib = planted_population()
        truth = {"S": 800 / 1500, "M": 500 / 1500, "R": 200 / 1500}
        for method in ("calibration", "matrix"):
            with self.subTest(method=method):
                r = M.correct_shares(proxy, calib, ["S", "M", "R"], method=method)
                for c in truth:
                    self.assertAlmostEqual(r["shares"][c], truth[c], places=10)
                fail = r["by_stratum"]["FAIL"]["shares"]
                self.assertAlmostEqual(fail["S"], 0.4)
                self.assertAlmostEqual(fail["R"], 0.2)
        # the naive proxy share of S is (610 + 200)/1500 against the true 800/1500
        r = M.correct_shares(proxy, calib, ["S", "M", "R"])
        self.assertAlmostEqual(r["naive"]["S"], 810 / 1500)

    def test_matrix_recovers_inverse(self):
        # matrix-method internals: M(OK) row S estimated as (.9, .1, 0) from the weighted calibration
        proxy, calib = planted_population()
        ok = [s for s in calib if s["stratum"] == "OK"]
        tot = {"S": 610, "M": 290, "R": 100}
        raw, clipped, cond, N, w = M._matrix_estimate(tot, ok, ["S", "M", "R"], ["S", "M", "R"])
        self.assertAlmostEqual(raw["S"], 0.6)
        self.assertAlmostEqual(raw["M"], 0.3)
        self.assertAlmostEqual(raw["R"], 0.1)
        self.assertGreater(cond, 1)

    def test_pooled_correction_biased_for_one_stratum(self):
        """Correcting the FAIL stratum with the pooled error structure (S3) is biased; the
        stratified correction recovers FAIL's true shares (.4, .4, .2)."""
        proxy, calib = planted_population()
        pf = [s for s in proxy if s["stratum"] == "FAIL"]
        strat = M.correct_shares(pf, [s for s in calib if s["stratum"] == "FAIL"], ["S", "M", "R"])
        pooled = M.correct_shares(pf, calib, ["S", "M", "R"], stratify=False)
        self.assertAlmostEqual(strat["shares"]["S"], 0.4)
        # pooled P(true=S | proxy=S) = (540+120)/(610+200) = 660/810; P(S|M) = (60+80)/(290+200) = 140/490;
        # P(S|R) = 0 (proxy-R cells hold true M and R only); FAIL proxy totals (200, 200, 100)
        self.assertAlmostEqual(pooled["shares"]["S"], (200 * 660 / 810 + 200 * 140 / 490) / 500)
        self.assertGreater(abs(pooled["shares"]["S"] - 0.4), 0.03)   # bias 0.040

    def test_unknown_proxy_column_least_squares(self):
        # true (A: 100, B: 100); A -> proxy (A .8, unknown .2); B -> proxy (A .1, B .6, unknown .3)
        # proxy totals A = 80+10 = 90, B = 60, unknown = 20+30 = 50 ; calibration = all sites, weight 1
        calib = ([{"proxy": "A", "truth": "A"}] * 80 + [{"proxy": "unknown", "truth": "A"}] * 20 +
                 [{"proxy": "A", "truth": "B"}] * 10 + [{"proxy": "B", "truth": "B"}] * 60 +
                 [{"proxy": "unknown", "truth": "B"}] * 30)
        proxy = [{"proxy": s["proxy"]} for s in calib]
        for method in ("calibration", "matrix"):
            r = M.correct_shares(proxy, calib, ["A", "B"], proxy_classes=["A", "B", "unknown"], method=method)
            self.assertAlmostEqual(r["shares"]["A"], 0.5)
            self.assertAlmostEqual(r["shares"]["B"], 0.5)

    def test_bootstrap_ci_contains_point(self):
        proxy, calib = planted_population()
        r = M.correct_shares_ci(proxy, calib, ["S", "M", "R"], B=100)
        for c in ("S", "M", "R"):
            lo, hi = r["ci"][c]
            self.assertLessEqual(lo, r["shares"][c] + 1e-9)
            self.assertGreaterEqual(hi, r["shares"][c] - 1e-9)


class TestDifferential(unittest.TestCase):
    def test_planted_differential_detected(self):
        _, calib = planted_population()
        r = M.differential_error(calib, "stratum", permutations=499, B=200)
        self.assertLess(r["p_value"], 0.05)
        # error rates (calibration is an exact 1/10 of every cell): OK off-diagonal cells
        # 60+60+30+10+20 = 180 of 1000 -> .18 ; FAIL: 80+80+20+20 = 200 of 500 -> .4
        self.assertAlmostEqual(r["by_group"]["OK"]["error_rate"], 0.18)
        self.assertAlmostEqual(r["by_group"]["FAIL"]["error_rate"], 0.4)
        # groups sorted: FAIL first, so the reported difference is OK - FAIL
        self.assertEqual(r["error_rate_difference"]["groups"], ["OK", "FAIL"])
        self.assertAlmostEqual(r["error_rate_difference"]["est"], 0.18 - 0.4)

    def test_no_difference(self):
        _, calib = planted_population()
        ok = [s for s in calib if s["stratum"] == "OK"]
        twin = [dict(s, stratum="FAIL", cluster="X" + s["cluster"]) for s in ok]
        r = M.differential_error(ok + twin, "stratum", permutations=199)
        self.assertAlmostEqual(r["statistic"], 0.0)
        self.assertEqual(r["p_value"], 1.0)

    def test_site_level_covariate_rejected_at_cluster_level(self):
        calib = [{"cluster": "a", "proxy": "S", "truth": "S", "g": 1}, {"cluster": "a", "proxy": "S", "truth": "S", "g": 2}]
        with self.assertRaises(ValueError):
            M.differential_error(calib, "g", permutations=9)


class TestWeightedShares(unittest.TestCase):
    def repos(self):
        return [{"repo": "r1", "stratum": "h1", "w": 5, "N_h": 10, "L": 100, "D": 2, "counts": {"single": 3, "random": 1}},
                {"repo": "r2", "stratum": "h1", "w": 5, "N_h": 10, "L": 300, "D": 0, "counts": {"single": 1, "random": 1}},
                {"repo": "r3", "stratum": "h2", "w": 4, "N_h": 4, "L": 200, "D": 6, "counts": {"random": 2}}]

    def test_three_weightings(self):
        res = M.weighted_shares(self.repos(), ["single", "random"])
        e = res["estimates"]
        # repo: (5*.25 + 5*.5 + 4*1)/14 = 7.75/14
        self.assertAlmostEqual(e["repo"]["random"]["est"], 7.75 / 14)
        # loc: (5*100*.25 + 5*300*.5 + 4*200*1)/(500+1500+800) = 1675/2800
        self.assertAlmostEqual(e["loc"]["random"]["est"], 1675 / 2800)
        # dependents: (5*2*.25 + 0 + 4*6*1)/(10 + 0 + 24) = 26.5/34
        self.assertAlmostEqual(e["dependents"]["random"]["est"], 26.5 / 34)
        # site: (5*1 + 5*1 + 4*2)/(5*4 + 5*2 + 4*2) = 18/38
        self.assertAlmostEqual(e["site"]["random"]["est"], 18 / 38)
        self.assertAlmostEqual(e["repo"]["single"]["est"] + e["repo"]["random"]["est"], 1.0)
        # linearised SE (repo, random): R = 7.75/14; h1: z1 = 5(.25-R)/14, z2 = 5(.5-R)/14,
        # sum of squared deviations from their mean = (z1-z2)^2/2 = (5*.25/14)^2/2 ; f = 2/10 = .2 > .05
        # var = (1-.2) * 2/1 * (1.25/14)^2/2 = .8 * (1.25/14)^2 ; h2 has one repository -> 0
        self.assertAlmostEqual(e["repo"]["random"]["se_linearised"], math.sqrt(0.8 * (1.25 / 14) ** 2))
        self.assertTrue(any("one sampled repository" in w for w in res["warnings"]))

    def test_load_sample_weights_pilot_file(self):
        p = os.path.join(V.REPO_ROOT, "sampling", "pilot-sample", "rust.csv")
        w = M.load_sample_weights([p])
        self.assertTrue(w)
        x = next(iter(w.values()))
        self.assertAlmostEqual(x["w"] * x["pi"], 1.0, places=2)

    def test_corrected_counts_feed_weighting(self):
        # one stratum, P(S|S)=1, P(S|M)=.5, P(M|M)=.5 ; repo counts proxy S=2, M=2 -> corrected S=3, M=1
        calib = [{"proxy": "S", "truth": "S"}, {"proxy": "M", "truth": "S"}, {"proxy": "M", "truth": "M"}]
        y = M.correct_repo_counts({"r": {"S": 2, "M": 2}}, calib, ["S", "M"], lambda r: "_")
        self.assertAlmostEqual(y["r"]["S"], 3)
        self.assertAlmostEqual(y["r"]["M"], 1)


# ============================================================================ sample_sites.py
class TestSampleSites(TmpMixin, unittest.TestCase):
    def test_allocate(self):
        # round 1: share 2 -> S 2, M 1 (capped), R 2, B 2 ; remaining 3 over S, R -> 1 each ; remainder 1 -> S
        self.assertEqual(S.allocate({"single": 50, "multipass": 1, "random": 7, "bidirectional": 2}, 10),
                         {"single": 4, "multipass": 1, "bidirectional": 2, "random": 3})
        self.assertEqual(S.allocate({"single": 20, "multipass": 5, "random": 9}, 10),
                         {"single": 4, "multipass": 3, "random": 3})
        self.assertEqual(S.allocate({"single": 2, "random": 3}, 10), {"single": 2, "random": 3})

    def _records(self):
        recs = []
        # repo A: 12 single, 4 random, 1 vendored single (excluded)
        for i in range(12):
            recs.append(site(repo="https://github.com/o/a", line=10 + i, col=1, level="P1"))
        for i in range(4):
            recs.append(site(repo="https://github.com/o/a", line=100 + i, col=1, level="P1",
                             required=vec(access="random")))
        recs.append(site(repo="https://github.com/o/a", path="vendor/x.cpp", line=5, level="P1", vendored=True))
        # repo B: 3 sites only
        for i in range(3):
            recs.append(site(repo="https://github.com/o/b", line=1 + i, col=1, level="P1"))
        return recs

    def _sample_csv(self):
        p = os.path.join(self.d, "s.csv")
        with open(p, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["language", "unit_key", "repository_url", "stratum", "N_h", "n_h", "pi_i", "w_i", "outcome"])
            w.writerow(["cpp", "https://github.com/o/a", "https://github.com/o/a", "R|T1", 20, 4, 0.2, 5, "SELECTED"])
            w.writerow(["cpp", "https://github.com/o/b", "https://github.com/o/b", "R|T2", 10, 5, 0.5, 2, "SELECTED"])
        return p

    def test_draw_and_probabilities(self):
        wts = M.load_sample_weights([self._sample_csv()])
        A = S.draw_sample_a(self._records(), wts, {"github.com/o/a": "BUILD-FAIL"}, "seed", 10)
        a = [d for d in A if d["repo"].endswith("/a")]
        b = [d for d in A if d["repo"].endswith("/b")]
        # repo a: 2 classes, 5 each; single: pi_j|i = 5/12, pi_j = .2*5/12 ; random: 4 sites -> 4, surplus 1 -> single
        self.assertEqual(sum(1 for d in a if d["proxy_class"] == "single"), 6)
        self.assertEqual(sum(1 for d in a if d["proxy_class"] == "random"), 4)
        d = next(d for d in a if d["proxy_class"] == "single")
        self.assertAlmostEqual(d["pi_j"], 0.2 * 6 / 12)
        self.assertAlmostEqual(d["weight"], 1 / (0.2 * 6 / 12))
        self.assertEqual(d["build_status"], "BUILD-FAIL")
        self.assertEqual(len(b), 3)
        self.assertAlmostEqual(b[0]["pi_j"], 0.5)
        self.assertFalse(any(x["anchor"]["path"].startswith("vendor/") for x in A))
        # determinism
        A2 = S.draw_sample_a(self._records(), wts, {}, "seed", 10)
        self.assertEqual([x["site_id"] for x in A], [x["site_id"] for x in A2])
        A3 = S.draw_sample_a(self._records(), wts, {}, "other-seed", 10)
        self.assertNotEqual(sorted(x["site_id"] for x in A if x["proxy_class"] == "single"),
                            sorted(x["site_id"] for x in A3 if x["proxy_class"] == "single"))

    def test_tasks_hide_analyzer_values(self):
        wts = M.load_sample_weights([self._sample_csv()])
        A = S.draw_sample_a(self._records(), wts, {}, "seed", 10)
        tasks = S.make_tasks(A, "seed")
        text = json.dumps(tasks)
        for forbidden in ('"kind"', '"stages"', '"sources"', '"proxy_class"', '"build_status"', '"required"',
                          '"consumption"', '"pi_j"', '"weight"', '"tool"'):
            self.assertNotIn(forbidden, text)
        t = tasks[0]
        self.assertIn("anchor", t)
        self.assertEqual(t["label_skeleton"]["analyzer"]["level"], "L")

    def test_sample_b_inclusion_probability(self):
        root = os.path.join(self.d, "co")
        os.makedirs(os.path.join(root, "src"))
        for name in ("a.cpp", "b.cpp"):
            with open(os.path.join(root, "src", name), "w") as f:
                f.write("".join(f"int x{i};\n" for i in range(10)))
        spans = {("R", "src/a.cpp"): [(1, 4, "f")], ("R", "src/b.cpp"): [(1, 4, "g")]}
        B = S.draw_sample_b({"R": "cpp"}, {"R": root}, {}, {}, "seed", r=3, spans=spans)
        for d in B:
            if d["unit"] == "function":
                # L = 20 nonblank lines, len_f = 4: 1 - C(16,3)/C(20,3) = 1 - 560/1140
                self.assertAlmostEqual(d["pi_f_given_i"], 1 - 560 / 1140)
            else:
                # 50-line block holding all 10 lines of the file: 1 - C(10,3)/C(20,3) = 1 - 120/1140
                self.assertAlmostEqual(d["pi_f_given_i"], 1 - 120 / 1140)
        self.assertEqual(sum(len(d["drawn_lines"]) for d in B), 3)



# ============================================================================ cross-check on real labels
class TestLegacyLabels(unittest.TestCase):
    """pilot/labels/conformance/{L1,L2}: the coordinator's ad-hoc agreement.py reports, for C++,
    L1 vs L2 agreement 0.982 on early_exit and 0.961 on required.size (agreement.md). The
    comparator, run on the converted labels, must give the same counts (111/113, 124/129)."""

    def test_agrees_with_independent_script(self):
        base = os.path.join(V.REPO_ROOT, "pilot", "labels", "conformance")
        a, b = os.path.join(base, "L1", "cpp.jsonl"), os.path.join(base, "L2", "cpp.jsonl")
        if not (os.path.exists(a) and os.path.exists(b)):
            self.skipTest("pilot labels not present")
        la = C.load_any(a)
        self.assertTrue(all(r.get("confidence") in ("high", "medium", "low") for r in la))   # schema v1 field
        res = C.pairwise(la, C.load_any(b))
        f = res["fields"]
        self.assertEqual(f["early_exit"]["n_both_present"], 113)
        self.assertAlmostEqual(f["early_exit"]["raw"]["est"], 111 / 113)
        self.assertEqual(f["sources.required.size"]["n_both_present"], 129)
        self.assertAlmostEqual(f["sources.required.size"]["raw"]["est"], 124 / 129)


if __name__ == "__main__":
    unittest.main()
