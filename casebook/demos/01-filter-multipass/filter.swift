// Case 01: Swift lazy filter (uncached, documented departure) and
// swift-algorithms compacted() (start index computed once, at construction).
var calls = 0
func odd(_ x: Int) -> Bool { calls += 1; return x % 2 != 0 }
func make(_ p: Int) -> [Int] { Array(repeating: 0, count: p) + Array(repeating: 1, count: 10) }

@main struct Main { static func main() {
  print("A. predicate calls for 5 reads of startIndex on the same LazyFilterCollection")
  for p in [1000, 10000, 100000] {
    let v = make(p); calls = 0
    let f = v.lazy.filter(odd)
    for _ in 0..<5 { _ = f.startIndex }
    print("   P=\(p): \(calls)")
  }
  print("B. 'if !f.isEmpty { for x in f }' and 'f.first' on the same filter")
  for p in [1000, 10000, 100000] {
    let v = make(p); var s = 0
    calls = 0; let f = v.lazy.filter(odd); if !f.isEmpty { for x in f { s += x } }
    let b = calls
    calls = 0; _ = f.first; _ = f.first
    print("   P=\(p): isEmpty+loop=\(b) (=N+\(b - (p + 10))); first twice=\(calls)")
  }
  print("C. swift-algorithms compacted(): predicate calls at construction, then for 5 startIndex reads")
  for p in [1000, 10000, 100000] {
    let v = make(p); calls = 0
    let c = v.lazy.map { odd($0) ? $0 : nil }.compacted()
    let atInit = calls
    for _ in 0..<5 { _ = c.startIndex }
    print("   P=\(p): construction=\(atInit) startIndex x5=\(calls - atInit)")
  }
  print("D. value semantics: the filter holds a copy of its base, so mutating the array later changes nothing")
  do { var v = [0, 0, 1, 1]; let f = v.lazy.filter { $0 % 2 != 0 }; _ = f.startIndex; v[0] = 1
       print("   filter count after v[0]=1: \(f.count); fresh filter: \(v.lazy.filter { $0 % 2 != 0 }.count)") }
}}
