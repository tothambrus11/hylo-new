# The Flux 1.0 post: precedents and how each question can be answered

Workstream A, consolidation. Source of the questions: "The Road to Flux 1.0"
(<https://github.com/tcbrindle/flux/discussions/242>, 2025-05-29) as digested in
`seed-flux-242.md` (**secondary**) and in cpp.md family 4 (read through a page-fetch
summary; raw HTML returned 403; four collapsed replies unread). Every statement about the
post below therefore has status **secondary**. Statements about other languages carry
the status of the cited report section; "V#"/"R#" point to my re-checks in
`verification.md`. Text marked **(my analysis)** is mine.

For each item: what the post says or asks; precedents found by the surveys and what
happened there; how the question can be answered (**argument**, **small experiment**,
or **usage data**); and, for usage data, the measurable quantity. Usage-data items refer
to the numbered list in `usage-questions.md` (U#).

---

## Part A. Open questions in the post

### Q1. Does `bidirectional` earn its place once `reverse_iterable` exists without multipass?

**Post.** Iterables can be reversible without being multipass; open question whether the
`bidirectional` collection refinement (`dec_pos`) still pulls its weight (cpp F4.5, S).

**What each capability buys** (my analysis, from matrix b5). Reverse-only traversal covers
iterating backwards, `last`, `rfind`/`find_last`, `foldr`. Backward stepping of a
position additionally covers: stepping back from an interior position reached forwards
(`std::prev(it)` after a `find`, insertion-sort inner loops), `index(before:)` round trips
(Swift `lastIndex(where:)` returning a position usable for slicing), lazy `reverse` *views
with positions* (so that slices and positions of the reversed view exist), backward
copy for overlapping moves (EoP `copy_backward`), and converging two-position algorithms
(`partition_bidirectional`, palindrome test). Double-ended consumption (not proposed in
Flux) covers converging algorithms without positions.

**Precedents.**
- Rust has *no* backward-stepping positions in its iterator protocol, only double-ended
  consumption, for its entire history; in-place reversal and partition of a double-ended
  `&mut T` stream exist (`partition_in_place`, unstable) (rust §1.5). Backward-stepping
  positions appear only in unstable cursors (rust §3.5). Outcome: algorithms that need
  backward positions live on slices (`[T]`), not on a trait (rust §2.2).
- Julia has reverse-only traversal (`Iterators.reverse`) and positions only on arrays and
  strings (`prevind`); no protocol-level bidirectional level (julia F1.5).
- D merged the two: bidirectional = double-ended consumption, requiring forward (`save`)
  (shallow §1 F5).
- Swift, C++, EoP, rs-stl keep a bidirectional position level. EoP gives the algorithmic
  case: backward search, backward copy, and cheaper reverse/rotate/partition (3n
  assignments versus forward variants) (eop algorithm table, Table 10.1). Swift's `String`
  is the canonical bidirectional-but-not-random-access collection (swift C).
- Hylo never had a bidirectional trait (hylo B.5).

**How to answer.** Mostly **usage data**, with argument to classify operations.
**Measure** (U9, U10): per site on a non-random-access multipass source (list, tree map,
string, `filter` of a collection), whether the site (a) only traverses in reverse
(reverse-only suffices), (b) converges from both ends (double-ended suffices), or (c) steps
backward from an interior position or keeps a reversed view's positions (needs
`bidirectional`). Spec mapping: `direction: reverse_consume` versus `reverse_step`, but
the spec must first split double-ended from reverse-only (verification.md S1).
Requires local type inference to know the source is not random access; full resolution
for generic code.

### Q2. Is an infinite collection with totally ordered positions possible without an arbitrary-precision integer?

**Post.** Collections are always finite; open question whether infinite collections with
ordered positions could exist without a BigInt position (cpp F4.8, S).

**Precedents.**
- C++ `iota_view<int>` with `unreachable_sentinel` is random access with `int` positions;
  overflow is undefined behaviour (cpp F2.8, probe V8). Released Flux allowed
  `infinite_sequence` with cursors (cpp F4.8); devel made infinite `repeat` and `unfold`
  iterable-only (cpp F4.8).
- D has infinite random-access ranges (`isInfinite` plus `opIndex`) (shallow §1 F1, V56).
- Rust `RangeFrom` is `TrustedLen` and infinite, with integer state (rust §1.15); it is not
  a position-based abstraction.
- Swift excludes infinite collections (valid indices reachable from `startIndex` up to
  `endIndex`; swift B.8); infinite sources are `Sequence`s (`UnfoldSequence`,
  `PartialRangeFrom` per spec §7.3).
- Julia `countfrom`, `cycle`, `repeated` are iterators without positions (julia F1.8).
- Haskell, Clojure, Scala `LazyList`: infinite persistent sequences without ordered
  positions (shallow §§5, 7, 8).

**How to answer.** **Argument** for possibility: a 64-bit counter cannot be exhausted by
increments in practice, so the only cases that need more are jumps (`offset_pos` by large
amounts) and positions whose order must encode more than a count (e.g. `cycle` over a
collection, `repeat`). Options (my analysis): (a) fixed-width positions with a documented
practical bound (C++ `iota` style); (b) lexicographic pairs (lap number, base position) for
`cycle`, with the lap counter fixed-width; (c) make the end position unreachable rather than
absent. **Usage data** decides whether it matters: **measure** (U22) how often infinite
sources (`iota(0)`, `repeat`, generators, `0..`, `countfrom`, `cycle`) are followed by an
operation that needs positions or multipass (slicing, `reverse`, storing a position,
re-traversal) rather than by `take`/`take_while`/`zip` with a finite source. Syntax plus
local inference suffices for most sites.

### Q3. Should an out-of-range `offset_pos` be a runtime error or unspecified?

**Post.** Open question (cpp F4.6, S).

**Precedents.**
- C++: undefined behaviour for iterator arithmetic past the range (cpp F1.13).
- Rust: `nth` returns `None`; slice index panics; `get` returns `Option`; unstable `Clamp`
  index saturates (rust §1.13, §2.13).
- Swift: `index(_:offsetBy:)` traps past the end; `index(_:offsetBy:limitedBy:)` returns
  `nil` (swift B.2, B.13).
- rs-stl: `_limited_by` variants clamp at a limit; other preconditions are
  `debug_assert!` only (rust §6.6, §6.13).
- Julia strings: index arithmetic past either end is *allowed* and only reading is checked
  ("as if there were an infinite number of characters padding each side"; `prevind(s, 2, 3)
  == -1`, julia F4.13, V49).
- D: `popFrontN` advances at most to the end (shallow §1 F6).
- Elixir `slice` and Python slicing clamp (shallow §§9, 10).

**How to answer.** Partly **argument**: an ordered position can be checked against
`begin_pos`/`end_pos` in O(1) only if the order is cheap, which is the stated reason for
ordered positions; then a check costs one comparison per offset. A **small experiment** can
measure that cost in a tight loop (offset then read, checked versus unchecked). **Usage
data** (U12): how often code computes offsets that may exceed the range and relies on
clamping (`min(n, size)` before `next(it, n)`, Swift `limitedBy:` calls, Rust `nth`
returning `None` used as control flow) versus offsets provably in range (loop bounds). Local
syntax plus type inference.

### Q4. Is the no-caching trade-off for `filter_collection` acceptable?

**Post.** `filter_collection` does no caching and documents that complexity requirements
may not hold, "as Swift's `LazyFilterCollection` does"; claim: "nobody noticed" the missing
cache in current Flux, and quadratic use is very rare (seed; cpp F4.7, S).

**Precedents and outcomes.**
- Swift `LazyFilterCollection`: no cache, documented departure, at most bidirectional
  (swift D.7). Confirmed by run: 100 `startIndex` reads over 10,001 elements cost
  1,000,100 predicate calls (V30). The stdlib also leaves `Dictionary.startIndex`
  uncached, documented "amortized O(1)", and its cost per call grows with capacity (V32).
  The survey found no record of a change in this design since Swift 3 (swift D.16; *search
  for complaints not done*).
- Released Flux `filter` and `drop`: no cache, contradicting Flux's own documentation
  ("Constant if multipass") (cpp F4.7, V2: 100 `first()` calls cost 1,000,000 predicate
  calls versus 10,000 for `std::views::filter`). This supports "nobody noticed" only in
  the sense that the docs/implementation mismatch survived to 2026.
- think-cell: uncached, const filter with const elements passed to the predicate
  (cpp F5, V16). Boost: eager search at construction (cpp F5).
- C++ standard and range-v3: lazy cache, at the price of non-const-iterability, stale
  caches after base mutation, and copy semantics that the standard leaves unspecified
  (cpp F2.7(b)-(c); R1). P3329R0 (remove caching) versus P3613R0 (code that calls `begin`
  repeatedly: `size()` as `end - begin`, `operator[]` as `begin()[n]`,
  `join_view::operator--`); the requirement stands (cpp F2.7(a)6).
- Julia `Iterators.filter` and `skipmissing`: uncached by design ("These calls are not
  cached and repeated calls will be made when reiterating", V47); `skipmissing` is a
  position-sharing filter view (julia F2.11, V43).
- Rust: no positions, so nothing to cache; `Filter` caches nothing (rust §1.7).

**How to answer.** **Usage data** is the core (U13, U14, U15). **Measure**, per filter
site (C++ `views::filter`, range-v3 `remove_if`, Flux `filter`, Swift `lazy.filter`, Julia
`Iterators.filter`/`skipmissing`): (a) number of traversals of the same filter object in
the function (two loops, loop plus algorithm, `distance` then loop); (b) number of
`begin`/`startIndex`/`first` evaluations on the same object, including indirect ones
(`size()`, `empty()`, `front()`, `operator[]`, `count`, `isEmpty`, `first`); (c) whether the
object is passed to a generic multipass algorithm or a `reverse`/`slide`/`chunk_by`
adaptor; (d) whether it escapes (stored, returned), in which case (a)-(c) are lower bounds.
Requires local type inference to identify filter objects; generic callers need full
resolution. **Small experiment** (done, V2, V30): the quadratic factor is real and equals
the number of repeated `begin` calls times the prefix length.

### Q5. Would a cache need a mutex? (The post rejects a `mutable` cache because const thread-safety would require one.)

**Post.** A `mutable` cache in `filter_collection` "would need a mutex for const
thread-safety", rejected for performance (seed; cpp F4.7, S).

**Precedents.**
- Swift `String` breadcrumbs: built outside any lock and published by a pointer
  compare-and-swap (`_stdlib_atomicInitializeARCRef`); a losing thread releases its copy
  (swift C.7; V34). This is lock-free, but relies on (i) an idempotent computation, (ii)
  storage reachable through one pointer word in a heap object, (iii) tolerating duplicate
  work under races.
- C++ standard: caching views simply have no `const begin`, so the question is avoided by
  making them non-const-iterable (cpp F2.7(c)); range-v3 documents "When const versions of
  begin()/end() are provided, they are truly const; that is, thread-safe" (cpp F3.12).
- libstdc++ stores the `filter_view` cache for random-access bases as a single offset
  (`ptrdiff_t`) (R1). (my analysis) A single word can be published with a relaxed or
  release atomic store and a sentinel value, without a mutex, if a duplicated computation
  under a race is acceptable.
- Rust avoids the issue: iteration takes `&mut self`, no caches (rust §1.12).

**How to answer.** **Argument plus a small experiment.** Argument (my analysis): a mutex is
not required for a deterministic cache whose value fits in an atomically writable word
(index-like positions, which Flux 1.0 positions are, being `regular` and usually integers or
small structs); for multi-word positions, options are a double-word CAS, a heap cell
published by pointer (Swift's method), or `std::call_once`-like flags. Experiment: implement
an atomic-offset cached filter collection and compare the uncontended cost of `begin_pos`
against the uncached search and against `std::views::filter` (scratch work could reuse the
V2 probe). **Usage data** (U16): how often a filter (or any caching view) is shared across
threads through a const reference; cpp.md question 15. Requires full type resolution plus
knowledge of thread entry points; probably rare enough that a pilot will see zero.

### Q6. Mutating an element through `filter` so that the predicate result changes

**Post.** Equivalent to inserting or removing elements; the post says the hazard exists in
C++ ranges, Flux, D ranges and Rust, and makes `filter` single-pass (seed; cpp F4.16, S).

**Precedents and outcomes.**
- C++: normative UB in C++20/23 ("results in undefined behavior if the resulting value does
  not satisfy the filter predicate"); the current draft relaxed it to a note: UB only for a
  forward base when the predicate is next evaluated for that element (P3725R3, cpp F2.7(d),
  V10). Recommended fix for the motivating `monsters | filter(dead)` loop:
  `views::as_input | views::filter(...)`, i.e. single pass, the same conclusion as Flux.
- Rust: confirmed, contrary to rust.md's inference: with `Cell` elements, `v.iter().filter(..)`
  cloned and zipped with itself while mutating yields `(2, 4)` then `(6, 6)` (R2). The
  hazard needs interior mutability plus multipass-by-`Clone`; `iter_mut().filter(..)` is not
  `Clone` (rust §1.4).
- Swift: impossible in the standard library (no lazy adaptor is a `MutableCollection`,
  swift D.9, V31).
- Julia: `Iterators.filter` is read-only; mutation of a mutable element object through the
  yielded reference is possible but no position-based re-evaluation exists (julia F1.9-10;
  not tested).
- D: not checked by the shallow survey (shallow §1 F7, gap).
- Revzin (2023) and Song (P3613R0, 2025) agree no lazy, multipass, mutable filter can be
  made safe; they disagree with Flux on which capability to drop (cpp surprise 6).

**How to answer.** The impossibility is settled by **argument** (cited above). Whether
single-pass `filter` costs users anything is **usage data** (U17, U13): **measure** sites
where elements are mutated through a filter (non-const reference binding in the loop body,
assignment through the iterator, mutating algorithm on the filter), whether the mutated
member or variable appears in the predicate (needs def-use analysis of the predicate:
full type resolution for member access), and whether the same filter object is traversed
again afterwards (only then does the hazard bite). The C++ `as_input` workaround frequency
after P3725 is a second measure.

### Q7. Single-pass but reversible sources

**Post.** `reverse_iterable` exists independently of multipass (seed; cpp F4.5, S); devel
already has it for `filter` and infinite `repeat` (V15).

**Precedents.**
- Julia `EachLine`: single-pass, reversible on seekable streams by reading 4 KiB blocks from
  the end (julia F1.5, V46).
- Rust: any `DoubleEndedIterator` reverses without multipass, including consuming
  `vec::IntoIter` and infinite `repeat` (rust §1.5, V20-V21). This is double-ended, a
  stronger capability than reverse-only.
- D: impossible (bidirectional requires forward) (shallow §1 F5).
- Swift, C++: reversal requires a bidirectional, multipass collection or range
  (swift A.5, cpp F2.5).
- Python `reversed()` on a custom sequence falls back to `__len__`+`__getitem__` (V63), i.e.
  random access, not single pass.

**How to answer.** Existence is settled by precedent. Demand is **usage data** (U9, U11):
**measure** reverse traversals whose source is single-pass (streams, generators, consuming
iterators, filters over single-pass sources): Rust `.rev()` on `into_iter()`/`drain()`/
`lines()`-like sources, Julia `Iterators.reverse(eachline(...))` and `foldr` over
non-arrays (julia question 6), C++ code that collects a stream into a vector only to
iterate it backwards (proxy for unmet demand). Syntax plus local inference.

---

## Part B. Other claims and design decisions in the post

### Q8. Positions must be totally ordered for bounds checking, including mutable slices handed to different threads

**Precedents.** Swift SE-0065 requires `Comparable` indices for the same reason (bounds
checks, `distance` between arbitrary indices) and says the requirement "isn't strictly
necessary" (swift B.3). rs-stl requires `Ord` "so that slices can provide bounds check and
eliminate any chances for data races", but only its integer-indexed slices use the order;
the generic slice checks nothing (rust §6.3, V25). Hylo requires only equality, yet its
slice design needs ordered bounds (hylo C.3). swift-collections `Container` requires
`Comparable` but a FIXME considers dropping it "so that linked lists can conform" (swift G.3,
V37). EoP: order only at random access; Stepanov Notes later called omitting a (default)
order a mistake (eop "Related", V55). C++26 `hive` has ordered non-random-access iterators
(cpp F1.15, V9). DataStructures tokens: ordered, but `compare` is O(log n) (julia F5.3).

**How to answer.** **Argument** for what the order must be (traversal-consistent, cheap);
**usage data** (U7, U8): how often `<` is applied to positions, and whether for traversal
(loop conditions, bounds checks, `distance` sign) or for storage (positions in sorted
containers); how often slices are split and sent to threads. Full type resolution to know
the operands are positions.

### Q9. Node-based containers (`std::list`, `std::unordered_map`) and non-random-access ranges become iterable only; only sized random-access ranges become collections

**Precedents.** Swift makes `Dictionary`, `Set`, `String` full collections with ordered
indices (swift B.15); rs-stl ships only random-access collections plus a bidirectional-less
`String` (rust §6.15); rayon makes hash and tree collections parallel by copying to a `Vec`
(rust §4.14); EoP classifies linked structures as forward/bidirectional (eop F5.14).

**How to answer.** **Usage data** (U1, U2): share of traversal sources by structure class,
and, for node-based and hash sources, share of sites that need positions, multipass or
backward stepping (these are the sites that lose capability under Flux 1.0). Spec fields
`structure.class`, `required.position`, `required.passes`. Local type inference.

### Q10. Separating read from advance on single-pass sources causes poor `filter` code generation, `transform | filter` double evaluation and `take(n)` over-reads

**Precedents.** Java's `Spliterator` fuses test, read and advance to avoid "the inherent
race" and per-element overhead (V57). Rust adaptors override `try_fold`/`fold` to get
internal-iteration code generation (rust §1.4). Transducers.jl argues pull pipelines put
the source in the innermost loop (julia F6.4). C++ added `cache_latest` (range-v3 `cache1`)
for the double evaluation (cpp F2.7(b), F3.10); P2406R5 documents the `take(n)` over-read
(`lazy_counted_iterator` not adopted, cpp F2.16). D's separate `front` caused the
transient-front problem (shallow §1 F4). Counter-precedent: `StreamingIterator` separates
`advance` and `get` on purpose, for lending (rust §5).

**How to answer.** Code generation: **small experiment** (compile filter loops in both
models and compare). Prevalence: **usage data** (U18, U19): frequency of `transform |
filter` (and `map` then `filter`) pipelines with a non-trivial transform, use of
`cache_latest`/`cache1`, and `take(n)` on input ranges (istream views, generators).
Syntax plus local inference.

### Q11. "Nobody noticed" the missing cache in current Flux; quadratic use is very rare

**Evidence so far.** Released Flux's `filter::first` and `drop::first` have been uncached
while documented as O(1) for multipass sequences (cpp F4.7, V2), which is consistent with
the claim but proves only that nobody fixed the documentation. Flux's user base is small;
measuring it directly would sample almost nothing.

**How to answer.** **Usage data from the larger ecosystems as a proxy** (U13, U14): the
frequency with which filter views in C++ (`views::filter`), Swift (`lazy.filter`) and Julia
(`Iterators.filter`) are traversed more than once or have `begin` evaluated repeatedly. If
that frequency is low where caching would have mattered, the claim generalises.

### Q12. A separate `permutable` refinement (`swap_at`) for proxy-element collections such as `zip`

**Precedents.** rs-stl `ReorderableCollection` (swap only) below `MutableCollection`
(rust §6.9); Hylo `swap_at` required because two `inout` projections of one collection
conflict (hylo B.9); swift-collections `PermutableContainer` (swift G.2); D
`hasSwappableElements` (shallow §1); C++ `iter_swap` customisation and the algorithm concept
`permutable` (cpp F2.9). Missing level costs: Swift `OrderedSet` cannot be a
`MutableCollection` and offers `swapAt`/`sort`/`partition` ad hoc (swift B.9); EoP excludes
proxy collections from every rearrangement because `Mutable` needs a true reference (eop
F4.9).

**How to answer.** **Usage data** (U20, U21): rearrangement call sites (sort, partition,
rotate, reverse, shuffle) whose source has proxy elements (C++ `zip`, `vector<bool>`,
struct-of-arrays, Rust `zip` of slices) or unique-element constraints (ordered sets), and
`swap` calls with two positions of the same collection. Full type resolution for proxy
detection.

### Q13. Collections are always finite; `bounded` is dropped

See Q2. **Usage data** (U22) on infinite sources followed by position-needing operations.

### Q14. The iterable model is "isomorphic to Rust's iterator"

**Status.** Asserted by the seed digest, not confirmed in cpp.md's page summary
(verification.md C11). **Argument** (my analysis): a resumable `run_while` can implement
`next` (stop after one element) and `next` can implement `run_while` (loop until the
predicate fails), so the two are inter-expressible; they differ in where the loop lives
(code generation, Q10), in whether the context can be moved (Flux contexts are immovable;
Rust iterators are movable values), and in the absence of `size_hint`/`DoubleEnded`
counterparts. Elixir's `:suspend` reifies the paused traversal as a copyable continuation;
Flux keeps it in place (shallow §9). No data needed.

### Q15. Contexts are non-copyable and non-movable and borrow from their parent

**Precedents.** C++20 input iterators may be move-only (P1207); `std::generator` is
move-only (cpp F2.4); Swift borrowing iterators and spans are `~Escapable` with checked
lifetimes (swift G.12); Rust iterators are movable values; Elixir continuations are values
(shallow §9). Phobos v3 proposes move-only input ranges (shallow §1 F4).
**How to answer.** **Argument** (ergonomics and safety) plus **usage data** (U23): how
often iterators/enumerators are moved, stored in structs or returned (impossible for an
immovable context); measured in Rust (`impl Iterator` stored in a struct field or returned)
and C++ (iterator members). Full type resolution.

### Q16. `filter_collection` yields const elements as a deterrent

**Precedents.** think-cell passes `tc::as_const(element)` to the predicate (cpp F5, V16);
Swift lazy adaptors are never mutable (swift D.9). **How to answer.** Covered by Q6
measurements (U17).

### Q17. `as_range` is immovable, so it cannot be passed as an rvalue into C++20 views; range-for over iterables uses pseudoiterators

**How to answer.** **Usage data** within Flux users only (tiny sample); in C++ generally, the
frequency of pipelines that mix library models (range-v3 or Flux into `std::views`)
(U24). Mostly **argument**.

---

## Summary: answerability

| Item | Argument | Small experiment | Usage data (U#) |
|---|---|---|---|
| Q1 bidirectional vs reverse_iterable | classify operations | — | U9, U10 (core) |
| Q2 infinite ordered collections | yes (options exist) | — | U22 (whether it matters) |
| Q3 out-of-range offsets | cost of a check | checked vs unchecked offset loop | U12 |
| Q4 uncached filter_collection | — | done (V2, V30) | U13, U14, U15 (core) |
| Q5 cache needs a mutex | yes (atomic word / CAS) | atomic-offset filter benchmark | U16 |
| Q6 mutation through filter | settled (impossible to make safe) | done for Rust (R2) | U17 |
| Q7 single-pass reversible | settled (precedents) | — | U9, U11 |
| Q8 ordered positions | what order | — | U7, U8 |
| Q9 node-based containers iterable only | — | — | U1, U2 (core) |
| Q10 fused read/advance | — | codegen comparison | U18, U19 |
| Q11 "nobody noticed" | — | — | U13, U14 |
| Q12 permutable | — | — | U20, U21 |
| Q13 always finite | see Q2 | — | U22 |
| Q14 isomorphic to Rust | yes | — | — |
| Q15 immovable contexts | yes | — | U23 |
| Q16 const elements | — | — | U17 |
| Q17 interop | mostly | — | U24 |
