"""Ideal level-F facts for spec/conformance/rust, as a perfect Rust front end would emit them.
Run: python3 rust_facts.py  -> rust.facts.jsonl (beside this file)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from facts_lib import (Corpus, T, V, FN, S, A, it, val, clo, fnarg, lit, var, stg, idx, R, bound, IV, ix, acc, upd)  # noqa: E402

C = Corpus("rust")
F = "idioms.rs"


def vec(e="i32", mut=False):
    return T(f"Vec<{e}>", e, spelled=(f"&mut Vec<{e}>" if mut else f"&Vec<{e}>"))


def fn(name, **kw):
    return FN(f"rs:{name}", name, **kw)


def b(name, v):
    return f"rs:{name}#{v}"


def pv(name, v, t, vid="v0", **kw):
    return V(vid, v, t, bid=b(name, v), **kw)


def M(name, recv, args=None, **kw):
    return S(name, "method", receiver=recv, args=args, **kw)


def chain(iid, name, token, stages, values, result, rec="a", nth=0, ctx=None, f=F, fid=None):
    return C.add(fid or f"r-{iid}{rec}", C.anc(f, f"{iid}.{rec}", token, nth), "chain", {"stages": stages}, fn=fn(name),
                 values=values, result=result, ctx=ctx)


def it_(recv="v0"):
    return M("iter", recv)


def start(v="v0", off=0):
    return {"kind": "start", "of": v, "offset": off}


def end(v="v0", off=0, **kw):
    d = {"kind": "end", "of": v, "offset": off}
    d.update(kw)
    return d


def loop(iid, name, body, values, rec="a", token="for", f=F, ctx=None, fid=None):
    return C.add(fid or f"r-{iid}{rec}", C.anc(f, f"{iid}.{rec}", token), "loop", body, fn=fn(name), values=values, ctx=ctx)


def foreach(v="v0", effects=None, exits=None, binding="destructure", header=None, **kw):
    d = {"syntax": "for_in", "element": {"names": ["x"], "binding": binding}, "lvl": "P1", "effects": effects or [],
         "exits": exits or []}
    if header:
        d["header"] = {"stages": header}
        d["iterates"] = f"stage:{len(header) - 1}"
    else:
        d["iterates"] = v
    d.update(kw)
    return d


def idxloop(ivs, accs, effects=None, calls=None, exits=None, syntax="for_in", **kw):
    d = {"syntax": syntax, "lvl": "P1", "induction": ivs, "accesses": accs, "effects": effects or []}
    if calls:
        d["calls"] = calls
    if exits:
        d["exits"] = exits
    d.update(kw)
    return d


n = "idiom_I01_sum_int"
chain("I01", n, "sum", [it_(), M("sum", "stage:0")], [pv(n, "v", vec())], R("returned"))
n = "idiom_I02_fold_float_closure"
chain("I02", n, "fold", [it_(), M("fold", "stage:0", [lit("0.0"), clo("other", params=2)])], [pv(n, "v", vec("f64"))], R("returned"))
n = "idiom_I03_count_if"
chain("I03", n, "count", [it_(), M("filter", "stage:0", [clo()]), M("count", "stage:1")], [pv(n, "v", vec())], R("returned"))
n = "idiom_I04_find_element"
chain("I04", n, "find", [it_(), M("copied", "stage:0"), M("find", "stage:1", [clo()]), M("unwrap_or", "stage:2", [lit(0)])],
      [pv(n, "v", vec())], R("returned"))
n = "idiom_I05_find_index_returned"
chain("I05", n, "position", [it_(), M("position", "stage:0", [clo()])], [pv(n, "v", vec())], R("returned"))
n = "idiom_I06_find_then_erase"
chain("I06", n, "position", [it_(), M("position", "stage:0", [clo()])], [pv(n, "v", vec(mut=True))],
      bound("i", b(n, "i"), [{"kind": "absence_test"}, {"kind": "position_arg", "site": "r-I06b"}]))
chain("I06", n, "remove", [M("remove", "v0", [A("position", site="r-I06a", value="i")])], [pv(n, "v", vec(mut=True))],
      R("discarded"), rec="b")
n = "idiom_I07_any_negative"
chain("I07", n, "any", [it_(), M("any", "stage:0", [clo()])], [pv(n, "v", vec())], R("returned"))
n = "idiom_I08_contains_value"
chain("I08", n, "contains", [M("contains", "v0", [var("x")])], [pv(n, "v", vec()), V("v1", "x", T("i32"))], R("returned"))
n = "idiom_I09_min_value"
chain("I09", n, "min", [it_(), M("min", "stage:0"), M("copied", "stage:1")], [pv(n, "v", vec())], R("returned"))
n = "idiom_I10_max_by_key"
chain("I10", n, "max_by_key", [it_(), M("max_by_key", "stage:0", [clo("projection")]), M("cloned", "stage:1")],
      [pv(n, "v", vec("Rec"))], R("returned"))
n = "idiom_I11_sort_ints_in_place"
chain("I11", n, "sort_unstable", [M("sort_unstable", "v0")], [pv(n, "v", vec(mut=True))], R("discarded"))
n = "idiom_I12_stable_sort_by_key"
chain("I12", n, "sort_by_key", [M("sort_by_key", "v0", [clo("projection")])], [pv(n, "v", vec("Rec", mut=True))], R("discarded"))
n = "idiom_I13_sorted_copy"
chain("I13", n, "sort_unstable", [M("sort_unstable", "v1")],
      [pv(n, "v", vec()), V("v1", "c", T("Vec<i32>", "i32", via="inference"), bid=b(n, "c"), decl="local",
                            init={"kind": "clone", "of": "v0", "first_use_is_this_site": True})], R("discarded"))
n = "idiom_I14_binary_search_contains"
chain("I14", n, "binary_search", [M("binary_search", "v0", [var("x")])],
      [pv(n, "v", vec()), V("v1", "x", T("i32"))], R("absence_test"))
n = "idiom_I15_sorted_insert"
chain("I15", n, "partition_point", [M("partition_point", "v0", [clo()])], [pv(n, "v", vec(mut=True))],
      bound("i", b(n, "i"), [{"kind": "position_arg", "site": "r-I15b"}]))
chain("I15", n, "insert", [M("insert", "v0", [A("position", site="r-I15a", value="i"), var("x")])], [pv(n, "v", vec(mut=True))],
      R("discarded"), rec="b")
n = "idiom_I16_reverse_in_place"
chain("I16", n, "reverse", [M("reverse", "v0")], [pv(n, "v", vec(mut=True))], R("discarded"))
n = "idiom_I17_reverse_view_loop"
loop("I17", n, foreach(header=[it_(), M("rev", "stage:0")], effects=[upd("s", "other", "elements", "f64")]), [pv(n, "v", vec())])
n = "idiom_I18_reverse_copy"
chain("I18", n, "collect", [it_(), M("rev", "stage:0"), M("copied", "stage:1"), M("collect", "stage:2")], [pv(n, "v", vec())],
      R("returned", into=T("Vec<i32>", "i32", via="compiler", lvl="F")))
n = "idiom_I19_rotate_left_k"
chain("I19", n, "rotate_left", [M("rotate_left", "v0", [var("k")])], [pv(n, "v", vec(mut=True))], R("discarded"))
n = "idiom_I21_dedup_adjacent_in_place"
chain("I21", n, "dedup", [M("dedup", "v0")], [pv(n, "v", vec(mut=True))], R("discarded"))
n = "idiom_I22_retain_if"
chain("I22", n, "retain", [M("retain", "v0", [clo()])], [pv(n, "v", vec(mut=True))], R("discarded"))
n = "idiom_I24_fill_zero"
chain("I24", n, "fill", [M("fill", "v0", [lit(0)])], [pv(n, "v", vec(mut=True))], R("discarded"))
n = "idiom_I25_append_all"
chain("I25", n, "extend_from_slice", [M("extend_from_slice", "v0", [val("v1")])],
      [pv(n, "b", vec(mut=True)), pv(n, "a", vec(), vid="v1")], R("discarded"))
n = "idiom_I26_zip_dot_int"
chain("I26", n, "sum", [it_(), M("zip", "stage:0", [val("v1")]), M("map", "stage:1", [clo("other")],
                                                                  result_type=T("Map<Zip<..>>", "i32", via="compiler", lvl="F")),
                        M("sum", "stage:2")], [pv(n, "a", vec()), pv(n, "b", vec(), vid="v1")], R("returned"))
n = "idiom_I27_zip_with_infinite_counter"
chain("I27", n, "collect", [it_(), M("copied", "stage:0"), M("zip", "stage:1", [val("v1")]), M("collect", "stage:2")],
      [pv(n, "v", vec()), V("v1", "1..", T("RangeFrom<i32>", "i32", via="library_return"))],
      R("returned", into=T("Vec<(i32, i32)>", "(i32, i32)", via="compiler", lvl="F")))
n = "idiom_I28_zip_reverse_loop"
loop("I28", n, foreach(header=[M("iter", "v0"), M("zip", "stage:0", [val("v1")]), M("rev", "stage:1")],
                       effects=[upd("s", "other", "elements", "f64")]), [pv(n, "a", vec()), pv(n, "b", vec(), vid="v1")])
n = "idiom_I29_enumerate_loop"
loop("I29", n, foreach(header=[it_(), M("enumerate", "stage:0")], effects=[upd("s", "+", "index", "i64")]), [pv(n, "v", vec())])
n = "idiom_I30_take_from_infinite"
chain("I30", n, "collect", [M("map", "v0", [clo("other")], receiver_is_iterator=True), M("take", "stage:0", [lit(10)]),
                            M("collect", "stage:1")],
      [V("v0", "(1i64..)", T("RangeFrom<i64>", "i64", via="library_return"))], R("returned", into=T("Vec<i64>", "i64", via="compiler", lvl="F")))
n = "idiom_I31_step_by_2_sum"
chain("I31", n, "sum", [it_(), M("step_by", "stage:0", [lit(2)]), M("sum", "stage:1")], [pv(n, "v", vec())], R("returned"))
n = "idiom_I32_chunks_sum"
chain("I32", n, "collect", [M("chunks", "v0", [lit(3)]), M("map", "stage:0", [clo("other")]), M("collect", "stage:1")],
      [pv(n, "v", vec())], R("returned", into=T("Vec<i32>", "i32", via="compiler", lvl="F")))
chain("I32", n, "sum", [it_(), M("sum", "stage:0")],
      [V("v0", "c", T("&[i32]", "i32", via="compiler", lvl="F"), bid=b(n, "c"), decl="closure_param",
         element_of={"site": "r-I32a", "stage": 0})], R("returned"), rec="b")
n = "idiom_I33_adjacent_diffs"
chain("I33", n, "collect", [M("windows", "v0", [lit(2)]), M("map", "stage:0", [clo("other")]), M("collect", "stage:1")],
      [pv(n, "v", vec())], R("returned", into=T("Vec<i32>", "i32", via="compiler", lvl="F")))
n = "idiom_I34_moving_sum_k"
chain("I34", n, "collect", [M("windows", "v0", [var("k")]), M("map", "stage:0", [clo("other")]), M("collect", "stage:1")],
      [pv(n, "v", vec())], R("returned", into=T("Vec<i32>", "i32", via="compiler", lvl="F")))
chain("I34", n, "sum", [it_(), M("sum", "stage:0")],
      [V("v0", "w", T("&[i32]", "i32", via="compiler", lvl="F"), bid=b(n, "w"), decl="closure_param",
         element_of={"site": "r-I34a", "stage": 0})], R("returned"), rec="b")
n = "idiom_I35_flatten_nested"
chain("I35", n, "concat", [M("concat", "v0")], [pv(n, "vv", vec("Vec<i32>"))], R("returned", into=T("Vec<i32>", "i32", via="compiler", lvl="F")))
n = "idiom_I36_count_runs"
chain("I36", n, "count", [M("chunk_by", "v0", [clo("other", params=2)]), M("count", "stage:0")], [pv(n, "v", vec())], R("returned"))
n = "idiom_I37_concat_loop"
loop("I37", n, foreach(header=[it_(), M("chain", "stage:0", [val("v1")])], effects=[upd("s", "other", "elements", "f64")]),
     [pv(n, "a", vec()), pv(n, "b", vec(), vid="v1")])
n = "idiom_I38_filter_map_collect"
chain("I38", n, "collect", [it_(), M("filter", "stage:0", [clo()]), M("map", "stage:1", [clo("other")]), M("collect", "stage:2")],
      [pv(n, "v", vec())], R("returned", into=T("Vec<i32>", "i32", via="compiler", lvl="F")))
n = "idiom_I39_lazy_multi_use"
chain("I39", n, "filter", [it_(), M("filter", "stage:0", [clo()])], [pv(n, "v", vec())],
      bound("f", b(n, "f"), [{"kind": "source_of", "site": "r-I39u1"}, {"kind": "source_of", "site": "r-I39u2"}]))
fv = V("v0", "f", bid=b(n, "f"), decl="local", init={"kind": "site_result", "site": "r-I39a"})
C.add("r-I39u1", C.ancl(F, "let c = f.clone().count();", "count"), "chain",
      {"stages": [M("clone", "v0"), M("count", "stage:0")]}, fn=fn(n), values=[fv], result=R("bound"))
C.add("r-I39u2", C.ancl(F, "let s: i32 = f.sum();", "sum"), "chain", {"stages": [M("sum", "v0")]}, fn=fn(n),
      values=[fv | {"types": [T("Filter<Iter<i32>>", "&i32", via="compiler", lvl="F")]}], result=R("bound"))
n = "idiom_I41_lazy_filter_reversed_loop"
loop("I41", n, foreach(header=[it_(), M("filter", "stage:0", [clo()]), M("rev", "stage:1")], effects=[upd("s", "other", "elements", "f64")]),
     [pv(n, "v", vec())])
n = "idiom_I42_lazy_local_single_use"
C.add("r-I42bind", C.ancl(F, "let evens = v.iter().filter", "filter"), "chain", {"stages": [it_(), M("filter", "stage:0", [clo()])]},
      fn=fn(n), values=[pv(n, "v", vec())], result=bound("evens", b(n, "evens"), [{"kind": "source_of", "site": "r-I42a"}]))
loop("I42", n, foreach(effects=[upd("s", "other", "elements", "f64")]),
     [V("v0", "evens", bid=b(n, "evens"), decl="local", init={"kind": "site_result", "site": "r-I42bind"})])
n = "idiom_I43_lazy_returned"
chain("I43", n, "map", [it_(), M("map", "stage:0", [clo("other")])], [pv(n, "v", vec())], R("returned"))
n = "idiom_I44_lazy_passed_unknown"
chain("I44", n, "filter", [it_(), M("filter", "stage:0", [clo()])], [pv(n, "v", vec())],
      R("passed", callee={"name": "project_helper", "origin": "repo", "known_library": False}))
n = "idiom_I45_lazy_passed_library"
chain("I45", n, "sum", [it_(), M("filter", "stage:0", [clo()]), M("sum", "stage:1")], [pv(n, "v", vec())], R("returned"))
n = "idiom_I46_foreach_sum"
loop("I46", n, foreach(effects=[upd("s", vt="i32")]), [pv(n, "v", vec())])
n = "idiom_I47_foreach_break_find"
loop("I47", n, foreach(effects=[{"kind": "assign", "var": "r", "rhs": "element", "conditional": True}],
                       exits=[{"kind": "break", "depends": ["element"]}]), [pv(n, "v", vec())])
n = "idiom_I48_index_loop_read"
loop("I48", n, idxloop([IV("i", init=start(), bound=end(), updates=[{"delta": 1}])], [acc("v0", ix("i"))], [upd("s", vt="i32")]),
     [pv(n, "a", vec())])
n = "idiom_I49_index_loop_lockstep"
loop("I49", n, idxloop([IV("i", init=start(), bound=end(), updates=[{"delta": 1}])],
                       [acc("v1", ix("i"), "write"), acc("v0", ix("i")), acc("v2", ix("i"))]),
     [pv(n, "a", vec()), pv(n, "c", vec(mut=True), vid="v1"), pv(n, "b", vec(), vid="v2")])
n = "idiom_I50_index_loop_stride"
loop("I50", n, idxloop([IV("i", init=start(), bound=end(), updates=[{"delta": 3}])], [acc("v0", ix("i"))], [upd("s", vt="i32")]),
     [pv(n, "a", vec())])
n = "idiom_I51_index_loop_backward"
loop("I51", n, idxloop([IV("i", init=end(), bound={"kind": "start", "of": "v0", "offset": 0, "inclusive": True}, updates=[{"delta": -1}])],
                       [acc("v0", ix("i"))], calls=[{"value": "v1", "name": "push", "position": None, "args_from_elements": True}]),
     [pv(n, "a", vec()), pv(n, "out", vec(mut=True), vid="v1")])
n = "idiom_I52_palindrome_two_index"
loop("I52", n, idxloop([IV("i", init=start(), bound={"kind": "ivar", "ivar": "j", "offset": -1}, updates=[{"delta": 1}]),
                        IV("j", init=end(), bound={"kind": "none"}, updates=[{"delta": -1}])],
                       [acc("v0", ix("i")), acc("v0", ix("j", const=-1))],
                       exits=[{"kind": "return", "depends": ["element"], "returns": "const"}], syntax="while"),
     [pv(n, "a", vec())], token="while")
n = "idiom_I53_neighbors_diff_loop"
loop("I53", n, idxloop([IV("i", init=start(off=1), bound=end(), updates=[{"delta": 1}])],
                       [acc("v0", ix("i")), acc("v0", ix("i", const=-1))],
                       calls=[{"value": "v1", "name": "push", "position": None, "args_from_elements": True}]),
     [pv(n, "a", vec()), pv(n, "out", vec(mut=True), vid="v1")])
n = "idiom_I54_hand_binary_search"
loop("I54", n, idxloop([IV("lo", init=start(), bound={"kind": "ivar", "ivar": "hi", "offset": 0}, updates=[{"delta": "midpoint", "conditional": True}]),
                        IV("hi", init=end(), bound={"kind": "none"}, updates=[{"delta": "midpoint", "conditional": True}]),
                        IV("mid", derived={"kind": "midpoint", "of": ["lo", "hi"]})],
                       [acc("v0", {"midpoint": ["lo", "hi"]}), acc("v0", {"midpoint": ["lo", "hi"]})],
                       exits=[{"kind": "return", "depends": ["element"], "returns": "const"}], syntax="while"),
     [pv(n, "a", vec())], token="while")
n = "idiom_I55_compaction_two_cursor"
loop("I55", n, idxloop([IV("r", init=start(), bound=end(), updates=[{"delta": 1}]),
                        IV("w", init=start(), bound={"kind": "none"}, updates=[{"delta": 1, "conditional": True}])],
                       [acc("v0", ix("r")), acc("v0", ix("w"), "write"), acc("v0", ix("r"))]), [pv(n, "a", vec(mut=True))])
n = "idiom_I56_nested_arrays_sum"
loop("I56", n, idxloop([IV("i", init=start(), bound=end(), updates=[{"delta": 1}])], [acc("v0", ix("i"))],
                       loops=[{"syntax": "for_in", "anchor": C.anc(F, "I56.b", "for"), "lvl": "P1",
                               "induction": [IV("j", init=start("v1"), bound=end("v1"), updates=[{"delta": 1}])],
                               "accesses": [acc("v1", ix("j"))], "effects": [upd("s", vt="i32")]}]),
     [pv(n, "m", vec("Vec<i32>")), V("v1", "m[i]", T("Vec<i32>", "i32", via="inference"), derived={"from": "v0", "how": "index", "index": ix("i")})])
for iid, name, outer, inner in (("I57", "idiom_I57_dense_storage_order", "i", "j"), ("I58", "idiom_I58_dense_cross_order", "j", "i")):
    rows = {"kind": "var", "name": "rows", "from_size_of": "v0"}
    cols = {"kind": "var", "name": "cols"}
    loop(iid, name, idxloop([IV(outer, init={"kind": "const", "value": 0}, bound=rows if outer == "i" else cols, updates=[{"delta": 1}])], [],
                            loops=[{"syntax": "for_in", "lvl": "P1", "anchor": C.ancl(F, f"for {inner} in 0..{'cols' if inner == 'j' else 'rows'} {{", "for",
                                                                                     after=C.line_of(F, f"{iid}.a")),
                                    "induction": [IV(inner, init={"kind": "const", "value": 0}, bound=cols if inner == "j" else rows,
                                                     updates=[{"delta": 1}])],
                                    "accesses": [acc("v0", ix(("i", "var"), "j"))], "effects": [upd("s", vt="i32")]}]),
         [pv(name, "a", vec())])
n = "idiom_I59_erase_while_iterating"
loop("I59", n, idxloop([IV("i", init=start(), bound=end(), updates=[{"delta": 1, "conditional": True}])], [acc("v0", ix("i"))],
                       calls=[{"value": "v0", "name": "remove", "position": ix("i")}], syntax="while"), [pv(n, "v", vec(mut=True))], token="while")
n = "idiom_I60_insert_dup_index"
loop("I60", n, idxloop([IV("i", init=start(), bound=end(), updates=[{"delta": 2, "conditional": True}, {"delta": 1, "conditional": True}])],
                       [acc("v0", ix("i")), acc("v0", ix("i"))],
                       calls=[{"value": "v0", "name": "insert", "position": ix("i", const=1), "args_from_elements": True}],
                       effects=[{"kind": "assign", "var": "x", "rhs": "element", "conditional": True}], syntax="while"),
     [pv(n, "v", vec(mut=True))], token="while")
n = "idiom_I62_mean_variance_twice"
chain("I62", n, "len", [M("len", "v0")], [pv(n, "v", vec("f64"))],
      R("bound", binding={"name": "n", "id": b(n, "n"), "reassigned": False, "uses": [{"kind": "operand"}, {"kind": "operand"}]}))
loop("I62", n, foreach(effects=[upd("m", vt="f64")]), [pv(n, "v", vec("f64"))], rec="b")
loop("I62", n, foreach(effects=[upd("s", rhs="elements", vt="f64")]), [pv(n, "v", vec("f64"))], rec="c")
n = "idiom_I63_len_bound_absorbed"
C.add("r-I63size", C.ancl(F, "let n = a.len();", "len"), "chain", {"stages": [M("len", "v0")]}, fn=fn(n), values=[pv(n, "a", vec())],
      result=bound("n", b(n, "n"), [{"kind": "loop_bound", "site": "r-I63a"}]))
loop("I63", n, idxloop([IV("i", init=start(), bound=end(via_local="n"), updates=[{"delta": 1}])], [acc("v0", ix("i"))], [upd("s", vt="i32")]),
     [pv(n, "a", vec())])
n = "idiom_I64_cursor_loop_explicit"
loop("I64", n, idxloop([IV("it", "iterator", of="v0", init=start(), bound=end(), updates=[{"delta": 1}])], [],
                       [upd("s", vt="i32")], syntax="while_let", condition_reads=["traversal"]),
     [pv(n, "v", vec())], token="while")
n = "idiom_I66_subrange_sum_const_ends"
chain("I66", n, "sum", [S("[", "subscript", receiver="v0", args=[A("range", value="v0", lo={"base": "start", "offset": 1, "k": "literal"},
                                                                    hi={"base": "end", "offset": -1, "k": "literal"})]),
                        M("iter", "stage:0"), M("sum", "stage:1")], [pv(n, "v", vec())], R("returned"))
n = "idiom_I67_kth_character"
chain("I67", n, "nth", [M("chars", "v0"), M("nth", "stage:0", [var("k")])], [pv(n, "s", T("&str", "char", spelled="&str"))], R("returned"))
n = "idiom_I68_insertion_sort"
loop("I68", n, idxloop([IV("i", init=start(off=1), bound=end(), updates=[{"delta": 1}])], [acc("v0", ix("i")), acc("v0", ix("j"), "write")],
                       [{"kind": "assign", "var": "key", "rhs": "element"}],
                       loops=[{"syntax": "while", "lvl": "P1", "anchor": C.anc(F, "I68.b", "while"),
                               "induction": [IV("j", init={"kind": "ivar", "ivar": "i", "offset": 0},
                                                bound={"kind": "start", "of": "v0", "offset": 1, "inclusive": True}, updates=[{"delta": -1}])],
                               "condition_reads": ["element"],
                               "accesses": [acc("v0", ix("j", const=-1)), acc("v0", ix("j"), "write"), acc("v0", ix("j", const=-1))],
                               "exits": [{"kind": "condition", "depends": ["element"]}], "effects": []}]),
     [pv(n, "a", vec(mut=True))])
n = "idiom_I69_pass_to_c_api"
chain("I69", n, "as_ptr", [M("as_ptr", "v0")], [pv(n, "v", vec())], R("passed", callee={"name": "c_sum", "origin": "repo", "known_library": False}))
C.add("r-I69size", C.anc(F, "I69.a", "len"), "chain", {"stages": [M("len", "v0")]}, fn=fn(n), values=[pv(n, "v", vec())],
      result=R("arg_with_raw_view", site="r-I69a"))
n = "idiom_I70_collect_refs"
chain("I70", n, "collect", [it_(), M("filter", "stage:0", [clo()]), M("collect", "stage:1")], [pv(n, "v", vec())],
      R("returned", into=T("Vec<&i32>", "&i32", via="compiler", lvl="F"), element_refs=True))
n = "idiom_I72_compare_substring_positions"
for rec, nth, other in (("a", 0, "b"), ("b", 1, "a")):
    chain("I72", n, "find", [M("find", "v0", [lit('"ab"' if rec == "a" else '"cd"')])], [pv(n, "s", T("&str", "char"))],
          R("compared_order", compared_with=f"r-I72{other}"), rec=rec, nth=nth)
n = "idiom_I73_string_contains_char"
chain("I73", n, "contains", [M("contains", "v0", [var("c")])], [pv(n, "s", T("&str", "char")), V("v1", "c", T("char"))], R("returned"))
n = "idiom_I74_sorted_intersection"
chain("I74", n, "collect", [M("intersection", "v0", [val("v1")]), M("copied", "stage:0"), M("collect", "stage:1")],
      [pv(n, "a", T("BTreeSet<i32>", "i32")), pv(n, "b", T("BTreeSet<i32>", "i32"), vid="v1")],
      R("returned", into=T("Vec<i32>", "i32", via="compiler", lvl="F")))
n = "idiom_I77_recursive_sum"
C.add("r-I77a", C.anc(F, "I77.a", "idiom_I77_recursive_sum"), "recursion",
      {"param": "v0", "lvl": "P1", "calls": [{"derivation": {"kind": "drop_front", "k": 1}}], "base_case": "empty",
       "combine": {"shape": {"kind": "binop", "op": "+"}}}, fn=fn(n), values=[pv(n, "s", T("&[i32]", "i32"))], result=R("returned"))
n = "idiom_I78_recursive_max_split"
C.add("r-I78a", C.anc(F, "I78.a", "idiom_I78_recursive_max_split"), "recursion",
      {"param": "v0", "lvl": "P1", "calls": [{"derivation": {"kind": "split_first", "at": "midpoint"}},
                                             {"derivation": {"kind": "split_second", "at": "midpoint"}}],
       "base_case": "size_le_1", "combine": {"shape": {"kind": "binop", "op": "max"}}},
      fn=fn(n), values=[pv(n, "s", T("&[i32]", "i32"))], result=R("returned"))
C.add("r-I78max", C.anc(F, "I78.a", "max", nth=0) if False else C.anc(F, "I78.a", ".max(", 0) | {"col": C.anc(F, "I78.a", ".max(")["col"] + 1, "token": "max"},
      "chain", {"stages": [M("max", "v0", [var("r")])]}, fn=fn(n), values=[V("v0", "idiom_I78_recursive_max_split(l)", T("i32", via="compiler", lvl="F"))],
      result=R("returned"))
n = "idiom_I79_broadcast_axpy_inplace"
loop("I79", n, foreach(header=[M("iter_mut", "v0"), M("zip", "stage:0", [val("v1")])], binding="destructure"),
     [pv(n, "y", vec("f64", mut=True)), pv(n, "x", vec("f64"), vid="v1")])
C.facts[-1]["loop"]["accesses"] = [acc("v0", {"var": True}, "readwrite", syntax="element")]
n = "idiom_I80_broadcast_scalar_map"
chain("I80", n, "collect", [it_(), M("map", "stage:0", [clo("other")]), M("collect", "stage:1")], [pv(n, "v", vec())],
      R("returned", into=T("Vec<i32>", "i32", via="compiler", lvl="F")))
n = "idiom_I81_skip_absent_sum"
chain("I81", n, "sum", [it_(), M("flatten", "stage:0", result_type=T("Flatten<..>", "&i32", via="compiler", lvl="F")), M("sum", "stage:1")],
      [pv(n, "v", vec("Option<i32>"))], R("returned"))
n = "idiom_I84_ntuple_map"
chain("I84", n, "map", [M("map", "v0", [clo("other")])], [pv(n, "a", T("[i32; 3]", "i32", spelled="[i32; 3]"))], R("returned"))
n = "idiom_I85_option_map_trap"
C.add("r-I85", C.ancl(F, "NOSITE I85", "map"), "chain", {"stages": [M("map", "v0", [clo("other")])]}, fn=fn(n),
      values=[V("v0", "o", T("Option<i32>", "i32"), bid=b(n, "o"))], result=R("returned"))
n = "idiom_I86_keyed_lookup_trap"
C.add("r-I86", C.ancl(F, "NOSITE I86", "get"), "chain", {"stages": [M("get", "v0", [var("k")]), M("copied", "stage:0"),
                                                                   M("unwrap_or", "stage:1", [lit(0)])]}, fn=fn(n),
      values=[V("v0", "m", T("HashMap<i32, i32>", "(&i32, &i32)"), bid=b(n, "m"))], result=R("returned"))
n = "idiom_I87_find_in_hashmap"
chain("I87", n, "find", [it_(), M("find", "stage:0", [clo()]), M("map", "stage:1", [clo("projection")], receiver_is_iterator=False),
                         M("unwrap_or", "stage:2", [lit(-1)])],
      [pv(n, "m", T("HashMap<i32, i32>", "(&i32, &i32)"))], R("returned"))
n = "idiom_I88_hashmap_values_sum_loop"
loop("I88", n, foreach(effects=[upd("s", vt="i32")]), [pv(n, "m", T("HashMap<i32, i32>", "(&i32, &i32)"))])
n = "idiom_I89_sorted_map_keys"
chain("I89", n, "collect", [M("keys", "v0"), M("copied", "stage:0"), M("collect", "stage:1")], [pv(n, "m", T("BTreeMap<i32, i32>", "(&i32, &i32)"))],
      R("returned", into=T("Vec<i32>", "i32", via="compiler", lvl="F")))
n = "idiom_I90_list_sum"
chain("I90", n, "sum", [it_(), M("sum", "stage:0")], [pv(n, "l", T("LinkedList<i32>", "i32"))], R("returned"))
n = "idiom_I91_io_count_nonempty"
chain("I91", n, "count", [M("lines", "v0"), M("filter", "stage:0", [clo()]), M("count", "stage:1")],
      [V("v0", "reader", T("Lines<R>", "Result<String>", via="library_return"), bid=b(n, "reader"))], R("returned"))
C.facts[-1]["values"][0]["types"] = [T("R", via="declaration", gp="R", lvl="P1")]
C.facts[-1]["chain"]["stages"][0]["result_type"] = T("Lines<R>", "Result<String>", via="library_return")
n = "idiom_I92_macro_argument_all"
chain("I92", n, "all", [it_(), M("all", "stage:0", [clo()])], [pv(n, "v", vec())], R("condition"),
      ctx={"macro": {"role": "argument", "name": "assert!", "defined_in_repo": False}, "lvl": "P1"})
C.add("r-I93a", C.anc(F, "I93.a", "for"), "loop",
      {"syntax": "for_in", "lvl": "P1", "header": {"stages": [M("iter", "v0")]}, "iterates": "stage:0",
       "element": {"names": ["x"], "binding": "value"}, "effects": [{"kind": "update", "var": "$acc", "op": "+", "rhs": "element"}]},
      fn={"id": "rs:sum_all", "name": "sum_all", "kind": "macro", "macro_name": "sum_all", "lvl": "P1"}, values=[V("v0", "$v")],
      ctx={"macro": {"role": "body", "name": "sum_all!", "defined_in_repo": True}, "lvl": "P1"})
C.add("r-I94a", C.anc(F, "I94.a", "for"), "loop",
      {"syntax": "for_in", "lvl": "P1", "iterates": "v0",
       "element": {"names": ["x"], "binding": "value"}, "effects": [upd("t", vt="i32")]},
      fn=FN("rs:gsum", "gsum", generic=[{"name": "I", "constraint": "I: IntoIterator<Item = i32>, I::IntoIter: ExactSizeIterator + DoubleEndedIterator",
                                         "kind": "type"}]),
      values=[V("v0", "xs", T("I", gp="I", lvl="P1"), bid="rs:gsum#xs")],
      inst=[{"type_args": ["Copied<std::slice::Iter<'_, i32>>"], "at": C.anc(F, "I94.i", "gsum"),
             "values": [{"vid": "v0", "types": [T("Vec<i32>", "i32", via="compiler", lvl="F")]}], "lvl": "F"}])
n = "idiom_I101_index_write_single"
chain("I101", n, "[", [S("[", "subscript", receiver="v0", args=[idx("v0", var=True)])], [pv(n, "v", vec(mut=True))], R("assignment_target"))
n = "idiom_I102_swap_two"
chain("I102", n, "swap", [M("swap", "v0", [var("i"), var("j")])], [pv(n, "v", vec(mut=True))], R("discarded"))
n = "idiom_I103_slice_variable_sum"
chain("I103", n, "sum", [S("[", "subscript", receiver="v0", args=[A("range", value="v0", lo={"base": "var", "k": "variable"},
                                                                     hi={"base": "var", "k": "variable"})]),
                         M("iter", "stage:0"), M("sum", "stage:1")], [pv(n, "v", vec())], R("returned"))
n = "idiom_I104_back_access"
chain("I104", n, "last", [M("last", "v0"), M("copied", "stage:0")], [pv(n, "v", vec())], R("returned"))
n = "idiom_I105_prealloc_then_fill"
chain("I105", n, "len", [M("len", "v0")], [pv(n, "a", vec("f64"))], R("collected_into"),
      ctx={"macro": {"role": "argument", "name": "vec!", "defined_in_repo": False}, "lvl": "P1"})
loop("I105", n, idxloop([IV("i", init=start(), bound=end(), updates=[{"delta": 1}])], [acc("v1", ix("i"), "write"), acc("v0", ix("i"))]),
     [pv(n, "a", vec("f64")), V("v1", "out", T("Vec<f64>", "f64", via="inference"), bid=b(n, "out"), decl="local")], rec="b")
n = "idiom_I106_pop_back"
chain("I106", n, "pop", [M("pop", "v0")], [pv(n, "v", vec(mut=True))], R("returned"))
n = "idiom_I107_push_back"
chain("I107", n, "push", [M("push", "v0", [var("x")])], [pv(n, "v", vec(mut=True)), V("v1", "x", T("i32"))], R("discarded"))
n = "idiom_I109_nested_pairs_loop"
loop("I109", n, idxloop([IV("i", init=start(), bound=end(), updates=[{"delta": 1}])], [],
                        loops=[{"syntax": "for_in", "lvl": "P1", "anchor": C.anc(F, "I109.b", "for"),
                                "induction": [IV("j", init={"kind": "ivar", "ivar": "i", "offset": 1}, bound=end(), updates=[{"delta": 1}])],
                                "accesses": [acc("v0", ix("i")), acc("v0", ix("j"))],
                                "effects": [upd("n", rhs="const", vt="usize", cond=True)]}]), [pv(n, "a", vec())])
n = "idiom_I110_is_empty_check"
chain("I110", n, "is_empty", [M("is_empty", "v0")], [pv(n, "v", vec())], R("condition"))
C.add("r-I97a", C.anc(F, "I97.a", "for"), "loop", foreach(effects=[upd("s", vt="i32")]), fn=FN("rs:tests::idiom_I97_test_code_site", "idiom_I97_test_code_site"),
      values=[V("v0", "v", vec(), bid="rs:I97#v")], ctx={"enclosing_attrs": ["cfg(test)"], "lvl": "P0"})
for f, iid, name in (("vendor/vendored.rs", "I98", "idiom_I98_vendored_site"), ("gen/generated_sum.rs", "I99", "idiom_I99_generated_site")):
    C.add(f"r-{iid}a", C.anc(f, f"{iid}.a", "for"), "loop", foreach(effects=[upd("s", vt="i32")]), fn=fn(name), values=[pv(name, "v", vec())])
# loop-bound size queries (absorbed)
for iid, rec, var_, vt in (("I48", "a", "a", "i32"), ("I49", "a", "a", "i32"), ("I50", "a", "a", "i32"), ("I51", "a", "a", "i32"),
                           ("I53", "a", "a", "i32"), ("I55", "a", "a", "i32"), ("I56", "a", "m", "Vec<i32>"), ("I68", "a", "a", "i32"),
                           ("I105", "b", "a", "f64"), ("I109", "a", "a", "i32"), ("I109", "b", "a", "i32"), ("I59", "a", "v", "i32"),
                           ("I60", "a", "v", "i32")):
    lid = f"r-{iid}{rec if iid == 'I105' else 'a'}"
    fname = [x for x in C.facts if x.get("id") == lid][0]["function"]["name"]
    C.add(f"r-{iid}{rec}len", C.anc(F, f"{iid}.{rec}", "len"), "chain", {"stages": [M("len", "v0")]}, fn=fn(fname),
          values=[pv(fname, var_, vec(vt))], result=R("loop_bound", site=lid))

# ======================================================================== spec v2 idioms (subset), IR 2 facts
def lv_(name, var_, t, vid, **kw):
    return V(vid, var_, t, bid=b(name, var_), decl="local", **kw)


def rng_(lo, hi, v="v0"):
    return A("range", value=v, lo=lo, hi=hi)


SL = T("&[i32]", "i32")
n = "idiom_I111_bound_equals_creation_length"
loop("I111", n, idxloop([IV("i", init=start(), bound={"kind": "var", "name": "n", "tokens": "n"}, updates=[{"delta": 1}])],
                        [acc("v0", ix("i"))], [upd("s", vt="i64")]),
     [lv_(n, "a", T("Vec<i64>", "i64"), "v0", init={"kind": "sized", "length": {"tokens": "n"}, "lvl": "P1"})])
n = "idiom_I112_bound_unrelated_prefix"
loop("I112", n, idxloop([IV("i", init=start(), bound={"kind": "var", "name": "n", "tokens": "n"}, updates=[{"delta": 1}])],
                        [acc("v0", ix("i"))], [upd("s", vt="f64")]), [pv(n, "a", T("&[f64]", "f64"))])
n = "idiom_I113_slice_local_multi"
chain("I113", n, "[", [S("[", "subscript", receiver="v0", args=[rng_({"base": "var", "k": "variable"}, {"base": "var", "k": "variable"})],
                         origin=None)], [pv(n, "v", vec())],
      bound("s", b(n, "s"), [{"kind": "source_of", "site": "r-I113b"}, {"kind": "source_of", "site": "r-I113c"}]))
loop("I113", n, foreach(effects=[upd("t", vt="i32")], binding="ref"),
     [lv_(n, "s", SL, "v0", init={"kind": "site_result", "site": "r-I113a", "lvl": "P1"})], rec="b")
chain("I113", n, "len", [M("len", "v0")], [lv_(n, "s", SL, "v0", init={"kind": "site_result", "site": "r-I113a", "lvl": "P1"})],
      R("operand"), rec="c")
n = "idiom_I114_slice_passed_unknown"
chain("I114", n, "[", [S("[", "subscript", receiver="v0", args=[rng_({"base": "var", "k": "variable"}, {"base": "absent"})], origin=None)],
      [pv(n, "v", vec())], R("passed", callee={"name": "consume_view", "origin": "repo", "known_library": False}))
n = "idiom_I115_whole_range_view_trap"
C.add("r-I115", C.ancl(F, "NOSITE I115", "["), "chain",
      {"stages": [S("[", "subscript", receiver="v0", args=[rng_({"base": "absent"}, {"base": "absent"})], origin=None)]},
      fn=fn(n), values=[pv(n, "v", vec())], result=R("passed", callee={"name": "consume_view", "origin": "repo"}))
n = "idiom_I116_const_bounds_slice_sum"
chain("I116", n, "sum", [S("[", "subscript", receiver="v0", args=[rng_({"base": "start", "offset": 2, "k": "literal"},
                                                                       {"base": "start", "offset": 5, "k": "literal"})], origin=None),
                         M("iter", "stage:0"), M("sum", "stage:1")], [pv(n, "v", vec())], R("returned"))
n = "idiom_I125_string_replace_eager"
chain("I125", n, "replace", [M("replace", "v0", [A("literal", literal='"ab"', literal_kind="string"),
                                                 A("literal", literal='"x"', literal_kind="string")])],
      [pv(n, "s", T("&str", "char"))], R("returned"))
n = "idiom_I128_retraversal_branches"
chain("I128", n, "contains", [M("contains", "v0", [var("x")])], [pv(n, "a", vec())], R("returned"))
chain("I128", n, "any", [it_(), M("any", "stage:0", [clo()])], [pv(n, "a", vec())], R("returned"), rec="b")
n = "idiom_I129_nested_rerun_other_source"
C.add("r-I129a", C.anc(F, "I129.a", "for"), "loop", foreach("v0", body_sites=["r-I129b"], binding="ref"), fn=fn(n),
      values=[pv(n, "a", vec())])
C.add("r-I129b", C.anc(F, "I129.b", "for"), "loop", foreach("v0", effects=[upd("n", rhs="const", vt="i64", cond=True)], binding="ref"),
      fn=fn(n), values=[pv(n, "b", vec())])
n = "idiom_I131_secondary_cursor_compaction"
loop("I131", n, idxloop([IV("i", init=start(), bound=end(), updates=[{"delta": 1}]),
                         IV("k", init={"kind": "start", "of": "v1", "offset": 0}, bound={"kind": "none"},
                            updates=[{"delta": 1, "conditional": True}]) | {"secondary": True}],
                        [acc("v0", ix("i")), acc("v1", ix("k"), mode="write")]),
     [pv(n, "a", vec()), pv(n, "out", vec(mut=True), vid="v1")])
n = "idiom_I132_foreach_var_index"
loop("I132", n, foreach("v1", effects=[upd("s", vt="i32")], accesses=[acc("v0", {"indirect": True})]),
     [pv(n, "a", vec()), pv(n, "idxs", vec("usize"), vid="v1")])
n = "idiom_I133_derived_local_index"
loop("I133", n, idxloop([IV("r", init=start(), bound={"kind": "var", "name": "rows", "from_size_of": "v0"}, updates=[{"delta": 1}])], [],
                        loops=[{"syntax": "for_in", "anchor": C.ancl(F, "for c in 0..cols", "for"), "lvl": "P1",
                                "induction": [IV("c", init=start(), bound={"kind": "var", "name": "cols"}, updates=[{"delta": 1}])],
                                "accesses": [acc("v0", ix(("r", "var"), "c"))], "effects": [upd("s", vt="i32")]}]),
     [pv(n, "a", vec())])
n = "idiom_I134_header_subscript_outer"
ROW = V("v1", "m[i]", T("Vec<i32>", "i32"), derived={"from": "v0", "how": "index", "index": ix("i")})
C.add("r-I134a", C.anc(F, "I134.a", "for"), "loop",
      idxloop([IV("i", init=start(), bound=end(), updates=[{"delta": 1}])], [acc("v0", ix("i"))], body_sites=["r-I134b"]),
      fn=fn(n), values=[pv(n, "m", vec("Vec<i32>")), ROW])
C.add("r-I134b", C.anc(F, "I134.b", "for"), "loop", foreach("v1", effects=[upd("s", vt="i32")], binding="ref"), fn=fn(n),
      values=[pv(n, "m", vec("Vec<i32>")), ROW])
n = "idiom_I135_bounds_check_guard"
chain("I135", n, "[", [S("[", "subscript", receiver="v0", args=[A("index", index={"var": True})], origin=None)], [pv(n, "a", vec())],
      R("returned"))
C.add("r-I135len", C.anc(F, "I135.a", "len"), "chain", {"stages": [M("len", "v0")]}, fn=fn(n), values=[pv(n, "a", vec())],
      result=R("guard", site="r-I135a"))
n = "idiom_I137_resize_vec"
chain("I137", n, "resize", [M("resize", "v0", [var("n"), lit(0)])], [pv(n, "v", vec(mut=True))], R("discarded"))
n = "idiom_I139_generic_element_only"
loop("I139", n, foreach(effects=[upd("n", rhs="const", vt="usize")], binding="value"),
     [pv(n, "v", T("Vec<T>", "T", spelled="&Vec<T>"))])
n = "idiom_I142_assert_in_loop"
loop("I142", n, foreach(effects=[upd("s", vt="i32")], exits=[{"kind": "assert", "depends": ["element"]}]), [pv(n, "v", vec())])
n = "idiom_I146_counting_foreach_trap"
C.add("r-I146", C.ancl(F, "NOSITE I146", "for_each"), "chain",
      {"stages": [M("for_each", "v0", [clo("other")])]}, fn=fn(n),
      values=[V("v0", "(0..3)", T("Range<i32>", "i32", via="literal", lvl="P1"))], result=R("discarded"))
n = "idiom_I147_repo_wrapper_call_trap"
C.add("r-I147", C.ancl(F, "NOSITE I147", "contains"), "chain",
      {"stages": [S("contains", args=[val("v0"), var("x")]) | {"decl": {"qualified": "contains", "origin": "repo", "lvl": "P1"}}]},
      fn=fn(n), values=[pv(n, "v", vec())], result=R("returned"))
n = "idiom_I148_user_method_trap"
C.add("r-I148", C.ancl(F, "NOSITE I148", "len"), "chain",
      {"stages": [M("len", "v0") | {"decl": {"qualified": "Counter::len", "origin": "repo", "lvl": "P1"}}]}, fn=fn(n),
      values=[pv(n, "c", T("Counter", spelled="&Counter") | {"origin": "repo", "defines": []})], result=R("returned"))
n = "idiom_I151_const_index_named"
chain("I151", n, "[", [S("[", "subscript", receiver="v0", args=[A("index", index={"var": True, "constant": True, "names": ["CENTER"]})],
                         origin=None)], [pv(n, "v", vec())], R("returned"))
n = "idiom_I156_fixed_pair_record"
ARR2 = T("[usize; 2]", "usize") | {"extent": 2}
for rec, c_ in (("a", 0), ("b", 1)):
    chain("I156", n, "[", [S("[", "subscript", receiver="v0", args=[A("index", index={"terms": [], "const": c_})], origin=None)],
          [lv_(n, "sp", ARR2, "v0", init={"kind": "literal"})], R("bound"), rec=rec)
n = "idiom_I165_size_compare_zero"
chain("I165", n, "len", [M("len", "v0")], [pv(n, "v", vec())], R("operand", zero_test=True))
n = "idiom_I171_descending_interior_start"
loop("I171", n, idxloop([IV("i", init={"kind": "param"}, bound={"kind": "start", "of": "v0", "offset": 0, "inclusive": True},
                            updates=[{"delta": -1}])], [acc("v0", ix("i"))],
                        calls=[{"value": "v1", "name": "push", "args_from_elements": True}]),
     [pv(n, "a", vec()), pv(n, "out", vec(mut=True), vid="v1")])
n = "idiom_I172_modulo_wrap_neighbour"
loop("I172", n, idxloop([IV("i", init=start(), bound=end(via_local="n"), updates=[{"delta": 1}])],
                        [acc("v0", ix("i")), acc("v0", {"unknown": True})], [upd("s", rhs="elements", vt="i64")]),
     [pv(n, "a", vec("i64"))])
n = "idiom_I173_reversed_lockstep"
loop("I173", n, idxloop([IV("i", init=end(), bound={"kind": "start", "of": "v0", "offset": 0, "inclusive": True}, updates=[{"delta": -1}])],
                        [acc("v0", ix("i", const=-1)), acc("v1", ix("i", const=-1))],
                        calls=[{"value": "v2", "name": "push", "args_from_elements": True}]),
     [pv(n, "a", vec()), pv(n, "b", vec(), vid="v1"), pv(n, "out", vec(mut=True), vid="v2")])
n = "idiom_I175_escaping_loop_position"
loop("I175", n, idxloop([IV("i", init=start(), bound=end(), updates=[{"delta": 1}])], [],
                        effects=[{"kind": "call", "callee": "use_at", "origin": "repo"}],
                        calls=[{"value": "v0", "name": "use_at", "position": ix("i"), "syntax": "call"}]), [pv(n, "v", vec())])
for rec in ("a", "b"):
    loop("I176", "idiom_I176_conditional_compilation", foreach(effects=[upd("s", vt="i32")]), [pv("idiom_I176_conditional_compilation", "v", vec())],
         rec=rec, ctx={"conditional": True, "lvl": "P0"})
n = "idiom_I185_shift_left_in_place"
loop("I185", n, idxloop([IV("i", init=start(), bound=end(off=-1), updates=[{"delta": 1}])],
                        [acc("v0", ix("i"), mode="write"), acc("v0", ix("i", const=1))]), [pv(n, "a", vec(mut=True))])
n = "idiom_I187_text_case_map"
chain("I187", n, "to_uppercase", [M("to_uppercase", "v0")], [pv(n, "s", T("&str", "char"))], R("returned"))

for f in ("idioms.rs", "vendor/vendored.rs", "gen/generated_sum.rs"):
    C.file_fact(f)

if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rust.facts.jsonl")
    C.write(out)
    print("wrote", out, len(C.facts), "facts")
