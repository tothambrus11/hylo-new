# Case 02: Julia. Iterators.filter yields values; mutation goes through indices, and every
# traversal re-evaluates the predicate (no cache), so a second pass sees the flip.
v = [2, 4, 6, 8]
idx = Iterators.filter(i -> iseven(v[i]), eachindex(v))
n = 0; for i in idx; v[i] += 1; global n += 1; end
println("A. one traversal flipping every visited element: visited $n of 4")
println("B. second traversal of the same filter object: ", collect(idx))
w = [2, 4, 6, 8]; f = Iterators.filter(iseven, w)
fwd = count(_ -> true, f); w[3] += 1
println("C. forward count $fwd; after flipping w[3], reverse traversal count ", count(_ -> true, Iterators.reverse(f)))
