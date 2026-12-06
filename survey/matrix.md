# Cross-language comparison matrix of sequence and collection protocols

Workstream A, consolidation. Answers the question "what are the different aspects and
requirement differences in different languages' protocols, such as comparability of
positions, complexity requirements on some operations, whether cache-based hacks are
required to uphold some complexity requirements".

Built from the seven survey reports in `survey/` (and `seed-flux-242.md`). Every cell
inherits the status of the claim in the report it comes from; nothing is upgraded.
Where I re-checked a claim, the cell points to `verification.md` (V#, R#) but keeps the
report's status. Sections (b)-(d) contain my own synthesis; statements there that are
not traceable to a report are marked **(my analysis)**.

## How to read the citations

Each row names its source in the **Src** column: `cpp F2` = cpp.md family 2, `rust §1` =
rust.md section 1, `swift B`, `hylo B`, `julia F1`, `eop F1`, `shallow §3` (shallow.md
section 3, fields F1-F17). A number in parentheses in a cell is the template field of
that source the cell comes from: `(7)` = field 7. Status marks copied from the report:
**(U)** unverified, **(S)** secondary, **(A)** the report author's own analysis or
inference. "—" means the report did not cover the field (shallow tier omits fields 2,
10, 11, 13-16 by design); "n/a" means the report says it does not apply; "n.s." means
the report says the source does not specify it.

## (a) Master table

Axes (columns), derived from the template fields and from what actually varies:

1. **Position**: is there a position concept, and what comparison is required.
2. **Drive**: pull (caller asks for the next element) or push (source calls the consumer).
3. **R/A**: read and advance fused in one call, or separate.
4. **Multipass**: how a second traversal is expressed.
5. **Direction**: backward stepping of a position, double-ended consumption of one range, reverse-only traversal, or none.
6. **Jump/distance**: offset and distance operations and their required cost.
7. **Stated complexity**: what the primary source guarantees.
8. **Cache / departure**: how the guarantee is upheld: lazy cache, eager precomputation, documented departure, none needed, no guarantee.
9. **Size/finite**: size knowledge and whether infinite sources are allowed.
10. **Mutation**: element assignment, swap-only, structural, sink.
11. **Element**: reference, proxy, value, projection, lending.
12. **Slices**: subsequence type; positions shared with the base or re-based.
13. **Laziness/ownership**: lazy or eager; adaptor owns or borrows; const iteration.
14. **Out of range**: undefined behaviour, trap/panic, exception, optional.

### Deep tier: C++

| Family | Src | Position | Drive | R/A | Multipass | Direction | Jump/distance | Stated complexity | Cache / departure | Size/finite | Mutation | Element | Slices | Laziness/ownership | Out of range |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cpp17 iterator categories | cpp F1 | iterator = position, self-contained; `==` from input (domain may shrink), `<` only random access (3) | pull (4) | separate `*i` / `++i` (4) | copy the iterator; semantic only, announced by tag (4) | `--r` from bidirectional; no double-ended; `reverse_iterator` needs bidirectional multipass (5) | `+=`, `-`, `[]` O(1) random access; `advance`/`distance` linear otherwise (6) | every iterator op "constant time (amortized)"; container `begin`/`end`/`size` constant (7) | none needed: no lazy adaptors (7) | not in iterator reqs; a range is finite by definition (8) | `*i = v`, `iter_swap`; structural only via container; output iterators (9) | forward+ must yield a true reference; proxies demoted to input (10) | iterator pair; shares positions; nests freely (11) | iterators borrow, containers own; `const_iterator` (12) | UB (13) |
| C++20/23/26 ranges and views | cpp F2 | iterator + sentinel; `==` from forward; `totally_ordered` only random access; `hive`: bidirectional + strong ordering (3, 15) [V9] | pull (4) | separate (4) | copy iterator + equality-preserving repeated `begin`; input iterators may be move-only (4) | `--`; `reverse` needs bidirectional, caches `end` for non-common base; no double-ended (5) | random access O(1); `sized_sentinel_for` O(1) distance without random access (6) | `begin`/`end` amortized O(1) and non-modifying; `size` amortized O(1); view O(1) move (7a) [V11] | **lazy cache** in 7 views (filter, drop, drop_while, split, reverse, slide, chunk_by); iteration state kept in view for input bases; caching views not const-iterable (7b-c) [V2, V12; cache-on-copy is unspecified, R1] | `sized_range` exact O(1); `approximately_sized_range` hint; infinite via `unreachable_sentinel`, no infinite concept (8) | `indirectly_writable`, `output_range`; `permutable`/`sortable` as algorithm reqs; no structural (9) | reference, prvalue or proxy up to random access; contiguous needs lvalue ref; `iter_move`/`iter_swap` (10) | `subrange` shares positions; `take`/`drop` keep `span`/`string_view` types (11) | views lazy; `owning_view`; filter mutation rule relaxed to a note (P3725) (7d, 12) [V10] | UB; `dangling` only for rvalue ranges (13) |
| range-v3 | cpp F3 | as standard (3) | pull (4) | separate (4) | as standard; no move-only iterators (2) | as standard (5) | as standard (6) | as standard in intent (7) | lazy `non_propagating_cache` in `remove_if` (filter), `drop` (non-RA only), `reverse`, `cycle`, `drop_last`, `trim`, `sliding`, `chunk_by`, `join`, `generate`, `cache1` (7) | `cardinality`: infinite / unknown / finite / static size (1, 8) | **actions**: eager in-place composable mutators (9) | as standard; `cache1` (10) | `slice`, `subrange`; relative indices (U) (11) | views must be **copyable**; rvalue containers not viewable; const `begin` "truly const, thread-safe" when provided (1, 12) | UB; `RANGES_ASSERT` (13) |
| Flux released (v0.4 / main) | cpp F4 | cursor = index-like, needs the sequence; `==` only `regular_cursor`; order only random access (`ordered_cursor`; docs say `<=>` strong, header says `totally_ordered`) (3) [V13] | pull + internal `for_each_while` (4) | separate `read_at` / `inc` (4) | regular cursor and not `disable_multipass`; copy cursor (4) | `dec`; reverse needs bidirectional + bounded (5) | `inc(seq,cur,n)`, `distance` O(1) random access (6) | docs: `first` "constant if multipass", `read_at`/`is_last` constant (7) | **no cache, undocumented**: `filter::first` and `drop::first` linear every call, contradicting the docs; only `cache_last` caches (7) [V2] | `sized`, `bounded`, `infinite_sequence`; bounded and infinite exclusive (8) | `writable_sequence_of`, `swap_at`, `move_at`; no structural (9) | reference, prvalue or proxy (10) | `subsequence` shares cursors; holds raw `Base*` (11) | adaptors own base; lvalues via `flux::ref`; filter const-iterable (12) [V5] | checked `read_at` for index cursors, policy terminate/unwind/fail-fast; `read_at_unchecked` opt-out (13) |
| Flux devel `iterable` | cpp F4 | none; contexts immovable (3) | push-style internal iteration with resumption (`run_while`), plus `step`/`next_element` pulls (4) | fused (4) | n/a: single pass (every sequence is also iterable) (1, 4) | **reverse-only**: `reverse_iterate()` makes a separate context; works on single-pass `filter` and infinite `repeat` (5) [V15] | none | n.s. | n/a | `sized_iterable` (1) | n.s. | `generator<T>` yields `T&&` (10) | none | contexts borrow from parent; `filter::iterate() const` if base const-iterable (12) | n.s. |
| Flux 1.0 proposal (iterable + collection) | cpp F4; seed | collection positions `std::regular` and `three_way_comparable<strong_ordering>` on **every** collection; reason: bounds checks incl. slices sent to threads (3) (S) | iterable internal; collection pull by position (1, 4) (S) | iterable fused; collection separate (4) (S) | collections only; iterables single pass (4) (S) | `reverse_iterable` without multipass; `dec_pos` on bidirectional collections; open question whether bidirectional is still needed (5) (S) | `offset_pos`, `distance` O(1) for random access; out-of-range offset behaviour open (6) (S) | `filter_collection` documented as possibly not meeting requirements (7) (S) | **no cache, documented departure** (Swift precedent); mutable cache rejected because it would need a mutex (7) (S) | collections always finite; `bounded` dropped (8) (S) | separate `permutable` (`swap_at`) for proxy collections such as `zip` (9) (S) | `filter_collection` yields const elements (10) (S) | ordered positions make slice bounds checkable (11) (S) | pipes; contexts borrow under exclusivity; `as_range` immovable (12) (S) | checked `read_at` fail-fast, `try_read_at` optional (13) (S) |
| Boost.Range / Iterator | cpp F5 | iterators (3) | pull (4) | separate | copy iterator | as Cpp17 | as Cpp17 | as Cpp17 | **eager precomputation**: `filter_iterator` constructor skips to first match; `begin` then O(1) and const (7) | — | — | — | iterator pairs | `\|` adaptors (12) | — |
| think-cell | cpp F5 | index ranges: position + range, like Flux cursors (3) | internal `for_each` with `break_or_continue`, and iterators (4) | both | — | — | — | — | **no cache**: const `begin_index` searches from base begin each call; predicate sees const element (7) [V16] | — | — | — | — | uncached filter is const-iterable (12) | — |
| Rappel | cpp F5 | — | push / continuation style (4) (S) | — | — | — | — | — | — | — | — | — | — | composition of algorithms, not iterators (1) (S) | — |

### Deep tier: Rust

| Family | Src | Position | Drive | R/A | Multipass | Direction | Jump/distance | Stated complexity | Cache / departure | Size/finite | Mutation | Element | Slices | Laziness/ownership | Out of range |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| std `Iterator` family | rust §1 | none; iterator has no equality (3) | pull; `try_fold`/`fold` internal hooks overridden by most adaptors (4) | fused `next` (4) | `Clone` (no replay contract) or re-borrow the source (4) [V19] | **double-ended consumption** (`next_back`, ends meet); `rev()` needs no multipass; several adaptors need `ExactSize` (5) [V20-V22] | `nth`, `advance_by` default n steps; no distance; no complexity stated (6) | none in the traits; `size_hint` must not be trusted (7) | none needed (no guarantee); `Peekable` stores one item, `Skip` a pending count (7) | `size_hint` bounds; `ExactSizeIterator` (remaining, safe, may lie); `TrustedLen` unsafe, unstable; infinite allowed; `FusedIterator` (8) | `iter_mut` → `&mut T`; unstable `partition_in_place` over DE `&mut T`; sinks `FromIterator`/`Extend`; in-place `collect` (9) | by value (`Item` may be `&T`, `&mut T`, owned); no lending (10) | none; `Take<Skip<I>>` nest, no positions (11) (A) | adaptors lazy, own inner by value; no const iteration (12) (A) | end is `None`; `next` after `None` unspecified unless fused; out-of-range `nth` → `None` (13) |
| Slices and indexing | rust §2 | `usize`, ordered, meaningful without container, invalidation untracked (3) (A) | pull via iterator or index (4) | separate (index, read) | free: `&[T]` is `Copy` (4) (A) | index arithmetic; `iter()` DE (5) | O(1), but `Index` states no complexity; `Index` also on `HashMap` (6, 7) | stated for `sort`, `select_nth_unstable`, `rotate_left`; not for `binary_search`, `reverse` (7) | n/a | finite, exact `len` (8) | `&mut [T]` assign, swap; structural only on `Vec` (9) | `&T` / `&mut T` (10) | subslice is `[T]`, **re-based**, nests (11) (A) | slice methods eager; slice borrows (12) | panic; `get` → `Option`; `get_unchecked` UB; unstable `Clamp` saturates (13) |
| Position-like std APIs | rust §3 | `LinkedList` cursor (element + ghost), `BTreeMap` gap cursor (both unstable); keys; `str` byte offsets on char boundaries; no `==`/order on cursors (3) | pull (4) | `LinkedList` separate; BTree `next` fused (4) | n/a | both cursors step back: only bidirectional positions in std (5) (A) | BTree `lower_bound` log seek (U); cursor `index()` (6) | per-collection table (7) | none (A) (7) | finite, O(1) `len` (U for `LinkedList`) (8) | `CursorMut` insert/remove/splice; `Entry`; `extract_if` (9) | references (10) | `split_off`, `range` iterator, `VecDeque::as_slices` (two segments) (11) | borrow the collection (12) | ghost → `None`; `str` slicing panic; `str::get` → `Option` (U) (13) |
| rayon | rust §4 | split index inside `Producer`, not exposed (3) | push, recursive splitting; leaves pull a sequential `Iterator` (4) | fused at leaves | single pass per split (4) | `rev` indexed-only; producer iterator must be DE (5) | `split_at(index)`, cost unstated (6) (A) | not stated (7) | n/a; hash/tree/list collections copied to a temporary `Vec` (14) | indexed: exact `len`; `Chain::len` panics on overflow (8) [V27] | `par_iter_mut` via `split_at_mut` (9) | items `Send` (10) | producers are split halves (11) | lazy until consumed (12) | panics propagate (13) |
| Lending/streaming and async | rust §5 | none | pull; `Stream::poll_next` with pinning | `StreamingIterator` **separates** `advance`/`get`; `Stream` fused | none | `DoubleEndedStreamingIterator` | none | n.s. | n/a | `Stream::size_hint` | `StreamingIteratorMut` | **lending**: item borrows from the iterator, invalid after next advance | n.s. | n.s. | `Stream` after end unspecified unless fused (U) |
| rs-stl | rust §6 | `Position: Regular (+Send) + Ord` on every collection; order used only by integer-indexed slices for checks (3) [V24, V25] | pull by position (4) | separate `at` / `form_next` (4) | copy positions (4) | `form_prior`: true bidirectional positions; `reversed()` O(1) view (5) | `next_n`, `prior_n`, `distance`; O(1) only for `RandomAccessCollection`, by convention; `_limited_by` clamps (6) | per method; `reverse` documented O(n) but latent O(n²) (7) [V26] | none (7) | `count` O(n) default; `underestimated_count`; finite by construction (A) (8) | `Reorderable` (swap only) < `Mutable`; no structural (9) | `ElementRef` `Deref` proxy; `LazyCollection::compute_at` by value (10) | `Slice<SubSequence>`: never nests, **shares positions** (11) | slices and `reversed` lazy views; `Slice` `unsafe impl Send` (possible unsoundness, A) (12) | array slices `assert!` panic; other preconditions `debug_assert!` only (13) |
| itertools | rust §7a | none | pull | fused | `Clone` required by `cartesian_product`, `take_while_ref`; **buffering** gives look-ahead or multipass (`tee`, `multipeek`, `chunk_by`, `combinations`) (4) | 16 DE impls (5) | `get(range)` skips (4) | as §1 | look-ahead buffers trade memory (A) | as §1 | as §1 | as §1 | as §1 | eager `sorted*` (4) | as §1 |
| ndarray | rust §7b | n-d index + pointer/stride (3) | push (`for_each`, `fold_while`) (4) | — | — | — | — | visit order unspecified (7) | — | — | — | — | — | splittable along an axis (14) | — |

### Deep tier: Swift

| Family | Src | Position | Drive | R/A | Multipass | Direction | Jump/distance | Stated complexity | Cache / departure | Size/finite | Mutation | Element | Slices | Laziness/ownership | Out of range |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `Sequence` / `IteratorProtocol` | swift A | none (3) | pull (4) | fused `next()` (4) | not expressible; refine `Collection`; copying an iterator is not multipass (4) | none; `reversed()` builds an `Array` (5) | none (6) | iterator in O(1); traversal assumed O(n) (7) | n/a | `underestimatedCount` lower bound; infinite allowed (8) | none; no sink (9) | owned copy (10) | wrapper sequences (11) | eager `map`/`filter`; `.lazy` opt-in (12) | `next()` after `nil` returns `nil` (13) |
| `Collection` hierarchy | swift B | `Index: Comparable` on **every** collection; moved by the collection; reason (SE-0065): bounds checks, arbitrary `distance`; invalidation per type; age counter in `Dictionary`/`Set` (3) | pull; default `IndexingIterator` (4) | separate subscript / `index(after:)` (2) | by definition (nondestructive) (4) | `index(before:)` with round-trip laws (5) | `index(_:offsetBy:)`, `distance` on every collection; O(1) only RAC; negative needs BC (6) | `startIndex`, `endIndex`, subscript "expected O(1)"; otherwise "must document the departure"; `count` O(1) RAC else O(n) (7) [V64] | **documented departures** in std lazy adaptors; `Dictionary.startIndex` documented amortized O(1) but rescans the bitmap each call (7) [V32] | `count` required (may be O(n)); finite implied (A) (8) | `MutableCollection` (assign + `swapAt`; **no swap-only level**); `RangeReplaceableCollection` (9) | `@_borrowed` read coroutine yields a copyable value; no proxies (10) | `SubSequence` **shares indices**; slices never nest in type; keep base alive (11) | values; adaptors store base by value (12) | trap in std types; `_failEarlyRangeCheck` no-op below RAC; age mismatch traps (13) |
| `String` and views | swift C | one `String.Index` shared by all views; ordered by offset; alignment bits validate cross-view use (3) | pull (4) | separate | yes (4) | bidirectional in every view (5) | `String` O(n); `UTF8View` O(1) for native strings but undocumented (6) | `count` O(n) (7) | **lazy cache, atomically published**: UTF-16 breadcrumbs; grapheme-distance bits inside each index (7) [V34] | finite; view counts: doc says iterate, impl stores (8, 16) | `String`, scalars range-replaceable; no view mutable (9) | values (`Character`, …) (10) | `Substring` shares indices (11) | views wrap the same storage (12) | trap; misaligned indices rounded, transcoded or rejected (13) |
| Lazy sequences / collections | swift D | base index reused or wrapped (3) | pull; recompute per access (4) | separate (collection forms) | as base | `reversed()` O(1) lazy over BC (5) | inherited or stepwise (6) | `LazyFilterCollection.startIndex` "O(n)"; filter at most BC (7) [V30, V31] | **no cache, documented departure** for filter, drop(while:), prefix(while:); undocumented for `joined()` (7) | filter `underestimatedCount` 0 (8) | no lazy adaptor is mutable (9) | value, recomputed (10) | filter slice is `LazyFilterCollection<Base.SubSequence>`, shares indices (11) | own copy of base + escaping closure; explicit `.lazy` (12) | trap past ends (13) |
| `AsyncSequence` | swift E | n/a (3) | pull with suspension (4) | fused (4) | single pass (A) (4) | none (5) | none (6) | n.s. (7) | n/a | infinite permitted; no size (8) | none (9) | value (10) | n/a (11) | adaptors lazy (12) | cooperative cancellation (13) |
| swift-algorithms, swift-collections | swift F | custom `Comparable` indices; `TreeSet` index invalidated on mutation, cross-tree compare traps (3) | pull (4) | separate | as std | `TreeSet` refuses BC ("ordering ... isn't meaningful") yet accepts negative offsets (5) [V38] | `TreeSet` `distance` O(log n) without RAC (6) | per type (7) | **eager precomputation** at construction (`chunked`, `chunks`, `windows`, `compacted`, `split`, `joined`); `BitSet` documented departures (7) | finite (8) | `OrderedSet` RAC but not MC (permutable ad hoc) (9) | value (10) | adaptor elements are base slices (11) | lazy views own base (12) | trap (13) |
| `Iterable` / `Span` / `Container` | swift G | `Iterable`: none; `Span`: `Int`; `Container.Index` `Equatable + Comparable + Hashable` (prototype; SE-0516 draft omits `Comparable`) (3) [V37] | pull, bulk: `nextSpan(maxCount:)` (4) | fused, span-at-a-time (4) | `Iterable` single pass; `Container` multipass (4) | `BidirectionalContainer` (5) | `Container` offsets recommended O(n)/O(d) (6) | `Container`: `count`, `endIndex`, subscript O(1) **hard**; `startIndex` recommended O(1), deviations documented (7) | departures documented; lazy filters excluded from `Container` (A) (7) | `underestimatedCount`; `Container` exact O(1) (8) | `MutableSpan`, `OutputSpan`; `Mutable`/`Permutable`/`RangeReplaceable` containers (9) | **borrowed** via `Span` tied to the iterator, or to the container (10) | sub-span same lifetime; no `Container` slice (11) | `~Escapable`, lifetimes checked statically (12) | `Span` traps; unchecked subscript available (13) |

### Deep tier: Hylo, Julia, Elements of Programming

| Family | Src | Position | Drive | R/A | Multipass | Direction | Jump/distance | Stated complexity | Cache / departure | Size/finite | Mutation | Element | Slices | Laziness/ownership | Out of range |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hylo-new library | hylo A | none in code; design sketch `Position is Regular` (equality only) (3) | no `for` statement; `while` only (4) [V51] | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | projections with `let`/`inout` bodies exist (10) | n/a | n/a | n/a |
| Earlier Hylo library | hylo B | `Position: Regular`, **equality only**; meaningless without collection (3) [V52] | pull (4) | consuming loop: `Iterator.next()` fused; non-consuming loop: separate (4) | re-derive from `start_position()` (4) | none (5) | none (6) | only derived `count` O(n); `Array.position(after:)` O(1) (7) | n/a | `count` O(n) extension; `Iterator` "possibly unbounded" (8) | `MutableCollection`: `inout` subscript + `swap_at` (swap needed because two `inout` projections conflict) (9) | **projection**, never a reference (10) | none (11) | no adaptors (12) | `Array` precondition trap (13) |
| Hylo design writing | hylo C | `Regular` in sketch; slice sketch uses `Range`, which needs order (A) (3) | pull, iterator projects (4) | n.s. | n.s. | n.s. (5) | n.s. (6) | n.s. (7) | n.s. | n.s. (8) | `inout` projections of elements and slices; disjoint slices for threads (9) | projections incl. computed parts, replacing proxies (10) | slice = projection of base + bounds; cannot escape (11) | projections cannot escape; lazy adaptors not discussed (12) | exclusivity static; bounds n.s. (13) |
| `iterate` protocol and traits | julia F1 | state private, often a position; no `==`, order or end state (3) | pull (4) | fused (`iterate` returns element and state) (4) | **no expression**; re-call `iterate`; state reuse undocumented; Base uses `isa AbstractArray` (4) | **reverse-only**: `Iterators.reverse` separate wrapper; fallback via indices; `EachLine` single-pass yet reversible (5) [V46] | `drop` by n calls; no distance (6) | none; `filter` Θ(1) construction, "not cached"; `HasLength` no O(1) promise (7) | none in any adaptor (7) [V47] | `IteratorSize`: `HasLength` default even when wrong, `SizeUnknown`, `HasShape`, `IsInfinite` (8) [V42, V45] | read-only; no sink (9) | values, aliasing for mutable objects; no lending (10) | none; `rest(itr, state)` (11) | `Iterators.*` lazy; Base `map`/`filter` eager (12) | `Array` iterate checks bounds; foreign state unspecified (13) |
| `AbstractArray` indexing | julia F2 | `Int`/`CartesianIndex`, ordered values; `checkbounds`; offset axes (3) | index-driven; iteration delegates to `eachindex` (4) | separate | automatic (4) | any order (5) | integer arithmetic (6) | `getindex` only "recommended" nearly constant (7) | none (7) | finite, sized (8) | `setindex!` optional (discovered at run time); no swap-only level; structural only `Vector` (9) | values; `BitArray` returns `Bool` (10) | `view` usually **re-based**; `Colon` keeps parent axes (11) [V44] | views lazy, refer to parent (12) | `BoundsError`; `@inbounds` UB; view after parent reshape UB (13) |
| Broadcast, comprehensions, generators | julia F3 | `CartesianIndices` of combined axes (3) | broadcast: internal, index-driven; generators pull (4) | — | non-arrays collected first (4) | generators reversible iff source (5) | n/a | n.s. (7) | n/a | broadcast needs finite axes (8) | `broadcast!`/`.=` in place (9) | values (10) | `@views` (11) | fusion is a syntactic guarantee; `Broadcasted` lazy (4, 12) | `DimensionMismatch` (13) |
| Strings | julia F4 | byte index, ordered; not every integer valid; `isvalid` O(1) (3) | pull (4) | separate (`nextind`) | yes (4) | `prevind`, reverse (5) | `nextind(s,i,n)` O(n) (6) | `length` linear; `isvalid` O(1) (7) | none (7) | `HasLength` default but `length` O(n) (8) | immutable (9) | `Char`, malformed representable (10) | `s[i:j]` copies; `SubString` shares storage, **re-based**; nested collapse (11) | `SubString` holds parent (12) | `BoundsError`, `StringIndexError`; index arithmetic past ends allowed (13) [V49] |
| Dicts, sets, tokens | julia F5 | Base: none public; packages: DataStructures tokens (ordered, O(1) status, **O(log n) advance**), Dictionaries.jl shared tokens (3) | pull (4) | fused | yes (4) | Ordered/Sorted/Deque reverse; `Dict` reverse fails (5) [V41] | tokens O(j + log n) (6) | sorted containers documented; `Dict` none (7) | n/a; `OrderedDict` tombstones until rehash (7) | `length` O(1) (8) | by key; tokens (9) | `Pair` (10) | token ranges; `keys`/`values` views (11) | lazy key/value views (12) | `KeyError`; token `BoundsError` (13) |
| Transducers, SplittablesBase, threads, Tables | julia F6 | n/a for `foldl`; `halve` uses positions internally (3) | **push**: reducible owns the loop (4) | fused | n/a | `foldr` needs `Iterators.reverse` (5) | `halve` needs a cheap midpoint (6) | `halve` near-even "whenever implementable with cheap operations"; `amount` ideally O(1) (7) | n/a | `amount` is an estimate (8) | `@threads` writes must not be shared (9) | values (10) | `halve` returns sub-collections (11) | eductions lazy (12) | `@threads` races UB (13) |
| EoP ch. 6 iterators | eop F1 | iterator = position; `==` always (Regular); traversal-consistent `<` only random access; a default total order recommended for every type (§12.1) (3) [V54] | pull (4) | separate `source` / `successor` (4) | regularity axiom on `successor`; copy (4) | `predecessor`; reversal needs bidirectional (5) | `+`/`−` linear for all, O(1) from `IndexedIterator` (no backward step needed) (6) | `IndexedIterator`, `Bidirectional`, `RandomAccess` defined by cost; `source` as fast as a pointer (7) | none (7) | no size on iterators; weak / counted / bounded ranges (8) | ch. 9 (9) | value or const reference (10) | subrange shares positions, nests (11) | only reverse and indexed→RA adapters (12) | preconditions only (13) |
| EoP ch. 7 coordinate structures | eop F2 | bifurcate coordinate; `has_*` predicates instead of a limit (3) | recursive or iterative traversal (4) | separate | regular → multipass (4) | parent `predecessor` (5) | n/a | n.s. (7) | n/a | finiteness via `tree(x)` (8) | relinking (9) | `source` (10) | subtree is a coordinate (11) | coordinates do not own (12) | preconditions (13) |
| EoP ch. 8 linked iterators | eop F3 | linked iterators (3) | as ch. 6 | separate | as ch. 6 | `BackwardLinker` (5) | n/a | n.s. (7) | n/a | counted/bounded (8) | **relinking** as a third mutation axis (9) | unchanged (10) | ranges (11) | n/a | preconditions |
| EoP ch. 9 access concepts | eop F4 | as traversal concept | — | `sink` not repeatable without `successor` (4) | mutable ranges need forward (4) | — | — | `deref` same cost as `source`/`sink` (7) | n/a | n/a | `Writable` (output), `Mutable`; swap needs `Mutable`; **no swap-only level** (9) | `deref` returns a true reference (10) | n/a | n/a | preconditions |
| EoP ch. 12 composite objects | eop F5 | iterators of `IteratorType(W)`; invalidation by category (linked stable, extent-based not) (3) | via iterator | via iterator | via iterator | via iterator (5) | `w[i]` linear or constant by category (6) | `empty` O(1) even if `size` linear; insert/erase costs per category (7) | n/a | finite; `size` maybe linear (8) | insert/erase, splice, reserve (9) | parts owned (10) | `bounded_range` equality compares positions (11) | ownership separates `Sequence` from `Linearizable` (12) | preconditions (13) |
| Austern segmented iterators | eop "Related" | segment iterator + local iterator; orthogonal to categories | — | — | — | — | — | flattening `fill` 20% slower (measured in paper) | — | — | — | — | — | — | — |

### Shallow tier (fields 2, 10, 11, 13-16 not covered; "—")

| Family | Src | Position | Drive | R/A | Multipass | Direction | Jump/distance | Stated complexity | Cache / departure | Size/finite | Mutation | Element | Slices | Laziness/ownership | Out of range |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D ranges | shallow §1 | **none by design**; a suffix range stands in for a position (F3) | pull; `opApply` push alternative (F1, F4) | separate `empty`/`front`/`popFront` (F4) | explicit `save` (copy may alias); forgetting it is a known bug class (F4) | **double-ended consumption** (`back`/`popBack`), requires forward; no reversible single pass (F5) | `opIndex`, slicing; random access also for infinite forward ranges (F1, F6) [V56] | `front`/`empty` assumed O(1); RA trait states no complexity (F7) | not checked (F7) | `hasLength` optional; `isInfinite` static (F8) | four element traits (assignable, swappable, lvalue, mobile); output ranges `put` (F9) | transient `front` (`byLine`) documented, untracked (F4) | `hasSlicing` (F1) | lazy adaptors; const ranges not iterable (F12) | UB if primitive rules violated (F4) |
| Java `Iterator` / `Collection` | shallow §2 | none; `ListIterator` cursor between elements as `int`; list indices (F3) | pull (F4) | `hasNext` separate; `next` fuses read+advance (F4) | fresh `iterator()` from the `Iterable` (F4) | `ListIterator.previous`; `SequencedCollection.reversed()` view (F5) | `List.get`; `RandomAccess` marker "generally constant" (F6) | operational marker; `instanceof` + size thresholds in `Collections` (F7) | — | `size()` exact (F8) | optional `remove`/`set`/`add` (F9) | — | — | live view collections (F17) | — |
| Java `Spliterator` / `Stream` | shallow §2 | none; splitting instead (F3) | callback `tryAdvance`, bulk push; `Stream` push pipeline, `iterator()` pull escape (F4) | fused test+read+advance (F4) [V57] | new spliterator; `Stream` single-use, may throw (F4) | none (F5) | `trySplit` the only jump; ideally halves "without traversal" (F7) | no per-op complexity; `trySplit` ideal stated (F7) | — | `estimateSize`; `SIZED`/`SUBSIZED`; `Long.MAX_VALUE` if infinite (F8) | characteristics `IMMUTABLE`/`CONCURRENT` describe the source (F9) | — | — | intermediate ops lazy (F12) | — |
| C# `IEnumerable` / LINQ / `Span` | shallow §3 | none; `int` indices; `Index` from start or end (F3) | pull (F4) | `MoveNext` fuses test+advance; `Current` separate, repeatable (F4) | convention: call `GetEnumerator()` again (F4) | none; LINQ `Reverse` buffers on enumeration (F5) [R4] | indexers state no complexity; range op copies arrays, O(1) on spans (F6) | **runtime type tests** recover capabilities; read-only interfaces missed (F7) [V58] | — | `Count` exact; finiteness unexpressed (F8) | `ICollection`/`IList` mutators; modification during enumeration undefined (F9) | — | — | deferred queries re-execute; `Span` ref struct (F12) | — |
| Kotlin | shallow §4 | list indices; `ListIterator` (F3) | pull; `sequence {}` builder suspends (F4) | test separate; read+advance fused (F4) | `Sequence` usually re-iterable; `constrainOnce` (F4) | `ListIterator.previous` (F5) | `List.get` (F6) | not stated (F7) | — | `size` exact; sequences may be infinite (F8) | read-only vs mutable twins (F9) | — | — | `Iterable` eager, `Sequence` lazy (F12) | — |
| Scala 2.13 | shallow §5 | `Seq` indices; `LinearSeq` value is a persistent cursor; `duplicate` iterators equal by position (F3) [V61] | pull (F4) | test separate; fused `next` (F4) | `Iterable.iterator` returns a new iterator (F4) | `reverseIterator` on `Seq` (F5) | `apply`, efficient on `IndexedSeq` (F6) | per concrete type (C/eC/aC/Log/L); runtime matches on `IndexedSeq` (F7) | — | `knownSize` or -1; `LazyList` may be infinite (F8) | immutable/mutable hierarchies (F9) | — | — | `View` recomputes; `LazyList` memoises (F12) | — |
| Go range-over-func | shallow §6 | none; recommended position objects valid only during `yield` (F3) [V60] | **push** with early exit; `iter.Pull` via coroutines (F4) | fused (F4) | re-call by convention; single-use documented (F4) | separate `Backward` functions (F5) | not in protocol (F6) | not in protocol (F7) | — | not in protocol (F8) | values only; sinks `Collect`, `AppendSeq`, `Insert` (F9) | — | — | lazy; `Pull` not goroutine-safe (F12) | — |
| Haskell | shallow §7 | none; `(!!)` partial (F3) | `Foldable` push; lists pulled by forcing; `vector` streams step function (F4) | lists separate (`head`/`tail`), non-destructive (F4) | free (persistent) (F4) | `reverse` O(n), finite only (F5) | lists unsuited to O(1) access (F6) | overridable `length`; `elem` O(n) even for `Set` (F7) | — | infinite lists ordinary; `vector` `Size` hint (F8) | persistent; `Traversable` shape-preserving rebuild (F9) | — | — | lazy; fusion; streaming libraries for effects (F12) | — |
| Clojure | shallow §8 | seq value is a persistent cursor; `Sorted.seqFrom` key (F3) | seqs pull; `reduce`/transducers push with `reduced` (F4) | seqs separate (`first`/`next`) (F4) | free (F4) | `Reversible.rseq` (F5) | `Indexed.nth`, log32 N on vectors (F6) | `Counted` cheap; interface checks and protocol fallbacks (F7) | — | `Counted`; lazy seqs may be infinite (F8) | persistent; transients (F9) | — | — | lazy seqs memoise; eduction re-runs; reducers fork/join (F12) | — |
| Elixir | shallow §9 | only `slice`'s integer start (F3) | **push** with `:cont`/`:halt`/`:suspend` and a continuation (F4) | fused (F4) | `Stream` is a re-enumerable recipe (F17) | none (F5) | `slice` (F6) | optional `count`/`member?`/`slice` answers; `slice` needs O(1) size for bounds checks (F7) | — | `count` optional; infinite streams (F8) | immutable; `Collectable` sink (F9) | — | — | `Enum` eager, `Stream` lazy (F12) | — |
| Python | shallow §10 | `Sequence` int indices (F3) | pull; `StopIteration` must persist (F4) | fused `__next__` (F4) | call `iter()` again on a container (F4) [V63] | `__reversed__` or `len`+`getitem` fallback (F5) | `__getitem__` int/slice (F6) | mixins assume O(1) `getitem`, warn of quadratic (F7) | — | `__len__` exact; `__length_hint__` estimate; infinite fine (F8) | `MutableSequence`; no sink (F9) | — | — | `tee` buffers (F12) | — |
| JavaScript | shallow §11 | none (F3) | pull; `return()` cleanup (F4) | fused `{value, done}` (F4) | no fork (F4) | none (F5) | none (F5-8) | none (F5-8) | — | none (F5-8) | none (F9) | — | — | helpers lazy (F12) | — |
| OCaml `Seq` | shallow §12 | value is a cursor if persistent | pull (`unit -> node`) | fused | persistent / ephemeral / affine documented, not in the type | — | — | — | — | — | — | — | — | memoise optional (`memoize`) | — |
| Ruby `Enumerator` | shallow §12 | — | internal `each`; external `next` via `Fiber` | fused | — | — | — | — | — | — | — | — | — | `Enumerator::Lazy` | — |

---

## (b) The axes across languages

### b1. Position concept and its comparison requirement

**Positions exist or not.** Three families of answers:

- *No position in the protocol*: Rust `Iterator` (rust §1.3), Swift `Sequence` (swift A.3),
  Julia `iterate` (state is private, julia F1.3), Java/Kotlin/Python/JS iterators,
  Go (shallow §§2-11), Flux devel `iterable` (cpp F4.3). D removes positions *by design*:
  "begin/end are not an option" (shallow §1 F3), replacing a position with a suffix range,
  at the cost that `find` cannot return the part before the match and that stored
  positions double in size.
- *Self-contained positions* that carry access: C++ iterators (cpp F1.3), EoP iterators
  (eop F1.3). They can dangle because they are usable without the container.
- *Positions that need their collection*: Flux cursors ("generalisation of array
  indices", cpp F4.3), Swift indices (moved by the collection, SE-0065, swift B.3), Hylo
  positions (hylo B.3), rs-stl positions (rust §6.3), Julia array indices and string byte
  offsets (julia F2.3, F4.3), Rust slice indices (rust §2.3), DataStructures tokens and
  "semitokens" (julia F5.3). Stated rationales: Swift, performance (no reference count,
  copy-on-write stays intact); Hylo, safety under mutable value semantics; Flux,
  "dangling cursors are not possible by design" (true only for index cursors, cpp F4.3).
- *Persistent cursors*: a Haskell list, Clojure seq, Scala `LinearSeq`, OCaml persistent
  `Seq` value is itself the remaining sequence (shallow §13(a)); multipass is free but there
  is no position equality or order.

**Comparison required.** At least four distinct design positions, plus "none":

| Design position | Who | Stated rationale | Known cost |
|---|---|---|---|
| Equality only, at every level | earlier Hylo `Regular` (hylo B.3); hylo-new sketch; SE-0516 draft `Container` (swift G.3) | positions as plain values; a FIXME in swift-collections considers this "so that linked lists can conform" | no generic bounds check; Hylo's own slice sketch needs `Range`, which needs order (hylo C.3, A) |
| Equality from forward, order only for random access | Cpp17 and C++20 (cpp F1.3, F2.3), released Flux `ordered_cursor` (cpp F4.3), EoP `<` coinciding with traversal order (eop F1.3) | order must agree with traversal (`i < j ⇔ i ≺ j`), and "there is no efficient way to determine whether one node precedes another in a linked structure" (EoP §6.3, V54) | no bounds checks below random access; no sets of list iterators |
| A default (arbitrary) total order on every type | EoP §12.1 ("Even when an iterator type has no natural total ordering, it should provide a default total ordering"); Stepanov Notes p.28 ("It was a mistake" to omit relational operators) (eop "Related", V55) | positions usable as keys in sorted containers | the order says nothing about traversal, so it cannot bound-check slices |
| A traversal-consistent total order on every collection position | Swift `Index: Comparable` (swift B.3), rs-stl `Position: Ord` (rust §6.3), Flux 1.0 (cpp F4.3, S), swift-collections `Container` prototype (swift G.3), C++26 `hive` (cpp F1.15) | bounds checking for slices and `distance` between arbitrary indices (SE-0065); slices passed to threads (Flux, rs-stl) | node-based structures must encode order: Swift `Dictionary` index by bucket offset, `TreeSet` index with path + version and a trap when comparing indices from different trees (swift F.3); DataStructures token `compare` costs O(log n) (julia F5.3); rs-stl uses the order only in integer-indexed slices (rust §6.3, V25); Flux 1.0 must exclude `std::list` and unordered containers from `collection` (cpp F4.15, S) |

A fifth, weaker variant: *ordered but expensive* (DataStructures tokens, O(log n)
compare, O(log n) advance; julia F5.3), which violates the EoP/C++ assumption that
successor is O(1).

**Validity.** Separate from order: Julia strings have ordered integer positions of which
only some are valid, with an O(1) `isvalid` predicate (julia F4.3); Swift `String.Index`
carries alignment bits (swift C.3); `Dictionary`/`Set` indices carry an age counter that
"can't catch all misuse" (swift B.3); DataStructures tokens have an O(1) `status` (julia
F5.3). EoP says validity is not checkable at all and must follow from preconditions (eop
F1.3). Flux 1.0 derives `is_valid_position` from the order (cpp F4.2, S).

### b2. Pull or push

- *Pull* is the default in every deep-tier language: C++, Rust `Iterator`, Swift, Julia
  `iterate`, EoP, Hylo; and in Java/C#/Kotlin/Scala/Python/JS.
- *Push* (internal iteration) as the primary protocol: Go range-over-func (shallow §6),
  Elixir `Enumerable.reduce` (§9), Haskell `Foldable` (§7), Clojure reducers and
  transducers (§8), Julia Transducers (julia F6.4), think-cell `for_each` (cpp F5), Java
  `Spliterator.forEachRemaining` and streams (shallow §2), rayon (rust §4).
- *Push as an optimisation hook inside a pull protocol*: Rust `try_fold`/`fold` overridden
  by most adaptors (rust §1.4), released Flux `for_each_while` (cpp F4.4), D `opApply`
  (shallow §1), Clojure `CollReduce` (shallow §8).
- *Resumable push*: Flux devel `run_while` (resumes after the stopping element, cpp F4.4),
  Elixir `:suspend` returning a continuation (shallow §9). Both give one-at-a-time pulls as
  a special case.
- *Push converted to pull by coroutines*: Go `iter.Pull` (runtime coroutines), Ruby
  `Enumerator#next` (Fiber), Kotlin `sequence {}` (shallow §§4, 6, 12).

Stated rationales for push: the source owns the loop, so nested sources lower to nested
loops (Transducers, julia F6.4); cleanup on early exit is easy (Go, Elixir `:halt`);
state lives on the stack (Go discussion #56413, read through a summariser). Known cost:
zip and interleaving need suspension or a pull conversion (Elixir, Go); Go shipped only
push in `range` (shallow §6).

### b3. Read and advance: fused or separate

- *Separate*: C++ (`*i`, `++i`), released Flux (`read_at`, `inc`), EoP (`source`,
  `successor`), D (`front`, `popFront`, plus `empty`), Swift `Collection` (subscript,
  `index(after:)`), Hylo non-consuming loop, Julia arrays and strings (index then read),
  rs-stl (`at`, `form_next`), Rust `StreamingIterator` (`advance`, `get`), Haskell and
  Clojure persistent cursors (non-destructive `head`/`tail`).
- *Fused*: Rust `next`, Swift `IteratorProtocol.next`, Julia `iterate`, Python, JS, Java
  `next` (with separate `hasNext`), C# (`MoveNext` fuses test and advance; `Current`
  separate), Java `tryAdvance` (fuses all three), Flux devel `run_while`, every push protocol.

Stated rationales for fusing: Java's `Spliterator` API note, "to avoid the inherent race
involved in having separate methods for hasNext() and next()" and per-element overhead
(V57); the Flux post's symptoms (codegen of `filter`, `transform | filter` double
evaluation, `take(n)` over-read on input ranges, P2406; cpp F2.16, F4.16, S). Stated
rationale for separating: multipass algorithms need to read a position again (EoP
`find_adjacent_mismatch_forward`, eop table); lending elements need a stable `get`
(`StreamingIterator`, rust §5). Known costs of separating on single-pass sources: D's
transient `front` problem (shallow §1 F4), C++ `cache_latest`/`cache1` added to stop
recomputation (cpp F2.7(b), F3.10).

### b4. How multipass is expressed

| Design position | Who | Cost or hazard |
|---|---|---|
| Copy a position/iterator; multipass is a semantic axiom announced by a tag or concept | Cpp17 (tag), C++20 (`forward_iterator` concept, copyability), EoP (regular `successor`), released Flux (`regular_cursor`) | not checkable from signatures ("differ only by an axiom", eop F1.4) |
| Copy is not multipass; an explicit `save` | D (shallow §1 F4) | "routinely forgotten"; Phobos v3 proposal wants copy = save and move-only input ranges |
| Clone with no replay contract | Rust (rust §1.4, V19) | clone may not replay; cloning an owning iterator copies remaining elements; `Clone` + interior mutability reproduces the filter hazard (R2) |
| Re-derive from the source (multipass belongs to the source, not the iterator) | Rust re-borrow, Swift (only `Collection`), Java/Kotlin/Scala `Iterable`, Python `iter()`, Go re-call, C# `GetEnumerator` | the type does not say whether re-deriving replays (C#, Python, Kotlin `constrainOnce`, Go single-use) |
| Positions are values; re-derive start position | Swift `Collection`, Hylo, rs-stl, Flux 1.0 collection, Julia arrays | requires a position concept |
| Persistent values | Haskell lists, Clojure seqs, Scala `LinearSeq`, OCaml persistent `Seq` | memory retention |
| Not expressed at all | Julia `iterate` (julia F1.4): Base uses `isa AbstractArray` as the test | unannotated single-pass objects break `isempty`/`zip` unless they define `isdone` |
| Buffering adaptor creates multipass from single pass | itertools `tee`, Python `tee`, Clojure seqs over `Iterable` (cache elements) | memory proportional to lag |

### b5. Backward stepping versus double-ended consumption versus reverse-only

Four distinct capabilities, which the reports name inconsistently (verification.md (b)):

1. **Backward stepping of a position** (move a position back by one): C++ bidirectional,
   Swift `BidirectionalCollection`, EoP `predecessor`, rs-stl `form_prior`, Julia `prevind`
   and array indices, Java/Kotlin `ListIterator.previous`, Rust unstable `LinkedList`/
   `BTreeMap` cursors (the only bidirectional positions in Rust std, rust §3.5).
2. **Double-ended consumption** (take from either end of one shrinking range; the ends
   meet): Rust `DoubleEndedIterator` (rust §1.5), D bidirectional ranges (shallow §1 F5),
   Rust `DoubleEndedStreamingIterator`. Needs no positions and no multipass in Rust; D ties
   it to forward (`save`).
3. **Reverse-only traversal** (an independent traversal from the back; cannot be combined
   with a forward traversal of the same state): Julia `Iterators.reverse` (julia F1.5),
   Flux devel `reverse_iterable` (cpp F4.5, V15), Python `__reversed__`, Clojure `rseq`,
   Go `Backward`, Scala `reverseIterator`, Java `SequencedCollection.reversed()`.
   Julia's `EachLine` and Flux devel `filter`/`repeat` show it on single-pass or infinite
   sources.
4. **Reverse by materialising**: Swift `Sequence.reversed()` (array), C# LINQ `Reverse`
   (buffer on enumeration, R4), Haskell `reverse`.

What each enables (my analysis, from the reports' algorithm lists): (1) covers stepping
back from an interior position (`prev(found)`, insertion sort, `index(before:)`
round trips, EoP `find_backward_if`); (2) covers converging two-pointer algorithms
(Rust `partition_in_place` on double-ended `&mut T` consumption, rust §1.5; `ends_with`;
EoP `partition_bidirectional` without needing positions, at least when the algorithm
only meets in the middle); (3) covers `last`, `rfind`, `foldr`, reverse iteration. Rust
shows (2) suffices for an in-place permutation algorithm without positions. Costs: (1)
in a reverse view built on positions makes every element access of `reverse(filter)` pay
a backward scan (swift D.5, A); (2) forces `ExactSizeIterator` on `zip`, `enumerate`,
`skip`, `take` back ends (rust §1.5); stateful closures make front and back disagree
(V22).

### b6. Jumps and distance, and their required complexity

- *O(1) required at a random-access level*: C++, Swift RAC, EoP `IndexedIterator`/RA,
  rs-stl RA (by convention, no enforcement), Flux released and proposed, D (by the
  article, not the trait doc), Java `RandomAccess` (operational definition), Scala
  `IndexedSeq` ("efficient").
- *Jumps on every level with cost stated per level*: Swift `index(_:offsetBy:)` exists on
  every `Collection` (O(k) below RAC), SE-0065 admits this makes slow offsets look like
  fast ones (swift B.16); rs-stl `next_n`; EoP `+` on any iterator (linear).
- *O(1) distance without random access*: C++ `sized_sentinel_for` (cpp F2.6).
- *Sub-linear but not constant*: Swift `TreeSet` O(log n) (swift F.6), DataStructures
  tokens O(j + log n) (julia F5.6), Clojure `Indexed` log32 N, Scala `Vector` "effectively
  constant" (shallow §8, §5).
- *O(1) jump without backward step* (EoP `IndexedIterator`): EoP only, with Theorem 6.1
  saying it suffices whenever the range start is known (V53); D's infinite random-access
  ranges come closest (C6 in verification.md).
- *Subscript syntax without a cost promise*: Rust `Index` (also on `HashMap`, `BTreeMap`),
  Julia `getindex` ("recommended" nearly constant; `MutableLinkedList` walks), C# indexers,
  Python `__getitem__`.
- *No jumps in the protocol*: Rust `Iterator` (`nth` linear by default), Swift `Sequence`,
  Julia `iterate`, Go, JS.

### b7. Stated complexity guarantees

| Design position | Who | Quoted basis |
|---|---|---|
| Complexity is part of the concept; every required op O(1) amortized | C++ (`[iterator.requirements.general]`, `[range.range]` p2), EoP (concepts differ "only by their semantics and complexity") | cpp F1.7, F2.7(a); eop F1.7 |
| Expected O(1) with documented departures allowed | Swift `Collection` ("must document the departure"); swift-collections `Container` (some members hard O(1), others "recommended" with documented deviations) | swift B.7, G.7 |
| Recommended only | Julia `getindex` ("recommended ... nearly constant"), D (`front`/`empty` "assumed O(1)") | julia F2.7; shallow §1 F7 |
| Per concrete type, not per trait | Scala performance table; Rust collections table; DataStructures docstrings | shallow §5 F7; rust §3.7; julia F5.7 |
| None in the protocol | Rust traits ("lazy" is the only promise), Go, JS, Python ABCs (only a warning about quadratic mixins), C# indexers, Hylo | rust §1.7; shallow §§3, 6, 10, 11; hylo B.7 |

Inconsistencies between documentation and code are frequent: released Flux `first`
(cpp F4.7), Swift `Dictionary.startIndex` (V32), `LazyPrefixWhileCollection.endIndex`
(swift D.7), Julia `last` "if O(1)" versus `last(::Filter)` (julia F1.7), rs-stl `reverse`
(rust §6.7), Rust `ExactSizeIterator` for `Range<u32>` documented as wrong (rust §1.7).

### b8. Complexity upkeep: caches, precomputation, departures

Five strategies appear for an operation whose natural cost is O(n) but whose protocol
says O(1) (typically `begin`/`startIndex`/`first` of `filter`, `drop_while`, `reverse` of
a non-common range, `chunk_by`, `split`):

| Strategy | Who | Rationale stated | Known costs |
|---|---|---|---|
| 1. Lazy cache on first call | C++ standard views (7 views), range-v3 (more views) (cpp F2.7(b), F3.7) | `[range.range]` amortized O(1) `begin`; "Without this, applying a `reverse_view` over a `drop_view` would have quadratic iteration complexity" | `begin` cannot be `const` without synchronisation, so the views are not const-iterable, and this propagates through adaptors; the cache pins a base position, so mutating the base afterwards gives stale results; whether a copy keeps the cache is unspecified (libstdc++ keeps it for random-access bases only, R1) |
| 2. Lazy cache published atomically | Swift `String` UTF-16 breadcrumbs (swift C.7, V34) | fast UTF-16 offset conversion for interop | lives in heap storage reachable through one pointer word; racing threads may compute it twice; used for an acceleration index, not for a view's `startIndex` |
| 3. Eager computation at construction | Boost `filter_iterator` (cpp F5), swift-algorithms `chunked`, `chunks`, `windows`, `compacted`, `split`, `joined` (swift F.7) | O(1) `startIndex` with const access, no synchronisation | the search is paid even if the view is never iterated; not lazy in the strict sense |
| 4. No cache, documented departure | Swift `LazyFilterCollection`, `LazyDropWhileCollection`, `LazyPrefixWhileCollection` (swift D.7), Flux 1.0 `filter_collection` (S), swift-collections `BitSet` | "requires iterating the collection ... unexpected, and usually doesn't pay for itself" (Swift, about `underestimatedCount`) | repeated `startIndex` is linear each time (V30: 100 reads = 1,000,100 predicate calls on 10,001 elements); `reversed()` over it pays scans on access (swift D.5, A) |
| 5. No cache, no documentation (silent departure) | released Flux `filter`/`drop` (cpp F4.7, V2), think-cell `filter` (cpp F5), Swift `Dictionary.startIndex` (V32), Swift `joined()` (swift D.7) | think-cell: "operator() const ... assumed to be thread-safe" | generic code relying on O(1) `begin` goes quadratic (C++ examples: `size` as `end - begin`, `operator[]` as `begin()[n]`, `join_view::operator--`, P3613R0 in cpp F2.7(a)6) |
| 6. No guarantee, so nothing to uphold | Rust (no positions, no complexity promises; `Filter` caches nothing, rust §1.7), Julia (`Iterators.filter` "not cached", julia F1.7), Go, JS, Python | — | re-iteration recomputes; generic algorithms cannot assume anything |

Separate from complexity caches, and often confused with them (verification.md (b)):
iteration state stored in a view because single-pass iterators cannot hold it (C++
`join`, `lazy_split`, input `chunk`, `istream_view`, `generator`; released Flux
single-pass `chunk`, `flatten`); element caches (`cache_latest`, `cache1`, Rust
`Peekable`); look-ahead buffers (itertools, Python `tee`); memoising laziness (Scala
`LazyList`, Clojure seqs).

### b9. Size and finiteness

Strengths that appear: exact and cheap (C++ `sized_range`, D `hasLength`, Clojure
`Counted`, Swift RAC `count`, Container `count`); exact but possibly O(n) (Swift
`Collection.count`, Julia `HasLength` for `String`, Elixir `count`); remaining-count
(Rust `ExactSizeIterator`, safe and possibly wrong; `TrustedLen`, unsafe and trusted);
lower bound (Swift `underestimatedCount`); bounds pair (Rust `size_hint`); estimate
(Python `__length_hint__`, Java `estimateSize`, SplittablesBase `amount`); hint for
reservation (C++26 `approximately_sized_range`); upper bound (`vector` `Max`).

Finiteness: allowed and unmarked (C++, Rust, Swift `Sequence`, Kotlin, Scala `LazyList`,
Haskell); marked statically (D `isInfinite`, released Flux `infinite_sequence`, range-v3
`cardinality`, Julia `IsInfinite` trait); excluded from collections (Swift `Collection`
by reachability, Flux 1.0, Container). Defaults can be wrong: Julia `HasLength` default
(V42); `cycle` of an empty iterator reports `IsInfinite` and cannot be collected (V45).

### b10. Mutation axes

- *Element assignment through traversal*: C++ mutable iterators, Rust `iter_mut`, Swift
  `MutableCollection`, Julia `setindex!`, D `hasAssignableElements`, EoP `Mutable`.
- *Swap-only (permutable) level separate from assignment*: rs-stl `ReorderableCollection`,
  Hylo `swap_at` (needed by exclusivity), Flux 1.0 `permutable`, swift-collections
  `PermutableContainer`, D `hasSwappableElements`, C++ `iter_swap` customisation; absent in
  Swift `Collection` (so `OrderedSet` cannot conform, swift B.9), Julia, EoP (swap needs a
  true reference, eop F4.9).
- *Structural change through the protocol*: Swift `RangeReplaceableCollection`, Rust
  `CursorMut`, Java `ListIterator.add/remove`, C# `IList`; elsewhere container members only.
- *Relinking*: EoP linkers (eop F3.9).
- *Eager in-place pipelines*: range-v3 actions (cpp F3.9).
- *Sinks*: C++ output iterators, D output ranges, Rust `FromIterator`/`Extend`, Elixir
  `Collectable`, Swift `OutputSpan`, Go `slices.Collect`.
- *Mutation through a filter*: C++ (UB, relaxed to a note), Rust (possible via interior
  mutability, R2), Flux and D (hazard asserted by the Flux post, S; D's `filter` was not
  checked, shallow §1 F7), Swift (impossible: no lazy adaptor is mutable), Julia
  (read-only).

### b11. Element access kind

True reference required (Cpp17 forward, EoP `Mutable`); reference or proxy allowed (C++20,
Flux, rs-stl `ElementRef`); value only (Swift, Julia, Java, Python); projection (Hylo, where
computed parts replace proxies); borrowed with a lifetime tied to the iterator (Swift
`Iterable` spans, Rust lending iterators) or to the container (Swift `Container`
subscript); transient but untracked (D `byLine`, Go positions valid during `yield`).

### b12. Slices

Position-sharing slices: Swift `SubSequence`, rs-stl `Slice`, C++ `subrange`, EoP
subranges, Flux `subsequence`, Julia `skipmissing` and colon views. Re-based slices: Rust
`[T]`, Julia `view` with ranges and `SubString`, C# spans. Copies: Julia `s[i:j]`, C# range
operator on arrays and strings, Rust `to_vec`. Nesting: never nests in type (Swift,
rs-stl), collapses (Julia `SubString`), same type (C++ `subrange`, Rust slices), nested
`SubArray` with `reindex` (Julia). Projections that cannot escape (Hylo design).

### b13. Laziness and ownership

Lazy and recomputing (C++ views, Rust adaptors, Swift `.lazy`, Julia `Iterators.*`,
Kotlin `Sequence`, Scala `View`, C# deferred queries); lazy and memoising (Scala
`LazyList`, Clojure seqs, Haskell lists); eager by default with lazy opt-in (Swift, Kotlin
`Iterable`, Elixir `Enum`/`Stream`). Adaptors own the base (Rust, Swift, Flux, C++
`owning_view`) or borrow it (C++ `ref_view`, Julia wrappers by reference). Const iteration
is an issue only where a cache lives in the view (C++; range-v3 documents it; Flux
`cache_last`); Rust sidesteps it (`&mut self` iteration), Swift by non-mutating access and
departures.

### b14. Out-of-range behaviour

Undefined behaviour (C++, EoP preconditions, Julia under `@inbounds`, Rust
`get_unchecked`); trap or panic (Swift, Rust indexing, rs-stl array slices, Hylo `Array`);
exception (Julia `BoundsError`, `StringIndexError`, `KeyError`; Java; Python); optional
result (Rust `get`, `nth`; Swift `index(_:offsetBy:limitedBy:)`; Flux `try_read_at`);
saturating (Rust unstable `Clamp`, rs-stl `_limited_by`); permissive arithmetic, checked
only on read (Julia string `nextind`/`prevind` "as if there were an infinite number of
characters padding each side", julia F4.13). Flux 1.0 leaves out-of-range `offset_pos` open
(S).

---

## (c) Capability axes beyond the classic ladder

"Reified as" says how the language makes the capability visible: **protocol** (a
nominal or structural interface/concept/trait), **flag** (a trait value, characteristic
bit or marker type), **runtime test** (dynamic type check or optional answer), **doc**
(documentation only), **—** (not at all).

| Capability | C++ | Rust | Swift | Julia | EoP | Others |
|---|---|---|---|---|---|---|
| Sized, exact and cheap | protocol `sized_range` | protocol `ExactSizeIterator` (untrusted), `TrustedLen` (unstable) | protocol (RAC `count`; `Container`) | flag `IteratorSize` (default can be wrong) | — (size on `Linearizable`, maybe linear) | D flag `hasLength`; Clojure protocol `Counted`; Scala `knownSize` runtime answer; Elixir `count` runtime answer; C# runtime test `is ICollection` |
| Size estimate / bounds | protocol `approximately_sized_range` | `size_hint` (method) | `underestimatedCount` (method) | — | — | Python `__length_hint__`; Java `estimateSize`; SplittablesBase `amount`; `vector` `Size` |
| Finite / infinite | sentinel type only; range-v3 flag `cardinality`; Flux flag `infinite_sequence` | doc | doc (`Collection` finite by reachability) | flag `IsInfinite` | weak versus counted/bounded ranges | D flag `isInfinite` |
| Sorted | — | — | — | — (DataStructures sorted containers by type) | — | Java flag `SORTED`; Clojure protocol `Sorted`; Haskell explicitly lacks it (`elem` O(n) on `Set`) |
| Distinct | — | — | — | — | — | Java flag `DISTINCT` |
| Ordered (encounter order defined) | — | — | semantic refusal (`Heap` not a `Sequence`, `TreeSet` not BC) | doc (`Dict` order unspecified) | — | Java flag `ORDERED`, `SequencedCollection` protocol; Go doc (map order unspecified) |
| Splittable | — | protocol (rayon `Producer`, `UnindexedProducer`) | — | protocol-like (SplittablesBase `halve`) | — | Java protocol `Spliterator` + flags `SUBSIZED`; Scala `Stepper` + marker `EfficientSplit`; Clojure `CollFold` |
| Contiguous | protocol `contiguous_iterator`/`range` | concrete type `[T]`; internal `TrustedRandomAccess` | runtime test `withContiguousStorageIfAvailable`; `Span` type | type `DenseArray`, strided interface | — | C# `Span<T>`, LINQ runtime test `TryGetSpan` (exact types) |
| Segmented | — (`deque`, `hive` flat) | concrete APIs (`VecDeque::as_slices`) | protocol in `Iterable`/`Container` (`nextSpan`) | — | acknowledged cost, no concept (§12.2) | Austern `segmented_iterator_traits` flag |
| Lending / transient elements | input iterators may invalidate on increment (doc) | crates (`StreamingIterator`, GAT `LendingIterator`) | protocol `Iterable` (spans tied to iterator) | — | — | D doc (`byLine`); Go doc (positions during `yield`) |
| Suspendable / resumable | `generator` (coroutine) | unstable `gen` blocks | `AsyncSequence` | `Channel` | — | Flux devel `run_while`; Elixir `:suspend`; Go `iter.Pull`; Ruby Fiber |
| Closeable (cleanup on early exit) | destructors | `Drop` | — | — | — | JS `return()`; Go `stop`/`defer`; Elixir `:halt` |
| Async | separate sender model (not surveyed) | `Stream`, unstable `AsyncIterator` | protocol `AsyncSequence` | `Channel` iteration | — | C# `IAsyncEnumerable`; JS async iterators |
| Permutable versus mutable | algorithm concept `permutable`; `iter_swap` | — (only slice `swap`) | — in `Collection`; protocol `PermutableContainer` (prototype) | — | — (swap needs `Mutable`) | rs-stl protocol `ReorderableCollection`; Hylo `swap_at` requirement; D flag `hasSwappableElements`; Flux 1.0 `permutable` |
| Const-iterable | protocol test `range<const V>` | n/a | n/a | n/a | n/a | Flux flag `const_iterable_sequence`; D (const ranges not iterable) |
| Borrowed (positions outlive the range object) | flag `enable_borrowed_range` | lifetimes | `~Escapable` lifetimes | n/a | — | — |
| Restartable / re-iterable source | — | — | `Sequence` vs `Collection` | — | — | Java `Stream` single-use; Kotlin `constrainOnce`; Go doc; OCaml persistent/ephemeral/affine (doc) |
| Memoising versus recomputing | — | — | — | — | — | by type only: Scala `LazyList` vs `View`; Clojure seqs vs eductions |
| Validity-checkable positions | — | `str::is_char_boundary` (concrete) | alignment bits, age counter (concrete) | `isvalid` (strings), token `status` | — (explicitly not checkable) | Flux 1.0 `is_valid_position` (S) |
| Indexed without bidirectional | — | — | — | — | protocol `IndexedIterator` | D infinite random-access ranges |
| Native addressing form | — | — | — | flag `IndexStyle` (linear/Cartesian) | — | — |
| Shape-preserving rebuild | — | — | — | `similar` | — | Haskell `Traversable`; Elixir `Collectable` |
| Primitive specialisation | — | — | — | — | — | Java `Spliterator.OfInt`; Scala `IntStepper` |

### Relation to the measurement spec's axes

`spec/schema.md` (draft v0) records nine provided/required axes per site. Mapping of
this matrix's axes onto them: Position → `position` (but the spec does not distinguish
default from traversal-consistent order); Multipass → `passes` (the spec merges copying
state with re-deriving from the source); Direction → `direction` (the spec's
`reverse_consume` merges double-ended consumption with reverse-only traversal);
Jump/distance → `access`; Size/finite → `size`; Mutation → `mutation`; Element →
`element`; capability table rows "sorted"/"ordered" → `order`; the spec's `stability`
has no column here because no protocol reifies it (documentation only). Drive, R/A,
Stated complexity, Cache/departure, Slices, Laziness and Out-of-range have no spec axis
(laziness is a stage property there by design). Every mismatch is listed in
`verification.md`, "Spec versus survey" (S1-S17).

---

## (d) Logically possible design positions not found in any surveyed language (my analysis)

All of the following are **my analysis**: combinations the axes allow that no report
documents. Each is a candidate for the casebook or for argument, not a recommendation.

1. **Traversal-amortized complexity contract.** State the guarantee for a whole traversal
   ("`begin` plus all increments to the end is O(n + m)") rather than per call. This is
   what an uncached `filter` actually meets; per-call O(1) `begin` is what it fails. No
   surveyed protocol states it this way (EoP §6.2 comes closest: "as fast a linear
   traversal through an entire collection").
2. **Begin-once versus begin-many as a capability.** A type-level flag that `begin` is
   cheap only the first time, so generic algorithms that call `begin` repeatedly (C++
   `size()` via `end - begin`, `operator[]` via `begin()[n]`) are rejected at compile time
   instead of silently going quadratic or forcing a cache.
3. **Caller-held caches.** The view returns its first position once and the caller passes
   it back (or a cursor stores it), so the view stays const and uncached. Swift keeps a
   grapheme cache *inside* `String.Index` (swift C.7), the nearest case, but no adaptor
   protocol uses this for `startIndex`.
4. **Lock-free, idempotent view caches.** Swift publishes string breadcrumbs by
   compare-and-swap (V34); no surveyed view protocol does the same for `begin`. For
   random-access bases the cache is a single offset word (libstdc++ already stores an
   offset, R1), which an atomic could hold without a mutex.
5. **Partial or segment-local position order.** Positions totally ordered within a
   segment but only equality-comparable across segments (deques of blocks, hash buckets),
   allowing bounds checks on slices that do not span segments.
6. **Positions carrying a generation number as a protocol requirement** for detecting
   invalidation generically. Swift `Dictionary` age counters and `TreeSet` versions do this
   per type (swift B.3, F.3); no protocol requires it.
7. **Double-ended consumption combined with positions only at the ends** (front and back
   positions, no interior backward step): the minimal capability for converging
   two-pointer algorithms on node-based structures, between Rust's `DoubleEndedIterator`
   (no positions) and C++ bidirectional (positions everywhere).
8. **Memoising versus recomputing laziness in the type.** OCaml names the distinction,
   Scala splits it across two types; no surveyed protocol makes it a capability that a
   generic multipass algorithm could require.
9. **A traversal-consistent order without arithmetic for infinite collections.**
   Positions as (epoch, offset) or lazily extended integers ordered lexicographically; see
   flux-questions Q2.
10. **Size known lazily and cached.** A "finite, count computed once" level between
    `finite` and `exact`; swift-collections `BitSet.Counted` caches eagerly at
    construction, nothing caches lazily.
