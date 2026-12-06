# Questions that usage data could answer: merged list

Workstream A, consolidation. Merged and deduplicated from the "questions that usage data
could answer" lists at the end of each survey report: cpp.md (15 questions, cited `cpp
q1`…), rust.md (15, `rust q1`…), swift.md (12, `swift q1`…), hylo.md (7, `hylo q1`…),
julia.md (11, `julia q1`…), eop.md (9, `eop q1`…), shallow.md §16 (10, `shallow q1`…).
All 79 source questions are mapped to an item below (index at the end). Intended as the
seed for the main study's pre-registered questions.

**Analysis level** uses the spec's ladder (`spec/schema.md` §6, `analyzers/README.md`):
**P0** tokens only; **P1** syntax tree; **P2** syntax plus local declared types and a
table of known library types; **F** full type resolution (a build); **T** runtime tracing
(needed for Julia where inference does not resolve the call). The level given is the
lowest I expect to answer the question with acceptable error; it is my judgement
**(my analysis)**, to be tested in the pilot.

**Informs** names the design question: Flux open questions Q1-Q17 are in
`flux-questions.md`; matrix axes are b1-b14 in `matrix.md`.

Item numbers (U1-U44) are stable identifiers cited from `flux-questions.md`; they are
grouped by theme, not numbered in reading order. Items marked ★ are the ten I judge most
valuable (reasons at the end).

---

## A. What is traversed

| U# | Measurable quantity | Languages | Level | Informs | From |
|---|---|---|---|---|---|
| U1 ★ | Distribution of traversal sources by structure class (spec §5.3: contiguous, fixed array, deque, linked list, hash, sorted, string, range, generator, I/O, lazy adaptor, user-defined, unknown), per site and weighted three ways; for Julia also the unresolved share | all four | P2 (F for generic code; T for Julia) | Flux Q9 (how much code falls on the "iterable only" side); casebook priorities | cpp q8, rust q7, julia q1 |
| U2 ★ | For sites whose source is node-based, hash-based or otherwise not random access: share whose `required` vector needs positions (`position ≥ equality`), multipass, or backward stepping | all four | F | Flux Q9 (cost of "node-based containers are iterable only"); b1 | cpp q8, rust q7, swift q6 |

## B. Passes

| U# | Measurable quantity | Languages | Level | Informs | From |
|---|---|---|---|---|---|
| U3 ★ | Share of sites with `required.passes = multi` (two traversals of the same source value in one function, two live traversal states, return to a retained position), split by how multipass is obtained (copy/clone of state, re-deriving from the source, positions, buffering such as `tee`) | all four (plus Python, Kotlin, C#, Go if sampled) | P2 for re-traversal of a named local; F for generic and escaping cases | RQ2; b4; EoP's claim that many important algorithms are single-pass | eop q2, rust q3, julia q4, shallow q1, swift q12 |
| U4 | Second traversals of a single-use source (Swift `Sequence` iterated twice, Python exhausted iterator, Java stream reuse, D range copied without `save`, Julia `Stateful`/`eachline` reused), and D `save` calls versus forward ranges copied implicitly | Swift, Julia (D, Python, Java if sampled) | F (needs to know the source is single-pass) | b4; whether single-pass is a real hazard | swift q12, shallow q1, shallow q7 |
| U5 | Uses of iterator copying: clone/copy followed by a full traversal (true multipass) versus one-step look-ahead (`take_while_ref` style, `Peekable::peek` more than once per `next`, `multipeek`, `peek_nth`) | Rust, C++ | P2 | b4; whether look-ahead deserves its own capability | rust q15, rust q6 |

## C. Index loops: provided versus needed

| U# | Measurable quantity | Languages | Level | Informs | From |
|---|---|---|---|---|---|
| U6 ★ | Among index loops over random-access sources, the share whose body only reads `a[i]` with `i` increasing by one (needs single pass) versus `a[i±k]`, `a[j]` with computed `j`, writes, or `swap(i, j)` (needs random access or mutation); in Julia also `1:length(A)` versus `eachindex`/`axes`, and how many `1:length` loops sit under `@inbounds`, split by package age | all four | P1 for the loop shape; P2 to know the source is random access | RQ2 provided/required gap (PLAN D1); b6 | cpp q10, rust q2, julia q2, julia q3 |

## D. Positions and slices

| U# | Measurable quantity | Languages | Level | Informs | From |
|---|---|---|---|---|---|
| U7 ★ | Applications of `<`/`<=`/`<=>`/`Ord` to positions, classified as traversal (loop conditions, bounds checks, sign of distance) or storage (positions in sorted containers, as keys); separately for generic code constrained only to forward/`Collection` | C++, Swift, Rust (rs-stl, indices), Julia | F | Flux Q8; Hylo equality-only positions; spec S2 (default vs traversal order) | hylo q1, eop q5 |
| U8 | Slices: how often a slice of a slice is taken; how often a slice outlives the expression that created it (stored, returned); how often a collection is split into two disjoint mutable parts (two iterators into one container, `split_at_mut`, slice halves) and whether the parts go to different threads | all four | F | Flux Q8; Hylo slices as non-escaping projections; b12 | hylo q3, hylo q7 |
| U32 | Indices used across a slice/view boundary or across `String` views: index obtained from a base and used on a slice/view (or vice versa), including Julia code indexing a re-based `view` with parent indices | Swift, Julia | F (T for Julia) | b12 (position-sharing versus re-based slices) | swift q7, julia q7 |

## E. Direction

| U# | Measurable quantity | Languages | Level | Informs | From |
|---|---|---|---|---|---|
| U9 ★ | Reverse traversals classified by what they need: reverse-only (iterate backwards, `last`, `rfind`, `foldr`), double-ended (converging from both ends), backward stepping from an interior position, or a reversed view whose positions are kept; per source structure | all four | P2 (F for generic code) | Flux Q1, Q7; spec S1 | cpp q9, rust q4, eop q3, shallow q8 |
| U10 ★ | Backward-stepping operations (`--it`, `std::prev`, `index(before:)`, `form_prior`, `prevind`, `ListIterator.previous`, `reverse_iterator::base`) on sources that are not random access (lists, tree maps, strings, filters), and whether random access was available but unused | C++, Swift, Julia, Rust (cursors) | F | Flux Q1; Hylo's missing bidirectional level; EoP bidirectional algorithms | eop q3, hylo q5, cpp q9 |
| U11 | Reversal of single-pass sources (Rust `.rev()` on consuming iterators, Julia `Iterators.reverse`/`foldr` on non-arrays such as `eachline`), plus the proxy for unmet demand: collecting a stream into a vector only to iterate it backwards | Rust, Julia, C++, Swift | P2 | Flux Q7 | julia q6, rust q4 |

## F. Jumps, distance, offsets

| U# | Measurable quantity | Languages | Level | Informs | From |
|---|---|---|---|---|---|
| U12 | Offset computations that may leave the range and rely on clamping or optional results (`min(n, size)` before `next(it, n)`, Swift `limitedBy:`, Rust `nth` returning `None` used as control flow, Julia `nextind` past the end) versus offsets provably in range | all four | P2 | Flux Q3; b14 | (new, from flux Q3) |
| U25 | O(1) jumps or distances on positions (`it + n`, `distance`, `index(_:offsetBy:)`, `nth` on random-access iterators) without any backward step or `<` on the same source: demand for an EoP `IndexedIterator` level | C++, Swift, Rust, Julia | F | b6; EoP Theorem 6.1 | eop q4 |
| U27 | String and `str` access by offset: Swift `index(_:offsetBy:)`/`distance` on `String` (and with a constant offset), Rust `.chars().nth(k)`/`.chars().count()`, byte-offset slicing and `char_indices`, Julia `for i in 1:length(s)` and `s[end-1]` on strings | Swift, Rust, Julia | P2 | b6 (linear "random access" on bidirectional strings); casebook Unicode strings | swift q1, rust q9, julia family 4 field 16 |

## G. Filter, caching views, laziness

| U# | Measurable quantity | Languages | Level | Informs | From |
|---|---|---|---|---|---|
| U13 ★ | Number of traversals of the same lazy object in a function, for filters first and then any lazy pipeline (C++ `views::filter`/range-v3 `remove_if`, Swift `lazy.filter`, Julia `Iterators.filter`/`skipmissing`, Rust filter adaptors re-derived, Kotlin `Sequence`, Scala `View`, C# deferred queries); share stored in a named variable versus used once inline; escape rate | all four | P2 (F when passed to generic callees) | Flux Q4, Q11; b8 (recompute cost of uncached and recomputing designs) | cpp q1, cpp q2, swift q3, julia q9, shallow q9 |
| U14 ★ | Evaluations of `begin`/`startIndex`/`first` on the same view object, including indirect ones (`size`, `empty`, `front`, `operator[]`, `count`, `isEmpty`, `first`, `last`), for caching views (`drop`, `drop_while`, `reverse`, `split`, `chunk_by`, `slide`) and uncached ones (Swift lazy filter, `Dictionary`/`Set` `startIndex` read in a loop) | C++, Swift | F | Flux Q4, Q11; whether amortized-O(1) caches are ever exercised; V32 | cpp q6, swift q3, swift q6 |
| U15 | Filters followed by an adaptor or algorithm that needs bidirectional or multipass traversal (`reverse`, `slide`, `adjacent`, `chunk_by`, `drop_last`, `views::common` feeding a legacy algorithm, Swift `.reversed()` on lazy filter/drop-while/prefix-while) | C++, Swift | P2 | Flux Q4 (what breaks if filter becomes single-pass; P3725 `as_input` cases) | cpp q4, swift q4 |
| U30 | Base container modified after a caching view over it has been iterated and before the view is used again (the stale-cache case) | C++ | F | b8 (cost of lazy caches) | cpp q7 |
| U18 | `transform \| filter` (and `map` then `filter`) pipelines with a non-trivial transform, and use of `cache_latest`/`cache1` | C++ (Rust, Swift for comparison) | P1 | Flux Q10 | cpp q11 |
| U19 | `take(n)` on input ranges (istream views, generators) where P2406's over-read matters | C++ | P2 | Flux Q10 | cpp q12 |

## H. Mutation through traversal

| U# | Measurable quantity | Languages | Level | Informs | From |
|---|---|---|---|---|---|
| U17 | Element mutation through a filter (non-const reference in the loop, assignment through the iterator, mutating algorithm on the view), whether the mutated member appears in the predicate, and whether the same filter object is traversed again afterwards; after P3725, frequency of `as_input \| filter` | C++ (Rust with interior mutability, Flux) | F (def-use of the predicate) | Flux Q6, Q16 | cpp q3 |
| U40 | In-place element mutation during loops over collections (`for (auto& x : v)`, `for x in v.iter_mut()`, Swift index loops with assignment, Julia `v[i] = …` in a loop) versus read-only and consuming loops | all four | P2 | Hylo `for inout`; spec mutation axis | hylo q2 |
| U20 | Rearrangement call sites (sort, partition, rotate, reverse, shuffle) whose source has proxy elements (C++ `zip`, `vector<bool>`, struct-of-arrays) or uniqueness constraints (ordered sets), and mutation through proxy adaptors in general | C++, Rust, Swift | F | Flux Q12; EoP `Mutable`; Hylo projections | eop q7, hylo q6 |
| U21 | `swap`/`swapAt`/`iter_swap`/`swap_at` with two positions of the same collection | all four | P2 | Flux Q12; permutable level | hylo q4 |
| U41 | Mutation through traversal APIs: Java `ListIterator.set/add`, Go position-object mutation, D swappable-element traits, Rust `CursorMut` (nightly), versus index-based mutation | Java, Go, D, Rust | P2 | b10 | shallow q10 |

## I. Size and finiteness

| U# | Measurable quantity | Languages | Level | Informs | From |
|---|---|---|---|---|---|
| U22 | Infinite sources (`iota(0)`, `repeat`, generators, `0..`, `countfrom`, `cycle`) followed by an operation needing positions or multipass (slicing, `reverse`, storing a position, re-traversal) rather than `take`/`take_while`/`zip` with a finite source | all four | P2 | Flux Q2, Q13 ("collections are finite") | cpp q13 |
| U26 | `count`/`len`/`length` calls on non-random-access collections (Swift `String`, `Dictionary` views, lazy adaptors; Rust `.chars().count()`; Julia `length(::String)`), and the share used only to compare with zero | Swift, Rust, Julia | P2 | b9 (sized strength) | swift q5, rust q9 |
| U42 | Capability-recovery patterns: `.rev()`/`.len()`/`.zip()` blocked by missing `DoubleEnded`/`ExactSize` and worked around by `collect::<Vec<_>>()`; LINQ `Count()`/`ElementAt()` on sources implementing only `IReadOnlyList<T>`; `TryGetNonEnumeratedCount` use | Rust, C# | P2 (Rust), F (C#) | b9; capability flags vs runtime tests | rust q5, shallow q2 |

## J. Generic code, custom types and algorithms

| U# | Measurable quantity | Languages | Level | Informs | From |
|---|---|---|---|---|---|
| U28 ★ | Generic definitions whose declared constraint exceeds what the body uses: functions constrained to `Collection`/`forward_range` that only iterate once; `BidirectionalCollection`/bidirectional templates that never step back; `RandomAccessCollection`/random-access templates that never jump; Julia methods typed `AbstractVector` that only iterate | C++, Swift, Rust, Julia | F (generic body analysis); P2 proxy on the constraint spelling | RQ2 (available versus needed in generic code); spec `declared` vs `required` | swift q2, swift q9, eop q1 |
| U43 | User-defined sequence types: which protocol parts they implement (`DoubleEndedIterator`, `ExactSizeIterator`, `size_hint`, `fold`/`try_fold`; Swift `count`, `index(_:offsetBy:)`, `_custom*` hooks, `Collection` without `BidirectionalCollection` despite being able to step back; Julia `IteratorSize`, `eltype`, `isdone`, `iterate(::Reverse{T})`, and single-pass types lacking `isdone`) | Rust, Swift, Julia | P1 (impl blocks); F for semantics | how much of each protocol custom sources provide; Julia trait defaults | rust q13, swift q9, julia q5 |
| U29 | At call sites of standard algorithms (`reverse`, `rotate`, `stable_partition`, `lower_bound`, …, and equivalents), the category the argument provides versus the EoP-weakest requirement (e.g. `lower_bound` on lists); use of buffer-taking or memory-adaptive variants; counted-range idioms (`for_each_n`, `take(n)`, `copy_n`) versus bounded ranges | C++, Rust, Swift, Julia | P2 | EoP algorithm table; spec `required_min` | eop q1, eop q6, eop q9 |
| U31 | Views passed to functions taking `const R&` (the P3431 pattern), split into const-iterable and non-const-iterable views | C++ | F | b13 (const iteration as a cost of caching) | cpp q5 |
| U16 | Caching or lazy views shared across threads through a const reference | C++ | F (plus thread-entry analysis) | Flux Q5 | cpp q15 |

## K. Drive, parallelism, segmentation

| U# | Measurable quantity | Languages | Level | Informs | From |
|---|---|---|---|---|---|
| U34 | Push-to-pull conversions (`iter.Pull`, Elixir `Stream.zip`, Ruby `Enumerator#next`) and early exit in push loops (Go `break` in range-over-func, Clojure `reduced`, Elixir `:halt`) versus full traversal | Go, Clojure, Elixir, Ruby | P1 | b2 (demand for resumable contexts like Flux's) | shallow q4, shallow q5 |
| U35 | Parallel traversal: rayon indexed versus unindexed sites, `par_bridge`, `par_iter` on `HashMap`/`BTreeMap` (hidden copy); Julia `@threads :greedy` versus default schedules, SplittablesBase/Transducers/Folds use | Rust, Julia | P2 | capability table "splittable"; spec S7 | rust q12, julia q10 |
| U33 | Segmented containers (deque, hash tables, `Vec<Vec<T>>` flattened, chunked buffers) traversed through a flattening iterator versus explicit nested loops; `VecDeque::make_contiguous`/`as_slices` and what follows | C++, Rust | P2 | capability table "segmented"; Austern | eop q8, rust q8 |
| U37 | Dot-broadcast expressions versus comprehensions versus `map` versus explicit loops, by domain | Julia | P1 | b2; broadcast needs random access over shared axes | julia q8 |
| U38 | Iteration of unordered maps followed by `collect` + `sort` (re-imposing order); index-based iteration of `Dictionary`/`Set` (`startIndex`, `index(after:)`) versus `for`-`in` | Rust, Swift, C++ | P2 | spec `order` axis; V32 | rust q7, swift q6 |
| U44 | Indexing (rather than iterating) the results of `zip` and `enumerated()` | Swift | P2 | whether collection conformance of `zip` would be used (SE-0312) | swift q8 |

## L. Ownership, interop and API adoption

| U# | Measurable quantity | Languages | Level | Informs | From |
|---|---|---|---|---|---|
| U23 | Iterators/enumerators moved, stored in struct fields or returned (impossible for immovable contexts) | Rust, C++, Swift | F | Flux Q15 | (new, from flux Q15) |
| U24 | Pipelines that mix library models (range-v3 or Flux into `std::views`, or back) | C++ | P2 | Flux Q17 | (new, from flux Q17) |
| U36 | Runtime capability tests in non-library code (`instanceof RandomAccess`, `is IList<T>`, pattern matches on `IndexedSeq`, `withContiguousStorageIfAvailable`, Spliterator characteristics consumed) | Java, C#, Scala, Swift | P1 | capability flags versus runtime tests (shallow §13(b)) | shallow q3, shallow q6, swift q10 |
| U39 | Adoption of specialised APIs when available: Rust `Entry` versus double lookup, `BTreeMap::range` versus full scan plus filter, nightly cursor APIs, in-place-collect-eligible chains, lending-iterator crates and GAT `Item<'a>` traits, rs-stl; Julia token APIs; Swift `Iterable`/`Span` after 6.4 (with element copyability); range-v3 actions and their standard-C++ translations | Rust, Julia, Swift, C++ | P1-P2 | which protocol extensions earn use (lending, positions in maps, eager pipelines) | rust q1, rust q10, rust q11, rust q14, julia q11, swift q11, cpp q14 |

---

## The ten most valuable (★) and why (my analysis)

1. **U1, source distribution.** Every other share needs this denominator, it is cheap (P2),
   and it directly sizes Flux 1.0's "iterable only" decision (Q9) and the casebook.
2. **U2, needed capability on non-random-access sources.** The only direct measure of what
   is lost if node-based and hash containers lose positions or multipass; it is the
   provided/required gap where it matters most.
3. **U3, multipass need.** The central quantity of RQ2 and of EoP's claim about single-pass
   algorithms; every language-design question about passes (Flux iterable/collection split,
   Julia's missing distinction, Rust's `Clone` without contract) depends on it.
4. **U6, index loops that need only single pass.** PLAN D1 names this case explicitly; without
   it, conservative index-loop code would be misread as random-access demand. Cheap at P1-P2.
5. **U7, use of position order.** Decides between the four position-order design points in
   matrix b1 (equality only, order at random access, default order, traversal-consistent
   order everywhere) and tests the stated bounds-checking rationale of Swift, rs-stl and Flux.
6. **U9, classification of reverse traversals.** Separates reverse-only, double-ended and
   backward-stepping demand, which no language's protocol currently separates in its data
   and which the spec still merges (S1); it is the empirical half of Flux Q1 and Q7.
7. **U10, backward stepping on non-random-access sources.** The decisive evidence for whether
   a bidirectional level is needed at all (Flux Q1, Hylo's missing level, Rust's choice to
   have none in its iterator protocol).
8. **U13, re-traversal of filters and lazy pipelines.** The quantity behind every caching
   strategy in matrix b8 and behind the "quadratic use is very rare" claim (Q4, Q11);
   comparable across C++, Swift and Julia.
9. **U14, repeated `begin`/`startIndex` evaluation.** Measures whether amortized-O(1) caches
   are ever exercised and whether documented departures (Swift lazy filter,
   `Dictionary.startIndex`) bite; it can only be measured, not argued.
10. **U28, over-constrained generic code.** Without it, `declared` constraints would be read
    as demand; it measures available-versus-needed in exactly the code that defines
    protocol usage (generic algorithms), and informs whether hierarchies are too fine or too
    coarse.

Not in the top ten but cheap and pre-registrable: U22 (infinite sources with positions),
U17 (mutation through filter), U26 (`count` on non-random-access collections).

---

## Index: source question → item

| Source | Item |
|---|---|
| cpp q1, q2 | U13 |
| cpp q3 | U17 |
| cpp q4 | U15 |
| cpp q5 | U31 |
| cpp q6 | U14 |
| cpp q7 | U30 |
| cpp q8 | U1, U2 |
| cpp q9 | U9, U10 |
| cpp q10 | U6 |
| cpp q11 | U18 |
| cpp q12 | U19 |
| cpp q13 | U22 |
| cpp q14 | U39 |
| cpp q15 | U16 |
| rust q1 | U39 |
| rust q2 | U6 |
| rust q3 | U3 |
| rust q4 | U9, U11 |
| rust q5 | U42 |
| rust q6 | U5 |
| rust q7 | U1, U2, U38 |
| rust q8 | U33 |
| rust q9 | U27, U26 |
| rust q10, q11, q14 | U39 |
| rust q12 | U35 |
| rust q13 | U43 |
| rust q15 | U5 |
| swift q1 | U27 |
| swift q2 | U28 |
| swift q3 | U13, U14 |
| swift q4 | U15 |
| swift q5 | U26 |
| swift q6 | U14, U38, U2 |
| swift q7 | U32 |
| swift q8 | U44 |
| swift q9 | U28, U43 |
| swift q10 | U36 |
| swift q11 | U39 |
| swift q12 | U3, U4 |
| hylo q1 | U7 |
| hylo q2 | U40 |
| hylo q3 | U8 |
| hylo q4 | U21 |
| hylo q5 | U10 |
| hylo q6 | U20 |
| hylo q7 | U8 |
| julia q1 | U1 |
| julia q2, q3 | U6 |
| julia q4 | U3 |
| julia q5 | U43 |
| julia q6 | U11 |
| julia q7 | U32 |
| julia q8 | U37 |
| julia q9 | U13 |
| julia q10 | U35 |
| julia q11 | U39 |
| eop q1 | U29, U28 |
| eop q2 | U3 |
| eop q3 | U9, U10 |
| eop q4 | U25 |
| eop q5 | U7 |
| eop q6, q9 | U29 |
| eop q7 | U20 |
| eop q8 | U33 |
| shallow q1 | U3, U4 |
| shallow q2 | U42 |
| shallow q3, q6 | U36 |
| shallow q4, q5 | U34 |
| shallow q7 | U4 |
| shallow q8 | U9 |
| shallow q9 | U13 |
| shallow q10 | U41 |
| (new) | U12, U23, U24 (from flux-questions Q3, Q15, Q17) |
