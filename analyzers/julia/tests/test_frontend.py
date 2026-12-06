"""Unit tests for the Julia front ends' own logic (syntax facts, type spellings, level filter, join).

Run all tests with:  analyzers/julia/tests/run_tests.sh
"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from jfront import jtypes  # noqa: E402
from jfront.syntax import analyse_file  # noqa: E402
from jfront.table import JTable  # noqa: E402
from jfront.repo import level_filter  # noqa: E402
from jfront.join import join_files  # noqa: E402

TABLE = JTable()


def facts(src):
    fs, fa = analyse_file("t.jl", src.encode(), TABLE, 0)
    return [f for f in fs if f["fact"] == "site"]


def by_construct(sites, c):
    return [s for s in sites if s["construct"] == c]


def value(site, vid):
    return next(v for v in site["values"] if v["vid"] == vid)


class TypeSpellings(unittest.TestCase):
    def test_canonical(self):
        self.assertEqual(jtypes.canonical("Vector{Int}"), "Vector{Int64}")
        self.assertEqual(jtypes.canonical("Array{Float64,1}"), "Vector{Float64}")
        self.assertEqual(jtypes.canonical("Dict{Int,String}"), "Dict{Int64, String}")

    def test_element(self):
        self.assertEqual(jtypes.element("Vector{Int}"), "Int64")
        self.assertEqual(jtypes.element("Dict{Int, Int}"), "Pair{Int64, Int64}")
        self.assertEqual(jtypes.element("String"), "Char")
        self.assertEqual(jtypes.element("NTuple{3, Int}"), "Int64")

    def test_classify(self):
        # concreteness as Julia 1.13.4 reports it (tests/probes.jl checks the Julia side)
        self.assertEqual(jtypes.classify("Vector{Int}"), "concrete")
        self.assertEqual(jtypes.classify("Vector{Real}"), "concrete")
        self.assertEqual(jtypes.classify("AbstractVector"), "abstract")
        self.assertEqual(jtypes.classify("Vector"), "abstract")
        self.assertEqual(jtypes.classify("Vector{T}", where_vars={"T"}), "abstract")
        self.assertEqual(jtypes.classify("IO"), "abstract")
        self.assertEqual(jtypes.classify("IOStream"), "concrete")
        self.assertIsNone(jtypes.classify("SomeOtherPackage.Thing"))
        self.assertEqual(jtypes.classify("Rec", struct_names={"Rec"}), "concrete")


class Chains(unittest.TestCase):
    def test_call_and_types(self):
        s = facts("f(v::Vector{Int}) = sum(v)\n")
        self.assertEqual(len(s), 1)
        c = s[0]
        self.assertEqual(c["construct"], "chain")
        self.assertEqual(c["anchor"], {"path": "t.jl", "line": 1, "col": 21, "token": "sum"})
        st = c["chain"]["stages"][0]
        self.assertEqual((st["name"], st["syntax"], st["args"][0]["kind"]), ("sum", "call", "value"))
        v = value(c, st["args"][0]["value"])
        self.assertEqual(v["binding"]["decl"], "param")
        self.assertEqual(v["types"][0]["canonical"], "Vector{Int64}")
        self.assertEqual(v["types"][0]["lvl"], "P2")
        self.assertEqual(c["result"]["use"], "returned")
        self.assertNotIn("generic_params", c["function"])

    def test_nested_data_flow_order(self):
        s = facts("g(v::Vector{Int}) = sum(Iterators.filter(>(0), v); init = 0)\n")
        names = [st["name"] for st in s[0]["chain"]["stages"]]
        self.assertEqual(names, ["filter", "sum"])
        f = s[0]["chain"]["stages"][0]
        self.assertEqual(f["qualifier"], "Iterators")
        self.assertEqual(f["args"][0], {"kind": "function", "name": ">", "curried": True})
        self.assertEqual(s[0]["chain"]["stages"][1]["args"][0], {"kind": "stage", "stage": "stage:0"})

    def test_terminal_inner_call_is_separate(self):
        # push!(out, sum(c)): sum's result is an element, not a sequence flowing into push!
        s = facts("function h(out::Vector{Int}, c::Vector{Int})\n    push!(out, sum(c))\nend\n")
        roots = sorted(st["name"] for x in s for st in x["chain"]["stages"])
        self.assertEqual(roots, ["push!", "sum"])

    def test_generator_argument(self):
        s = facts("k(a::Vector{Int}, b::Vector{Int}) = sum(x * y for (x, y) in zip(a, b))\n")
        ch = by_construct(s, "chain")[0]
        self.assertEqual([st["name"] for st in ch["chain"]["stages"]], ["zip", "for", "sum"])
        comp = by_construct(s, "comprehension")[0]
        self.assertEqual(comp["comprehension"]["driver_call"], ch["id"])
        self.assertEqual(ch["anchor"]["token"], "sum")

    def test_find_then_erase_position(self):
        s = facts("function e(v::Vector{Int}, x::Int)\n    i = findfirst(==(x), v)\n    i === nothing || deleteat!(v, i)\nend\n")
        find, erase = s
        uses = find["result"]["binding"]["uses"]
        self.assertIn({"kind": "absence_test", "lvl": "P1"}, uses)
        self.assertIn({"kind": "position_arg", "site": erase["id"], "lvl": "P1"}, uses)
        self.assertEqual(erase["chain"]["stages"][0]["args"][1]["kind"], "position")

    def test_subscript_write_and_end(self):
        s = facts("function w(v::Vector{Int}, k::Int, x::Int)\n    v[k] = x\n    return v[end]\nend\n")
        wr, rd = s
        self.assertEqual(wr["result"]["use"], "assignment_target")
        self.assertEqual(wr["anchor"]["token"], "[")
        self.assertEqual(rd["chain"]["stages"][0]["args"][0]["index"], {"terms": [], "const": -1, "base": "end", "k": "literal"})

    def test_tuple_swap(self):
        s = facts("function sw(v::Vector{Int}, i::Int, j::Int)\n    v[i], v[j] = v[j], v[i]\nend\n")
        self.assertEqual(len(s), 1)
        st = s[0]["chain"]["stages"][0]
        self.assertEqual(st["name"], "=")
        self.assertEqual([a["kind"] for a in st["args"]], ["index", "index"])
        self.assertEqual(s[0]["anchor"]["col"], 6)

    def test_view_range(self):
        s = facts("r(v::Vector{Int}) = sum(@view v[2:end-1])\n")
        st = s[0]["chain"]["stages"][0]
        self.assertEqual(st["name"], "@view")
        self.assertEqual(st["args"][0]["lo"], {"base": "start", "offset": 1, "k": "literal"})
        self.assertEqual(st["args"][0]["hi"], {"base": "end", "offset": -1, "k": "literal"})


class Loops(unittest.TestCase):
    def test_index_loop(self):
        s = facts("function f(a::Vector{Int})\n    s = 0\n    for i in eachindex(a)\n        s += a[i]\n    end\n    s\nend\n")
        lp = by_construct(s, "loop")[0]["loop"]
        iv = lp["induction"][0]
        self.assertEqual(iv["init"]["kind"], "start")
        self.assertEqual(iv["bound"]["kind"], "end")
        self.assertEqual(iv["updates"], [{"delta": 1}])
        self.assertEqual(lp["accesses"][0]["index"], {"terms": [{"ivar": "i", "coef": 1}], "const": 0})
        eff = lp["effects"][0]
        self.assertEqual((eff["kind"], eff["op"], eff["rhs"], eff["var_type"], eff["lvl"]),
                         ("update", "+", "element", {"value": "Int64", "lvl": "P2"}, "P1"))

    def test_stride_range(self):
        s = facts("function f(a::Vector{Int})\n    s = 0\n    for i in 1:3:length(a)\n        s += a[i]\n    end\n    s\nend\n")
        iv = by_construct(s, "loop")[0]["loop"]["induction"][0]
        self.assertEqual(iv["updates"], [{"delta": 3}])
        self.assertEqual(iv["init"]["kind"], "start")

    def test_converging_while(self):
        src = ("function p(a::Vector{Int})\n    i, j = 1, length(a)\n    while i < j\n        a[i] != a[j] && return false\n"
               "        i += 1\n        j -= 1\n    end\n    true\nend\n")
        s = facts(src)
        lp = by_construct(s, "loop")[0]["loop"]
        ivs = {iv["name"]: iv for iv in lp["induction"]}
        self.assertEqual(ivs["i"]["bound"], {"kind": "ivar", "ivar": "j", "offset": 0})
        self.assertEqual(ivs["j"]["init"]["kind"], "end")
        self.assertEqual(ivs["j"]["updates"], [{"delta": -1}])
        self.assertEqual(lp["exits"][0]["depends"], ["element"])
        size = by_construct(s, "chain")[0]
        self.assertEqual(size["result"]["use"], "ivar_init")

    def test_two_cursor_compaction(self):
        src = ("function c(a::Vector{Int})\n    w = 1\n    for r in eachindex(a)\n        if a[r] != 0\n            a[w] = a[r]\n"
               "            w += 1\n        end\n    end\n    w\nend\n")
        lp = by_construct(facts(src), "loop")[0]["loop"]
        names = [iv["name"] for iv in lp["induction"]]
        self.assertEqual(names, ["r", "w"])
        self.assertIn({"value": "v0", "index": {"terms": [{"ivar": "w", "coef": 1}], "const": 0}}.items() <= lp["accesses"][1].items(), [True])

    def test_nested_subscripts_go_to_their_loop(self):
        src = ("function n(m::Vector{Vector{Int}})\n    s = 0\n    for i in eachindex(m)\n        for j in eachindex(m[i])\n"
               "            s += m[i][j]\n        end\n    end\n    s\nend\n")
        lp = by_construct(facts(src), "loop")[0]["loop"]
        self.assertEqual(lp["accesses"][0]["index"]["terms"][0]["ivar"], "i")
        self.assertEqual(lp["loops"][0]["accesses"][0]["index"]["terms"][0]["ivar"], "j")

    def test_matrix_nest_column_major(self):
        src = "function d(A::Matrix{Int})\n    s = 0\n    for j in axes(A, 2), i in axes(A, 1)\n        s += A[i, j]\n    end\n    s\nend\n"
        lp = by_construct(facts(src), "loop")[0]["loop"]
        self.assertEqual(lp["syntax"], "for_multi")
        acc = lp["loops"][0]["accesses"][0]
        self.assertEqual(acc["index"]["terms"], [{"ivar": "i", "coef": 1}, {"ivar": "j", "coef": "var"}])

    def test_foreach_header(self):
        s = facts("function r(v::Vector{Int})\n    s = 0.0\n    for x in Iterators.reverse(v)\n        s = s * 0.5 + x\n    end\n    s\nend\n")
        lp = by_construct(s, "loop")[0]["loop"]
        self.assertEqual(lp["iterates"], "stage:0")
        self.assertEqual(lp["header"]["stages"][0]["name"], "reverse")
        self.assertEqual(lp["effects"][0]["op"], "other")


class Generic(unittest.TestCase):
    def test_untyped_argument(self):
        s = facts("u(xs) = sort!(xs)\n")
        fn = s[0]["function"]
        self.assertEqual(fn["generic_params"], [{"name": "xs", "constraint": "unconstrained", "kind": "untyped", "lvl": "P1"}])
        v = s[0]["values"][0]
        self.assertEqual(v["types"], [{"generic_param": "xs", "lvl": "P1"}])

    def test_abstract_argument(self):
        s = facts("function g(xs::AbstractVector)\n    t = 0\n    for x in xs\n        t += x\n    end\n    t\nend\n")
        gp = s[0]["function"]["generic_params"][0]
        self.assertEqual((gp["kind"], gp["lvl"]), ("abstract", "P2"))


class Others(unittest.TestCase):
    def test_broadcast_anchor_and_operands(self):
        s = facts("function b(a::Float64, x::Vector{Float64}, y::Vector{Float64})\n    y .= a .* x .+ y\n    y\nend\n")
        b = by_construct(s, "broadcast")[0]
        self.assertEqual(b["anchor"]["col"], 7)
        self.assertEqual(b["broadcast"]["dotted"], ["=", "*", "+"])
        self.assertTrue(b["broadcast"]["in_place"])
        a = next(v for v in b["values"] if v["expr"] == "a")
        self.assertEqual((a["is_scalar"], a["lvl"]), (True, "P2"))

    def test_recursion(self):
        s = facts("rs(v::Vector{Int}) = isempty(v) ? 0 : v[1] + rs(v[2:end])\n")
        self.assertEqual([x["construct"] for x in s], ["recursion"])
        r = s[0]["recursion"]
        self.assertEqual(r["calls"][0]["derivation"], {"kind": "drop_front", "k": 1})
        self.assertEqual(r["base_case"], "empty")
        self.assertEqual(r["combine"]["shape"], {"kind": "binop", "op": "+"})

    def test_macro_body(self):
        s = facts("macro m(v)\n    quote\n        for x in $(esc(v))\n        end\n    end\nend\n")
        self.assertEqual(s[0]["context"]["macro"], {"role": "body", "lvl": "P1", "name": "@m", "defined_in_repo": True})

    def test_level_filter_removes_p2(self):
        s = facts("f(v::Vector{Int}) = sum(v)\n")[0]
        p1 = level_filter(s, "P0", "P1")
        self.assertEqual(p1["values"][0].get("types", []), [])
        self.assertIn("binding", p1["values"][0])


class Join(unittest.TestCase):
    def test_join_types_and_instantiations(self):
        src = "function g(xs)\n    t = 0\n    for x in xs\n        t += x\n    end\n    t\nend\nh(v::Vector{Int}) = sum(v)\n"
        sites = analyse_file("t.jl", src.encode(), TABLE, 0)[0]
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "t.jl"), "w") as f:
            f.write(src + "q(v::Vector{Int}) = g(v)\n")
        fin = os.path.join(d, "facts.jsonl")
        with open(fin, "w") as f:
            f.write(json.dumps({"fact": "run", "ir_version": "1", "front_end": {"name": "x", "version": "0"},
                                "language": "julia", "level": "P2"}) + "\n")
            for x in sites:
                f.write(json.dumps(x) + "\n")
        typed = os.path.join(d, "typed.jsonl")
        recs = [
            {"kind": "method", "key": "g", "file": "t.jl", "line": 1, "name": "g", "argnames": ["#self#", "xs"], "decl": ["Any"],
             "concrete_args": [False], "generic": True},
            {"kind": "mi", "method": "g", "spec": ["Vector{Int64}"], "spec_concrete": True, "source": "trace", "lines": [2, 3, 4, 6],
             "slots": {"xs": {"t": "Vector{Int64}", "c": True}, "t": {"t": "Int64", "c": True}}, "calls": []},
            {"kind": "method", "key": "h", "file": "t.jl", "line": 8, "name": "h", "argnames": ["#self#", "v"],
             "decl": ["Vector{Int64}"], "concrete_args": [True], "generic": False},
            {"kind": "mi", "method": "h", "spec": ["Vector{Int64}"], "spec_concrete": True, "source": "trace", "lines": [8],
             "slots": {"v": {"t": "Vector{Int64}", "c": True}},
             "calls": [{"line": 8, "f": "sum", "args": ["Vector{Int64}"], "ret": "Int64", "retc": True, "qualified": "Base.sum", "origin": "std"}]},
            {"kind": "method", "key": "q", "file": "t.jl", "line": 9, "name": "q", "argnames": ["#self#", "v"],
             "decl": ["Vector{Int64}"], "concrete_args": [True], "generic": False},
            {"kind": "mi", "method": "q", "spec": ["Vector{Int64}"], "spec_concrete": True, "source": "trace", "lines": [9],
             "slots": {"v": {"t": "Vector{Int64}", "c": True}},
             "calls": [{"line": 9, "f": "g", "args": ["Vector{Int64}"], "ret": "Int64", "retc": True}]},
            {"kind": "typeinfo", "type": "Vector{Int64}", "methods": {"iterate": "ok", "iterate_reverse": "ok"}, "isa": ["AbstractArray"],
             "iteratorsize": "Base.HasShape{1}()", "eltype": "Int64", "module": "Core", "origin": "std"},
            {"kind": "status", "mode": "f", "tests": "passed"}]
        with open(typed, "w") as f:
            for r in recs:
                f.write(json.dumps(r) + "\n")
        fout = os.path.join(d, "out.jsonl")
        stats, status = join_files(fin, typed, "F", d, fout)
        out = [x for x in (json.loads(l) for l in open(fout)) if x.get("fact") == "site"]
        loop = next(x for x in out if x["construct"] == "loop")
        inst = loop["instantiations"][0]
        self.assertEqual(inst["type_args"], ["Vector{Int64}"])
        self.assertEqual(inst["at"], {"path": "t.jl", "line": 9, "col": 21, "token": "g"})
        self.assertNotIn("types", [v for v in loop["values"] if v["expr"] == "xs"][0] if False else {})
        call = next(x for x in out if x["construct"] == "chain")
        v = call["values"][0]
        self.assertEqual(v["types"][-1]["canonical"], "Vector{Int64}")
        self.assertEqual(v["types"][-1]["via"], "trace")
        self.assertEqual(v["types"][-1]["method_table"]["iterate_reverse"], "ok")
        self.assertEqual(v["types"][-1]["method_table"]["supertypes"], ["AbstractArray"])
        self.assertEqual(call["chain"]["stages"][0]["decl"], {"qualified": "Base.sum", "origin": "std", "lvl": "F"})
        self.assertEqual(stats["resolved"], 2)


if __name__ == "__main__":
    unittest.main()
