// Case 03: Swift. ReversedCollection over LazyFilterCollection; Sequence.reversed() is eager.
var calls = 0
func sel(_ x: Int) -> Bool { calls += 1; return x % 10 == 0 }

struct Counted: Sequence, IteratorProtocol {   // a single-pass source that counts reads
  var i = 0; let n: Int; static var reads = 0
  mutating func next() -> Int? { guard i < n else { return nil }; i += 1; Counted.reads += 1; return i }
}

@main struct Main { static func main() {
  print("A. full traversal, 1 in 10 passes: predicate calls forward / reversed (for-in) / reversed (index loop)")
  for n in [1000, 10000, 100000] {
    let v = Array(1...n); var s = 0
    calls = 0; for x in v.lazy.filter(sel) { s += x }; let a = calls
    calls = 0; for x in v.lazy.filter(sel).reversed() { s += x }; let b = calls
    calls = 0; let r = v.lazy.filter(sel).reversed(); var i = r.startIndex
    while i != r.endIndex { s += r[i]; i = r.index(after: i) }
    print("   N=\(n): fwd=\(a) rev(for-in)=\(b) rev(index loop)=\(calls)")
  }
  print("B. rejected prefix of P elements then 10 passing ones, reversed (for-in)")
  for p in [1000, 10000, 100000] {
    let v = Array(repeating: 1, count: p) + Array(repeating: 10, count: 10); var s = 0
    calls = 0; for x in v.lazy.filter(sel).reversed() { s += x }
    print("   P=\(p): \(calls) predicate calls")
  }
  print("C. reversing a single-pass Sequence: reads from the source to obtain the first reversed element")
  for n in [1000, 10000, 100000] {
    Counted.reads = 0; let r = Counted(n: n).reversed()
    print("   N=\(n): reads=\(Counted.reads), result type \(type(of: r)) of \(r.count) buffered elements; first=\(r.first!)")
  }
}}
