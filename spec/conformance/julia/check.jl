# Loads the Julia conformance files and calls every idiom once on small inputs, so that
# method errors (which Julia reports only at run time) are caught. Run:
#   julia --startup-file=no check.jl
include(joinpath(@__DIR__, "idioms.jl"))
using .ConformanceIdioms
const C = ConformanceIdioms
for f in ("test/test_idioms.jl", "vendor/vendored.jl", "gen/generated_sum.jl")
    include(joinpath(@__DIR__, f))
end
v() = [3, -1, 4, 1, -5, 9, 2, 6]
recs() = [C.Rec(3, 1), C.Rec(1, 2), C.Rec(3, 3)]
calls = [
 () -> C.idiom_I01_sum_int(v()), () -> C.idiom_I02_fold_float_closure([1.0, 2.0]), () -> C.idiom_I03_count_if(v()),
 () -> C.idiom_I05_find_index_returned(v()), () -> C.idiom_I06_find_then_erase(v(), 4), () -> C.idiom_I07_any_negative(v()),
 () -> C.idiom_I08_contains_value(v(), 9), () -> C.idiom_I09_min_value(v()), () -> C.idiom_I10_max_by_key(recs()),
 () -> C.idiom_I11_sort_ints_in_place(v()), () -> C.idiom_I12_stable_sort_by_key(recs()), () -> C.idiom_I13_sorted_copy(v()),
 () -> C.idiom_I14_binary_search_contains(sort(v()), 4), () -> C.idiom_I15_sorted_insert(sort(v()), 5),
 () -> C.idiom_I16_reverse_in_place(v()), () -> C.idiom_I17_reverse_view_loop(v()), () -> C.idiom_I18_reverse_copy(v()),
 () -> C.idiom_I19_rotate_left_k(v(), 2), () -> C.idiom_I22_retain_if(v()), () -> C.idiom_I23_transform_in_place(v()),
 () -> C.idiom_I24_fill_zero(v()), () -> C.idiom_I25_append_all(v(), v()), () -> C.idiom_I26_zip_dot_int(v(), v()),
 () -> C.idiom_I27_zip_with_infinite_counter(v()), () -> C.idiom_I28_zip_reverse_loop(v(), v()), () -> C.idiom_I29_enumerate_loop(v()),
 () -> C.idiom_I30_take_from_infinite(), () -> C.idiom_I31_step_by_2_sum(v()), () -> C.idiom_I32_chunks_sum(v()),
 () -> C.idiom_I33_adjacent_diffs(v()), () -> C.idiom_I35_flatten_nested([[1, 2], [3]]), () -> C.idiom_I37_concat_loop(v(), v()),
 () -> C.idiom_I38_filter_map_collect(v()), () -> C.idiom_I39_lazy_multi_use(v()), () -> C.idiom_I41_lazy_filter_reversed_loop(v()),
 () -> C.idiom_I42_lazy_local_single_use(v()), () -> collect(C.idiom_I43_lazy_returned(v())), () -> C.idiom_I44_lazy_passed_unknown(v()),
 () -> C.idiom_I45_lazy_passed_library(v()), () -> C.idiom_I46_foreach_sum(v()), () -> C.idiom_I47_foreach_break_find(v(), 3),
 () -> C.idiom_I48_index_loop_read(v()), () -> C.idiom_I49_index_loop_lockstep(v(), zeros(Int, 8), v()), () -> C.idiom_I50_index_loop_stride(v()),
 () -> C.idiom_I51_index_loop_backward(v(), Int[]), () -> C.idiom_I52_palindrome_two_index([1, 2, 1]), () -> C.idiom_I53_neighbors_diff_loop(v(), Int[]),
 () -> C.idiom_I54_hand_binary_search(sort(v()), 4), () -> C.idiom_I55_compaction_two_cursor([0, 1, 0, 2]), () -> C.idiom_I56_nested_arrays_sum([[1, 2], [3]]),
 () -> C.idiom_I57_dense_storage_order([1 2; 3 4]), () -> C.idiom_I58_dense_cross_order([1 2; 3 4]), () -> C.idiom_I59_erase_while_iterating(v()),
 () -> C.idiom_I60_insert_dup_index(v()), () -> C.idiom_I62_mean_variance_twice([1.0, 2.0, 4.0]), () -> C.idiom_I63_len_bound_absorbed(v()),
 () -> C.idiom_I64_cursor_loop_explicit(v()), () -> C.idiom_I66_subrange_sum_const_ends(v()), () -> C.idiom_I67_kth_character("aé b", 3),
 () -> C.idiom_I68_insertion_sort(v()), () -> C.idiom_I69_pass_to_c_api(v()), () -> C.idiom_I71_bitvector_count(BitVector([1, 0, 1])),
 () -> C.idiom_I72_compare_substring_positions("xxabyycd"), () -> C.idiom_I73_string_contains_char("abc", 'b'),
 () -> C.idiom_I75_parallel_map([1.0, 2.0], zeros(2)), () -> C.idiom_I77_recursive_sum(v()), () -> C.idiom_I78_recursive_max_split(v()),
 () -> C.idiom_I79_broadcast_axpy_inplace(2.0, [1.0, 2.0], [1.0, 1.0]), () -> C.idiom_I80_broadcast_scalar_map(v()),
 () -> C.idiom_I81_skip_absent_sum(Union{Missing,Int}[1, missing, 3]),
 () -> (p = tempname(); write(p, "a\nb\nc\n"); r = open(C.idiom_I82_eachline_reverse, p); rm(p); r),
 () -> C.idiom_I83_heterogeneous_tuple_trap(), () -> C.idiom_I84_ntuple_map((1, 2, 3)), () -> C.idiom_I86_keyed_lookup_trap(Dict(1 => 2), 1),
 () -> C.idiom_I87_find_in_hashmap(Dict(1 => 2, 3 => 4), 3), () -> C.idiom_I88_hashmap_values_sum_loop(Dict(1 => 2)),
 () -> C.idiom_I91_io_count_nonempty(IOBuffer("a\n\nb\n")), () -> C.idiom_I92_macro_argument_all([1, 2]),
 () -> C.idiom_I93_macro_body_loop(v(), v()), () -> C.idiom_I94_generic_overconstrained(v()), () -> C.idiom_I95_generic_unconstrained_index(v()),
 () -> C.idiom_I101_index_write_single(v(), 2, 7), () -> C.idiom_I102_swap_two(v(), 1, 2), () -> C.idiom_I103_slice_variable_sum(v(), 2, 4),
 () -> C.idiom_I104_back_access(v()), () -> C.idiom_I105_prealloc_then_fill([1.0, 2.0]), () -> C.idiom_I106_pop_back(v()),
 () -> C.idiom_I107_push_back(v(), 1), () -> C.idiom_I108_matrix_column_sums([1 2; 3 4]), () -> C.idiom_I109_nested_pairs_loop(v(), 3),
 () -> C.idiom_I110_is_empty_check(v()),
 () -> idiom_I97_test_code_site(v()), () -> idiom_I98_vendored_site(v()), () -> idiom_I99_generated_site(v()),
]
nfail = 0
for (k, c) in enumerate(calls)
    try
        c()
    catch e
        global nfail += 1
        println("FAIL call #", k, ": ", sprint(showerror, e))
    end
end
println(length(calls), " calls, ", nfail, " failures")
exit(nfail == 0 ? 0 : 1)
