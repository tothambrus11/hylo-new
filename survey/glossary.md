# Terminology map: sequence and collection protocols

Workstream B. One entry per neutral concept: definition, native terms, near-synonyms,
false friends, and the report sections the entry rests on. A reverse index from native
terms to concepts follows. Citation keys as in `matrix.md`: `cpp F2.3` = cpp.md family 2
field 3; `rust §1.5`; `swift B.11`; `hylo C.10`; `julia F4.3`; `eop F1.6`; `shallow §5 F3`
(shallow.md section 5, field F3) and `shallow §13(c)` (its terminology synthesis).
Statements that are my own synthesis rather than a report's are marked
**(my analysis)**. The neutral names below are the ones used in `matrix.md`; where the
measurement spec (`spec/schema.md`) uses a different name, it is given as "spec:".

---

## Part 1. Positions and traversal state

### position
**Definition.** A value that names one element (or the end) of a sequence independently
of any traversal in progress, so that it can be stored, compared and used later to read
the element again.
**Native terms.** C++ *iterator* (cpp F1.3); EoP *iterator* ("abstract different aspects
of addresses", eop F1.3); Swift *index* (`Index`, swift B.3); Flux *cursor* (released) and
*position* (1.0 proposal) (cpp F4.3); Hylo *position* (renamed from index in 2023, hylo
B.17); rs-stl `Position` (rust §6.3); Julia *index* for arrays and strings, *token* in
DataStructures and Dictionaries.jl (julia F2.3, F5.17); Rust slice index `usize`, `str`
byte offset (rust §2.3, §3.3); Java/Kotlin list index and `ListIterator` cursor (shallow §2
F3).
**Near-synonyms.** address, coordinate (EoP ch. 7, Stepanov's older word, eop F2.17), key
(for associative containers).
**False friends.** Rust/Java/Python/Julia *iterator* is not a position but a stream with
traversal state (cpp F1.17; rust §1.17; julia F1.17). Julia iteration *state* is often
position-shaped but is private and has no comparison (julia F1.3). D has no position
concept at all; a *range* stands in for one (shallow §1 F3). spec: `position` axis.

### self-contained position versus collection-relative position
**Definition.** A self-contained position can be advanced and dereferenced without its
container (C++ iterators, EoP iterators); a collection-relative position needs the
collection for every operation (Swift indices, Flux cursors, Hylo and rs-stl positions,
Julia indices).
**Native terms.** Flux README: cursors "are a generalisation of array *indices*, whereas
STL iterators are a generalisation of array *pointers*" (cpp F4.3); Swift SE-0065
"indices are moved by the collection" (swift B.3); DataStructures *semitoken* = position
without its container, *token* = (container, semitoken) (julia F5.3).
**False friends.** Rust `LinkedList`/`BTreeMap` *cursor* carries a borrow of the
collection: self-contained in use, but cannot outlive the collection (rust §3.3).

### position equality and its domain
**Definition.** Whether two positions can be compared for equality, and over which pairs
the comparison is defined.
**Native terms.** C++ "domain of `==`" (input: "can change over time"; forward: same
underlying sequence; value-initialized compare equal) (cpp F1.3, F2.3); EoP: equality
always (iterators are `Regular`) (eop F1.3); Swift `Index: Equatable` via `Comparable`;
Hylo `Regular` (hylo B.3); Flux `regular_cursor` (cpp F4.3).
**False friends.** Scala `Iterator.duplicate` gives iterators "considered equal if they are
positioned at the same element" — equality on stream objects, not on positions (shallow §5
F3, V61). EoP `bounded_range` equality compares the two positions, while Swift and C++
range algorithms compare elements (eop disagreement 3).

### traversal-consistent order versus default order
**Definition.** A *traversal-consistent* order on positions agrees with traversal: `i < j`
iff `j` is reachable from `i` by advancing (EoP `i < j ⇔ i ≺ j`). A *default* order is any
total order (for example by bit pattern), usable for sorting positions or keying sets but
not for bounds checks.
**Native terms.** Traversal-consistent: C++ `totally_ordered` on random-access iterators,
C++26 `hive` iterators with `strong_ordering` (cpp F1.15), Swift `Index: Comparable` (swift
B.3), rs-stl `Position: Ord` (rust §6.3), Flux `ordered_cursor` and 1.0 positions (cpp
F4.3), EoP `RandomAccessIterator` (eop F1.3). Default order: EoP §12.1 "default total
ordering" (eop Foundations, V54); Stepanov Notes p.28 (V55).
**False friends.** "Ordered" in Java (`ORDERED` = an encounter order exists, shallow §2 F9)
and in the spec's `order` axis (element order, not position order). "Totally ordered" in
Flux docs (`<=>` strong) versus header (`totally_ordered`) (cpp disagreement 1).
spec: `position: ordered` (does not distinguish the two orders; verification.md S2).

### valid position / invalidation
**Definition.** A position is valid for a sequence if it denotes an element or the end of
that sequence. Invalidation: an operation that makes previously valid positions invalid.
**Native terms.** C++ *singular*, *invalidated* (per-container clauses, cpp F2.3(e)); Swift
"valid indices ... reachable from `startIndex`" (swift B.3); Julia `checkbounds`, `isvalid`
for strings, token `status` (julia F2.3, F4.3, F5.3); Rust `is_char_boundary` (rust §3.3).
EoP: validity "must be derivable from preconditions" (eop F1.3).
**Near-synonyms.** dangling (C++ `dangling` type for rvalue ranges, cpp F2.3(e)).
**False friends.** D container docs still say iterators are "not invalidated" although D
has no iterators (shallow §1 F17). spec: `stability` axis (stable = survives insertion and
erasure elsewhere).

### cursor (traversal state object)
**Definition.** An object holding the state of one traversal in progress; advancing it
mutates it.
**Native terms.** Rust *iterator* (rust §1.17); Swift `IteratorProtocol` conformer (swift
A.17); Java/Kotlin/Scala/Python/JS *iterator*; C# *enumerator*; Flux devel *iteration
context* (immovable, cpp F4.3); Julia `Stateful` and the `(element, state)` pair (julia
F1.3).
**False friends.** Flux released *cursor* is a position, not traversal state (cpp F4.17).
range-v3 `view_facade` *cursor* is an implementation helper (cpp F3.17). Rust `LinkedList`
*cursor* points at an element with a ghost; `BTreeMap` *cursor* points at a gap (rust
§3.17). Java `ListIterator` "cursor position always lies between" elements (shallow §2 F3).
Database cursor.

### persistent cursor
**Definition.** An immutable value that represents the rest of a sequence; advancing
returns a new value and the old one remains usable.
**Native terms.** Clojure *seq* (shallow §8 F3), Haskell list, Scala `LinearSeq`, OCaml
persistent `Seq` (shallow §13(a)).
**False friends.** Clojure "seq" is not Kotlin `Sequence` or Swift `Sequence` (shallow
§13(c)).

---

## Part 2. Passes and restartability

### single-pass source
**Definition.** A source whose traversal consumes it: after advancing, earlier traversal
states (or the source itself) cannot be used to traverse the same elements again.
**Native terms.** C++ *input iterator/range* (cpp F1.17); EoP `Iterator` (weakest) (eop
F1.4); D *input range* (shallow §1); Rust `Iterator` by default (rust §1.4); Swift
`Sequence` (swift A.4); Scala `IterableOnce`; Java `Iterator`, `Stream`; Flux devel
`iterable` (cpp F4.1); Hylo `Iterator` (consuming, hylo B.4); Julia `Stateful`, `Channel`,
`EachLine` (julia F1.4); OCaml *ephemeral*, *affine* (shallow §12).
**Near-synonyms.** one-shot, consumable (Java package summary), single-use (Go,
shallow §6 F4).
**False friends.** Swift `Iterable` (2026) is single-pass but borrowing and bulk, unlike
Java `Iterable`, which is re-iterable (swift G.17).

### multipass
**Definition.** The same elements can be traversed again, or two traversal states can be
held at once, with the same results.
**Native terms.** C++ *forward iterator/range*, "multi-pass guarantee" (cpp F1.4); EoP
`ForwardIterator` (regular `successor`) (eop F1.4); D *forward range* (`save`) (shallow §1
F4); Swift `Collection` ("nondestructive iteration", swift B.4); Flux `multipass_sequence`
(cpp F4.4); rs-stl `Collection`; Kotlin/Scala/Java `Iterable`.
**Near-synonyms.** re-iterable, nondestructive, persistent (OCaml), saveable (D).
**False friends.** D "forward" means saveable, not a direction (shallow §1 F17). Julia has
no multipass notion; julia.md uses "multipass (by code)" for "the code re-runs `iterate`
without visible consumption" (julia F1.15). Rust `Clone` on an iterator is not a multipass
guarantee (rust §1.4, V19). spec: `passes: multi`.

### restartable (re-derivable) source
**Definition.** A source from which a fresh traversal can be obtained again (as opposed to
copying a traversal state). Distinct from multipass-by-copying.
**Native terms.** Java/Kotlin/Scala `Iterable.iterator()`, Python `iter()` on a container,
Go "Calling the iterator again walks the sequence again" (V60), C# `GetEnumerator()` again,
Rust re-borrow (`iter()` again, rust §1.4), OCaml *persistent* (shallow §13(d) item 8).
**False friends.** Kotlin `Sequence` is usually restartable but `constrainOnce` makes it
single-use (shallow §4 F4); Java `Stream` is never restartable. spec: merged into `passes`
(verification.md S3).

---

## Part 3. Direction

### backward stepping (bidirectional position)
**Definition.** A position can be moved back by one element in O(1).
**Native terms.** C++ *bidirectional iterator* (`--`) (cpp F1.5); EoP
`BidirectionalIterator` (`predecessor`) (eop F1.5); Swift `BidirectionalCollection`
(`index(before:)`) (swift B.5); Flux `bidirectional_sequence` (`dec`), 1.0 `dec_pos`
(cpp F4.5); rs-stl `BidirectionalCollection` (`form_prior`) (rust §6.5); Julia `prevind`
(julia F4.5); Java/Kotlin `ListIterator.previous` (shallow §2 F5); Rust unstable
`LinkedList`/`BTreeMap` cursors (rust §3.5).
**False friends.** D *bidirectional range* is double-ended consumption, not backward
stepping (shallow §1 F5, §13(c)); Rust `DoubleEndedIterator` likewise (rust §1.17).
spec: `direction: reverse_step`.

### double-ended consumption
**Definition.** Elements can be taken from either end of one shrinking range; the two ends
meet in the middle. No positions are needed.
**Native terms.** Rust `DoubleEndedIterator` ("both back and forth work on the same range,
and do not cross", rust §1.5); D bidirectional range (`back`, `popBack`) (shallow §1 F5);
`DoubleEndedStreamingIterator` (rust §5).
**False friends.** swift.md calls Flux `reverse_iterable` double-ended; it is reverse-only
(verification.md C2). C++ "bidirectional" (backward stepping). spec: folded into
`direction: reverse_consume` together with reverse-only traversal (verification.md S1).

### reverse-only traversal (reverse iterable)
**Definition.** An independent traversal from the back end; it cannot share state with a
forward traversal of the same source.
**Native terms.** Flux devel `reverse_iterable` / `reverse_iterate()` (cpp F4.5, V15);
Julia `Iterators.reverse` and `Reverse{T}` (julia F1.5); Python `Reversible` /
`__reversed__`; Clojure `Reversible.rseq`; Go `Backward`; Scala `reverseIterator`; Java
`SequencedCollection.reversed()` (shallow §13(c) "reversible").
**False friends.** Python `Reversible`, Clojure `Reversible`, Java "reversible" and D
reversibility mean different things (shallow §13(c)); C++ `reverse_view` needs
bidirectional positions while Julia's `Iterators.reverse` does not (julia F1.17).

---

## Part 4. Access and cost

### random access
**Definition.** O(1) offset of a position by an arbitrary amount and O(1) distance between
positions.
**Native terms.** C++ *random access iterator/range* (cpp F1.6); EoP
`RandomAccessIterator` (also requires bidirectional and `<`) (eop F1.2); Swift
`RandomAccessCollection` (swift B.6); D `isRandomAccessRange` (shallow §1); Java/Kotlin
`RandomAccess` marker; Scala `IndexedSeq`; C# `IList<T>`; Python `Sequence`; Clojure
`Indexed`; Flux `random_access_sequence`; rs-stl `RandomAccessCollection`; rayon *indexed*
(rust §4.17). spec: `access: random`.
**False friends.** Subscript syntax is not random access: Rust `Index` on `HashMap`
(rust §2.17), Julia `getindex` on `MutableLinkedList` (julia preliminary 4), Python
`index()` is a linear search (shallow §13(c)). Clojure `Indexed` is log32 N, Scala `Vector`
"effectively constant" (shallow §8, §5). Swift `RandomAccessCollection` does not imply
contiguity (swift B.17). D random access does not require bidirectional (V56).

### indexed (O(1) jump without backward step)
**Definition.** O(1) offset and distance, but no `predecessor` and no order requirement.
**Native terms.** EoP `IndexedIterator` (eop F1.1); nearest elsewhere: D random-access
infinite forward ranges (shallow §1 F1).
**False friends.** Julia `IndexLinear` / `IndexCartesian` are native addressing forms, not
capability levels (julia F2.17); Clojure `Indexed` (log32 N); rayon *indexed* (splittable at
any index with known length, rust §4.17).

### contiguous
**Definition.** Random access plus elements adjacent in memory, so a pointer/length view
is available.
**Native terms.** C++ `contiguous_iterator`/`range` (cpp F2.14); Rust slice `[T]`
(rust §2.1); Swift `withContiguousStorageIfAvailable`, `Span` (swift A.2, G); Julia
`DenseArray`, strided interface (julia F2.14); C# `Span<T>` (shallow §3).
**False friends.** Rust *slice* versus Python/Go *slice* (Go slices own capacity) (rust
§2.17). spec: `access: contiguous`.

### segmented
**Definition.** Storage made of several contiguous segments, exposed so that algorithms
can work per segment.
**Native terms.** Austern *segmented iterator* (segment + local iterator) (eop "Related");
Swift `nextSpan(after:)`, "ring buffers yield two spans" (swift G.14); Rust
`VecDeque::as_slices` (rust §3.14).
**Near-synonyms.** "NUMA iterator", "bucket iterator", "cluster iterator" (Austern footnote
2). Not in the spec.

### complexity departure
**Definition.** A documented case where a type does not meet the complexity its protocol
expects.
**Native terms.** Swift "must document the departure" (swift B.7, V64); swift-collections
`Container` "conforming types must clearly document deviations" (swift G.7); Flux 1.0
"documentation will warn that complexity requirements may not be met" (cpp F4.7, S).
**Near-synonyms.** documented exception. **False friends.** none found.

### complexity cache
**Definition.** State stored in an adaptor so that an operation whose first evaluation is
O(n) is O(1) afterwards, to meet a complexity requirement.
**Native terms.** C++ "caches the result within the X_view" (7 views, cpp F2.7(b), V12);
range-v3 `non_propagating_cache` (cpp F3.7); Swift breadcrumbs (an acceleration index,
swift C.7).
**False friends.** C++ `non-propagating-cache` in the standard holds *iteration state* of
input views, not complexity caches (R1); `cache_latest`/`cache1` cache an element to avoid
recomputation (cpp F2.7(b)); itertools "look-ahead caches" are buffers (rust §7a.17);
memoisation (Scala `LazyList`). Flux `cache_last` caches the end cursor to make a sequence
bounded (cpp F4.7).

---

## Part 5. Size

### sized (exact count)
**Definition.** The number of elements is known exactly; in the strong sense, in O(1).
**Native terms.** C++ `sized_range` (whole range, amortized O(1)) (cpp F2.8); D
`hasLength`; Swift `count` (O(1) only for RAC) (swift B.7); Swift `Container.count` (O(1)
hard); Rust `ExactSizeIterator` (remaining count; safe, may be wrong), `TrustedLen`
(trusted; unstable) (rust §1.8); Julia `HasLength` (no cost promise; default for every
type) (julia F1.8); Clojure `Counted` (cheap); Java `SIZED`; Scala `knownSize` (cheap or
-1); Elixir `count/1` (`{:ok, n}` only if better than linear).
**False friends.** C++ `sized_range` (whole range) versus Rust `ExactSizeIterator`
(remaining) versus Swift `count` (may be O(n)) (cpp F2.17; rust §1.17). Julia
`HasLength` on `String` while `length` is O(n) (julia disagreement 3). spec: `size: exact`
means O(1) count.

### size hint / estimate / bound
**Definition.** Information about the count that is not exact: lower bound, upper bound,
estimate or reservation hint.
**Native terms.** Rust `size_hint` (lower, optional upper) (rust §1.8); Swift
`underestimatedCount` (lower bound) (swift A.8); Python `__length_hint__`; Java
`estimateSize`; SplittablesBase `amount` (julia F6.2); C++26 `approximately_sized_range` /
`reserve_hint` (cpp F2.1); `vector` `Size = Exact | Max | Unknown` (shallow §7 F8).
**False friends.** Julia `IteratorSize` is a trait value, not a bound (julia F1.17).
Not representable in the spec (verification.md S9).

### finite / infinite
**Definition.** Whether the source ends.
**Native terms.** D `isInfinite` (static); Julia `IsInfinite`; Flux `infinite_sequence`
(released) (cpp F4.8); range-v3 `cardinality`; C++ `unreachable_sentinel_t` (cpp F2.8);
EoP weak range (may be cyclic) versus counted/bounded (eop F1.8).
**False friends.** Flux `bounded` means "end position available in O(1)", not finite
(cpp F4.17); EoP "bounded range" means `[f, l)` (eop F1.17); C++ "bounded" was range-v3's
old name for `common` (unverified, cpp F3.17). spec: `size: infinite`.

### common / bounded (end position available)
**Definition.** The end is a position of the same type as the others, available in O(1).
**Native terms.** C++ `common_range` (cpp F2.17); Flux `bounded_sequence` (cpp F4.17);
EoP limit `l` of a bounded range (eop F1.3).
**Near-synonyms.** past-the-end position: C++ `end()`, Swift `endIndex`, Flux `last`
(past-the-end, not the last element), Hylo `end_position()`, EoP *limit*.
**False friends.** Flux `last` is past-the-end (cpp F1.17).

### sentinel
**Definition.** An end marker of a type different from the position type, compared to
positions for termination.
**Native terms.** C++ `sentinel_for` (cpp F2.3); EoP `find_if_unguarded` "sentinel"
precondition is a different idea (an element value that stops the search) (eop table).

---

## Part 6. Traversal drive

### pull / external iteration
**Definition.** The consumer asks for the next element.
**Native terms.** every iterator protocol; Transducers.jl calls iterators "pull-based"
(julia F6.4); Go *pull iterator* = `iter.Pull` (shallow §6 F17).

### push / internal iteration
**Definition.** The source calls the consumer for each element and owns the loop.
**Native terms.** Go *iterator* (`iter.Seq`, the push function itself); Elixir
`Enumerable.reduce`; Haskell `Foldable`; Clojure *reducible*, `reduce`; Julia *reducible*,
`__foldl__` (julia F6.1); Rust `try_fold`/`fold` hooks; Flux `for_each_while`, devel
`run_while`; D `opApply`; Ruby "iterator method" (`each`); Java `forEachRemaining`
(shallow §13(c) "internal iteration").
**False friends.** Haskell `Traversable` is an effectful shape-preserving map, unrelated to
C++ "traversal category" (shallow §7 F17). Clojure *transducer* is only the
reducing-function transformer; Transducers.jl's covers also iterator transformation
(julia F6.17).

### fused read-and-advance
**Definition.** One operation both delivers the current element and moves on.
**Native terms.** Rust `next`, Swift `next()`, Julia `iterate`, Python `__next__`, JS
`next()`, Java `next()`/`tryAdvance`, Flux devel `run_while` (shallow §13(a); cpp F4.4).
**Opposite.** separate read and advance: C++ `*i`/`++i`, EoP `source`/`successor`, D
`front`/`popFront`, Flux `read_at`/`inc`, Swift subscript/`index(after:)`,
`StreamingIterator` `get`/`advance`.

### early exit, suspension, close
**Definitions.** *Early exit*: a push consumer stops the source (Go `yield` returning false,
Elixir `:halt`, Clojure `reduced`, D `opApply` nonzero, Rust `try_fold` `Break`).
*Suspension*: the traversal can pause and later resume after the last element delivered
(Elixir `:suspend` with a continuation; Flux devel `run_while` returning `incomplete`;
Go `iter.Pull`; Ruby `Enumerator#next` via Fiber; generators). *Close*: cleanup when the
consumer stops early (JS `return()`, Go `stop`, Elixir `:halt`) (shallow §13(c)).
**False friends.** Flux `incomplete` conflates pause and halt; Elixir separates them
(shallow §9).

---

## Part 7. Elements and mutation

### reference / proxy / value element
**Definition.** Reading yields a reference to storage, an object standing in for one, or a
value.
**Native terms.** C++ `iter_reference_t` (reference, prvalue or proxy; forward Cpp17 must
be a true reference) (cpp F1.10, F2.10); EoP `deref : T → ValueType(T)&` (eop F4.10); Flux
`element_t` (cpp F4.10); rs-stl `ElementRef` (`Deref` proxy) (rust §6.10); Swift and Julia:
values (swift B.10, julia F1.10). spec: `element` axis.
**False friends.** `vector<bool>::reference` (proxy, but tagged random access, V7).

### lending (transient) element
**Definition.** An element whose validity ends at the next advance of the traversal.
**Native terms.** Rust *lending iterator* (GAT), *streaming iterator* (crate) (rust §5.17);
Swift `Iterable` spans "lifetime depends on the iterator" (swift G.10); D *transient front*
(`byLine`) (shallow §1 F4); Go position objects "only valid during the yield call" (V60);
C++ input iterators whose references die on increment (cpp F2.10).
**False friends.** Java/Scala *Stream* (pipeline) and futures *Stream* (async) are not
lending (rust §5.17).

### projection
**Definition.** Access to a part of an object for the duration of an access, without a
storable reference; may expose computed parts.
**Native terms.** Hylo *projection*, *remote part* (stored projection) (hylo C.10-11,
C.17); Swift `@_borrowed`/`_modify` yield-once coroutines (swift B.10), `borrow` accessors
(SE-0507).
**False friends.** C++ proxy reference (a storable object), which projections replace
(hylo synthesis).

### mutable element
**Definition.** An element can be overwritten in place through the traversal.
**Native terms.** C++ *mutable iterator*, `indirectly_writable` (cpp F1.1, F2.9); Swift
`MutableCollection`; Flux `writable_sequence_of`; rs-stl `MutableCollection`; EoP `Mutable`;
D `hasAssignableElements`; Julia `setindex!`. spec: `mutation: assign`.

### permutable (swap-only)
**Definition.** Elements can be exchanged in place but not overwritten with arbitrary
values.
**Native terms.** rs-stl `ReorderableCollection` (rust §6.9); Hylo `swap_at` (hylo B.9);
Flux 1.0 `permutable` (cpp F4.9, S); swift-collections `PermutableContainer` (swift G.2);
D `hasSwappableElements` (shallow §1 F1). spec: `mutation: swap`.
**False friends.** C++ `permutable<I>` is an *algorithm* requirement (forward + movable +
swappable), not a collection level (cpp F2.9). Swift `MutableCollection` includes `swapAt`
but requires assignment, so `OrderedSet` cannot conform (swift B.9).

### structural mutation
**Definition.** Insert or erase elements, changing the length.
**Native terms.** Swift `RangeReplaceableCollection` (swift B.9); C++ container members
`insert`/`erase`, `insert_range` (cpp F2.9); Rust `CursorMut`, `drain`, `retain`,
`extract_if` (rust §1.9, §3.9); Java optional `remove`/`add`; EoP composite-object insert/
erase and *relinking* (link rearrangement) (eop F3.9, F5.9); range-v3 *actions* (eager)
(cpp F3.9). spec: `mutation: append`, `structural`.

### sink (output)
**Definition.** A destination that accepts elements one at a time.
**Native terms.** C++ *output iterator* (cpp F1.9); D *output range* (`put`); EoP
`Writable` (eop F4.9); Rust `Extend`, `FromIterator` (rust §1.9); Elixir `Collectable`;
Swift `OutputSpan` (swift G.9); Go `slices.Collect`, `maps.Insert` (shallow §13(c)).

---

## Part 8. Subsequences, views, laziness

### range (term collision)
**Definition (neutral).** None; the word names different things:
- C++ Cpp17: a pair of iterators `[i, j)` (cpp F1.17); C++20: a type with `begin`/`end`
  (cpp F2.17).
- D: the iteration primitive itself, holding both ends (shallow §1 F17).
- Rust `Range`: the `a..b` value (cpp F2.17; rust §1).
- Julia `AbstractRange`: an arithmetic array (julia F2.15).
- EoP: weak, counted or bounded *range* = a description of a sequence by positions (eop
  F1.1).
- C# `Range`: a pair of `Index` values, not iterable; Elixir `Range`: a lazy enumerable;
  Scala `Range`: constant-time `apply` collection (shallow §13(c)).

### view
**Definition (neutral).** A lazy, usually non-owning adaptor or window over another
sequence.
**Native terms.** C++ *view* (cheap to move; may own via `owning_view`) (cpp F2.17); Julia
`view`/`SubArray` (= slice) (julia F2.17); Scala `View` (lazy, recomputing collection);
Java *view collection* (live window, e.g. `subList`, `reversed()`) (shallow §13(c)).
**False friends.** SQL view; `string_view` is a slice (cpp F2.17). Swift has no `view`
protocol but `String` *views* (`utf8`, `utf16`) are alternative element encodings over one
storage (swift C.1).

### slice / subsequence
**Definition.** A sequence denoting a contiguous part of another.
**Native terms and kinds.** *Position-sharing*: Swift `SubSequence`/`Slice`, `Substring`
(swift B.11, C.11), rs-stl `Slice` (rust §6.11), C++ `subrange` (cpp F2.11), Flux
`subsequence` (cpp F4.11), EoP subrange (eop F1.11), Julia `skipmissing` and colon views
(julia F2.11). *Re-based*: Rust `[T]` subslices (rust §2.11), Julia `view` with ranges and
`SubString` (julia F2.11, F4.11). *Copy*: Julia `s[i:j]`, C# range operator on arrays.
*Projection*: Hylo slice design (hylo C.11).
**False friends.** Elixir `slice/1` is an indexed-access function in the protocol; D
*slicing* returns a range; Go *slice* is the built-in growable window (shallow §13(c)).

### lazy
**Definition.** Computation deferred until elements are requested.
**Kinds.** *Recomputing* (each traversal recomputes): C++ views, Rust adaptors, Swift
`.lazy` ("Each time an element ... is accessed, the closure ... transforms", swift D.4),
Julia `Iterators.*`, Kotlin `Sequence`, Scala `View`, C# deferred queries, OCaml `Seq`
without `memoize`. *Memoising*: Scala `LazyList`, Clojure lazy seqs, Haskell lists
(shallow §13(c) "lazy").
**False friends.** Swift `LazyCollectionProtocol` is a marker, not a capability
(swift D.17). Rust docs use "lazy" only in the sense "nothing happens until you call
`next`" (rust §1.7).

### eager
**Definition.** Computes a materialised result immediately.
**Native terms.** Swift `Sequence.map`/`filter` (return `Array`); Julia `Base.map`/
`filter`; Kotlin `Iterable` operations; Elixir `Enum`; range-v3 *actions*; Rust `collect`.

### const-iterable
**Definition.** Can be traversed through a const (read-only) handle.
**Native terms.** C++ `range<const V>` (cpp F2.7(c)); Flux `const_iterable_sequence`
(cpp F4.12); D: "a const range is not a range" (shallow §1 F4).
**False friends.** Swift and Rust have no counterpart (non-mutating access; `&mut self`
iteration) (swift B.12; rust §1.12).

### borrowed range
**Definition.** A range whose positions remain valid after the range object is destroyed.
**Native terms.** C++ `borrowed_range` (cpp F2.3(e)).
**False friends.** Rust "borrow" is a static lifetime relation, not a property of a type
(cpp F2.17).

---

## Part 9. Parallel and other axes

### splittable
**Definition.** A source can be divided into parts that can be traversed independently.
**Native terms.** Java `Spliterator.trySplit`; Scala `Stepper`, `EfficientSplit`
(shallow §2, §5); rayon `Producer::split_at` (indexed) and `UnindexedProducer::split`
(rust §4); SplittablesBase `halve` (julia F6.2); Clojure `CollFold`; ndarray
`split_at(Axis)` (rust §7b).
**False friends.** Julia `partition` (fixed-size chunks), not a split (julia F6.17);
Rust "adapter" is not Java "Spliterator" (rust §1.17). Not in the spec.

### capability characteristics (sorted, distinct, ordered, nonnull, immutable)
**Definition.** Flags describing the contents or the source rather than traversal.
**Native terms.** Java `Spliterator` characteristics (shallow §2 F9); Clojure `Sorted`;
Swift semantic refusals (`Heap` not a `Sequence`, `TreeSet` not bidirectional) (swift F.16).
spec: `order` axis.

### transducer / reducible
**Definition.** Transducer: a transformer of reducing functions. Reducible: a source that
implements its own reduction.
**Native terms.** Clojure *transducer*, *eduction* (re-runnable application) (shallow §8);
Julia Transducers.jl `xf`, *reducible*, *eduction* (julia F6.1, F6.12); Clojure
`CollReduce`.

---

## Part 10. Collisions on core nouns

### iterator
- C++ / EoP: a position (cpp F1.17; eop F1.17).
- Rust, Java, Kotlin, Scala, Python, JS, Swift (`IteratorProtocol`), Hylo `Iterator`: a
  consuming traversal state (rust §1.17; swift A.17; hylo B.17).
- Julia: any object with `iterate`, i.e. the whole sequence (julia F1.17).
- Go: the push function itself; a "pull iterator" is the Java-style object (shallow §6 F17).
- Ruby "iterator method": a method taking a block (internal iteration) (shallow §13(c)).
- D: absent by design (shallow §1).

### sequence / seq
- Swift `Sequence`: single-pass pull source (swift A.17).
- Flux released `sequence`: the single cursor-based concept, multipass-capable (cpp F4.17).
- EoP `Sequence`: an owning container with linear coordinate structure (eop F5.17).
- Kotlin `Sequence`: lazy, usually re-iterable; Scala `Seq`: ordered with `apply` (maybe
  linear); Python `Sequence`: sized, indexed, reversible ABC; Clojure seq: persistent
  cursor; OCaml `Seq`: delayed list; Go `iter.Seq`: push function (shallow §13(c)).

### collection
- Swift `Collection`: multipass, finite, position-based (swift B.17).
- Flux 1.0 `collection`: finite, multipass, totally ordered positions (cpp F4.17).
- rs-stl `Collection`: multipass with `Ord` positions (rust §6.17).
- Hylo `Collection`: forward multipass with equality-only positions (hylo B.17).
- Java `Collection`: sized, iterable, optional mutators; Kotlin `Collection`: read-only,
  sized; C# `ICollection<T>`: mutable plus `Count`; Python `Collection`: Sized + Iterable +
  Container; Elixir `Collectable`: a sink (shallow §13(c)).
- Rust std: no collection trait (removed by RFC 235) (rust §1.16).
- EoP: "Collections themselves were not viewed as objects" in ch. 6 (eop F1.3); composite
  objects in ch. 12.

### index
- Swift `Index`: a position, possibly opaque (`String.Index`) (swift B.17).
- Julia index: integer or `CartesianIndex`; string index = byte offset that must be a
  character boundary (julia F4.17); Dictionaries.jl "index" means key (julia F5.17).
- Rust `Index`: subscript syntax, not random access (rust §2.17).
- C# `Index`: a from-start or from-end value; Python `index()`: linear search (shallow
  §13(c)).
- Julia `IndexStyle`: native addressing form (julia F2.17).

### stream
- Java `Stream`: single-use lazy pipeline; Elixir `Stream`: re-enumerable lazy recipe;
  `vector` fusion `Stream`: state + step function; Haskell `streaming`: effectful producer
  (shallow §13(c)).
- Rust futures `Stream`: async iterator; "streaming iterator": lending (rust §5.17).
- C++ `istream`: an I/O source (cpp F1.15).

### forward
- C++ / EoP forward iterator: multipass position (cpp F1.17; eop F1.17).
- D forward range: saveable (shallow §1 F17).
- Elsewhere: a direction. Swift has no "forward" term; `Collection` is multipass
  (cpp F1.17).

### token, cursor, enumerable, reversible, sized
See the entries above ("position", "cursor", "pull", "reverse-only traversal", "sized");
Elixir `Enumerable` is a push reduce protocol, C# `IEnumerable` a pull source, Ruby
`Enumerable` a mixin over `each` (shallow §13(c)).

---

## Reverse index (native term → concept)

| Native term | Language / library | Concept (entry above) |
|---|---|---|
| `AbstractArray` | Julia | random access + sized + multipass (Part 4) |
| action | range-v3 | structural mutation (eager pipeline) |
| `amount` | SplittablesBase | size hint |
| `approximately_sized_range` | C++26 | size hint |
| `AsyncSequence`, `AsyncIterator`, `Stream` (futures) | Swift, Rust | suspension; single-pass source |
| axes | Julia | position (index ranges per dimension) |
| `BidirectionalCollection` | Swift, rs-stl | backward stepping |
| bidirectional iterator | C++, EoP | backward stepping |
| bidirectional range | D | double-ended consumption |
| `borrowed_range` | C++ | borrowed range |
| bounded range | EoP | common/bounded; finite |
| `bounded_sequence` | Flux | common/bounded |
| breadcrumbs | Swift `String` | complexity cache (acceleration index) |
| `cache_latest`, `cache1` | C++26, range-v3 | element cache (not a complexity cache) |
| `cache_last` | Flux | complexity cache (end cursor) |
| `cardinality` | range-v3 | finite / infinite |
| `Collectable` | Elixir | sink |
| `Collection` | Swift, Flux 1.0, rs-stl, Hylo, Java, Kotlin, Python | collection (collision) |
| `common_range` | C++ | common/bounded |
| `const_iterable_sequence` | Flux | const-iterable |
| `contiguous_range` | C++ | contiguous |
| `Container` | swift-collections | multipass, borrowed elements, O(1) count |
| coordinate | EoP | position |
| `Counted` | Clojure | sized |
| cursor | Flux released | position (collection-relative) |
| cursor | Rust `LinkedList`/`BTreeMap`, Java `ListIterator` | position (element, gap, between) |
| cursor | range-v3 `view_facade` | implementation helper |
| deferred query | C# | lazy (recomputing) |
| `DenseArray` | Julia | contiguous |
| `DoubleEndedIterator` | Rust | double-ended consumption |
| `duplicate` | Scala | restartable via buffering; position-like equality |
| `eachindex` | Julia | position set |
| eduction | Clojure, Transducers.jl | transducer application (re-runnable) |
| `endIndex`, `end()`, `end_position`, `last` (Flux), limit (EoP) | Swift, C++, Hylo, Flux, EoP | past-the-end position |
| `Entry` | Rust | position (key with pending insertion) |
| `Enumerable` | Elixir / C# / Ruby | push reduce / pull source / mixin |
| `estimateSize` | Java | size hint |
| `ExactSizeIterator` | Rust | sized (remaining, untrusted) |
| forward iterator | C++, EoP | multipass |
| forward range | D | multipass (`save`) |
| `FusedIterator` | Rust | idempotent exhaustion |
| `halve` | SplittablesBase | splittable |
| `hasLength`, `hasSlicing`, `isInfinite` | D | sized, slice, finite |
| `hasSwappableElements` | D | permutable |
| `IndexedIterator` | EoP | indexed |
| `IndexedSeq` | Scala | random access |
| indexed (parallel iterator) | rayon | splittable at any index (random access + exact size) |
| `IndexLinear`, `IndexCartesian` | Julia | native addressing form |
| input iterator / input range | C++, D | single-pass source |
| `Iterable` | Swift 2026 | single-pass, borrowing, bulk source |
| `Iterable` | Hylo spec, Java, Kotlin, Scala | restartable source |
| `iterable` | Flux devel | single-pass internal-iteration source |
| iteration context | Flux devel | cursor (immovable); suspension |
| iterator | C++, EoP / Rust, Java, Swift, Python / Julia / Go | position / cursor / whole sequence / push function (Part 10) |
| `IterableOnce` | Scala | single-pass source |
| `IteratorSize` (`HasLength`, `SizeUnknown`, `IsInfinite`, `HasShape`) | Julia | sized / finite (trait) |
| `knownSize` | Scala | sized (cheap or -1) |
| `LazyCollectionProtocol`, `.lazy` | Swift | lazy (marker) |
| `LazyList` | Scala | lazy (memoising) |
| lending iterator, streaming iterator | Rust | lending element |
| `__length_hint__` | Python | size hint |
| `Linearizable` | EoP | view/range description (non-owning) |
| `ListIterator` | Java, Kotlin | position (between elements); backward stepping |
| `MutableCollection` | Swift, rs-stl, Hylo | mutable element (Swift: includes swap) |
| `non-propagating-cache` | C++ standard | iteration-state storage (R1) |
| `opApply` | D | push / internal iteration |
| `ordered_cursor` | Flux | traversal-consistent order |
| output iterator, output range | C++, D | sink |
| `OutputSpan` | Swift | sink (initialisation) |
| `Peekable`, `multipeek`, `tee` | Rust, itertools, Python | look-ahead buffer |
| `permutable` | C++ (algorithm) / Flux 1.0 (collection) | permutable (collision) |
| `PermutableContainer`, `ReorderableCollection` | swift-collections, rs-stl | permutable |
| position | Hylo, rs-stl, Flux 1.0 | position |
| producer | rayon | splittable source |
| projection, remote part | Hylo | projection |
| `RandomAccess` | Java, Kotlin | random access (marker) |
| `RandomAccessCollection` | Swift, rs-stl | random access |
| `RangeReplaceableCollection` | Swift | structural mutation |
| range | C++, D, Rust, Julia, EoP, C#, Elixir, Scala | range (collision) |
| reducible | Clojure, Transducers.jl | push / internal iteration |
| `retro` | D | reverse traversal over double-ended range |
| `reverse_iterable` | Flux devel / 1.0 | reverse-only traversal |
| `Reverse{T}`, `Iterators.reverse` | Julia | reverse-only traversal |
| `Reversible`, `__reversed__` | Python | reverse-only traversal |
| `Reversible.rseq` | Clojure | reverse-only traversal |
| `save` | D | multipass |
| semitoken, token | DataStructures | position (without / with container) |
| sentinel | C++ | sentinel |
| `Sequence` | Swift, EoP, Kotlin, Python, Flux released | sequence (collision) |
| `SequencedCollection` | Java | ordered + reverse-only traversal (view) |
| seq | Clojure | persistent cursor |
| `size_hint` | Rust | size hint |
| `sized_range` | C++ | sized (whole, O(1)) |
| `skipmissing` | Julia | filter view sharing positions (uncached) |
| `Slice`, `SubSequence`, `Substring` | Swift, rs-stl | slice (position-sharing) |
| slice `[T]` | Rust | slice (re-based); contiguous |
| `slice/1` | Elixir | indexed access function |
| `Span` | Swift, C# | contiguous view (lifetime-checked in Swift; ref struct in C#) |
| `Spliterator`, `Stepper` | Java, Scala | splittable cursor |
| `Stateful` | Julia | single-pass source |
| state (iteration) | Julia | cursor (private position) |
| `Stream` | Java / Elixir / Haskell | single-use pipeline / recipe / step function |
| `String.Index` | Swift | position shared across encodings |
| `SubArray`, `view` | Julia | slice (usually re-based) |
| `SubString` | Julia | slice (re-based) |
| subrange | C++ | slice (position-sharing) |
| `subsequence` | Flux | slice (position-sharing) |
| transducer | Clojure, Transducers.jl | transducer |
| `Traversable` | Haskell | shape-preserving effectful map (not a traversal category) |
| `TrustedLen` | Rust | sized (trusted) |
| `TrustedRandomAccess` | Rust (internal) | random access (hidden) |
| `underestimatedCount` | Swift | size hint (lower bound) |
| view | C++ / Julia / Scala / Java | view (collision) |
| `withContiguousStorageIfAvailable` | Swift | contiguous (runtime test) |
| `writable_sequence_of` | Flux | mutable element |
| `yield` (Go callback) | Go | push consumer; early exit when it returns false |
