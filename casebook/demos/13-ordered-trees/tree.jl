# Case 13: DataStructures SortedSet with semitokens. Minimum wall time (timing, not a count).
using DataStructures
const sink = Ref(0)
function mintime(f, reps = 20); f(); best = Inf; for _ in 1:reps; best = min(best, @elapsed f()); end; best; end
for n in (10_000, 100_000, 1_000_000)
    s = SortedSet{Int}(0:n-1)
    trav = mintime(() -> (t = 0; for x in s; t += x; end; sink[] += t))
    st = startof(s)
    step = mintime(() -> (tok = st; for _ in 1:1000; tok = advance((s, tok)); end; sink[] += deref((s, tok))), 50)
    jump = mintime(() -> (sink[] += deref((s, searchsortedfirst(s, n ÷ 2)))), 200)
    println("n=$n: full traversal $(round(trav / n * 1e9; digits = 2)) ns/element; advance x1000 from start $(round(step / 1000 * 1e9; digits = 2)) ns/step; searchsortedfirst $(round(jump * 1e9; digits = 0)) ns")
end
s = SortedSet{Int}(1:10); tok = searchsortedfirst(s, 5)
for k in 100:200; push!(s, k); end
println("semitoken to 5 after 101 insertions: status $(status((s, tok))) (1 = valid), deref = $(deref((s, tok)))")
