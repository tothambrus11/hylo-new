# Case 10: Julia String. Positions are byte indices; character offsets must be walked.
# No instruction counter is available for JIT code here, so this reports the minimum wall time
# over 50 repetitions (a timing measurement, flagged as such in the case file).
const sink = Ref(0)
function mintime(f, reps = 50)
    f(); best = Inf
    for _ in 1:reps; t = @elapsed f(); best = min(best, t); end
    round(best * 1e9; digits = 0)
end
for n in (10_000, 100_000, 1_000_000)
    s = "aé" ^ (n ÷ 2)
    k = n ÷ 4
    t_nextind = mintime(() -> (sink[] += Int(s[nextind(s, 0, k)])))
    t_length  = mintime(() -> (sink[] += length(s)))
    t_ncu     = mintime(() -> (sink[] += ncodeunits(s)))
    t_byte    = mintime(() -> (sink[] += Int(s[thisind(s, ncodeunits(s) ÷ 2)])))
    println("n=$n chars: s[nextind(s,0,n/4)] $(t_nextind) ns; length(s) $(t_length) ns; ncodeunits $(t_ncu) ns; s[thisind(s, mid byte)] $(t_byte) ns")
end
s = "aé"
println("byte index 3 falls inside 'é': ", try s[3] catch e; sprint(showerror, e) end)
println("IteratorSize(String) = $(Base.IteratorSize(String)) although length(::String) walks the string")
