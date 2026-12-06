# Case 01: Julia Iterators.filter has no positions and no cache; each traversal restarts.
const calls = Ref(0)
odd(x) = (calls[] += 1; isodd(x))
make(p) = vcat(zeros(Int, p), ones(Int, 10))
println("A. predicate calls for 5 x first(f) on the same Iterators.filter")
for p in (1000, 10000, 100000)
    v = make(p); calls[] = 0; f = Iterators.filter(odd, v)
    for _ in 1:5; first(f); end
    println("   P=$p: $(calls[])")
end
println("B. isempty(f) then loop; last(f) on the same data, and on the data reversed (rejected suffix)")
for p in (1000, 10000, 100000)
    v = make(p); s = 0; calls[] = 0; f = Iterators.filter(odd, v)
    if !isempty(f); for x in f; s += x; end; end
    b = calls[]; calls[] = 0; last(f); l1 = calls[]
    calls[] = 0; last(Iterators.filter(odd, reverse(v))); l2 = calls[]
    println("   P=$p: isempty+loop=$b (=N+$(b - (p + 10))); last(f)=$l1; last with rejected suffix=$l2")
end
println("C. reference semantics: the filter sees later changes to its base (no cache to go stale)")
v = [0, 0, 1, 1]; f = Iterators.filter(isodd, v); first(f); v[1] = 1
println("   count after v[1]=1: $(count(_ -> true, f))")
