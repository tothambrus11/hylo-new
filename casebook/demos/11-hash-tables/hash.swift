// Case 11: Swift Dictionary. startIndex after removeAll(keepingCapacity:) plus one insertion.
import Glibc
var d: [Int: Int] = [:]
var sink = 0
@inline(never) func probeStartIndex() { sink &+= d[d.startIndex].key }
@inline(never) func probeIterate() { for (k, _) in d { sink &+= k } }
@main struct Main { static func main() {
  setvbuf(stdout, nil, _IONBF, 0)
  let args = CommandLine.arguments
  let n = Int(args[1])!
  if n > 0 {
    for i in 0..<n { d[i &* 7919] = i }
    // keep capacity; remove all but the largest bucket position we can find: the last key in iteration order
    let keep = d.keys.reversed().first!
    for k in Array(d.keys) where k != keep { d.removeValue(forKey: k) }
    probeStartIndex(); probeIterate()
    print("capacity=\(d.capacity) count=\(d.count)")
  } else {
    var e = [1: 1]; let i = e.startIndex
    for j in 2..<100 { e[j] = j }        // grows: storage reallocated
    print("using an index taken before growth:")
    print(e[i])                           // traps: invalid index
  }
}}
