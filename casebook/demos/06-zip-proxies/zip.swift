// Case 06: Swift zip is a Sequence only; sorting pairs copies them into an array of tuples.
@main struct Main { static func main() {
  let k = [3, 1, 2], v = [30, 10, 20]
  let z = zip(k, v)
  print("A. type \(type(of: z)); is a Collection: \(z is any Collection); underestimatedCount=\(z.underestimatedCount)")
  print("B. sort keys and values together")
  for n in [1000, 10000, 100000] {
    var keys = (0..<n).map { ($0 * 7919) % n }; var vals = keys.map { -$0 }
    let sorted = zip(keys, vals).sorted { $0.0 < $1.0 }        // [(Int, Int)], a new array
    keys = sorted.map(\.0); vals = sorted.map(\.1)
    let ok = zip(keys, keys.dropFirst()).allSatisfy { $0 <= $1 } && zip(keys, vals).allSatisfy { $1 == -$0 }
    print("   N=\(n): sorted copy of \(sorted.count) tuples, unzipped back; pairs kept = \(ok)")
  }
}}
