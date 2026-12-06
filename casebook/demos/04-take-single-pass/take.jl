# Case 04: Julia. iterate fuses read and advance; check Iterators.take on IO lines and on Stateful.
io = IOBuffer("l1\nl2\nl3\nl4\nl5\n")
got = collect(Iterators.take(eachline(io), 3))
println("A. take(eachline(io), 3) = $got; readline(io) then gives \"$(readline(io))\"")
reads = Ref(0)
struct Src end
Base.iterate(::Src, i=0) = i < 6 ? (reads[] += 1; (i + 1, i + 1)) : nothing
Base.IteratorSize(::Type{Src}) = Base.SizeUnknown()
st = Iterators.Stateful(Src())
got = collect(Iterators.take(st, 3))
println("B. Stateful source: take(st, 3) = $got after $(reads[]) reads of the underlying source; then popfirst!(st) = $(popfirst!(st))")
reads[] = 0
st2 = Iterators.Stateful(Src()); tw = collect(Iterators.takewhile(<(3), st2))
println("C. takewhile(<3) over Stateful = $tw after $(reads[]) reads; next element of st2 = $(popfirst!(st2))")
