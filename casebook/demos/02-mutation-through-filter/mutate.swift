// Case 02: Swift. Lazy adaptors are not MutableCollection; the filter holds a copy of the array.
@main struct Main { static func main() {
  var v = [2, 4, 6, 8]
  let f = v.lazy.filter { $0 % 2 == 0 }
  var n = 0
  for i in f.indices { v[i] += 1; n += 1 }     // mutate the array through positions taken from the filter
  print("A. flipped \(n) of 4 through filter positions; array is now \(v)")
  print("B. the same filter object afterwards: \(Array(f)) (it still sees its own copy of the old array)")
  print("   a filter built from the new array: \(Array(v.lazy.filter { $0 % 2 == 0 }))")
}}
