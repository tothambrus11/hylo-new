# Loads the Julia conformance files and calls every idiom once on small inputs, so that
# method errors (which Julia reports only at run time) are caught. Run:
#   julia --startup-file=no check.jl
include(joinpath(@__DIR__, "idioms.jl"))
using .ConformanceIdioms
const C = ConformanceIdioms
for f in ("test/test_idioms.jl", "vendor/vendored.jl", "gen/generated_sum.jl", "Examples/example_sum.jl")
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
 # spec v2 idioms (I144 loops forever by design and is not called)
 () -> C.idiom_I111_bound_equals_creation_length(4), () -> C.idiom_I112_bound_unrelated_prefix([1.0, 2.0, 3.0], 2),
 () -> C.idiom_I113_slice_local_multi(v(), 2, 4), () -> C.idiom_I114_slice_passed_unknown(v(), 3),
 () -> C.idiom_I115_whole_range_view_trap(v()), () -> C.idiom_I116_const_bounds_slice_sum(v()),
 () -> C.idiom_I117_raw_view_iso_c("abc"), () -> C.idiom_I118_implicit_pointer_bridge(Int32[1, 2]),
 () -> C.idiom_I119_string_concat_two("a", "b"), () -> C.idiom_I120_string_concat_literal("a"),
 () -> C.idiom_I123_string_conversion_trap(SubString("abc", 1, 2)), () -> C.idiom_I124_string_trim_owned(" a "),
 () -> C.idiom_I125_string_replace_eager("xaby"), () -> C.idiom_I126_split_last("a,b"),
 () -> C.idiom_I127_broadcast_window([1.0, 2.0, 4.0]), () -> C.idiom_I128_retraversal_branches(v(), true, 4),
 () -> C.idiom_I128_retraversal_branches(v(), false, 4), () -> C.idiom_I129_nested_rerun_other_source(v(), v()),
 () -> C.idiom_I130_continued_cursor([0, 0, 1, 2]), () -> C.idiom_I131_secondary_cursor_compaction(v(), zeros(Int, 8)),
 () -> C.idiom_I132_foreach_var_index(v(), [1, 3]), () -> C.idiom_I133_derived_local_index(v(), 4),
 () -> C.idiom_I134_header_subscript_outer([[1, 2], [3]]), () -> C.idiom_I135_bounds_check_guard(v(), 9),
 () -> C.idiom_I137_resize_vec(v(), 3), () -> C.idiom_I139_generic_element_only(["a", "b"]),
 () -> C.idiom_I141_reference_element_field_write([C.Win(1.0)]), () -> C.idiom_I142_assert_in_loop([1, 2]),
 () -> C.idiom_I143_throwing_check_in_loop([1, 2]),
 () -> (ch = Channel{Int}(3); put!(ch, 1); put!(ch, 2); close(ch); C.idiom_I145_channel_drain(ch)),
 () -> C.idiom_I146_counting_foreach_trap(), () -> C.idiom_I147_repo_wrapper_call_trap(v(), 4),
 () -> C.idiom_I148_user_method_trap(C.Counter(2)), () -> C.idiom_I150_first_element(v()), () -> C.idiom_I151_const_index_named(v()),
 () -> C.idiom_I154_float_range_map(), () -> C.idiom_I155_sparse_sum(C.sparse([1 0; 0 2])),
 () -> C.idiom_I156_fixed_pair_record(1, 2), () -> C.idiom_I157_vararg_tuple_undetermined(1, :a, "b"),
 () -> C.idiom_I158_generic_method_undetermined(Int[]), () -> C.idiom_I159_repo_type_positional_subscript(C.Ring([1, 2]), 3),
 () -> C.idiom_I162_gather_index_vector(v(), [2, 1]), () -> C.idiom_I163_slice_assign_dest(v(), [7, 8]),
 () -> C.idiom_I164_merge_maps(Dict(1 => 2), Dict(3 => 4)), () -> C.idiom_I165_size_compare_zero(v()),
 () -> C.idiom_I166_lastindex_size(v()), () -> C.idiom_I167_splat_constructor([1 => 2, 3 => 4]),
 () -> C.idiom_I168_ref_deref_trap(Ref(3)), () -> C.idiom_I169_recursion_mismatch_exit([3, -1], v()),
 () -> C.idiom_I170_worklist_loop([8, 3]), () -> C.idiom_I171_descending_interior_start(v(), 3, Int[]),
 () -> C.idiom_I172_modulo_wrap_neighbour(v()), () -> C.idiom_I173_reversed_lockstep(v(), v(), Int[]),
 () -> C.idiom_I175_escaping_loop_position(v()), () -> idiom_I177_example_dir_capitalised(v()),
 () -> C.idiom_I183_destructure_pair([1, 2]), () -> C.idiom_I184_conditional_dataflow(4, v(), v(), true),
 () -> C.idiom_I185_shift_left_in_place(v()), () -> C.idiom_I186_split_collect_pieces("a,b"), () -> C.idiom_I187_text_case_map("ab"),
 () -> C.idiom_I188_size_tuple_index([1 2; 3 4]), () -> C.idiom_I191_materialize_passed_on(v()),
 () -> C.idiom_I192_eager_then_short_circuit(v(), v()), () -> C.idiom_I195_comprehension_prefix_sums(v()),
 () -> C.idiom_I196_macro_expansion_code(), () -> C.idiom_I197_size_local_two_reads(v()),
 () -> C.idiom_I198_last_element_test_in_loop(v(), Int[]), () -> C.idiom_I200_regex_search("a1"), () -> C.idiom_I201_parse_trap("12"),
 () -> C.idiom_I202_linear_algebra_trap([1.0 0.0; 0.0 1.0], [1.0, 2.0]), () -> C.idiom_I207_scatter_index_vector(v(), [1, 2]),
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
