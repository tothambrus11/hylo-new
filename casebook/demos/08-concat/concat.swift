// Case 08: swift-algorithms chain(_:_:) gives Chain2Sequence, a collection when both parts are.
import Glibc
func size<T>(of _: T) -> Int { MemoryLayout<T>.size }
@main struct Main { static func main() {
  setvbuf(stdout, nil, _IONBF, 0)
  let a = [1, 2], b: Set = [3], c = "xy"
  let ch = chain(a, a)
  print("A. chain(array, array): \(type(of: ch)); RandomAccessCollection: \(ch is any RandomAccessCollection); index size \(size(of: ch.startIndex)) bytes")
  let ch2 = chain(a, b.map { $0 })
  print("   chain(array, array from a set) count \(ch2.count)")
  let ch3 = chain(c.utf8, a.map { UInt8($0) })
  print("   chain(String.UTF8View, [UInt8]): BidirectionalCollection: \(ch3 is any BidirectionalCollection), RandomAccess: \(ch3 is any RandomAccessCollection)")
  let big = chain(0..<Int.max, 0..<10)
  print("B. chain(0..<Int.max, 0..<10): computing count next (Int arithmetic traps on overflow)")
  print("   count = \(big.count)")
}}
