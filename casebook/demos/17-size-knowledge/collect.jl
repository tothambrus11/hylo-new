# Case 17: Julia collect uses IteratorSize: HasLength/HasShape preallocate; SizeUnknown grows.
const p = Ref(0)
half(x) = (p[] += 1; iseven(x))
cf(v) = collect(Iterators.filter(half, v)); cm(v) = collect(Iterators.map(x -> x + 1, v)); cc(v) = [x for x in v if iseven(x)]
println("predicate calls and allocations (@allocations) to collect N elements")
for n in (1000, 10000, 100000)
    v = collect(1:n)
    cf(v); cm(v); cc(v)   # compile first
    p[] = 0; af = @allocations cf(v); pf = p[]
    am = @allocations cm(v)
    ag = @allocations cc(v)
    println("   N=$n: collect(filter) $pf predicate calls, $af allocations; collect(map) $am allocations; comprehension with if $ag allocations")
end
