# Conformance corpus, Julia implementations (checked with Julia 1.13.4 by check.jl).
# One idiom per function; "SITE <id>.<record>" marks the line of each site's anchor token
# (schema.md section 2.2); "NOSITE <id>" marks traps; "HELPER-SITE" marks sites of helper
# functions that the comparison ignores.
# Arguments carry concrete types (Vector{Int}, ...) so that the sites are not generic
# definitions (codebook R-CTX-GENERIC: untyped or abstractly typed arguments make a Julia
# method generic). I94-I96 are deliberately generic.
# Context idioms: test/test_idioms.jl (I97), vendor/vendored.jl (I98), gen/generated_sum.jl (I99).
module ConformanceIdioms

struct Rec
    key::Int
    id::Int
end

idiom_I01_sum_int(v::Vector{Int}) = sum(v)  # SITE I01.a

idiom_I02_fold_float_closure(v::Vector{Float64}) = foldl((acc, x) -> acc * 0.5 + x, v; init = 0.0)  # SITE I02.a

idiom_I03_count_if(v::Vector{Int}) = count(>(0), v)  # SITE I03.a

# I04 find_element: no natural form (Base has no element-returning find; findfirst returns an index).

idiom_I05_find_index_returned(v::Vector{Int}) = findfirst(<(0), v)  # SITE I05.a

function idiom_I06_find_then_erase(v::Vector{Int}, x::Int)
    i = findfirst(==(x), v)  # SITE I06.a
    i === nothing || deleteat!(v, i)  # SITE I06.b
    return v
end

idiom_I07_any_negative(v::Vector{Int}) = any(<(0), v)  # SITE I07.a

idiom_I08_contains_value(v::Vector{Int}, x::Int) = x in v  # SITE I08.a

idiom_I09_min_value(v::Vector{Int}) = minimum(v)  # SITE I09.a

idiom_I10_max_by_key(v::Vector{Rec}) = argmax(r -> r.key, v)  # SITE I10.a

idiom_I11_sort_ints_in_place(v::Vector{Int}) = sort!(v)  # SITE I11.a

idiom_I12_stable_sort_by_key(v::Vector{Rec}) = sort!(v; by = r -> r.key)  # SITE I12.a

idiom_I13_sorted_copy(v::Vector{Int}) = sort(v)  # SITE I13.a

idiom_I14_binary_search_contains(v::Vector{Int}, x::Int) = insorted(x, v)  # SITE I14.a

function idiom_I15_sorted_insert(v::Vector{Int}, x::Int)
    i = searchsortedfirst(v, x)  # SITE I15.a
    insert!(v, i, x)  # SITE I15.b
end

idiom_I16_reverse_in_place(v::Vector{Int}) = reverse!(v)  # SITE I16.a

function idiom_I17_reverse_view_loop(v::Vector{Int})
    s = 0.0
    for x in Iterators.reverse(v)  # SITE I17.a
        s = s * 0.5 + x
    end
    return s
end

idiom_I18_reverse_copy(v::Vector{Int}) = reverse(v)  # SITE I18.a

idiom_I19_rotate_left_k(v::Vector{Int}, k::Int) = circshift!(v, -k)  # SITE I19.a

idiom_I22_retain_if(v::Vector{Int}) = filter!(>=(0), v)  # SITE I22.a

idiom_I23_transform_in_place(v::Vector{Int}) = map!(x -> 2x, v, v)  # SITE I23.a

idiom_I24_fill_zero(v::Vector{Int}) = fill!(v, 0)  # SITE I24.a

idiom_I25_append_all(b::Vector{Int}, a::Vector{Int}) = append!(b, a)  # SITE I25.a

idiom_I26_zip_dot_int(a::Vector{Int}, b::Vector{Int}) = sum(x * y for (x, y) in zip(a, b))  # SITE I26.a

idiom_I27_zip_with_infinite_counter(v::Vector{Int}) = collect(zip(v, Iterators.countfrom(1)))  # SITE I27.a

function idiom_I28_zip_reverse_loop(a::Vector{Int}, b::Vector{Int})
    s = 0.0
    for (x, y) in Iterators.reverse(zip(a, b))  # SITE I28.a
        s = s * 0.5 + x * y
    end
    return s
end

function idiom_I29_enumerate_loop(v::Vector{Int})
    s = 0
    for (i, x) in enumerate(v)  # SITE I29.a
        s += i * x
    end
    return s
end

idiom_I30_take_from_infinite() = collect(Iterators.take((x^2 for x in Iterators.countfrom(1)), 10))  # SITE I30.a

idiom_I31_step_by_2_sum(v::Vector{Int}) = sum(v[1:2:end])  # SITE I31.a

idiom_I32_chunks_sum(v::Vector{Int}) = [sum(c) for c in Iterators.partition(v, 3)]  # SITE I32.a I32.b

idiom_I33_adjacent_diffs(v::Vector{Int}) = diff(v)  # SITE I33.a

idiom_I35_flatten_nested(vv::Vector{Vector{Int}}) = collect(Iterators.flatten(vv))  # SITE I35.a

function idiom_I37_concat_loop(a::Vector{Int}, b::Vector{Int})
    s = 0.0
    for x in Iterators.flatten((a, b))  # SITE I37.a
        s = s * 0.5 + x
    end
    return s
end

idiom_I38_filter_map_collect(v::Vector{Int}) = [x^2 for x in v if iseven(x)]  # SITE I38.a

function idiom_I39_lazy_multi_use(v::Vector{Int})
    f = Iterators.filter(iseven, v)  # SITE I39.a
    c = count(Returns(true), f)
    s = sum(f; init = 0)
    return (c, s)
end

function idiom_I41_lazy_filter_reversed_loop(v::Vector{Int})
    s = 0.0
    for x in Iterators.reverse(Iterators.filter(>(0), v))  # SITE I41.a
        s = s * 0.5 + x
    end
    return s
end

function idiom_I42_lazy_local_single_use(v::Vector{Int})
    evens = Iterators.filter(iseven, v)
    s = 0.0
    for x in evens  # SITE I42.a
        s = s * 0.5 + x
    end
    return s
end

idiom_I43_lazy_returned(v::Vector{Int}) = (x^2 for x in v)  # SITE I43.a

project_helper(it) = sum(it; init = 0)  # HELPER-SITE (belongs to project_helper, not compared)

idiom_I44_lazy_passed_unknown(v::Vector{Int}) = project_helper(Iterators.filter(>(0), v))  # SITE I44.a

idiom_I45_lazy_passed_library(v::Vector{Int}) = sum(Iterators.filter(>(0), v); init = 0)  # SITE I45.a

function idiom_I46_foreach_sum(v::Vector{Int})
    s = 0
    for x in v  # SITE I46.a
        s += x
    end
    return s
end

function idiom_I47_foreach_break_find(v::Vector{Int}, t::Int)
    r = -1
    for x in v  # SITE I47.a
        if x > t
            r = x
            break
        end
    end
    return r
end

function idiom_I48_index_loop_read(a::Vector{Int})
    s = 0
    for i in eachindex(a)  # SITE I48.a
        s += a[i]
    end
    return s
end

function idiom_I49_index_loop_lockstep(a::Vector{Int}, c::Vector{Int}, b::Vector{Int})
    for i in eachindex(a)  # SITE I49.a
        c[i] = a[i] + b[i]
    end
    return c
end

function idiom_I50_index_loop_stride(a::Vector{Int})
    s = 0
    for i in 1:3:length(a)  # SITE I50.a
        s += a[i]
    end
    return s
end

function idiom_I51_index_loop_backward(a::Vector{Int}, out::Vector{Int})
    for i in reverse(eachindex(a))  # SITE I51.a
        push!(out, a[i])
    end
    return out
end

function idiom_I52_palindrome_two_index(a::Vector{Int})
    i, j = 1, length(a)
    while i < j  # SITE I52.a
        a[i] != a[j] && return false
        i += 1
        j -= 1
    end
    return true
end

function idiom_I53_neighbors_diff_loop(a::Vector{Int}, out::Vector{Int})
    for i in 2:length(a)  # SITE I53.a
        push!(out, a[i] - a[i-1])
    end
    return out
end

function idiom_I54_hand_binary_search(a::Vector{Int}, x::Int)
    lo, hi = 1, length(a) + 1
    while lo < hi  # SITE I54.a
        mid = lo + (hi - lo) ÷ 2
        a[mid] == x && return true
        if a[mid] < x
            lo = mid + 1
        else
            hi = mid
        end
    end
    return false
end

function idiom_I55_compaction_two_cursor(a::Vector{Int})
    w = 1
    for r in eachindex(a)  # SITE I55.a
        if a[r] != 0
            a[w] = a[r]
            w += 1
        end
    end
    return w - 1
end

function idiom_I56_nested_arrays_sum(m::Vector{Vector{Int}})
    s = 0
    for i in eachindex(m)  # SITE I56.a
        for j in eachindex(m[i])  # SITE I56.b
            s += m[i][j]
        end
    end
    return s
end

function idiom_I57_dense_storage_order(A::Matrix{Int})
    s = 0
    for j in axes(A, 2), i in axes(A, 1)  # SITE I57.a
        s += A[i, j]
    end
    return s
end

function idiom_I58_dense_cross_order(A::Matrix{Int})
    s = 0
    for i in axes(A, 1), j in axes(A, 2)  # SITE I58.a
        s += A[i, j]
    end
    return s
end

function idiom_I59_erase_while_iterating(v::Vector{Int})
    i = 1
    while i <= length(v)  # SITE I59.a
        if v[i] < 0
            deleteat!(v, i)
        else
            i += 1
        end
    end
    return v
end

function idiom_I60_insert_dup_index(v::Vector{Int})
    i = 1
    while i <= length(v)  # SITE I60.a
        if v[i] < 0
            insert!(v, i + 1, v[i])
            i += 2
        else
            i += 1
        end
    end
    return v
end

function idiom_I62_mean_variance_twice(v::Vector{Float64})
    n = length(v)  # SITE I62.a
    m = 0.0
    for x in v  # SITE I62.b
        m += x
    end
    m /= n
    s = 0.0
    for x in v  # SITE I62.c
        s += (x - m)^2
    end
    return s / n
end

function idiom_I63_len_bound_absorbed(a::Vector{Int})
    n = length(a)
    s = 0
    for i in 1:n  # SITE I63.a
        s += a[i]
    end
    return s
end

function idiom_I64_cursor_loop_explicit(v::Vector{Int})
    s = 0
    next = iterate(v)
    while next !== nothing  # SITE I64.a
        (x, st) = next
        s += x
        next = iterate(v, st)
    end
    return s
end

idiom_I66_subrange_sum_const_ends(v::Vector{Int}) = sum(@view v[2:end-1])  # SITE I66.a

idiom_I67_kth_character(s::String, k::Int) = s[nextind(s, 0, k)]  # SITE I67.a

function idiom_I68_insertion_sort(a::Vector{Int})
    for i in 2:length(a)  # SITE I68.a
        key = a[i]
        j = i
        while j > 1 && a[j-1] > key  # SITE I68.b
            a[j] = a[j-1]
            j -= 1
        end
        a[j] = key
    end
    return a
end

function c_sum(p::Ptr{Int}, n::Int)
    s = 0
    for i in 1:n  # HELPER-SITE (belongs to c_sum, not compared)
        s += unsafe_load(p, i)
    end
    return s
end

idiom_I69_pass_to_c_api(v::Vector{Int}) = GC.@preserve v c_sum(pointer(v), length(v))  # SITE I69.a

idiom_I71_bitvector_count(v::BitVector) = count(v)  # SITE I71.a

function idiom_I72_compare_substring_positions(s::String)
    r1 = findfirst("ab", s)  # SITE I72.a
    r2 = findfirst("cd", s)  # SITE I72.b
    (r1 === nothing || r2 === nothing) && return false
    return first(r1) < first(r2)
end

idiom_I73_string_contains_char(s::String, c::Char) = c in s  # SITE I73.a

function idiom_I75_parallel_map(a::Vector{Float64}, out::Vector{Float64})
    Threads.@threads for i in eachindex(a)  # SITE I75.a
        out[i] = a[i]^2
    end
    return out
end

idiom_I77_recursive_sum(v::Vector{Int}) = isempty(v) ? 0 : v[1] + idiom_I77_recursive_sum(v[2:end])  # SITE I77.a

function idiom_I78_recursive_max_split(v::Vector{Int})
    length(v) == 1 && return v[1]
    mid = length(v) ÷ 2
    return max(idiom_I78_recursive_max_split(v[1:mid]),  # SITE I78.a
               idiom_I78_recursive_max_split(v[mid+1:end]))
end

function idiom_I79_broadcast_axpy_inplace(a::Float64, x::Vector{Float64}, y::Vector{Float64})
    y .= a .* x .+ y  # SITE I79.a
    return y
end

idiom_I80_broadcast_scalar_map(v::Vector{Int}) = v .+ 1  # SITE I80.a

idiom_I81_skip_absent_sum(v::Vector{Union{Missing,Int}}) = sum(skipmissing(v); init = 0)  # SITE I81.a

function idiom_I82_eachline_reverse(io::IOStream)
    out = String[]
    for line in Iterators.reverse(eachline(io))  # SITE I82.a
        push!(out, line)
    end
    return out
end

idiom_I83_heterogeneous_tuple_trap() = map(x -> x * 2, (1, 2.0, 3))  # NOSITE I83

idiom_I84_ntuple_map(t::NTuple{3,Int}) = map(x -> 2x, t)  # SITE I84.a

idiom_I86_keyed_lookup_trap(d::Dict{Int,Int}, k::Int) = get(d, k, 0)  # NOSITE I86

idiom_I87_find_in_hashmap(d::Dict{Int,Int}, t::Int) = findfirst(>(t), d)  # SITE I87.a

function idiom_I88_hashmap_values_sum_loop(d::Dict{Int,Int})
    s = 0
    for (k, val) in d  # SITE I88.a
        s += val
    end
    return s
end

idiom_I91_io_count_nonempty(io::IO) = count(!=(""), eachline(io))  # SITE I91.a

idiom_I92_macro_argument_all(v::Vector{Int}) = @assert all(>(0), v)  # SITE I92.a

macro sumall(v)
    quote
        local s = 0
        for x in $(esc(v))  # SITE I93.a
            s += x
        end
        s
    end
end

idiom_I93_macro_body_loop(a::Vector{Int}, b::Vector{Int}) = @sumall(a) + @sumall(b)

function gsum(xs::AbstractVector)
    s = 0
    for x in xs  # SITE I94.a
        s += x
    end
    return s
end

idiom_I94_generic_overconstrained(v::Vector{Int}) = gsum(v)  # SITE I94.i

idiom_I95_generic_unconstrained_index(c) = c[length(c) ÷ 2 + 1]  # SITE I95.a

idiom_I96_uninstantiated_sort(xs) = sort!(xs)  # SITE I96.a

function idiom_I101_index_write_single(v::Vector{Int}, k::Int, x::Int)
    v[k] = x  # SITE I101.a
    return v
end

function idiom_I102_swap_two(v::Vector{Int}, i::Int, j::Int)
    v[i], v[j] = v[j], v[i]  # SITE I102.a
    return v
end

idiom_I103_slice_variable_sum(v::Vector{Int}, i::Int, j::Int) = sum(@view v[i:j])  # SITE I103.a

idiom_I104_back_access(v::Vector{Int}) = v[end]  # SITE I104.a

function idiom_I105_prealloc_then_fill(a::Vector{Float64})
    out = zeros(length(a))  # SITE I105.a
    for i in eachindex(a)  # SITE I105.b
        out[i] = a[i] * 2.0
    end
    return out
end

idiom_I106_pop_back(v::Vector{Int}) = pop!(v)  # SITE I106.a

idiom_I107_push_back(v::Vector{Int}, x::Int) = push!(v, x)  # SITE I107.a

idiom_I108_matrix_column_sums(A::Matrix{Int}) = sum(A; dims = 1)  # SITE I108.a

function idiom_I109_nested_pairs_loop(a::Vector{Int}, t::Int)
    n = 0
    for i in eachindex(a)  # SITE I109.a
        for j in i+1:length(a)  # SITE I109.b
            a[i] + a[j] == t && (n += 1)
        end
    end
    return n
end

idiom_I110_is_empty_check(v::Vector{Int}) = isempty(v) ? 0 : 1  # SITE I110.a


# ======================================================================== spec v2 idioms
# (I111-I207; each covers a codebook v2 rule, see ../catalogue.md)
using SparseArrays

function idiom_I111_bound_equals_creation_length(n::Int)
    a = ones(Int, n)
    s = 0
    for i in 1:n  # SITE I111.a
        s += a[i]
    end
    return s
end

function idiom_I112_bound_unrelated_prefix(a::Vector{Float64}, n::Int)
    s = 0.0
    for i in 1:n  # SITE I112.a
        s += a[i]
    end
    return s
end

function idiom_I113_slice_local_multi(v::Vector{Int}, lo::Int, hi::Int)
    s = @view v[lo:hi]  # SITE I113.a
    t = 0
    for x in s  # SITE I113.b
        t += x
    end
    return t + length(s)  # SITE I113.c
end

function consume_view(s::AbstractVector{Int})
    t = 0
    for x in s  # HELPER-SITE (belongs to consume_view, not compared)
        t += x
    end
    return t
end

idiom_I114_slice_passed_unknown(v::Vector{Int}, k::Int) = consume_view(@view v[k:end])  # SITE I114.a

idiom_I115_whole_range_view_trap(v::Vector{Int}) = consume_view(view(v, :))  # NOSITE I115

idiom_I116_const_bounds_slice_sum(v::Vector{Int}) = sum(@view v[3:5])  # SITE I116.a

idiom_I117_raw_view_iso_c(s::String) = ccall(:strlen, Csize_t, (Cstring,), s)  # SITE I117.a

function idiom_I118_implicit_pointer_bridge(v::Vector{Int32})
    ccall(:memset, Ptr{Cvoid}, (Ptr{Cvoid}, Cint, Csize_t), v, 0, sizeof(v))  # SITE I118.a
    return v
end

idiom_I119_string_concat_two(a::String, b::String) = a * b  # SITE I119.a

idiom_I120_string_concat_literal(s::String) = s * ".txt"  # SITE I120.a

idiom_I123_string_conversion_trap(sub::SubString{String}) = String(sub)  # NOSITE I123

idiom_I124_string_trim_owned(s::String) = String(strip(s))  # SITE I124.a

idiom_I125_string_replace_eager(s::String) = replace(s, "ab" => "x")  # SITE I125.a

idiom_I126_split_last(s::String) = String(last(split(s, ',')))  # SITE I126.a

idiom_I127_broadcast_window(b::Vector{Float64}) = (b[1:end-1] .+ b[2:end]) ./ 2  # SITE I127.a

function idiom_I128_retraversal_branches(a::Vector{Int}, c::Bool, x::Int)
    if c
        return x in a  # SITE I128.a
    end
    return any(>(x), a)  # SITE I128.b
end

function idiom_I129_nested_rerun_other_source(a::Vector{Int}, b::Vector{Int})
    n = 0
    for x in a  # SITE I129.a
        for y in b  # SITE I129.b
            if x == y
                n += 1
            end
        end
    end
    return n
end

function idiom_I130_continued_cursor(v::Vector{Int})
    y = iterate(v)
    while y !== nothing && y[1] == 0  # SITE I130.a
        y = iterate(v, y[2])
    end
    s = 0
    while y !== nothing  # SITE I130.b
        s += y[1]
        y = iterate(v, y[2])
    end
    return s
end

function idiom_I131_secondary_cursor_compaction(a::Vector{Int}, out::Vector{Int})
    k = 1
    for i in eachindex(a)  # SITE I131.a
        if a[i] > 0
            out[k] = a[i]
            k += 1
        end
    end
    return k - 1
end

function idiom_I132_foreach_var_index(a::Vector{Int}, idxs::Vector{Int})
    s = 0
    for idx in idxs  # SITE I132.a
        s += a[idx]
    end
    return s
end

function idiom_I133_derived_local_index(a::Vector{Int}, cols::Int)
    rows = length(a) ÷ cols
    s = 0
    for r in 1:rows  # SITE I133.a
        for c in 1:cols
            k = (r - 1) * cols + c
            s += a[k]
        end
    end
    return s
end

function idiom_I134_header_subscript_outer(m::Vector{Vector{Int}})
    s = 0
    for i in eachindex(m)  # SITE I134.a
        for x in m[i]  # SITE I134.b
            s += x
        end
    end
    return s
end

idiom_I135_bounds_check_guard(a::Vector{Int}, i::Int) = i <= length(a) ? a[i] : 0  # SITE I135.a

function idiom_I137_resize_vec(v::Vector{Int}, n::Int)
    resize!(v, n)  # SITE I137.a
    return v
end

function idiom_I139_generic_element_only(v::Vector{T}) where {T}
    n = 0
    for _ in v  # SITE I139.a
        n += 1
    end
    return n
end

mutable struct Win
    alpha::Float64
end

function idiom_I141_reference_element_field_write(ws::Vector{Win})
    for w in ws  # SITE I141.a
        w.alpha = 0.0
    end
    return ws
end

function idiom_I142_assert_in_loop(v::Vector{Int})
    s = 0
    for x in v  # SITE I142.a
        @assert x >= 0
        s += x
    end
    return s
end

function idiom_I143_throwing_check_in_loop(v::Vector{Int})
    s = 0
    for x in v  # SITE I143.a
        x < 0 && throw(ArgumentError("negative element"))
        s += x
    end
    return s
end

function idiom_I144_infinite_source_loop(log::Vector{Int})
    for n in Iterators.countfrom(0)  # SITE I144.a
        push!(log, n)
    end
end

function idiom_I145_channel_drain(ch::Channel{Int})
    s = 0
    for x in ch  # SITE I145.a
        s += x
    end
    return s
end

sink_call() = nothing
idiom_I146_counting_foreach_trap() = foreach(_ -> sink_call(), 1:3)  # NOSITE I146

contains_value(v::Vector{Int}, x::Int) = any(==(x), v)  # HELPER-SITE (belongs to contains_value, not compared)
idiom_I147_repo_wrapper_call_trap(v::Vector{Int}, x::Int) = contains_value(v, x)  # NOSITE I147

struct Counter
    n::Int
end
Base.length(c::Counter) = c.n
idiom_I148_user_method_trap(c::Counter) = length(c)  # NOSITE I148

idiom_I150_first_element(v::Vector{Int}) = v[1]  # SITE I150.a

const CENTER = 3
idiom_I151_const_index_named(v::Vector{Int}) = v[CENTER]  # SITE I151.a

idiom_I154_float_range_map() = [2x for x in 0.0:0.1:0.9]  # SITE I154.a

idiom_I155_sparse_sum(A::SparseMatrixCSC{Int,Int}) = sum(A)  # SITE I155.a

function idiom_I156_fixed_pair_record(lo::Int, len::Int)
    sp = (lo, len)
    a = sp[1]  # SITE I156.a
    b = sp[2]  # SITE I156.b
    return a + b
end

idiom_I157_vararg_tuple_undetermined(args...) = args[end]  # SITE I157.a

idiom_I158_generic_method_undetermined(x) = push!(x, 1)  # SITE I158.a

struct Ring
    d::Vector{Int}
end
Base.getindex(r::Ring, i::Int) = r.d[mod1(i, length(r.d))]  # HELPER-SITE (belongs to Ring, not compared)
idiom_I159_repo_type_positional_subscript(r::Ring, k::Int) = r[k]  # SITE I159.a

idiom_I162_gather_index_vector(v::Vector{Int}, idx::Vector{Int}) = v[idx]  # SITE I162.a

function idiom_I163_slice_assign_dest(v::Vector{Int}, x::Vector{Int})
    v[3:4] = x  # SITE I163.a
    return v
end

function idiom_I164_merge_maps(d1::Dict{Int,Int}, d2::Dict{Int,Int})
    merge!(d1, d2)  # SITE I164.a
    return d1
end

idiom_I165_size_compare_zero(v::Vector{Int}) = length(v) > 0  # SITE I165.a

idiom_I166_lastindex_size(v::Vector{Int}) = lastindex(v)  # SITE I166.a

idiom_I167_splat_constructor(ps::Vector{Pair{Int,Int}}) = Dict(ps...)  # SITE I167.a

idiom_I168_ref_deref_trap(r::Base.RefValue{Int}) = r[]  # NOSITE I168

function is_prefix(p::Vector{Int}, s::Vector{Int})
    isempty(p) && return true
    (isempty(s) || p[1] != s[1]) && return false
    return is_prefix(p[2:end], s[2:end])  # SITE I169.a
end
idiom_I169_recursion_mismatch_exit(p::Vector{Int}, s::Vector{Int}) = is_prefix(p, s)

function idiom_I170_worklist_loop(st::Vector{Int})
    n = 0
    while !isempty(st)  # SITE I170.a
        x = pop!(st)
        x > 1 && push!(st, x ÷ 2)
        n += 1
    end
    return n
end

function idiom_I171_descending_interior_start(a::Vector{Int}, s::Int, out::Vector{Int})
    for i in s:-1:1  # SITE I171.a
        push!(out, a[i])
    end
    return out
end

function idiom_I172_modulo_wrap_neighbour(a::Vector{Int})
    n = length(a)
    s = 0
    for i in 1:n  # SITE I172.a
        s += a[i] * a[mod1(i + 1, n)]
    end
    return s
end

function idiom_I173_reversed_lockstep(a::Vector{Int}, b::Vector{Int}, out::Vector{Int})
    for i in length(a):-1:1  # SITE I173.a
        push!(out, a[i] + b[i])
    end
    return out
end

use_at(v::Vector{Int}, i::Int) = nothing
function idiom_I175_escaping_loop_position(v::Vector{Int})
    for i in eachindex(v)  # SITE I175.a
        use_at(v, i)
    end
end


function idiom_I183_destructure_pair(v::Vector{Int})
    a, b = v  # SITE I183.a
    return a + b
end

idiom_I184_conditional_dataflow(x::Int, a::Vector{Int}, b::Vector{Int}, c::Bool) = any(c ? a .== x : b .== x)  # SITE I184.a I184.b I184.c

function idiom_I185_shift_left_in_place(a::Vector{Int})
    for i in 1:length(a)-1  # SITE I185.a
        a[i] = a[i+1]
    end
    return a
end

idiom_I186_split_collect_pieces(s::String) = split(s, ',')  # SITE I186.a

idiom_I187_text_case_map(s::String) = uppercase(s)  # SITE I187.a

idiom_I188_size_tuple_index(A::Matrix{Int}) = size(A)[2]  # SITE I188.a

consume_vector(v::Vector{Int}) = length(v)
idiom_I191_materialize_passed_on(v::Vector{Int}) = consume_vector(map(x -> x + 1, v))  # SITE I191.a

idiom_I192_eager_then_short_circuit(a::Vector{Int}, b::Vector{Int}) = all(a .== b)  # SITE I192.a

idiom_I195_comprehension_prefix_sums(v::Vector{Int}) = [sum(v[1:i]) for i in 1:length(v)]  # SITE I195.a I195.b

macro count_args(ex)
    n = 0
    for a in ex.args  # SITE I196.a
        n += 1
    end
    return n
end
idiom_I196_macro_expansion_code() = @count_args f(1, 2)

function idiom_I197_size_local_two_reads(v::Vector{Int})
    n = length(v)
    return v[n] - v[n-1]  # SITE I197.a I197.b
end

function idiom_I198_last_element_test_in_loop(a::Vector{Int}, out::Vector{Int})
    for i in eachindex(a)  # SITE I198.a
        push!(out, i < length(a) ? a[i] : -a[i])
    end
    return out
end

idiom_I200_regex_search(s::String) = occursin(r"[0-9]+", s)  # SITE I200.a

idiom_I201_parse_trap(s::String) = parse(Int, s)  # NOSITE I201

idiom_I202_linear_algebra_trap(A::Matrix{Float64}, x::Vector{Float64}) = A * x  # NOSITE I202

function idiom_I207_scatter_index_vector(v::Vector{Int}, idx::Vector{Int})
    v[idx] .= 0  # SITE I207.a
    return v
end

end # module
