// Conformance corpus, Swift implementations (checked with Swift 6.3.2 on Linux; standard
// library only, no Foundation and no Apple-only framework).
// One idiom per function; "SITE <id>.<record>" marks the line of each site's anchor token
// (schema.md section 2.2); "NOSITE <id>" marks traps; "HELPER-SITE" marks sites of helper
// functions that the comparison ignores. Context idioms: Tests/TestIdioms.swift (I97),
// vendor/Vendored.swift (I98), gen/GeneratedSum.swift (I99).

public struct Rec {
    public var key: Int
    public var id: Int
}

public func idiom_I01_sum_int(_ a: [Int]) -> Int {
    a.reduce(0, +)  // SITE I01.a
}

public func idiom_I02_fold_float_closure(_ a: [Double]) -> Double {
    a.reduce(0.0) { $0 * 0.5 + $1 }  // SITE I02.a
}

public func idiom_I03_count_if(_ a: [Int]) -> Int {
    a.count(where: { $0 > 0 })  // SITE I03.a
}

public func idiom_I04_find_element(_ a: [Int], _ t: Int) -> Int {
    a.first(where: { $0 > t }) ?? 0  // SITE I04.a
}

public func idiom_I05_find_index_returned(_ a: [Int]) -> Int? {
    a.firstIndex(where: { $0 < 0 })  // SITE I05.a
}

public func idiom_I06_find_then_erase(_ a: inout [Int], _ x: Int) {
    if let i = a.firstIndex(of: x) {  // SITE I06.a
        a.remove(at: i)  // SITE I06.b
    }
}

public func idiom_I07_any_negative(_ a: [Int]) -> Bool {
    a.contains(where: { $0 < 0 })  // SITE I07.a
}

public func idiom_I08_contains_value(_ a: [Int], _ x: Int) -> Bool {
    a.contains(x)  // SITE I08.a
}

public func idiom_I09_min_value(_ a: [Int]) -> Int? {
    a.min()  // SITE I09.a
}

public func idiom_I10_max_by_key(_ a: [Rec]) -> Rec? {
    a.max(by: { $0.key < $1.key })  // SITE I10.a
}

public func idiom_I11_sort_ints_in_place(_ a: inout [Int]) {
    a.sort()  // SITE I11.a
}

public func idiom_I12_stable_sort_by_key(_ a: inout [Rec]) {
    a.sort { $0.key < $1.key }  // SITE I12.a
}

public func idiom_I13_sorted_copy(_ a: [Int]) -> [Int] {
    a.sorted()  // SITE I13.a
}

public func idiom_I16_reverse_in_place(_ a: inout [Int]) {
    a.reverse()  // SITE I16.a
}

public func idiom_I17_reverse_view_loop(_ a: [Int]) -> Double {
    var s = 0.0
    for x in a.reversed() {  // SITE I17.a
        s = s * 0.5 + Double(x)
    }
    return s
}

public func idiom_I18_reverse_copy(_ a: [Int]) -> [Int] {
    Array(a.reversed())  // SITE I18.a
}

public func idiom_I20_partition_in_place(_ a: inout [Int]) {
    _ = a.partition(by: { $0 % 2 != 0 })  // SITE I20.a
}

public func idiom_I22_retain_if(_ a: inout [Int]) {
    a.removeAll(where: { $0 < 0 })  // SITE I22.a
}

public func idiom_I25_append_all(_ b: inout [Int], _ a: [Int]) {
    b.append(contentsOf: a)  // SITE I25.a
}

public func idiom_I26_zip_dot_int(_ a: [Int], _ b: [Int]) -> Int {
    zip(a, b).map { $0 * $1 }.reduce(0, +)  // SITE I26.a
}

public func idiom_I27_zip_with_infinite_counter(_ a: [Int]) -> [(Int, Int)] {
    Array(zip(a, 1...))  // SITE I27.a
}

public func idiom_I28_zip_reverse_loop(_ a: [Int], _ b: [Int]) -> Double {
    var s = 0.0
    for (x, y) in zip(a, b).reversed() {  // SITE I28.a
        s = s * 0.5 + Double(x * y)
    }
    return s
}

public func idiom_I29_enumerate_loop(_ a: [Int]) -> Int {
    var s = 0
    for (i, x) in a.enumerated() {  // SITE I29.a
        s += i * x
    }
    return s
}

public func idiom_I30_take_from_infinite() -> [Int] {
    Array((1...).lazy.map { $0 * $0 }.prefix(10))  // SITE I30.a
}

public func idiom_I33_adjacent_diffs(_ a: [Int]) -> [Int] {
    zip(a, a.dropFirst()).map { $1 - $0 }  // SITE I33.a
}

public func idiom_I35_flatten_nested(_ vv: [[Int]]) -> [Int] {
    Array(vv.joined())  // SITE I35.a
}

public func idiom_I37_concat_loop(_ a: [Int], _ b: [Int]) -> Double {
    var s = 0.0
    for x in [a, b].joined() {  // SITE I37.a
        s = s * 0.5 + Double(x)
    }
    return s
}

public func idiom_I38_filter_map_collect(_ a: [Int]) -> [Int] {
    a.filter { $0 % 2 == 0 }.map { $0 * $0 }  // SITE I38.a
}

public func idiom_I39_lazy_multi_use(_ a: [Int]) -> (Int, Int) {
    let f = a.lazy.filter { $0 % 2 == 0 }  // SITE I39.a
    let c = f.count
    let s = f.reduce(0, +)
    return (c, s)
}

public func idiom_I40_lazy_map_indexed(_ a: [Int], _ k: Int) -> Int {
    a.lazy.map { $0 * $0 }[k]  // SITE I40.a
}

public func idiom_I41_lazy_filter_reversed_loop(_ a: [Int]) -> Double {
    var s = 0.0
    for x in a.lazy.filter({ $0 > 0 }).reversed() {  // SITE I41.a
        s = s * 0.5 + Double(x)
    }
    return s
}

public func idiom_I42_lazy_local_single_use(_ a: [Int]) -> Double {
    let evens = a.lazy.filter { $0 % 2 == 0 }
    var s = 0.0
    for x in evens {  // SITE I42.a
        s = s * 0.5 + Double(x)
    }
    return s
}

public func idiom_I43_lazy_returned(_ a: [Int]) -> LazyMapSequence<[Int], Int> {
    a.lazy.map { $0 * $0 }  // SITE I43.a
}

func projectHelper<S: Sequence>(_ s: S) -> Int where S.Element == Int {
    s.reduce(0, +)  // HELPER-SITE (belongs to projectHelper, not compared)
}

public func idiom_I44_lazy_passed_unknown(_ a: [Int]) -> Int {
    projectHelper(a.lazy.filter { $0 > 0 })  // SITE I44.a
}

public func idiom_I45_lazy_passed_library(_ a: [Int]) -> Int {
    a.lazy.filter { $0 > 0 }.reduce(0, +)  // SITE I45.a
}

public func idiom_I46_foreach_sum(_ a: [Int]) -> Int {
    var s = 0
    for x in a {  // SITE I46.a
        s += x
    }
    return s
}

public func idiom_I47_foreach_break_find(_ a: [Int], _ t: Int) -> Int {
    var r = -1
    for x in a {  // SITE I47.a
        if x > t {
            r = x
            break
        }
    }
    return r
}

public func idiom_I48_index_loop_read(_ a: [Int]) -> Int {
    var s = 0
    for i in 0..<a.count {  // SITE I48.a
        s += a[i]
    }
    return s
}

public func idiom_I49_index_loop_lockstep(_ a: [Int], _ c: inout [Int], _ b: [Int]) {
    for i in a.indices {  // SITE I49.a
        c[i] = a[i] + b[i]
    }
}

public func idiom_I50_index_loop_stride(_ a: [Int]) -> Int {
    var s = 0
    for i in stride(from: 0, to: a.count, by: 3) {  // SITE I50.a
        s += a[i]
    }
    return s
}

public func idiom_I51_index_loop_backward(_ a: [Int], _ out: inout [Int]) {
    for i in a.indices.reversed() {  // SITE I51.a
        out.append(a[i])
    }
}

public func idiom_I52_palindrome_two_index(_ a: [Int]) -> Bool {
    var i = 0
    var j = a.count
    while i + 1 < j {  // SITE I52.a
        if a[i] != a[j - 1] { return false }
        i += 1
        j -= 1
    }
    return true
}

public func idiom_I53_neighbors_diff_loop(_ a: [Int], _ out: inout [Int]) {
    for i in a.indices.dropFirst() {  // SITE I53.a
        out.append(a[i] - a[i - 1])
    }
}

public func idiom_I54_hand_binary_search(_ a: [Int], _ x: Int) -> Bool {
    var lo = 0
    var hi = a.count
    while lo < hi {  // SITE I54.a
        let mid = lo + (hi - lo) / 2
        if a[mid] == x { return true }
        if a[mid] < x { lo = mid + 1 } else { hi = mid }
    }
    return false
}

public func idiom_I55_compaction_two_cursor(_ a: inout [Int]) -> Int {
    var w = 0
    for r in a.indices {  // SITE I55.a
        if a[r] != 0 {
            a[w] = a[r]
            w += 1
        }
    }
    return w
}

public func idiom_I56_nested_arrays_sum(_ m: [[Int]]) -> Int {
    var s = 0
    for i in m.indices {  // SITE I56.a
        for j in m[i].indices {  // SITE I56.b
            s += m[i][j]
        }
    }
    return s
}

public func idiom_I57_dense_storage_order(_ a: [Int], _ cols: Int) -> Int {
    let rows = a.count / cols
    var s = 0
    for i in 0..<rows {  // SITE I57.a
        for j in 0..<cols {
            s += a[i * cols + j]
        }
    }
    return s
}

public func idiom_I58_dense_cross_order(_ a: [Int], _ cols: Int) -> Int {
    let rows = a.count / cols
    var s = 0
    for j in 0..<cols {  // SITE I58.a
        for i in 0..<rows {
            s += a[i * cols + j]
        }
    }
    return s
}

public func idiom_I59_erase_while_iterating(_ a: inout [Int]) {
    var i = 0
    while i < a.count {  // SITE I59.a
        if a[i] < 0 { a.remove(at: i) } else { i += 1 }
    }
}

public func idiom_I60_insert_dup_index(_ a: inout [Int]) {
    var i = 0
    while i < a.count {  // SITE I60.a
        if a[i] < 0 {
            a.insert(a[i], at: i + 1)
            i += 2
        } else {
            i += 1
        }
    }
}

public func idiom_I62_mean_variance_twice(_ a: [Double]) -> Double {
    let n = Double(a.count)  // SITE I62.a
    var m = 0.0
    for x in a {  // SITE I62.b
        m += x
    }
    m /= n
    var s = 0.0
    for x in a {  // SITE I62.c
        s += (x - m) * (x - m)
    }
    return s / n
}

public func idiom_I63_len_bound_absorbed(_ a: [Int]) -> Int {
    let n = a.count
    var s = 0
    for i in 0..<n {  // SITE I63.a
        s += a[i]
    }
    return s
}

public func idiom_I64_cursor_loop_explicit(_ a: [Int]) -> Int {
    var s = 0
    var it = a.makeIterator()
    while let x = it.next() {  // SITE I64.a
        s += x
    }
    return s
}

public func idiom_I66_subrange_sum_const_ends(_ a: [Int]) -> Int {
    a.dropFirst().dropLast().reduce(0, +)  // SITE I66.a
}

public func idiom_I67_kth_character(_ s: String, _ k: Int) -> Character {
    s[s.index(s.startIndex, offsetBy: k)]  // SITE I67.a
}

public func idiom_I68_insertion_sort(_ a: inout [Int]) {
    for i in a.indices.dropFirst() {  // SITE I68.a
        let key = a[i]
        var j = i
        while j > 0 && a[j - 1] > key {  // SITE I68.b
            a[j] = a[j - 1]
            j -= 1
        }
        a[j] = key
    }
}

func cSum(_ p: UnsafePointer<Int>, _ n: Int) -> Int {
    var s = 0
    for i in 0..<n { s += p[i] }  // HELPER-SITE (belongs to cSum, not compared)
    return s
}

public func idiom_I69_pass_to_c_api(_ a: [Int]) -> Int {
    a.withUnsafeBufferPointer { cSum($0.baseAddress!, $0.count) }  // SITE I69.a
}

public func idiom_I72_compare_substring_positions(_ s: String) -> Bool {
    guard let r1 = s.firstRange(of: "ab"),  // SITE I72.a
          let r2 = s.firstRange(of: "cd")  // SITE I72.b
    else { return false }
    return r1.lowerBound < r2.lowerBound
}

public func idiom_I73_string_contains_char(_ s: String, _ c: Character) -> Bool {
    s.contains(c)  // SITE I73.a
}

public func idiom_I76_async_stream_sum(_ stream: AsyncStream<Int>) async -> Int {
    var s = 0
    for await x in stream {  // SITE I76.a
        s += x
    }
    return s
}

public func idiom_I77_recursive_sum(_ s: ArraySlice<Int>) -> Int {
    s.isEmpty ? 0 : s.first! + idiom_I77_recursive_sum(s.dropFirst())  // SITE I77.a
}

public func idiom_I78_recursive_max_split(_ s: ArraySlice<Int>) -> Int {
    if s.count == 1 { return s[s.startIndex] }
    let mid = s.startIndex + s.count / 2
    return max(idiom_I78_recursive_max_split(s[..<mid]),  // SITE I78.a
               idiom_I78_recursive_max_split(s[mid...]))
}

public func idiom_I79_broadcast_axpy_inplace(_ a: Double, _ x: [Double], _ y: inout [Double]) {
    for i in y.indices {  // SITE I79.a
        y[i] += a * x[i]
    }
}

public func idiom_I80_broadcast_scalar_map(_ a: [Int]) -> [Int] {
    a.map { $0 + 1 }  // SITE I80.a
}

public func idiom_I81_skip_absent_sum(_ a: [Int?]) -> Int {
    a.compactMap { $0 }.reduce(0, +)  // SITE I81.a
}

public func idiom_I85_option_map_trap(_ o: Int?) -> Int? {
    o.map { $0 * 2 }  // NOSITE I85
}

public func idiom_I86_keyed_lookup_trap(_ d: [Int: Int], _ k: Int) -> Int {
    d[k] ?? 0  // NOSITE I86
}

public func idiom_I87_find_in_hashmap(_ d: [Int: Int], _ t: Int) -> Int {
    d.first(where: { $0.value > t })?.key ?? -1  // SITE I87.a
}

public func idiom_I88_hashmap_values_sum_loop(_ d: [Int: Int]) -> Int {
    var s = 0
    for (_, v) in d {  // SITE I88.a
        s += v
    }
    return s
}

public func idiom_I91_io_count_nonempty() -> Int {
    var n = 0
    while let line = readLine() {  // SITE I91.a
        if line != "" { n += 1 }
    }
    return n
}

public func idiom_I92_macro_argument_all(_ a: [Int]) {
    assert(a.allSatisfy { $0 > 0 })  // SITE I92.a
}

public func gsum<C: RandomAccessCollection>(_ c: C) -> Int where C.Element == Int {
    var s = 0
    for x in c {  // SITE I94.a
        s += x
    }
    return s
}

public func idiom_I94_generic_overconstrained(_ a: [Int]) -> Int {
    gsum(a)  // SITE I94.i
}

public func idiom_I95_generic_unconstrained_index<C: RandomAccessCollection>(_ c: C) -> C.Element {
    c[c.index(c.startIndex, offsetBy: c.count / 2)]  // SITE I95.a
}

public func idiom_I101_index_write_single(_ a: inout [Int], _ k: Int, _ x: Int) {
    a[k] = x  // SITE I101.a
}

public func idiom_I102_swap_two(_ a: inout [Int], _ i: Int, _ j: Int) {
    a.swapAt(i, j)  // SITE I102.a
}

public func idiom_I103_slice_variable_sum(_ a: [Int], _ i: Int, _ j: Int) -> Int {
    a[i..<j].reduce(0, +)  // SITE I103.a
}

public func idiom_I104_back_access(_ a: [Int]) -> Int? {
    a.last  // SITE I104.a
}

public func idiom_I105_prealloc_then_fill(_ a: [Double]) -> [Double] {
    var out = [Double](repeating: 0, count: a.count)  // SITE I105.a
    for i in a.indices {  // SITE I105.b
        out[i] = a[i] * 2.0
    }
    return out
}

public func idiom_I106_pop_back(_ a: inout [Int]) {
    a.removeLast()  // SITE I106.a
}

public func idiom_I107_push_back(_ a: inout [Int], _ x: Int) {
    a.append(x)  // SITE I107.a
}

public func idiom_I109_nested_pairs_loop(_ a: [Int], _ t: Int) -> Int {
    var n = 0
    for i in a.indices {  // SITE I109.a
        for j in (i + 1)..<a.count {  // SITE I109.b
            if a[i] + a[j] == t { n += 1 }
        }
    }
    return n
}

public func idiom_I110_is_empty_check(_ a: [Int]) -> Int {
    if a.isEmpty { return 0 }  // SITE I110.a
    return 1
}

// ======================================================================== spec v2 idioms
// (I111-I207; each covers a codebook v2 rule, see ../catalogue.md)

public func idiom_I111_bound_equals_creation_length(_ n: Int) -> Int {
    let a = [Int](repeating: 1, count: n)
    var s = 0
    for i in 0..<n { s += a[i] }  // SITE I111.a
    return s
}

public func idiom_I112_bound_unrelated_prefix(_ p: UnsafePointer<Double>, _ n: Int) -> Double {
    var s = 0.0
    for i in 0..<n { s += p[i] }  // SITE I112.a
    return s
}

public func idiom_I113_slice_local_multi(_ a: [Int], _ lo: Int, _ hi: Int) -> Int {
    let s = a[lo..<hi]  // SITE I113.a
    var t = 0
    for x in s { t += x }  // SITE I113.b
    return t + s.count  // SITE I113.c
}

func consumeSlice(_ s: ArraySlice<Int>) -> Int {
    s.reduce(0, +)  // HELPER-SITE (belongs to consumeSlice, not compared)
}

public func idiom_I114_slice_passed_unknown(_ a: [Int], _ k: Int) -> Int {
    consumeSlice(a[k...])  // SITE I114.a
}

public func idiom_I115_whole_range_view_trap(_ a: [Int]) -> Int {
    consumeSlice(a[...])  // NOSITE I115
}

public func idiom_I116_const_bounds_slice_sum(_ a: [Int]) -> Int {
    a[2..<5].reduce(0, +)  // SITE I116.a
}

func cFill(_ p: UnsafeMutablePointer<Int32>, _ n: Int) {
    for i in 0..<n { p[i] = 0 }  // HELPER-SITE (belongs to cFill, not compared)
}

public func idiom_I118_implicit_pointer_bridge(_ start: [Int32]) -> [Int32] {
    var buf = start
    cFill(&buf, buf.count)  // SITE I118.a
    return buf
}

public func idiom_I119_string_concat_two(_ a: String, _ b: String) -> String {
    a + b  // SITE I119.a
}

public func idiom_I120_string_concat_literal(_ s: String) -> String {
    s + ".txt"  // SITE I120.a
}

public func idiom_I121_string_append_seq(_ s: inout String, _ t: String) {
    s += t  // SITE I121.a
}

public func idiom_I122_string_decode_ctor(_ bytes: [UInt8]) -> String {
    String(decoding: bytes, as: UTF8.self)  // SITE I122.a
}

public func idiom_I123_string_conversion_trap(_ sub: Substring) -> String {
    String(sub)  // NOSITE I123
}

public func idiom_I125_string_replace_eager(_ s: String) -> String {
    s.replacing("ab", with: "x")  // SITE I125.a
}

public func idiom_I126_split_last(_ s: String) -> String? {
    s.split(separator: Character(",")).last.map(String.init)  // SITE I126.a
}

public func idiom_I128_retraversal_branches(_ a: [Int], _ c: Bool, _ x: Int) -> Bool {
    if c {
        return a.contains(x)  // SITE I128.a
    }
    return a.contains(where: { $0 > x })  // SITE I128.b
}

public func idiom_I129_nested_rerun_other_source(_ a: [Int], _ b: [Int]) -> Int {
    var n = 0
    for x in a {  // SITE I129.a
        for y in b {  // SITE I129.b
            if x == y { n += 1 }
        }
    }
    return n
}

public func idiom_I130_continued_cursor(_ a: [Int]) -> Int {
    var it = a.makeIterator()
    var s = 0
    while let x = it.next() {  // SITE I130.a
        if x != 0 {
            s += x
            break
        }
    }
    while let x = it.next() { s += x }  // SITE I130.b
    return s
}

public func idiom_I131_secondary_cursor_compaction(_ a: [Int], _ out: inout [Int]) -> Int {
    var k = 0
    for i in 0..<a.count {  // SITE I131.a
        if a[i] > 0 {
            out[k] = a[i]
            k += 1
        }
    }
    return k
}

public func idiom_I132_foreach_var_index(_ a: [Int], _ idxs: [Int]) -> Int {
    var s = 0
    for idx in idxs { s += a[idx] }  // SITE I132.a
    return s
}

public func idiom_I133_derived_local_index(_ a: [Int], _ cols: Int) -> Int {
    let rows = a.count / cols
    var s = 0
    for r in 0..<rows {  // SITE I133.a
        for c in 0..<cols {
            let k = r * cols + c
            s += a[k]
        }
    }
    return s
}

public func idiom_I134_header_subscript_outer(_ m: [[Int]]) -> Int {
    var s = 0
    for i in 0..<m.count {  // SITE I134.a
        for x in m[i] { s += x }  // SITE I134.b
    }
    return s
}

public func idiom_I135_bounds_check_guard(_ a: [Int], _ i: Int) -> Int {
    i < a.count ? a[i] : 0  // SITE I135.a
}

public func idiom_I139_generic_element_only<T>(_ a: [T]) -> Int {
    var n = 0
    for _ in a { n += 1 }  // SITE I139.a
    return n
}

public final class Win {
    public var alpha = 1.0
}

public func idiom_I141_reference_element_field_write(_ ws: [Win]) {
    for w in ws { w.alpha = 0 }  // SITE I141.a
}

public func idiom_I142_assert_in_loop(_ a: [Int]) -> Int {
    var s = 0
    for x in a {  // SITE I142.a
        precondition(x >= 0)
        s += x
    }
    return s
}

struct NegativeElement: Error {}
func check(_ x: Int) throws -> Int {
    if x < 0 { throw NegativeElement() }
    return x
}

public func idiom_I143_throwing_check_in_loop(_ a: [Int]) throws -> Int {
    var s = 0
    for x in a { s += try check(x) }  // SITE I143.a
    return s
}

public func idiom_I144_infinite_source_loop(_ log: inout [Int]) -> Never {
    for n in 0... { log.append(n) }  // SITE I144.a
    fatalError("unreachable")
}

func sinkCall() {}
public func idiom_I146_counting_foreach_trap() {
    (1...3).forEach { _ in sinkCall() }  // NOSITE I146
}

func contains(_ a: [Int], _ x: Int) -> Bool {
    a.contains(x)  // HELPER-SITE (belongs to contains, not compared)
}

public func idiom_I147_repo_wrapper_call_trap(_ a: [Int], _ x: Int) -> Bool {
    contains(a, x)  // NOSITE I147
}

public struct Counter {
    public var n: Int
    public var count: Int { n }
}

public func idiom_I148_user_method_trap(_ c: Counter) -> Int {
    c.count  // NOSITE I148
}

public func idiom_I150_first_element(_ a: [Int]) -> Int {
    a[0]  // SITE I150.a
}

let center = 2
public func idiom_I151_const_index_named(_ a: [Int]) -> Int {
    a[center]  // SITE I151.a
}

public func idiom_I154_float_range_map() -> [Double] {
    stride(from: 0.0, to: 1.0, by: 0.1).map { $0 * 2 }  // SITE I154.a
}

public struct Ring {
    var d: [Int]
    public subscript(i: Int) -> Int { d[i % d.count] }  // HELPER-SITE (belongs to Ring, not compared)
}

public func idiom_I159_repo_type_positional_subscript(_ r: Ring, _ k: Int) -> Int {
    r[k]  // SITE I159.a
}

public func idiom_I161_back_via_prev_end(_ a: [Int]) -> Int {
    a[a.index(before: a.endIndex)]  // SITE I161.a
}

public func idiom_I164_merge_maps(_ d1: inout [Int: Int], _ d2: [Int: Int]) {
    d1.merge(d2) { old, _ in old }  // SITE I164.a
}

public func idiom_I165_size_compare_zero(_ a: [Int]) -> Bool {
    a.count > 0  // SITE I165.a
}

func isPrefix(_ p: ArraySlice<Int>, _ s: ArraySlice<Int>) -> Bool {
    if p.isEmpty { return true }
    if s.isEmpty || p.first != s.first { return false }
    return isPrefix(p.dropFirst(), s.dropFirst())  // SITE I169.a
}

public func idiom_I169_recursion_mismatch_exit(_ p: [Int], _ s: [Int]) -> Bool {
    isPrefix(p[...], s[...])
}

public func idiom_I170_worklist_loop(_ start: [Int]) -> Int {
    var st = start
    var n = 0
    while let x = st.popLast() {  // SITE I170.a
        if x > 1 { st.append(x / 2) }
        n += 1
    }
    return n
}

public func idiom_I171_descending_interior_start(_ a: [Int], _ s: Int, _ out: inout [Int]) {
    for i in stride(from: s, through: 0, by: -1) { out.append(a[i]) }  // SITE I171.a
}

public func idiom_I172_modulo_wrap_neighbour(_ a: [Int]) -> Int {
    let n = a.count
    var s = 0
    for i in 0..<n { s += a[i] * a[(i + 1) % n] }  // SITE I172.a
    return s
}

public func idiom_I173_reversed_lockstep(_ a: [Int], _ b: [Int], _ out: inout [Int]) {
    for i in (0..<a.count).reversed() { out.append(a[i] + b[i]) }  // SITE I173.a
}

func useAt(_ a: [Int], _ i: Int) {}
public func idiom_I175_escaping_loop_position(_ a: [Int]) {
    for i in 0..<a.count { useAt(a, i) }  // SITE I175.a
}

public func idiom_I176_conditional_compilation(_ a: [Int]) -> Int {
    var s = 0
    #if CONF_FAST_PATH
    for x in a { s += x }  // SITE I176.a
    #else
    for x in a { s += x }  // SITE I176.b
    #endif
    return s
}

public func idiom_I185_shift_left_in_place(_ a: inout [Int]) {
    for i in 0..<(a.count - 1) { a[i] = a[i + 1] }  // SITE I185.a
}

public func idiom_I186_split_collect_pieces(_ s: String) -> [Substring] {
    s.split(separator: Character(","))  // SITE I186.a
}

public func idiom_I187_text_case_map(_ s: String) -> String {
    s.uppercased()  // SITE I187.a
}

func consumeArray(_ a: [Int]) -> Int { a.count }
public func idiom_I191_materialize_passed_on(_ a: [Int]) -> Int {
    consumeArray(a.map { $0 + 1 })  // SITE I191.a
}

public func idiom_I192_eager_then_short_circuit(_ a: [Int], _ b: [Int]) -> Bool {
    zip(a, b).map { $0 == $1 }.allSatisfy { $0 }  // SITE I192.a
}

public func idiom_I197_size_local_two_reads(_ a: [Int]) -> Int {
    let n = a.count
    return a[n - 1] - a[n - 2]  // SITE I197.a I197.b
}

public func idiom_I198_last_element_test_in_loop(_ a: [Int], _ out: inout [Int]) {
    for i in 0..<a.count { out.append(i + 1 < a.count ? a[i] : -a[i]) }  // SITE I198.a
}

public func idiom_I200_regex_search(_ s: String) -> Bool {
    s.contains(try! Regex("[0-9]+"))  // SITE I200.a
}

public func idiom_I201_parse_trap(_ s: String) -> Int {
    Int(s) ?? 0  // NOSITE I201
}
