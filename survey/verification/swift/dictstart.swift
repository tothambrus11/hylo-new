import Foundation
@inline(never) func touch(_ i: Dictionary<Int,Int>.Index) -> Int { i.hashValue & 1 }
func timeStart(_ d: [Int:Int], reps: Int) -> Double {
    var s = 0
    let t0 = DispatchTime.now().uptimeNanoseconds
    for _ in 0..<reps { s &+= touch(d.startIndex) }
    let t1 = DispatchTime.now().uptimeNanoseconds
    if s == -1 { print(s) }
    return Double(t1 - t0) / Double(reps)
}
let reps = 20_000
var small: [Int:Int] = [:]; small[42] = 1
print("capacity", small.capacity, "ns/startIndex", timeStart(small, reps: reps))
for cap in [1 << 12, 1 << 16, 1 << 20] {
    var total = 0.0; var n = 0
    for key in 0..<20 {
        var d = [Int:Int](minimumCapacity: cap)
        d[key &* 7919] = 1
        total += timeStart(d, reps: reps); n += 1
    }
    var d2 = [Int:Int](minimumCapacity: cap); for k in 0..<cap/2 { d2[k] = k }
    d2.removeAll(keepingCapacity: true); d2[123456] = 1
    print("capacity", d2.capacity, "mean ns/startIndex over 20 single-key dicts", total / Double(n), "| after removeAll(keepingCapacity:) + 1 insert:", timeStart(d2, reps: reps))
}
// iterating by index with repeated startIndex reads in a loop
var d3 = [Int:Int](minimumCapacity: 1 << 20); d3[5] = 5
let t0 = DispatchTime.now().uptimeNanoseconds
var c = 0
while !d3.isEmpty && c < 1000 { _ = d3[d3.startIndex]; c += 1 }
print("1000 x d[d.startIndex] on 1-element dict with capacity", d3.capacity, ":", Double(DispatchTime.now().uptimeNanoseconds - t0)/1e6, "ms")
