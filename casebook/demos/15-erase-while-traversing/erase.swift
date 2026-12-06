// Case 15: Swift. for-in iterates a copy (value semantics); removal goes through indices or removeAll(where:).
var sink = 0
@inline(never) func probeRemoveLoop(_ n: Int) { var v = Array(0..<n); var i = 0; while i < v.count { if v[i] % 2 == 0 { v.remove(at: i) } else { i += 1 } }; sink &+= v.count }
@inline(never) func probeRemoveAll(_ n: Int) { var v = Array(0..<n); v.removeAll { $0 % 2 == 0 }; sink &+= v.count }
@main struct Main { static func main() {
  let a = CommandLine.arguments
  if a.count == 1 {
    var v = Array(0..<10); var visited = 0
    for x in v { visited += 1; if x % 2 == 0, let i = v.firstIndex(of: x) { v.remove(at: i) } }
    print("for-in over an array while removing from it: visited \(visited) of 10; array now \(v)")
    return
  }
  let n = Int(a[1])!
  if a[2] == "loop" { probeRemoveLoop(n) } else { probeRemoveAll(n) }
}}
