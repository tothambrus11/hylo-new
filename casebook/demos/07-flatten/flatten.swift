// Case 07: FlattenCollection (lazy joined). Leading empty inner collections and index order.
var outer = 0
func make(_ m: Int) -> [[Int]] { Array(repeating: [], count: m) + [[1, 2, 3], [], [4]] }
@main struct Main { static func main() {
  print("A. M empty inner arrays first: outer-element reads for 5 reads of startIndex")
  for m in [1000, 10000, 100000] {
    let vv = make(m); outer = 0
    let j = vv.lazy.map { (x: [Int]) -> [Int] in outer += 1; return x }.joined()
    for _ in 0..<5 { _ = j.startIndex }
    print("   M=\(m): \(outer)")
  }
  print("B. full reverse pass (for-in over reversed()): outer reads")
  for m in [1000, 10000, 100000] {
    let vv = make(m); outer = 0; var s = 0
    for x in vv.lazy.map({ (x: [Int]) -> [Int] in outer += 1; return x }).joined().reversed() { s += x }
    print("   M=\(m): \(outer) outer reads for 4 elements")
  }
  let j = [[1, 2], [], [3]].lazy.joined()
  let i1 = j.startIndex, i2 = j.index(after: i1), i3 = j.index(after: i2)
  print("C. FlattenCollection.Index is Comparable: \(i1 < i2) \(i2 < i3) \(i3 < j.endIndex); type \(type(of: j))")
}}
