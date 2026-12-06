# Case 15: Julia. Arrays iterate by index; deleting during a for loop shifts later elements.
v = collect(0:9); visited = 0
for x in v
    global visited += 1
    iseven(x) && deleteat!(v, findfirst(==(x), v))
end
println("for loop over a Vector while deleting evens: visited $visited of 10; vector now $v")
d = Dict(i => i for i in 0:999); visited = 0
for (k, _) in d
    global visited += 1
    iseven(k) && delete!(d, k)
end
println("for loop over a Dict while deleting even keys: visited $visited of 1000; $(length(d)) remain")
w = collect(0:9); filter!(isodd, w); println("filter!(isodd, 0:9) = $w (one pass)")
