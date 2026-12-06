// Case 09: swift-algorithms chunked(by:) precomputes the end of the first chunk at construction.
var p = 0
@main struct Main { static func main() {
  print("A. lazy.chunked(by:) (\(type(of: Array(0..<2).lazy.chunked { $0 == $1 }))) predicate calls: at construction, 5 x startIndex, full traversal (groups of 100)")
  for n in [1000, 10000, 100000] {
    let v = Array(0..<n); p = 0
    let c = v.lazy.chunked { a, b in p += 1; return a / 100 == b / 100 }
    let initCalls = p; p = 0
    for _ in 0..<5 { _ = c.startIndex }
    let s5 = p; p = 0; var k = 0
    for g in c { k += g.count }
    print("   N=\(n): construction=\(initCalls) startIndex x5=\(s5) full traversal=\(p)")
  }
  p = 0; let eager = Array(0..<1000).chunked { a, b in p += 1; return a / 100 == b / 100 }
  print("   non-lazy chunked(by:) returns \(type(of: eager)) after \(p) predicate calls (eager)")
  let w = Array(0..<6).windows(ofCount: 3)
  print("B. windows(ofCount: 3) over an Array: \(type(of: w)), elements are slices: \(w.map { Array($0) })")
  let ch = Array(0..<7).chunks(ofCount: 3)
  print("   chunks(ofCount: 3): \(ch.map { Array($0) }); RandomAccessCollection: \(ch is any RandomAccessCollection)")
}}
