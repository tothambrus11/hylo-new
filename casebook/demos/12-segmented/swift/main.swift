// Case 12: swift-collections Deque (ring buffer) versus Array; RigidDeque exposes its segments as spans.
import DequeModule
var dq = Deque<Int>(); var arr: [Int] = []; var sink = 0
@inline(never) func probeDequeForIn() { var s = 0; for x in dq { s &+= x }; sink &+= s }
@inline(never) func probeDequeReduce() { sink &+= dq.reduce(0, &+) }
@inline(never) func probeArrayForIn() { var s = 0; for x in arr { s &+= x }; sink &+= s }
let n = Int(CommandLine.arguments[1])!
for i in 0..<n/2 { dq.append(i) }; for i in 0..<n/2 { dq.prepend(i) }
arr = Array(0..<n)
probeDequeForIn(); probeDequeReduce(); probeArrayForIn()
if CommandLine.arguments.count > 2 {
  print("Deque.withContiguousStorageIfAvailable returns \(dq.withContiguousStorageIfAvailable { $0.count } == nil ? "nil" : "a buffer")")
  var r = RigidDeque<Int>(capacity: 8)
  for i in 0..<4 { r.append(i) }; for i in 0..<3 { r.prepend(-i) }
  var idx = 0, segs: [Int] = []
  while idx < r.count { let s = r.nextSpan(after: &idx); segs.append(s.count) }
  print("RigidDeque of 7 elements after prepends: nextSpan segment sizes \(segs)")
}
