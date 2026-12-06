# 16. A library reverse that is quadratic on non-random-access collections (extra case)

Demonstration: [demos/16-quadratic-reverse/](demos/16-quadratic-reverse/),
[output.txt](demos/16-quadratic-reverse/output.txt).

Added from [rust disagreement 8]: rs-stl documents `reverse` as O(n) but the survey found, by
reading, a loop that calls an O(n) `count()` per iteration. It separates designs by **whether
the size of a subrange is known in O(1) without random access**, and by **whether reversal
needs positions at all**.

## 1. The problem

Reversing in place swaps the first and last elements and shrinks the range from both ends. The
loop must know when the ends meet. If it tests `count() > 1` on a range whose count is computed
by walking, each iteration costs O(n) and the whole reverse O(n²).

```rust
// rs-stl, src/algo/bidirectional_collection_ext/mod.rs:29-39 (at 3ae8e0f)
let mut s = self.full_mut();
while s.count() > 1 { s.swap_at(&s.start(), &s.prior(s.end())); s.drop_first(); s.drop_last(); }
```

## 2. Why it strains a protocol

- **Size of a subrange**: in position-based protocols, only random-access collections give
  `distance` in O(1); bidirectional ones must walk. An algorithm written against the
  bidirectional level must test position equality (`first == last` or `next(first) == last`),
  not the count.
- **Documented complexity versus the default implementations** of derived operations: the
  algorithm's documented O(n) holds only if `count` is overridden.
- **Positions versus double-ended consumption**: reversal can be done with a double-ended,
  mutable, single-pass iterator and no positions at all [rust §1.5].

## 3. How each design handles it

| Design | In-place reverse on bidirectional, non-random-access data | Source |
|---|---|---|
| C++ std | `std::reverse`/`ranges::reverse` require bidirectional iterators and compare iterators; O(n) | [cpp F1], demo |
| range-v3 / Flux v0.4 | `ranges::reverse` as std; Flux `inplace_reverse` on bidirectional bounded sequences (`include/flux/op/inplace_reverse.hpp`, not measured) | [cpp F4] |
| Flux 1.0 as proposed | bidirectional collections remain (open question whether the level is worth keeping) | [seed] |
| Rust std | no generic positional reverse; `slice::reverse` only. A double-ended `iter_mut()` (e.g. `LinkedList`) can reverse by swapping `next()` and `next_back()` items, O(n), no positions | [rust §1.5, §2] |
| rs-stl | `BidirectionalCollectionExt::reverse` documented O(n), loops on `count()`, which defaults to an O(n) walk: O(n²) unless the collection is random access | [rust §6 field 7, disagreement 8] |
| Swift stdlib | `MutableCollection.reverse()` on `BidirectionalCollection`, compares indices; O(n) | demo |
| Julia Base | `reverse!` on `AbstractVector` only (indices) | [julia F2] |
| D ranges | `reverse` on bidirectional ranges with swappable elements, by `front`/`back` consumption (unverified here) | [shallow §1] |
| EoP | `reverse_bidirectional` compares iterators (§10.3 p.173); the forward-iterator versions take the count `n` as an argument once rather than recounting (`reverse_n_forward`, divide and conquer, O(n log n); `reverse_n_with_buffer`, 2n assignments) | [eop algorithm table] |

## 4. Demonstration

Position steps (rs-stl) or iterator/index steps (C++, Swift), and element pulls (Rust std), for N
elements (`output.txt`). The rs-stl and Swift collections are thin wrappers over an array that
provide only bidirectional steps and count them; the C++ case wraps `std::list` iterators.

| N | rs-stl `reverse` | N²/4 | C++ `ranges::reverse` (list) | Swift `reverse()` | Rust `LinkedList` `iter_mut` double-ended |
|---|---|---|---|---|---|
| 1 000 | 252 000 | 250 000 | 1 000 | 1 001 | 1 000 |
| 10 000 | 25 020 000 | 25 000 000 | 10 000 | 10 001 | 10 000 |
| 100 000 | 2 500 200 000 | 2 500 000 000 | 100 000 | 100 001 | 100 000 |

All results were checked to be correctly reversed.

Confirmed: the survey's code-reading analysis [rust §6 field 7] that rs-stl's `reverse` is
O(n²) on bidirectional, non-random-access collections (the survey called the gap latent because
every collection shipped with rs-stl is random access; a user collection exposes it). Confirmed
that reversal needs no positions in Rust's model [rust §1.5].

## 5. Design positions

| Position | Designs |
|---|---|
| Positional algorithm terminating on position equality: O(n) | C++, Swift, EoP `reverse_bidirectional` |
| Positional algorithm terminating on a walked count: O(n²) | rs-stl (as written) |
| Double-ended consumption of mutable elements, no positions: O(n) | Rust std (`iter_mut` with `next`/`next_back`), D (`front`/`back`) |
| Index-only | Julia `reverse!`, Rust `slice::reverse` |

## 6. What usage data could tell us

The deciding frequency is **how often in-place reorderings (reverse, rotate, partition) are
applied to non-random-access sources** (lists, trees' value views, user-defined bidirectional
collections) [eop question 1], and, for libraries with derived operations, **how often user
collections override `count`/`distance`** [swift question 9; rust question 13]: when they do
not, every algorithm that uses the derived count is a candidate for this hidden quadratic cost.
