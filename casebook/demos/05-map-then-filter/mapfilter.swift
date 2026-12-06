var f = 0
func sq(_ x: Int) -> Int { f += 1; return x * x }
@main struct Main { static func main() {
  print("transformation calls, full traversal, half pass: for-in (iterator) / index loop / reversed for-in")
  for n in [1000, 10000, 100000] {
    let v = Array(0..<n); var s = 0
    f = 0; for x in v.lazy.map(sq).filter({ $0 % 2 == 0 }) { s += x }; let a = f
    f = 0; let c = v.lazy.map(sq).filter { $0 % 2 == 0 }; var i = c.startIndex
    while i != c.endIndex { s += c[i]; i = c.index(after: i) }; let b = f
    f = 0; for x in v.lazy.map(sq).filter({ $0 % 2 == 0 }).reversed() { s += x }
    print("   N=\(n): for-in=\(a) index loop=\(b) reversed=\(f)")
  }
}}
