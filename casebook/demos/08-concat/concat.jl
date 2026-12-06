# Case 08: Julia. Iterators.flatten over a tuple (lazy) or vcat (eager); heterogeneous eltypes.
a = [1, 2]; s = Set([3]); r = 4:5
f = Iterators.flatten((a, s, r))
println("A. flatten((Vector, Set, UnitRange)): collect = $(collect(f)), eltype = $(eltype(f)), IteratorSize = $(Base.IteratorSize(f))")
g = Iterators.flatten(([1, 2], [3.5]))
println("   flatten((Vector{Int}, Vector{Float64})): eltype = $(eltype(g)), collect = $(collect(g))")
println("   vcat(1:2, [3.5]) = $(vcat(1:2, [3.5])) (eager, promotes)")
big = Iterators.flatten((0:typemax(Int)-1, 0:9))
println("B. length of flatten((0:typemax(Int)-1, 0:9)): ", try length(big) catch e; sprint(showerror, e)[1:min(end, 90)] end)
println("   length(0:typemax(Int)-1) + length(0:9) = $(length(0:typemax(Int)-1) + length(0:9)) (silent wraparound)")
