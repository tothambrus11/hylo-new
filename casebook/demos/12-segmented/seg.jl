# Case 12: DataStructures.Deque (linked list of blocks) versus Vector. Minimum wall time per element.
using DataStructures
const sink = Ref(0)
function mintime(f, reps = 30); f(); best = Inf; for _ in 1:reps; best = min(best, @elapsed f()); end; best; end
for n in (10_000, 100_000, 1_000_000)
    d = Deque{Int}(); for i in 1:n÷2; push!(d, i); end; for i in 1:n÷2; pushfirst!(d, i); end
    v = collect(1:n)
    td = mintime(() -> (s = 0; for x in d; s += x; end; sink[] += s))
    tv = mintime(() -> (s = 0; for x in v; s += x; end; sink[] += s))
    println("n=$n: Deque for-loop $(round(td / n * 1e9; digits = 2)) ns/element; Vector $(round(tv / n * 1e9; digits = 2)) ns/element; blocksize $(d.blksize)")
end
println("Deque is an AbstractArray: $(Deque{Int}() isa AbstractArray); firstindex defined: $(hasmethod(firstindex, Tuple{Deque{Int}}))")
