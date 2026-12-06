// Case 13: Swift has no sorted container in the standard library. swift-collections TreeSet
// (a hash trie, unordered) shows O(log n) jumps on a collection that is not random access.
import HashTreeCollections
var t = TreeSet<Int>(); var sink = 0
@inline(never) func probeTraverse() { var s = 0; for x in t { s &+= x }; sink &+= s }
@inline(never) func probeOffsetHalf() { let i = t.index(t.startIndex, offsetBy: t.count / 2); sink &+= t[i] }
@inline(never) func probeDistance() { sink &+= t.distance(from: t.startIndex, to: t.endIndex) }
let n = Int(CommandLine.arguments[1])!
t = TreeSet(0..<n)
probeTraverse(); probeOffsetHalf(); probeDistance()
if CommandLine.arguments.count > 2 {
  print("TreeSet is BidirectionalCollection: \(t is any BidirectionalCollection), RandomAccessCollection: \(t is any RandomAccessCollection)")
}
