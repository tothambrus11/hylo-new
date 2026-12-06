"""Unit tests for the C++ front ends' own logic.

Run:  <venv>/bin/python -I -m unittest discover -s analyzers/cpp/tests -v
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
CPP = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(CPP, "..", ".."))
sys.path.insert(0, CPP)

from cppfe import typespell as T  # noqa: E402
from cppfe.syntax import Extractor  # noqa: E402
from cppfe.repo import include_graph, list_files  # noqa: E402
from cppfe.run import git_head  # noqa: E402


def facts(src, level="P2", path="t.cpp", sem=None):
    ex = Extractor(path, src.encode(), level, sem)
    out = ex.run()
    assert not ex.errors, ex.errors
    return out


def one(fs, construct):
    xs = [f for f in fs if f["construct"] == construct]
    assert len(xs) == 1, [f["anchor"] for f in xs]
    return xs[0]


def vexpr(fact, vid):
    return next(v["expr"] for v in fact["values"] if v["vid"] == vid)


class TypeSpelling(unittest.TestCase):
    def test_strip_and_element(self):
        self.assertEqual(T.strip_cv_ref("const std::vector<int> &"), "std::vector<int>")
        self.assertEqual(T.element_of("std::vector<int>"), "int")
        self.assertEqual(T.element_of("int[10]"), "int")
        self.assertEqual(T.element_of("std::map<int, double>"), "std::pair<const int, double>")
        self.assertEqual(T.element_of("std::string"), "char")

    def test_compiler_spelling(self):
        self.assertEqual(T.clean_compiler_spelling("const std::__cxx11::basic_string<char> &"), "std::string")
        self.assertEqual(T.clean_compiler_spelling("std::vector<int, std::allocator<int>>"), "std::vector<int>")
        self.assertEqual(T.clean_compiler_spelling("std::span<const int, 18446744073709551615UL>"), "std::span<const int>")


class Loops(unittest.TestCase):
    def test_index_loop_forward(self):
        fs = facts("int f(const std::vector<int>& a){int s=0; for (std::size_t i = 0; i < a.size(); ++i) s += a[i]; return s;}")
        lp = one(fs, "loop")["loop"]
        iv = lp["induction"][0]
        self.assertEqual(iv["kind"], "integer")
        self.assertEqual(iv["init"]["kind"], "start")
        self.assertEqual(iv["bound"], {"kind": "end", "of": iv["init"]["of"], "offset": 0, "tokens": "a.size()"})
        self.assertEqual(iv["updates"], [{"delta": 1}])
        self.assertEqual(lp["accesses"][0]["index"], {"terms": [{"ivar": "i", "coef": 1}], "const": 0})
        self.assertEqual(lp["effects"][0]["kind"], "update")
        self.assertEqual(lp["effects"][0]["rhs"], "element")
        self.assertEqual(lp["effects"][0]["var_type"], "int")
        # the size query in the header is its own candidate whose result is the loop bound
        size = one(fs, "chain")
        self.assertEqual(size["result"]["use"], "loop_bound")

    def test_level_gating(self):
        src = "int f(const std::vector<int>& a){int s=0; for (int x : a) s += x; return s;}"
        p1 = json.dumps(facts(src, "P1"))
        p2 = json.dumps(facts(src, "P2"))
        self.assertNotIn('"lvl": "P2"', p1)
        self.assertNotIn("var_type", p1)
        self.assertIn('"canonical": "std::vector<int>"', p2)

    def test_converging_pair(self):
        fs = facts("bool p(const std::vector<int>& a){ for (std::size_t i = 0, j = a.size(); i + 1 < j; ++i, --j)"
                   " if (a[i] != a[j - 1]) return false; return true; }")
        lp = one(fs, "loop")["loop"]
        i, j = lp["induction"]
        self.assertEqual(i["bound"], {"kind": "ivar", "ivar": "j", "offset": -1})
        self.assertEqual(j["bound"], {"kind": "none"})
        self.assertEqual(j["updates"], [{"delta": -1}])
        self.assertEqual(lp["exits"][0]["kind"], "return")
        self.assertEqual(lp["exits"][0]["depends"], ["element"])
        self.assertEqual(lp["exits"][0]["returns"], "const")

    def test_post_decrement_condition(self):
        fs = facts("void f(const std::vector<int>& a, std::vector<int>& out){ for (std::size_t i = a.size(); i-- > 0;)"
                   " out.push_back(a[i]); }")
        lp = one(fs, "loop")["loop"]
        iv = lp["induction"][0]
        self.assertEqual(iv["init"]["kind"], "end")
        self.assertEqual(iv["bound"]["kind"], "start")
        self.assertEqual(iv["bound"]["offset"], 0)
        self.assertTrue(iv["bound"]["inclusive"])
        self.assertEqual(lp["calls"][0]["name"], "push_back")
        self.assertTrue(lp["calls"][0]["args_from_elements"])

    def test_erase_while_iterating(self):
        fs = facts("void f(std::vector<int>& v){ for (auto it = v.begin(); it != v.end();) { if (*it < 0) it = v.erase(it);"
                   " else ++it; } }")
        lp = one(fs, "loop")["loop"]
        iv = lp["induction"][0]
        self.assertEqual(iv["kind"], "iterator")
        self.assertEqual(iv["updates"][0], {"delta": "call", "from_call": 0, "conditional": True})
        self.assertEqual(lp["calls"][0]["result_to_ivar"], "it")
        self.assertEqual(lp["calls"][0]["position"], {"terms": [{"ivar": "it", "coef": 1}], "const": 0})
        self.assertEqual(lp["accesses"][0]["syntax"], "deref")

    def test_binary_search_midpoint(self):
        fs = facts("bool f(const std::vector<int>& a, int x){ std::size_t lo = 0, hi = a.size(); while (lo < hi) {"
                   " std::size_t mid = lo + (hi - lo) / 2; if (a[mid] < x) lo = mid + 1; else hi = mid; } return false; }")
        lp = one(fs, "loop")["loop"]
        names = [i["name"] for i in lp["induction"]]
        self.assertEqual(names, ["lo", "hi", "mid"])
        self.assertEqual(lp["induction"][2]["derived"], {"kind": "midpoint", "of": ["lo", "hi"]})
        self.assertEqual(lp["accesses"][0]["index"], {"midpoint": ["lo", "hi"]})
        self.assertEqual(lp["induction"][0]["updates"][0]["delta"], "midpoint")
        size = one(fs, "chain")
        self.assertEqual(size["result"]["use"], "ivar_init")

    def test_nested_rows(self):
        fs = facts("int f(const std::vector<std::vector<int>>& m){int s=0; for (std::size_t i = 0; i < m.size(); ++i)"
                   " for (std::size_t j = 0; j < m[i].size(); ++j) s += m[i][j]; return s;}")
        lp = [f for f in fs if f["construct"] == "loop"][0]
        outer = lp["loop"]
        self.assertEqual([i["name"] for i in outer["induction"]], ["i"])
        self.assertEqual(vexpr(lp, outer["accesses"][0]["value"]), "m")
        inner = outer["loops"][0]
        self.assertEqual(vexpr(lp, inner["accesses"][0]["value"]), "m[i]")


class Chains(unittest.TestCase):
    def test_pipeline_order_and_receivers(self):
        fs = facts("std::vector<int> f(const std::vector<int>& v){ auto r = v | std::views::filter([](int x){ return x % 2 == 0; })"
                   " | std::views::transform([](int x){ return x * x; }); return std::vector<int>(r.begin(), r.end()); }")
        chains = [f for f in fs if f["construct"] == "chain"]
        bind = chains[0]
        names = [s["name"] for s in bind["chain"]["stages"]]
        self.assertEqual(names, ["filter", "transform"])
        self.assertEqual(bind["chain"]["stages"][1]["receiver"], "stage:0")
        self.assertEqual(bind["chain"]["stages"][0]["args"][0]["closure"]["shape"], {"kind": "predicate"})
        uses = bind["result"]["binding"]["uses"]
        self.assertEqual(len(uses), 1)    # r.begin() and r.end() are one use
        ctor = chains[1]
        self.assertEqual(ctor["chain"]["stages"][0]["syntax"], "constructor")
        self.assertEqual(ctor["result"]["into"]["canonical"], "std::vector<int>")

    def test_find_then_erase_position(self):
        fs = facts("void f(std::vector<int>& v, int x){ auto it = std::ranges::find(v, x); if (it != v.end()) v.erase(it); }")
        find, erase = [f for f in fs if f["construct"] == "chain"]
        kinds = [u["kind"] for u in find["result"]["binding"]["uses"]]
        self.assertEqual(kinds, ["absence_test", "position_arg"])
        self.assertEqual(erase["chain"]["stages"][0]["args"][0]["kind"], "position")

    def test_subscript_write_and_swap(self):
        fs = facts("void f(std::vector<int>& v, std::size_t k, int x){ v[k] = x; std::swap(v[k], v[0]); }")
        sub, swap = [f for f in fs if f["construct"] == "chain"]
        self.assertEqual(sub["result"]["use"], "assignment_target")
        self.assertEqual(sub["chain"]["stages"][0]["args"][0]["index"], {"var": True, "k": "variable"})
        args = swap["chain"]["stages"][0]["args"]
        self.assertEqual([a["kind"] for a in args], ["index", "index"])
        self.assertEqual(args[1]["index"], {"terms": [], "const": 0, "k": "literal"})

    def test_erase_remove_nested_stage(self):
        fs = facts("void f(std::vector<int>& v){ v.erase(std::unique(v.begin(), v.end()), v.end()); }")
        ch = one(fs, "chain")["chain"]["stages"]
        self.assertEqual([s["name"] for s in ch], ["unique", "erase"])
        self.assertEqual(ch[1]["args"][0], {"kind": "stage", "stage": "stage:0", "lvl": "P1"})

    def test_using_namespace_std_qualification_is_p2(self):
        src = "using namespace std; void f(vector<int>& v){ sort(v.begin(), v.end()); }"
        p1 = one(facts(src, "P1"), "chain")["chain"]["stages"][0]
        p2 = one(facts(src, "P2"), "chain")["chain"]["stages"][0]
        self.assertNotIn("decl", p1)
        self.assertEqual(p2["decl"], {"qualified": "std::sort", "origin": "std", "lvl": "P2"})
        v = one(facts(src, "P2"), "chain")["values"][0]
        self.assertEqual(v["types"][0]["canonical"], "std::vector<int>")


class Context(unittest.TestCase):
    def test_macro_body_once(self):
        src = "#define SUM(v, acc) for (auto x_ : (v)) (acc) += x_;\nint f(const std::vector<int>& a){int s=0; SUM(a, s) SUM(a, s) return s;}\n"
        fs = facts(src)
        loops = [f for f in fs if f["construct"] == "loop"]
        self.assertEqual(len(loops), 1)
        self.assertEqual(loops[0]["context"]["macro"]["role"], "body")
        self.assertEqual(loops[0]["anchor"]["line"], 1)

    def test_assert_argument(self):
        fs = facts("#include <cassert>\nvoid f(const std::vector<int>& v){ assert(std::ranges::all_of(v, [](int x){return x > 0;})); }")
        ch = one(fs, "chain")
        self.assertEqual(ch["context"]["macro"]["role"], "argument")
        self.assertEqual(ch["result"]["use"], "condition")

    def test_recursion(self):
        fs = facts("int s(std::span<const int> x){ return x.empty() ? 0 : x.front() + s(x.subspan(1)); }")
        r = one(fs, "recursion")["recursion"]
        self.assertEqual(r["calls"][0]["derivation"], {"kind": "drop_front", "k": 1})
        self.assertEqual(r["base_case"], "empty")
        self.assertEqual(r["combine"]["shape"], {"kind": "binop", "op": "+"})

    def test_generic_params(self):
        fs = facts("template <std::ranges::random_access_range R> int g(R&& r){int s=0; for (int x : r) s += x; return s;}")
        lp = one(fs, "loop")
        self.assertEqual(lp["function"]["generic_params"][0]["constraint"], "std::ranges::random_access_range")
        self.assertEqual(lp["values"][0]["types"][0]["generic_param"], "R")


class Repo(unittest.TestCase):
    def test_include_graph_and_head(self):
        d = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(d, "inc"))
            open(os.path.join(d, "inc", "a.h"), "w").write("#pragma once\n")
            open(os.path.join(d, "x.cpp"), "w").write('#include "inc/a.h"\n')
            open(os.path.join(d, "notes.txt"), "w").write("x")
            files = list_files(d)
            self.assertEqual(files, ["inc/a.h", "x.cpp"])
            inc_by, _ = include_graph(d, files, lambda r: open(os.path.join(d, r), "rb").read())
            self.assertEqual(inc_by["inc/a.h"], {"x.cpp"})
            os.makedirs(os.path.join(d, ".git", "refs", "heads"))
            open(os.path.join(d, ".git", "HEAD"), "w").write("ref: refs/heads/main\n")
            open(os.path.join(d, ".git", "refs", "heads", "main"), "w").write("a" * 40 + "\n")
            self.assertEqual(git_head(d), "a" * 40)
        finally:
            shutil.rmtree(d)


class SchemaValidity(unittest.TestCase):
    def test_corpus_facts_valid(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema not installed")
        from cppfe.facts import extract
        schema = json.load(open(os.path.join(ROOT, "analyzers", "common", "ir.schema.json")))
        v = jsonschema.Draft202012Validator(schema)
        for level in ("P1", "P2"):
            fs, stats = extract(os.path.join(ROOT, "spec", "conformance", "cpp"), level)
            self.assertEqual(stats["files_failed"], 0)
            self.assertEqual(stats["site_errors"], 0)
            bad = [f.get("id") for f in fs if list(v.iter_errors(f))]
            self.assertEqual(bad, [], level)


class Semantic(unittest.TestCase):
    """libclang oracle (skipped when libclang is not available)."""

    @classmethod
    def setUpClass(cls):
        try:
            from cppfe.clangsem import Semantics, configure
            configure()
            import clang.cindex  # noqa: F401
        except Exception as e:
            raise unittest.SkipTest(f"libclang unavailable: {e}")

    def test_decls_types_macros_instantiations(self):
        from cppfe.clangsem import Semantics
        d = tempfile.mkdtemp()
        try:
            src = ("#include <vector>\n#include <algorithm>\n#include <cassert>\n"
                   "template <class R> int g(const R& r){int s=0; for (int x : r) s += x; return s;}\n"
                   "int f(std::vector<int>& v){ std::sort(v.begin(), v.end()); assert(!v.empty()); return g(v); }\n")
            p = os.path.join(d, "a.cpp")
            with open(p, "w") as fh:
                fh.write(src)
            sem = Semantics("F", [d], ["a.cpp"])
            st = sem.add_tu(p, ["-x", "c++", "-std=c++20"])
            self.assertEqual(st["errors"], 0)
            line5 = src.splitlines()[4]
            line4 = src.splitlines()[3]
            sort = sem.decl_at("a.cpp", 5, line5.index("sort") + 1)
            self.assertEqual(sort["qualified"], "std::sort")
            self.assertEqual(sort["origin"], "std")
            ty = sem.decl_type("a.cpp", 5, line5.index("& v") + 3)
            self.assertEqual(ty["canonical"], "std::vector<int>")
            self.assertEqual(ty["element"], "int")
            m = sem.macro_at("a.cpp", 5, line5.index("!v") + 1)
            self.assertEqual(m, {"name": "assert", "defined_in_repo": False})
            inst = sem.instantiations("a.cpp", 4, line4.index("g(") + 1)
            self.assertEqual(inst[0]["type_args"], ["std::vector<int>"])
            fs = facts(src, "F", "a.cpp", sem)
            lp = one(fs, "loop")
            self.assertEqual(lp["instantiations"][0]["values"][0]["types"][0]["canonical"], "std::vector<int>")
            sort_fact = [f for f in fs if f["construct"] == "chain" and f["chain"]["stages"][0]["name"] == "sort"][0]
            self.assertEqual(sort_fact["chain"]["stages"][0]["decl"]["lvl"], "F")
        finally:
            shutil.rmtree(d)


class SemanticLambdas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from cppfe.clangsem import configure
            configure()
        except Exception as e:
            raise unittest.SkipTest(f"libclang unavailable: {e}")

    def test_generic_lambda_param_and_transform_element(self):
        from cppfe.clangsem import Semantics
        d = tempfile.mkdtemp()
        try:
            src = ("#include <vector>\n#include <ranges>\n#include <numeric>\n"
                   "int f(const std::vector<int>& v){ auto r = v | std::views::transform([](int x){ return x * 2L; });\n"
                   " auto g = [](auto c){ return c + 1; }; int s = g(1); for (long y : r) s += y; return s; }\n")
            p = os.path.join(d, "a.cpp")
            with open(p, "w") as fh:
                fh.write(src)
            sem = Semantics("F", [d], ["a.cpp"])
            sem.add_tu(p, ["-x", "c++", "-std=c++20"])
            info = sem.lambda_info("a.cpp", "f")
            vals = list(info.values())
            self.assertIn(["long"], [e["returns"] for e in vals])
            self.assertIn({"c": ["int"]}, [e["params"] for e in vals])
            fs = facts(src, "F", "a.cpp", sem)
            bind = [x for x in fs if x["construct"] == "chain"][0]
            self.assertEqual(bind["chain"]["stages"][-1]["result_type"]["element"], "long")
        finally:
            shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
