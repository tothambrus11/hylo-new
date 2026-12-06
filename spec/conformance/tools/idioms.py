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

ALL = ["passes", "direction", "access", "size", "position", "stability", "mutation", "element", "order"]
UNCONSTRAINED = ("unconstrained", "", ALL)
# Declared constraints per idiom and language (codebook R-CTX-GENERIC 1, schema 7).
DECLARED = {}
DECLARED["I95"] = {"cpp": UNCONSTRAINED, "julia": UNCONSTRAINED,
                   "swift": ("C: RandomAccessCollection", "multi reverse_step random exact ordered",
                             ["stability", "mutation", "order"])}
DECLARED["I96"] = {"cpp": UNCONSTRAINED, "julia": UNCONSTRAINED}
DECLARED["I94"] = {
    "cpp": ("std::ranges::random_access_range R",
            "multi reverse_step random exact ordered", ["stability", "mutation", "element", "order"]),
    "rust": ("S: AsRef<[i32]>", "multi reverse_step contiguous exact ordered sequenced reference", ["stability"]),
    "swift": ("C: RandomAccessCollection, C.Element == Int", "multi reverse_step random exact ordered",
              ["stability", "mutation", "order"]),
    "julia": ("xs::AbstractVector", "multi reverse_step random exact ordered sequenced", ["stability", "mutation"]),
}
