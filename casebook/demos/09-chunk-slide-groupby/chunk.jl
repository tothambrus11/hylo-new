# Case 09: Julia Iterators.partition: views on arrays, buffered vectors on other iterators.
const reads = Ref(0)
rd(x) = (reads[] += 1; x)
println("A. partition(v, 3) on a Vector: element type and reads")
v = collect(1:7)
p = Iterators.partition(v, 3)
println("   eltype = $(eltype(p)); chunks = $(collect(p))")
println("B. partition over a generator (single pass): each chunk is a freshly filled Vector")
for n in (1000, 10000, 100000)
    reads[] = 0
    chunks = 0; for c in Iterators.partition((rd(x) for x in 1:n), 3); chunks += 1; end
    println("   N=$n: $chunks chunks, $(reads[]) source reads")
end
println("C. grouping consecutive runs has no Base adaptor; slide/windows has no Base adaptor (Julia $(VERSION))")
println("   isdefined(Iterators, :groupby) = $(isdefined(Iterators, :groupby)), isdefined(Iterators, :windows) = $(isdefined(Iterators, :windows))")
