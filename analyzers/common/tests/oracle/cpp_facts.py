"""Ideal level-F facts for spec/conformance/cpp, as a perfect C++ front end would emit them.
Run: python3 cpp_facts.py  -> cpp.facts.jsonl (beside this file)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from facts_lib import (Corpus, T, V, FN, S, A, it, val, clo, fnarg, lit, var, stg, idx, R, bound, IV, ix, acc, upd)  # noqa: E402

C = Corpus("cpp")
F = "idioms.cpp"


def vec(e="int", const=True):
    return T(f"std::vector<{e}>", e, spelled=(f"const std::vector<{e}>&" if const else f"std::vector<{e}>&"))


def fn(name, **kw):
    return FN(f"cpp:{name}", name, **kw)


def b(name, var_):
    return f"cpp:{name}#{var_}"


def pv(name, var_, t, vid="v0", **kw):
    return V(vid, var_, t, bid=b(name, var_), **kw)


def call(iid, name, token, stages, values, result, nth=0, rec="a", ctx=None, fid=None, f=F):
    return C.add(fid or f"c-{iid}{rec}", C.anc(f, f"{iid}.{rec}", token, nth), "chain", {"stages": stages},
                 fn=fn(name), values=values, result=result, ctx=ctx)


def rng(v="v0"):
    return [it(v, "begin"), it(v, "end")]


# ---------------------------------------------------------------- terminals
n = "idiom_I01_sum_int"
call("I01", n, "accumulate", [S("accumulate", q="std", args=rng() + [lit(0)])], [pv(n, "v", vec())], R("returned"))
n = "idiom_I02_fold_float_closure"
call("I02", n, "accumulate", [S("accumulate", q="std", args=rng() + [lit("0.0"), clo("other", params=2)])],
     [pv(n, "v", vec("double"))], R("returned"))
n = "idiom_I03_count_if"
call("I03", n, "count_if", [S("count_if", q="std::ranges", args=[val("v0"), clo()])], [pv(n, "v", vec())], R("returned"))
n = "idiom_I04_find_element"
call("I04", n, "find_if", [S("find_if", q="std::ranges", args=[val("v0"), clo()])], [pv(n, "v", vec())],
     bound("it", b(n, "it"), [{"kind": "deref_after_end_test"}]))
n = "idiom_I05_find_index_returned"
call("I05", n, "find_if", [S("find_if", q="std::ranges", args=[val("v0"), clo()])], [pv(n, "v", vec())], R("returned"))
n = "idiom_I06_find_then_erase"
call("I06", n, "find", [S("find", q="std::ranges", args=[val("v0"), var("x")])], [pv(n, "v", vec(const=False)),
                                                                                  V("v1", "x", T("int"), bid=b(n, "x"))],
     bound("it", b(n, "it"), [{"kind": "absence_test"}, {"kind": "position_arg", "site": "c-I06b"}]))
call("I06", n, "erase", [S("erase", "method", receiver="v0", args=[A("position", site="c-I06a", value="it")])],
     [pv(n, "v", vec(const=False))], R("discarded"), rec="b")
n = "idiom_I07_any_negative"
call("I07", n, "any_of", [S("any_of", q="std::ranges", args=[val("v0"), clo()])], [pv(n, "v", vec())], R("returned"))
n = "idiom_I08_contains_value"
call("I08", n, "find", [S("find", q="std::ranges", args=[val("v0"), var("x")])],
     [pv(n, "v", vec()), V("v1", "x", T("int"), bid=b(n, "x"))], R("absence_test"))
n = "idiom_I09_min_value"
call("I09", n, "min", [S("min", q="std::ranges", args=[val("v0")])], [pv(n, "v", vec())], R("returned"))
n = "idiom_I10_max_by_key"
call("I10", n, "max_element", [S("max_element", q="std::ranges", args=[val("v0"), A("default"), A("projection", name="&Rec::key")])],
     [pv(n, "v", vec("conf::Rec"))], R("deref_after_end_test"))
n = "idiom_I11_sort_ints_in_place"
call("I11", n, "sort", [S("sort", q="std::ranges", args=[val("v0")])], [pv(n, "v", vec(const=False))], R("discarded"))
n = "idiom_I12_stable_sort_by_key"
call("I12", n, "stable_sort", [S("stable_sort", q="std::ranges", args=[val("v0"), A("default"), A("projection", name="&Rec::key")])],
     [pv(n, "v", vec("conf::Rec", const=False))], R("discarded"))
n = "idiom_I13_sorted_copy"
call("I13", n, "sort", [S("sort", q="std::ranges", args=[val("v1")])],
     [pv(n, "v", vec()), V("v1", "c", T("std::vector<int>", "int", via="inference"), bid=b(n, "c"), decl="local",
                           init={"kind": "copy", "of": "v0", "first_use_is_this_site": True, "lvl": "P1"})], R("discarded"))
n = "idiom_I14_binary_search_contains"
call("I14", n, "binary_search", [S("binary_search", q="std::ranges", args=[val("v0"), var("x")])],
     [pv(n, "v", vec()), V("v1", "x", T("int"), bid=b(n, "x"))], R("returned"))
n = "idiom_I15_sorted_insert"
call("I15", n, "lower_bound", [S("lower_bound", q="std::ranges", args=[val("v0"), var("x")])],
     [pv(n, "v", vec(const=False)), V("v1", "x", T("int"), bid=b(n, "x"))],
     bound("it", b(n, "it"), [{"kind": "position_arg", "site": "c-I15b"}]))
call("I15", n, "insert", [S("insert", "method", receiver="v0", args=[A("position", site="c-I15a", value="it"), var("x")])],
     [pv(n, "v", vec(const=False))], R("discarded"), rec="b")
n = "idiom_I16_reverse_in_place"
call("I16", n, "reverse", [S("reverse", q="std::ranges", args=[val("v0")])], [pv(n, "v", vec(const=False))], R("discarded"))
n = "idiom_I17_reverse_view_loop"
C.add("c-I17a", C.anc(F, "I17.a", "for"), "loop",
      {"syntax": "range_for", "lvl": "P1",
       "header": {"stages": [S("reverse", "pipe", receiver="v0", q="std::views")]}, "iterates": "stage:0",
       "element": {"names": ["x"], "binding": "value"}, "effects": [upd("s", "other", "elements", "double")]},
      fn=fn(n), values=[pv(n, "v", vec())])
n = "idiom_I18_reverse_copy"
call("I18", n, "vector", [S("vector", "constructor", q="std", spelled="std::vector<int>", args=[it("v0", "rbegin"), it("v0", "rend")])],
     [pv(n, "v", vec())], R("returned", into=T("std::vector<int>", "int", via="compiler", lvl="F")))
n = "idiom_I19_rotate_left_k"
call("I19", n, "rotate", [S("rotate", q="std::ranges", args=[val("v0"), it("v0", "begin", "+", "variable")])],
     [pv(n, "v", vec(const=False))], R("discarded"))
n = "idiom_I20_partition_in_place"
call("I20", n, "partition", [S("partition", q="std::ranges", args=[val("v0"), clo()])], [pv(n, "v", vec(const=False))],
     R("discarded"))
n = "idiom_I21_dedup_adjacent_in_place"
call("I21", n, "erase", [S("unique", q="std", args=rng()), S("erase", "method", receiver="v0", args=[stg(0), it("v0", "end")])],
     [pv(n, "v", vec(const=False))], R("discarded"))
n = "idiom_I22_retain_if"
call("I22", n, "erase_if", [S("erase_if", q="std", args=[val("v0"), clo()])], [pv(n, "v", vec(const=False))], R("discarded"))
n = "idiom_I23_transform_in_place"
call("I23", n, "transform", [S("transform", q="std::ranges", args=[val("v0"), it("v0", "begin"), clo("other")])],
     [pv(n, "v", vec(const=False))], R("discarded"))
n = "idiom_I24_fill_zero"
call("I24", n, "fill", [S("fill", q="std::ranges", args=[val("v0"), lit(0)])], [pv(n, "v", vec(const=False))], R("discarded"))
n = "idiom_I25_append_all"
call("I25", n, "insert", [S("insert", "method", receiver="v0", args=[it("v0", "end"), it("v1", "begin"), it("v1", "end")])],
     [pv(n, "b", vec(const=False)), pv(n, "a", vec(), vid="v1")], R("discarded"))
n = "idiom_I26_zip_dot_int"
call("I26", n, "inner_product", [S("inner_product", q="std", args=[it("v0", "begin"), it("v0", "end"), it("v1", "begin"), lit(0)])],
     [pv(n, "a", vec()), pv(n, "b", vec(), vid="v1")], R("returned"))
n = "idiom_I27_zip_with_infinite_counter"
C.add("c-I27bind", C.ancl(F, "auto z = std::views::zip", "common"), "chain",
      {"stages": [S("zip", "call", q="std::views", args=[val("v0"), val("v1")]), S("common", "pipe", receiver="stage:0", q="std::views")]},
      fn=fn(n), values=[pv(n, "v", vec()), V("v1", "std::views::iota(1)",
                                            T("std::ranges::iota_view<int>", "int", via="library_return"))],
      result=bound("z", b(n, "z"), [{"kind": "source_of", "site": "c-I27a"}]))
call("I27", n, "vector", [S("vector", "constructor", q="std", args=[it("v0", "begin"), it("v0", "end")])],
     [V("v0", "z", bid=b(n, "z"), decl="local", init={"kind": "site_result", "site": "c-I27bind"})],
     R("returned", into=T("std::vector<std::tuple<int, int>>", "std::tuple<int, int>", via="compiler", lvl="F")))
n = "idiom_I28_zip_reverse_loop"
C.add("c-I28a", C.anc(F, "I28.a", "for"), "loop",
      {"syntax": "range_for", "lvl": "P1",
       "header": {"stages": [S("zip", q="std::views", args=[val("v0"), val("v1")]), S("reverse", "pipe", receiver="stage:0", q="std::views")]},
       "iterates": "stage:1", "element": {"names": ["x", "y"], "binding": "destructure"},
       "effects": [upd("s", "other", "elements", "double")]},
      fn=fn(n), values=[pv(n, "a", vec()), pv(n, "b", vec(), vid="v1")])
n = "idiom_I29_enumerate_loop"
C.add("c-I29a", C.anc(F, "I29.a", "for"), "loop",
      {"syntax": "range_for", "lvl": "P1", "header": {"stages": [S("enumerate", q="std::views", args=[val("v0")])]},
       "iterates": "stage:0", "element": {"names": ["i", "x"], "binding": "destructure"},
       "effects": [upd("s", "+", "index", "long")]},
      fn=fn(n), values=[pv(n, "v", vec())])
n = "idiom_I30_take_from_infinite"
C.add("c-I30bind", C.ancl(F, "auto r = std::views::iota(1L)", "transform"), "chain",
      {"stages": [S("transform", "pipe", receiver="v0", q="std::views", args=[clo("other")]),
                  S("take", "pipe", receiver="stage:0", q="std::views", args=[lit(10)]),
                  S("common", "pipe", receiver="stage:1", q="std::views")]},
      fn=fn(n), values=[V("v0", "std::views::iota(1L)", T("std::ranges::iota_view<long>", "long", via="library_return"))],
      result=bound("r", b(n, "r"), [{"kind": "source_of", "site": "c-I30a"}]))
call("I30", n, "vector", [S("vector", "constructor", q="std", args=[it("v0", "begin"), it("v0", "end")])],
     [V("v0", "r", bid=b(n, "r"), decl="local", init={"kind": "site_result", "site": "c-I30bind"})],
     R("returned", into=T("std::vector<long>", "long", via="compiler", lvl="F")))
n = "idiom_I31_step_by_2_sum"
call("I31", n, "fold_left", [S("stride", "pipe", receiver="v0", q="std::views", args=[lit(2)]),
                             S("fold_left", q="std::ranges", args=[stg(0), lit(0), fnarg("std::plus<>")])],
     [pv(n, "v", vec())], R("returned"))
n = "idiom_I32_chunks_sum"
C.add("c-I32bind", C.ancl(F, "auto sums = v | std::views::chunk(3)", "transform"), "chain",
      {"stages": [S("chunk", "pipe", receiver="v0", q="std::views", args=[lit(3)]),
                  S("transform", "pipe", receiver="stage:0", q="std::views", args=[clo("other")])]},
      fn=fn(n), values=[pv(n, "v", vec())], result=bound("sums", b(n, "sums"), [{"kind": "source_of", "site": "c-I32a"}]))
call("I32", n, "vector", [S("vector", "constructor", q="std", args=[it("v0", "begin"), it("v0", "end")])],
     [V("v0", "sums", bid=b(n, "sums"), decl="local", init={"kind": "site_result", "site": "c-I32bind"})],
     R("returned", into=T("std::vector<int>", "int", via="compiler", lvl="F")))
call("I32", n, "fold_left", [S("fold_left", q="std::ranges", args=[val("v0"), lit(0), fnarg("std::plus<>")])],
     [V("v0", "c", T("std::ranges::subrange<std::vector<int>::const_iterator>", "int", via="compiler", lvl="F"),
        bid=b(n, "c"), decl="closure_param", element_of={"site": "c-I32bind", "stage": 0})], R("returned"), rec="b")
n = "idiom_I33_adjacent_diffs"
C.add("c-I33bind", C.ancl(F, "auto d = v | std::views::pairwise_transform", "pairwise_transform"), "chain",
      {"stages": [S("pairwise_transform", "pipe", receiver="v0", q="std::views", args=[clo("other", params=2)])]},
      fn=fn(n), values=[pv(n, "v", vec())], result=bound("d", b(n, "d"), [{"kind": "source_of", "site": "c-I33a"}]))
call("I33", n, "vector", [S("vector", "constructor", q="std", args=[it("v0", "begin"), it("v0", "end")])],
     [V("v0", "d", bid=b(n, "d"), decl="local", init={"kind": "site_result", "site": "c-I33bind"})],
     R("returned", into=T("std::vector<int>", "int", via="compiler", lvl="F")))
n = "idiom_I34_moving_sum_k"
C.add("c-I34bind", C.ancl(F, "auto sums = v | std::views::slide(k)", "transform"), "chain",
      {"stages": [S("slide", "pipe", receiver="v0", q="std::views", args=[var("k")]),
                  S("transform", "pipe", receiver="stage:0", q="std::views", args=[clo("other")])]},
      fn=fn(n), values=[pv(n, "v", vec())], result=bound("sums", b(n, "sums"), [{"kind": "source_of", "site": "c-I34a"}]))
call("I34", n, "vector", [S("vector", "constructor", q="std", args=[it("v0", "begin"), it("v0", "end")])],
     [V("v0", "sums", bid=b(n, "sums"), decl="local", init={"kind": "site_result", "site": "c-I34bind"})],
     R("returned", into=T("std::vector<int>", "int", via="compiler", lvl="F")))
call("I34", n, "fold_left", [S("fold_left", q="std::ranges", args=[val("v0"), lit(0), fnarg("std::plus<>")])],
     [V("v0", "w", T("std::ranges::subrange<std::vector<int>::const_iterator>", "int", via="compiler", lvl="F"),
        bid=b(n, "w"), decl="closure_param", element_of={"site": "c-I34bind", "stage": 0})], R("returned"), rec="b")
n = "idiom_I35_flatten_nested"
C.add("c-I35bind", C.ancl(F, "auto j = vv | std::views::join", "join"), "chain",
      {"stages": [S("join", "pipe", receiver="v0", q="std::views")]},
      fn=fn(n), values=[pv(n, "vv", vec("std::vector<int>"))], result=bound("j", b(n, "j"), [{"kind": "source_of", "site": "c-I35a"}]))
call("I35", n, "vector", [S("vector", "constructor", q="std", args=[it("v0", "begin"), it("v0", "end")])],
     [V("v0", "j", bid=b(n, "j"), decl="local", init={"kind": "site_result", "site": "c-I35bind"})],
     R("returned", into=T("std::vector<int>", "int", via="compiler", lvl="F")))
n = "idiom_I36_count_runs"
call("I36", n, "distance", [S("chunk_by", "pipe", receiver="v0", q="std::views", args=[fnarg("std::ranges::equal_to")]),
                            S("distance", q="std::ranges", args=[stg(0)])], [pv(n, "v", vec())], R("returned"))
n = "idiom_I38_filter_map_collect"
C.add("c-I38bind", C.ancl(F, "auto r = v | std::views::filter([](int x) { return x % 2 == 0; }) | std::views::transform", "transform"),
      "chain", {"stages": [S("filter", "pipe", receiver="v0", q="std::views", args=[clo()]),
                           S("transform", "pipe", receiver="stage:0", q="std::views", args=[clo("other")])]},
      fn=fn(n), values=[pv(n, "v", vec())], result=bound("r", b(n, "r"), [{"kind": "source_of", "site": "c-I38a"}]))
call("I38", n, "vector", [S("vector", "constructor", q="std", args=[it("v0", "begin"), it("v0", "end")])],
     [V("v0", "r", bid=b(n, "r"), decl="local", init={"kind": "site_result", "site": "c-I38bind"})],
     R("returned", into=T("std::vector<int>", "int", via="compiler", lvl="F")))
n = "idiom_I39_lazy_multi_use"
call("I39", n, "filter", [S("filter", "pipe", receiver="v0", q="std::views", args=[clo()])], [pv(n, "v", vec())],
     bound("f", b(n, "f"), [{"kind": "source_of", "site": "c-I39u1"}, {"kind": "source_of", "site": "c-I39u2"}]))
C.add("c-I39u1", C.ancl(F, "long c = std::ranges::distance(f)", "distance"), "chain",
      {"stages": [S("distance", q="std::ranges", args=[val("v0")])]}, fn=fn(n),
      values=[V("v0", "f", bid=b(n, "f"), decl="local", init={"kind": "site_result", "site": "c-I39a"})], result=R("bound"))
C.add("c-I39u2", C.ancl(F, "int s = std::ranges::fold_left(f", "fold_left"), "chain",
      {"stages": [S("fold_left", q="std::ranges", args=[val("v0"), lit(0), fnarg("std::plus<>")])]}, fn=fn(n),
      values=[V("v0", "f", bid=b(n, "f"), decl="local", init={"kind": "site_result", "site": "c-I39a"})], result=R("bound"))
n = "idiom_I40_lazy_map_indexed"
C.add("c-I40bind", C.ancl(F, "auto t = v | std::views::transform", "transform"), "chain",
      {"stages": [S("transform", "pipe", receiver="v0", q="std::views", args=[clo("other")])]},
      fn=fn(n), values=[pv(n, "v", vec())], result=bound("t", b(n, "t"), [{"kind": "source_of", "site": "c-I40a"}]))
call("I40", n, "[", [S("[", "subscript", receiver="v0", args=[idx("v0", var=True)], origin="std")],
     [V("v0", "t", bid=b(n, "t"), decl="local", init={"kind": "site_result", "site": "c-I40bind"})], R("returned"))
n = "idiom_I41_lazy_filter_reversed_loop"
C.add("c-I41a", C.anc(F, "I41.a", "for"), "loop",
      {"syntax": "range_for", "lvl": "P1",
       "header": {"stages": [S("filter", "pipe", receiver="v0", q="std::views", args=[clo()]),
                             S("reverse", "pipe", receiver="stage:0", q="std::views")]}, "iterates": "stage:1",
       "element": {"names": ["x"], "binding": "value"}, "effects": [upd("s", "other", "elements", "double")]},
      fn=fn(n), values=[pv(n, "v", vec())])
n = "idiom_I42_lazy_local_single_use"
C.add("c-I42bind", C.ancl(F, "auto evens = v | std::views::filter", "filter"), "chain",
      {"stages": [S("filter", "pipe", receiver="v0", q="std::views", args=[clo()])]}, fn=fn(n), values=[pv(n, "v", vec())],
      result=bound("evens", b(n, "evens"), [{"kind": "source_of", "site": "c-I42a"}]))
C.add("c-I42a", C.anc(F, "I42.a", "for"), "loop",
      {"syntax": "range_for", "lvl": "P1", "iterates": "v0", "element": {"names": ["x"], "binding": "value"},
       "effects": [upd("s", "other", "elements", "double")]},
      fn=fn(n), values=[V("v0", "evens", bid=b(n, "evens"), decl="local", init={"kind": "site_result", "site": "c-I42bind"})])
n = "idiom_I43_lazy_returned"
call("I43", n, "transform", [S("transform", "pipe", receiver="v0", q="std::views", args=[clo("other")])], [pv(n, "v", vec())],
     R("returned"))
n = "idiom_I44_lazy_passed_unknown"
call("I44", n, "filter", [S("filter", "pipe", receiver="v0", q="std::views", args=[clo()])], [pv(n, "v", vec())],
     R("passed", callee={"name": "project_helper", "origin": "repo", "known_library": False, "lvl": "P1"}))
n = "idiom_I45_lazy_passed_library"
call("I45", n, "fold_left", [S("filter", "pipe", receiver="v0", q="std::views", args=[clo()]),
                             S("fold_left", q="std::ranges", args=[stg(0), lit(0), fnarg("std::plus<>")])],
     [pv(n, "v", vec())], R("returned"))


# ---------------------------------------------------------------- loops
def loop(iid, name, body, values, rec="a", token="for", f=F, ctx=None, fid=None):
    return C.add(fid or f"c-{iid}{rec}", C.anc(f, f"{iid}.{rec}", token), "loop", body, fn=fn(name), values=values, ctx=ctx)


def foreach(v="v0", effects=None, exits=None, binding="value", **kw):
    d = {"syntax": "range_for", "iterates": v, "element": {"names": ["x"], "binding": binding}, "lvl": "P1",
         "effects": effects or [], "exits": exits or []}
    d.update(kw)
    return d


def start(v="v0", off=0):
    return {"kind": "start", "of": v, "offset": off}


def end(v="v0", off=0, **kw):
    d = {"kind": "end", "of": v, "offset": off}
    d.update(kw)
    return d


n = "idiom_I46_foreach_sum"
loop("I46", n, foreach(effects=[upd("s")]), [pv(n, "v", vec())])
n = "idiom_I47_foreach_break_find"
loop("I47", n, foreach(effects=[{"kind": "assign", "var": "r", "rhs": "element", "conditional": True}],
                       exits=[{"kind": "break", "depends": ["element"]}]), [pv(n, "v", vec())])
n = "idiom_I48_index_loop_read"
loop("I48", n, {"syntax": "c_for", "lvl": "P1", "induction": [IV("i", init=start(), bound=end(), updates=[{"delta": 1}])],
                "accesses": [acc("v0", ix("i"))], "effects": [upd("s")]}, [pv(n, "a", vec())])
n = "idiom_I49_index_loop_lockstep"
loop("I49", n, {"syntax": "c_for", "lvl": "P1", "induction": [IV("i", init=start(), bound=end(), updates=[{"delta": 1}])],
                "accesses": [acc("v1", ix("i"), "write"), acc("v0", ix("i")), acc("v2", ix("i"))], "effects": []},
     [pv(n, "a", vec()), pv(n, "c", vec(const=False), vid="v1"), pv(n, "b", vec(), vid="v2")])
n = "idiom_I50_index_loop_stride"
loop("I50", n, {"syntax": "c_for", "lvl": "P1", "induction": [IV("i", init=start(), bound=end(), updates=[{"delta": 3}])],
                "accesses": [acc("v0", ix("i"))], "effects": [upd("s")]}, [pv(n, "a", vec())])
n = "idiom_I51_index_loop_backward"
loop("I51", n, {"syntax": "c_for", "lvl": "P1",
                "induction": [IV("i", init=end(), bound={"kind": "start", "of": "v0", "offset": 0, "inclusive": True},
                                 updates=[{"delta": -1}])],
                "accesses": [acc("v0", ix("i"))],
                "calls": [{"value": "v1", "name": "push_back", "position": None, "args_from_elements": True}], "effects": []},
     [pv(n, "a", vec()), pv(n, "out", vec(const=False), vid="v1")])
n = "idiom_I52_palindrome_two_index"
loop("I52", n, {"syntax": "c_for", "lvl": "P1",
                "induction": [IV("i", init=start(), bound={"kind": "ivar", "ivar": "j", "offset": -1}, updates=[{"delta": 1}]),
                              IV("j", init=end(), bound={"kind": "none"}, updates=[{"delta": -1}])],
                "accesses": [acc("v0", ix("i")), acc("v0", ix("j", const=-1))],
                "exits": [{"kind": "return", "depends": ["element"], "returns": "const"}], "effects": []},
     [pv(n, "a", vec())])
n = "idiom_I53_neighbors_diff_loop"
loop("I53", n, {"syntax": "c_for", "lvl": "P1", "induction": [IV("i", init=start(off=1), bound=end(), updates=[{"delta": 1}])],
                "accesses": [acc("v0", ix("i")), acc("v0", ix("i", const=-1))],
                "calls": [{"value": "v1", "name": "push_back", "position": None, "args_from_elements": True}], "effects": []},
     [pv(n, "a", vec()), pv(n, "out", vec(const=False), vid="v1")])
n = "idiom_I54_hand_binary_search"
loop("I54", n, {"syntax": "while", "lvl": "P1",
                "induction": [IV("lo", init=start(), bound={"kind": "ivar", "ivar": "hi", "offset": 0}, updates=[{"delta": "midpoint", "conditional": True}]),
                              IV("hi", init=end(), bound={"kind": "none"}, updates=[{"delta": "midpoint", "conditional": True}]),
                              IV("mid", derived={"kind": "midpoint", "of": ["lo", "hi"]})],
                "accesses": [acc("v0", {"midpoint": ["lo", "hi"]}), acc("v0", {"midpoint": ["lo", "hi"]})],
                "exits": [{"kind": "return", "depends": ["element"], "returns": "const"}], "effects": []},
     [pv(n, "a", vec())], token="while")
n = "idiom_I55_compaction_two_cursor"
loop("I55", n, {"syntax": "c_for", "lvl": "P1",
                "induction": [IV("r", init=start(), bound=end(), updates=[{"delta": 1}]),
                              IV("w", init=start(), bound={"kind": "none"}, updates=[{"delta": 1, "conditional": True}])],
                "accesses": [acc("v0", ix("r")), acc("v0", ix("w"), "write"), acc("v0", ix("r"))], "effects": []},
     [pv(n, "a", vec(const=False))])
n = "idiom_I56_nested_arrays_sum"
inner_anchor = C.anc(F, "I56.b", "for")
loop("I56", n, {"syntax": "c_for", "lvl": "P1", "induction": [IV("i", init=start(), bound=end(), updates=[{"delta": 1}])],
                "accesses": [acc("v0", ix("i"))], "effects": [],
                "loops": [{"syntax": "c_for", "anchor": inner_anchor, "lvl": "P1",
                           "induction": [IV("j", init=start("v1"), bound=end("v1"), updates=[{"delta": 1}])],
                           "accesses": [acc("v1", ix("j"))], "effects": [upd("s")]}]},
     [pv(n, "m", vec("std::vector<int>")),
      V("v1", "m[i]", T("std::vector<int>", "int", via="inference"), derived={"from": "v0", "how": "index", "index": ix("i")})])
for iid, name, outer, inner in (("I57", "idiom_I57_dense_storage_order", "i", "j"), ("I58", "idiom_I58_dense_cross_order", "j", "i")):
    rows = {"kind": "var", "name": "rows", "from_size_of": "v0"}
    cols = {"kind": "var", "name": "cols"}
    loop(iid, name, {"syntax": "c_for", "lvl": "P1",
                     "induction": [IV(outer, init={"kind": "const", "value": 0}, bound=rows if outer == "i" else cols, updates=[{"delta": 1}])],
                     "accesses": [], "effects": [],
                     "loops": [{"syntax": "c_for", "lvl": "P1", "anchor": C.ancl(F, f"for (std::size_t {inner} = 0; {inner} < {'cols' if inner == 'j' else 'rows'}; ++{inner}) s += a[i * cols + j]", "for"),
                                "induction": [IV(inner, init={"kind": "const", "value": 0}, bound=cols if inner == "j" else rows,
                                                 updates=[{"delta": 1}])],
                                "accesses": [acc("v0", ix(("i", "var"), "j"))], "effects": [upd("s")]}]},
         [pv(name, "a", vec())])
n = "idiom_I59_erase_while_iterating"
loop("I59", n, {"syntax": "c_for", "lvl": "P1",
                "induction": [IV("it", "iterator", of="v0", init=start(), bound=end(),
                                 updates=[{"delta": "call", "from_call": 0, "conditional": True}, {"delta": 1, "conditional": True}])],
                "accesses": [acc("v0", ix("it"), syntax="deref")],
                "calls": [{"value": "v0", "name": "erase", "position": ix("it"), "result_to_ivar": "it"}],
                "exits": [], "effects": []}, [pv(n, "v", vec(const=False))])
n = "idiom_I60_insert_dup_index"
loop("I60", n, {"syntax": "c_for", "lvl": "P1",
                "induction": [IV("i", init=start(), bound=end(), updates=[{"delta": 1}, {"delta": 1, "conditional": True}])],
                "accesses": [acc("v0", ix("i")), acc("v0", ix("i"))],
                "calls": [{"value": "v0", "name": "insert", "position": ix("i", const=1), "args_from_elements": True}],
                "effects": []}, [pv(n, "v", vec(const=False))])
n = "idiom_I61_list_insert_stable"
loop("I61", n, {"syntax": "c_for", "lvl": "P1",
                "induction": [IV("it", "iterator", of="v0", init=start(), bound=end(), updates=[{"delta": 1}])],
                "accesses": [acc("v0", ix("it"), syntax="deref"), acc("v0", ix("it"), syntax="deref")],
                "calls": [{"value": "v0", "name": "insert", "position": ix("it"), "args_from_elements": True}],
                "effects": []}, [pv(n, "l", T("std::list<int>", "int", spelled="std::list<int>&"))])
n = "idiom_I62_mean_variance_twice"
call("I62", n, "size", [S("size", "method", receiver="v0")], [pv(n, "v", vec("double"))], R("bound", binding={
    "name": "n", "id": b(n, "n"), "reassigned": False, "uses": [{"kind": "operand"}, {"kind": "operand"}]}))
loop("I62", n, foreach(effects=[upd("m", vt="double")]), [pv(n, "v", vec("double"))], rec="b")
loop("I62", n, foreach(effects=[upd("s", rhs="elements", vt="double")]), [pv(n, "v", vec("double"))], rec="c")
n = "idiom_I63_len_bound_absorbed"
C.add("c-I63size", C.ancl(F, "std::size_t n = a.size();", "size"), "chain", {"stages": [S("size", "method", receiver="v0")]},
      fn=fn(n), values=[pv(n, "a", vec())], result=bound("n", b(n, "n"), [{"kind": "loop_bound", "site": "c-I63a"}]))
loop("I63", n, {"syntax": "c_for", "lvl": "P1",
                "induction": [IV("i", init=start(), bound=end(via_local="n"), updates=[{"delta": 1}])],
                "accesses": [acc("v0", ix("i"))], "effects": [upd("s")]}, [pv(n, "a", vec())])
n = "idiom_I64_cursor_loop_explicit"
loop("I64", n, {"syntax": "c_for", "lvl": "P1",
                "induction": [IV("it", "iterator", of="v0", init=start(), bound=end(), updates=[{"delta": 1}])],
                "accesses": [acc("v0", ix("it"), syntax="deref")], "effects": [upd("s")]}, [pv(n, "v", vec())])
n = "idiom_I65_c_string_sentinel"
loop("I65", n, {"syntax": "while", "lvl": "P1",
                "induction": [IV("p", "pointer", of="v0", init={"kind": "param"}, bound={"kind": "sentinel", "of": "v0"},
                                 updates=[{"delta": 1}])],
                "accesses": [acc("v0", ix("p"), syntax="deref")], "effects": [upd("n", rhs="const", vt="std::size_t")]},
     [pv(n, "p", T("const char*", "char", spelled="const char*"))], token="while")
n = "idiom_I66_subrange_sum_const_ends"
call("I66", n, "accumulate", [S("accumulate", q="std", args=[it("v0", "begin", "+", "literal", 1), it("v0", "end", "-", "literal", 1), lit(0)])],
     [pv(n, "v", vec())], R("returned"))
n = "idiom_I67_kth_character"
call("I67", n, "[", [S("[", "subscript", receiver="v0", args=[idx("v0", var=True)])],
     [pv(n, "s", T("std::string", "char", spelled="const std::string&"))], R("returned"))
n = "idiom_I68_insertion_sort"
loop("I68", n, {"syntax": "c_for", "lvl": "P1",
                "induction": [IV("i", init=start(off=1), bound=end(), updates=[{"delta": 1}])],
                "accesses": [acc("v0", ix("i")), acc("v0", ix("j"), "write")],
                "effects": [{"kind": "assign", "var": "key", "rhs": "element"}],
                "loops": [{"syntax": "while", "lvl": "P1", "anchor": C.anc(F, "I68.b", "while"),
                           "induction": [IV("j", init={"kind": "ivar", "ivar": "i", "offset": 0},
                                            bound={"kind": "start", "of": "v0", "offset": 1, "inclusive": True},
                                            updates=[{"delta": -1}])],
                           "condition_reads": ["element"],
                           "accesses": [acc("v0", ix("j", const=-1)), acc("v0", ix("j"), "write"), acc("v0", ix("j", const=-1))],
                           "exits": [{"kind": "condition", "depends": ["element"]}], "effects": []}]},
     [pv(n, "a", vec(const=False))])
n = "idiom_I69_pass_to_c_api"
call("I69", n, "data", [S("data", "method", receiver="v0")], [pv(n, "v", vec())],
     R("passed", callee={"name": "c_sum", "origin": "repo", "known_library": False}))
C.add("c-I69size", C.anc(F, "I69.a", "size"), "chain", {"stages": [S("size", "method", receiver="v0")]}, fn=fn(n),
      values=[pv(n, "v", vec())], result=R("arg_with_raw_view", site="c-I69a"))
n = "idiom_I70_collect_refs"
loop("I70", n, {"syntax": "range_for", "lvl": "P1", "iterates": "v0", "element": {"names": ["x"], "binding": "ref"},
                "calls": [{"value": "v1", "name": "push_back", "position": None, "args_from_elements": True, "element_ref": "kept",
                           "conditional": True}],
                "effects": [{"kind": "element_ref_escapes", "how": "collected"}]},
     [pv(n, "v", vec()), V("v1", "out", T("std::vector<const int*>", "const int*", via="declaration"), bid=b(n, "out"), decl="local")])
n = "idiom_I71_bitvector_count"
call("I71", n, "count", [S("count", q="std", args=rng() + [lit("true")])], [pv(n, "v", T("std::vector<bool>", "bool"))], R("returned"))
n = "idiom_I72_compare_substring_positions"
for rec, nth, other in (("a", 0, "b"), ("b", 1, "a")):
    call("I72", n, "find", [S("find", "method", receiver="v0", args=[lit('"ab"' if rec == "a" else '"cd"')])],
         [pv(n, "s", T("std::string", "char"))], R("compared_order", compared_with=f"c-I72{other}"), nth=nth, rec=rec)
n = "idiom_I73_string_contains_char"
call("I73", n, "find", [S("find", "method", receiver="v0", args=[var("c")])], [pv(n, "s", T("std::string", "char"))], R("absence_test"))
n = "idiom_I74_sorted_intersection"
call("I74", n, "set_intersection", [S("set_intersection", q="std::ranges", args=[val("v0"), val("v1"), A("inserter", name="std::back_inserter", value="v2")])],
     [pv(n, "a", vec()), pv(n, "b", vec(), vid="v1"), V("v2", "out", T("std::vector<int>", "int"), bid=b(n, "out"), decl="local")],
     R("discarded"))
n = "idiom_I75_parallel_map"
call("I75", n, "transform", [S("transform", q="std", args=[A("exec_policy", name="std::execution::par")] + rng() + [it("v1", "begin"), clo("other")])],
     [pv(n, "a", vec("double")), pv(n, "out", vec("double", const=False), vid="v1")], R("discarded"))
n = "idiom_I77_recursive_sum"
C.add("c-I77a", C.anc(F, "I77.a", "idiom_I77_recursive_sum", nth=0), "recursion",
      {"param": "v0", "params": ["v0", "v1"], "lvl": "P1", "calls": [{"derivation": {"kind": "drop_front", "k": 1}}], "base_case": "empty",
       "combine": {"shape": {"kind": "binop", "op": "+"}}},
      fn=fn(n), values=[pv(n, "s", T("std::span<const int>", "int"))], result=R("returned"))
C.add("c-I77empty", C.anc(F, "I77.a", "empty"), "chain", {"stages": [S("empty", "method", receiver="v0")]}, fn=fn(n),
      values=[pv(n, "s", T("std::span<const int>", "int"))], result=R("condition"))
C.add("c-I77front", C.anc(F, "I77.a", "front"), "chain", {"stages": [S("front", "method", receiver="v0")]}, fn=fn(n),
      values=[pv(n, "s", T("std::span<const int>", "int"))], result=R("operand"))
n = "idiom_I78_recursive_max_split"
C.add("c-I78a", C.anc(F, "I78.a", "idiom_I78_recursive_max_split"), "recursion",
      {"param": "v0", "lvl": "P1", "calls": [{"derivation": {"kind": "split_first", "at": "midpoint"}},
                                             {"derivation": {"kind": "split_second", "at": "midpoint"}}],
       "base_case": "size_le_1", "combine": {"shape": {"kind": "binop", "op": "max"}}},
      fn=fn(n), values=[pv(n, "s", T("std::span<const int>", "int"))], result=R("returned"))
C.add("c-I78max", C.anc(F, "I78.a", "max"), "chain", {"stages": [S("max", q="std", args=[var("l"), var("r")])]}, fn=fn(n),
      values=[V("v0", "idiom_I78_recursive_max_split(s.first(mid))", T("int"))], result=R("returned"))
n = "idiom_I79_broadcast_axpy_inplace"
call("I79", n, "transform", [S("transform", q="std::ranges", args=[val("v0"), val("v1"), it("v1", "begin"), clo("other", params=2)])],
     [pv(n, "x", vec("double")), pv(n, "y", vec("double", const=False), vid="v1")], R("discarded"))
n = "idiom_I80_broadcast_scalar_map"
C.add("c-I80bind", C.ancl(F, "auto r = v | std::views::transform([](int x) { return x + 1; });", "transform"), "chain",
      {"stages": [S("transform", "pipe", receiver="v0", q="std::views", args=[clo("other")])]}, fn=fn(n), values=[pv(n, "v", vec())],
      result=bound("r", b(n, "r"), [{"kind": "source_of", "site": "c-I80a"}]))
call("I80", n, "vector", [S("vector", "constructor", q="std", args=[it("v0", "begin"), it("v0", "end")])],
     [V("v0", "r", bid=b(n, "r"), decl="local", init={"kind": "site_result", "site": "c-I80bind"})],
     R("returned", into=T("std::vector<int>", "int", via="compiler", lvl="F")))
n = "idiom_I81_skip_absent_sum"
C.add("c-I81bind", C.ancl(F, "std::views::transform([](const std::optional<int>& o) { return *o; });", "transform"), "chain",
      {"stages": [S("filter", "pipe", receiver="v0", q="std::views", args=[clo("has_value")]),
                  S("transform", "pipe", receiver="stage:0", q="std::views", args=[clo("deref")],
                    result_type=T("std::ranges::transform_view<...>", "int", via="compiler", lvl="F"))]}, fn=fn(n),
      values=[pv(n, "v", vec("std::optional<int>"))], result=bound("r", b(n, "r"), [{"kind": "source_of", "site": "c-I81a"}]))
call("I81", n, "fold_left", [S("fold_left", q="std::ranges", args=[val("v0"), lit(0), fnarg("std::plus<>")])],
     [V("v0", "r", bid=b(n, "r"), decl="local", init={"kind": "site_result", "site": "c-I81bind"}, types=[T("int", via="compiler", lvl="F")])],
     R("returned"))
# traps
n = "idiom_I83_heterogeneous_tuple_trap"
C.add("c-I83", C.ancl(F, "NOSITE I83", "apply"), "chain", {"stages": [S("apply", q="std", args=[clo("other"), val("v0")])]},
      fn=fn(n), values=[V("v0", "std::tuple{1, 2.0, 3}", T("std::tuple<int, double, int>", via="constructor"))], result=R("returned"))
n = "idiom_I85_option_map_trap"
C.add("c-I85", C.ancl(F, "NOSITE I85", "transform"), "chain", {"stages": [S("transform", "method", receiver="v0", args=[clo("other")])]},
      fn=fn(n), values=[V("v0", "o", T("std::optional<int>", "int"), bid=b(n, "o"))], result=R("returned"))
n = "idiom_I86_keyed_lookup_trap"
C.add("c-I86", C.ancl(F, "NOSITE I86", "find"), "chain", {"stages": [S("find", "method", receiver="v0", args=[var("k")])]},
      fn=fn(n), values=[V("v0", "m", T("std::map<int, int>", "std::pair<const int, int>"), bid=b(n, "m"))],
      result=bound("it", b(n, "it"), [{"kind": "deref_after_end_test"}]))
n = "idiom_I87_find_in_hashmap"
call("I87", n, "find_if", [S("find_if", q="std::ranges", args=[val("v0"), clo()])],
     [pv(n, "m", T("std::unordered_map<int, int>", "std::pair<const int, int>"))],
     bound("it", b(n, "it"), [{"kind": "deref_after_end_test"}]))
n = "idiom_I88_hashmap_values_sum_loop"
loop("I88", n, foreach(effects=[upd("s")], binding="destructure"), [pv(n, "m", T("std::unordered_map<int, int>", "std::pair<const int, int>"))])
n = "idiom_I89_sorted_map_keys"
C.add("c-I89bind", C.ancl(F, "auto ks = m | std::views::keys;", "keys"), "chain",
      {"stages": [S("keys", "pipe", receiver="v0", q="std::views")]}, fn=fn(n),
      values=[pv(n, "m", T("std::map<int, int>", "std::pair<const int, int>"))],
      result=bound("ks", b(n, "ks"), [{"kind": "source_of", "site": "c-I89a"}]))
call("I89", n, "vector", [S("vector", "constructor", q="std", args=[it("v0", "begin"), it("v0", "end")])],
     [V("v0", "ks", bid=b(n, "ks"), decl="local", init={"kind": "site_result", "site": "c-I89bind"})],
     R("returned", into=T("std::vector<int>", "int", via="compiler", lvl="F")))
n = "idiom_I90_list_sum"
call("I90", n, "accumulate", [S("accumulate", q="std", args=rng() + [lit(0)])], [pv(n, "l", T("std::list<int>", "int"))], R("returned"))
n = "idiom_I91_io_count_nonempty"
loop("I91", n, {"syntax": "while", "lvl": "P1", "condition_reads": ["traversal"],
                "induction": [IV("line", "state", of="v0", init=start(), bound=end(), updates=[{"delta": 1}])],
                "accesses": [], "effects": [upd("n", rhs="const", vt="std::size_t", cond=True)]},
     [pv(n, "in", T("std::istream", spelled="std::istream&"))], token="while")
n = "idiom_I92_macro_argument_all"
call("I92", n, "all_of", [S("all_of", q="std::ranges", args=[val("v0"), clo()])], [pv(n, "v", vec())], R("condition"),
     ctx={"macro": {"role": "argument", "name": "assert", "defined_in_repo": False}, "lvl": "P1"})
C.add("c-I93a", C.anc(F, "I93.a", "for"), "loop",
      foreach(effects=[upd("acc", rhs="element", vt=None)]) | {"effects": [{"kind": "update", "var": "acc", "op": "+", "rhs": "element"}]},
      fn={"id": "cpp:SUM_ALL", "name": "SUM_ALL", "kind": "macro", "macro_name": "SUM_ALL", "lvl": "P1"},
      values=[V("v0", "(v)")], ctx={"macro": {"role": "body", "name": "SUM_ALL", "defined_in_repo": True}, "lvl": "P1"})
C.add("c-I94a", C.anc(F, "I94.a", "for"), "loop", foreach(effects=[upd("s")]),
      fn=FN("cpp:gsum", "gsum", generic=[{"name": "R", "constraint": "std::ranges::random_access_range R", "kind": "type"}]),
      values=[V("v0", "r", T("R", gp="R", spelled="R&&", lvl="P1"), bid="cpp:gsum#r")],
      inst=[{"type_args": ["const std::vector<int>&"], "at": C.anc(F, "I94.i", "gsum"),
             "values": [{"vid": "v0", "types": [T("std::vector<int>", "int", via="compiler", lvl="F")]}], "lvl": "F"}])
n = "idiom_I95_generic_unconstrained_index"
G95 = fn(n, generic=[{"name": "C", "constraint": "unconstrained", "kind": "type"}])
C.add("c-I95a", C.anc(F, "I95.a", "["), "chain", {"stages": [S("[", "subscript", receiver="v0", args=[idx("v0", var=True)])]},
      fn=G95, values=[V("v0", "c", T("C", gp="C", spelled="const C&", lvl="P1"), bid=b(n, "c"))], result=R("returned"))
C.add("c-I95size", C.anc(F, "I95.a", "size"), "chain", {"stages": [S("size", "method", receiver="v0")]},
      fn=G95, values=[V("v0", "c", T("C", gp="C", spelled="const C&", lvl="P1"), bid=b(n, "c"))], result=R("index_expr", site="c-I95a"))
n = "idiom_I96_uninstantiated_sort"
C.add("c-I96a", C.anc(F, "I96.a", "sort"), "chain", {"stages": [S("sort", q="std", args=rng())]},
      fn=fn(n, generic=[{"name": "T", "constraint": "unconstrained", "kind": "type"}]),
      values=[V("v0", "xs", T("T", gp="T", spelled="T&", lvl="P1"), bid=b(n, "xs"))], result=R("discarded"))
n = "idiom_I101_index_write_single"
call("I101", n, "[", [S("[", "subscript", receiver="v0", args=[idx("v0", var=True)])], [pv(n, "v", vec(const=False))],
     R("assignment_target"))
n = "idiom_I102_swap_two"
call("I102", n, "swap", [S("swap", q="std", args=[idx("v0", var=True), idx("v0", var=True)])], [pv(n, "v", vec(const=False))],
     R("discarded"))
n = "idiom_I103_slice_variable_sum"
call("I103", n, "accumulate", [S("accumulate", q="std", args=[it("v0", "begin", "+", "variable"), it("v0", "begin", "+", "variable"), lit(0)])],
     [pv(n, "v", vec())], R("returned"))
n = "idiom_I104_back_access"
call("I104", n, "back", [S("back", "method", receiver="v0")], [pv(n, "v", vec())], R("returned"))
n = "idiom_I105_prealloc_then_fill"
call("I105", n, "size", [S("size", "method", receiver="v0")], [pv(n, "a", vec("double"))], R("collected_into"))
loop("I105", n, {"syntax": "c_for", "lvl": "P1", "induction": [IV("i", init=start(), bound=end(), updates=[{"delta": 1}])],
                 "accesses": [acc("v1", ix("i"), "write"), acc("v0", ix("i"))], "effects": []},
     [pv(n, "a", vec("double")), V("v1", "out", T("std::vector<double>", "double"), bid=b(n, "out"), decl="local")], rec="b")
C.add("c-I105size2", C.anc(F, "I105.b", "size"), "chain", {"stages": [S("size", "method", receiver="v0")]}, fn=fn(n),
      values=[pv(n, "a", vec("double"))], result=R("loop_bound", site="c-I105b"))
n = "idiom_I106_pop_back"
call("I106", n, "pop_back", [S("pop_back", "method", receiver="v0")], [pv(n, "v", vec(const=False))], R("discarded"))
n = "idiom_I107_push_back"
call("I107", n, "push_back", [S("push_back", "method", receiver="v0", args=[var("x")])], [pv(n, "v", vec(const=False)),
                                                                                         V("v1", "x", T("int"), bid=b(n, "x"))],
     R("discarded"))
n = "idiom_I109_nested_pairs_loop"
loop("I109", n, {"syntax": "c_for", "lvl": "P1", "induction": [IV("i", init=start(), bound=end(), updates=[{"delta": 1}])],
                 "accesses": [], "effects": [],
                 "loops": [{"syntax": "c_for", "lvl": "P1", "anchor": C.anc(F, "I109.b", "for"),
                            "induction": [IV("j", init={"kind": "ivar", "ivar": "i", "offset": 1}, bound=end(), updates=[{"delta": 1}])],
                            "accesses": [acc("v0", ix("i")), acc("v0", ix("j"))],
                            "effects": [upd("n", rhs="const", vt="long", cond=True)]}]},
     [pv(n, "a", vec())])
n = "idiom_I110_is_empty_check"
call("I110", n, "empty", [S("empty", "method", receiver="v0")], [pv(n, "v", vec())], R("condition"))

# size queries in loop headers (candidates a front end reports; absorbed by R-UNIT-5)
for iid, rec, var_, vt in (("I48", "a", "a", "int"), ("I49", "a", "a", "int"), ("I50", "a", "a", "int"), ("I53", "a", "a", "int"),
                           ("I55", "a", "a", "int"), ("I56", "a", "m", "std::vector<int>"), ("I60", "a", "v", "int"),
                           ("I68", "a", "a", "int"), ("I109", "a", "a", "int"), ("I109", "b", "a", "int")):
    lid = f"c-{iid}a"
    fname = [x for x in C.facts if x.get("id") == lid][0]["function"]["name"]
    C.add(f"c-{iid}{rec}size", C.anc(F, f"{iid}.{rec}", "size"), "chain", {"stages": [S("size", "method", receiver="v0")]},
          fn=fn(fname), values=[pv(fname, var_, vec(vt))], result=R("loop_bound", site=lid))

# context idioms
for f, iid in (("test/test_idioms.cpp", "I97"), ("third_party/vendored.cpp", "I98"), ("gen/generated_sum.cpp", "I99"),
               ("header_site.h", "I100")):
    name = {"I97": "idiom_I97_test_code_site", "I98": "idiom_I98_vendored_site", "I99": "idiom_I99_generated_site",
            "I100": "idiom_I100_header_dedup"}[iid]
    C.add(f"c-{iid}a", C.anc(f, f"{iid}.a", "for"), "loop", foreach(effects=[upd("s")]), fn=fn(name), values=[pv(name, "v", vec())])


# ======================================================================== spec v2 idioms (I111-I207), IR 2 facts
def sv(name, var_, t, vid, decl="local", **kw):
    return V(vid, var_, t, bid=b(name, var_), decl=decl, **kw)


def lv(name, var_, t, vid="v1", **kw):
    return sv(name, var_, t, vid, **kw)


INT = T("int")
SZ = T("std::size_t")
n = "idiom_I111_bound_equals_creation_length"
loop("I111", n, {"syntax": "c_for", "lvl": "P1",
                 "induction": [IV("i", init=start(), bound={"kind": "var", "name": "n", "tokens": "n"}, updates=[{"delta": 1}])],
                 "accesses": [acc("v0", ix("i"))], "effects": [upd("s", vt="long")]},
     [sv(n, "a", T("std::vector<int>", "int"), "v0", init={"kind": "sized", "length": {"tokens": "n"}, "lvl": "P1"})])
n = "idiom_I112_bound_unrelated_prefix"
loop("I112", n, {"syntax": "c_for", "lvl": "P1",
                 "induction": [IV("i", init=start(), bound={"kind": "var", "name": "n", "tokens": "n"}, updates=[{"delta": 1}])],
                 "accesses": [acc("v0", ix("i"))], "effects": [upd("s", vt="double")]},
     [pv(n, "p", T("const double*", "double", spelled="const double*"))])
n = "idiom_I113_slice_local_multi"
SPAN = T("std::span<const int>", "int")
call("I113", n, "subspan", [S("span", "constructor", args=[val("v0")], q="std", spelled="std::span<const int>", origin=None),
                            S("subspan", "method", receiver="stage:0", args=[var("lo"), var("hi")])],
     [pv(n, "v", vec())], bound("s", b(n, "s"), [{"kind": "source_of", "site": "c-I113b"}, {"kind": "source_of", "site": "c-I113c"}]))
loop("I113", n, foreach(effects=[upd("t")]), [sv(n, "s", SPAN, "v0", init={"kind": "site_result", "site": "c-I113a", "lvl": "P1"})],
     rec="b")
call("I113", n, "size", [S("size", "method", receiver="v0")],
     [sv(n, "s", SPAN, "v0", init={"kind": "site_result", "site": "c-I113a", "lvl": "P1"})], R("operand"), rec="c")
n = "idiom_I114_slice_passed_unknown"
call("I114", n, "subspan", [S("span", "constructor", args=[val("v0")], q="std", spelled="std::span<const int>", origin=None),
                            S("subspan", "method", receiver="stage:0", args=[var("k")])],
     [pv(n, "v", vec())], R("passed", callee={"name": "consume_span", "origin": "repo", "known_library": False}))
n = "idiom_I115_whole_range_view_trap"
C.add("c-I115", C.ancl(F, "NOSITE I115", "span", nth=1), "chain",
      {"stages": [S("span", "constructor", args=[val("v0")], q="std", spelled="std::span<const int>", origin=None)]},
      fn=fn(n), values=[pv(n, "v", vec())], result=R("passed", callee={"name": "consume_span", "origin": "repo"}))
n = "idiom_I116_const_bounds_slice_sum"
call("I116", n, "accumulate", [S("accumulate", q="std", args=[it("v0", "begin", "+", "literal", 2), it("v0", "begin", "+", "literal", 5),
                                                             lit(0)])], [pv(n, "v", vec())], R("returned"))
n = "idiom_I117_raw_view_iso_c"
call("I117", n, "c_str", [S("c_str", "method", receiver="v0")], [pv(n, "s", T("std::string", "char", spelled="const std::string&"))],
     R("passed", callee={"name": "std::strlen", "origin": "std", "known_library": True}))
n = "idiom_I119_string_concat_two"
STR = T("std::string", "char", spelled="const std::string&")
call("I119", n, "+", [S("+", "operator", receiver="v0", args=[val("v1")])], [pv(n, "a", STR), pv(n, "b", STR, vid="v1")], R("returned"))
n = "idiom_I120_string_concat_literal"
call("I120", n, "+", [S("+", "operator", receiver="v0", args=[A("literal", literal='".txt"', literal_kind="string")])],
     [pv(n, "s", STR)], R("returned"))
n = "idiom_I121_string_append_seq"
call("I121", n, "+=", [S("+=", "operator", receiver="v0", args=[val("v1")])],
     [pv(n, "s", T("std::string", "char", spelled="std::string&")), pv(n, "t", STR, vid="v1")], R("discarded"))
n = "idiom_I122_string_decode_ctor"
call("I122", n, "string", [S("string", "constructor", q="std", args=rng(), spelled="std::string")], [pv(n, "bytes", vec("char"))],
     R("returned", into=T("std::string", "char", via="constructor", lvl="P1")))
n = "idiom_I123_string_conversion_trap"
C.add("c-I123", C.ancl(F, "NOSITE I123", "string"), "chain",
      {"stages": [S("string", "constructor", q="std", args=[val("v0")], spelled="std::string")]}, fn=fn(n),
      values=[pv(n, "sv", T("std::string_view", "char"))], result=R("returned"))
n = "idiom_I128_retraversal_branches"
call("I128", n, "find", [S("find", q="std", args=rng() + [var("x")])], [pv(n, "a", vec())], R("absence_test"))
call("I128", n, "any_of", [S("any_of", q="std", args=rng() + [clo()])], [pv(n, "a", vec())], R("returned"), rec="b")
n = "idiom_I129_nested_rerun_other_source"
C.add("c-I129a", C.anc(F, "I129.a", "for"), "loop",
      foreach("v0", effects=[], body_sites=["c-I129b"]), fn=fn(n), values=[pv(n, "a", vec())])
C.add("c-I129b", C.anc(F, "I129.b", "for"), "loop",
      foreach("v0", effects=[upd("n", rhs="const", vt="long", cond=True)]), fn=fn(n), values=[pv(n, "b", vec())])
n = "idiom_I130_continued_cursor"
loop("I130", n, {"syntax": "while", "lvl": "P1", "condition_reads": ["element"],
                 "induction": [IV("it", "iterator", of="v0", init=start(), bound=end(), updates=[{"delta": 1}])],
                 "accesses": [acc("v0", ix("it"), syntax="deref")], "effects": [],
                 "exits": [{"kind": "condition", "depends": ["element"]}]}, [pv(n, "v", vec())], token="while")
loop("I130", n, {"syntax": "c_for", "lvl": "P1",
                 "induction": [IV("it", "iterator", of="v0", init={"kind": "var"}, bound=end(), updates=[{"delta": 1}])
                               | {"continues": {"site": "c-I130a", "copied": False, "compared_other": False, "revisited": False}}],
                 "accesses": [acc("v0", ix("it"), syntax="deref")], "effects": [upd("s")]}, [pv(n, "v", vec())], rec="b")
n = "idiom_I131_secondary_cursor_compaction"
loop("I131", n, {"syntax": "c_for", "lvl": "P1",
                 "induction": [IV("i", init=start(), bound=end(), updates=[{"delta": 1}]),
                               IV("k", init={"kind": "start", "of": "v1", "offset": 0}, bound={"kind": "none"},
                                  updates=[{"delta": 1, "conditional": True}]) | {"secondary": True}],
                 "accesses": [acc("v0", ix("i")), acc("v1", ix("k"), mode="write")], "effects": []},
     [pv(n, "a", vec()), pv(n, "out", vec(const=False), vid="v1")])
n = "idiom_I132_foreach_var_index"
loop("I132", n, foreach("v1", effects=[upd("s")], accesses=[acc("v0", {"indirect": True})]),
     [pv(n, "a", vec()), pv(n, "idxs", vec("std::size_t"), vid="v1")])
n = "idiom_I133_derived_local_index"
loop("I133", n, {"syntax": "c_for", "lvl": "P1",
                 "induction": [IV("r", init=start(), bound={"kind": "var", "name": "rows", "from_size_of": "v0"}, updates=[{"delta": 1}])],
                 "loops": [{"syntax": "c_for", "anchor": C.ancl(F, "for (std::size_t c = 0; c < cols", "for"), "lvl": "P1",
                            "induction": [IV("c", init=start(), bound={"kind": "var", "name": "cols"}, updates=[{"delta": 1}])],
                            "accesses": [acc("v0", ix(("r", "var"), "c"))], "effects": [upd("s")]}], "effects": []},
     [pv(n, "a", vec())])
n = "idiom_I134_header_subscript_outer"
ROW = V("v1", "m[i]", T("std::vector<int>", "int"), derived={"from": "v0", "how": "index", "index": ix("i")})
C.add("c-I134a", C.anc(F, "I134.a", "for"), "loop",
      {"syntax": "c_for", "lvl": "P1", "induction": [IV("i", init=start(), bound=end(), updates=[{"delta": 1}])],
       "accesses": [acc("v0", ix("i"))], "effects": [], "body_sites": ["c-I134b"]},
      fn=fn(n), values=[pv(n, "m", vec("std::vector<int>")), ROW])
C.add("c-I134b", C.anc(F, "I134.b", "for"), "loop", foreach("v1", effects=[upd("s")]), fn=fn(n),
      values=[pv(n, "m", vec("std::vector<int>")), ROW])
n = "idiom_I135_bounds_check_guard"
call("I135", n, "[", [S("[", "subscript", receiver="v0", args=[A("index", index={"var": True, "k": "variable"})], origin=None)],
     [pv(n, "a", vec())], R("returned"))
C.add("c-I135size", C.anc(F, "I135.a", "size"), "chain", {"stages": [S("size", "method", receiver="v0")]}, fn=fn(n),
      values=[pv(n, "a", vec())], result=R("guard", site="c-I135a"))
n = "idiom_I136_erase_remove_two_statements"
C.add("c-I136rm", C.ancl(F, "auto it = std::remove_if(v.begin()", "remove_if"), "chain",
      {"stages": [S("remove_if", q="std", args=rng() + [clo()])]}, fn=fn(n), values=[pv(n, "v", vec(const=False))],
      result=bound("it", b(n, "it"), [{"kind": "position_arg", "site": "c-I136a"}]))
call("I136", n, "erase", [S("erase", "method", receiver="v0", args=[A("position", site="c-I136rm", value="it"), it("v0", "end")])],
     [pv(n, "v", vec(const=False))], R("discarded"))
n = "idiom_I137_resize_vec"
call("I137", n, "resize", [S("resize", "method", receiver="v0", args=[var("n")])], [pv(n, "v", vec(const=False))], R("discarded"))
n = "idiom_I138_find_first_of_set"
call("I138", n, "find_first_of", [S("find_first_of", "method", receiver="v0", args=[A("literal", literal='" \\t"', literal_kind="string",
                                                                                     charset=True)])],
     [pv(n, "s", STR)], R("returned"))
n = "idiom_I139_generic_element_only"
loop("I139", n, foreach(effects=[upd("n", rhs="const", vt="std::size_t")], binding="ref"),
     [pv(n, "v", T("std::vector<T>", "T", spelled="const std::vector<T>&"))])
n = "idiom_I141_reference_element_field_write"
loop("I141", n, foreach(effects=[{"kind": "other", "text": "w->alpha = 0"}], accesses=[{"value": "v0", "mode": "write", "syntax": "element",
                                                                                     "through": "field"}]),
     [pv(n, "ws", T("std::vector<Obj*>", "Obj*", spelled="const std::vector<Obj*>&") | {"element_is_reference": True})])
n = "idiom_I142_assert_in_loop"
loop("I142", n, foreach(effects=[upd("s")], exits=[{"kind": "assert", "depends": ["element"]}]), [pv(n, "v", vec())])
n = "idiom_I143_throwing_check_in_loop"
loop("I143", n, foreach(effects=[upd("s")], exits=[{"kind": "throw", "depends": ["element"]}]), [pv(n, "v", vec())])
n = "idiom_I144_infinite_source_loop"
C.add("c-I144a", C.anc(F, "I144.a", "for"), "loop",
      {"syntax": "range_for", "lvl": "P1", "header": {"stages": [S("iota", q="std::views", args=[lit("0L")],
                                                                 result_type=T("std::ranges::iota_view<long, std::unreachable_sentinel_t>",
                                                                               "long", via="library_return"))]},
       "iterates": "stage:0", "element": {"names": ["n"], "binding": "value"},
       "calls": [{"value": "v0", "name": "push_back", "args_from_elements": True}], "effects": []},
      fn=fn(n), values=[pv(n, "log", vec("long", const=False))])
n = "idiom_I146_counting_foreach_trap"
C.add("c-I146", C.ancl(F, "NOSITE I146", "for_each"), "chain",
      {"stages": [S("iota", q="std::views", args=[lit(0), lit(3)],
                    result_type=T("std::ranges::iota_view<int, int>", "int", via="library_return")),
                  S("for_each", q="std::ranges", args=[stg(0), clo("other")])]}, fn=fn(n), result=R("discarded"))
n = "idiom_I147_repo_wrapper_call_trap"
C.add("c-I147", C.ancl(F, "NOSITE I147", "contains"), "chain",
      {"stages": [S("contains", args=[val("v0"), var("x")], origin="repo") | {"decl": {"qualified": "contains", "origin": "repo",
                                                                                       "path": F, "line": 795, "lvl": "P1"}}]},
      fn=fn(n), values=[pv(n, "v", vec())], result=R("returned"))
n = "idiom_I148_user_method_trap"
C.add("c-I148", C.ancl(F, "NOSITE I148", "size"), "chain",
      {"stages": [S("size", "method", receiver="v0", origin="repo") | {"decl": {"qualified": "Counter::size", "origin": "repo",
                                                                               "path": F, "line": 805, "lvl": "P1"}}]},
      fn=fn(n), values=[pv(n, "c", T("Counter", spelled="const Counter&") | {"origin": "repo", "defines": []})],
      result=R("returned"))
n = "idiom_I150_first_element"
call("I150", n, "[", [S("[", "subscript", receiver="v0", args=[A("index", index={"terms": [], "const": 0})], origin=None)],
     [pv(n, "v", vec())], R("returned"))
n = "idiom_I151_const_index_named"
call("I151", n, "[", [S("[", "subscript", receiver="v0", args=[A("index", index={"var": True, "constant": True, "names": ["CENTER"]})],
                        origin=None)], [pv(n, "v", vec())], R("returned"))
n = "idiom_I156_fixed_pair_record"
ARR2 = T("std::array<int, 2>", "int") | {"extent": 2}
call("I156", n, "[", [S("[", "subscript", receiver="v0", args=[A("index", index={"terms": [], "const": 0})], origin=None)],
     [sv(n, "sp", ARR2, "v0", init={"kind": "literal"})], R("bound"))
call("I156", n, "[", [S("[", "subscript", receiver="v0", args=[A("index", index={"terms": [], "const": 1})], origin=None)],
     [sv(n, "sp", ARR2, "v0", init={"kind": "literal"})], R("bound"), rec="b")
n = "idiom_I158_generic_method_undetermined"
call("I158", n, "push_back", [S("push_back", "method", receiver="v0", args=[lit(1)], origin=None)],
     [pv(n, "t", T("T", spelled="T&", gp="T", lvl="P1"))], R("discarded"))
C.facts[-1]["function"]["generic_params"] = [{"name": "T", "constraint": "unconstrained", "kind": "type"}]
n = "idiom_I159_repo_type_positional_subscript"
call("I159", n, "[", [S("[", "subscript", receiver="v0", args=[A("index", index={"var": True})], origin=None)
                      | {"decl": {"qualified": "Ring::operator[]", "origin": "repo", "kind": "subscript", "lvl": "P1"}}],
     [pv(n, "r", T("Ring", spelled="const Ring&") | {"origin": "repo", "defines": ["int_subscript"]})], R("returned"))
n = "idiom_I160_straight_line_cursor"
for rec in ("a", "b"):
    call("I160", n, "*", [S("*", "operator", receiver="v0", args=[A("index", index={"terms": [], "const": 0 if rec == "a" else 1,
                                                                                   "k": "literal"})], origin=None)],
         [pv(n, "v", vec())], R("bound"), rec=rec)
n = "idiom_I161_back_via_prev_end"
call("I161", n, "*", [S("*", "operator", receiver="v0", args=[A("index", index={"terms": [], "const": -1, "base": "end"})], origin=None)],
     [pv(n, "v", vec())], R("returned"))
n = "idiom_I163_slice_assign_dest"
call("I163", n, "copy", [S("copy", q="std", args=rng("v1") + [it("v0", "begin", "+", "literal", 2)])],
     [pv(n, "v", vec(const=False)), pv(n, "x", vec(), vid="v1")], R("discarded"))
n = "idiom_I164_merge_maps"
call("I164", n, "insert", [S("insert", "method", receiver="v0", args=rng("v1"))],
     [pv(n, "m1", T("std::unordered_map<int, int>")), pv(n, "m2", T("std::unordered_map<int, int>"), vid="v1")], R("discarded"))
n = "idiom_I165_size_compare_zero"
call("I165", n, "size", [S("size", "method", receiver="v0")], [pv(n, "v", vec())], R("operand", zero_test=True))
n = "is_prefix"
C.add("c-I169a", C.anc(F, "I169.a", "is_prefix"), "recursion",
      {"param": "v0", "params": ["v0", "v1"], "lvl": "P1", "calls": [{"derivation": {"kind": "drop_front", "k": 1}}], "base_case": "empty",
       "combine": {"shape": {"kind": "other"}}, "exits": [{"kind": "return", "depends": ["element"], "returns": "const"}]},
      fn=fn(n), values=[pv(n, "p", SPAN), pv(n, "s", SPAN, vid="v1")], result=R("returned"))
n = "idiom_I170_worklist_loop"
loop("I170", n, {"syntax": "while", "lvl": "P1", "condition_tests_empty": "v0", "condition_reads": ["traversal"],
                 "induction": [IV("st", "state", of="v0")],
                 "calls": [{"value": "v0", "name": "back"}, {"value": "v0", "name": "pop_back"},
                           {"value": "v0", "name": "push_back", "args_from_elements": True, "conditional": True}],
                 "effects": [upd("n", rhs="const")]}, [pv(n, "st", vec(const=False))], token="while")
n = "idiom_I171_descending_interior_start"
loop("I171", n, {"syntax": "c_for", "lvl": "P1",
                 "induction": [IV("i", init={"kind": "param"}, bound={"kind": "start", "of": "v0", "offset": 0, "inclusive": True},
                                  updates=[{"delta": -1}])],
                 "accesses": [acc("v0", ix("i"))], "calls": [{"value": "v1", "name": "push_back", "args_from_elements": True}],
                 "effects": []}, [pv(n, "a", vec()), pv(n, "out", vec(const=False), vid="v1")])
n = "idiom_I172_modulo_wrap_neighbour"
loop("I172", n, {"syntax": "c_for", "lvl": "P1",
                 "induction": [IV("i", init=start(), bound=end(via_local="n"), updates=[{"delta": 1}])],
                 "accesses": [acc("v0", ix("i")), acc("v0", {"unknown": True, "x_modulo": True})], "effects": [upd("s", rhs="elements", vt="long")]},
     [pv(n, "a", vec())])
n = "idiom_I173_reversed_lockstep"
loop("I173", n, {"syntax": "c_for", "lvl": "P1",
                 "induction": [IV("i", init=end(), bound={"kind": "start", "of": "v0", "offset": 0, "inclusive": True},
                                  updates=[{"delta": -1}])],
                 "accesses": [acc("v0", ix("i", const=-1)), acc("v1", ix("i", const=-1))],
                 "calls": [{"value": "v2", "name": "push_back", "args_from_elements": True}], "effects": []},
     [pv(n, "a", vec()), pv(n, "b", vec(), vid="v1"), pv(n, "out", vec(const=False), vid="v2")])
n = "idiom_I174_stream_sink_copy"
call("I174", n, "copy", [S("copy", q="std", args=rng() + [A("inserter", name="std::ostream_iterator", value="v1")])],
     [pv(n, "v", vec()), pv(n, "os", T("std::ostream", spelled="std::ostream&"), vid="v1")], R("discarded"))
n = "idiom_I175_escaping_loop_position"
loop("I175", n, {"syntax": "c_for", "lvl": "P1", "induction": [IV("i", init=start(), bound=end(), updates=[{"delta": 1}])],
                 "accesses": [], "effects": [{"kind": "call", "callee": "use_at", "origin": "repo", "args_from_elements": False}],
                 "calls": [{"value": "v0", "name": "use_at", "position": ix("i"), "syntax": "call"}]},
     [pv(n, "v", vec())])
n = "idiom_I176_conditional_compilation"
for rec in ("a", "b"):
    loop("I176", n, foreach(effects=[upd("s")]), [pv(n, "v", vec())], rec=rec,
         ctx={"conditional": True, "lvl": "P0"})
n = "idiom_I181_key_range_erase_trap"
C.add("c-I181", C.ancl(F, "NOSITE I181", "erase"), "chain",
      {"stages": [S("erase", "method", receiver="v0", args=[A("position", value="r"), A("position", value="r")])]}, fn=fn(n),
      values=[pv(n, "m", T("std::multimap<int, int>", spelled="std::multimap<int, int>&"))], result=R("discarded"))
n = "idiom_I182_substring_copy"
call("I182", n, "substr", [S("substr", "method", receiver="v0", args=[var("pos"), var("n")])], [pv(n, "s", STR)], R("returned"))
n = "idiom_I183_destructure_pair"
C.add("c-I183a", C.anc(F, "I183.a", "arr"), "chain",
      {"stages": [S("=", "pattern", receiver="v0", args=[A("index", index={"terms": [], "const": 0, "k": "literal"})], origin=None)
                  | {"arity": 2}]}, fn=fn(n), values=[pv(n, "arr", T("std::array<int, 2>", "int") | {"extent": 2})], result=R("bound"))
n = "idiom_I185_shift_left_in_place"
loop("I185", n, {"syntax": "c_for", "lvl": "P1", "induction": [IV("i", init=start(), bound=end(off=-1), updates=[{"delta": 1}])],
                 "accesses": [acc("v0", ix("i"), mode="write"), acc("v0", ix("i", const=1))], "effects": []},
     [pv(n, "a", vec(const=False))])
n = "idiom_I189_sorted_difference"
call("I189", n, "set_difference", [S("set_difference", q="std", args=rng() + rng("v1") + [A("inserter", name="std::back_inserter", value="v2")])],
     [pv(n, "a", vec()), pv(n, "b", vec(), vid="v1"), sv(n, "out", T("std::vector<int>", "int"), "v2")], R("discarded"))
n = "idiom_I197_size_local_two_reads"
for rec, c_ in (("a", -1), ("b", -2)):
    call("I197", n, "[", [S("[", "subscript", receiver="v0", args=[A("index", index={"terms": [], "const": c_, "base": "end"})], origin=None)],
         [pv(n, "v", vec())], R("operand"), rec=rec, nth=0 if rec == "a" else 1)
C.add("c-I197size", C.ancl(F, "auto n = v.size();", "size"), "chain", {"stages": [S("size", "method", receiver="v0")]}, fn=fn(n),
      values=[pv(n, "v", vec())], result=bound("n", b(n, "n"), [{"kind": "index_expr", "site": "c-I197a"},
                                                               {"kind": "index_expr", "site": "c-I197b"}]))
n = "idiom_I198_last_element_test_in_loop"
loop("I198", n, {"syntax": "c_for", "lvl": "P1", "induction": [IV("i", init=start(), bound=end(), updates=[{"delta": 1}])],
                 "accesses": [acc("v0", ix("i"))], "calls": [{"value": "v1", "name": "push_back", "args_from_elements": True}],
                 "effects": []}, [pv(n, "a", vec()), pv(n, "out", vec(const=False), vid="v1")])
C.add("c-I198size", C.anc(F, "I198.a", "size", nth=1), "chain", {"stages": [S("size", "method", receiver="v0")]}, fn=fn(n),
      values=[pv(n, "a", vec())], result=R("last_element_test", site="c-I198a"))
n = "idiom_I200_regex_search"
call("I200", n, "regex_search", [S("regex_search", q="std", args=[val("v0"), A("literal", literal='"[0-9]+"', literal_kind="regex")])],
     [pv(n, "s", STR)], R("returned"))
for f, iid, nm in (("Examples/example_sum.cpp", "I177", "idiom_I177_example_dir_capitalised"),
                   ("cython/cython_module.cpp", "I178", "idiom_I178_cython_generated"),
                   ("zfp-0.5.5/zfp_sum.cpp", "I179", "idiom_I179_versioned_vendor_dir")):
    C.add(f"c-{iid}a", C.anc(f, f"{iid}.a", "for"), "loop", foreach(effects=[upd("s")]), fn=fn(nm), values=[pv(nm, "v", vec())])
    C.file_fact(f)

for f in ("idioms.cpp", "test/test_idioms.cpp", "third_party/vendored.cpp", "gen/generated_sum.cpp", "tu_a.cpp", "tu_b.cpp"):
    C.file_fact(f)
C.file_fact("header_site.h", included_by=["tu_a.cpp", "tu_b.cpp"])

if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cpp.facts.jsonl")
    C.write(out)
    print("wrote", out, len(C.facts), "facts")
