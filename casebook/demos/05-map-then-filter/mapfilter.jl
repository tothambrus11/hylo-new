const f = Ref(0)
sq(x) = (f[] += 1; x * x)
println("transformation calls, full traversal, half pass: generator+filter / Iterators.map+filter / reversed")
for n in (1000, 10000, 100000)
    v = collect(0:n-1); s = 0
    f[] = 0; for x in Iterators.filter(iseven, (sq(y) for y in v)); s += x; end; a = f[]
    f[] = 0; for x in Iterators.filter(iseven, Iterators.map(sq, v)); s += x; end; b = f[]
    f[] = 0; for x in Iterators.reverse(Iterators.filter(iseven, Iterators.map(sq, v))); s += x; end
    println("   N=$n: generator=$a map=$b reversed=$(f[])")
end
