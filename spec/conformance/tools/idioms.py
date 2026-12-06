"""Single source of truth for the conformance corpus.

Each idiom: id, name, description (neutral), per-language naturalness, and the expected
records in compact form. gen_expected.py expands them into ../expected.jsonl and
../catalogue.md. Capability vectors use the codebook's Delta notation: a space-separated
list of the values that differ from the baseline (single, forward, sequential, size none,
position none, stability none, no mutation, value, order none).

Naturalness codes: "y" natural; "n:<reason>" no natural form (not implemented, not
compared); "a:<reason>" implemented but awkward/unusual (compared).

Spec version 2: a stage may carry a third element, its `args` (index kind `k`, `from_end`,
`lo`/`hi`); access sites get `access_class` derived by gen_expected.py (codebook R-ACCESS);
records may set `status`/`basis` (codebook R-STATUS). Source flags: `inf` (provided
infinite: no R-SIZE-1 finite), `pattern` (a pattern operand: no R-RESULT position
requirement), `positional` (read only at computed positions: order none, O3).
"""
LIT = {"k": "literal"}
LIT_END = {"k": "literal", "from_end": True}
CONST = {"k": "constant"}
VAR = {"k": "variable"}

L4 = ("cpp", "rust", "swift", "julia")


def src(role, cls, req, **kw):
    d = {"role": role, "class": cls, "required": req}
    d.update(kw)
    return d


def rec(sub, fam, stages, sources, mode, *, kind=None, into=None, early="none", execution="sequential",
        escapes=False, escape_kinds=None, idiom=None, ctx=None, joint=None, nest=None, retrav=None,
        uses=None, overrides=None, record_type="site", body=None, status=None, basis=None):
    return dict(status=status, basis=basis,
                body=body, sub=sub, fam=fam, kind=kind, stages=stages, sources=sources, mode=mode, into=into,
                early=early, execution=execution, escapes=escapes, escape_kinds=escape_kinds, idiom=idiom,
                ctx=ctx or {}, joint=joint, nest=nest, retrav=retrav, uses=uses, overrides=overrides or {},
                record_type=record_type)


def nat(**kw):
    d = {k: "y" for k in L4}
    d.update(kw)
    return d


CG = "contiguous_growable"
IDIOMS = []


def idiom(iid, name, desc, natural, records, covers=""):
    IDIOMS.append(dict(id=iid, name=name, desc=desc, natural=natural, records=records, covers=covers))


T = "terminal"
# ---------------------------------------------------------------- library terminals
idiom("I01", "sum_int", "Sum of a growable array of machine integers with the library reduction.", nat(),
      [rec("a", "library", [("fold", T)], [src("input", CG, "finite")], "scalar")],
      "fold, R-ORDER-2 integer commutative")
idiom("I02", "fold_float_closure", "Left fold of a growable array of doubles with a user closure (x*0.5 + y).", nat(),
      [rec("a", "library", [("fold", T)], [src("input", CG, "finite sequenced")], "scalar")],
      "fold with non-commutative operation -> sequenced")
idiom("I03", "count_if", "Count elements greater than zero.", nat(),
      [rec("a", "library", [("count", T)], [src("input", CG, "finite")], "scalar")], "count")
idiom("I04", "find_element", "Find the first element satisfying a predicate and return a copy of it (or a default).",
      nat(julia="n:Base has no element-returning find (findfirst returns an index)"),
      [rec("a", "library", [("find", T)], [src("input", CG, "sequenced")], "scalar", early="data")],
      "find element result, R-RESULT immediate dereference")
idiom("I05", "find_index_returned", "Return the position (index or iterator) of the first negative element; the position leaves the function.",
      nat(),
      [rec("a", "library", [("find", T)], [src("input", CG, "multi equality sequenced")], "position", early="data",
           escapes=True, escape_kinds=["returned"])],
      "escaping position, R-SCOPE, R-RESULT")
idiom("I06", "find_then_erase", "Find the first occurrence of a value and erase it at the found position.", nat(),
      [rec("a", "library", [("find", T)], [src("input", CG, "multi equality sequenced")], "position", early="data"),
       rec("b", "access", [("erase", "in_place", VAR)], [src("inout", CG, "multi equality structural")], "in_place")],
      "position used later, R-UNIT-6, erase")
idiom("I07", "any_negative", "Does any element satisfy a predicate?", nat(),
      [rec("a", "library", [("any_all", T)], [src("input", CG, "")], "scalar", early="data")], "any_all, baseline vector")
idiom("I08", "contains_value", "Linear membership test for a value in an array.", nat(),
      [rec("a", "library", [("contains", T)], [src("input", CG, "")], "scalar", early="data")], "contains")
idiom("I09", "min_value", "Minimum of an integer array (value result).", nat(),
      [rec("a", "library", [("min_max", T)], [src("input", CG, "finite")], "scalar")], "min_max order none")
idiom("I10", "max_by_key", "Record with the largest field value (key function; ties reveal order).", nat(),
      [rec("a", "library", [("min_max", T)], [src("input", CG, "finite sequenced")], "scalar")], "min_max with key -> sequenced")
idiom("I11", "sort_ints_in_place", "Sort an integer array in place with the default in-place library sort.", nat(),
      [rec("a", "library", [("sort", "in_place")], [src("inout", CG, "multi reverse_step random exact swap")],
           "in_place",
           overrides={"swift": {"sources.0.required": "multi finite assign"},
                      "julia": {"sources.0.required": "multi finite assign"}})],
      "sort in place; library memory differs (codebook 8.1)")
idiom("I12", "stable_sort_by_key", "Stable in-place sort of records by a key field.", nat(),
      [rec("a", "library", [("sort", "in_place")], [src("inout", CG, "multi finite assign sequenced")], "in_place")],
      "buffer-based stable sort (EoP sort_n_with_buffer)")
idiom("I13", "sorted_copy", "Sorted copy of an array, original unchanged (copy-then-sort fused where needed).", nat(),
      [rec("a", "library", [("sort", "eager")], [src("input", CG, "finite")], "materialize", into=CG)],
      "R-CANON-5, R-RW-10: sorted copy needs a single pass")
idiom("I14", "binary_search_contains", "Membership test in a sorted array by library binary search.",
      nat(swift="n:no binary search in the standard library (swift-algorithms partitioningIndex)"),
      [rec("a", "library", [("binary_search", T)], [src("input", CG, "multi random exact sorted")], "scalar",
           early="data")],
      "binary_search, order sorted")
idiom("I15", "sorted_insert", "Insert a value into a sorted array at the position found by binary search.",
      nat(swift="n:no binary search in the standard library"),
      [rec("a", "library", [("binary_search", T)], [src("input", CG, "multi random exact equality sorted")], "position",
           early="data"),
       rec("b", "access", [("insert", "in_place", VAR)], [src("inout", CG, "multi equality structural")], "in_place")],
      "binary search position result, insert at held position")
idiom("I16", "reverse_in_place", "Reverse an array in place.", nat(),
      [rec("a", "library", [("reverse", "in_place")], [src("inout", CG, "double_ended finite swap sequenced")], "in_place")],
      "reverse in place: double-ended consumption + swap")
idiom("I17", "reverse_view_loop", "For-each over a lazy reversed view of an array, summing with a non-commutative update.", nat(),
      [rec("a", "loop", [("reverse", "lazy"), ("for_each", T)], [src("input", CG, "reverse_only finite sequenced")], "loop",
           kind="foreach_loop")],
      "lazy reverse, loop over pipeline is one site")
idiom("I18", "reverse_copy", "Reversed copy of an array.", nat(),
      [rec("a", "library", [("reverse", "eager")], [src("input", CG, "finite sequenced")], "materialize", into=CG)],
      "R-CANON-4, R-RW-10")
idiom("I19", "rotate_left_k", "Rotate an array left by k positions in place.",
      nat(swift="n:no rotate in the standard library (swift-algorithms rotate(toStartAt:))"),
      [rec("a", "library", [("rotate", "in_place")], [src("inout", CG, "multi finite swap sequenced")], "in_place")],
      "rotate: forward multipass suffices (EoP rotate_forward)")
idiom("I20", "partition_in_place", "Unstable in-place partition by a predicate.",
      nat(rust="n:partition_in_place is unstable (nightly only)", julia="n:no in-place partition in Base"),
      [rec("a", "library", [("partition", "in_place")], [src("inout", CG, "multi finite swap")], "in_place")],
      "partition: R-DISJ")
idiom("I21", "dedup_adjacent_in_place", "Remove adjacent duplicates in place.",
      nat(swift="n:no adjacent dedup in the standard library", julia="n:Base unique! is hash-based, not adjacent"),
      [rec("a", "library", [("dedup", "in_place")], [src("inout", CG, "finite structural sequenced")], "in_place")],
      "R-CANON-2 erase-unique")
idiom("I22", "retain_if", "Remove all elements satisfying a predicate, in place.", nat(),
      [rec("a", "library", [("retain", "in_place")], [src("inout", CG, "finite structural")], "in_place")],
      "retain; structural mutation")
idiom("I23", "transform_in_place", "Apply a function to every element in place with a library call.",
      nat(rust="n:idiomatic Rust uses a loop over iter_mut()", swift="n:no in-place map in the standard library"),
      [rec("a", "library", [("map", "in_place")], [src("inout", CG, "finite assign")], "in_place")],
      "assign mutation")
idiom("I24", "fill_zero", "Set every element of an existing array to zero.", nat(swift="n:no in-place fill in the standard library"),
      [rec("a", "library", [("fill", "in_place")], [src("sink", CG, "finite assign")], "in_place")], "fill")
idiom("I25", "append_all", "Append all elements of one array to another.", nat(),
      [rec("a", "library", [("append", "in_place")],
           [src("sink", CG, "append"), src("input", CG, "finite sequenced")], "in_place")],
      "append; sink role")
# ---------------------------------------------------------------- shape adaptors and pipelines
idiom("I26", "zip_dot_int", "Dot product of two integer arrays via zip, multiply, sum.", nat(),
      [rec("a", "library", [("zip", "lazy"), ("map", "lazy"), ("fold", T)],
           [src("input", CG, "finite sequenced"), src("input", CG, "finite sequenced")], "scalar")],
      "R-CANON-6 inner_product, R-ZIP-FIN")
idiom("I27", "zip_with_infinite_counter", "Pair each element with an unbounded counter starting at 1 and collect the pairs.", nat(),
      [rec("a", "library", [("zip", "eager")],
           [src("input", CG, "finite sequenced"), src("input", "integer_range", "sequenced")], "materialize", into=CG,
           early="count")],
      "zip of different capabilities; provided infinite input")
idiom("I28", "zip_reverse_loop", "Iterate pairs of two arrays from the back.", nat(),
      [rec("a", "loop", [("zip", "lazy"), ("reverse", "lazy"), ("for_each", T)],
           [src("input", CG, "reverse_only exact sequenced"),
            src("input", CG, "reverse_only exact sequenced")], "loop", kind="foreach_loop",
           overrides={"swift": {"stages": [("zip", "lazy"), ("reverse", "eager"), ("for_each", T)],
                                "sources.0.required": "finite sequenced", "sources.1.required": "finite sequenced"}})],
      "R-ZIP-REV; Swift zip is a Sequence (codebook 8.2)")
idiom("I29", "enumerate_loop", "For-each over (index, element) pairs accumulating index*element.", nat(),
      [rec("a", "loop", [("enumerate", "lazy"), ("for_each", T)], [src("input", CG, "finite sequenced")], "loop",
           kind="foreach_loop")],
      "enumerate")
idiom("I30", "take_from_infinite", "First ten squares of the unbounded sequence 1, 2, 3, ... collected into an array.", nat(),
      [rec("a", "library", [("map", "lazy"), ("take", "eager")], [src("input", "integer_range", "sequenced")],
           "materialize", into=CG, early="count")],
      "take, infinite provided, R-CANON-4")
idiom("I31", "step_by_2_sum", "Sum of every second element with a library stride adaptor.",
      nat(swift="n:Swift strides over indices (stride(from:to:by:) plus subscripts), not over elements"),
      [rec("a", "library", [("step", "lazy"), ("fold", T)], [src("input", CG, "finite sequenced")], "scalar")],
      "step constant (R-RW-2); Julia v[1:2:end] -> step (R-CANON-7)")
idiom("I32", "chunks_sum", "Sum of each consecutive chunk of 3 elements, collected; inner sum per chunk.",
      nat(swift="n:no chunking in the standard library (swift-algorithms chunks(ofCount:))"),
      [rec("a", "library", [("chunk", "lazy"), ("map", "eager")], [src("input", CG, "finite sequenced")], "materialize",
           into=CG, overrides={"julia": {"kind": "comprehension"}}),
       rec("b", "library", [("fold", T)], [src("input", "slice_view", "finite")], "scalar")],
      "chunk consumed once (R-OP chunk), closure is its own site (R-UNIT-4); Julia Iterators.partition trap")
idiom("I33", "adjacent_diffs", "Differences of adjacent elements collected into an array.", nat(),
      [rec("a", "library", [("window", "lazy"), ("map", "eager")], [src("input", CG, "finite sequenced")], "materialize",
           into=CG)],
      "window k=2 literal (R-RW-7); Swift self-zip (R-CANON-3); Julia diff (R-CANON-6)")
idiom("I34", "moving_sum_k", "Sums of all windows of runtime length k, collected; inner sum per window.",
      nat(swift="n:no windows in the standard library", julia="n:no windows iterator in Base"),
      [rec("a", "library", [("window", "lazy"), ("map", "eager")], [src("input", CG, "multi finite sequenced")],
           "materialize", into=CG),
       rec("b", "library", [("fold", T)], [src("input", "slice_view", "finite")], "scalar")],
      "window variable k -> multi")
idiom("I35", "flatten_nested", "Concatenate an array of arrays into one array.", nat(),
      [rec("a", "library", [("flatten", "eager")], [src("input", CG, "finite sequenced", inner="finite sequenced")], "materialize",
           into=CG)],
      "flatten, inner_required (v2: inner order observable, +sequenced)")
idiom("I36", "count_runs", "Number of runs of equal adjacent elements.",
      nat(swift="n:no adjacent grouping in the standard library", julia="n:no adjacent grouping in Base (IterTools.groupby)"),
      [rec("a", "library", [("group", "lazy"), ("count", T)], [src("input", CG, "finite sequenced")], "scalar")], "group")
idiom("I37", "concat_loop", "For-each over the concatenation of two arrays.",
      nat(cpp="n:views::concat is C++26 and absent from libstdc++ 13"),
      [rec("a", "loop", [("concat", "lazy"), ("for_each", T)],
           [src("input", CG, "finite sequenced"), src("input", CG, "finite sequenced")], "loop", kind="foreach_loop")],
      "concat; Swift [a,b].joined() and Julia Iterators.flatten((a,b)) -> concat (R-CANON-10)")
idiom("I38", "filter_map_collect", "Squares of the even elements, collected.", nat(),
      [rec("a", "library", [("filter", "lazy"), ("map", "eager")], [src("input", CG, "finite sequenced")], "materialize",
           into=CG, overrides={"julia": {"kind": "comprehension"}})],
      "pipeline; Julia comprehension kind")
idiom("I39", "lazy_multi_use", "A lazy filter bound to a local and consumed twice (count, then sum).", nat(),
      [rec("a", "library", [("filter", "lazy")], [src("input", CG, "restartable finite")], "multi_use",
           uses=[("count", T), ("fold", T)])],
      "R-UNIT-2 multi_use, lazy pipeline iterated twice")
idiom("I40", "lazy_map_indexed", "A lazy transform view indexed at a runtime position.",
      nat(rust="n:iterators are not indexable", julia="n:generators are not indexable"),
      [rec("a", "library", [("map", "lazy"), ("index_read", T)], [src("input", CG, "random")], "scalar")],
      "lazy pipeline later indexed")
idiom("I41", "lazy_filter_reversed_loop", "For-each over a lazy filter, from the back.", nat(),
      [rec("a", "loop", [("filter", "lazy"), ("reverse", "lazy"), ("for_each", T)],
           [src("input", CG, "reverse_only finite sequenced")], "loop", kind="foreach_loop")],
      "reverse of filter (casebook item)")
idiom("I42", "lazy_local_single_use", "A lazy filter bound to a local, then iterated once by a loop.", nat(),
      [rec("a", "loop", [("filter", "lazy"), ("for_each", T)], [src("input", CG, "finite sequenced")], "loop",
           kind="foreach_loop")],
      "R-UNIT-2 single use merges; trap for proxies that emit two sites")
idiom("I43", "lazy_returned", "Return a lazy mapped view of the argument.", nat(),
      [rec("a", "library", [("map", "lazy")], [src("input", CG, "")], "lazy_escape", escapes=True,
           escape_kinds=["returned"], overrides={"julia": {"kind": "comprehension"}})],
      "escaping lazy pipeline (lower bound)")
idiom("I44", "lazy_passed_unknown", "Pass a lazy filter to a project-defined function.", nat(),
      [rec("a", "library", [("filter", "lazy")], [src("input", CG, "")], "lazy_escape", escapes=True,
           escape_kinds=["passed_unknown"])],
      "escape by unknown callee")
idiom("I45", "lazy_passed_library", "Pass a lazy filter to the library sum (non-escaping counterpart of I44).", nat(),
      [rec("a", "library", [("filter", "lazy"), ("fold", T)], [src("input", CG, "finite")], "scalar")],
      "known library callee does not escape")
# ---------------------------------------------------------------- loops
idiom("I46", "foreach_sum", "For-each loop summing integers.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="foreach_loop", idiom="fold")],
      "foreach, R-ORDER-3")
idiom("I47", "foreach_break_find", "For-each loop that stores the first match and breaks.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "sequenced")], "loop", kind="foreach_loop",
           idiom="find", early="data")],
      "early exit")
idiom("I48", "index_loop_read", "Index loop 0..n reading a[i] into an integer sum.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="index_loop", idiom="fold")],
      "THE case: random access expressed, single pass required (R-RW-1)")
idiom("I49", "index_loop_lockstep", "Index loop computing c[i] = a[i] + b[i] for three equal-length arrays.", nat(),
      [rec("a", "loop", [("for_each", T)],
           [src("input", CG, "finite"), src("sink", CG, "assign"), src("input", CG, "finite")], "loop",
           kind="index_loop", idiom="map")],
      "several containers, one index (Clippy L2), R-ZIP-FIN, positional writes need no order")
idiom("I50", "index_loop_stride", "Index loop with constant stride 3 summing a[i].", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="index_loop", idiom="fold")],
      "R-RW-2")
idiom("I51", "index_loop_backward", "Index loop from n-1 down to 0 appending a[i] to an output.", nat(),
      [rec("a", "loop", [("for_each", T)],
           [src("input", CG, "reverse_only finite sequenced"), src("sink", CG, "append")], "loop",
           kind="index_loop", idiom="map")],
      "R-RW-5")
idiom("I52", "palindrome_two_index", "Two indices converging from both ends comparing elements.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "double_ended finite sequenced")], "loop",
           kind="index_loop", idiom="compare", early="data")],
      "R-RW-6 two-pointer converging: single pass")
idiom("I53", "neighbors_diff_loop", "Index loop from 1 appending a[i] - a[i-1].", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite sequenced"), src("sink", CG, "append")], "loop",
           kind="index_loop")],
      "R-RW-7 constant offset buffer; Clippy L4")
idiom("I54", "hand_binary_search", "Hand-written binary search with lo/hi/mid returning a boolean.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "multi random exact sorted")], "loop", kind="index_loop",
           idiom="binary_search", early="data")],
      "R-IDIOM binary_search")
idiom("I55", "compaction_two_cursor", "Remove zeros in place with read and write indices; return new length.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("inout", CG, "multi finite assign sequenced", wb=True)], "loop",
           kind="index_loop")],
      "two pointers same direction (R-PASS-4)")
idiom("I56", "nested_arrays_sum", "Sum of an array of arrays via nested index loops m[i][j].", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="index_loop",
           body="order_free_inner_loop"),
       rec("b", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="index_loop", idiom="fold")],
      "R-UNIT-3 nested subscripts are two sites")
idiom("I57", "dense_storage_order", "Sum of a dense 2-D array visited in storage order (flat row-major; Julia Matrix column-major).",
      nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="index_loop", nest=2,
           idiom="fold", overrides={"julia": {"sources.0.class": "multidim_array"}})],
      "loop nest jointly indexing one source")
idiom("I58", "dense_cross_order", "Sum of a dense 2-D array visited against storage order.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "restartable random finite")], "loop", kind="index_loop", nest=2,
           idiom="fold", overrides={"julia": {"sources.0.class": "multidim_array"}})],
      "cross-order nest: random + restartable")
idiom("I59", "erase_while_iterating", "Erase elements satisfying a predicate while traversing (erase returns the next position / index not advanced).",
      nat(),
      [rec("a", "loop", [("for_each", T)], [src("inout", CG, "finite structural")], "loop")],
      "R-LOOP-5; C++ cursor loop, others index loop")
idiom("I60", "insert_dup_index", "Insert a copy after every element satisfying a predicate, index adjusted by 2.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("inout", CG, "finite structural sequenced")], "loop", kind="index_loop")],
      "insert while traversing, stability none")
idiom("I61", "list_insert_stable", "Insert before each matching element of a linked list keeping the iterator.",
      nat(rust="n:LinkedList cursors are unstable", swift="n:no linked list in the standard library",
          julia="n:no linked list in Base"),
      [rec("a", "loop", [("for_each", T)], [src("inout", "linked_list", "finite stable structural sequenced")], "loop",
           kind="cursor_loop")],
      "R-STAB stable")
idiom("I62", "mean_variance_twice", "Mean then variance of doubles: a size query and two loops over the same array.", nat(),
      [rec("a", "access", [("size", T)], [src("input", CG, "exact")], "scalar", kind="access"),
       rec("b", "loop", [("for_each", T)], [src("input", CG, "restartable finite sequenced")], "loop", kind="foreach_loop",
           idiom="fold", retrav="g1"),
       rec("c", "loop", [("for_each", T)], [src("input", CG, "restartable finite sequenced")], "loop", kind="foreach_loop",
           idiom="fold", retrav="g1")],
      "loop that traverses twice (R-PASS-2), size taken separately (R-UNIT-5)")
idiom("I63", "len_bound_absorbed", "n = len(a) computed before an index loop and used only as its bound.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="index_loop", idiom="fold")],
      "R-UNIT-5 absorption; trap: no separate size site")
idiom("I64", "cursor_loop_explicit", "Explicit iterator loop (begin/end, next(), iterate) summing integers.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="cursor_loop", idiom="fold")],
      "cursor loop")
idiom("I65", "c_string_sentinel", "Count characters of a NUL-terminated C string with a pointer loop.",
      nat(rust="n:no natural C-string loop", swift="n:no natural C-string loop", julia="n:no natural C-string loop"),
      [rec("a", "loop", [("for_each", T)], [src("input", "string", "finite")], "loop", kind="cursor_loop", idiom="count")],
      "sentinel-terminated source: provided size none")
idiom("I66", "subrange_sum_const_ends", "Sum of all elements except the first and the last.", nat(),
      [rec("a", "library", [("drop", "lazy"), ("drop_last", "lazy"), ("fold", T)], [src("input", CG, "finite sequenced")], "scalar")],
      "C++ iterator-pair arithmetic, R-CANON-7; trap: not random access")
idiom("I67", "kth_character", "The k-th character of a string, k a runtime value.", nat(),
      [rec("a", None, [("index_read", T, VAR)], [src("input", "string", "")], "scalar",
           overrides={"cpp": {"sources.0.required": "random"},
                      "rust": {"stages": [("nth", T, VAR)]}})],
      "Swift index(_:offsetBy:); R-ACC-1 on a sequential source (codebook 8.3)")
idiom("I68", "insertion_sort", "Hand-written insertion sort: outer forward loop, inner backward loop shifting elements.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "restartable finite sequenced")], "loop", kind="index_loop",
           retrav="g1"),
       rec("b", "loop", [("for_each", T)], [src("inout", CG, "restartable reverse_step assign sequenced", wb=True)], "loop",
           kind="index_loop", early="data", retrav="g1")],
      "reverse_step from an interior position")
idiom("I69", "pass_to_c_api", "Pass the array's storage as pointer + length to a project function.", nat(),
      [rec("a", "access", [("raw_view", T)], [src("input", CG, "contiguous exact reference")], "position",
           kind="access", escapes=True, escape_kinds=["passed_unknown"],
           overrides={"julia": {"ctx.macro": "argument"}})],
      "contiguous, reference; v2: raw_view consumption is position (R-RESULT)")
idiom("I70", "collect_refs", "Collect references/pointers to the elements satisfying a predicate.",
      nat(swift="n:Swift has no element references", julia="n:Julia arrays yield values"),
      [rec("a", None, [("filter", "eager")], [src("input", CG, "finite reference sequenced")], "materialize", into=CG,
           overrides={"cpp": {"stages": [("for_each", T)], "sources+": [src("sink", CG, "append")],
                              "mode": "loop", "into": None}})],
      "element reference required; C++ natural form is a loop")
idiom("I71", "bitvector_count", "Count set bits of a packed bit array.",
      nat(rust="n:no packed bit vector in std", swift="n:no packed bit vector in the standard library"),
      [rec("a", "library", [("count", T)], [src("input", "bit_array", "finite")], "scalar")], "proxy provided")
idiom("I72", "compare_substring_positions", "Which of two substrings occurs first in a string?", nat(),
      [rec("a", "library", [("search_subseq", T)],
           [src("input", "string", "multi ordered sequenced"), src("input", "string", "multi sequenced")], "scalar",
           early="data", ctx={"text_op": True}, retrav="g1"),
       rec("b", "library", [("search_subseq", T)],
           [src("input", "string", "multi ordered sequenced"), src("input", "string", "multi sequenced")], "scalar",
           early="data", ctx={"text_op": True}, retrav="g1")],
      "position ordered required (R-POS-2)")
idiom("I73", "string_contains_char", "Does a string contain a given character?", nat(),
      [rec("a", "library", [("contains", T)], [src("input", "string", "")], "scalar", early="data")],
      "R-CANON-1 find != npos; trap")
idiom("I74", "sorted_intersection", "Intersection of two sorted sequences of unique integers into an array.",
      nat(swift="n:no sorted set algebra in the standard library", julia="n:Base intersect is hash-based"),
      [rec("a", "library", [("merge", T)],
           [src("input", CG, "sorted"), src("input", CG, "sorted"), src("sink", CG, "append")], "materialize",
           into=CG, early="data", joint={"finiteness": "any"},
           overrides={"rust": {"sources.0.class": "sorted_set", "sources.1.class": "sorted_set", "sources-": [2],
                               "stages": [("merge", "eager")], "mode": "materialize", "into": CG}})],
      "merge: order sorted; joint finiteness")
idiom("I75", "parallel_map", "Parallel element-wise map from one array into an existing output array.",
      nat(rust="n:no parallel iteration in std (rayon is a crate)",
          swift="n:concurrentPerform writing a shared array is not natural under strict concurrency"),
      [rec("a", None, [("map", "in_place")],
           [src("input", CG, "multi random exact"), src("sink", CG, "multi random exact assign")], "in_place",
           execution="parallel",
           overrides={"julia": {"stages": [("for_each", T)], "mode": "loop", "ctx.macro": "argument",
                                "idiom": "map"}})],
      "R-PAR (judgement J10); v2: Julia loop form is idiom map (engine view G3)")
idiom("I76", "async_stream_sum", "Sum the integers delivered by an asynchronous stream.",
      nat(cpp="n:no async sequence in std", rust="n:no async iteration in std", julia="n:Channel iteration is synchronous"),
      [rec("a", "loop", [("for_each", T)], [src("input", "generator", "finite")], "loop", kind="foreach_loop",
           idiom="fold", execution="async")],
      "execution async")
idiom("I77", "recursive_sum", "Recursive sum: head plus sum of the tail slice.", nat(),
      [rec("a", "recursion", [("for_each", T)], [src("input", "slice_view", "finite")], "scalar", kind="recursion",
           idiom="fold", overrides={"julia": {"sources.0.class": CG}})],
      "R-REC constant drop from the front")
idiom("I78", "recursive_max_split", "Recursive maximum by splitting at the midpoint.", nat(),
      [rec("a", "recursion", [("for_each", T)], [src("input", "slice_view", "multi random exact")], "scalar",
           kind="recursion", overrides={"julia": {"sources.0.class": CG}})],
      "R-REC midpoint split")
idiom("I79", "broadcast_axpy_inplace", "y := a*x + y element-wise, in place (a scalar).", nat(),
      [rec("a", None, [("zip", "lazy"), ("map", "in_place")],
           [src("inout", CG, "finite assign"), src("input", CG, "finite")], "in_place",
           overrides={"rust": {"stages": [("zip", "lazy"), ("for_each", T)], "mode": "loop"},
                      "swift": {"stages": [("for_each", T)], "mode": "loop"},
                      "julia": {"kind": "broadcast"}})],
      "Julia fused broadcast; kinds differ across languages")
idiom("I80", "broadcast_scalar_map", "Add 1 to every element producing a new array.", nat(),
      [rec("a", "library", [("map", "eager")], [src("input", CG, "finite sequenced")], "materialize", into=CG,
           overrides={"julia": {"kind": "broadcast", "sources.0.required": "finite"}})],
      "Julia v .+ 1: scalar is not a source; v2: a broadcast is positional (O2, none), the maps of the other languages enumerative (O4)")
idiom("I81", "skip_absent_sum", "Sum of the present values of an array of optional/missing integers.", nat(),
      [rec("a", "library", [("filter_map", "lazy"), ("fold", T)], [src("input", CG, "finite")], "scalar")],
      "Julia skipmissing (shares parent indices, no cache), R-CANON-11")
idiom("I82", "eachline_reverse", "Process the lines of a file from last to first.",
      nat(cpp="n:streams are not reversible", rust="n:BufRead::lines is not double-ended",
          swift="n:no reversible line reader"),
      [rec("a", "loop", [("reverse", "lazy"), ("for_each", T)],
           [src("input", "io", "reverse_only finite sequenced"), src("sink", CG, "append")],
           "loop", kind="foreach_loop", idiom="map")],
      "single pass yet reversible (Julia eachline)")
idiom("I83", "heterogeneous_tuple_trap", "Map a function over a heterogeneous tuple: not a site.",
      nat(rust="n:tuples have no map", swift="n:tuples have no map"), [],
      "R-EXCL-4; trap")
idiom("I84", "ntuple_map", "Map over a homogeneous fixed-size array/tuple producing a new one.",
      nat(cpp="n:std::array has no eager map; transform writes into a sink", swift="n:InlineArray is not a Sequence"),
      [rec("a", "library", [("map", "eager")], [src("input", "fixed_array", "finite sequenced")], "materialize",
           into="fixed_array")],
      "Julia NTuple is a site; contrast I83")
idiom("I85", "option_map_trap", "map over an optional value: not a site.", nat(julia="n:no Option type"), [],
      "R-EXCL-2; trap")
idiom("I86", "keyed_lookup_trap", "Look up a key in a map (find/get/subscript): not a site.", nat(), [],
      "R-EXCL-1; trap")
idiom("I87", "find_in_hashmap", "Find some key whose value exceeds a threshold by traversing a hash map.", nat(),
      [rec("a", "library", [("find", T)], [src("input", "hash_map", "sequenced")], "scalar", early="data")],
      "traversal of a map is a site; required sequenced > provided none (J11)")
idiom("I88", "hashmap_values_sum_loop", "For-each over a hash map summing integer values.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", "hash_map", "finite")], "loop", kind="foreach_loop",
           idiom="fold")],
      "order none on an unordered source")
idiom("I89", "sorted_map_keys", "Keys of a sorted map collected into an array.",
      nat(swift="n:no sorted map in the standard library", julia="n:no sorted dictionary in Base"),
      [rec("a", "library", [("map", "eager")], [src("input", "sorted_map", "finite sequenced")], "materialize", into=CG)],
      "provided sorted + distinct")
idiom("I90", "list_sum", "Sum of a linked list.",
      nat(swift="n:no linked list in the standard library", julia="n:no linked list in Base"),
      [rec("a", "library", [("fold", T)], [src("input", "linked_list", "finite")], "scalar")], "non-random source")
idiom("I91", "io_count_nonempty", "Count non-empty lines of a text stream.", nat(),
      [rec("a", None, [("count", T)], [src("input", "io", "finite")], "scalar",
           overrides={"cpp": {"stages": [("for_each", T)], "mode": "loop", "idiom": "count"},
                      "swift": {"stages": [("for_each", T)], "mode": "loop", "idiom": "count"}})],
      "I/O source single pass; construct not prescribed")
idiom("I92", "macro_argument_all", "Assert that all elements are positive (assertion macro where the language has one).", nat(),
      [rec("a", "library", [("any_all", T)], [src("input", CG, "")], "scalar", early="data", ctx={"macro": "argument"},
           overrides={"swift": {"ctx.macro": "none"}})],
      "R-CTX-MACRO argument")
idiom("I93", "macro_body_loop", "A project macro whose body loops over its argument, expanded twice: one record.",
      nat(swift="n:macros require a compiler plug-in package"),
      [rec("a", "loop", [("for_each", T)], [src("input", "unknown", "finite sequenced")], "loop", kind="foreach_loop",
           idiom="fold", ctx={"macro": "body"})],
      "R-CTX-MACRO body; one record per definition")
idiom("I94", "generic_overconstrained", "Generic sum whose declared constraint is random access/contiguous while the body only iterates; called once.",
      nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", "unknown", "finite", declared="DECL")], "loop",
           kind="foreach_loop", idiom="fold", ctx={"generic": True},
           overrides={"julia": {"sources.0.required": "finite sequenced"}}),
       rec("i", None, None, [src("input", CG, None)], None, record_type="instantiation")],
      "R-CTX-GENERIC; declared vs required; instantiation record")
idiom("I95", "generic_unconstrained_index", "Generic middle element: c[size(c)/2] with an unconstrained (or minimally constrained) parameter.",
      nat(rust="n:no indexable-container trait in std"),
      [rec("a", "access", [("index_read", T, VAR)],
           [src("input", "unknown", "random exact", declared="DECL", sem_exact=True)], "scalar", kind="access",
           ctx={"generic": True})],
      "R-ACC-CONV, absorbed size (R-UNIT-5)")
idiom("I96", "uninstantiated_sort", "Generic in-place sort of a parameter of unknown type that is never instantiated.",
      nat(rust="n:types are always resolved at the definition", swift="n:types are always resolved at the definition"),
      [rec("a", "library", [("sort", "in_place")],
           [src("inout", "unknown", "multi reverse_step random exact swap", declared="DECL")],
           "in_place", ctx={"generic": True},
           overrides={"julia": {"sources.0.required": "multi finite assign"}})],
      "call whose source type is unknown")
idiom("I97", "test_code_site", "For-each sum in test code.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="foreach_loop", idiom="fold",
           ctx={"code_role": "test"})],
      "R-CTX-ROLE")
idiom("I98", "vendored_site", "For-each sum in a vendored file.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="foreach_loop", idiom="fold",
           ctx={"vendored": True})],
      "R-CTX-VENDOR")
idiom("I99", "generated_site", "For-each sum in a generated file.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="foreach_loop", idiom="fold",
           ctx={"generated": True})],
      "R-CTX-GEN")
idiom("I100", "header_dedup", "Inline function with a loop in a header included by two translation units: one record.",
      nat(rust="n:no textual inclusion", swift="n:no textual inclusion", julia="n:no textual inclusion in practice"),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="foreach_loop", idiom="fold",
           ctx={"header": True})],
      "R-CTX-HEADER")
idiom("I101", "index_write_single", "Write one element at a runtime index.", nat(),
      [rec("a", "access", [("index_write", "in_place", VAR)], [src("sink", CG, "random assign")], "in_place", kind="access")],
      "index write")
idiom("I102", "swap_two", "Swap the elements at two runtime indices.", nat(),
      [rec("a", "access", [("swap_elements", "in_place", VAR)], [src("inout", CG, "multi random swap")], "in_place",
           kind="access")],
      "R-CANON-8, swap only")
idiom("I103", "slice_variable_sum", "Sum of the elements between two runtime indices.", nat(),
      [rec("a", "library", [("slice", "lazy"), ("fold", T)], [src("input", CG, "random sequenced")], "scalar", early="count")],
      "slice with variable bounds -> random (R-ACC-1)")
idiom("I104", "back_access", "Read the last element.", nat(),
      [rec("a", "access", [("back", T, LIT_END)], [src("input", CG, "reverse_only finite")], "scalar", kind="access")],
      "back; Julia v[end] (R-CANON-12)")
idiom("I105", "prealloc_then_fill", "Allocate an output of len(a) elements, then fill it by index with f(a[i]).", nat(),
      [rec("a", "access", [("size", T)], [src("input", CG, "exact")], "scalar", kind="access",
           overrides={"rust": {"ctx.macro": "argument"}}),
       rec("b", "loop", [("for_each", T)], [src("input", CG, "finite"), src("sink", CG, "assign")], "loop",
           kind="index_loop", idiom="map")],
      "length before traversal")
idiom("I106", "pop_back", "Remove the last element.", nat(),
      [rec("a", "access", [("erase", "in_place", LIT_END)], [src("inout", CG, "reverse_only finite structural")], "in_place",
           kind="access", overrides={"rust": {"mode": "scalar"}, "julia": {"mode": "scalar"}})],
      "structural at the back")
idiom("I107", "push_back", "Append one element.", nat(),
      [rec("a", "access", [("append", "in_place")], [src("sink", CG, "append")], "in_place", kind="access")], "append")
idiom("I108", "matrix_column_sums", "Column sums of a 2-D integer array with a library reduction over a dimension.",
      nat(cpp="n:no dimensional reduction in std", rust="n:no 2-D array in std", swift="n:no 2-D array in the standard library"),
      [rec("a", "library", [("fold", T)], [src("input", "multidim_array", "finite")], "materialize", into="multidim_array")],
      "Julia sum(A; dims=1)")
idiom("I109", "nested_pairs_loop", "Count pairs i<j with a[i]+a[j]==t via nested index loops over the same array.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "restartable finite")], "loop", kind="index_loop",
           retrav="g1", body="order_free_inner_loop"),
       rec("b", "loop", [("for_each", T)], [src("input", CG, "restartable finite")], "loop", kind="index_loop",
           idiom="count", retrav="g1")],
      "R-RW-11 restart, nested retraversal")
idiom("I110", "is_empty_check", "Branch on whether an array is empty.", nat(),
      [rec("a", "access", [("is_empty", T)], [src("input", CG, "")], "scalar", kind="access")], "is_empty")

# ================================================================ version 2 idioms (I111-I207)
# Each covers a rule changed or added in codebook v2; the pilot task that motivated it is
# cited in `covers` (pilot/labels/pilot-sites/<language>/tasks.jsonl).
SV = "slice_view"
STR = "string"
RB = "raw_buffer"
# ---- R-LOOP-4 bounds
idiom("I111", "bound_equals_creation_length",
      "Create an array of n ones in the function, then sum it with an index loop bounded by n (not a size query).",
      nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="index_loop", idiom="fold")],
      "R-LOOP-4.2 creation length: end reached (T31f2ca6dfd74, Ta2a519506254, T05c744e67931)")
idiom("I112", "bound_unrelated_prefix",
      "Sum the first n doubles of a buffer received with a separate length parameter (pointer and length where the language has raw pointers).",
      nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", RB, "sequenced")], "loop", kind="index_loop", idiom="fold",
           early="count",
           overrides={"rust": {"sources.0.class": SV}, "julia": {"sources.0.class": CG}})],
      "R-LOOP-4 prefix; raw_buffer class (T91bc4f289ad7, T9828d57c4069, Te9d623ee0e89); codebook 8.11")
# ---- slices
idiom("I113", "slice_local_multi",
      "Bind a slice v[lo..hi] to a local, sum it with a loop and add its length.", nat(),
      [rec("a", "access", [("slice", "lazy", {"lo": "variable", "hi": "variable"})], [src("input", CG, "random")], "view",
           kind="access"),
       rec("b", "loop", [("for_each", T)], [src("input", SV, "finite")], "loop", kind="foreach_loop", idiom="fold"),
       rec("c", "access", [("size", T)], [src("input", SV, "exact")], "scalar", kind="access")],
      "R-UNIT-2 v2 (slices not merged), R-UNIT-9 standalone slice (T335e1be70d1f, Tb1c2b587f839, T7b48ee1135a2)")
idiom("I114", "slice_passed_unknown", "Pass the slice v[k..] to a project-defined function.", nat(),
      [rec("a", "access", [("slice", "lazy", {"lo": "variable", "hi": "absent"})], [src("input", CG, "random")],
           "lazy_escape", kind="access", escapes=True, escape_kinds=["passed_unknown"])],
      "R-UNIT-9: standalone slice is an access site, early_exit none, escapes (Tfec7b724381e, Te04566118f25)")
idiom("I115", "whole_range_view_trap", "Pass a whole-range view of an array to a project-defined function: not a site.",
      nat(), [], "R-CANON-7 v2 / R-EXCL-12 whole-range identity view; trap (Tacfb5abb0595, T83df15b3dbd8, Tfa2b606a139c)")
idiom("I116", "const_bounds_slice_sum", "Sum of the elements at positions 2, 3, 4 (0-based) through a slice with two constant bounds.",
      nat(),
      [rec("a", "library", [("drop", "lazy", LIT), ("take", "lazy", LIT), ("fold", T)], [src("input", CG, "sequenced")],
           "scalar", early="count")],
      "R-CANON-7 v2 two constant bounds -> drop, take (Tc7ffc33cb6f7)")
# ---- raw views
idiom("I117", "raw_view_iso_c", "Length of a string through its C-string pointer passed to the ISO C strlen.",
      nat(rust="n:no C-string pointer API in std without the libc crate",
          swift="n:strlen needs the platform C module (Glibc), outside the standard library"),
      [rec("a", "access", [("raw_view", T)], [src("input", STR, "contiguous exact reference")], "position",
           kind="access")],
      "R-OP raw_view v2: consumption position, ISO C callee known, no escape (T4b9678e606de, T160785734e9c)")
idiom("I118", "implicit_pointer_bridge",
      "Hand an array to a C-style pointer parameter by implicit conversion (no spelled raw-view call).",
      nat(cpp="n:C++ spells data() or &v[0] (I69)", rust="n:Rust spells as_ptr (I69)"),
      [rec("a", "access", [("raw_view", T)], [src("input", CG, "contiguous exact reference")], "position",
           kind="access", escapes=True, escape_kinds=["passed_unknown"],
           overrides={"julia": {"escapes": False, "escape_kinds": None,
                                "sources.0.role": "sink", "sources.0.required": "contiguous exact assign reference"}})],
      "R-ACC-3 v2 implicit conversion, R-ANCHOR-8 (Tf1393240ee3b, T4c27253dae4b, Tdf6080f998e6)")
# ---- strings
idiom("I119", "string_concat_two", "Concatenate two strings into a new string.", nat(),
      [rec("a", "library", [("concat", "eager")], [src("input", STR, "finite sequenced"), src("input", STR, "finite sequenced")],
           "materialize", into=STR)],
      "R-CANON-20 string concatenation (Ted5b622ef1cc, T38614d3423ab, Tee9667bdaac1)")
idiom("I120", "string_concat_literal", "Append the literal suffix \".txt\" to a string, producing a new string.", nat(),
      [rec("a", "library", [("concat", "eager")], [src("input", STR, "finite sequenced")], "materialize", into=STR)],
      "R-CANON-20, R-SCOPE-TEXT v2: literal operand is a constant, not a source (Tee9667bdaac1, CB-string-star-concat)")
idiom("I121", "string_append_seq", "Extend a string in place by another string.",
      nat(julia="n:Julia strings are immutable (s * t is I119)"),
      [rec("a", "library", [("append", "in_place")], [src("sink", STR, "append"), src("input", STR, "finite sequenced")],
           "in_place")],
      "R-CANON-20, R-ACCESS: append of a sequence is a library site (T5784e7c3ba42, T03d1c7d96679)")
idiom("I122", "string_decode_ctor", "Decode a byte array into a new string.",
      nat(julia="n:String(v::Vector{UInt8}) takes ownership of the bytes in O(1) without traversal"),
      [rec("a", "library", [("collect", "eager")], [src("input", CG, "finite sequenced")], "materialize", into=STR,
           overrides={"rust": {"sources.0.class": SV}})],
      "R-EXCL-3 v2 boundary: decoding (change of element unit) is collect (Td5ccf374190a, T64b772aa3972, Tadfc693886b1)")
idiom("I123", "string_conversion_trap", "Convert a string view or substring to an owned string: not a site.", nat(), [],
      "R-EXCL-3 v2: same class and unit, named value; trap (T6a4f77ca862a, T890d946fc7f5)")
idiom("I124", "string_trim_owned", "Trim whitespace from both ends and return an owned string.",
      nat(cpp="n:no trim in the C++ standard library", swift="n:trimming needs Foundation"),
      [rec("a", "library", [("trim", "eager", {"ends": "both"})], [src("input", STR, "finite sequenced")], "materialize",
           into=STR, ctx={"text_op": True})],
      "R-CANON-22 trim, R-OP trim (Tee9667bdaac1)")
idiom("I125", "string_replace_eager", "Replace every occurrence of \"ab\" by \"x\" in a new string.",
      nat(cpp="n:no replace-all in the C++ standard library"),
      [rec("a", "library", [("replace", "eager")],
           [src("input", STR, "multi finite sequenced"), src("input", STR, "multi sequenced", pattern=True)],
           "materialize", into=STR, ctx={"text_op": True})],
      "R-OP replace (eager) (Td43da570c53f, T7717c3eaa74d)")
idiom("I126", "split_last", "The last comma-separated field of a string.",
      nat(cpp="n:views::split yields a forward range without last"),
      [rec("a", "library", [("split", "eager"), ("back", T)], [src("input", STR, "finite sequenced")], "scalar",
           ctx={"text_op": True},
           overrides={"rust": {"stages": [("split", "lazy"), ("back", T)],
                               "sources.0.required": "reverse_only finite sequenced"}})],
      "R-ORDER O5 v2: split and back in a pipeline; codebook 8.9 (T588ab9bd671f, Te4b3efba614f, T844e651b2628)")
idiom("I127", "broadcast_window", "Midpoints of adjacent elements with a dotted broadcast over two offset slices.",
      nat(cpp="n:Julia broadcast form", rust="n:Julia broadcast form", swift="n:Julia broadcast form"),
      [rec("a", "library", [("window", "lazy"), ("map", "eager")], [src("input", CG, "finite sequenced")], "materialize",
           into=CG, kind="broadcast")],
      "R-ORDER O2 v2: offsets differ, so window and O5 (Taf732d1d9172)")
# ---- retraversal
idiom("I128", "retraversal_branches", "Membership test in one branch and a predicate test in the other, on the same array.", nat(),
      [rec("a", "library", [("contains", T)], [src("input", CG, "restartable")], "scalar", early="data", retrav="g1"),
       rec("b", "library", [("any_all", T)], [src("input", CG, "restartable")], "scalar", early="data", retrav="g1")],
      "R-PASS-2 P2/P3 across branches (J13) (Td04eb21b210b, T7d2194e46fa2)")
idiom("I129", "nested_rerun_other_source", "Count equal pairs (x in a, y in b) with nested for-each loops.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="foreach_loop",
           body="order_free_inner_loop"),
       rec("b", "loop", [("for_each", T)], [src("input", CG, "restartable finite")], "loop", kind="foreach_loop",
           idiom="count")],
      "R-PASS-2 P4: inner loop re-run per outer element (T16782b4a9bae, T69b146b1b046, T8f814e37ed17)")
idiom("I130", "continued_cursor", "Skip leading zeros with one loop, then sum the rest with a second loop that continues the same cursor.",
      nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "sequenced")], "loop", kind="cursor_loop", early="data"),
       rec("b", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="cursor_loop", idiom="fold",
           overrides={"rust": {"kind": "foreach_loop"}})],
      "R-PASS-3a continuation: no multi, no equality, no group (T89646a234b99, Te9d623ee0e89)")
# ---- loop variables
idiom("I131", "secondary_cursor_compaction", "Copy the positive elements of a into out through a write counter advanced under a condition.",
      nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite sequenced"), src("sink", CG, "assign")], "loop",
           kind="index_loop", idiom="filter")],
      "R-UNIT-3a secondary cursor (T9959d4910ff7, Td037a2729063)")
idiom("I132", "foreach_var_index", "Sum a[idx] over the indices idx held in another array (for-each over the indices).",
      nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite"), src("input", CG, "random", positional=True)],
           "loop", kind="foreach_loop", idiom="fold")],
      "R-UNIT-3a element variables are loop variables; O3 v2 positional source (Tb0f42eabb029, T44124a6c839b)")
idiom("I133", "derived_local_index", "Sum a flat row-major array with a rows/cols nest through a local k = r*cols + c.",
      nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="index_loop", nest=2, idiom="fold")],
      "R-UNIT-3b substitution (T67e9bbb59f05, Tc2a76b2136f0)")
idiom("I134", "header_subscript_outer", "Sum an array of arrays with an index loop whose inner for-each header subscripts the outer index.",
      nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="index_loop",
           body="order_free_inner_loop"),
       rec("b", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="foreach_loop", idiom="fold")],
      "R-UNIT-3d header subscript by an outer variable (T0514d75df858)")
idiom("I135", "bounds_check_guard", "Return a[i] if i is within bounds, else 0.", nat(),
      [rec("a", "access", [("index_read", T, VAR)], [src("input", CG, "random exact", sem_exact=True)], "scalar",
           kind="access")],
      "R-UNIT-5 v2: guarding size query absorbed (T8f62bb29e895, Td08544fcccfb)")
idiom("I136", "erase_remove_two_statements", "Remove the negative elements with remove_if and erase written as two statements.",
      nat(rust="n:C++ idiom", swift="n:C++ idiom", julia="n:C++ idiom"),
      [rec("a", "library", [("retain", "in_place")], [src("inout", CG, "finite structural")], "in_place")],
      "R-CANON-2 v2 two-statement form (Ta88cccc1aefb)")
idiom("I137", "resize_vec", "Resize an array to n elements.", nat(swift="n:no resize in the Swift standard library"),
      [rec("a", "access", [("resize", "in_place")], [src("inout", CG, "structural")], "in_place", kind="access")],
      "resize op (v2) (T03d1c7d96679, T67e9bbb59f05, T4e400666bf92)")
idiom("I138", "find_first_of_set", "Position of the first space or tab in a string, returned.",
      nat(swift="n:set search is spelled with a closure (a separate site)", julia="n:set search is spelled with a closure"),
      [rec("a", "library", [("find", T)],
           [src("input", STR, "multi equality sequenced"), src("input", STR, "restartable", pattern=True)],
           "position", early="data", escapes=True, escape_kinds=["returned"], ctx={"text_op": True},
           overrides={"rust": {"sources.1.class": "fixed_array"}})],
      "R-OP find with a set argument (v2) (T606c69901a23)")
# ---- generics
idiom("I139", "generic_element_only", "Count the elements of an array whose element type is a type parameter.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="foreach_loop", idiom="count",
           ctx={"generic": False})],
      "R-CTX-GENERIC v2: element-only generic is concrete (T84c300569097, T9be34736e7e5, T0fe6adef88b3)")
idiom("I140", "as_ref_concrete_slice", "Sum through as_ref() of a parameter constrained by AsRef<[i32]>.",
      nat(cpp="n:Rust trait", swift="n:Rust trait", julia="n:Rust trait"),
      [rec("a", "library", [("fold", T)], [src("input", SV, "finite")], "scalar", ctx={"generic": False})],
      "R-CTX-GENERIC v2: a converting stage starts a concrete source (T893100fbb452, Taa52e2645b5c; engine C3)")
# ---- mutation through reference elements
idiom("I141", "reference_element_field_write", "Set a field of every object referenced by the elements of an array.",
      nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite sequenced")], "loop", kind="foreach_loop")],
      "R-MUT v2: writes through reference elements are not mutations; O6 closed list (T8f62bb29e895, T0e500335beda)")
# ---- exits
idiom("I142", "assert_in_loop", "Sum the elements while asserting that each is non-negative.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite sequenced")], "loop", kind="foreach_loop")],
      "R-EXIT v2: assertion failures are not exits (T38ada091fa09, Tea26ebfc1e9f)")
idiom("I143", "throwing_check_in_loop", "Sum the elements, throwing an error on the first negative element.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "sequenced")], "loop", kind="foreach_loop", early="data")],
      "R-EXIT v2: element-dependent throw is a data exit (Ted8ffb353233)")
idiom("I144", "infinite_source_loop", "Append every value of an unbounded counter to a log, forever.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", "integer_range", "sequenced", inf=True), src("sink", CG, "append")],
           "loop", kind="foreach_loop", idiom="map")],
      "R-SIZE-1 v2: provided infinite source needs no finite (T2c6f3acf698e)")
idiom("I145", "channel_drain", "Sum the values received from a channel until it is closed.",
      nat(cpp="n:no channel in the C++ standard library", swift="n:AsyncStream is I76"),
      [rec("a", "loop", [("for_each", T)], [src("input", "generator", "finite")], "loop", kind="cursor_loop", idiom="fold",
           overrides={"julia": {"kind": "foreach_loop"}})],
      "R-UNIT-3i draining loop (T09df50db0d70)")
# ---- exclusions and status
idiom("I146", "counting_foreach_trap", "Call a function three times through for_each over an integer range: not a site.",
      nat(), [], "R-EXCL-8 v2: counting for_each call; trap (T1dd75ffe70d2)")
idiom("I147", "repo_wrapper_call_trap", "Call a project-defined function named contains with an array argument: not a site.",
      nat(), [], "R-EXCL-7a v2: repository callee; trap (Tf679f9b75660, T24516721196b)")
idiom("I148", "user_method_trap", "Call a size-like method of a project type that is not a sequence: not a site.", nat(), [],
      "R-EXCL-7 v2; trap (T23e0fe13df65, T2688e9272473)")
idiom("I149", "flat_map_option", "Sum x-1 over the elements that do not underflow, with flat_map over an Option-returning closure.",
      nat(cpp="n:Rust form", swift="n:Swift spells compactMap (R-CANON-11 v1)", julia="n:no Option type"),
      [rec("a", "library", [("filter_map", "lazy"), ("fold", T)], [src("input", CG, "finite")], "scalar")],
      "R-CANON-11 v2 (T75522bc73a45, T6d2b7444a9e4)")
idiom("I150", "first_element", "Read the first element (Rust: the first character through nth(0)).", nat(),
      [rec("a", "access", [("front", T, LIT)], [src("input", CG, "")], "scalar", kind="access",
           overrides={"rust": {"sources.0.class": STR}})],
      "R-CANON-12 v2 nth(0), Julia v[1] on a Vector; access_class const_index (T06862bacbba9)")
idiom("I151", "const_index_named", "Read the element at a named compile-time constant index.", nat(),
      [rec("a", "access", [("index_read", T, CONST)], [src("input", CG, "")], "scalar", kind="access")],
      "R-ACCESS args.k constant; R-CANON-12 v2 named constants are not front (Tb1ef24baa028, T11187de39a33)")
idiom("I153", "last_of_forward_iterator", "Last running total of a scan (an iterator that is not double-ended).",
      nat(cpp="n:Rust form", swift="n:Rust form", julia="n:Rust form"),
      [rec("a", "library", [("scan", "lazy"), ("back", T)], [src("input", CG, "finite sequenced")], "scalar")],
      "R-DIR-5 v2: back on a forward-only source needs no reverse (Taeefc90d60ec)")
idiom("I154", "float_range_map", "Doubled values of the float range 0.0, 0.1, ..., 0.9.",
      nat(cpp="n:no float range in std", rust="n:no float range in std"),
      [rec("a", "library", [("map", "eager")], [src("input", "float_range", "finite sequenced")], "materialize", into=CG,
           overrides={"julia": {"kind": "comprehension"}})],
      "float_range class (v2) (T9dde10eef05c, Ta5b13716cb0f)")
idiom("I155", "sparse_sum", "Sum of a sparse matrix.",
      nat(cpp="n:no sparse matrix in std", rust="n:no sparse matrix in std", swift="n:no sparse matrix in std"),
      [rec("a", "library", [("fold", T)], [src("input", "sparse_array", "finite")], "scalar")],
      "sparse_array class (v2) (Teaed53399fe8, Tbaf22b9d4f4e)")
idiom("I156", "fixed_pair_record", "Read both fields of a two-element fixed array used as a record.",
      nat(swift="n:Swift tuples have no subscript; InlineArray is not a Sequence"),
      [rec("a", "access", [("front", T, LIT)], [src("input", "fixed_array", "")], "scalar", kind="access"),
       rec("b", "access", [("index_read", T, LIT)], [src("input", "fixed_array", "")], "scalar", kind="access")],
      "D-020 const_index access on a record-like fixed container; structure.extent (Te04566118f25)")
idiom("I157", "vararg_tuple_undetermined", "Last element of a vararg tuple whose element types are not visible.",
      nat(cpp="n:variadic templates are heterogeneous tuples (R-EXCL-4)", rust="n:no varargs",
          swift="n:variadic parameters are arrays"),
      [rec("a", "access", [("back", T, LIT_END)], [src("input", "unknown", "reverse_only finite")], "scalar",
           kind="access", status="undetermined", basis="tuple_homogeneity")],
      "R-STATUS-3, R-EXCL-4 v2 (Td55f89daefc5, Tb8fb5a3523f8)")
idiom("I158", "generic_method_undetermined", "Append 1 to a parameter of unconstrained generic type by a method call.",
      nat(rust="n:Rust generics are always constrained", swift="n:Swift generics are always constrained"),
      [rec("a", "access", [("append", "in_place")], [src("sink", "unknown", "append", declared="DECL")], "in_place",
           kind="access", ctx={"generic": True}, status="undetermined", basis="generic_unconstrained")],
      "R-STATUS-3 generic_unconstrained; R-STATUS-1.2 (a method name is no evidence)")
idiom("I159", "repo_type_positional_subscript", "Read element k of a project type that defines an integer subscript.",
      nat(),
      [rec("a", "access", [("index_read", T, VAR)], [src("input", "user_defined", "random")], "scalar", kind="access")],
      "R-STATUS-1.1 repository type with a positional subscript is a sequence (julia adjudication 18, T60ebcb743f9c)")
idiom("I160", "straight_line_cursor", "Difference of the first two elements read through one iterator advanced once.",
      nat(rust="n:Rust reads through next() on an iterator (Option)", swift="n:index-based", julia="n:no iterator variables"),
      [rec("a", "access", [("front", T, LIT)], [src("input", CG, "")], "scalar", kind="access"),
       rec("b", "access", [("index_read", T, LIT)], [src("input", CG, "")], "scalar", kind="access")],
      "R-UNIT-10 straight-line cursor, R-ANCHOR-9 (T3521ae248f8d)")
idiom("I161", "back_via_prev_end", "Last element read through the position before the end.",
      nat(julia="n:Julia spells v[end] (I104)"),
      [rec("a", "access", [("back", T, LIT_END)], [src("input", CG, "reverse_only finite")], "scalar", kind="access")],
      "R-CANON-12 v2 (T3521ae248f8d)")
idiom("I162", "gather_index_vector", "Gather v[idx] for an index vector idx into a new array.",
      nat(cpp="n:Julia form", rust="n:the closure body is its own site", swift="n:the closure body is its own site"),
      [rec("a", "library", [("map", "eager")], [src("input", CG, "finite sequenced"), src("input", CG, "random", positional=True)],
           "materialize", into=CG)],
      "R-CANON-17 gather (T4d9a9d9127f8, Tbaf22b9d4f4e)")
idiom("I163", "slice_assign_dest", "Copy a two-element array x into v at positions 2 and 3 (0-based).",
      nat(swift="n:range-subscript assignment can change the length (replaceSubrange: structural)"),
      [rec("a", "library", [("copy", "in_place")], [src("sink", CG, "assign"), src("input", CG, "finite sequenced")],
           "in_place")],
      "R-CANON-23 destination slice (T931207fdf027, Tde1ec5c5e5c2)")
idiom("I164", "merge_maps", "Insert all entries of one hash map into another.", nat(),
      [rec("a", "library", [("set_algebra", "in_place")], [src("sink", "hash_map", "structural"), src("input", "hash_map", "finite")],
           "in_place")],
      "R-OP set_algebra bulk insertion (v2) (T357342ea01ff, T8f430309c5c0)")
idiom("I165", "size_compare_zero", "Test whether an array is non-empty by comparing its size with 0.", nat(),
      [rec("a", "access", [("is_empty", T)], [src("input", CG, "")], "scalar", kind="access")],
      "R-CANON-14 v2 size compared with zero is is_empty")
idiom("I166", "lastindex_size", "Return lastindex(v) as a number.",
      nat(cpp="n:Julia function", rust="n:Julia function", swift="n:Julia function"),
      [rec("a", "access", [("size", T)], [src("input", CG, "exact")], "scalar", kind="access")],
      "R-CANON-14 v2 lastindex (T756e49c82150, T53989da3534a)")
idiom("I167", "splat_constructor", "Build a Dict from a vector of pairs by splatting.",
      nat(cpp="n:Julia splat", rust="n:Julia splat", swift="n:Julia splat"),
      [rec("a", "library", [("collect", "eager")], [src("input", CG, "finite")], "materialize", into="hash_map")],
      "R-CANON-19 splat into a constructor (T148ba7ac4e31, T9f7c0a9000b6)")
idiom("I168", "ref_deref_trap", "Read the value held in a Ref with r[]: not a site.",
      nat(cpp="n:Julia Ref", rust="n:Julia Ref", swift="n:Julia Ref"), [],
      "R-EXCL-2 v2: one-element box; trap (T17f625633391, T529d55ca0024)")
idiom("I169", "recursion_mismatch_exit", "Recursive prefix test: is p a prefix of s (stop at the first mismatch)?", nat(),
      [rec("a", "recursion", [("for_each", T)], [src("input", SV, "sequenced"), src("input", SV, "sequenced")], "scalar",
           kind="recursion", idiom="compare", early="data",
           overrides={"julia": {"sources.0.class": CG, "sources.1.class": CG}})],
      "R-REC v2: no finite with a data exit; R-IDIOM recursion compare (T2fb05528b98a)")
idiom("I170", "worklist_loop", "Process a stack until empty: pop the top, push half of it while it is above 1, count the steps.",
      nat(),
      [rec("a", "loop", [("for_each", T)], [src("inout", CG, "reverse_only finite append structural sequenced")], "loop",
           kind="cursor_loop")],
      "R-UNIT-3f worklist loop (T060964e21bdf)")
idiom("I171", "descending_interior_start", "Append a[s], a[s-1], ..., a[0] to an output, s a parameter.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "random sequenced"), src("sink", CG, "append")], "loop",
           kind="index_loop", idiom="map", early="count")],
      "R-DIR-6 v2: descending from an interior start is a jump (T57fcf112b767)")
idiom("I172", "modulo_wrap_neighbour", "Sum of a[i] * a[(i+1) mod n] around the array.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="index_loop", idiom="fold")],
      "R-LOOP-3a v2 wrap-around neighbour, no exact (Tc70b7f2d5544)")
idiom("I173", "reversed_lockstep", "Append a[i] + b[i] from the last index of a down to 0.", nat(),
      [rec("a", "loop", [("for_each", T)],
           [src("input", CG, "reverse_only finite sequenced"), src("input", CG, "reverse_only exact sequenced"),
            src("sink", CG, "append")], "loop", kind="index_loop", idiom="map")],
      "R-ZIP-REV v2 descending lockstep index loop (T7ea6150c2e3)")
idiom("I174", "stream_sink_copy", "Copy an array to an output stream through an ostream_iterator.",
      nat(rust="n:C++ idiom", swift="n:C++ idiom", julia="n:C++ idiom"),
      [rec("a", "library", [("copy", "in_place")], [src("input", CG, "finite sequenced"), src("sink", "io", "append")],
           "in_place")],
      "R-OP copy v2: stream sink (T7bebf0fa4844)")
idiom("I175", "escaping_loop_position", "Call a project-defined function with the array and each index.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite sequenced")], "loop", kind="index_loop",
           escapes=True, escape_kinds=["passed_unknown"])],
      "R-SCOPE v2: loops keep consumption loop; R-EXCL-8 v2 index passed with the source (T0ddfcc25d5ac, T181a96a13c45)")
idiom("I176", "conditional_compilation", "The same sum written in both branches of conditional compilation.",
      nat(rust="a:cfg attributes on two functions", julia="n:@static if is rare in application code"),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="foreach_loop", idiom="fold",
           ctx={"conditional": True}),
       rec("b", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="foreach_loop", idiom="fold",
           ctx={"conditional": True})],
      "R-CTX-COND (v2) (Tf4e375f2ac7e)")
idiom("I177", "example_dir_capitalised", "For-each sum in a file under an Examples/ directory (capitalised).", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="foreach_loop", idiom="fold",
           ctx={"code_role": "example"})],
      "R-CTX-ROLE v2 case-insensitive (T7481db67c550, T398bd6eb7dcc)")
idiom("I178", "cython_generated", "For-each sum in a file whose first line says Generated by Cython.",
      nat(rust="n:Cython emits C/C++", swift="n:Cython emits C/C++", julia="n:Cython emits C/C++"),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="foreach_loop", idiom="fold",
           ctx={"generated": True})],
      "R-CTX-GEN v2 (T7a63c7d05e12, T84b135d4e656)")
idiom("I179", "versioned_vendor_dir", "For-each sum in a bundled library directory named with a version (zfp-0.5.5).",
      nat(rust="n:bundled copies are crates in vendor/ (I98)", swift="n:bundled copies use vendor/ or Packages (I98)",
          julia="n:bundled copies are packages"),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="foreach_loop", idiom="fold",
           ctx={"vendored": True})],
      "R-CTX-VENDOR v2 versioned directory (Tc2a76b2136f0, Tdf1f066c4cf9)")
idiom("I180", "c_header_trap", "A loop in a pure-C header of a repository that has C sources: outside the population.",
      nat(rust="n:C/C++ headers", swift="n:C/C++ headers", julia="n:C/C++ headers"), [],
      "R-LANG-2 (v2): .h decided per file; trap (LANGUAGE-EXTENSION warnings in the pilot facts check)")

# ---- second v2 batch (rules without an idiom in the first batch)
idiom("I181", "key_range_erase_trap", "Erase all entries of one key from a multimap through equal_range: not a site.",
      nat(rust="n:no multimap in std", swift="n:no multimap in the standard library", julia="n:no multimap in Base"), [],
      "R-EXCL-1 v2 key-range erase; trap (T4b14b7962717)")
idiom("I182", "substring_copy", "Copy of the substring of length n starting at a runtime position.",
      nat(swift="n:Swift substrings are built from indices (String.Index), not offsets", julia="n:Julia spells it s[i:j] (byte indices) like I103"),
      [rec("a", "access", [("slice", "eager", {"lo": "variable", "hi": "variable"})], [src("input", STR, "random")],
           "materialize", into=STR, kind="access")],
      "R-CANON-16, R-UNIT-9 (T606c69901a23, T181a96a13c45)")
idiom("I183", "destructure_pair", "Destructure the first two elements of an array into two variables.",
      nat(swift="n:Swift arrays cannot be destructured"),
      [rec("a", "access", [("index_read", T, LIT)], [src("input", CG, "")], "scalar", kind="access",
           overrides={"cpp": {"sources.0.class": "fixed_array"}})],
      "R-UNIT-11 destructuring and slice patterns (Tc7f85b2645df)")
idiom("I184", "conditional_dataflow", "any() over one of two broadcasts chosen by a condition.",
      nat(cpp="n:Julia form", rust="n:Julia form", swift="n:Julia form"),
      [rec("a", "library", [("map", "eager")], [src("input", CG, "finite")], "materialize", into="bit_array", kind="broadcast"),
       rec("b", "library", [("map", "eager")], [src("input", CG, "finite")], "materialize", into="bit_array", kind="broadcast"),
       rec("c", "library", [("any_all", T)], [src("input", "bit_array", "")], "scalar", early="data")],
      "R-UNIT-12 conditional data flow (Td301670b04ce)")
idiom("I185", "shift_left_in_place", "Shift an array left by one in place: a[i] = a[i+1].", nat(),
      [rec("a", "loop", [("for_each", T)], [src("inout", CG, "multi finite assign sequenced", wb=True)], "loop",
           kind="index_loop")],
      "R-PASS-4a constant-offset write behind the read; R-LOOP-4.1 compensated bound (T1ccc9bb7ed3c)")
idiom("I186", "split_collect_pieces", "Split a string at commas and collect the pieces.",
      nat(cpp="n:views::split | ranges::to is not in libstdc++ 13"),
      [rec("a", "library", [("split", "eager")], [src("input", STR, "finite sequenced")], "materialize", into=CG,
           ctx={"text_op": True})],
      "R-ELEM v2: collected pieces are value; O5 split (Td43da570c53f, Tc7f85b2645df)")
idiom("I187", "text_case_map", "Upper-case copy of a string.", nat(cpp="n:std::toupper works per character (a loop)"),
      [rec("a", "library", [("flat_map", "eager")], [src("input", STR, "finite sequenced")], "materialize", into=STR,
           ctx={"text_op": True})],
      "R-CANON-21 text transformations (Tee9667bdaac1, T86f07e206c83)")
idiom("I188", "size_tuple_index", "Number of columns of a matrix through size(A)[2].",
      nat(cpp="n:Julia form", rust="n:Julia form", swift="n:Julia form"),
      [rec("a", "access", [("size", T)], [src("input", "multidim_array", "exact")], "scalar", kind="access")],
      "R-CANON-14 v2: size()[k] is one size site anchored on the [ (Ta53e9191704b)")
idiom("I189", "sorted_difference", "Elements of sorted a that are not in sorted b, into a new array.",
      nat(swift="n:no sorted set algebra in the standard library", julia="n:Base setdiff is hash-based"),
      [rec("a", "library", [("merge", T)], [src("input", CG, "finite sorted"), src("input", CG, "sorted"), src("sink", CG, "append")],
           "materialize", into=CG, early="data",
           overrides={"rust": {"sources.0.class": "sorted_set", "sources.1.class": "sorted_set", "sources-": [2],
                               "stages": [("merge", "eager")]}})],
      "R-OP merge v2: sorted difference (Tc388b84175b6)")
idiom("I191", "materialize_passed_on", "Pass a newly mapped array directly to a project function.",
      nat(cpp="n:ranges::to is not in libstdc++ 13"),
      [rec("a", "library", [("map", "eager")], [src("input", CG, "finite sequenced")], "materialize", into=CG)],
      "schema 5.4 v2: a new container passed on is materialize, not an escape (T4e6d6c8e31b3)")
idiom("I192", "eager_then_short_circuit", "Are two arrays equal element by element, through an eager comparison array and all().",
      nat(cpp="n:std::equal is the natural form (I-compare)", rust="n:iter().eq() is the natural form"),
      [rec("a", "library", [("zip", "lazy"), ("map", "eager"), ("any_all", T)],
           [src("input", CG, "finite"), src("input", CG, "finite")], "scalar",
           overrides={"swift": {"sources.0.required": "finite sequenced", "sources.1.required": "finite sequenced"}})],
      "R-EXIT v2: eager stage before a short-circuiting terminal; O2 broadcast vs O5 zip (Te9973ecad033)")
idiom("I195", "comprehension_prefix_sums", "Prefix sums by a comprehension over 1:length(v) summing v[1:i].",
      nat(cpp="n:Julia form", rust="n:Julia form", swift="n:Julia form"),
      [rec("a", "library", [("map", "eager")], [src("input", "integer_range", "finite sequenced")], "materialize", into=CG,
           kind="comprehension"),
       rec("b", "library", [("slice", "eager"), ("fold", T)], [src("input", CG, "restartable sequenced")], "scalar",
           early="count")],
      "R-UNIT-3c/3e comprehension variables, range subscripts start body sites, R-PASS-2 P4 (T99cdcd1abf8b)")
idiom("I196", "macro_expansion_code", "A macro that counts its expression's arguments with a loop run at expansion time.",
      nat(cpp="n:C++ macros are textual", rust="n:proc macros need a separate crate", swift="n:macros need a compiler plug-in"),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite")], "loop", kind="foreach_loop", idiom="count")],
      "R-CTX-MACRO v2: expansion-time code is macro none (Td8aa50433a8c, T3c0ef90ea49b)")
idiom("I197", "size_local_two_reads", "Difference of the last two elements, through a local holding the size.", nat(),
      [rec("a", "access", [("back", T, LIT_END)], [src("input", CG, "reverse_only finite")], "scalar", kind="access"),
       rec("b", "access", [("index_read", T, LIT_END)], [src("input", CG, "reverse_only finite")], "scalar", kind="access")],
      "R-UNIT-5 v2 (size local absorbed into both reads), R-CANON-12 by substitution (T4a0d7216416e)")
idiom("I198", "last_element_test_in_loop", "Copy an array, negating the last element, testing i against the size in the body.", nat(),
      [rec("a", "loop", [("for_each", T)], [src("input", CG, "finite sequenced"), src("sink", CG, "append")], "loop",
           kind="index_loop", idiom="map")],
      "R-UNIT-5 v2: last-element test inside the loop is end detection, no exact (Td08544fcccfb)")
idiom("I200", "regex_search", "Does a string contain a run of digits (regular expression)?",
      nat(rust="n:regular expressions are a crate (regex)"),
      [rec("a", "library", [("search_subseq", T)], [src("input", STR, "multi sequenced")], "scalar", early="data",
           ctx={"text_op": True})],
      "R-SCOPE-TEXT v2 regex: haystack only (Td0169151db69)")
idiom("I201", "parse_trap", "Parse an integer from a string: not a site.", nat(), [],
      "R-EXCL-5 v2 parsing; trap (Tee9667bdaac1 tryparse)")
idiom("I202", "linear_algebra_trap", "Matrix-vector product without dots: not a site.",
      nat(cpp="n:no linear algebra in std", rust="n:no linear algebra in std", swift="n:no linear algebra in std"), [],
      "R-EXCL-9; trap")
idiom("I207", "scatter_index_vector", "Set v[idx] to zero for an index vector idx with a dotted assignment.",
      nat(cpp="n:Julia form", rust="n:Julia form", swift="n:Julia form"),
      [rec("a", "library", [("fill", "in_place")], [src("input", CG, "finite"), src("sink", CG, "random assign")], "in_place",
           kind="broadcast")],
      "R-CANON-17 scatter (T5ba9284733c0)")

ALL = ["passes", "direction", "access", "size", "position", "stability", "mutation", "element", "order"]
UNCONSTRAINED = ("unconstrained", "", ALL)
# Declared constraints per idiom and language (codebook R-CTX-GENERIC 1, schema 7).
DECLARED = {}
DECLARED["I95"] = {"cpp": UNCONSTRAINED, "julia": UNCONSTRAINED,
                   "swift": ("C: RandomAccessCollection", "multi reverse_step random exact ordered",
                             ["stability", "mutation", "order"])}
DECLARED["I96"] = {"cpp": UNCONSTRAINED, "julia": UNCONSTRAINED}
DECLARED["I158"] = {"cpp": UNCONSTRAINED, "julia": UNCONSTRAINED}
DECLARED["I94"] = {
    "cpp": ("std::ranges::random_access_range R",
            "multi reverse_step random exact ordered", ["stability", "mutation", "element", "order"]),
    "rust": ("I: IntoIterator<Item = i32>, I::IntoIter: ExactSizeIterator + DoubleEndedIterator",
             "double_ended exact", ["stability", "order"]),
    "swift": ("C: RandomAccessCollection, C.Element == Int", "multi reverse_step random exact ordered",
              ["stability", "mutation", "order"]),
    "julia": ("xs::AbstractVector", "multi reverse_step random exact ordered sequenced", ["stability", "mutation"]),
}
