"""Regression tests for the repair round (D-023): one test per front-end defect of
pilot/analysis/error-analysis/julia.md, each built from the real pilot case (case id and source location in the
docstring; snippets are trimmed copies of the pilot checkouts' code).

Run with analyzers/julia/tests/run_tests.sh (or python -m unittest from analyzers/julia/tests).
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from jfront.syntax import analyse_file  # noqa: E402
from jfront.table import JTable  # noqa: E402

TABLE = JTable()


def all_facts(src, path="t.jl", **kw):
    fs, fa = analyse_file(path, src.encode(), TABLE, 0, **kw)
    return fs


def sites(src, **kw):
    return [f for f in all_facts(src, **kw) if f["fact"] == "site"]


def at(ss, line, token=None):
    out = [s for s in ss if s["anchor"]["line"] == line and (token is None or s["anchor"]["token"] == token)]
    return out


def value(site, vid):
    return next(v for v in site["values"] if v["vid"] == vid)


def stage(site, i=-1):
    return site["chain"]["stages"][i]


class Interpolation(unittest.TestCase):
    def test_candidates_inside_interpolation(self):
        """julia-P2-miss-003 (rxinfer.jl src/session.jl:484), miss-040/041 (xlsx.jl src/xlsx-colors.jl:339,343)."""
        src = ('function f(io, stats)\n'
               '    print(io, "SessionStats(id=$(stats.id), invokes=$(length(stats.invokes)))")\n'
               '    isnothing(idx) && throw(XLSXError("between 0 and $(length(INDEXED_PALETTE)-1)."))\n'
               'end\n')
        ss = sites(src)
        self.assertEqual(len(at(ss, 2, "length")), 1)
        self.assertEqual(len(at(ss, 3, "length")), 1)
        self.assertEqual(at(ss, 2, "length")[0]["anchor"]["col"], 55)


class LiteralKeysAndTypedLiterals(unittest.TestCase):
    def test_literal_keys_kept(self):
        """julia-P2-false_detection-000/002/003/011/013/020/025/027 (ENG-excl1-literal-key, front-end part):
        `result.posteriors[:x1]` (rxinfer aliases_normal_tests.jl:43), `ENV["DISABLE_CACHE"]` (Tutorials.jl:13),
        `conf["params"]["backend"] = ...` (attentionlayer test-couplednode.jl:199)."""
        src = ('function f(result, conf)\n'
               '    a = first(mean(result.posteriors[:x1]))\n'
               '    if "DISABLE_CACHE" in keys(ENV) && ENV["DISABLE_CACHE"] == "true"\n'
               '        return nothing\n'
               '    end\n'
               '    conf["params"]["backend"] = CUDABackend()\n'
               'end\n')
        ss = [s for s in sites(src) if s["construct"] == "chain" and stage(s)["name"] == "["]
        keys = sorted((s["anchor"]["line"], stage(s)["args"][0]["index"].get("key")) for s in ss)
        self.assertEqual(keys, [(2, "symbol"), (3, "string"), (6, "string"), (6, "string")])
        for s in ss:
            self.assertNotIn("var", stage(s)["args"][0]["index"])

    def test_typed_empty_literal(self):
        """julia-P2-false_detection-023 (laplaceinterpolation arbitrary_dim.jl:18 `CartesianIndex[]`),
        -026 and field-006/047 (qaintmodels models.jl:263 `teardown = CircuitGate[]`)."""
        src = ('function f(dims)\n'
               '    bdy = CartesianIndex[]\n'
               '    teardown = CircuitGate[]\n'
               '    push!(teardown, circuit_gate(s(0), X, b(0)))\n'
               '    r = CACHE[]\n'
               'end\n')
        ss = sites(src)
        self.assertEqual(at(ss, 2), [])
        self.assertEqual(at(ss, 3), [])
        self.assertEqual(len(at(ss, 5)), 1)          # an all-caps global Ref stays a subscript
        push = at(ss, 4, "push!")[0]
        t = value(push, stage(push)["args"][0]["value"])["types"][0]
        self.assertEqual(t["canonical"], "Vector{CircuitGate}")


class LiteralTypes(unittest.TestCase):
    def test_symbol_and_type_tuples(self):
        """julia-P2-field-040 (stricu src/ucasemap.jl:20) and field-003 (hypergeometricfunctions
        test/runtests.jl:564)."""
        src = ('for f in (:ToLower, :ToUpper, :FoldCase, :ToTitle)\n'
               '    lf = Symbol(lowercase(string(f)))\n'
               'end\n'
               'for (S, T) in ((Float32, Float64),\n'
               '               (Float64, BigFloat),\n'
               '               (BigFloat, BigFloat))\n'
               '    atol = sqrt(eps(S))\n'
               'end\n')
        ss = sites(src)
        l1 = at(ss, 1, "for")[0]
        t1 = value(l1, l1["loop"]["iterates"])["types"][0]
        self.assertEqual(t1["canonical"], "NTuple{4, Symbol}")
        self.assertEqual(t1["extent"], 4)
        l2 = at(ss, 4, "for")[0]
        t2 = value(l2, l2["loop"]["iterates"])["types"][0]
        self.assertEqual(t2["canonical"], "NTuple{3, NTuple{2, DataType}}")

    def test_two_dimensional_comprehension(self):
        """julia-P2-field-012 (algebraofgraphics src/facet.jl:257-260)."""
        src = ('function f(aes, I, J)\n'
               '    y_hidden = [_has_hidden_decorations(aes[i, j], :y) for i in 1:I, j in 1:J]\n'
               '    for i in 1:I, j in 2:J\n'
               '        y_hidden[i, j - 1] && continue\n'
               '    end\n'
               'end\n')
        l = at(sites(src), 3, "for")[0]
        yh = next(v for v in l["values"] if v["expr"] == "y_hidden")
        self.assertEqual(yh["types"][0]["canonical"], "Matrix{Any}")

    def test_loop_variable_element_type(self):
        """julia-P2-field-011 (debugadapter src/DebugEngines.jl:176) and field-028 (laplaceinterpolation
        generalized_bragg_locs.jl:27)."""
        src = ('function f(items::Vector{String}, discard::Vector{Vector{CartesianIndex{3}}})\n'
               '    for acc in items\n'
               '        all_submodules = endswith(acc, \'.\')\n'
               '    end\n'
               '    for d in discard\n'
               '        fi, li = (first(d), last(d) + CartesianIndex(1, 1, 1))\n'
               '    end\n'
               'end\n')
        ss = sites(src)
        e = at(ss, 3, "endswith")[0]
        self.assertEqual(value(e, stage(e)["args"][0]["value"])["types"][0]["canonical"], "String")
        lst = at(ss, 6, "last")[0]
        self.assertEqual(value(lst, stage(lst)["args"][0]["value"])["types"][0]["canonical"],
                         "Vector{CartesianIndex{3}}")

    def test_numeric_juxtaposition_is_scalar(self):
        """julia-P2-field-017 (topo_1d_phc interface_efile.jl:32 `x21 .+ 6D` with `D = da + db` and `da/2` a range
        endpoint)."""
        src = ('function E_file(da, db, dx)\n'
               '    D = da + db;\n'
               '    z11 = 0:0.1e-9:da/2; z21 = da/2:0.1e-9:dx; z31 = dx:0.1e-9:da/2+db;\n'
               '    x21 = z21 .+ 10D\n'
               '    x27 = x21 .+ 6D\n'
               'end\n')
        b = [s for s in at(sites(src), 5) if s["construct"] == "broadcast"][0]
        six = next(v for v in b["values"] if v["expr"] == "6D")
        self.assertTrue(six.get("is_scalar"))
        self.assertEqual(six["lvl"], "P2")


class PatternsAndCurried(unittest.TestCase):
    def test_literal_pattern_is_a_value(self):
        """julia-P2-field-008 (accuratearithmetic test/perfplots.jl:7) and field-044 (debugadapter
        test/test_daprpc.jl:173)."""
        src = ('function plot_results()\n'
               '    for filename in readdir()\n'
               '        endswith(filename, ".json") || continue\n'
               '    end\n'
               '    @test startswith(header, "Content-Length:")\n'
               'end\n')
        ss = sites(src)
        for line, tok in ((3, "endswith"), (5, "startswith")):
            st = stage(at(ss, line, tok)[0])
            a = st["args"][1]
            self.assertEqual((a["kind"], a["literal_kind"]), ("value", "string"))
            v = value(at(ss, line, tok)[0], a["value"])
            self.assertEqual(v["types"][0]["canonical"], "String")

    def test_curried_predicate(self):
        """julia-P2-field-054 (juliatutorialstemplate src/Tutorials.jl:47 `filter(endswith(".md"), ...)`)."""
        src = ('function f(dir)\n'
               '    md_paths = filter(endswith(".md"), readdir(dir; join=true))\n'
               'end\n')
        ss = sites(src)
        flt = at(ss, 2, "filter")[0]
        self.assertEqual(stage(flt)["args"][0], {"kind": "function", "name": "endswith", "curried": True,
                                                 "x_site": at(ss, 2, "endswith")[0]["id"]})
        e = at(ss, 2, "endswith")[0]
        self.assertEqual(stage(e)["args"][0]["kind"], "value")
        self.assertEqual(value(e, stage(e)["args"][0]["value"])["expr"], '".md"')


class Literals(unittest.TestCase):
    def test_vcat_literal(self):
        """julia-P2-miss-045 (ltvmodels src/kalmanmodel.jl:95 `[x[:,t]; u[:,t]]`)."""
        src = ('function k(C, x, u, n, T)\n'
               '    @views for t = 1:T\n'
               '        C[:,1:n,t] = kron(eye(n),[x[:,t]; u[:,t]]\')\n'
               '    end\n'
               '    P0 = [1/4 1/2; 1/2 1]\n'
               'end\n')
        ss = sites(src)
        v = [s for s in at(ss, 3) if s["construct"] == "chain" and stage(s)["name"] == "vcat"]
        self.assertEqual(len(v), 1)
        self.assertEqual(v[0]["anchor"]["col"], 34)
        self.assertEqual(at(ss, 5), [])

    def test_splat_into_literal(self):
        """julia-P2-field-042 (argtools test/runtests.jl:29-30 `write_types = [read_types..., FileSpec]`)."""
        src = ('@testset "sig" begin\n'
               '    read_types = [String, Cmd, Base.CmdRedirect, IOStream, Base.Process]\n'
               '    write_types = [read_types..., FileSpec]\n'
               '    for S in read_types\n'
               '        push!(signatures, Tuple{S})\n'
               '    end\n'
               'end\n')
        v = at(sites(src), 3)[0]
        st = stage(v)
        self.assertEqual(st["name"], "vect")
        self.assertEqual(st["args"][0]["kind"], "splat")
        self.assertEqual(value(v, st["args"][0]["value"])["expr"], "read_types")


class LoopVariables(unittest.TestCase):
    def test_derived_induction_and_indirect(self):
        """julia-P2-anchor_differs-004 (numericalmethodsforengineers spabac.jl:49-53 `i = n + 2 - it`) and
        field-009 (spabac.jl:37-38 `a[ki+i]` with `ki = kdiag[i] - i`)."""
        src = ('function spabac!(kdiag, a, b)\n'
               '  n = size(kdiag, 1)\n'
               '  for i in 2:n\n'
               '    ki = kdiag[i] - i\n'
               '    b[i] = b[i] / a[ki+i]\n'
               '  end\n'
               '  for it in 2:n\n'
               '    i = n + 2 - it\n'
               '    ki = kdiag[i] - i\n'
               '    x = b[i] / a[ki+i]\n'
               '    b[i] = x\n'
               '  end\n'
               'end\n')
        ss = sites(src)
        l1 = at(ss, 3, "for")[0]
        aix = [a["index"] for a in l1["loop"]["accesses"] if value(l1, a["value"])["expr"] == "a"]
        self.assertEqual(aix, [{"indirect": True}])
        l2 = at(ss, 7, "for")[0]
        kd = [a["index"] for a in l2["loop"]["accesses"] if value(l2, a["value"])["expr"] == "kdiag"]
        self.assertEqual(kd, [{"terms": [{"ivar": "it", "coef": -1}], "const": 1, "base": "end"}])
        self.assertEqual([x for x in ss if x["construct"] == "chain" and x["anchor"]["line"] in (9, 10, 11)], [])
        self.assertIn("i", [x["name"] for x in l2["loop"]["locals"]])

    def test_destructured_cartesian_index(self):
        """julia-P2-anchor_differs-001/006 (topo_1d_phc topo_2d_ABA_benchmaek.jl:52 `mm, nn = k.I`)."""
        src = ('function g(ka, dx, rr)\n'
               '  @distributed for k in rr\n'
               '    mm, nn = k.I\n'
               '    r = ka[nn] * dx[mm]\n'
               '  end\n'
               'end\n')
        ss = sites(src)
        self.assertEqual([x for x in ss if x["construct"] == "chain"], [])
        lp = at(ss, 2, "for")[0]["loop"]
        self.assertEqual(lp["element"]["destructured"], [{"names": ["mm", "nn"], "from": "k", "how": "cartesian"}])
        self.assertEqual(sorted(a["index"]["terms"][0]["ivar"] for a in lp["accesses"]), ["mm", "nn"])

    def test_sink_built_from_element(self):
        """julia-P2-anchor_differs-005 (coveragetools src/CoverageTools.jl:151-153) and field-013 (debugadapter
        src/DAPRPC/interface_def.jl:68-82)."""
        src = ('function m(as)\n'
               '    source_files = FileCoverage[]\n'
               '    for a in as\n'
               '        if a.filename in keys(seen)\n'
               '            coverage = seen[a.filename]\n'
               '        else\n'
               '            coverage = FileCoverage(a.filename, a.source, a.coverage)\n'
               '            push!(source_files, coverage)\n'
               '        end\n'
               '    end\n'
               'end\n')
        lp = at(sites(src), 3, "for")[0]["loop"]
        self.assertTrue(lp["calls"][0]["args_from_elements"])

    def test_bound_local_with_offset(self):
        """julia-P2-field-026 (symrcm src/SymRCM.jl:195-198 `ncols = length(colptr)-1; for j in 1:ncols`)."""
        src = ('function f(colptr)\n'
               '    ncols = length(colptr)-1\n'
               '    neighbors = Vector{Vector{eltype(colptr)}}(undef, ncols)\n'
               '    for j in 1:ncols\n'
               '        cstart = colptr[j]\n'
               '    end\n'
               'end\n')
        l = at(sites(src), 4, "for")[0]
        b = l["loop"]["induction"][0]["bound"]
        self.assertEqual((b["kind"], b["offset"], b.get("via_local")), ("end", -1, "ncols"))
        self.assertEqual(value(l, b["of"])["expr"], "colptr")

    def test_variable_offset_index(self):
        """julia-P2-field-033 (hypergeometricfunctions src/drummond.jl:379-380 `P[j+1]*(D[r-j+2] + D[r-j+1])`)."""
        src = ('function f(P, D, k, p, r, T)\n'
               '    t2 = zero(T)\n'
               '    for j in 1:min(k, p)\n'
               '        t2 += P[j+1]*(D[r-j+2] + D[r-j+1])\n'
               '    end\n'
               'end\n')
        l = at(sites(src), 3, "for")[0]
        ix = {value(l, a["value"])["expr"] + str(a["index"].get("const")): a["index"] for a in l["loop"]["accesses"]}
        self.assertEqual(ix["P1"]["terms"], [{"ivar": "j", "coef": 1}])
        self.assertEqual(ix["D1"]["terms"], [{"ivar": "j", "coef": -1}])
        self.assertEqual(ix["D1"]["x_offset_vars"], ["r"])

    def test_comprehension_body_access(self):
        """julia-P2-field-060 (ltvmodels test/runtests.jl:247 `[norm(A[:,:,t]-fx[:,:,t]) for t = 1:T]`)."""
        src = ('@testset "m" begin\n'
               '    errorA = [norm(A[:,:,t]-fx[:,:,t]) for t = 1:T]\n'
               'end\n')
        ss = sites(src)
        self.assertEqual([s["construct"] for s in ss], ["comprehension"])
        acc = ss[0]["comprehension"]["x_accesses"]
        self.assertEqual(sorted(value(ss[0], a["value"])["expr"] for a in acc), ["A", "fx"])


class PositionsAndCallees(unittest.TestCase):
    def test_destructured_held_position(self):
        """julia-P2-field-023 (unioncollections src/UnionCollections.jl:67,78 `popat!(ua.parts[old_partix],
        ix_in_part)`)."""
        src = ('function Base.setindex!(ua::UnionArray, v, I::Int...)\n'
               '    partix, ix_in_part = ua.ix_to_partix[I...]\n'
               '    old_partix = partix\n'
               '    popat!(ua.parts[old_partix], ix_in_part)\n'
               'end\n')
        ss = sites(src)
        pa = stage(at(ss, 4, "popat!")[0])["args"][1]
        self.assertEqual((pa["kind"], pa["site"], pa["value"]), ("position", at(ss, 2)[0]["id"], "ix_in_part"))

    def test_user_defined_shadow(self):
        """julia-P2-false_detection-006 (accuratearithmetic src/Summation.jl:128, own `accumulate` at line 25) and
        -009 (test/runtests.jl:226, `using AccurateArithmetic.Summation: accumulate`)."""
        src1 = ('function accumulate(x, acc, a, b, c)\n    x\nend\n'
                '_sum(x, acc) = accumulate((x,), acc, Val(:scalar), default_ushift(x, acc), Val(0))\n')
        d = stage(at(sites(src1), 4, "accumulate")[0])["decl"]
        self.assertEqual((d["origin"], d["path"], d["line"], d["lvl"]), ("repo", "t.jl", 1, "P1"))
        src2 = ('using AccurateArithmetic.Summation: accumulate\n'
                '@test ref == accumulate((x,y), acc, Val(:mask), Val(2))\n')
        ss = sites(src2, project_name="AccurateArithmetic")
        d2 = stage(at(ss, 2, "accumulate")[0])["decl"]
        self.assertEqual((d2["origin"], d2["lvl"]), ("repo", "P2"))
        d3 = stage(at(sites(src2), 2, "accumulate")[0]).get("decl")
        self.assertIsNone(d3)        # without the package name the import's module is not known to be the project's

    def test_broadcast_argument_consumed_by_call(self):
        """julia-P2-field-052 (iqpwn tests/gf2tests.jl:150 `@test all(y .== yg)`)."""
        src = 'function t(y, yg)\n    @test all(y .== yg)\nend\n'
        ss = sites(src)
        b = [s for s in ss if s["construct"] == "broadcast"][0]
        c = at(ss, 2, "all")[0]
        self.assertEqual((b["result"]["use"], b["result"]["site"]), ("iterated", c["id"]))


class Robustness(unittest.TestCase):
    """D-023 robustness: size cap, generated/data-like files, unit time limit, fallback when a file fails."""

    def run_repo(self, files, **kw):
        import json
        import tempfile
        from jfront import repo as R
        d = tempfile.mkdtemp()
        for name, data in files.items():
            os.makedirs(os.path.dirname(os.path.join(d, name)), exist_ok=True)
            with open(os.path.join(d, name), "wb") as f:
                f.write(data)
        out = os.path.join(d, "..", os.path.basename(d) + ".facts.jsonl")
        st = R.run_repo(d, out, "P2", **kw)
        facts = [json.loads(line) for line in open(out)]
        return st, {f["path"]: f for f in facts if f["fact"] == "file"}, facts

    def test_caps_and_generated(self):
        big = b"x = [" + b",".join(str(i).encode() for i in range(250000)) + b"]\n"
        data = b"const T = [" + b",\n".join(b"%d.5e-3, %d.25" % (i, i) for i in range(20000)) + b"]\n"
        st, ff, facts = self.run_repo({"src/big.jl": big, "src/data.jl": data,
                                       "src/gen.jl": b"# This file was generated by Foo.jl. Do not edit.\nf(x) = sum(x)\n",
                                       "src/ok.jl": b"f(v) = sum(v)\n", "src/x.c": b"int x;\n"})
        self.assertEqual(ff["src/big.jl"]["reason"], "size_cap")
        self.assertEqual(ff["src/data.jl"]["reason"], "generated_excluded")
        self.assertTrue(ff["src/data.jl"]["x_data_like"])
        self.assertEqual(ff["src/gen.jl"]["reason"], "generated_excluded")
        self.assertTrue(ff["src/ok.jl"]["analysed"])
        self.assertEqual((ff["src/x.c"]["language"], ff["src/x.c"]["reason"]), ("c", "outside_population"))
        self.assertTrue(facts[0]["repo_has_c_files"])
        self.assertEqual(facts[0]["ir_version"], "2")

    def test_time_limit(self):
        st, ff, facts = self.run_repo({"a.jl": b"f(v) = sum(v)\n", "b.jl": b"g(v) = sum(v)\n"}, time_limit=1e-9)
        self.assertTrue(st["time_limit_hit"])
        self.assertEqual({f["reason"] for f in ff.values()}, {"time_limit"})

    def test_fallback_when_analysis_fails(self):
        from jfront import repo as R
        orig = R.analyse_file

        def boom(*a, **k):
            raise RuntimeError("synthetic failure")
        R.analyse_file = boom
        try:
            st, ff, facts = self.run_repo({"a.jl": b"function f(v)\n    return sum(v)\nend\n"})
        finally:
            R.analyse_file = orig
        self.assertEqual(st["files_failed"], 1)
        self.assertTrue(ff["a.jl"]["analysed"])
        self.assertIn("x_fallback", ff["a.jl"])
        self.assertTrue(any(f["fact"] == "site" and f.get("x_fallback") for f in facts))


class FrameFacts(unittest.TestCase):
    def test_function_facts_and_code_lines(self):
        """Region frame (main-study/region-frame.md section 2): a function fact per definition, code lines."""
        src = ('# c\nmodule M\nfunction f(x)\n    g = y -> y + 1\n    map(x) do z\n        z * 2\n    end\n'
               '    h(a) = a\nend\nmacro m(e)\n    esc(e)\nend\nend\n')
        fs = all_facts(src)
        fns = {f["id"]: f for f in fs if f["fact"] == "function"}
        kinds = sorted((f["kind"], f["outermost"]) for f in fns.values())
        self.assertEqual(kinds, [("closure", False), ("closure", False), ("function", True), ("macro", True),
                                 ("short_form", False)])
        f = fns["t.jl:f@3"]
        self.assertEqual((f["start"], f["end"]), ({"line": 3, "col": 1}, {"line": 9, "col": 3}))
        self.assertEqual(fns["t.jl:h@8"]["parent"], "t.jl:f@3")
        ff = fs[0]
        self.assertEqual(ff["code_lines_rle"], [[2, 12]])
        ss = [x for x in fs if x["fact"] == "site"]
        self.assertTrue(all(x["function"]["id"] in fns or x["function"]["kind"] == "toplevel" for x in ss))


class Version2Candidates(unittest.TestCase):
    """Candidates and facts that spec v2 rules need (conformance corpus idioms; IR 2 section 16)."""

    def test_string_concatenation(self):
        """I119/I120 and julia-P2-miss (xlsx.jl src/xlsx-colors.jl:309 `prefix * "rgb"`, CB-string-star-concat)."""
        src = ('two(a::String, b::String) = a * b\n'
               'lit(s) = s * ".txt"\n'
               'num(x, y) = x * y\n'
               'f(atts, prefix) = haskey(atts, prefix*"rgb")\n')
        ss = sites(src)
        self.assertEqual(at(ss, 1, "*")[0]["lvl"], "P2")      # visible only with the declared String types
        self.assertEqual(at(ss, 2, "*")[0]["lvl"], "P0")
        self.assertEqual(at(ss, 3, "*"), [])
        self.assertEqual(len(at(ss, 4, "*")), 1)

    def test_ccall_implicit_conversion(self):
        """I117/I118: arguments converted to C pointers by `ccall` (F5)."""
        src = ('f(s::String) = ccall(:strlen, Csize_t, (Cstring,), s)\n'
               'g(v) = ccall(:memset, Ptr{Cvoid}, (Ptr{Cvoid}, Cint, Csize_t), v, 0, sizeof(v))\n'
               'h(x) = ccall(:abs, Cint, (Cint,), x)\n')
        ss = sites(src)
        a1 = stage(at(ss, 1, "ccall")[0])["args"][0]
        self.assertEqual(a1["implicit_conversion"]["param_type"], "Cstring")
        self.assertEqual(a1["implicit_conversion"]["anchor"]["token"], "s")
        a2 = stage(at(ss, 2, "ccall")[0])["args"][0]
        self.assertEqual(a2["implicit_conversion"]["param_type"], "Ptr{Cvoid}")
        self.assertEqual(at(ss, 3, "ccall"), [])

    def test_destructuring_pattern(self):
        """I183 (`a, b = v`, R-UNIT-11); a destructured induction variable is not one."""
        src = ('function f(v::Vector{Int})\n    a, b = v\n    for k in CartesianIndices(v)\n        i, j = k.I\n    end\nend\n')
        ss = sites(src)
        st = stage(at(ss, 2)[0])
        self.assertEqual((st["name"], st["syntax"], st["arity"]), ("=", "pattern", 2))
        self.assertEqual(at(ss, 4), [])

    def test_table_globals_and_fields(self):
        """julia-F-field-006 (requires.jl test/runtests.jl:181 `pop!(LOAD_PATH)`) and F-field-000 (resumablefunctions
        src/utils.jl:631 `expr.args[1]` with `expr::Expr`): types from the table at P2."""
        src = 'pop!(LOAD_PATH)\nf(ast::Expr) = ast.args[end]\n'
        ss = sites(src)
        p = at(ss, 1, "pop!")[0]
        self.assertEqual(value(p, stage(p)["args"][0]["value"])["types"][0]["canonical"], "Vector{String}")
        b = at(ss, 2, "[")[0]
        self.assertEqual(value(b, stage(b)["receiver"])["types"][0]["canonical"], "Vector{Any}")

    def test_status_facts(self):
        """IR 2 section 16.2: declared_in, sequence_uses, from_call, searched; section 16.3: index kinds."""
        src = ('const CENTER = 3\n'
               'function f(v, d, n)\n'
               '    for x in v\n'
               '    end\n'
               '    a = v[CENTER]\n'
               '    b = v[n]\n'
               '    c = OTHER[1]\n'
               '    e = parse_it(d)[2]\n'
               'end\n')
        ss = sites(src)
        s5 = at(ss, 5)[0]
        ix = stage(s5)["args"][0]["index"]
        self.assertEqual((ix["k"], ix["names"]), ("constant", ["CENTER"]))
        v = value(s5, stage(s5)["receiver"])
        self.assertEqual(v["binding"]["declared_in"], "same_file")
        self.assertEqual(v["sequence_uses"][0]["kind"], "foreach")
        self.assertEqual(v["searched"], ["declaration", "uses"])
        self.assertEqual(stage(at(ss, 6)[0])["args"][0]["index"]["k"], "variable")
        s7 = at(ss, 7)[0]
        self.assertEqual(value(s7, stage(s7)["receiver"])["binding"]["declared_in"], "other_file")
        s8 = at(ss, 8)[0]
        self.assertEqual(value(s8, stage(s8)["receiver"])["from_call"]["name"], "parse_it")


class Version2LoopFacts(unittest.TestCase):
    def test_creation_length_and_bound_tokens(self):
        """I111 (R-LOOP-4.2, F2): `a = ones(Int, n); for i in 1:n ... a[i]`."""
        src = ('function f(n::Int)\n    a = ones(Int, n)\n    s = 0\n    for i in 1:n\n        s += a[i]\n    end\n'
               '    return s\nend\n')
        l = at(sites(src), 4, "for")[0]
        iv = l["loop"]["induction"][0]
        self.assertEqual(iv["bound"]["tokens"], "n")
        a = next(v for v in l["values"] if v["expr"] == "a")
        self.assertEqual(a["binding"]["init"]["length"]["tokens"], "n")

    def test_worklist_condition(self):
        """I170 (R-UNIT-3f): `while !isempty(st)`."""
        src = 'function f(st::Vector{Int})\n    while !isempty(st)\n        x = pop!(st)\n    end\nend\n'
        l = at(sites(src), 2, "while")[0]
        self.assertEqual(value(l, l["loop"]["condition_tests_empty"])["expr"], "st")

    def test_guard(self):
        """I135 (R-UNIT-5, F9): `i <= length(a) ? a[i] : 0`."""
        src = 'g(a::Vector{Int}, i::Int) = i <= length(a) ? a[i] : 0\n'
        ss = sites(src)
        q = at(ss, 1, "length")[0]
        self.assertEqual((q["result"]["use"], q["result"]["site"]), ("guard", at(ss, 1, "[")[0]["id"]))


if __name__ == "__main__":
    unittest.main()
