# Seed digest: "The Road to Flux 1.0" (tcbrindle/flux discussion 242)

Status: **secondary**. This is a coordinator's digest of
<https://github.com/tcbrindle/flux/discussions/242> (posted 2025-05-29 by the Flux
maintainer). Re-read the primary before citing any detail. Four replies in one
comment thread were collapsed and have not been read.

## Proposed model

- Replace the single `sequence` concept with two interfaces.
- **`iterable`** (single pass, internal iteration). Core concept
  `iteration_context` with `run_while(pred) -> iteration_result {incomplete, complete}`;
  calling it again resumes after the element that stopped it. Contexts are
  non-copyable and non-movable and borrow from their parent. `step` and
  `next_element` give one-at-a-time pulls. Described as isomorphic to Rust's
  iterator. Read and advance are fused.
- **`reverse_iterable`**: an iterable can be reversible without being multipass.
- **`collection`** (multipass, position based). Positions must be `std::regular`
  and totally ordered (`three_way_comparable` with `strong_ordering`); the stated
  reason is bounds checking for arbitrary slices, including mutable slices handed to
  different threads. Required operations: `begin_pos`, `end_pos`, `inc_pos`,
  `read_at_unchecked`; derived: `next_pos`, `read_at` (checked, fail-fast),
  `try_read_at` (optional).
- Refinements: permutable (`swap_at`, needed for proxy-reference collections such as
  `zip`), bidirectional (`dec_pos`), random access (`distance`, `offset_pos`, both
  constant time), contiguous (`as_span`).
- Collections are always finite; the "bounded" concept is dropped.
- Interop: every C++20 `input_range` is an `iterable`; only sized random-access
  ranges become collections; `std::list` and `std::unordered_map` are iterable only.
- `filter` becomes single-pass only (still reverse-iterable). A separate
  `filter_collection` yields const elements and does **no caching**, documenting that
  the complexity requirement may not hold, as Swift's `LazyFilterCollection` does.
  A `mutable` cache would need a mutex for const thread-safety, which is rejected.

## Open questions the post raises

1. Does `bidirectional` pull its weight in the hierarchy once `reverse_iterable`
   exists?
2. Is an infinite collection with totally ordered positions possible without an
   arbitrary-precision integer?
3. Should an out-of-range `offset_pos` be a runtime error or unspecified?
4. Is the no-caching trade-off for `filter_collection` acceptable (the claim is that
   nobody noticed its absence in current Flux, and quadratic use is very rare)?
5. Mutating an element through `filter` so that the predicate result changes is
   equivalent to inserting or removing elements; the post says this hazard exists in
   C++ ranges, Flux, D ranges and Rust.
6. Symptoms attributed to separating read from advance on single-pass sequences:
   poor code generation for `views::filter`, the `transform | filter` double
   evaluation, and `take(n)` on stream wrappers.

## Why this matters for the measurement

Several of these are empirical: how often multipass, backward stepping or constant
time jumps are actually needed; how often `filter` results are traversed more than
once or mutated through; how often traversal sources are non-random-access
containers such as lists and hash maps.

## rs-stl (secondary, same caveat)

<https://github.com/RishabhRD/rs-stl>: a Rust library with a position-based
`Collection` trait. Two axes: traversal (`Collection` → `BidirectionalCollection` →
`RandomAccessCollection`) and mutation (`Collection` → `ReorderableCollection` →
`MutableCollection`), plus `LazyCollection`. Slices always refer to the whole
collection (`Slice<Whole>`), so they never nest. Its design document is inconsistent
about whether `Position` requires `Ord`; the source must be read to settle it.
