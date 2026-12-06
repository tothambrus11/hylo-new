// Case 04: Swift. next() fuses read and advance; prefix(n) stops without an extra read.
final class Source: IteratorProtocol { var i = 0; var reads = 0
  func next() -> Int? { guard i < 6 else { return nil }; i += 1; reads += 1; return i } }
struct ValueSource: IteratorProtocol { var i = 0
  mutating func next() -> Int? { guard i < 6 else { return nil }; i += 1; return i } }
@main struct Main { static func main() {
  let s = Source()
  let got = Array(IteratorSequence(s).prefix(3))
  print("A. reference-backed source: prefix(3) gave \(got) after \(s.reads) reads; next() then gives \(s.next()!)")
  var v = ValueSource()
  let got2 = Array(IteratorSequence(v).prefix(3))
  print("B. value-type iterator: prefix(3) gave \(got2); the original iterator then yields \(v.next()!) (it was copied, not consumed)")
  let s2 = Source()
  let tw = Array(IteratorSequence(s2).prefix(while: { $0 < 3 }))
  print("C. prefix(while: <3) gave \(tw) after \(s2.reads) reads; next() gives \(s2.next()!)")
}}
