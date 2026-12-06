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

end # module
