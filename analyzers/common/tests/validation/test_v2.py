"""Tests of the spec version 2 changes in validate.py and compare.py (CHANGELOG v2 section 7,
V-1 to V-11 and K-1 to K-6; the two pilot comparison defects).

Run:  python3 -I -m unittest discover -s analyzers/common/tests/validation -v
Every expected number is computed by hand in the comment next to it.
"""
import copy
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import validate as V  # noqa: E402
import compare as C   # noqa: E402
from test_validation import site, vec, write_jsonl, codes, TmpMixin, VEC_STD_VECTOR  # noqa: E402


def v2(rec, **kw):
    r = copy.deepcopy(rec)
    r["schema_version"] = "2"
    r.update(kw)
    return r


def access(op="index_read", k="variable", ac="computed_index", level="P2", **kw):
    st = {"op": op, "form": "terminal"}
    if k is not None:
        st["args"] = {"k": k}
    r = v2(site(kind="access", fam="access", level=level, mode="scalar"), stages=[st])
    if ac is not None:
        r["access_class"] = ac
    r.update(kw)
    return r


def label(line, col=5, fn="f", expr="v", group=None, with_=None, passes="restartable", fam="loop", **kw):
    ops = (("for_each", "terminal"),) if fam == "loop" else (("fold", "terminal"),)
    kind = "foreach_loop" if fam == "loop" else "call"
    r = v2(site(line=line, col=col, level="L", name="lab", kind=kind, fam=fam, ops=ops,
                mode="loop" if fam == "loop" else "scalar", required=vec(size="finite", passes=passes)),
           function=fn, confidence="high")
    r["sources"][0]["expr"] = expr
    del r["resolution"]
    if group:
        r["retraversal_group"] = group
    if with_ is not None:
        r["retraversal_with"] = with_
    r.update(kw)
    return r


def A(line, col=5):
    return {"path": "src/a.cpp", "line": line, "col": col}


class TestLanguageRules(unittest.TestCase):
    def test_r_lang_table_and_header_rule(self):
        self.assertEqual(V.lang_of_path("x/y.INO"), ("cpp", "extension"))       # case-insensitive, Arduino
        self.assertEqual(V.lang_of_path("a.c"), ("c", "extension"))
        self.assertEqual(V.lang_of_path("a.mm"), ("objcpp", "extension"))
        self.assertEqual(V.lang_of_path("a.cuh"), ("other", "extension"))
        self.assertEqual(V.lang_of_path("a.swiftinterface")[0], "other")
        self.assertEqual(V.lang_of_path("a.h"), (None, "header_rule"))           # undecided without text
        # R-LANG-2: C++ token decides; else no .c file -> cpp; else c. Tokens in comments do not count.
        self.assertEqual(V.lang_of_path("a.h", "namespace x {}", True)[0], "cpp")
        self.assertEqual(V.lang_of_path("a.h", "// namespace\nint f(void);", True)[0], "c")
        self.assertEqual(V.lang_of_path("a.h", "int f(void);", False)[0], "cpp")
        self.assertEqual(V.lang_of_path("a.h", "#include <vector>\n", True)[0], "cpp")
        self.assertEqual(V.lang_of_path("a.h", "#include <stdio.h>\n", True)[0], "c")
        self.assertTrue(V.vendored_path("libs/zfp-0.5.5/x.cpp") and V.vendored_path("Contrib/x.cpp"))
        self.assertFalse(V.vendored_path("src/x.cpp"))
        self.assertTrue(V.generated_path("a/msg.pb.cc") and V.generated_path("cmake-build-debug/x.cpp"))


class TestValidateV2(TmpMixin, unittest.TestCase):
    def test_file_records(self):
        ok = {"schema_version": "2", "record_type": "file", "repo": "r", "commit": "a" * 40,
              "analyzer": {"name": "f", "version": "1", "level": "F"}, "path": "src/a.cpp", "language": "cpp",
              "analysed": True}
        rep = self.validate([ok, dict(ok, path="src/b.c", language="c", analysed=False, reason="outside_population")])
        self.assertEqual((rep["errors"], rep["warnings"], rep["files"]), (0, 0, 2))
        bad = [dict(ok, path="src/c.c", language="c"),                 # analysed outside the population: error
               dict(ok, path="src/d.cpp", analysed=False),             # no reason: warning
               dict(ok, path="src/e.rs"),                              # language cpp for .rs: warning
               dict(ok, path="/abs/f.cpp")]                            # path form: error
        rep = self.validate(bad)
        self.assertEqual(codes(rep), ["ANCHOR-PATH", "LANGUAGE-SCOPE"])
        self.assertEqual(codes(rep, "warning"), ["FILE-REASON", "LANGUAGE-EXTENSION"])

    def test_site_language(self):
        rep = self.validate([v2(site(path="sketch.ino")), v2(site(path="x.h", line=2)), v2(site(path="y.rs", line=3)),
                             v2(site(path="z.c", lang="c", line=4))])
        self.assertEqual(codes(rep), ["LANGUAGE-SCOPE"])                 # only the c record
        w = [x for x in rep["findings"] if x["code"] == "LANGUAGE-EXTENSION"]
        self.assertEqual([x["line"] for x in w], [3])                     # y.rs only (.ino and .h are fine)

    def test_escape_mode_v3(self):
        loop = site(kind="foreach_loop", fam="loop", ops=(("for_each", "terminal"),), mode="loop", escapes=True,
                    escape_kinds=["returned"])
        lib = site(line=11, escapes=True, escape_kinds=["returned"])           # scalar + escapes: still warned
        mu = site(line=12, kind="pipeline", ops=(("map", "lazy"), ("fold", "terminal")), mode="multi_use",
                  escapes=True, escape_kinds=["stored"], uses=[{"op": "fold", "form": "terminal"}])
        rep = self.validate([loop, lib, mu])
        self.assertEqual([x["line"] for x in rep["findings"] if x["code"] == "ESCAPE-MODE"], [2])

    def test_access_class_and_index_kind(self):
        recs = [access(),                                                   # 1 ok
                access(ac="const_index", line=11),                         # 2 wrong class
                access(ac=None, line=12),                                  # 3 missing class
                access(op="front", k=None, ac="const_index", line=13),     # 4 ok: front without k
                access(op="erase", k=None, ac="structural", line=14),      # 5 erase without args.k
                v2(site(line=15), access_class="size_query"),              # 6 class on a library site
                site(kind="access", fam="access", line=16, mode="scalar", ops=(("index_read", "terminal"),)),  # 7 v1: no checks
                access(op="size", k=None, ac="size_query", line=17, early_exit="data"),   # 8 v2 early exit: error
                site(kind="access", fam="access", line=18, mode="scalar", ops=(("size", "terminal"),), early_exit="data"),
                access(op="raw_view", k=None, ac="raw_view", line=19, consumption={"mode": "scalar", "into": None})]
        rep = self.validate(recs)
        by = {}
        for x in rep["findings"]:
            by.setdefault(x["code"], []).append((x["line"], x["severity"]))
        self.assertEqual(sorted(by["ACCESS-CLASS"]), [(2, "error"), (3, "error"), (6, "error")])
        self.assertEqual(by["INDEX-KIND"], [(5, "error")])
        self.assertEqual(sorted(by["ACCESS-EARLY-EXIT"]), [(8, "error"), (9, "warning")])   # v1 record: warning
        self.assertEqual(by["RAW-VIEW-MODE"], [(10, "error")])
        # V-11 counts: access-family records 1,2,3,4,5,7,8,9,10 -> 9; classes as written
        self.assertEqual(rep["by_access_class"], {"computed_index": 1, "const_index": 2, "(absent)": 3,
                                                  "structural": 1, "size_query": 1, "raw_view": 1})
        self.assertEqual(V.expected_access_class(access(op="swap_elements", k="constant")), "const_index")
        self.assertIsNone(V.expected_access_class(access(op="nth", k="literal")))     # no R-ACCESS row

    def test_status(self):
        und = v2(site(), site_status="undetermined", status_basis="external_type")
        recs = [und,                                                                    # 1 ok (P2)
                v2(site(line=11), site_status="undetermined"),                         # 2 no basis
                v2(site(line=12), status_basis="external_type"),                       # 3 basis on a site
                v2(site(line=13, level="L"), site_status="undetermined", status_basis="external_type",
                   status_checked=["declaration", "uses"], confidence="high"),         # 4 checklist incomplete
                v2(site(line=14, level="L"), site_status="undetermined", status_basis="declaration_not_read",
                   status_checked=list(V.STATUS_CHECKLIST), confidence="high"),        # 5 labeller basis
                v2(site(line=15, level="P3"), site_status="undetermined", status_basis="declaration_not_read"),
                v2(site(line=16, level="P1", required=vec(size="finite")), site_status="undetermined",
                   status_basis="declaration_not_read"),                                # 7 ok at P1
                v2(site(line=20), site_status="not_site"), v2(site(line=20), site_status="not_site"),   # 8, 9 ok
                v2(site(line=30)), v2(site(line=30), site_status="not_site")]          # 10 site, 11 shares anchor
        recs[6]["resolution"] = {k: v for k, v in recs[6]["resolution"].items() if k not in ("structure", "provided")}
        recs[6]["resolution"].update(structure="P1", provided="P1")
        rep = self.validate(recs)
        st = sorted(x["line"] for x in rep["findings"] if x["code"] == "STATUS")
        self.assertEqual(st, [2, 3, 4, 5, 6, 11])
        self.assertNotIn("ANCHOR-DUP", codes(rep))               # two not_site at line 20 are exempt
        # records 3 and 10 are sites (3 has no site_status); 1, 2, 4-7 undetermined; 8, 9, 11 not_site
        self.assertEqual(rep["by_site_status"], {"undetermined": 6, "site": 2, "not_site": 3})

    def test_retraversal_checks(self):
        recs = [label(10, group="g1", with_=[A(20)]),                          # 1 a
                label(20, group="g1", with_=[A(10)], fam="library"),           # 2 b
                label(30, fn="h"),                                             # 3 c: no retraversal_with
                label(40, fn="k", group="g2", with_=[]),                       # 4 d: lone group member
                label(50, fn="k2", group="g3", with_=[A(999)]),                # 5 lone but names an outside anchor
                label(60, fn="m", expr="w", with_=[]),                         # 6 e
                label(70, fn="m", expr=" w ", with_=[]),                       # 7 f: shares w with e -> missed
                label(80, fn="n", expr="u", with_=[]),                         # 8
                label(90, fn="n", expr="u", with_=[], continues=A(80)),        # 9 continues 8: not missed
                label(100, group="g1", with_=[A(10)], passes="single"),        # 10 grouped, passes single
                label(110, fn="p", with_=[A(10)])]                              # 11 names a, not in g1
        p = os.path.join(self.d, "l.jsonl")
        write_jsonl(p, recs)
        rep = V.validate_file(p, profile="compact")
        f = {}
        for x in rep["findings"]:
            if x["code"].startswith("RETRAV"):
                f.setdefault(x["code"], []).append(x["line"])
        self.assertEqual(f["RETRAV-TRACE"], [3])
        self.assertEqual(f["RETRAV-SINGLE"], [4])
        self.assertEqual(f["RETRAV-MISSED"], [7])
        self.assertEqual(f["RETRAV-PASSES"], [10])
        # symmetry: 11 names line 10 (not in its group); 10 names 10's partner a which is in g1: no finding
        self.assertEqual(f["RETRAV-SYMMETRY"], [11])
        self.assertEqual(rep["errors"], 3)                       # TRACE, SINGLE, PASSES
        # full profile: no RETRAV checks
        self.assertFalse([x for x in V.validate_file(p)["findings"] if x["code"].startswith("RETRAV")])

    def test_compact_v2_fields_low_conf_confidence(self):
        r = label(10, with_=[])
        r2 = copy.deepcopy(r)
        del r2["function"]
        del r2["sources"][0]["expr"]
        r2["anchor"]["line"] = 11
        r3 = label(12, with_=[], low_confidence_fields=["sources.structure.class", "required.order", "early_exit",
                                                        "bogus.field"])
        r4 = label(13, with_=[])
        del r4["confidence"]
        r5 = label(14, with_=[], notes="conf=low; low=early_exit; x")    # header disagrees, low= not migrated
        v1lab = site(line=15, level="L", name="lab")                       # v1: no V-9
        del v1lab["resolution"]
        p = os.path.join(self.d, "c.jsonl")
        write_jsonl(p, [r, r2, r3, r4, r5, v1lab])
        rep = V.validate_file(p, profile="compact")
        self.assertEqual(sorted(x["line"] for x in rep["findings"] if x["code"] == "COMPACT-V2-FIELD"), [2, 2])
        self.assertEqual([x["message"] for x in rep["findings"] if x["code"] == "LOW-CONF-FIELDS"],
                         ["low_confidence_fields entry 'bogus.field' names no field of the record"])
        conf = sorted((x["line"], x["message"][:20]) for x in rep["findings"] if x["code"] == "CONFIDENCE")
        self.assertEqual([c[0] for c in conf], [4, 5, 5])        # missing field; header mismatch; low= not migrated

    def test_v1_records_still_valid(self):
        rep = self.validate([site(), site(line=11, schema_version="1", confidence="high")])
        self.assertEqual(rep["errors"], 0, rep["findings"])


class TestConformanceV2(TmpMixin, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = C.expected_rows()

    def test_v2_fields_perturbed(self):
        for lang in ("cpp", "julia"):
            with self.subTest(lang=lang):
                base = C.synth_expected(self.rows, lang)
                acc = next(i for i, r in enumerate(base) if r.get("access_class") == "computed_index"
                           and r["stages"][0].get("args", {}).get("k") == "variable")
                und = next(i for i, r in enumerate(base) if r.get("site_status") == "undetermined")
                plain = next(i for i, r in enumerate(base) if r["record_type"] == "site" and "access_class" not in r
                             and "site_status" not in r)
                recs = copy.deepcopy(base)
                recs[acc]["stages"][0]["args"]["k"] = "literal"       # index kind only (class left as is)
                recs[und]["site_status"] = "site"
                recs[plain]["site_status"] = "undetermined"
                res = C.conformance(recs, self.rows, lang)
                self.assertEqual(res["fields"]["stages.args.k"]["disagree"], 1)
                self.assertEqual(res["fields"]["site_status"]["disagree"], 2)
                self.assertEqual(res["idioms_total"] - res["idioms_passed"], 3)
                recs = copy.deepcopy(base)
                recs[acc]["access_class"] = "const_index"
                res = C.conformance(recs, self.rows, lang)
                self.assertEqual(res["fields"]["access_class"]["disagree"], 1)
                self.assertEqual(res["idioms_total"] - res["idioms_passed"], 1)

    def test_not_site_and_helper_instantiation(self):
        lang = "cpp"
        base = C.synth_expected(self.rows, lang)
        site_m, helper, nosite, _ = C.scan_markers(os.path.join(C.CONF_DIR, lang), lang)
        np, nl = sorted(nosite)[0]
        ns = copy.deepcopy(next(r for r in base if r["record_type"] == "site"))
        ns["anchor"] = {"path": np, "line": nl, "col": 1, "token": "x", "ordinal": 0}
        ns["site_status"] = "not_site"
        hp, hl = sorted(helper)[0]
        inst = {"schema_version": "2", "record_type": "instantiation", "site_anchor": {"path": hp, "line": hl, "col": 1},
                "instantiated_at": {"path": hp, "line": hl + 1000, "col": 1}, "repo": "r", "commit": "0" * 40,
                "language": lang, "analyzer": {"name": "x", "version": "0", "level": "F"}, "type_args": ["int"],
                "sources": [], "resolution": {}}
        res = C.conformance(base + [ns, inst], self.rows, lang)
        self.assertEqual(res["counts"]["nosite_violations"], 0)          # not_site is not a record
        self.assertEqual(res["counts"]["helper_ignored"], 1)             # K-2
        self.assertEqual(res["counts"]["unmarked"], 0)
        self.assertEqual(res["idioms_passed"], res["idioms_total"])
        ns["site_status"] = "site"
        res = C.conformance(base + [ns], self.rows, lang)
        self.assertEqual(res["counts"]["nosite_violations"], 1)

    def test_corpus_scan_uses_r_lang(self):
        site_m, helper, nosite, _ = C.scan_markers(os.path.join(C.CONF_DIR, "cpp"), "cpp")
        files = {p for p, _ in list(site_m) + list(helper) + list(nosite)}
        self.assertFalse(any(p.endswith(".c") for p in files))
        # csrc/util.h: R-LANG-2 decides; it must not be scanned as C++ unless it holds a C++ token
        with open(os.path.join(C.CONF_DIR, "cpp", "csrc", "util.h")) as fh:
            text = fh.read()
        has_c = True
        self.assertEqual(any(p == "csrc/util.h" for p in files), V.header_is_cpp(text, has_c))


def pr(line, col=5, status="site", fam="library", path="src/a.cpp", repo="r", ac=None, level="L", **kw):
    if fam == "access":
        r = access(ac=ac or "computed_index", line=line, col=col, path=path, repo=repo, level=level)
    else:
        r = v2(site(line=line, col=col, path=path, repo=repo, level=level))
    r["site_status"] = status
    if status == "undetermined":
        r["status_basis"] = "external_type"
    r.update(kw)
    return r


class TestPairwiseV2(unittest.TestCase):
    def test_status_views_and_table(self):
        R = [pr(1), pr(2), pr(3, status="undetermined"), pr(4), pr(5, status="not_site")]
        T = [pr(1, level="P1"), pr(2, status="undetermined", level="P1"), pr(3, level="P1"),
             pr(6, level="P1"), pr(5, level="P1")]
        res = C.pairwise(R, T)
        a = res["scopes"]["all"]["pooled"]
        # site only: R {1,2,4} (3 undetermined, 5 not_site dropped); T {1,3,6,5}; exact {1} -> 1/4, 1/3
        self.assertEqual((a["exact"], a["test"], a["ref"]), (1, 4, 3))
        b = res["scopes_undetermined_as_site"]["all"]["pooled"]
        # undetermined as site: R {1,2,3,4}; T {1,2,3,6,5}; exact {1,2,3} -> 3/5, 3/4
        self.assertEqual((b["exact"], b["test"], b["ref"]), (3, 5, 4))
        t = res["status_table"]
        # anchors 1..6: 1 site/site; 2 site/und; 3 und/site; 4 site/absent; 5 absent(not_site)/site; 6 absent/site
        self.assertEqual(t["site"], {"site": 1, "undetermined": 1, "absent": 1})
        self.assertEqual(t["undetermined"], {"site": 1, "undetermined": 0, "absent": 0})
        self.assertEqual(t["absent"], {"site": 2, "undetermined": 0, "absent": 0})
        self.assertEqual(res["exact_matches_for_fields"], 1)       # site/site pairs: anchor 1
        self.assertEqual(res["exact_matches_undetermined"], 2)     # anchors 2 and 3

    def test_coverage_misses_apart(self):
        R = [pr(1), pr(2, path="src/b.cpp"), pr(3, path="src/b.cpp"), pr(4, path="src/c.cpp"),
             pr(5, path="src/d.cpp")]                  # d.cpp: no file record at all -> counts as analysed
        filerec = lambda p, a: {"schema_version": "2", "record_type": "file", "repo": "r", "commit": "a" * 40,
                                "analyzer": {"name": "f", "version": "1", "level": "F"}, "path": p, "language": "cpp",
                                "analysed": a, **({} if a else {"reason": "not_in_build"})}
        T = [pr(1, level="F"), filerec("src/a.cpp", True), filerec("src/b.cpp", False), filerec("src/c.cpp", True)]
        res = C.pairwise(R, T)
        a = res["scopes"]["all"]["pooled"]
        # b.cpp not analysed: 2 reference sites outside reach; recall over a.cpp, c.cpp, d.cpp = 1/3
        self.assertEqual((a["outside_reach"], a["ref"], a["exact"]), (2, 3, 1))
        self.assertAlmostEqual(a["recall"], 1 / 3)
        self.assertEqual(res["coverage_mechanism"], {"file_records": 1})
        self.assertEqual(res["scopes"]["all"]["outside_reach_by_family"], {"library": 2})
        # the same through `analysed` (compile database), without file records
        res = C.pairwise(R, [pr(1, level="F")], analysed={"r": {"src/a.cpp"}})
        a = res["scopes"]["all"]["pooled"]
        self.assertEqual((a["outside_reach"], a["ref"]), (4, 1))   # b.cpp x2, c.cpp and d.cpp outside
        self.assertAlmostEqual(a["recall"], 1.0)
        self.assertEqual(res["coverage_mechanism"], {"analysed_files": 1})

    def test_instantiations_read_for_generic_sites(self):
        lab = pr(1)
        lab["context"]["generic"] = {"in_generic_definition": True}
        f = pr(1, level="F")
        f["context"]["generic"] = {"in_generic_definition": True}
        f["sources"][0]["structure"] = {"class": "unknown"}
        f["sources"][0]["provided"] = {ax: (["unknown"] if ax == "mutation" else "unknown") for ax in V.AXES}

        def inst(cls, args):
            return {"schema_version": "2", "record_type": "instantiation", "site_anchor": dict(f["anchor"]),
                    "repo": "r", "commit": "a" * 40, "language": "cpp", "type_args": args,
                    "analyzer": {"name": "f", "version": "1", "level": "F"}, "resolution": {},
                    "sources": [{"id": "s0", "structure": {"class": cls}, "provided": copy.deepcopy(VEC_STD_VECTOR)}]}
        res = C.pairwise([lab], [f, inst("contiguous_growable", ["std::vector<int>"])])
        fc = res["fields"]["sources.structure.class"]["confusion"]
        self.assertEqual(fc, {"contiguous_growable": {"contiguous_growable": 1}})      # filled from the instantiation
        self.assertEqual(res["fields"]["sources.structure.class.site_record"]["confusion"],
                         {"contiguous_growable": {"unknown": 1}})
        self.assertEqual(res["fields"]["sources.provided.access"]["confusion"], {"contiguous": {"contiguous": 1}})
        self.assertEqual(res["generic_sites"], {"generic_pairs": 1, "generic_pairs_with_instantiations": 1,
                                                "class_filled_from_instantiations": 1})
        # polymorphic: two classes; the label's is among them -> agree; a string label -> (polymorphic)
        two = [f, inst("contiguous_growable", ["std::vector<int>"]), inst("hash_set", ["std::unordered_set<int>"])]
        res = C.pairwise([lab], two)
        self.assertEqual(res["fields"]["sources.structure.class"]["confusion"], {"contiguous_growable": {"contiguous_growable": 1}})
        self.assertEqual(res["generic_sites"]["polymorphic_sources"], 1)
        lab2 = copy.deepcopy(lab)
        lab2["sources"][0]["structure"] = {"class": "string", "element_unit": "byte"}
        res = C.pairwise([lab2], two)
        self.assertEqual(res["fields"]["sources.structure.class"]["confusion"], {"string": {C.POLY: 1}})
        # not generic: instantiations are not read
        f3 = copy.deepcopy(f)
        f3["context"]["generic"] = {"in_generic_definition": False}
        lab3 = copy.deepcopy(lab)
        lab3["context"]["generic"] = {"in_generic_definition": False}
        res = C.pairwise([lab3], [f3, inst("contiguous_growable", ["T"])])
        self.assertEqual(res["fields"]["sources.structure.class"]["confusion"], {"contiguous_growable": {"unknown": 1}})

    def test_populations_and_access_classes(self):
        R = [pr(1), pr(2, fam="access", ac="const_index"), pr(3, fam="access", ac="computed_index"),
             pr(4, fam="access", ac="const_index")]
        T = [pr(1, level="P1"), pr(2, fam="access", ac="const_index", level="P1"),
             pr(3, fam="access", ac="const_index", level="P1"), pr(9, level="P1")]
        res = C.pairwise(R, T)
        sc = res["scopes"]["all"]
        # traversal: R {1}, T {1, 9}, exact 1 -> precision 1/2, recall 1/1
        self.assertAlmostEqual(sc["per_population"]["traversal"]["precision"], 0.5)
        self.assertAlmostEqual(sc["per_population"]["traversal"]["recall"], 1.0)
        # access: R {2,3,4}, T {2,3}; exact {2,3} -> precision 2/2, recall 2/3
        self.assertAlmostEqual(sc["per_population"]["access"]["recall"], 2 / 3)
        # const_index: test side {2,3} both matched -> precision 2/2; reference {2,4}: matched 2 -> recall 1/2
        self.assertAlmostEqual(sc["per_access_class"]["const_index"]["precision"], 1.0)
        self.assertAlmostEqual(sc["per_access_class"]["const_index"]["recall"], 0.5)
        self.assertEqual(res["fields"]["access_class"]["confusion"],
                         {"-": {"-": 1}, "const_index": {"const_index": 1}, "computed_index": {"const_index": 1}})

    def test_by_reference_confidence(self):
        R = [pr(1, confidence="high"), pr(2, confidence="high"), pr(3, notes="conf=low; x")]
        T = [pr(1, level="P1"), pr(3, level="P1")]
        T[1]["sources"][0]["required"] = vec(access="random")
        res = C.pairwise(R, T)
        self.assertEqual(res["by_ref_confidence"]["high"]["recall"], 0.5)          # 1 of 2
        self.assertEqual(res["by_ref_confidence"]["low"]["needed_class_raw"], 0.0)   # single vs random


class TestConvertV1(unittest.TestCase):
    def lab(self, **kw):
        r = site(level="L", name="L1", schema_version="1")
        del r["resolution"]
        r.update(kw)
        return r

    def test_mechanical_rules(self):
        line = {10: "  x = v[0] + 1;", 11: "  if (v.size() == 0) {"}
        lt = lambda r: line.get(r["anchor"]["line"])
        acc = self.lab(kind="access", kind_family="access", early_exit="data",
                       stages=[{"op": "index_read", "form": "terminal"}], anchor={"path": "src/a.cpp", "line": 10,
                                                                                 "col": 8, "ordinal": 0},
                       notes="conf=medium; low=required.order,early_exit; x")
        c, ap, fl = C.convert_v1(acc, lt)
        self.assertEqual(c["schema_version"], "2")
        self.assertEqual(c["site_status"], "site")
        self.assertEqual(c["low_confidence_fields"], ["required.order", "early_exit"])     # M2
        self.assertEqual(c["stages"][0]["args"], {"k": "literal"})                          # M6 (`[0]` at col 8)
        self.assertEqual((c["access_class"], c["early_exit"]), ("const_index", "none"))     # M5
        self.assertEqual(sorted(ap), ["M1", "M2", "M5", "M5-early-exit", "M6"])
        self.assertEqual(fl, [])
        size = self.lab(kind="access", kind_family="access", stages=[{"op": "size", "form": "terminal"}],
                        anchor={"path": "src/a.cpp", "line": 11, "col": 9, "ordinal": 0})
        c, ap, _ = C.convert_v1(size, lt)
        self.assertEqual((c["stages"][0]["op"], c["access_class"]), ("is_empty", "size_query"))   # M13
        self.assertEqual(c["sources"][0]["required"], C.DELTA_EMPTY)
        raw = self.lab(stages=[{"op": "raw_view", "form": "terminal"}], consumption={"mode": "scalar", "into": None})
        self.assertEqual(C.convert_v1(raw)[0]["consumption"]["mode"], "position")              # M3
        pop = self.lab(stages=[{"op": "erase", "form": "in_place"}])
        pop["sources"][0]["required"] = vec(direction="reverse_only")
        pop["sources"][0]["required_min"] = vec(direction="reverse_only")
        c, ap, _ = C.convert_v1(pop)
        self.assertEqual((c["sources"][0]["required"]["size"], c["sources"][0]["required_min"]["size"]),
                         ("finite", "finite"))                                                   # M7
        pipe = self.lab(kind="pipeline", stages=[{"op": "split", "form": "lazy"}, {"op": "back", "form": "terminal"}])
        self.assertEqual(C.convert_v1(pipe)[0]["sources"][0]["required"]["order"], "sequenced")  # M9
        join = self.lab(stages=[{"op": "fold", "form": "terminal", "native": "join"}])
        c = C.convert_v1(join)[0]
        self.assertEqual((c["stages"][0]["op"], c["stages"][0]["form"], c["consumption"]),
                         ("flatten", "eager", {"mode": "materialize", "into": "string"}))       # M10
        self.assertEqual(c["sources"][0]["inner_required"], dict(C.DELTA_EMPTY, size="finite", order="sequenced"))
        ex = self.lab(anchor={"path": "Examples/App/main.cpp", "line": 3, "col": 1, "ordinal": 0})
        self.assertEqual(C.convert_v1(ex)[0]["context"]["code_role"], "example")                # M11
        vend = self.lab(anchor={"path": "3rdparty/lib/x.cpp", "line": 3, "col": 1, "ordinal": 0})
        self.assertTrue(C.convert_v1(vend)[0]["context"]["vendored"])                            # M12
        gen = C.convert_v1(self.lab(), file_head=lambda r: "// Generated by Cython 0.29.13\n")[0]
        self.assertTrue(gen["context"]["generated"])                                             # M12 content
        s = self.lab(stages=[{"op": "split", "form": "eager"}])
        s["sources"][0]["structure"] = {"class": "string", "element_unit": "byte"}
        self.assertTrue(C.convert_v1(s)[0]["context"]["text_op"])                                # M14
        # flags: index kind undecidable without the line; loop with count; fallback
        c, ap, fl = C.convert_v1(self.lab(kind="access", kind_family="access",
                                          stages=[{"op": "index_write", "form": "in_place"}]))
        self.assertEqual(fl, ["F2 index kind (args.k) not recorded"])
        loop = self.lab(kind="index_loop", kind_family="loop", stages=[{"op": "for_each", "form": "terminal"}],
                        early_exit="count", consumption={"mode": "loop", "into": None}, rules=["R-FALLBACK"])
        self.assertEqual(C.convert_v1(loop)[2], ["F4 loop with early_exit count (R-LOOP-4.2 creation length)",
                                                 "F16 R-FALLBACK, gap or unknown op"])
        v2rec = v2(site())
        self.assertIs(C.convert_v1(v2rec)[0], v2rec)

    def test_retraversal_with_from_groups(self):
        a = self.lab(function="f", retraversal_group="g", anchor={"path": "p.cpp", "line": 1, "col": 3, "ordinal": 0})
        b = self.lab(function="f", retraversal_group="g", anchor={"path": "p.cpp", "line": 5, "col": 7, "ordinal": 0})
        c = self.lab(function="f", retraversal_group="h", anchor={"path": "p.cpp", "line": 9, "col": 1, "ordinal": 0})
        d = self.lab(function="f", anchor={"path": "p.cpp", "line": 12, "col": 1, "ordinal": 0})
        out, cnt, flags = C.convert_v1_file([a, b, c, d])
        self.assertEqual(out[0]["retraversal_with"], [{"path": "p.cpp", "line": 5, "col": 7}])
        self.assertEqual(out[3]["retraversal_with"], [])
        self.assertEqual(cnt["M8"], 4)
        self.assertEqual(list(flags.values()), [["F6 group member outside the file (add its anchor)"]])   # c

    def test_load_any_convert(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "l.jsonl")
            write_jsonl(p, [self.lab(kind="access", kind_family="access",
                                     stages=[{"op": "index_read", "form": "terminal"}])])
            recs = C.load_any(p, convert=True)
            self.assertEqual(recs[0]["schema_version"], "2")
            self.assertEqual(recs[0]["_relabel"], ["F2 index kind (args.k) not recorded"])


if __name__ == "__main__":
    unittest.main()
