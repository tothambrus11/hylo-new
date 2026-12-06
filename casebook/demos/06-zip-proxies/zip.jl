# Case 06: Julia zip. Iteration only; in-place sorting of a zip is not defined.
k = [3, 1, 2]; v = [30, 10, 20]
z = zip(k, v)
println("A. IteratorSize(zip(k,v)) = $(Base.IteratorSize(z)); z isa AbstractArray: $(z isa AbstractArray)")
println("   IteratorSize(zip(k, countfrom())) = $(Base.IteratorSize(zip(k, Iterators.countfrom())))")
println("   collect(Iterators.reverse(zip(k, v))) = $(collect(Iterators.reverse(zip(k, v))))")
try sort!(zip(k, v)); println("   sort!(zip) worked") catch e; println("   sort!(zip(k, v)): ", typeof(e)) end
println("B. sort keys and values together via sortperm, then permute! both")
for n in (1000, 10000, 100000)
    keys = [(i * 7919) % n for i in 0:n-1]; vals = -keys
    p = sortperm(keys); permute!(keys, p); permute!(vals, p)
    println("   N=$n: sorted=$(issorted(keys)) pairs kept=$(vals == -keys); permutation of $(length(p)) indices")
end
