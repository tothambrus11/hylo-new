# Case 11: Julia Dict. first(d) after deleting all but one key (timing), and mutation during iteration.
const sink = Ref(0)
function mintime(f, reps = 30); f(); best = Inf; for _ in 1:reps; best = min(best, @elapsed f()); end; round(best * 1e9; digits = 0); end
for n in (10_000, 100_000, 1_000_000)
    d = Dict{Int,Int}(); for i in 0:n-1; d[i * 7919] = i; end
    keep = last(collect(keys(d)))
    for k in collect(keys(d)); k == keep || delete!(d, k); end
    t1 = mintime(() -> (sink[] += first(d).first))
    t2 = mintime(() -> (for (k, v) in d; sink[] += k; end))
    println("n=$n: slots=$(length(d.slots)) count=$(length(d)); first(d) $(t1) ns; full iteration $(t2) ns (min wall time)")
end
d = Dict(i => i for i in 1:8)
seen = 0; st = iterate(d)
while st !== nothing
    global seen += 1
    seen == 4 && for j in 100:200; d[j] = j; end     # grow the table in the middle of a traversal
    global st = iterate(d, st[2])
end
println("iterating with explicit state while inserting 101 keys midway: visited $seen entries (dict now has $(length(d)))")
