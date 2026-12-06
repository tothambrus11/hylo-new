# 12. Segmented structures: per-step cost, segmented algorithms, contiguous pieces

Demonstration: [demos/12-segmented/](demos/12-segmented/),
[output.txt](demos/12-segmented/output.txt).

## 1. The problem

A deque, ring buffer, rope or chunked array stores elements in several contiguous pieces. A
uniform position (one iterator over all pieces) must test for a piece boundary on every step;
an algorithm that knows the pieces can run a tight loop over each piece instead. The question is
whether the protocol lets an algorithm see the pieces.

```cpp
std::deque<int> d(1'000'000, 1);
for (int x : d) sum += x;                  // boundary test per element
std::fill(d.begin(), d.end(), 0);          // libstdc++: one loop per block
```

## 2. Why it strains a protocol

- **Per-step cost** of a flat position over segments: constant, but larger than for an array,
  and a barrier to vectorisation [eop F5.7: "Checking for the end of the extent makes the
  iterator traversal functions slower"].
- **Segmented algorithms** need a second, orthogonal axis (segment iterator plus local
  iterator, Austern) that none of the linear hierarchies has [eop, Austern].
- **Exposing contiguous pieces** (spans, slices) gives the same benefit through a different
  protocol: internal iteration (`fold`) or a "next span" pull.

## 3. How each design handles it

| Design | Flat traversal | Pieces exposed? | Segment-aware algorithms | Source |
|---|---|---|---|---|
| C++ std (`deque`) | random-access iterator, not contiguous | no protocol; implementations specialise algorithms on the deque iterator type (libstdc++ overloads `std::fill`, `std::copy` and others) | `std::` algorithms yes (implementation), `std::ranges::` algorithms not in libstdc++ 13 (measured) | [cpp F2.15], demo |
| range-v3 / Flux | as the container; Flux "segmentation not modelled" | no | no | [cpp F4.14] |
| Rust std (`VecDeque`) | `Iter::next` handles two slices; `TrustedRandomAccess` | `as_slices`, `as_mut_slices`, `make_contiguous`; `Iter::fold`/`try_fold` run over each slice | `binary_search`, `partition_point`, `rotate` re-implemented on the two segments | [rust §2, surprise 5] |
| Swift stdlib | no segmented type; `withContiguousStorageIfAvailable` (all or nothing) | no | no | [swift B.14] |
| swift-collections | `Deque` is a `RandomAccessCollection` ring buffer | `Deque`: no (contiguous storage only if not wrapped); new `RigidDeque`/`UniqueDeque`: `nextSpan(after:)` returns each contiguous piece as a `Span` | via the new `Iterable`/`Container` protocols | [swift F.14, G.14] |
| Julia Base | no segmented type in Base | — | — | [julia F2] |
| DataStructures.jl `Deque` | linked list of blocks (1 024 elements), iteration only; not an `AbstractArray`, no `firstindex` | no | no | demo |
| D ranges | `std.container.DList`, `Array`; no segmented protocol | no | no | [shallow §1] (thin) |
| EoP | extent-based segmented sequences provide random access; the cost is admitted (§12.2 p.219) but no segmented concept is added | no | no | [eop F5, surprise 5] |
| Shallow tier | Java `Spliterator.trySplit` splits by pieces for parallelism; Scala `Stepper` | splitting, not segments | — | [shallow §13(d) item 7] |

## 4. Demonstration

Instructions per element (callgrind) for one pass over n elements (`output.txt`; the same at
n = 10 000, 100 000 and 1 000 000 to two decimals):

| Operation | C++ | Rust | Swift |
|---|---|---|---|
| segmented container, external loop (`for`, `next()`, `for-in`) | `deque` range-for 7.02 | `VecDeque` `while let Some(x) = it.next()` 9.00 | `Deque` for-in 6.00 |
| segmented container, segment-aware call | `std::fill(deque)` **0.66**; `std::copy(deque→vector)` 0.69 | `VecDeque::iter().sum()` **1.75**; `as_slices` + sum 1.75 | `Deque.reduce` 6.00 (not segment-aware) |
| same call through the generic interface | `std::ranges::fill(deque)` **7.02** | — | — |
| contiguous baseline | `vector` range-for 5.00, `std::fill(vector)` 2.50 | `Vec` `next()` 8.00, `sum()` 1.75 | `Array` for-in 1.75 |

Other output: the Rust `VecDeque` used has segments (500, 500); Swift `Deque` returns `nil` from
`withContiguousStorageIfAvailable` when wrapped; `RigidDeque` of 7 elements after prepends
reports `nextSpan` segment sizes `[3, 4]`. Julia (minimum wall time): `DataStructures.Deque`
iteration 0.5-0.8 ns per element against 0.09-0.31 ns for `Vector`.

Confirmed: the cost of the flat traversal and the benefit of segment awareness, in all three
compiled languages; [rust surprise 5] (segment-aware `VecDeque` internals). New: in libstdc++
13 the segment-aware specialisation applies to `std::fill` but not to `std::ranges::fill`
(a 10-fold difference per element), so the choice of algorithm family decides whether
segmentation is used. Swift's `Deque` has no segment-aware internal iteration.

## 5. Design positions

| Position | Designs |
|---|---|
| Flat random-access positions; segmentation invisible to the protocol | C++ concepts, Swift `Collection`, EoP, Flux |
| Implementation-private specialisation on the container's iterator type | libstdc++ classic algorithms |
| Internal iteration (`fold`) lets the container run per-segment loops | Rust `VecDeque`, think-cell generator ranges [cpp F5] |
| Segments exposed as contiguous pieces to the caller | Rust `as_slices`, swift-collections `nextSpan` (`Iterable`/`Container`), Austern's proposal |

## 6. What usage data could tell us

The deciding frequency is **the share of traversals whose source is segmented** (deque, ring
buffer, rope, `Vec<Vec<T>>` flattened, chunked arrays) **and that sit in loops where the
per-element cost matters**, split by whether the code already uses a segment-aware form
(`as_slices`, `make_contiguous`, internal iteration, classic `std::` algorithms) [eop question 8;
rust question 8]. In C++, the share of `std::ranges::` algorithm calls on `deque` would show how
much the libstdc++ gap above matters.
