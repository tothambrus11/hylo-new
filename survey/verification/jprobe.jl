println(VERSION)
# 1. reverse of Dict
try collect(Iterators.reverse(Dict(1=>2, 3=>4))); println("reverse Dict: worked") catch e; println("reverse Dict: ", typeof(e)) end
# 2. default IteratorSize
struct Foo end
Base.iterate(::Foo, s=1) = s > 3 ? nothing : (s, s+1)
println("IteratorSize(Foo) = ", Base.IteratorSize(Foo))
try println(length(Foo())) catch e; println("length(Foo()) -> ", typeof(e)) end
# 3. skipmissing shares parent indices
x = [1, missing, 3]; sm = skipmissing(x)
println("keys(skipmissing) = ", collect(keys(sm)), "; sm[3] = ", sm[3])
try sm[2] catch e; println("sm[2] -> ", typeof(e)) end
# 4. views rebase, colon keeps
v = collect(10:20); w = view(v, 3:5)
println("axes(view(v,3:5)) = ", axes(w), "; w[1] = ", w[1])
A = reshape(1:12, 3, 4); println("axes(view(A,:,2)) = ", axes(view(A,:,2)))
# 5. SubString rebased
s = "hello world"; ss = SubString(s, 7, 11); println("ss[1] = ", ss[1], " firstindex=", firstindex(ss))
# 6. cycle of empty is IsInfinite
println("IteratorSize(cycle([])) = ", Base.IteratorSize(Iterators.cycle(Int[])), "; isempty = ", isempty(Iterators.cycle(Int[]))); try collect(Iterators.cycle(Int[])) catch e; println("collect(cycle(Int[])) -> ", typeof(e)) end
# 7. EachLine single pass, reversible on seekable stream
io = IOBuffer("a\nb\nc\n"); el = eachline(io)
println("first pass: ", collect(el), " second pass: ", collect(el))
io2 = IOBuffer("a\nb\nc\n"); println("reverse eachline: ", collect(Iterators.reverse(eachline(io2))))
# 8. Iterators.filter not cached: count predicate calls over two passes and last()
cnt = Ref(0); f = Iterators.filter(x -> (cnt[] += 1; x == 1000), 1:1000)
first(f); first(f); println("two first() on filter: predicate calls = ", cnt[])
cnt[] = 0; last(f); println("last(filter) predicate calls = ", cnt[])
# 9. Array iterate re-checks length: appending during loop
a = [1,2,3]; seen = Int[]
for e in a; push!(seen, e); length(a) < 6 && push!(a, e*10); end
println("append during loop visited: ", seen)
# 10. string invalid index
try "∀ x"[2] catch e; println("s[2] -> ", typeof(e)) end
println("prevind(\"ab\",2,3) = ", prevind("ab", 2, 3))
# 11. IteratorSize(String) and length O(n)
println("IteratorSize(String) = ", Base.IteratorSize(String))
# 12. zip reverse with unequal lengths
try collect(Iterators.reverse(zip(1:3, 1:4))) catch e; println("reverse zip unequal -> ", typeof(e)) end
# 13. broadcast over a Set collects
println("broadcast over generator: ", (x->x+1).((i for i in 1:3)))
try (x->x).(Dict(1=>2)) catch e; println("broadcast over Dict -> ", typeof(e)) end
