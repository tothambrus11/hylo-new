var calls = 0
let base = Array(repeating: 0, count: 10_000) + [1]
let lf = base.lazy.filter { calls += 1; return $0 == 1 }
calls = 0
var s = 0
for _ in 0..<100 { s += lf[lf.startIndex] }
print("LazyFilterCollection: 100 startIndex reads ->", calls, "predicate calls (sum \(s))")
calls = 0
let r = lf.reversed()
for _ in 0..<100 { s += r[r.startIndex] }
print("reversed(lazy filter): 100 startIndex+subscript ->", calls, "predicate calls")
func needsCollection<C: Collection>(_ c: C) -> Int { c.count }
print("enumerated is Collection:", needsCollection([1,2,3].enumerated()))
