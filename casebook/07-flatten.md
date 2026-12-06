# 07. `flatten` / `join`: positions as pairs, empty inner sequences, backward steps

Demonstration: [demos/07-flatten/](demos/07-flatten/), [output.txt](demos/07-flatten/output.txt).

## 1. The problem

Flattening a sequence of sequences produces a position made of an outer and an inner position.
Empty inner sequences must be skipped: when finding the first element, on every step, and on
every backward step. If the first position is recomputed on request, a long run of leading empty
inner sequences is paid again each time.

```cpp
std::vector<std::vector<int>> vv(100000);          // 100000 empty vectors
vv.push_back({1, 2, 3});
auto j = vv | std::views::join;
j.begin(); j.begin();                               // each call skips 100000 empty vectors
```

## 2. Why it strains a protocol

- **Complexity of the first position.** Same requirement as case 01 (`begin` amortized O(1) in
  C++, `startIndex` O(1) in Swift), and no predicate is involved, only emptiness tests.
- **Ordered positions.** A pair `(outer, inner)` can be ordered lexicographically only if the
  inner positions of *different* inner sequences never need to be compared and the end position
  has a representation. Flux 1.0 requires totally ordered positions for all collections [seed].
- **Backward stepping** must skip empty inner sequences in the other direction and needs the
  inner sequences to be bidirectional and to have an O(1) end.
- **Segmentation.** Flattening is the generic form of Austern's segmented iterator; per-step
  cost includes a segment-boundary test, and segmented algorithms avoid it [eop, "Related
  Stepanov/Austern material"]; see case 12.

## 3. How each design handles it

| Design | First position | Backward | Position order | Source |
|---|---|---|---|---|
| C++ std (`views::join`) | **no cache** for a forward outer range: each `begin()` runs `satisfy()` and skips leading empty inner ranges; the draft caches only for input outer ranges or prvalue inner ranges | bidirectional if outer and inner are bidirectional and inner is common | equality only | [cpp F2.7(b)] |
| range-v3 `views::join` | no cache (`include/range/v3/view/join.hpp:201-224`) | yes | equality only | primary |
| Flux as released | multipass `flatten` when inner elements are references to multipass sequences (`include/flux/op/flatten.hpp:96-99`); `first` skips empties each call | bidirectional | not `ordered_cursor` | primary, demo |
| Flux 1.0 as proposed | not described in the digest (a flatten *collection* would need ordered pair positions) | — | — | [seed] |
| Rust std | no positions; each traversal skips empties once; `Flatten` keeps a front and a back inner iterator, so `next` and `next_back` interleave correctly | `DoubleEndedIterator` if inner ones are | not applicable | [rust §1.5] |
| Swift stdlib (`lazy.joined()`) | **no cache**: `FlattenCollection.startIndex` loops over empty inner collections on every access (`Flatten.swift:226-244`); never random access; FIXME: no custom offset/distance | bidirectional | `Comparable` (required of every index) | [swift D.7] |
| swift-algorithms `joined(by:)` | collection overloads precompute the start index | — | `Comparable` | [swift F.7] |
| Julia Base (`Iterators.flatten`) | no positions; `SizeUnknown`; `length` refuses (`ArgumentError`) unless inner lengths are known constants | `Iterators.reverse` works | not applicable | [julia F1], demo |
| D ranges (`joiner`) | forward, and bidirectional when both levels are ("When both outer and inner ranges of `RoR` are bidirectional", `std/algorithm/iteration.d:3162`) | `back`/`popBack` | no positions | primary |
| EoP | no flatten adaptor; segmented iterators are acknowledged (§12.2: "Checking for the end of the extent makes the iterator traversal functions slower") but not made a concept | — | `<` only at random access | [eop F5, Austern] |

## 4. Demonstration

M empty inner vectors, then `{1,2,3}, {}, {4}`. Outer-element reads, counted through a
transform or map in front of the flatten (`output.txt`):

| M | std 5 × `begin()` | range-v3 5 × `begin()` | Flux 5 × `first()` | Swift 5 × `startIndex` | Rust 5 fresh `next()` | Julia 5 × `first` |
|---|---|---|---|---|---|---|
| 1 000 | 5 005 | 5 005 | 5 005 | 5 005 | 5 005 | 5 005 |
| 100 000 | 500 005 | 500 005 | 500 005 | 500 005 | 500 005 | 500 005 |

Full reverse traversal (4 elements): std `reverse(join)` M + 19 reads; Rust M + 3; Julia
M + 3; **Swift `joined().reversed()` 5M + 15** (for M = 100 000: 500 015), because the reversed
iterator compares with the base's uncached `startIndex` on every step (as in case 03).

Capabilities: std `join` over `vector<vector>` is bidirectional, not random access, not sized,
iterator not totally ordered; Flux `flatten` multipass and bidirectional, cursor not ordered;
Swift indices compare (`i1 < i2 < i3 < endIndex`). Rust `size_hint` is `(0, None)`; Julia
`length` throws for a vector of vectors and also for a tuple of ranges.

Confirmed: no first-position cache in std (as [cpp F2.7(b)] lists), range-v3, Flux and Swift.
**Observation beyond the surveys:** because `join_view` has no cache, the standard's own
`join_view::begin()` is linear in the number of leading empty inner ranges, which is the cost
[range.range] p2 forbids and which `filter_view`, `drop_view` and `chunk_by_view` cache to
avoid. I did not check whether an LWG issue covers this. The Swift reversed-flatten cost was not
in [swift D].

## 5. Design positions

| Position | Designs |
|---|---|
| Positionful flatten, first position recomputed per request | C++ std (forward outer), range-v3, Flux v0.4, Swift `FlattenCollection` |
| Positionful flatten, start precomputed at construction | swift-algorithms `joined(by:)` collection forms |
| Pair positions with a total order | Swift (lexicographic `Comparable`), Flux 1.0 (required; design not shown) |
| Pair positions with equality only | C++ std, range-v3, Flux v0.4 |
| No positions; front and back inner iterators | Rust, Julia, D |

## 6. What usage data could tell us

The deciding frequency is **the share of flatten/join adaptors whose first position (or
emptiness, or front) is requested more than once on the same object**, combined with how often
the outer sequence can contain many empty inner sequences (sparse adjacency lists, bucket arrays,
optional-to-sequence conversions). A second frequency: how often a flattened range is reversed
or stepped backward, and how often its positions are stored or compared (would a total order be
used?) [eop question 8].
