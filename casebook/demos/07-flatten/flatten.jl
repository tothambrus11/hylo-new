# Case 07: Iterators.flatten. No positions; reversal by reversing outer and inner.
const outer = Ref(0)
make(m) = vcat([Int[] for _ in 1:m], [[1, 2, 3], Int[], [4]])
touch(x) = (outer[] += 1; x)
println("A. M leading empty inner vectors: outer reads for 5 x first(flatten)")
for m in (1000, 10000, 100000)
    vv = make(m); outer[] = 0; f = Iterators.flatten(Iterators.map(touch, vv))
    for _ in 1:5; first(f); end
    println("   M=$m: $(outer[])")
end
println("B. reverse pass: outer reads")
for m in (1000, 10000, 100000)
    vv = make(m); outer[] = 0
    s = sum(Iterators.reverse(Iterators.flatten(Iterators.map(touch, vv))))
    println("   M=$m: $(outer[]) (sum $s)")
end
f = Iterators.flatten(make(3))
println("C. IteratorSize(flatten of Vector{Vector}) = $(Base.IteratorSize(f)); length = $(try length(f) catch e; typeof(e) end)")
g = Iterators.flatten((1:3, 4:5))
println("   IteratorSize(flatten of a tuple of ranges) = $(Base.IteratorSize(g)); length = $(try length(g) catch e; sprint(showerror, e) end)")
