# 13. Ordered trees and sorted containers

Demonstration: [demos/13-ordered-trees/](demos/13-ordered-trees/),
[output.txt](demos/13-ordered-trees/output.txt).

## 1. The problem

A balanced search tree can step to the successor (amortized O(1), worst case O(log n)), jump to a
key in O(log n), and, if nodes store subtree sizes, jump by a count in O(log n). It is naturally
bidirectional, its positions are stable under insertion and erasure of other elements, and its
positions are totally ordered by the keys. None of the linear hierarchies has a level for
"O(log n) jumps": the tree is classified as bidirectional, so `next(it, k)` and `distance` are
linear.

```cpp
std::set<long> s = ...;
auto a = s.lower_bound(500000);           // O(log n)
auto b = std::next(s.begin(), 500000);    // O(n): no rank information is used
```

## 2. Why it strains a protocol

- **Complexity of a step**: EoP and C++ assume a constant-time successor (C++: amortized);
  a tree step is O(log n) in the worst case [julia surprise 5].
- **Jumps**: logarithmic jumps fall between "linear" and "constant" and have no level in C++,
  Swift, Rust, D or EoP; Swift's `TreeSet` offers O(log n) offsets without being random access
  [swift F.6, surprise 5].
- **Position stability and order**: positions survive unrelated insertions and erasures, and
  they are totally ordered, which is what Flux 1.0 requires of collections, yet node-based
  containers are "iterable only" there [seed]; C++26 `hive` is the standard example of ordered
  positions without random access [cpp surprise 5].

## 3. How each design handles it

| Design | Classification | Step | Jump by key / by count | Position stability | Source |
|---|---|---|---|---|---|
| C++ std (`set`, `map`) | bidirectional, sized | amortized O(1) | `lower_bound` O(log n) / `next(it, k)` O(k) | erasure invalidates only the erased element's iterators | [cpp F1.15, F2.15] |
| range-v3 | as std | — | — | — | [cpp F3.15] |
| Flux as released | via `from_range`: bidirectional sequence with iterator cursor | — | — | dangling cursors possible for `from_range` [cpp F4.3] | [cpp F4.15] |
| Flux 1.0 as proposed | "Node-based containers are iterable only" | — | — | — | [seed], [cpp F4.15] |
| Rust std (`BTreeMap`, `BTreeSet`) | `iter` double-ended, exact-size; no positions; `range(k..)` | — | `range` O(log n) / `iter().nth(k)` O(k); unstable gap cursors (`lower_bound` → `Cursor`) | the borrow checker forbids mutation during iteration; keys are the stable handles | [rust §3 table] |
| rs-stl | no tree collection | — | — | — | [rust §6] |
| Swift stdlib | no sorted container | — | — | — | [swift B.15] |
| swift-collections | sorted collections are behind an unstable trait; `TreeSet` (a hash trie, unordered) is a `Collection` that is deliberately not bidirectional, with O(log n) `index(offsetBy:)` and `distance` | — | — | — | [swift F.5-6] |
| Julia Base | no sorted container | — | — | — | [julia F5] |
| DataStructures.jl (`SortedDict`, `SortedSet`) | tokens `(container, semitoken)`, O(1) validity `status`, total order via `compare` (O(log n)) | `advance`/`regress` documented O(log n) | `searchsortedfirst` O(log n) / `t + j` O(j + log n) | semitokens survive insertions | [julia F5.3] |
| D ranges | `std.container.RedBlackTree`: bidirectional ranges; `remove(r)` costs "nr * log nc" | — | `lowerBound`/`upperBound`/`equalRange` return ranges | — | [shallow §1 F7] |
| EoP | linked structures and bifurcate coordinates (ch. 7) for trees; bidirectional iterators assume constant `predecessor` | — | — | "permanently placed" parts in linked structures | [eop F2, F5.3] |
| Shallow tier | Clojure `Sorted` with `seqFrom` (key positioning); Java `NavigableMap` views | — | — | — | [shallow §13(d) item 4] |

## 4. Demonstration

Instructions executed (callgrind), `output.txt`:

| n | C++ `set` traverse / element | C++ `next(begin, n/2)` | C++ `lower_bound(n/2)` | C++ `distance(begin,end)` | Rust `BTreeSet` traverse / element | Rust `iter().nth(n/2)` | Rust `range(n/2..)` | Swift `TreeSet` `index(offsetBy: n/2)` | Swift `TreeSet` `distance` |
|---|---|---|---|---|---|---|---|---|---|
| 10 000 | 21.75 | 103 726 | 128 | 217 467 | 21.93 | 104 683 | 428 | 2 257 | 1 091 |
| 100 000 | 21.75 | 1 037 472 | 155 | 2 174 951 | 21.93 | 1 046 620 | 438 | 2 758 | 1 394 |
| 1 000 000 | 21.75 | 10 374 964 | 180 | 21 749 939 | 21.93 | 10 465 954 | 393 | 3 337 | 1 394 |

Julia `SortedSet` (minimum wall time): 1 000 `advance` steps from the start cost 9.2-9.4 ns per
step at n = 10 000, 100 000 and 1 000 000 (no growth); full traversal 9.8 to 18 ns per element
(growth from memory effects, not from the step count); `searchsortedfirst` 66-81 ns. A semitoken
stays valid (`status` 1) after 101 insertions; a C++ iterator to an element stays valid after
inserting and erasing other keys.

Confirmed: amortized constant traversal for C++ and Rust trees; logarithmic key jumps; linear
count jumps when the protocol has no rank operation (C++, Rust); logarithmic count jumps in
Swift's `TreeSet` without random-access conformance; `TreeSet` is neither bidirectional nor
random access. **Qualification of [julia surprise 5]:** DataStructures documents `advance` as
O(log n), and the code climbs the tree (`src/balanced_tree.jl:529-560`), but measured over runs
of steps the cost per step is constant: the O(log n) is a worst case for a single step, the same
as C++'s `set::iterator::operator++`, which the standard requires only to be amortized constant.
It does not set DataStructures apart from C++ or Rust.

## 5. Design positions

| Position | Designs |
|---|---|
| Bidirectional, positions ordered by key but no position `<`; count jumps linear | C++ `set`/`map` |
| Ordered positions with validity check and order operation, logarithmic | DataStructures.jl tokens, C++26 `hive` (ordered, not a tree) |
| No positions; key ranges instead | Rust `BTreeMap::range`, D `RedBlackTree` ranges, Clojure `seqFrom` |
| Logarithmic offsets without random-access conformance | swift-collections `TreeSet` |
| Trees excluded from the multipass collection protocol | Flux 1.0 (iterable only) |

## 6. What usage data could tell us

The deciding frequencies are **how often ordered containers are traversed backwards or by
position** (stored iterators, `prev`, `rbegin`, `range(..).rev()`), **how often a count-based
jump is applied to them** (`std::next(it, k)`, `advance`, `iter().nth(k)`, which would profit
from a logarithmic level), and **how often their positions are stored and compared** (which
Flux 1.0's ordered positions would support but its "iterable only" rule withholds) [eop
questions 3-5; rust question 10; julia question 11].
