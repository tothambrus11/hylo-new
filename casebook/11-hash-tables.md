# 11. Hash tables: first position, position stability, order

Demonstration: [demos/11-hash-tables/](demos/11-hash-tables/),
[output.txt](demos/11-hash-tables/output.txt).

## 1. The problem

An open-addressing or bucket table is traversed by scanning slots. After many erasures the
table keeps its capacity, so finding the first occupied slot, or the next one, can cost time
proportional to the capacity rather than to the number of elements. Insertion can rehash, which
moves every element and reorders the traversal.

```swift
var d = [Int: Int](); for i in 0..<1_000_000 { d[i] = i }
for k in Array(d.keys).dropLast() { d.removeValue(forKey: k) }    // capacity kept, 1 element
_ = d.startIndex                                                    // how much does this cost?
```

## 2. Why it strains a protocol

- **Complexity of the first position and of a step.** C++ requires container `begin()` in
  constant time and unordered iteration in linear time in the size [cpp F2.15]; Swift expects
  O(1) `startIndex` and documents `Dictionary.startIndex` as "amortized O(1)" [swift B.7].
  A scan over empty slots meets neither unless the table keeps extra structure (a list of
  nodes, a cached floor).
- **Position stability under mutation.** Rehashing invalidates positions; erasing should not.
- **Order of positions.** Traversal order is arbitrary and changes on rehash; positions are not
  ordered in any meaningful sense (Flux 1.0 makes node-based and unordered containers
  iterable-only [seed]).

## 3. How each design handles it

| Design | First position | Stability | Order | Source |
|---|---|---|---|---|
| C++ std (`unordered_map`) | `begin()` constant by requirement; libstdc++ keeps a singly linked list of all nodes (a "before begin" node), so `begin` and iteration cost O(1) and O(size) whatever the bucket count | iterators invalidated by rehash, not by erasing other elements; `erase(it)` returns the next iterator (LWG 579 discussed its cost) | arbitrary; changes on rehash | [cpp F2.15, F5 table] |
| range-v3 / Flux | inherit the container (Flux via `from_range`: multipass; Flux 1.0: iterable only) | — | — | [cpp F4.15] |
| Rust std (`HashMap`, hashbrown) | `iter().next()` scans control-byte groups: O(capacity) after mass removal | the borrow checker forbids insertion during iteration; positions are keys; `extract_if`/`retain` for removal | arbitrary; `iter` is exact-size, not double-ended | [rust §1 probe table, §3] |
| Swift stdlib (`Dictionary`, `Set`) | `startIndex` scans the occupancy bitmap from word 0 on every call, no cache (`HashTable.swift:314-339`) | indices are invalidated by mutation and checked (trap) | arbitrary; collection, not bidirectional | [swift B.7, surprise 1, disagreement 7] |
| swift-collections | `TreeSet`/`TreeDictionary` (hash tries) refuse bidirectionality because "order is meaningless" | — | — | [swift F.5, surprise 5] |
| Julia Base (`Dict`) | the state is a slot index; `iterate` starts at the cached floor `idxfloor` (`base/dict.jl:73, 701-705`) but does not advance it; only `pop!(d)` does (`:617-619`) | `age` counter detects concurrent writes; mutation during iteration is not guarded | arbitrary | [julia F5.3], primary |
| D ranges | built-in associative arrays iterate by `byKey`/`byValue`; no positions (not surveyed in detail) | — | — | [shallow §1] (thin) |
| EoP | hash tables appear only as an example of segmented structures (array of buckets) in Austern's paper | — | — | [eop, Austern] |
| Shallow tier | Python and Java `LinkedHashMap` keep insertion order; Go randomises map order on purpose | — | — | [shallow §13(d) item 3] |

## 4. Demonstration

Instructions executed (callgrind) to obtain the first element, and to iterate fully, after
inserting n keys and removing all but the key that comes last in iteration order (C++: the last inserted key), with capacity
kept (`output.txt`; Rust uses `DefaultHasher` with fixed keys and Swift runs with
`SWIFT_DETERMINISTIC_HASHING=1`, so the layout is reproducible):

| n | buckets / capacity (C++ / Rust / Swift) | C++ `begin()` | C++ iterate | Rust `iter().next()` | Rust iterate | Swift `startIndex` | Swift iterate |
|---|---|---|---|---|---|---|---|
| 10 000 | 10 273 / 13 057 / 12 288 | 5 | 12 | 7 182 | 6 173 | 2 984 | 2 014 |
| 100 000 | 172 933 / 69 976 / 196 608 | 5 | 12 | 57 358 | 49 181 | 29 864 | 28 894 |
| 1 000 000 | 1 447 153 / 1 811 322 / 1 572 864 | 5 | 12 | 917 518 | 786 461 | 230 568 | 229 598 |

Julia (minimum wall time): `first(d)` 4.2 µs, 66 µs, 512 µs for 16 384, 262 144 and 2 097 152
slots, the same as a full iteration: linear in the slot count, despite the floor cache.

Stability and order: a libstdc++ `unordered_map` rehash kept the relative order of the first 12
keys at 0 of 12 positions; Rust rejects insertion while iterating (compile check); a Swift
`Dictionary` index taken before growth **traps** when used (exit status 132); Julia, iterating
with an explicit state while inserting 101 keys midway, visited 108 entries of 109 with no
error.

Confirmed: [swift surprise 1 / disagreement 7]'s analysis, which the survey had not measured:
`Dictionary.startIndex` costs O(capacity/64) bitmap words per call (about 9 instructions per
word here) and is not amortized O(1) over repeated calls. New: the same O(capacity) first-element
cost in Rust and Julia; libstdc++ is O(1) because of its node list. Not run: D.

## 5. Design positions

| Position | Designs |
|---|---|
| Node list threaded through the table: O(1) first position, O(size) traversal, extra pointer per node | libstdc++ `unordered_map` |
| Scan slots: O(capacity) first position after erasures, no extra space | Rust, Swift, Julia (floor cache only partly used) |
| Positions checked for validity (trap or age counter) | Swift (trap), Julia (`age`, not checked in iteration) |
| Positions are keys only; no structural mutation during traversal | Rust |
| Hash containers are not multipass collections (iterable only) | Flux 1.0, swift-collections `TreeSet` (not bidirectional) |

## 6. What usage data could tell us

The deciding frequency is **the share of hash-table traversals (and `startIndex`/`begin`/
`first` calls) on tables that have shrunk a lot without being rebuilt**, which static analysis
can only approximate by finding erase-heavy code followed by iteration; plus **the share of
hash-table traversals by position rather than `for`-`in`** [swift question 6] and **how often
iteration over a hash map is followed by sorting** (re-imposing an order) [rust question 7]. The
share of traversal sources that are hash tables at all decides how much code Flux 1.0's
"iterable only" rule touches [cpp question 8].
