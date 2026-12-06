// Case 14: Swift infinite and generated sequences.
import Glibc
final class Box { var v = 0 }
@main struct Main { static func main() {
  setvbuf(stdout, nil, _IONBF, 0)
  let r = 0...
  print("A. \(type(of: r)) is a Collection: \(r is any Collection); underestimatedCount=\(r.underestimatedCount)")
  let pre = Array(r.prefix(3))
  print("   prefix(3) = \(pre)")
  print("B. value-state generator iterated twice:")
  let s = sequence(state: 0) { (n: inout Int) -> Int? in n += 1; return n <= 3 ? n : nil }
  print("   first pass \(Array(s)), second pass \(Array(s)) (state is copied into each iterator)")
  let box = Box()
  let t = sequence(state: box) { (b: inout Box) -> Int? in b.v += 1; return b.v <= 3 ? b.v : nil }
  print("   reference-state generator: first pass \(Array(t)), second pass \(Array(t))")
  print("C. iterating (Int8(126)...) past Int8.max:")
  var out: [Int8] = []
  for x in (Int8(126)...) { out.append(x); print("   got \(x)"); if out.count == 4 { break } }
}}
