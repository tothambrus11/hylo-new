# 15. Erasing while traversing (extra case)

Demonstration: [demos/15-erase-while-traversing/](demos/15-erase-while-traversing/),
[output.txt](demos/15-erase-while-traversing/output.txt).

Added because it separates designs by **position validity under structural change**, which
cases 01-14 touch only through caches (01, 02) and rehashing (11).

## 1. The problem

Removing the elements that satisfy a condition while traversing a container: the removal
invalidates or shifts positions, and in an array each removal moves the tail, so one removal per
step is quadratic.

```cpp
for (auto it = v.begin(); it != v.end();)
    if (bad(*it)) it = v.erase(it); else ++it;    // correct, but O(n^2) moves for a vector
```

## 2. Why it strains a protocol

- **Position validity**: after `erase`, positions at and after the erased element are invalid
  (arrays) or only the erased one is (node containers); the protocol must either return a fresh
  position, forbid mutation during traversal, or iterate over a snapshot.
- **Complexity**: the natural element-by-element formulation is quadratic for arrays; a
  one-pass bulk operation (erase-remove, `retain`, `filter!`) is linear.

## 3. How each design handles it

| Design | Mechanism | Source |
|---|---|---|
| C++ std | `erase(it)` returns the next valid iterator (all sequence and node containers, including unordered); invalidation rules per container; `std::erase_if` (C++20) does the one-pass remove | [cpp F1.3, F2.15] |
| range-v3 | actions (`actions::remove_if`) as eager in-place operations | [cpp F3.9] |
| Flux | no structural mutation in the protocol | [cpp F4.9] |
| Rust std | the borrow checker rejects structural mutation while an iterator borrows the collection; `retain`, `retain_mut`, `extract_if`, `drain` do it in one pass | [rust §1.9] |
| rs-stl | no structural mutation | [rust §6 field 9] |
| Swift stdlib | `for-in` iterates a copy of the array (value semantics), so removals inside the loop do not affect the traversal; `removeAll(where:)` is the one-pass operation; dictionary indices trap after mutation (case 11) | [swift B.9] |
| Julia Base | arrays iterate by index; `deleteat!` during a `for` loop shifts later elements under the loop (skips); `filter!` is the one-pass operation; `Dict` deletion during iteration happens to work | [julia F2, F5] |
| D ranges | `foreach` forbids resizing or reallocating the aggregate during iteration; containers take ranges for removal (`linearRemove`), and `stableRemove` "guarantees iterators are not invalidated" (a false friend: D has no iterators) | [shallow §1 F3, F17] |
| EoP | linked structures: parts are "permanently placed", erase does not invalidate other iterators; extent-based: "Insert and erase invalidate certain iterators following specific rules for each implementation" | [eop F5.3] |
| Shallow tier | Java fail-fast iterators (`ConcurrentModificationException`), spliterator binding and fail-fast policies | [shallow §2] |

## 4. Demonstration

From `output.txt`, removing the even elements of `0..N`:

| N | C++ `vector`: `erase(it)` loop, element moves | C++ `std::erase_if` moves | C++ `list` loop moves | Rust `remove(i)` loop, instructions | Rust `retain`, instructions | Swift `remove(at:)` loop, instructions | Swift `removeAll(where:)`, instructions |
|---|---|---|---|---|---|---|---|
| 1 000 | 250 000 | 500 | 0 | 214 115 | 8 948 | 271 839 | 62 535 |
| 10 000 | 25 000 000 | 5 000 | 0 | 198 238 917 | 85 458 | 198 472 485 | 283 377 |
| 100 000 | 2 500 000 000 | 50 000 | 0 | 19 999 363 960 | 850 501 | 20 001 351 491 | 2 488 127 |

Semantics of mutation during a traversal of 10 elements: Swift `for-in` visits all 10 (it
traverses a copy) and the array ends as `[1, 3, 5, 7, 9]`; Julia visits 5 of 10 (each deletion
shifts the next element under the loop; the result happens to be right because only odd
elements are skipped); a C++ `unordered_map` loop with `it = m.erase(it)` visits all 1 000
entries; Julia `Dict` deletion during iteration visits all 1 000. Rust rejects `v.remove(i)`
inside `for x in v.iter()` (compile check).

Confirmed: quadratic cost of element-wise erasure in arrays in all three compiled languages (the
Rust and Swift counts include `memmove`; the step from N = 1 000 to 10 000 is larger than
quadratic because of how short moves are executed, from 10 000 to 100 000 it is 100-fold);
linear bulk operations; the four different answers to validity (fresh position, compile-time
exclusion, snapshot, unguarded shifting).

## 5. Design positions

| Position | Designs |
|---|---|
| Mutation during traversal allowed; the mutating call returns a fresh position | C++ |
| Mutation during traversal rejected statically | Rust |
| Traversal over a snapshot (value semantics) | Swift arrays |
| Allowed and unguarded (positions shift silently) | Julia arrays, D (spec forbids resizing, not checked) |
| Detected at run time | Java fail-fast, Swift dictionary index trap, Julia `Dict` age counter (not used by iteration) |

## 6. What usage data could tell us

The deciding frequency is **the share of loops over arrays that erase from the container being
traversed** (`it = v.erase(it)`, `v.remove(i)` inside an index loop, `deleteat!` inside a loop)
**versus the bulk forms** (`erase_if`, erase-remove, `retain`, `removeAll(where:)`, `filter!`),
and how many of the element-wise loops are on node containers, where they are linear.
