# Swift: sequence and collection protocols (deep tier)

> **Errata (from the independent re-check, `survey/verification.md` §0 and (a)).**
> - **R3, refuted.** The B.15 conformance table lists `StrideTo` and `StrideThrough` as
>   `Collection`, `BidirectionalCollection` and conditionally `RandomAccessCollection`.
>   The cited conformances are inside `#if false` blocks; both types are `Sequence` only,
>   and Swift 6.3.2 rejects them as collections.
> - **C2.** B.17 describes Flux's `reverse_iterable` as double-ended consumption. It is a
>   separate reverse-only traversal context, not consumption from both ends of one range.
> - **Confirmed by measurement (V32).** `Dictionary.startIndex` cost grows with capacity:
>   about 15 ns per call at capacity 1 and 5.2 µs at capacity 1,572,864.

Workstream A. Template: `CONVENTIONS.md`. Every claim below was **verified** in this
session against the pinned primary sources listed here, unless it is marked
**secondary** or **unverified**. Statements marked *analysis* are my own reasoning
from the cited source, not something a source says.

## Sources and pins

| Key | Source | Pin |
|---|---|---|
| `[SW]` | <https://github.com/swiftlang/swift>, paths relative to `stdlib/public/core/` | `f1c11f053da31153a41af7fa33e5834628eab8f1` (2026-12-05) |
| `[SE]` | <https://github.com/swiftlang/swift-evolution>, `proposals/` | `8d57ed57791f8743c9690c034e73e7ee447c9926` (2026-12-04) |
| `[SA]` | <https://github.com/apple/swift-algorithms>, `Sources/Algorithms/` unless a path says otherwise | `8fdd7fe21dc07a4538d6b3b7c873f497ab4d60fe` (2026-11-16) |
| `[SC]` | <https://github.com/apple/swift-collections>, `Sources/` | `1fafba0208bc3daf47ecd707fc41d2f40c4337e7` (2026-11-30) |
| `[F:n]` | <https://forums.swift.org/t/n>; dates are the topic's `created_at` read from `https://forums.swift.org/t/<n>.json` on 2026-12-06 | — |

Clones are shallow (`git clone --depth 1`; the swift repository sparse, limited to
`stdlib/public/core`) under `/home/user/research-work/survey-swift/`. Forum searches
used `https://forums.swift.org/search.json?q=<terms>` with the terms: "Container
protocol pitch", "pitch Container", "BorrowingIteratorProtocol", "Producer Drain
protocol", "consuming iteration pitch", "ContainersPreview", "Container protocols
swift-collections", "RigidArray UniqueArray Container", "borrowing for loop", "for
borrow". Acceptance dates were read from the acceptance thread linked in each
proposal header.

The Swift *documentation* cited here is the doc comments in the standard library
source, which is what developer.apple.com renders. I did not read the rendered
pages separately.

---

## A. `Sequence` and `IteratorProtocol`

1. **Names and hierarchy.** `IteratorProtocol<Element>` (`[SW] Sequence.swift:177`)
   and `Sequence<Element>` with associated type `Iterator: IteratorProtocol`
   (`Sequence.swift:325-331`). `Collection` refines `Sequence`
   (`Collection.swift:338`). A type can be its own iterator: when
   `Self: IteratorProtocol` the default `Iterator` is `Self`
   (`Sequence.swift:455-458`). `Sequence.SubSequence` was removed by SE-0234
   (accepted 2018-11-15, `[SE] 0234-remove-sequence-subsequence.md`); the old
   declaration survives as a comment (`Sequence.swift:338-342`). The new `Iterable`
   protocol (section G) is a sibling, not a parent, of `Sequence`.

2. **Required operations.**
   - `mutating func next() -> Element?` (`Sequence.swift:208`).
   - `__consuming func makeIterator() -> Iterator` (`:346`).
   - `var underestimatedCount: Int { get }` (`:356`; default `0`, `:808`).
   - Underscored customisation hooks, all with defaults:
     `_customContainsEquatableElement(_:) -> Bool?` (`:385`, default `nil` `:814`),
     `_copyToContiguousArray()` (`:391`), `_copyContents(initializing:)` (`:416`).
   - `withContiguousStorageIfAvailable(_:)` (`:449`, default `nil` `:1286`).
   - Derived (extensions): `map`, `filter` (both eager, return `Array`), `reduce`,
     `contains`, `first(where:)`, `dropFirst`/`prefix`/`drop(while:)` (return the
     wrapper sequences `DropFirstSequence`, `PrefixSequence`, `DropWhileSequence`,
     `Sequence.swift:493,571,647`), `reversed()` (returns an `Array`), `lazy`.

   *What the hooks are for.* SE-0232 explains why a member is a protocol
   requirement with a default rather than a plain extension: so a conforming type's
   own implementation is dispatched to from generic code, either for different
   behaviour or for a faster implementation; its example is that "`count` on
   forward-only collections takes O(n) ... But some collection types might know
   their `count` even if they aren't random access" (`[SE]
   0232-remove-customization-points.md`, Motivation). The underscored hooks are
   exactly such fast paths: `_customContainsEquatableElement` lets `Set`,
   `Dictionary.Keys`, `Range` and `ClosedRange` answer `contains` in better than
   linear time (`Set.swift:271`, `Dictionary.swift:1536`, `Range.swift:289`,
   `ClosedRange.swift:317`); `_copyContents` and `_copyToContiguousArray` let
   contiguous types bulk-copy into a new array; `withContiguousStorageIfAvailable`
   (SE-0237, accepted with modifications 2018-12-10) lets a generic algorithm switch
   to an `UnsafeBufferPointer` fast path. A `Collection` that implements it "must
   provide contiguous storage to its elements in the same order as they appear in
   the collection" (`Sequence.swift:436-438`). The leading underscore marks them as
   not intended for users, although they are public and ABI.

3. **Positions.** Not applicable: `Sequence` has no position concept.

4. **Traversal model.** Pull; read and advance are fused in `next()`. Single pass
   is the default, documented under "Repeated Access":

   > "The `Sequence` protocol makes no requirement on conforming types regarding
   > whether they will be destructively consumed by iteration. As a consequence,
   > don't assume that multiple `for`-`in` loops on a sequence will either resume
   > iteration or restart from the beginning" ... "A conforming sequence that is not
   > a collection is allowed to produce an arbitrary sequence of elements in the
   > second `for`-`in` loop." (`Sequence.swift:256-276`)

   Multipass is expressed only by refining `Collection`: "To establish that a type
   you've created supports nondestructive iteration, add conformance to the
   `Collection` protocol" (`:278-279`). Copying an iterator is **not** a multipass
   mechanism: "You must not call this method if any other copy of this iterator has
   been advanced with a call to its `next()` method" (`:188-189`). After the end,
   "all subsequent calls return `nil`" (`:184-186`; the guarantee comes from SE-0052).

5. **Direction.** None at this level. There is no double-ended iterator.
   `Sequence.reversed()` materialises an `Array`; lazy reversal needs
   `BidirectionalCollection` (section D).

6. **Jumps and distance.** None. `dropFirst(k)` wraps the sequence and skips by
   iterating.

7. **Complexity requirements.**
   > "A sequence should provide its iterator in O(1). The `Sequence` protocol makes
   > no other requirements about element access, so routines that traverse a
   > sequence should be considered O(*n*) unless documented otherwise."
   > (`Sequence.swift:318-323`)

   `underestimatedCount`: "O(1), except if the sequence also conforms to
   `Collection`. In this case, see the documentation of
   `Collection.underestimatedCount`" (`:355`). The `Collection` default is
   `return count`, documented "O(1) if the collection conforms to
   `RandomAccessCollection`; otherwise, O(*n*)" (`Collection.swift:1105-1116`).
   `_customContainsEquatableElement`: "If this function returns `nil`, it must do
   so in constant (O(1)) time. If this returns non-`nil`, then it must have better
   than linear (O(*n*)) complexity" (`Sequence.swift:381-383`).

8. **Size and finiteness.** `underestimatedCount` is a lower bound, "calculated
   nondestructively" (`:349`). No upper bound and no exact-size protocol. Finiteness
   is not specified, and infinite sequences exist in the library
   (`UnfoldSequence`, returned by `sequence(first:next:)`, `UnfoldSequence.swift:104`).

9. **Mutation axes.** None. There is no output or sink protocol;
   `RangeReplaceableCollection.append(contentsOf:)` consumes a `Sequence`.

10. **Element access.** By value: `next()` returns an owned `Element?`. Because
    `Element` must be copyable, noncopyable elements cannot be iterated without
    consuming the container; SE-0516 states this as the reason for `Iterable`
    (`[SE] 0516-borrowing-sequence.md`, Motivation).

11. **Slices and subsequences.** No `SubSequence` on `Sequence` since SE-0234;
    `prefix`/`dropFirst`/`drop(while:)` return wrapper sequences.

12. **Laziness and ownership.** Eager by default (`map` and `filter` return arrays);
    `.lazy` opts in (section D). `makeIterator()` is `__consuming`. Thread-safety
    obligations: not specified; adaptors carry conditional `Sendable` conformances.

13. **Safety.** Calling `next()` after `nil` is defined (returns `nil`). Advancing
    a copy after another copy has advanced is a "must not" with unspecified
    consequences. `_copyContents`: "Some implementations trap if given a buffer
    that's smaller" than `underestimatedCount` (`Sequence.swift:404-405`).

14. **Other axes.** Contiguity via `withContiguousStorageIfAvailable` (a protocol for
    contiguous collections, SE-0256, was rejected). No parallel splitting in the
    standard library. Async variant: section E. Borrowing and bulk iteration:
    section G.

15. **Conformance table.** See section B, field 15 (one table for all standard types).

16. **Pain points and debates.**
    - Destructive versus nondestructive iteration has been argued since 2016:
      "[Pitch] Remove destructive consumption from Sequence" (`[F:3086]`,
      2016-06-22) and "[Pitch] Make Collection Super-Convenient and Retire Sequence"
      (`[F:12103]`, 2018-04-24). Neither changed the protocol (thread titles and
      dates verified; contents not read).
    - `next()` returns by value, so noncopyable elements cannot be borrowed; this
      motivated `Iterable` (SE-0516).
    - The `_custom*` hooks are a pattern for fast paths that are not visible in
      the type system; SE-0232 removed four other customisation points because they
      cost compile and run time without benefit.

17. **Terminology.** *Sequence* = single-pass iterable (neutral: single-pass
    source). *Iterator* = cursor with fused read and advance (Rust `Iterator`; not a
    C++ iterator, which is a position). False friends: Swift "sequence" is not
    Flux's old `sequence` concept (which was multipass-capable) and not D's
    "range"; Swift "iterator" is not C++ "iterator".

---

## B. The `Collection` hierarchy

1. **Names and hierarchy.**
   `Sequence` → `Collection` → `BidirectionalCollection` → `RandomAccessCollection`.
   Orthogonal refinements of `Collection`: `MutableCollection` (element
   replacement, swap) and `RangeReplaceableCollection` (structural change).
   `LazyCollectionProtocol` refines `Collection` and `LazySequenceProtocol`
   (section D). Declarations: `Collection.swift:338`,
   `BidirectionalCollection.swift:42`, `RandomAccessCollection.swift:33`,
   `MutableCollection.swift:60`, `RangeReplaceableCollection.swift:64`.
   Associated types: `Index: Comparable`, `SubSequence: Collection = Slice<Self>`
   with `SubSequence.Index == Index` and `SubSequence.SubSequence == SubSequence`,
   `Indices: Collection = DefaultIndices<Self>` with `Indices.Element == Index`
   (`Collection.swift:358,401-404,468-471`). Each refinement constrains
   `SubSequence` and `Indices` to the same refinement
   (`BidirectionalCollection.swift:43`, `RandomAccessCollection.swift:34`).

2. **Required operations.**
   - `Collection`: `startIndex`, `endIndex`, `subscript(position:) -> Element`
     (marked `@_borrowed`, `Collection.swift:425-426`),
     `subscript(bounds: Range<Index>) -> SubSequence` (`:464`), `indices` (`:490`),
     `isEmpty` (`:509`), `count` (`:521`), `index(_:offsetBy:)` (`:572`),
     `index(_:offsetBy:limitedBy:)` (`:616`), `distance(from:to:)` (`:636`),
     `index(after:)` (`:690`), `formIndex(after:)` (`:696`), the
     `_failEarlyRangeCheck` family (`:654-679`) and
     `_customIndexOfEquatableElement`/`_customLastIndexOfEquatableElement`
     (`:531,543`). All except `startIndex`, `endIndex`, the element subscript and
     `index(after:)` have defaults.
   - `BidirectionalCollection`: `index(before:)`, `formIndex(before:)`
     (`BidirectionalCollection.swift:55,61`); re-declares offset/distance
     `@_nonoverride` so that negative distances are allowed.
   - `RandomAccessCollection`: no new members; re-declares `index(_:offsetBy:)` and
     `distance(from:to:)` with O(1) contracts (`RandomAccessCollection.swift:146-207`).
     Defaults exist when `Index: Strideable, Index.Stride == Int` (`:270-361`).
   - `MutableCollection`: settable element and range subscripts (`:89,115`),
     `partition(by:)` (`:159`), `swapAt(_:_:)` (`:174`),
     `withContiguousMutableStorageIfAvailable` (`:238`).
   - `RangeReplaceableCollection`: `init()` (`:72`),
     `replaceSubrange(_:with:)` (`:110`), `reserveCapacity` (`:125`), plus
     defaulted `append`, `insert`, `remove*` built on those two.

3. **Positions.** `Index` is required to be `Comparable` (`Collection.swift:358`).
   SE-0065 gives the rationale: without it "indices would have no requirements
   beyond `Equatable`, and creation of a `Range<T>` would have to be allowed for any
   `T` conforming to `Equatable`. As a consequence, most interesting range
   operations, such as containment checks, would be unavailable ... and we'd be
   unable to provide bounds-checking in the general case"; it also lets
   `distance` work between arbitrary indices, removing the old undetectable
   precondition that `x` precede `y` (`[SE] 0065-collections-move-indices.md`,
   "The `Comparable` Requirement on Indices"). SE-0065 says the requirement "isn't
   strictly necessary".

   *Indices are moved by the collection* (SE-0065, implemented in Swift 3, RFC thread
   `[F:1643]` 2016-03-02). The motivation was performance: an index that can
   advance itself must hold a reference to the collection's structure, which costs
   atomic reference counting and "block[s] the library-level copy-on-write
   optimization ... A live index makes underlying storage non-uniquely referenced"
   (SE-0065, Motivation). Listed downsides: random access becomes "equally
   (in)convenient for all collections" with no syntactic penalty for slow offsets,
   and a larger `Collection` API (SE-0065, Downsides).

   *Validity.* "You can pass only valid indices to collection operations ... All
   other values of the `Index` type, such as the `startIndex` property of a
   different collection, are invalid indices for this collection"
   (`Collection.swift:186-191`). Bidirectional: "Valid indices are exactly those
   indices that are reachable from the collection's `startIndex` by repeated
   applications of `index(after:)`, up to, and including, the `endIndex`"
   (`BidirectionalCollection.swift:39-41`). `index(after:)` must be
   deterministic: "calling `c.index(after: i)` returns the same index every time"
   (`Collection.swift:683-685`). An index is not meaningful without its collection
   (it cannot be advanced alone), but it is meaningful in a slice of that
   collection (field 11).

   *Invalidation.* "Saved indices may become invalid as a result of mutating
   operations. For more information ... see the reference for the
   `MutableCollection` and `RangeReplaceableCollection` protocols, as well as for
   the specific type" (`Collection.swift:193-196`). `RangeReplaceableCollection`
   says each structural method "may invalidate any existing indices"
   (`RangeReplaceableCollection.swift:98-99` and later). `MutableCollection.swift`
   contains no statement about invalidation (no occurrence of "invalid" in the
   file), although `Collection` points readers to it; the only related rule is in
   `Slice`: using `Slice` with a mutable base "requires that the base collection's
   `subscript(_: Index)` setter does not invalidate indices" (`Slice.swift:76-81`).
   Type-specific rules: `Dictionary` indices "stay valid across additions ... as
   long as the dictionary has enough capacity ... When a dictionary outgrows its
   buffer, existing indices may be invalidated without any notification"
   (`Dictionary.swift:355-359`); removal invalidates (`:1349`). `Set` and
   `Dictionary` detect some misuse with a mutation counter (`_age`) copied into
   native indices; "This can't catch all misuse, because counters may match by
   accident" (`Dictionary.swift:153-159`).

4. **Traversal model.** Multipass by definition: a collection supports
   nondestructive iteration (`Sequence.swift:278-279`). The default iterator is
   `IndexingIterator<Self>` (`Collection.swift:388`), so a `for` loop over a
   collection is position-based unless the type supplies its own iterator.

5. **Direction.** `BidirectionalCollection` gives backward position movement with
   the round-trip laws `c.index(before: c.index(after: i)) == i` and the converse
   (`BidirectionalCollection.swift:30-37`). Reversal (`ReversedCollection`) needs
   it. There is no reversal for single-pass sequences other than collecting into an
   array.

6. **Jumps and distance.** `index(_:offsetBy:)`, `index(_:offsetBy:limitedBy:)`,
   `distance(from:to:)` exist on every `Collection` with defaults that step one at
   a time. Negative offsets require `BidirectionalCollection` (`Collection.swift:560-562`).
   O(1) only for `RandomAccessCollection` (field 7).

7. **Complexity requirements.** Quoted exactly:
   > "Types that conform to `Collection` are expected to provide the `startIndex`
   > and `endIndex` properties and subscript access to elements as O(1)
   > operations. Types that are not able to guarantee this performance must
   > document the departure, because many collection operations depend on O(1)
   > subscripting performance for their own performance guarantees."
   > (`Collection.swift:322-329`)

   > "a random-access collection, which can measure the distance between two
   > indices in O(1) time, can calculate its `count` property in O(1) time.
   > Conversely, because a forward or bidirectional collection must traverse the
   > entire collection to count the number of contained elements, accessing its
   > `count` property is an O(*n*) operation." (`Collection.swift:331-337`)

   Per member: element subscript and range subscript "Complexity: O(1)"
   (`:424,463`); `count` "O(1) if the collection conforms to
   `RandomAccessCollection`; otherwise, O(*n*)" (`:518-520`); `index(_:offsetBy:)`
   "O(1) if the collection conforms to `RandomAccessCollection`; otherwise,
   O(*k*), where *k* is the absolute value of `distance`" (`:569-571`);
   `distance(from:to:)` same with *k* the resulting distance (`:633-635`);
   `isEmpty` O(1) (`:508`). `RandomAccessCollection`: "in order to meet the
   complexity guarantees of a random-access collection, either the index for your
   custom type must conform to the `Strideable` protocol or you must implement the
   `index(_:offsetBy:)` and `distance(from:to:)` methods with O(1) efficiency"
   (`RandomAccessCollection.swift:29-32`). `startIndex`, `endIndex` and
   `index(after:)` carry no per-member complexity line in the protocol; the O(1)
   expectation for the first two comes only from the overview quoted above.
   Documented `MutableCollection.swapAt` O(1) (`:173`).

   *Documented exceptions (departures) found in the pinned sources:*

   | Type | Member | Documented complexity | Source |
   |---|---|---|---|
   | `LazyFilterCollection` | `startIndex`, `first`, anything depending on `startIndex`, index advance | "may not offer the usual performance"; `startIndex` "O(*n*), where *n* is the ratio between unfiltered and filtered collection counts" | `Filter.swift:115-120,144-145` |
   | `LazyDropWhileCollection` | `startIndex` and dependants | "may not offer the usual performance" | `DropWhile.swift:120-124` |
   | `LazyPrefixWhileCollection` | `endIndex`, `last`, index movement | "might not have the documented complexity" | `PrefixWhile.swift:116-121` |
   | `Dictionary` | `startIndex`, `endIndex` | "Amortized O(1) if the dictionary does not wrap a bridged `NSDictionary` ... otherwise, the performance is unspecified" | `Dictionary.swift:685-687,698-699` |
   | `Dictionary` | `count` | O(1) | `Dictionary.swift:769` |
   | `Set` | `startIndex`, `endIndex` | **no complexity documented** | `Set.swift:325-339` |
   | `Set` | `count` | O(1) | `Set.swift:395` |
   | `String` | `count` | "O(n), where n is the length of the string" | `StringCharacterView.swift:41` |
   | `String` | `index(_:offsetBy:)`, `distance` | O(*n*) | `StringCharacterView.swift:144,207,261` |
   | `EnumeratedSequence` | offset of `endIndex` for non-RAC base | "O(*n*) if `index == endIndex` and `Base` does not conform to `RandomAccessCollection`" | `EnumeratedSequence.swift:148-149` |
   | `BitSet` (`[SC]`) | `count`; `startIndex` | O(*max*); O(*min*) | `[SC] BitCollections/BitSet/BitSet+BidirectionalCollection.swift:132,144` |

   *LazyFilterCollection in detail.* Its `Index` is the base index
   (`Filter.swift:138`); `startIndex` scans the base for the first passing
   element on **every** access, with no cache (`:147-153`); `underestimatedCount`
   is hard-coded 0 because any estimate "requires iterating the collection ...
   [which] is unexpected, and usually doesn't pay for itself"
   (`:126-132`); it is at most `BidirectionalCollection` even over a random-access
   base (`:346-347`). This is the precedent the Flux 1.0 post cites for a
   non-caching filter (`survey/seed-flux-242.md`). *Analysis:* the complexity text
   "O(*n*), where *n* is the ratio" is dimensionally odd; it describes the
   expected scan length when passing elements are spread evenly, not a worst case
   (a predicate that fails on a long prefix makes every `startIndex` access cost
   the prefix length).

   *Dictionary and Set in detail.* `startIndex` calls
   `_firstOccupiedBucket(fromWord: 0)`, a scan over the occupancy bitmap words
   until a set bit is found (`HashTable.swift:314-324,337-339`;
   `NativeDictionary.swift:323-326`). There is no cached first bucket.
   *Analysis:* the cost is proportional to the number of leading empty bitmap
   words, so after `removeAll(keepingCapacity: true)` plus one insertion near the
   end of the table each `startIndex` call costs O(capacity/64); the documentation
   does not say over what sequence of operations the "amortized" bound holds. I did
   not measure this.

   *Caches used to uphold guarantees:* the standard library's lazy adaptors use
   none (they document departures instead). `String` uses breadcrumbs for UTF-16
   offsets and a per-index grapheme-distance cache (section C). swift-algorithms
   precomputes at construction rather than caching lazily (section F).

8. **Size and finiteness.** `count` is a requirement (so non-random-access types
   such as `Dictionary` and `Set` can make it O(1)). Collections are finite: valid
   indices must be reachable from `startIndex` by `index(after:)` up to `endIndex`
   (`BidirectionalCollection.swift:39-41`; *analysis:* the base `Collection` doc
   says the same at `Collection.swift:186-189`, which implies finiteness, though no
   sentence says "finite").

9. **Mutation axes.** In place: `MutableCollection` (element set, `swapAt`,
   `partition`, and the law that a stored value is read back unchanged,
   `MutableCollection.swift:49-59`); "allows changing the values of a collection's
   elements but not the length" (`:37-40`). There is no separate swap-only
   (permutable) protocol: `swapAt` lives on `MutableCollection`, so a type that can
   permute but not assign arbitrary values (for example `OrderedSet`, which must
   keep elements unique) cannot conform and offers the operations ad hoc
   (`[SC] OrderedCollections/OrderedSet/OrderedSet.swift:135-157`). Structural:
   `RangeReplaceableCollection`. Output/sink: none.

10. **Element access.** The read subscript is `@_borrowed` (a yield-once read
    coroutine, `Collection.swift:425`); semantically it returns a copyable value.
    `MutableCollection` adds a settable subscript (in practice a `_modify`
    coroutine). There are no proxy references in the C++ sense; `zip` produces
    tuples by value and is only a `Sequence` (`Zip.swift:137`).

11. **Slices and subsequences.** "A collection and its slices share the same
    indices. An element of a collection is located under the same index in a slice
    as in the base collection, as long as neither the collection nor the slice has
    been mutated since the slice was created" (`Collection.swift:223-229`). Using an
    index outside the slice's bounds "may result in a runtime error, even if that
    index is valid for the original collection" (`:448-450`).
    `SubSequence.SubSequence == SubSequence`, so slices never nest in type
    (`:401-404`). The default `Slice<Base>` stores the whole base plus bounds; it
    "inherits the value or reference semantics of its base", and "Long-term storage
    of a slice may therefore prolong the lifetime of elements that are no longer
    otherwise accessible" (`Slice.swift:54-74`). Specialised slices: `ArraySlice`,
    `Substring`, `Slice<…>` for most others.

12. **Laziness and ownership.** Collections are values; adaptors store their base
    by value. `indices` "can hold a strong reference to the collection itself",
    which can cause an unexpected copy if you mutate while iterating over
    `indices` (`Collection.swift:477-489`). Thread-safety: value semantics plus
    `Sendable`; no const-iteration distinction exists because collection access is
    non-mutating.

13. **Safety.** Out-of-range access traps in the standard types, for example
    `Array` ("Index out of range", `Array.swift:1377-1378`). `_failEarlyRangeCheck`
    is "a cheap range check for QoI purposes when memory safety is not a concern"
    and is a no-op for forward and bidirectional indices
    (`Collection.swift:638-654`). Invalid but in-range indices: unspecified in
    general; `Dictionary`/`Set` trap when the age counter mismatches; `String`
    corrects or traps (section C).

14. **Other axes.** Contiguity: `withContiguous(Mutable)StorageIfAvailable` only.
    Segmentation: none in the protocols (the `Container` prototype adds span-wise
    traversal, section G). Parallel splitting: none.

15. **Conformance table.** Highest level reached in the pinned standard library
    (`[SW]`). Seq = `Sequence`, C = `Collection`, BC = bidirectional, RAC = random
    access, MC = mutable, RRC = range-replaceable, It = `Iterable` (section G).

    | Type | Seq | C | BC | RAC | MC | RRC | It | Source |
    |---|---|---|---|---|---|---|---|---|
    | `Array`, `ContiguousArray`, `ArraySlice` | y | y | y | y | y | y | no | `Array.swift:514,874`; `ContiguousArray.swift:186,534`; `ArraySlice.swift:299,662` |
    | `UnsafeMutableBufferPointer` | y | y | y | y | y | no | — | `UnsafeBufferPointer.swift.gyb:962-965` |
    | `Range` (strideable), `ClosedRange` (strideable) | y | y | y | y | no | no | — | `Range.swift:216,222`; `ClosedRange.swift:138,205` |
    | `StrideTo`, `StrideThrough` | y | y | y | y (conditional) | no | no | — | `Stride.swift:394,440,611,658` |
    | `CollectionOfOne`, `EmptyCollection` | y | y | y | y | y | no | — | `CollectionOfOne.swift:74`; `EmptyCollection.swift:58` |
    | `Repeated` (`repeatElement`) | y | y | y | y | no | no | — | `Repeat.swift:46` |
    | `KeyValuePairs` | y | y | y | y | no | no | — | `KeyValuePairs.swift:93` |
    | `Dictionary`, `Set` | y | y | no | no | no | no | — | `Dictionary.swift:605,678`; `Set.swift:237,324` |
    | `Dictionary.Keys` / `.Values` | y | y | no | no | no / y | no | — | `Dictionary.swift:1478,1595` |
    | `String`, `Substring` | y | y | y | no | no | y | — | `StringCharacterView.swift:19`; `StringRangeReplaceableCollection.swift:15`; `Substring.swift:1521` |
    | `String.UTF8View`, `.UTF16View` | y | y | y | no | no | no | — | `StringUTF8View.swift:115`; `StringUTF16View.swift:126` |
    | `String.UnicodeScalarView` | y | y | y | no | no | y | — | `StringUnicodeScalarView.swift:87,332` |
    | `Slice<Base>` | y | y | if base | if base | if base | if base | — | `Slice.swift:145,279,294,357,359` |
    | `DefaultIndices` | y | y | if base | if base | no | no | — | `Indices.swift:35,107,122` |
    | `UnfoldSequence` | y | no | no | no | no | no | — | `UnfoldSequence.swift:104` |
    | `Zip2Sequence` | y | no | no | no | no | no | — | `Zip.swift:137` |
    | `EnumeratedSequence` | y | if base C | if base BC **and** RAC | if base RAC | no | no | — | `EnumeratedSequence.swift:93,102,227,236` (SE-0459, accepted 2025-02-25) |
    | `JoinedSequence` (`joined(separator:)`) | y | no | no | no | no | no | — | `Join.swift:132` |
    | `FlattenSequence` (`joined()`) | y | if base and elements C | if both BC | no | no | no | — | `Flatten.swift:94,221,483` |
    | `ReversedCollection` | y | y | y | if base RAC | no | no | — | `Reverse.swift:103,212,279` |
    | `InlineArray` | **no** | **no** | no | no | no | no | y | `InlineArray.swift:662`; rationale `[SE] 0453-vector.md` "`Sequence` and `Collection`" |
    | `Span`, `MutableSpan`, `RawSpan` | **no** | **no** | no | no | no | no | y | `Span/Span.swift:1041`; `[SE] 0447-span-access-shared-contiguous-storage.md` ("`Span` does _not_ conform to `Collection`") |
    | `UniqueArray` | no | no | no | no | no | no | y | `UniqueArray/UniqueArray.swift:205` |

    Lazy adaptors: section D, field 15.

16. **Pain points and debates.**
    - Non-O(1) `startIndex` in lazy adaptors and hash tables, handled by
      documentation rather than caching (field 7).
    - `count` is O(*n*) on non-random-access collections and the default
      `underestimatedCount` calls it, so a generic algorithm that calls
      `underestimatedCount` on a `String` walks the string (`Collection.swift:1113-1116`).
    - Offset-based indexing is verbose: SE-0265 ("Offset-Based Access to Indices,
      Elements, and Slices") was returned for revision (2019-11-05) and has not
      returned; SE-0312 (`indexed()`, `Collection` conformances for `enumerated()`
      and `zip`) was returned for revision; `enumerated()` later became a
      collection via SE-0459, but `zip` is still only a `Sequence`.
    - SE-0065 admits that the index model makes slow offsets look the same as fast
      ones (Downsides).
    - Collection assumes a copyable, escapable collection and element; this blocks
      `Span`, `InlineArray` and noncopyable containers (SE-0447, SE-0453; section G).

17. **Terminology.** *Index* (neutral: position; C++ iterator-as-position; Flux and
    rs-stl "position"; Hylo "position"). *Collection* = multipass, finite,
    position-based (C++ `forward_range` + `sized` is not equivalent because Swift's
    `count` is not required O(1)). *Slice*/*SubSequence* shares positions with the
    base (unlike Rust slices, which re-index from 0). *Bidirectional* = backward
    position movement (Flux `reverse_iterable` is different: double-ended
    consumption without positions). False friend: Swift `RandomAccessCollection`
    does not imply contiguity (C++ `contiguous_range` does).

---

## C. `String` as the canonical non-random-access bidirectional collection

1. **Names and hierarchy.** `String: BidirectionalCollection, RangeReplaceableCollection,
   StringProtocol` with `Element == Character` (extended grapheme cluster)
   (`StringCharacterView.swift:19`; `StringRangeReplaceableCollection.swift:13-15`).
   Views, each `BidirectionalCollection`: `UTF8View` (`StringUTF8View.swift:115`),
   `UTF16View` (`StringUTF16View.swift:126`), `UnicodeScalarView`
   (`StringUnicodeScalarView.swift:87`, also RRC `:332`). `Substring` mirrors all
   of them (`Substring.swift:192-1521`). None is `RandomAccessCollection` in the
   standard library. (*Unverified:* Foundation adds a random-access conformance to
   `String.UTF16View` on Apple platforms; not checked, Foundation not cloned.)

2. **Required operations.** As for `BidirectionalCollection`, with custom
   `index(_:offsetBy:)` and `distance` in each view.

3. **Positions.** One shared type, `String.Index`, for the string and all views
   (`String.swift:265`: "Strings and their views share indices"). Its layout is a
   48-bit code-unit offset, a 2-bit transcoded (sub-scalar) offset, a 6-bit
   grapheme-cache field and flags for scalar alignment, character alignment, UTF-8
   and UTF-16 encoding (`StringIndex.swift:15-75`). `Comparable` by offset
   (`StringIndex.swift:499`). *Validity across views:* "an index into one view may
   not have an exact corresponding position in another view"; a UTF-8 index in the
   middle of a character, used on the string, "is treated as the position of the
   character at the index's encoded offset" (`String.swift:271-288`). Since Swift
   5.7 the alignment bits let the library round or validate indices that come from
   another view (`StringIndex.swift:328-348`; validation functions in
   `StringIndexValidation.swift:13-311`). The encoding bits catch indices from a
   UTF-16 (bridged) string applied to a mutated UTF-8 copy; the comment calls such
   code "always been broken, as the old indices are documented to be no longer
   valid after the mutation" (`StringIndex.swift:378-420`). Substrings that do not
   start on a `Character` boundary may break graphemes differently from their base,
   and "indices must be reliably interchangeable between strings and their
   associated substrings" (`StringIndex.swift:335-342`).

4. **Traversal model.** Multipass, position-based; `Character` iteration does
   grapheme breaking on the fly.

5. **Direction.** Bidirectional in every view.

6. **Jumps and distance.** `String`: O(*n*) (`StringCharacterView.swift:144,207,261`).
   `UTF8View`: the implementation is O(1) for native strings (offset arithmetic,
   `StringUTF8View.swift:170-180,228-238`), but the doc comments state no
   complexity, so the inherited non-random-access contract (O(*k*)) is all a user
   is promised. `UTF16View`: offsets of fewer than 64 code units (32 from the
   start) are walked directly; larger ones go through breadcrumbs
   (`StringUTF16View.swift:225-243`).

7. **Complexity requirements and caches.**
   - `String.count`: O(n) (`StringCharacterView.swift:41`).
   - *Breadcrumbs:* a side table recording one `String.Index` every 64 UTF-16 code
     units (`StringBreadcrumbs.swift:14-17`; stored as packed 32-bit crumbs for
     strings under 2^31 bytes, `:24-37`). Created lazily on first need and
     published atomically: "Atomically load and return breadcrumbs, populating them
     if necessary" (`StringStorage.swift:883-923`); a one-crumb encoding keeps
     `utf16.count` fast without extra storage (`StringStorage.swift:156-161`). Only
     native storage of at least 64 code units has them (`StringStorage.swift:114-117,931-933`).
     Their purpose is fast UTF-16 offset/index conversion (needed for interop with
     UTF-16 APIs); `_nativeGetOffset` "on average ... needs to look at
     `breadcrumbStride / 2` UTF-16 code units. (In addition to the O(log(n)) cost of
     looking up the nearest breadcrumb, and the amortizable O(n) cost of generating
     the breadcrumbs in the first place.)" (`StringUTF16View.swift:912-916`).
   - *Grapheme cache:* 6 bits in each index remember the distance to the next
     grapheme boundary (`StringIndex.swift:39-43`).
   - The cache is thread-safe by atomics, not a mutex (contrast the Flux post's
     claim that a `mutable` cache would need a mutex, `survey/seed-flux-242.md`).

8. **Size and finiteness.** Finite. `isEmpty` O(1); every view's `count` is
   documented in the overview as requiring iteration (field 16).

9. **Mutation axes.** `String` and `UnicodeScalarView` are range-replaceable; no
   view is `MutableCollection` (a `Character` can change length in code units).

10. **Element access.** By value (`Character`, `UInt8`, `UInt16`, `Unicode.Scalar`).
    `UTF8View.span` gives a `Span<UInt8>` (O(1) native, "amortized O(1) for bridged
    UTF-16 strings", `StringUTF8View.swift:389-390`).

11. **Slices and subsequences.** `Substring` shares indices with its base and keeps
    the base storage alive.

12. **Laziness and ownership.** Views are cheap wrappers over the same storage
    (`_guts`).

13. **Safety.** Out-of-bounds offsets trap ("String index is out of bounds",
    `StringUTF8View.swift:174-175`). Misaligned or wrong-encoding indices are
    rounded, transcoded or rejected depending on the operation
    (`StringIndexValidation.swift`); one path deliberately transcodes instead of
    trapping because trapping "would trigger a lot of broken code that previously
    happened to work 'fine'" (`StringGuts.swift:495-502`).

14. **Other axes.** Bridged (foreign, UTF-16) strings take separate slow paths
    throughout; `UTF8Span` (SE-0464, accepted 2025-04-10) is a nonescapable
    validated-UTF-8 view.

15. **Conformance table.** See section B, field 15.

16. **Pain points and debates.**
    - Documentation disagrees with the implementation on view counts: `String.swift`
      says "calculating a view's `count` property requires iterating through the
      elements of the string" (`String.swift:247-249`), but `utf8.count` returns a
      stored count for native strings (`StringUTF8View.swift:338-345`) and
      `utf16.count` uses breadcrumbs or the one-crumb value
      (`StringUTF16View.swift:349-355`).
    - Two internal comments disagree on breadcrumb lookup cost: O(log(n))
      (`StringUTF16View.swift:914`) versus O(1) (`:955`).
    - The view index model was overhauled by SE-0180 (implemented Swift 4.0) and
      SE-0241; the 5.7 alignment and encoding bits exist to make index interchange
      between views and bridged strings reliable (`StringIndex.swift:330-334`).

17. **Terminology.** *Character* = extended grapheme cluster (not a code point, not
    a byte). *String.Index* is a position shared across encodings; neither Rust
    (`usize` byte offsets) nor C++ has an equivalent shared multi-encoding position.

---

## D. Lazy sequences and collections

1. **Names and hierarchy.** `LazySequenceProtocol: Sequence` with associated
   `Elements: Sequence` and `var elements` (`LazySequence.swift:131-148`);
   `LazyCollectionProtocol: Collection, LazySequenceProtocol where Elements: Collection`
   (`LazyCollection.swift:13-14`). Wrappers: `LazySequence<Base>` and its typealias
   `LazyCollection` (`LazyCollection.swift:38`). Adaptor types are generic structs
   whose collection forms are typealiases conditionally conforming (for example
   `LazyFilterCollection<T> = LazyFilterSequence<T>`, `Filter.swift:121`).

2. **Required operations.** Only `elements` (defaulted to `self`). The lazy
   operations are extension methods on `LazySequenceProtocol`
   (`map`, `filter`, `compactMap`, `flatMap`, `drop(while:)`, `prefix(while:)`,
   `joined`), returning lazy wrappers.

3. **Positions.** Collection forms reuse the base index (`LazyMapCollection`,
   `LazyFilterCollection`, `LazyDropWhileCollection`) or wrap it
   (`LazyPrefixWhileCollection.Index` is an enum of base index or `.pastEnd`,
   `PrefixWhile.swift:128-136`; `FlattenCollection.Index` is an (outer, inner) pair,
   `Flatten.swift:145-160`; `ReversedCollection.Index` stores the base index *after*
   the element, `Reverse.swift:116-125`).

4. **Traversal model.** Pull; elements are recomputed on each access: "Each time an
   element of the lazy sequence `doubled` is accessed, the closure accesses and
   transforms an element of the underlying array" (`LazySequence.swift:23-24`).
   `filter`: "No buffering storage is allocated and each traversal step invokes
   `predicate` on one or more underlying elements" (`Filter.swift:371-374`).

5. **Direction.** `reversed()` on a bidirectional collection is lazy and O(1):
   "`c.reversed()` does not create new storage" but "does not implicitly confer
   laziness on algorithms applied to its result" (`Reverse.swift:45-52,317-319`).
   *Analysis:* `ReversedCollection.endIndex` is the base's `startIndex`
   (`Reverse.swift:218-220`) and its subscript calls `index(before:)` on the base
   (`:274-276`), so `filter(...).reversed()` pays the filter's scan on every
   element access and on `endIndex`; no caveat is documented on `ReversedCollection`.

6. **Jumps and distance.** Inherited from the base where the adaptor keeps the
   level (map, reversed); stepwise otherwise.

7. **Complexity requirements.** Which adaptors keep which level, and the caveats:

   | Adaptor | Result type | Max level | Complexity caveat (quoted or analysed) | Source |
   |---|---|---|---|---|
   | `lazy.map` | `LazyMapCollection` | RAC if base RAC | none documented; `count` doc still says "O(1) if `Index` conforms to `RandomAccessIndex`" (a Swift 2 name) | `Map.swift:107,197,216,151-153` |
   | `lazy.filter` | `LazyFilterCollection` | BC (never RAC) | `startIndex` not O(1); "general operations ... may not have the documented complexity" | `Filter.swift:115-120,346` |
   | `lazy.compactMap` | `LazyMapSequence<LazyFilterSequence<LazyMapSequence<…>>>` | BC (via filter) | inherits filter's caveat | `FlatMap.swift:42-46` |
   | `lazy.drop(while:)` | `LazyDropWhileCollection` | BC | `startIndex` "depends on how many elements satisfy the predicate at the start" | `DropWhile.swift:120-124,158` |
   | `lazy.prefix(while:)` | `LazyPrefixWhileCollection` | BC | doc says `endIndex` is not O(1); implementation returns a `.pastEnd` sentinel in O(1) (`PrefixWhile.swift:223-235`) and moves the cost to `index(before: endIndex)`, which searches forward (`:264-280`) | `PrefixWhile.swift:116-121` |
   | `lazy.joined()`, `lazy.flatMap` | `FlattenCollection` (in `LazySequence`) | BC (never RAC) | none documented; `startIndex` skips leading empty inner collections on every access (`Flatten.swift:226-244`); a FIXME says custom advance/distance is missing (`:486-487`) | `Flatten.swift:138,221,483`; `FlatMap.swift:24-27` |
   | `joined(separator:)` | `JoinedSequence` | Seq only | degrades to a sequence even over collections | `Join.swift:132` |
   | `reversed()` | `ReversedCollection` | RAC if base RAC | O(1) construction; see field 5 | `Reverse.swift:279,317-319` |
   | `enumerated()` | `EnumeratedSequence` | RAC if base RAC; BC only if base is BC **and** RAC | offset of `endIndex` is O(*n*) on non-RAC bases | `EnumeratedSequence.swift:148-149,227,236` |
   | `zip` | `Zip2Sequence` | Seq only | — | `Zip.swift:137` |
   | `prefix(_:)`/`dropFirst(_:)` on collections | `SubSequence` (slice) | as base | eager index computation | — |

   No standard lazy adaptor caches its `startIndex`. The doc comment on
   `LazyFilterCollection.underestimatedCount` gives the design reason for not
   pre-scanning (`Filter.swift:126-132`).

8. **Size and finiteness.** As base; `LazyFilterCollection.underestimatedCount` is 0.

9. **Mutation axes.** No lazy adaptor is `MutableCollection`. Mutating "through a
   filter" is not possible in Swift's standard library (the Flux post's hazard 5 does
   not arise here). `Slice` and `ReversedCollection` are lazy when their base is
   (`LazyCollection.swift:182-183`).

10. **Element access.** By value, recomputed per access (field 4).

11. **Slices and subsequences.** `LazyFilterCollection.SubSequence` is
    `LazyFilterCollection<Base.SubSequence>` (`Filter.swift:124`), sharing base
    indices.

12. **Laziness and ownership.** Adaptors own a copy of the base (a value) and an
    `@escaping` closure. `.lazy` is an explicit opt-in: it gives "explicit permission
    to store the closure and the sequence in the result, and defer computation"
    (`LazySequence.swift:26-30`). Non-lazy `map`/`filter` on a lazy value return
    lazy wrappers, but a lazy result fed into an eager algorithm is eager.

13. **Safety.** Preconditions trap on stepping past ends ("Can't advance past
    endIndex", `Filter.swift:177`; "Can't retreat before startIndex", `:360`).

14. **Other axes.** None.

15. **Conformance table.** Field 7 above.

16. **Pain points and debates.** SE-0222 (a lazy `CompactMapSequence` type) was
    rejected. The caveat-instead-of-cache choice is the one Flux proposes to copy.
    Stale doc text (`RandomAccessIndex` in `Map.swift:152`) and the misplaced
    `endIndex` caveat on `prefix(while:)` show these caveats are not maintained
    against the implementation.

17. **Terminology.** *Lazy* = adaptor computing on access (C++ "view", Rust
    iterator adaptors). `LazyCollectionProtocol` is a marker, not a capability.

---

## E. `AsyncSequence` (brief)

1. **Names and hierarchy.** `AsyncSequence<Element, Failure>` and
   `AsyncIteratorProtocol<Element, Failure>`; no async collection protocol
   (`[SE] 0298-asyncsequence.md` lines 104-113, implemented Swift 5.5;
   `[SE] 0421-generalize-async-sequence.md` lines 76-94, implemented Swift 6.0).
2. **Required operations.** `makeAsyncIterator()`, `mutating func next() async throws
   -> Element?`, and since SE-0421 `next(isolation:) async throws(Failure)`.
3. **Positions.** Not applicable.
4. **Traversal model.** Pull with suspension; fused read and advance; single pass
   (same "no promise" stance as `Sequence`; *analysis* from the identical shape,
   SE-0298 does not restate it).
5. **Direction.** None.  6. **Jumps.** None.
7. **Complexity requirements.** Not specified.
8. **Size and finiteness.** Infinite permitted (streams); no size.
9. **Mutation axes.** None.  10. **Element access.** By value.
11. **Slices.** Not applicable (`prefix`, `dropFirst` are wrapper sequences).
12. **Laziness and ownership.** All adaptors (`map`, `filter`, `compactMap`) are lazy
    and return new `AsyncSequence`s; reductions (`first`, `reduce`) are `async`
    (SE-0298 line 211-213).
13. **Safety.** Cancellation is cooperative: iterators "should use the cancellation
    primitives provided by Swift's `Task` API" and usually throw
    `CancellationError` or return `nil` (SE-0298 line 192).
14. **Other axes.** Typed throws and actor isolation (SE-0421).
15. **Conformance table.** Not surveyed (types live in `stdlib/public/Concurrency`,
    not cloned).
16. **Pain points.** Not surveyed.
17. **Terminology.** "Async sequence" = asynchronous single-pass stream (Rust
    `Stream`, JS async iterator).

---

## F. swift-algorithms and swift-collections

1. **Names and hierarchy.** No new protocols in swift-algorithms; it adds adaptor
   types conforming conditionally to the standard hierarchy. swift-collections adds
   concrete types conforming to the standard hierarchy, and, behind the
   `UnstableContainersPreview` package trait, a new protocol family (`Container`,
   section G) (`[SC]` `Package.swift:24-30`).

2. **Required operations.** As in sections A and B.

3. **Positions.** Adaptors in swift-algorithms define custom `Comparable` index
   types that wrap base indices or base ranges: `ChunkedByCollection.Index`
   (`baseRange: Range<Base.Index>`, `[SA] Chunked.swift:52-70`),
   `WindowsOfCountCollection.Index` (`Windows.swift:72`), `Product2Sequence.Index`
   (`i1`, `i2`, `Product.swift:98-108`), `Chain2Sequence.Index` (an enum
   representation, `Chain.swift:60-67`), `SplitCollection.Index` (range plus counts,
   `Split.swift:405-418`). swift-collections: `Deque`, `OrderedSet` and
   `OrderedDictionary.Elements` use `Int` (`[SC] DequeModule/Deque/Deque+Collection.swift:173`;
   `OrderedCollections/OrderedSet/OrderedSet+RandomAccessCollection.swift:70`).
   `TreeSet.Index` encodes a path in the hash trie plus a version; "indices are
   usually invalidated every time the set gets mutated", and comparing indices from
   different trees traps (`[SC] HashTreeCollections/TreeSet/TreeSet+Collection.swift:15-58`).

4. **Traversal model.** As the standard library.

5. **Direction.** Notable refusals: `TreeSet` and `TreeDictionary` deliberately do
   not conform to `BidirectionalCollection` although the code exists under
   `#if false`: "`BidirectionalCollection` would imply that the ordering of elements
   would be meaningful, which isn't true" (`[SC] TreeSet+Collection.swift:345-349`;
   `TreeDictionary+Collection.swift:278-282`). Yet `TreeSet.distance` and
   `index(_:offsetBy:)` accept negative values "even though `TreeSet` is not a
   bidirectional collection" (`TreeSet+Collection.swift:200-231`).

6. **Jumps and distance.** `TreeSet`: `distance` O(log(`count`)),
   `index(_:offsetBy:)` O(log(`distance`)) (`TreeSet+Collection.swift:208,231`), so
   it has sub-linear jumps without being random access. `Deque`: O(1) (RAC).

7. **Complexity requirements and how adaptors uphold them.** swift-algorithms
   precomputes at construction instead of caching lazily or documenting a departure:
   - `chunked(by:)`/`chunked(on:)` store `endOfFirstChunk`, computed in `init`
     (`[SA] Chunked.swift:30-47`); doc: "Complexity: O(*n*), because the start
     index is pre-computed" (`:428,448`).
   - `chunks(ofCount:)`: "Compute the start index upfront in order to make start
     index a O(1) lookup" (`Chunked.swift:573-580`); `startIndex` O(1) (`:595`).
   - `windows(ofCount:)` stores `endOfFirstWindow` (`Windows.swift:56-67`); "O(1)
     if the collection conforms to `RandomAccessCollection`, otherwise O(*k*)"
     (`:38-40`).
   - `compacted()` on a collection computes `startIndex` in `init` (O(*n*),
     `Compacted.swift:78-101,171-172`).
   - `split` (lazy collection form): "`startIndex` is computed at initialization,
     some or all of the time cost may be paid at initialization" (`[SA]
     Guides/Split.md:63,73-79`).
   - `joined(by:)`: the collection overloads exist "because the resulting
     collections need to precompute their start index to ensure O(1) access"
     (`[SA] Guides/Joined.md:42-44`).
   - `product`: "We require `Collection` conformance for `Base2`, since it needs to
     be iterated over multiple times. `Base1`, by contrast, is only iterated over a
     single time, so it can be a sequence" (`[SA] Guides/Product.md:36-39`), an
     explicit statement of the capability *needed*.

   swift-collections documented departures: `BitSet.count` O(*max*),
   `BitSet.startIndex` O(*min*), with `BitSet.Counted` for an O(1) count
   (`[SC] BitCollections/BitSet/BitSet+BidirectionalCollection.swift:132-145`).

8. **Size and finiteness.** Finite; `Container` (section G) makes O(1) `count` a
   hard requirement.

9. **Mutation axes.** `Deque`: MC + RRC. `OrderedSet`: RAC but not MC/RRC; it
   offers `swapAt`, `partition`, `sort`, `shuffle`, `reverse` and removals ad hoc
   because full MC/RRC "assume the ability to insert/update arbitrary elements"
   (`[SC] OrderedSet.swift:135-157`). `OrderedDictionary.Values`: MC.

10. **Element access.** By value through the standard subscripts.

11. **Slices.** Adaptors use base slices (`Base.SubSequence`) as elements (chunks,
    windows, split pieces); `OrderedSet.SubSequence` is its own RAC type.

12. **Laziness and ownership.** swift-algorithms adaptors are lazy views that own
    their base; the eager overloads return arrays.

13. **Safety.** Preconditions trap (for example `TreeSet` index validity,
    `Windows` "Windows size must be greater than zero", `Windows.swift:57`).

14. **Other axes.** `Deque` is a ring buffer (two contiguous segments); the protocols
    have no segment notion (the `Container` prototype does, section G).

15. **Conformance table.**

    | Library type or adaptor | Max level | Source |
    |---|---|---|
    | `chunked(by:)`, `chunked(on:)` | BC (if base BC), lazy | `[SA] Chunked.swift:50,117,163,191` |
    | `chunks(ofCount:)` | RAC (if base RAC), else C | `Chunked.swift:584,644-646` |
    | `evenlyChunked(in:)` | RAC (if base RAC) | `Chunked.swift:285,396,405` |
    | `windows(ofCount:)` | RAC (if base RAC) | `Windows.swift:70,342,359` |
    | `adjacentPairs()` | RAC (if base RAC) | `AdjacentPairs.swift:180,298,312` |
    | `product(_:_:)` | Seq; C if `Base1` C; RAC if both RAC | `Product.swift:29,96,460,476` |
    | `chain(_:_:)` | RAC (if both RAC) | `Chain.swift:30,57,276,292` |
    | `joined(by:)` (element or collection separator) | BC | `Joined.swift:148,210` |
    | `joined(by:)` (closure, lazy) | BC | `Joined.swift:258,320` |
    | `interspersed(with:)` | RAC (if base RAC) | `Intersperse.swift:84,269,283` |
    | `striding(by:)` | RAC (if base RAC) | `Stride.swift:142,274,283` |
    | `indexed()` | RAC (if base RAC) | `Indexed.swift:25,74,82` |
    | `cycled(times:)` | RAC (if base RAC); `cycled()` Seq | `Cycle.swift:24,74,152,161` |
    | `compacted()` | BC | `Compacted.swift:124` |
    | `reductions` (lazy) | C | `Reductions.swift:245,481` |
    | `split` (lazy) | C | `Split.swift:403` |
    | `combinations`, `permutations`, `uniquePermutations`, `uniqued` | Seq | `Combinations.swift:89`; `Permutations.swift:142,460`; `Unique.swift:29` |
    | `Deque` | RAC + MC + RRC | `[SC] DequeModule/Deque/Deque+Collection.swift:172,426,501` |
    | `OrderedSet` | RAC (not MC/RRC) | `[SC] OrderedCollections/OrderedSet/OrderedSet+RandomAccessCollection.swift:65` |
    | `OrderedDictionary` | **Seq only**; `.elements` RAC; `.values` RAC + MC | `OrderedDictionary+Sequence.swift:14`; `+Elements.swift:125`; `+Values.swift:128,297` |
    | `TreeSet`, `TreeDictionary` | C (BC deliberately disabled) | `[SC] HashTreeCollections/TreeSet/TreeSet+Collection.swift:109,345-349` |
    | `BitSet` | BC | `[SC] BitCollections/BitSet/BitSet+BidirectionalCollection.swift:123` |
    | `BitArray` | RAC + RRC | `BitArray+Collection.swift:21`; `+RangeReplaceableCollection.swift:18` |
    | `Heap` | **none** (not even `Sequence`); `unordered` gives an array | `[SC] HeapModule/Heap.swift:44-60,101` |
    | `BigString`, `Rope` (`_RopeModule`) | BC (+RRC for `BigString`) | `RopeModule/BigString/Conformances/BigString+BidirectionalCollection.swift:15`; `Rope/Conformances/Rope+Collection.swift:60` |
    | `SortedSet`, `SortedDictionary` (unstable trait) | BC | `SortedCollections/SortedSet/SortedSet+BidirectionalCollection.swift:16` |
    | `UniqueArray`, `RigidArray`, `UniqueDeque`, `RigidDeque`, `UniqueSet`, `RigidSet` (`BasicContainers`) | `Container` family (preview) | `[SC] ContainersPreview/Conformances/*.swift` |

16. **Pain points and debates.**
    - `OrderedDictionary` is not a `Collection` "to avoid ambiguity between
      key-based and indexing subscripts" (`[SC]
      OrderedCollections/OrderedDictionary/OrderedDictionary.swift:107-117`).
    - `Heap` is not a `Sequence` because its order "is unspecified and unstable"
      (`HeapModule/Heap.swift:44-50`): a semantic, not mechanical, reason to refuse
      a protocol, as with `TreeSet` and bidirectionality.
    - `OrderedSet` shows the missing permutable level (section B field 9).

17. **Terminology.** *Container* (swift-collections): storage-backed, borrow-capable
    collection (section G). *Rigid*/*Unique*: fixed-capacity/growable noncopyable
    containers.

---

## G. Current evolution: `Span`, noncopyable and nonescapable types, `Iterable`, `Container`

Status table (all statuses from the proposal headers at `[SE]` pin; dates from the
linked forum threads):

| Proposal | Topic | Status | Date |
|---|---|---|---|
| SE-0390 | Noncopyable structs and enums | Implemented (Swift 5.9) | accepted 2023-05-23 |
| SE-0427 | Noncopyable generics | Implemented (Swift 6.0) | accepted 2024-07-30 |
| SE-0437 | Noncopyable standard library primitives | Implemented (Swift 6.0) | accepted 2024-06-05 |
| SE-0446 | Nonescapable types | Implemented (Swift 6.2) | accepted with modifications 2024-10-21 |
| SE-0447 | `Span` and `RawSpan` | Implemented (Swift 6.2) | accepted 2024-10-21 |
| SE-0453 | `InlineArray` | Implemented (Swift 6.2) | accepted with modifications 2025-02-05 |
| SE-0456 | `span` properties on standard types | Implemented (Swift 6.2) | accepted 2025-02-05 |
| SE-0465 | Nonescapable stdlib primitives | Implemented (Swift 6.2) | accepted 2025-03-18 |
| SE-0467 | `MutableSpan`, `MutableRawSpan` | Implemented (Swift 6.2) | accepted 2025-03-27 |
| SE-0474 | Yielding accessors | **Accepted** (not marked implemented) | accepted 2025-06-03 |
| SE-0485 | `OutputSpan` | Implemented (Swift 6.2), standard-type extensions pending | accepted with modifications 2025-06-12 |
| SE-0499 | `~Copyable`/`~Escapable` in simple stdlib protocols | Implemented (Swift 6.4) | accepted with modifications 2025-12-18 |
| SE-0503 | Suppressed default conformances on associated types | Implemented (Swift 6.4) | review opened 2026-01-11 |
| SE-0507 | Borrow and mutate accessors | Implemented (Swift 6.4) | accepted 2026-03-10 |
| SE-0516 | `Iterable` (formerly `BorrowingSequence`) | Implemented (Swift 6.4) | pitch 2026-01-24 (`[F:84332]`); returned for revision 2026-04-07 (`[F:85846]`); second review 2026-06-04 (`[F:87106]`); accepted with modifications 2026-08-05 (`[F:88806]`) |
| SE-0519 | `Ref` and `MutableRef` first-class references | Implemented (Swift 6.4) | review opened 2026-03-04 |
| SE-0527 | `UniqueArray` | Implemented (Swift 6.4) | accepted with modifications 2026-06-10 |
| SE-0551 | `Span` over a single value | Implemented (Swift 6.5) | accepted 2026-10-07 |
| SE-0555 | `inout` overload of `BorrowingIteratorProtocol.skip(by:)` | **Accepted with modifications** | accepted 2026-10-31 |
| SE-0558 | Bulk updates for `MutableSpan` | **Accepted** | accepted with modifications 2026-11-20 |
| SE-0561 | Span access to `Optional` storage | **Active review** (Nov 2–13, 2026) | review opened 2026-11-03 |
| SE-0562 | Ownership for subscript parameters | Implemented (Swift 6.5) | accepted 2026-11-21 |
| `Container` family | Borrowing, position-based collection protocols | **Prototype only** in swift-collections behind `UnstableContainersPreview`; described as a future direction in SE-0516; no evolution proposal or forum pitch found with the searches listed at the top | swift-collections 1.4.0 announcement 2026-03-09 (`[F:85222]`) |

1. **Names and hierarchy.**
   - Standard library: `Iterable<Element, Failure>: ~Copyable, ~Escapable` and
     `BorrowingIteratorProtocol<Element, Failure>` (`[SW] BorrowingSequence.swift:15,175`).
     `Sequence` is **not** re-parented onto `Iterable`: "re-parenting at this time is
     not directly planned" (`[SE] 0516-borrowing-sequence.md`, "Modifying `Sequence`
     to extend `Iterable`").
   - Prototype (`[SC] ContainersPreview/Protocols/`): `Container: Iterable`,
     `BidirectionalContainer`, `RandomAccessContainer`, `MutableContainer`,
     `PermutableContainer`, `RangeReplaceableContainer`, `DynamicContainer`,
     `DrainableContainer`, plus `Producer` and `Drain` for consuming and
     generating iteration.

2. **Required operations.**
   - `Iterable`: `makeBorrowingIterator()` with `@_lifetime(borrow self)`,
     `underestimatedCount`, `_customContainsEquatableElement(_: borrowing Element)`.
   - `BorrowingIteratorProtocol`: `mutating func nextSpan(maxCount: Int)
     throws(Failure) -> Span<Element>` with `@_lifetime(&self)`, and
     `mutating func skip(by:) throws(Failure) -> Int` (SE-0516 Detailed design);
     SE-0555 adds an `inout Int` overload of `skip(by:)`.
   - `Container` (prototype): `startIndex`, `endIndex`, `count`, `isEmpty`,
     `index(after:)`, `index(_:offsetBy:)`, `formIndex(_:offsetBy:limitedBy:)`,
     `distance`, `nextSpan(after: inout Index)` and a variant with a maximum count,
     `makeBorrowingIterator(from:to:)`, `currentIndex(of:)`, and
     `subscript(index:) -> Element { borrow }` (`[SC]
     ContainersPreview/Protocols/Container/Container.swift:21-276`).
     `PermutableContainer` adds `swapAt` (`PermutableContainer.swift:17-21`);
     `RangeReplaceableContainer` adds `freeCapacity`, `replaceSubrange`, `insert`,
     `append` taking consumed elements or producers (`RangeReplaceableContainer.swift:28-68`).

3. **Positions.** `Iterable` has none. `Span` uses `Int` offsets with an `indices:
   Range<Int>` property (SE-0447). `Container.Index: Equatable, Comparable, Hashable`
   with constant-time `==` and hashing (`Container.swift:27-29`). A FIXME considers
   dropping `Comparable` "so that linked lists can conform", re-adding it in a
   refinement (`Container.swift:36-43`). SE-0516's draft of `Container` lists only
   `Index: Equatable, Hashable` (Future directions), so the proposal text and the
   prototype disagree on comparability.

4. **Traversal model.** Bulk, borrowing pull: each `nextSpan` returns a span of
   contiguous elements; the span's lifetime depends on the iterator, ending at the
   next mutating call (SE-0516, "Iterator and element lifetimes"). Single pass at
   the `Iterable` level; `Container` "can be traversed multiple times,
   nondestructively" (`Container.swift:16-19`). `for`-`in` uses borrowing iteration
   only when `Sequence` is not available: "`InlineArray` and the span types will be
   the only ones to use borrowing iteration" (SE-0516, "`for`-`in` loop desugaring").

5. **Direction.** `Iterable`: none. `BidirectionalContainer` adds `index(before:)`
   and `spanBoundary(before:)` (`BidirectionalContainer.swift:47-53`).

6. **Jumps and distance.** `Container.index(_:offsetBy:)` "Recommended to be
   O(`n`)"; `distance` "Recommended to be O(*d*)" (`Container.swift:232,270`);
   `RandomAccessContainer` re-declares them `@_nonoverride`
   (`RandomAccessContainer.swift:47-53`).

7. **Complexity requirements.** `Container` is stricter than `Collection`:
   `count` "O(1)" and its stepping default is compiled out because "count is
   required to be O(1)" (`Container.swift:58,347`); `endIndex` "Must be O(1) on all
   container types" (`:65`); subscript "O(1). This is a hard requirement" (`:201`);
   `startIndex`, `index(after:)` and the iterator factory "Recommended to be O(1);
   conforming types must clearly document deviations" (`:45,61,209`). *Analysis:*
   O(1) `count` and borrowed element storage exclude lazy filters and generated
   sequences from `Container`; they remain `Iterable` only.

8. **Size and finiteness.** `Iterable`: `underestimatedCount`, finiteness not
   specified. `Container`: exact O(1) `count`.

9. **Mutation axes.** `MutableSpan` (SE-0467) for in-place mutation of contiguous
   storage; `OutputSpan` (SE-0485) as an initialisation sink; prototype
   `MutableContainer`, `PermutableContainer`, `RangeReplaceableContainer`. SE-0516
   lists consuming, draining, mutating and generative iteration as future work
   (Future directions, "Other forms of iteration").

10. **Element access.** Borrowed: elements are reached through `Span<Element>` whose
    lifetime is tied to the iterator, so for noncopyable elements `first(where:)`
    cannot return an element and "Comparing elements across `Span` accesses" is
    impossible (SE-0516, "Iterator and element lifetimes"). `Container`'s
    subscript yields a borrow tied to the container (`borrow` accessor, SE-0507),
    which SE-0516 calls "a much broader lifetime than accesses via the `Iterable`
    protocol". SE-0519 adds first-class `Ref`/`MutableRef` values.

11. **Slices and subsequences.** A sub-span "_must_ have the same lifetime as the
    `Span` from which it originates", which is why `Span` cannot be a `Collection`
    (SE-0447). No slice type in `Container` at this pin.

12. **Laziness and ownership.** Spans and borrowing iterators are `~Escapable`;
    lifetimes are checked statically (`@_lifetime`). Lazy filtering exists for
    `Iterable` in the prototype (`[SC] ContainersPreview/Protocols/Iterable/Iterable+Filter.swift`).

13. **Safety.** `Span` subscripts are bounds-checked and trap; an unchecked
    subscript exists for known-valid indices (SE-0447). Exclusivity violations are
    compile-time errors or runtime traps (SE-0516, "Using borrowing iteration for
    all `for`-`in` loops").

14. **Other axes.** Segmentation becomes first class: `nextSpan(after:)` walks a
    container chunk by chunk (ring buffers yield two spans, SE-0516 "Span size").
    `maxCount` lets a consumer take only what it needs.

15. **Conformance table.** `Iterable`: `Span`, `MutableSpan`, `RawSpan`,
    `MutableRawSpan`, `InlineArray`, `UniqueArray` (SE-0516 "Standard Library
    adoption"; `InlineArray.swift:662`; `Span/Span.swift:1041`;
    `UniqueArray/UniqueArray.swift:205`). `Array`, `Dictionary` and other
    `Sequence` types are deferred "to a future proposal" (SE-0516, "Adapters for
    existing `Sequence` types"). `Container` (prototype): `Span`, `MutableSpan`,
    `InputSpan`, `OutputSpan`, `RigidArray`, `UniqueArray`, `RigidDeque`,
    `UniqueDeque`, `RigidSet`, `UniqueSet` (`[SC] ContainersPreview/Conformances/`).

16. **Pain points and debates.**
    - SE-0516 was returned for revision once and renamed (`BorrowingSequence` →
      `Iterable`); typed throws were added in the revision.
    - The lifetime of a yielded span depends on the iterator so that generated
      elements can be supported; this blocks returning borrows from
      `first(where:)`. The alternative (only directly stored elements) was rejected
      (SE-0516, "Only support sequences with direct storage").
    - Borrowing iteration was not made the default for all `for` loops because of
      extra copies for generated elements and changed semantics when an array is
      mutated during iteration (SE-0516, last alternative).
    - Earlier pitch: "Introduce `for borrow` and `for inout` to provide non-copying
      collection iteration" (`[F:62549]`, 2023-01-13; title and date verified,
      contents not read).

17. **Terminology.** *Iterable* (Swift, 2026) = borrowing, bulk, single-pass source;
    a false friend of Java `Iterable` (which is re-iterable) and of the Hylo
    specification's `Iterable` (`survey/hylo.md`). *Container* = storage-backed
    collection whose elements can be borrowed for the container's lifetime.
    *Span* = nonescapable contiguous view (C++ `std::span` but lifetime-checked).

---

## Surprises

1. `Set.startIndex` has no documented complexity, and `Dictionary.startIndex` is
   documented "amortized O(1)" while the implementation rescans the occupancy bitmap
   on every call with no cache.
2. `MutableCollection`'s source contains no index-invalidation rule, although
   `Collection` sends readers there for one.
3. `LazyPrefixWhileCollection` documents `endIndex` as the slow member, but
   `endIndex` is O(1); the cost is in `index(before: endIndex)`.
4. `String.UTF8View` has O(1) offset and distance for native strings but is only
   `BidirectionalCollection` and documents no complexity, so generic code cannot
   rely on the speed.
5. swift-collections refuses conformances for semantic reasons (`Heap` is not a
   `Sequence`, `TreeSet` is not bidirectional because order is meaningless), and
   `TreeSet` offers O(log n) jumps without being random access.
6. `InlineArray` and `Span` are deliberately not `Sequence` or `Collection`;
   Swift now has two iteration protocol families side by side.
7. String breadcrumbs are a lazily built cache published with atomic operations,
   inside a value type, which answers the Flux post's concern that caching needs a
   mutex.

## Disagreements between sources

1. `String.swift:247-249` (every view's `count` iterates) versus the UTF-8 and UTF-16
   view implementations (stored count; breadcrumbs).
2. `StringUTF16View.swift:914` (breadcrumb lookup O(log n)) versus `:955` (O(1)).
3. `PrefixWhile.swift:116-121` (endIndex slow) versus `:223-235` (endIndex O(1)).
4. `Map.swift:152` refers to `RandomAccessIndex`, a protocol that no longer exists.
5. `Sequence.underestimatedCount` "O(1)" versus the `Collection` default (= `count`,
   O(n) for non-random-access collections).
6. SE-0516's draft `Container` (`Index: Equatable, Hashable`) versus the
   swift-collections prototype (`Index: Equatable, Comparable, Hashable`).
7. `Dictionary.startIndex` "amortized O(1)" versus the uncached bitmap scan (an
   analysis, not a measurement).

## Questions that usage data could answer

1. How often is `index(_:offsetBy:)` or `distance(from:to:)` called on a `String`,
   `Substring` or string view, and how often with a constant offset (a sign of
   random-access intent on a bidirectional type)?
2. What share of generic functions constrained to `Collection` use only
   `makeIterator`/`for`-`in` (and so need only `Sequence`)? The same for
   `BidirectionalCollection` (uses `index(before:)` or `last`?) and
   `RandomAccessCollection` (uses offset or distance?).
3. How often is a `lazy.filter` result traversed more than once, or its
   `startIndex`, `first`, `isEmpty` or `count` used (the operations that pay the
   uncached scan)?
4. How often is `.reversed()` applied to a lazy filter, drop-while or prefix-while
   collection?
5. How often is `.count` called on a non-random-access collection (`String`,
   `Dictionary` views, lazy adaptors), and how often only to compare against zero?
6. How often are `Dictionary`/`Set` iterated by index (`startIndex`, `index(after:)`)
   rather than by `for`-`in`, and how often is `startIndex` read in a loop?
7. How often do indices cross between a `String` and its views, or between a
   collection and its slices (index obtained from one, used on the other)?
8. What share of `zip` and `enumerated()` results are indexed rather than iterated
   (would a collection conformance be used)?
9. How often do user types conform to `Collection` without `BidirectionalCollection`
   despite being able to step backwards, and how often do they implement `count`,
   `index(_:offsetBy:)` or `_custom*` hooks themselves?
10. How common are `withContiguousStorageIfAvailable` fast paths in third-party
    generic code, and are they being replaced by `span`?
11. After Swift 6.4, how many packages adopt `Iterable` or `Span`-based APIs, and for
    which element types (noncopyable or copyable)?
12. How often is `Sequence` (not `Collection`) iterated twice in the same function,
    a single-pass violation that is legal for collections but undefined for
    sequences?
