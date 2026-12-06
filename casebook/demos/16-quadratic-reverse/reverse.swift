// Case 16: MutableCollection.reverse() on a BidirectionalCollection that is not random access.
var steps = 0
struct Bidi: BidirectionalCollection, MutableCollection {
  var base: [Int]
  var startIndex: Int { 0 }
  var endIndex: Int { base.count }
  func index(after i: Int) -> Int { steps += 1; return i + 1 }
  func index(before i: Int) -> Int { steps += 1; return i - 1 }
  subscript(i: Int) -> Int { get { base[i] } set { base[i] = newValue } }
}
@main struct Main { static func main() {
  print("index steps for reverse() on a bidirectional, non-random-access collection of N elements")
  for n in [1000, 10000, 100000] {
    var c = Bidi(base: Array(0..<n)); steps = 0
    c.reverse()
    print("   N=\(n): \(steps) steps; reversed correctly = \(c.base == Array((0..<n).reversed()))")
  }
}}
