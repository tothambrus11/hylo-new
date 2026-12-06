# Case 03: Julia. reverse(::Filter) = Filter over reverse(base); EachLine is single-pass yet reversible.
const calls = Ref(0)
sel(x) = (calls[] += 1; x % 10 == 0)
println("A. full traversal, 1 in 10 passes: predicate calls forward / reversed")
for n in (1000, 10000, 100000)
    v = collect(1:n); s = 0
    calls[] = 0; for x in Iterators.filter(sel, v); s += x; end; a = calls[]
    calls[] = 0; for x in Iterators.reverse(Iterators.filter(sel, v)); s += x; end
    println("   N=$n: fwd=$a rev=$(calls[])")
end
println("B. rejected prefix of P, then 10 passing, reversed")
for p in (1000, 10000, 100000)
    v = vcat(ones(Int, p), fill(10, 10)); s = 0
    calls[] = 0; for x in Iterators.reverse(Iterators.filter(sel, v)); s += x; end
    println("   P=$p: $(calls[])")
end
println("C. eachline: single pass forward, but reversible on a seekable stream")
for L in (1000, 10000, 100000)
    path = tempname(); open(path, "w") do io; for i in 0:L-1; println(io, "line $i", i == L - 3 ? " needle" : ""); end; end
    open(path) do io
        n1 = count(_ -> true, eachline(io)); n2 = count(_ -> true, eachline(io))
        seekstart(io)
        hit = first(Iterators.filter(l -> occursin("needle", l), Iterators.reverse(eachline(io))))
        println("   L=$L: first pass $n1 lines, second pass $n2 lines; last needle line via reverse: \"$hit\"")
    end
    rm(path)
end
println("D. reverse(eachline) on a non-seekable stream (a pipe):")
try
    r = first(Iterators.reverse(eachline(`printf 'a\nb\n'`)))
    println("   got \"$r\"")
catch e
    println("   error: ", sprint(showerror, e)[1:min(end, 120)])
end
