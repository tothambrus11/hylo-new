// Case 17: Swift Array(_:) from a lazy filter: predicate calls (count first, then copy?).
var p = 0
@main struct Main { static func main() {
  print("predicate calls and resulting capacity for Array(...) over a half-passing lazy filter")
  for n in [1000, 10000, 100000] {
    let v = Array(0..<n)
    p = 0; let a = Array(v.lazy.filter { p += 1; return $0 % 2 == 0 }); let pa = p
    p = 0; var b: [Int] = []; for x in v.lazy.filter({ p += 1; return $0 % 2 == 0 }) { b.append(x) }; let pb = p
    p = 0; let c = v.filter { p += 1; return $0 % 2 == 0 }; let pc = p
    print("   N=\(n): Array(lazy.filter) \(pa) calls (capacity \(a.capacity)); append loop \(pb) calls; eager filter \(pc) calls (capacity \(c.capacity))")
  }
}}
