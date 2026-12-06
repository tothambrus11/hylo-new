# Shallow-tier protocol survey (workstream A)

> **Errata (from the independent re-check, `survey/verification.md` §0 and (a)).**
> - **R4, partly refuted.** Section 3 and surprise 1 say LINQ `Reverse` always buffers,
>   even for an `IList<T>`. Enumeration does copy to an array, but `ElementAt`, `First`
>   and `Last` on a reversed list index it directly without copying.
> - **C8.** The statement that D is the only surveyed protocol with fully separate read
>   and advance holds only within the shallow tier; C++ iterators, released Flux, EoP and
>   Swift collections also separate them.

Scope: D, Java, C#, Kotlin, Scala, Go, Haskell, Clojure, Elixir, Python, JavaScript, plus
short notes on OCaml and Ruby. A cross-language synthesis follows the per-language sections.
This is the shallow tier, so each section uses a reduced template with only fields 1, 3, 4, 5, 6,
7, 8, 9, 12 and 17 of the `CONVENTIONS.md` template. The fields left out (2, 10, 11, 13–16) are
deliberately not covered here; where a point from one of them was needed, it went into the
nearest field.

## Evidence status and sources

**Status convention.** Every claim was **verified** against the cited primary source, which was
fetched on 2026-12-06, unless the claim carries a **(secondary)** or **(unverified)** marker. Source
code is cited as `path:line` at the pinned commit below. Documentation is cited by URL and
section, at the version the site served on that date.

| Alias | Repository and pinned commit |
|---|---|
| `phobos` | github.com/dlang/phobos @ `af1f667017bb4f3fffa69a9579d8177d6145ac3d` |
| `jdk` | github.com/openjdk/jdk @ `9d2c436a7e20d3697c9c730ea6e4c890a9e8463b` |
| `linq` | github.com/dotnet/runtime @ `6d574553e558082e62acb45eec182efb57f44762`, dir `src/libraries/System.Linq/src/System/Linq/` |
| `scala` | github.com/scala/scala @ `439b08093ee14c3fd4a2e74f27089d230baedcbd`, dir `src/library/scala/collection/` |
| `go` | github.com/golang/go @ `0ef6ddc5c60e2bf2c5fdd01610d67263419df5aa` |
| `clj` | github.com/clojure/clojure @ `fa861c4ea728b99cdd8daee82de3ae7bb8dfea77` |
| `ex` | github.com/elixir-lang/elixir @ `e420b099a498e850bc45ae49657794df562d912c` |
| `ih` | github.com/tc39/proposal-iterator-helpers @ `302084745d800488f7bc964a88cd30ef81646251` |
| `tcp` | github.com/tc39/proposals @ `442c38c9d02aafadd1e2cb43416c777427adf121` |

Documentation versions as served on that date: Java SE 21 API; .NET API docs on learn.microsoft.com;
Kotlin docs and the stdlib API; Scala 2.13 overviews; Go package docs for go1.27.4; Hackage
`base-4.22.1.0` and `vector-0.13.2.0`; Elixir v1.20.5; Python 3.15.2; ECMA-262 draft (multipage
edition at tc39.es); Ruby 4.1 (docs.ruby-lang.org/en/master); OCaml manual "latest".

**Reproduction.** Pages were fetched with `curl` and converted to text by a stdlib HTML parser.
Raw sources were fetched from `raw.githubusercontent.com` and checked byte for byte against the
pinned commits. The scripts and the fetched copies are in the scratch directory
`/home/user/research-work/survey-shallow/` (`scripts/`, `data/`). They are not committed. One
GitHub discussion page was read through a fetch tool that summarises the page; it is marked where
cited.

---

## 1. D (Phobos ranges)

**F1. Names and hierarchy.** D uses compile-time predicates that are checked structurally (duck
typing), not nominal interfaces.

- The traversal ladder:
  - `isInputRange` requires `empty`, `front` and `popFront` (`phobos:std/range/primitives.d:124-180`).
  - `isForwardRange` adds `save` (`:976-1025`).
  - `isBidirectionalRange` adds `back` and `popBack` (`:1066-1094`).
  - `isRandomAccessRange` adds `opIndex` (`:1151-1188`).
- Orthogonal capability traits:
  - size and shape: `hasLength` (`:1650-1673`), `isInfinite` (`:1720-1740`), `hasSlicing` (`:1751-1789`);
  - element traits: `hasMobileElements` (moveFront, moveBack, moveAt; `:1318-1340`), `hasSwappableElements` (`:1522-1540`), `hasAssignableElements` (`:1560-1577`), `hasLvalueElements` (`:1594-1612`);
  - output: `isOutputRange!(R,E)`, which holds when `put(r, e)` compiles (`:933-945`).
- One irregularity: a random-access range is "a bidirectional range that also offers the primitive
  `opIndex`, OR an infinite forward range that offers `opIndex`". Either way it must offer `length`
  or be infinite (`:1151-1156`). So random access is not strictly above bidirectional in the
  ladder.
- Narrow strings (`char[]`, `wchar[]`) are deliberately excluded from random access and from
  `hasLength` because of auto-decoding: "These types are bidirectional ranges only"
  (`:1164-1168`, `:1661-1666`).
- The language hooks into the protocol in two ways. `foreach` over a struct uses `opApply`, a
  push protocol, if one exists; otherwise it uses the range primitives. `foreach_reverse` uses
  `back` and `popBack` (spec, <https://dlang.org/spec/statement.html>, sections "Foreach over
  Structs and Classes with opApply" and "... with Ranges").

**F3. Positions.** There is no position concept. Alexandrescu designed ranges explicitly to
replace iterator pairs. "Iterators Must Go" (BoostCon 2009) says: "begin/end are not an option. If
people squirrel away individual iterators, we're back to square one". The same talk answers the
design question of what `find` should return: "return the range starting with the found element"
(slides 26 and 31, <https://accu.org/content/conf2009/AndreiAlexandrescu_iterators-must-go.pdf>).
Consequences:

- **No single position.** "On Iteration", section "Weaknesses"
  (<https://www.informit.com/articles/article.aspx?p=1407357&seqNum=12>) concedes two things.
  First, Boost.MultiIndex-style designs that store iterators need one-element ranges instead,
  which "doubles the size of the index". Second, range `find` returns only the suffix, so "you get
  access to the portion after the found value, but not before". The proposed workaround is a lazy
  `Until` range.
- **Ranges used as positions plus an end.** `std.container` takes ranges where C++ would take
  iterators. `array.linearRemove(array[].find(2).take(1))` removes exactly the element found. The
  argument "must be obtained from the same container instance"
  (<https://dlang.org/phobos/std_container.html>, "Container primitives").
- **Three-iterator algorithms** such as `rotate` and `nth_element` become functions of two ranges,
  left and right, that need not even be adjacent (On Iteration, "Three-Legged Algorithms",
  `seqNum=11`).
- Invalidation: ranges "inherit" STL's unchecked invalidation rules ("Weaknesses"). `foreach`
  forbids resizing or reallocating the aggregate during iteration (spec, "Foreach Restrictions").

**F4. Traversal model.**

- Pull, with read and advance separated into three primitives. The documented rules (`:136-156`):
  `empty` and `front` are idempotent until `popFront`; `front` and `popFront` may be called only
  when `empty` is false. "Not conforming to these rules ... will result in undefined behavior".
- Multipass is expressed by `save`, not by copying. Saving "is not duplicating" the data
  (`:994-1011`). Alexandrescu gives two reasons for an explicit `save`. In reference-semantics
  languages a copy is an alias. In value-semantics languages, copying to pass an argument and
  copying to take a snapshot are syntactically identical (On Iteration, "A Fresh Approach to
  Iteration", `seqNum=7`).
- **Known problems** (Jonathan M Davis, "Proposed Changes to the Range API for Phobos v3", May
  2024, <https://lists.puremagic.com/pipermail/digitalmars-d/2024-May/340682.html>):
  - Problem 2: "Requiring save for forward ranges has been a source of bugs. Most forward ranges
    do not require it, so it is routinely forgotten".
  - Problem 3: the copy and assignment semantics of ranges are undefined.
  - Problem 4: `init` may be invalid.
  - Problem 6: transient fronts.
  - Problem 9: "a const range is not a range".
- **The proposed fix:**
  - copying a forward range must be equivalent to `save`;
  - basic input ranges become non-copyable (move-only);
  - transient fronts are explicitly disallowed;
  - a head/tail functional API was floated as an alternative for tail-const.

  This is a proposal, not shipped behaviour.
- **Transient front.** `File.byLine` documents: "Each front will not persist after popFront is
  called, so the caller must copy its contents" (<https://dlang.org/phobos/std_stdio.html>,
  `byLine`). Today this is a lending element that nothing in the type system tracks.
- `foreach` lowers to `for (auto __r = range; !__r.empty; __r.popFront()) { auto e = __r.front; ... }`
  (spec), so the loop iterates a copy of the range. For reference-type ranges that copy consumes
  the original.

**F5. Direction.** Bidirectional means double-ended consumption: `back` and `popBack` shrink the
range from the right, and `foreach_reverse`'s `popBack` must "move the right edge of the range left
by one" (spec). Nothing moves backward. `retro` swaps front and back, and
`retro(retro(r))` returns `r` ("Iterators Must Go", slide 35). Reversal requires bidirectional,
which requires forward (`save`). So D has no reversible single-pass range. Contrast Flux's proposed
`reverse_iterable` (seed digest).

**F6. Jumps.** Jumps are expressed as `opIndex(n)` and slicing `r[i..j]`; no separate distance
operation exists, because `length` plays that role for sized ranges. `popFrontN`
"completes in O(1) steps for ranges that support slicing and have length. Completes in O(n) time
for all other ranges" (`:1985-1990`). `walkLength` is O(n) unless `hasLength` holds
(`:1868-1885`).

**F7. Complexity.** "Phobos code assumes that the primitives `r.front` and `r.empty` are O(1)
time complexity wise or 'cheap'" (`:158-161`). Random access is "constant-time indexed access"
(On Iteration, `seqNum=7`), but the trait doc itself does not state a complexity
(`:1151-1162`). Container primitives come with complexity contracts: `c.remove(r)` is
"nr * log nc" and `c.linearRemove(r)` is "nc" (std.container table). No caches are documented at
the protocol level; caching behaviour of `filter` was not checked in this tier.

**F8. Size and finiteness.** `hasLength` is optional and needs `size_t`. Alexandrescu argues that
length is not tied to a category: a circular buffer has O(1) indexing but no meaningful `length`,
and "100 random numbers" is an input range that has one (On Iteration, "Optional Range
Capabilities", `seqNum=9`). Infinity is static: an `enum bool empty = false` member makes
`isInfinite` true (`:1720-1740`). `walkLength` rejects infinite ranges unless an `upTo` bound is
given (`:1882-1887`).

**F9. Mutation axes.**

- Element-level mutation has four separate traits: assignable, swappable, lvalue and mobile
  (`:1318-1612`).
- Structural change happens only through container methods that take ranges (std.container).
- Sinks are output ranges, recognised by `put` (`:933-945`). Alexandrescu notes that a one-pass
  range can also serve as a writable target through its element access category `Ref<T>` (On
  Iteration, `seqNum=7`).

**F12. Laziness and ownership.** The higher-order ranges in `std.range` and `std.algorithm` are
lazy views (not re-verified for each adaptor in this tier). Ranges borrow from containers.
`const` ranges cannot be iterated (Phobos v3 proposal, problem 9).

**F17. Terminology.**

- "Range" is the iteration primitive, a struct that holds two positions in effect. Unrelated to
  C#'s `Range` value or Python's `range`.
- "Forward range" means saveable (multipass), not a direction.
- "Double-ended" is the article's word; Phobos says "bidirectional".
- "Retro" is reverse.
- "Front" and "back" are ends, not positions.
- False friend inside D itself: the `std.container` table still says `stableRemove` "guarantees
  iterators are not invalidated", although D has no iterators (std.container,
  "Container primitives").

---

## 2. Java

**F1. Names and hierarchy.**

- `Iterable` → `Collection` → (`List`, `Set`, `Queue`/`Deque`); `SequencedCollection` sits between
  `Collection` and `List`/`Deque`/`SortedSet` (since 21; it lists the known subinterfaces
  <https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/SequencedCollection.html>).
- Cursors: `Iterator` and `ListIterator extends Iterator`.
- `Spliterator` (with `OfInt`, `OfLong`, `OfDouble`) supports splittable traversal; `Stream` is
  the pipeline layer.
- `RandomAccess` is a marker interface
  (<https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/RandomAccess.html>).

**F3. Positions.**

- A plain `Iterator` has no position.
- `ListIterator` "has no current element; its cursor position always lies between" elements. A
  list of length n has n+1 cursor positions. `nextIndex()` and `previousIndex()` expose the
  position as an `int` (`ListIterator.html`, class doc and `nextIndex`).
- `remove()` and `set()` act on "the last element returned", not on the cursor.
- Indices of `List` are the only comparable positions.

**F4. Traversal model.**

- `Iterator` is pull: `hasNext()` tests, and `next()` fuses read with advance (`Iterator.html`).
- `Spliterator.tryAdvance(Consumer)` fuses test, read and advance, and delivers the element by
  callback. `forEachRemaining` is bulk push. The API note gives the reason: the protocol is
  "designed to impose smaller per-element overhead than Iterator, and to avoid the inherent race
  involved in having separate methods for hasNext() and next()" (`Spliterator.html`, class doc,
  API note). The default `forEachRemaining` "repeatedly invokes tryAdvance ... It should be
  overridden whenever possible".
- Single pass: "each Spliterator is useful for only a single bulk computation".
- Multipass comes from calling `iterator()` or `spliterator()` on the `Iterable` again; no cursor
  can be copied.
- `Stream` is single-use: "A stream should be operated on ... only once"; implementations "may
  throw IllegalStateException" on reuse (`Stream.html`, class doc). The package summary calls
  streams "Consumable" (`java/util/stream/package-summary.html`, "Streams differ from
  collections").

**F5. Direction.** Two forms:

- `ListIterator` moves its cursor backward (`previous`).
- `SequencedCollection.reversed()` gives "a reverse-ordered view", inverting first and last,
  successor and predecessor, and every order-sensitive method (`SequencedCollection.html`,
  `reversed`).

Neither form gives reversal without multipass.

**F6. Jumps.** Only `List.get(int)`. `RandomAccess` signals "fast (generally constant time)
random access" (`RandomAccess.html`).

**F7. Complexity.**

- The `RandomAccess` doc defines fast access operationally: a list should implement the marker
  if the indexed loop `for (i...) list.get(i)` "runs faster than" the iterator loop. It concedes
  that the distinction "is often fuzzy".
- Generic algorithms are told to test `instanceof RandomAccess`. `java.util.Collections` does so
  combined with size thresholds, e.g.
  `if (list instanceof RandomAccess || list.size()<BINARYSEARCH_THRESHOLD)` with threshold 5000
  (`jdk:src/java.base/share/classes/java/util/Collections.java:108-115,217,387,486,554,805`).
- `Spliterator.trySplit`: "An ideal trySplit method efficiently (without traversal) divides its
  elements exactly in half" (`Spliterator.html`, `trySplit`).

**F8. Size and finiteness.**

- `Collection.size()` is exact.
- `Spliterator.estimateSize()` returns an estimate, or `Long.MAX_VALUE` "if infinite, unknown, or
  too expensive to compute".
- Characteristic `SIZED` makes the pre-traversal estimate exact. `SUBSIZED` makes all splits
  `SIZED`. A balanced tree may be `SIZED` but not `SUBSIZED`.
- `getExactSizeIfKnown()` returns -1 otherwise (`Spliterator.html`, field and method details).
- Streams are "Possibly unbounded"; short-circuiting operations let infinite streams terminate
  (package summary).

**F9. Mutation axes.**

- `Iterator.remove` and `ListIterator.set`/`add` are optional operations.
- `Collection` mutators may throw `UnsupportedOperationException`, and "An unmodifiable
  collection is not necessarily immutable" (`Collection.html`, class doc).
- Spliterator characteristics describe the source's mutability rather than the protocol's:
  `IMMUTABLE` (no structural modification possible) and `CONCURRENT` (safe concurrent
  modification). A non-`IMMUTABLE`, non-`CONCURRENT` spliterator should document its binding
  policy (late-binding or not) and its fail-fast policy (`Spliterator.html`, class doc).

**Spliterator characteristics**, as defined (`Spliterator.html#ORDERED` and the following
fields):

- `ORDERED`: an encounter order exists. `trySplit` must split off "a strict prefix",
  `tryAdvance` steps in prefix order, and `forEachRemaining` acts in encounter order. Lists are
  ordered by ascending index; `HashSet` has no order.
- `DISTINCT`: `!x.equals(y)` for every pair of elements.
- `SORTED`: "encounter order follows a defined sort order". `getComparator()` returns it. SORTED
  implies ORDERED.
- `SIZED`: exact size; `SUBSIZED`: all children are SIZED.
- `NONNULL`: no element is null.
- `IMMUTABLE` and `CONCURRENT`: a top-level spliterator should report neither "both CONCURRENT and
  SIZED" nor "both CONCURRENT and IMMUTABLE".

**F12. Laziness and ownership.**

- Intermediate stream operations "are always lazy". Traversal starts at the terminal operation.
- Terminal operations are eager except `iterator()` and `spliterator()`, which are "an 'escape
  hatch'" (package summary, "Stream operations and pipelines").
- Behavioural parameters must be non-interfering.
- Spliterators "are not expected to be thread-safe"; parallel algorithms rely on serial thread
  confinement (`Spliterator.html`).

**F17. Terminology.**

- "Stream" here means a single-use lazy pipeline. In Elixir it is a re-enumerable lazy recipe; in
  Haskell fusion it is a step function.
- "Iterator" means a cursor with removal; it replaced `Enumeration`.
- "Encounter order" is Java's word for "has a defined order".
- "View collection" means a live window.
- "Unmodifiable" is not "immutable".
- "Sequenced" means double-ended plus a defined order; it says nothing about indexing.

---

## 3. C# / .NET

**F1. Names and hierarchy.**

- `IEnumerable<T>` → `ICollection<T>` → `IList<T>`, the mutable line.
- `IEnumerable<T>` → `IReadOnlyCollection<T>` → `IReadOnlyList<T>`, the read-only line, which is
  covariant (`out T`).
- `IList<T>` is declared as `IList<T> : ICollection<T>, IEnumerable<T>`. It does **not** extend
  `IReadOnlyList<T>`; the two lines are separate (API pages for
  [`IList<T>`](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.ilist-1)
  and
  [`IReadOnlyList<T>`](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.ireadonlylist-1),
  declarations).
- `IEnumerable<T>` now has a variant declared `where T : allows ref struct` (API page,
  declaration).
- Contiguous memory has separate types: `Span<T>`/`ReadOnlySpan<T>` (a `ref struct`) and
  `Memory<T>`.
- Async: `IAsyncEnumerable<T>`, with `GetAsyncEnumerator(CancellationToken)`.

**F3. Positions.** Enumerators have no position. Lists use `int` indices. `System.Index` is a
value meaning "from the start" or "from the end" (`^n`). `System.Range` is a pair of `Index`
values (`a..b`). A type is "countable if it has a property named Length or Count with an
accessible getter and a return type of int", and it gets implicit `Index`/`Range` support from that
(<https://learn.microsoft.com/en-us/dotnet/csharp/tutorials/ranges-indexes>, "Type support for
indices and ranges"). The C# 8 ranges proposal page returned 404 on the fetch date.

**F4. Traversal model.**

- Pull. `MoveNext()` fuses test with advance. `Current` reads, separately and repeatably:
  "Current returns the same object until MoveNext is called".
- The enumerator starts "before the first element", where `Current` "is undefined".
- `Reset` "is provided for COM interoperability ... the implementer can simply throw a
  NotSupportedException" ([`IEnumerator<T>` remarks](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.ienumerator-1)).
- Multipass is by convention only: call `GetEnumerator()` again. Nothing in the type says whether
  that re-enumerates, re-executes or fails.
- Async: pull with `MoveNextAsync` returning `ValueTask<bool>` (API page signatures).

**F5. Direction.** None in the protocol. LINQ `Reverse` always buffers: on the first `MoveNext`
the `ReverseIterator` does `TSource[] buffer = _source.ToArray();`, even for an `IList<T>`
(`linq:Reverse.cs:17-30,85-93`).

**F6. Jumps.** `IList<T>`/`IReadOnlyList<T>` indexers. No complexity is stated for them in the API
docs: a search of those pages for "O(1)", "constant" or "complexity" found nothing. The range
operator's complexity depends on the type: on arrays and strings "the result is a copy ... O(N)",
while on `Span<T>`/`Memory<T>` there is "no copy and the operation is O(1)" (ranges tutorial,
"Important" box).

**F7. Complexity, and runtime tests to recover it.** LINQ is defined on `IEnumerable<T>` and
recovers capabilities by runtime type tests:

- `Count()` tests `is ICollection<TSource>`, then the internal `Iterator<TSource>` with
  `GetCount(onlyIfCheap: false)`, then the non-generic `ICollection`; otherwise it enumerates
  (`linq:Count.cs:11-43`).
- `TryGetNonEnumeratedCount` runs the same tests with `onlyIfCheap: true`. The doc: "performs a
  series of type tests ... typically a constant-time operation, but ultimately this depends on
  the complexity characteristics of the underlying collection" (`linq:Count.cs:83-133`;
  [API page, Remarks](https://learn.microsoft.com/en-us/dotnet/api/system.linq.enumerable.trygetnonenumeratedcount)).
- `ElementAt` and `Last` test `is IList<TSource>` and the internal `Iterator<TSource>`
  (`linq:ElementAt.cs:19,26`; `linq:Last.cs:72,78`).
- None of these tests checks `IReadOnlyCollection<T>` or `IReadOnlyList<T>`. A type that
  implements only the read-only interfaces therefore gets O(n) `Count()` and `ElementAt()`.
  (This follows from the code; no benchmark was run.)
- `TryGetSpan` tests exact types with `source.GetType() == typeof(TSource[])` and
  `== typeof(List<TSource>)`, "rather than `is` to avoid cast helpers ... we could end up missing
  some rare cases" (`linq:Enumerable.cs:44-69`).
- LINQ's own operators return internal `Iterator<T>` subclasses that carry size and index
  knowledge through pipelines (`linq:Skip.cs:26-36`). Pipelines of LINQ operators are thereby a
  hidden refinement hierarchy.

**F8. Size and finiteness.** `ICollection<T>.Count` and `IReadOnlyCollection<T>.Count` are exact.
Finiteness is not expressed anywhere.

**F9. Mutation axes.** `ICollection<T>` (Add, Remove) and `IList<T>` (indexer set, Insert,
RemoveAt) carry mutation; `IReadOnly*` does not. "If changes are made to the collection ... the
behavior of the enumerator is undefined" (`IEnumerator<T>` remarks). No sink protocol was found
beyond `ICollection<T>.Add`.

**F12. Laziness and ownership.**

- LINQ to Objects operators run in one of three modes: "immediate", "deferred streaming" or
  "deferred nonstreaming". Sorting and grouping must "read all the source data".
- A deferred query re-executes on each enumeration: "you can execute it repeatedly to retrieve
  updated data"
  (<https://learn.microsoft.com/en-us/dotnet/csharp/linq/get-started/introduction-to-linq-queries>,
  sections "Immediate", "Deferred", "Classification table").
- `Span<T>` "is a ref struct that is allocated on the stack". It is "unsuitable" for async code;
  `Memory<T>` is the heap-storable counterpart
  ([`Span<T>` remarks](https://learn.microsoft.com/en-us/dotnet/api/system.span-1)). Ownership
  rules for `Memory<T>` are written as conventions, "Rule #1" to "Rule #10"
  (<https://learn.microsoft.com/en-us/dotnet/standard/memory-and-spans/memory-t-usage-guidelines>).
- Enumeration "is intrinsically not a thread-safe procedure" (`IEnumerator<T>` remarks).

**F17. Terminology.**

- "Enumerable" and "enumerator" are the pull source and the pull cursor. Elixir's `Enumerable`
  is a push reduce protocol instead.
- `Range` is a pair of indices, not something one can iterate. In D, "range" is the iteration
  primitive.
- `ICollection<T>` is mutable. Java's `Collection` has optional mutation; Kotlin's `Collection`
  is read-only.
- "Deferred" means lazy and re-executed. Scala `View` and Kotlin `Sequence` are close, but Scala
  `LazyList` memoises.

---

## 4. Kotlin

**F1. Names and hierarchy.** `Iterable<T>` → `Collection<T>` → `List<T>`/`Set<T>`. Each read-only
interface has a mutable sibling (`MutableList` and so on). `Map` does not extend `Collection`
(<https://kotlinlang.org/docs/collections-overview.html>, "Read-only and mutable collections").
`Sequence<T>` is separate from `Iterable<T>`, although its interface also consists of a single
`iterator()`. Cursors: `Iterator`, `ListIterator` and `MutableIterator`
(<https://kotlinlang.org/docs/iterators.html>). `RandomAccess` is a "Marker interface indicating
that the List implementation supports fast indexed access"; on the JVM it is
`typealias RandomAccess = java.util.RandomAccess`
(<https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.collections/-random-access/>).

**F3. Positions.** List indices. `ListIterator` exposes `nextIndex()` and `previousIndex()`
(iterators doc).

**F4. Traversal model.**

- Pull, Java-style `hasNext()`/`next()`. An iterator cannot "be reset to any previous position"
  (iterators doc).
- The `sequence { yield(...) }` builder suspends "until the next element is requested by the
  consumer" (<https://kotlinlang.org/docs/sequences.html>, "From chunks"). Producer code is
  written in push style and consumed pull.
- Multipass: "Sequences can be iterated multiple times; however, some sequence implementations
  might constrain themselves to be iterated only once" (sequences doc; also the `Sequence` API
  page).
- `constrainOnce()` makes a second iteration throw `IllegalStateException`
  (<https://kotlinlang.org/api/core/kotlin-stdlib/kotlin.sequences/constrain-once.html>).
- Unlike Java `Stream`, single-use is therefore the exception and must be documented.

**F5. Direction.** `ListIterator.hasPrevious()`/`previous()`; it "can still be used after it
reaches the last element" (iterators doc).

**F6. Jumps.** Only `List.get`; there is no distance operation.

**F7. Complexity.** Not stated in the documents read. The `RandomAccess` marker exists, but whether
stdlib functions test it was **not checked**.

**F8. Size and finiteness.** `Collection.size` is exact. Sequences may be infinite:
`generateSequence(1) { it + 2 }` is infinite, and `count()` on it does not terminate (sequences
doc).

**F9. Mutation axes.** The read-only versus mutable interface split, plus
`MutableIterator.remove()`. "Read-only" is not "immutable": "an immutable collection doesn't allow
you to change its elements after creation" (collections overview).

**F12. Laziness and ownership.** Iterable processing "is executed eagerly: each processing step
completes and returns its result – an intermediate collection". Sequence processing is lazy and
goes element by element, but "the lazy nature of sequences adds some overhead which may be
significant when processing smaller collections" (sequences doc, introduction). Operations are
classed as stateless, stateful, intermediate or terminal. Sequences do not memoise
(**unverified**: the docs read do not discuss memoisation either way).

**F17. Terminology.**

- `Sequence` is a lazy, usually re-iterable producer. It is not Swift's single-pass `Sequence`,
  not Scala's indexed `Seq`, and not Python's random-access `Sequence`.
- "Read-only" means a view without mutators, not immutability.

---

## 5. Scala (2.13+ collections)

**F1. Names and hierarchy.**

- `IterableOnce` → `Iterable` → `Seq` → (`IndexedSeq` | `LinearSeq`).
- `Iterator extends IterableOnce`; `View extends Iterable`; `LazyList` is a `LinearSeq`
  (immutable).
- `IterableOnce` is deliberately minimal and does not extend `IterableOnceOps`, so that "third-party
  extension like Scala parallel collections" can integrate at that level
  (`scala:IterableOnce.scala:26-47`).
- `IndexedSeq` is the "Base trait for indexed sequences that have efficient `apply` and `length`"
  (`scala:IndexedSeq.scala:21`). `LinearSeq` is the "Base trait for linearly accessed sequences
  that have efficient `head` and `tail`" (`scala:LinearSeq.scala:18-22`).
- `Stepper` is a separate interface with primitive specialisations
  (`scala:Stepper.scala:21-40`).

**F3. Positions.** `Seq` indices. A `LinearSeq` value is in effect a persistent cursor: its `tail`
is again a sequence. `Iterator.duplicate` gives two iterators that "are considered equal if they
are positioned at the same element" (`scala:Iterator.scala:857-868`). This is a rare documented
position-like equality on iterators.

**F4. Traversal model.**

- Pull: `hasNext`/`next`. `hasNext` "may cause mutation" (`scala:Iterator.scala:33-36`).
- Most iterator methods consume the receiver: "After calling this method, one should discard the
  iterator it was called on. Using it is undefined" (`scala:Iterator.scala:55-71`).
- `IterableOnce.iterator` returns the object itself when it is an `Iterator`. When it is an
  `Iterable` it "always returns a new" iterator, which is how multipass is expressed
  (`scala:IterableOnce.scala:49-55`).
- `Stepper` has `hasStep`/`nextStep()`, `trySplit()`, `estimateSize` and `characteristics`. These
  mirror Spliterator; the stated reason for a separate type is unboxed `Int`/`Long`/`Double`
  variants (`scala:Stepper.scala:21-90`).

**F5. Direction.** `reverseIterator` and `reverse` are `SeqOps` members (`scala:Seq.scala:225,235`).
No bidirectional cursor exists.

**F6. Jumps.** `apply(i)`; efficient only on `IndexedSeq` by contract.

**F7. Complexity.** Complexity is documented as a table per concrete type, not per trait
(<https://docs.scala-lang.org/overviews/collections-2.13/performance-characteristics.html>):

- Codes: C (constant), eC ("effectively constant ... might depend on some assumptions such as
  maximum length of a vector or distribution of hash keys"), aC (amortized), Log, L (linear).
- Examples: `List` has `apply` L; `Vector` is eC for head, tail, apply, update, prepend and
  append; `LazyList` has `apply` L; `ArraySeq` has `apply` C.

Runtime type tests recover speed inside the library:

- `foldLeft` matches `case seq: IndexedSeq[A] => foldl(seq, 0, z, op)` (`scala:IterableOnce.scala:732-733`);
- search uses `case xs: IndexedSeq[B] if sized && ... => kmpIndexed(xs)` (`scala:Seq.scala:1224`);
- `LinearSeq.lengthCompare` matches `case that: LinearSeq[_]` (`scala:LinearSeq.scala:104`).

`Stepper.EfficientSplit` is a marker: "can call `trySplit` with at worst O(log N) time and space
complexity, and ... the division is likely to be reasonably even" (`scala:Stepper.scala:92-97`).

**F8. Size and finiteness.** `knownSize` gives "The number of elements in this $coll, if it can be
cheaply computed, -1 otherwise" (`scala:IterableOnce.scala:88-91`). `IndexedSeq` overrides it with
`length` (`scala:IndexedSeq.scala:123`). `LazyList` "may be infinite", and `count`, `sum` and
similar then do not terminate (`scala:immutable/LazyList.scala:26-60`).

**F9. Mutation axes.** Parallel `immutable` and `mutable` hierarchies; the performance table lists
`ArrayBuffer`, `ListBuffer` and others. Not examined further here.

**F12. Laziness and ownership.**

- `View`s "are collections whose transformation operations are non strict ... evaluated only
  when the view is effectively traversed" (`scala:View.scala:19-21`). They re-evaluate on each
  traversal (**unverified**: inferred from the doc wording, not tested).
- `LazyList` elements "are memoized; that is, the value of each element is computed at most
  once". `#::` is lazy, but "`++`, or `concat`, is 'eager' or 'strict' in its parameter and
  should not be used to compose `LazyList`s" (`scala:immutable/LazyList.scala:26-55`).

**F17. Terminology.**

- `Seq` means ordered with `apply`, not necessarily indexed-fast.
- `IterableOnce` corresponds to D's input range or Java's `Iterator`.
- `Iterable` is the re-iterable collection.
- `View` is lazy without memo; `LazyList` is lazy with memo.
- `Stepper` corresponds to `Spliterator`.

---

## 6. Go (range-over-func, Go 1.23+)

**F1. Names and hierarchy.** `iter.Seq[V]` is `func(yield func(V) bool)`, and `iter.Seq2[K,V]` is
the same with two values. There is no hierarchy. `iter.Pull`/`Pull2` convert to pull form
(`go:src/iter/iter.go:11-31,239-260`). The `iter` package exports only `Seq`, `Seq2`, `Pull` and
`Pull2`; there are no map or filter adaptors (go1.27.4 package index, <https://pkg.go.dev/iter>).
The `slices` package adds `All`, `Values`, `Backward`, `Chunk`, `Collect`, `AppendSeq`, `Sorted`
and `SortedFunc`; `maps` adds `All`, `Keys`, `Values`, `Collect` and `Insert`
(<https://pkg.go.dev/slices>, <https://pkg.go.dev/maps>, indexes).

**F3. Positions.** None in the protocol. For mutation during iteration the docs recommend defining
"a position type with the extra operations and then provide an iterator over positions". Such a
`Pos` "is only valid during the yield call it is passed to" (`go:src/iter/iter.go:175-205`). That
is a position that lends itself to the loop body for the duration of one call.

**F4. Traversal model.**

- Push with early exit. "An iterator is a function that passes successive elements of a sequence
  to a callback function, conventionally named yield. The function stops either when the
  sequence is finished or when yield returns false". "Yield panics if called after it returns
  false" (`go:src/iter/iter.go:11-31`).
- The language spec says that `range` over a function calls it "with a new, synthesized yield
  function". `break` makes `yield` return false (<https://go.dev/ref/spec#For_range>).
- Multipass is the convention: "Calling the iterator again walks the sequence again". "Single-use
  iterators" must say so in their doc comments (`go:src/iter/iter.go:99-117`).
- `Pull` returns `next` and `stop`, and callers must call `stop` if they quit early
  (`:119-161`). `Pull` is implemented with runtime coroutines (`newcoro`, `coroswitch` linknames,
  `:228-236`).

**Why push.** The `Pull` doc and the GopherCon blog post say that cleanup is the push iterator's
job "when the yield function returns false"; `defer` in the iterator handles it (Ian Lance Taylor,
"Range Over Function Types", <https://go.dev/blog/range-functions>, sections "Standard (push)
iterators" and "Pull iterators"). The wiki gives motivations:

- generic containers should work with `range`;
- functions that return whole slices (`strings.Split`, `regexp.FindAll`) need a scalable
  alternative.

On one stack versus coroutines, the wiki says: "Running the iterator in a separate coroutine or
goroutine is more expensive and harder to debug than having everything on one stack"
(<https://go.dev/wiki/RangefuncExperiment>, sections "Can you provide more motivation..." and
"Why are the semantics not exactly like...").

The original design discussion (<https://github.com/golang/go/discussions/56413>) gives the core
argument. Status: read through a summarising fetch tool, so the quotes below should be re-checked
against the page. It states that "Push functions are easier to write and somewhat more powerful
to invoke, because they can store state on the stack and can automatically clean up when the
traversal is over", and that a direct pull implementation "would need to maintain its own
explicit stack". It concluded that "range loops should support functions of both types". **Go 1.23
shipped only the push form in `range`**; pull is available only through `iter.Pull` (spec table
lists only `func(yield ...) ` forms). The GitHub REST API was blocked, and the proposal issue
#61405 was not read.

**F5. Direction.** Separate functions per direction: `slices.Backward` and the doc convention of a
`Backward()` method (`go:src/iter/iter.go:85-92`).

**F6–F8. Jumps, complexity, size.** Not part of the protocol. Indexing, `len` and complexity live
on concrete built-in types: slices, maps, strings. Map iteration order "is not specified"
(spec, For range).

**F9. Mutation axes.** "Iterators provide only the values of the sequence, not any direct way to
modify it" (`go:src/iter/iter.go:177-178`). See F3 for the position pattern. The sink functions
are `slices.Collect`, `slices.AppendSeq` and `maps.Insert`.

**F12. Laziness and ownership.** Iterators are lazy by construction. `Pull`'s `next` and `stop`
must not be called "from multiple goroutines simultaneously" (`go:src/iter/iter.go:256-257`).

**F17. Terminology.**

- "Iterator" is the push function itself, not a cursor object.
- `Seq` (pronounced "seek") is not Kotlin's `Sequence` or Scala's `Seq`.
- A "pull iterator" is the Java/Python-style iterator.
- `yield` is the callback, not a generator keyword.

---

## 7. Haskell

**F1. Names and hierarchy.** `Foldable t` has `foldMap | foldr` as its minimal definition, plus
overridable members `length`, `null`, `elem`, `toList` and others
(<https://hackage.haskell.org/package/base-4.22.1.0/docs/Data-Foldable.html>, class
`Foldable`). `class (Functor t, Foldable t) => Traversable t` has `traverse | sequenceA` as its
minimal definition (`Data-Traversable.html`). `IsList l` with `fromList`, `fromListN`, `toList`
and an associated `Item` is "intended to be used in conjunction with the OverloadedLists
extension" (`GHC-IsList.html`).

**F3. Positions.** None in `Foldable`. Lists are traversed structurally (pattern matching on
`(:)`). `(!!)` is a partial index (`Data-List.html`).

**F4. Traversal model.**

- `Foldable` is internal iteration (push).
- Lists are lazy cons cells that the consumer pulls by forcing. A list is a persistent value, so
  multipass is free, at the cost of retention.
- `Foldable` doc: "Strict left-associative folds are a good fit for space-efficient reduction,
  while lazy right-associative folds are a good fit for corecursive iteration, or for folds that
  short-circuit" (Data.Foldable, class doc). Early exit comes from laziness, not from a protocol
  flag.
- Fusion streams in `vector` are pull: `data Stream m a = Stream (s -> m (Step s a)) s`, with
  `Step = Yield a s | Skip s | Done`
  (<https://hackage.haskell.org/package/vector-0.13.2.0/docs/Data-Vector-Fusion-Stream-Monadic.html>).
  That is a state and a step function with read and advance fused. The `Skip` step lets `filter`
  produce a step without looping (**unverified** as a stated rationale; from memory of the
  paper).

**F5. Direction.** `reverse` is O(n), "xs must be finite" (`Data-List.html`, `reverse`). Not a
protocol capability.

**F6–F7. Jumps and complexity.**

- Lists "are singly linked, which makes them unsuited for operations that require O(1) access.
  Instead, they are intended to be traversed" (`Data-List.html`, `data List`).
- Capabilities are recovered by overriding class methods, not by refinement. `length` should be
  overridden by instances that can count "faster than via element-by-element counting"
  (Data.Foldable, `length`).
- The limit of method overriding: `elem` carries only an `Eq` constraint, so it "generally takes
  O(n) time, even for ordered structures like Set" (Data.Foldable, section "Generally linear-time
  elem"). A sorted capability cannot be expressed through `Foldable`.

**F8. Size and finiteness.** Infinite lists are ordinary. `Foldable.length` is for "a finite
structure". `vector` bundles carry a size hint `data Size = Exact !Int | Max !Int | Unknown`
(`Data-Vector-Fusion-Bundle-Size.html`).

**F9. Mutation axes.** Persistent data structures. `Traversable` covers "data structures that can
be transformed to structures of the same shape by performing an Applicative ... action on each
element" (Data.Traversable, class doc): shape-preserving rebuild instead of in-place mutation.

**F12. Laziness, ownership and fusion.**

- **Stream fusion.** Coutts, Leshchinskiy and Stewart, "Stream Fusion: From Lists to Streams to
  Nothing at All", ICFP 2007. The PDF could not be fetched (the copy at eva.fing.edu.uy returned
  404). The authors' 2007 slides motivate fusion for "zips, foldls and concatMaps/list
  comprehensions" and eliminate the intermediate list
  (<https://comp.anu.edu.au/sapling/2007.1/slides/stewart-slides.pdf>, slides 3–4). The
  `stream-fusion` package reimplements `Data.List` "to allow stream fusion"
  (<https://hackage.haskell.org/package/stream-fusion>).
- **conduit**: "production, transformation, and consumption of streams of data in constant
  memory ... an alternative to lazy I/O which guarantees deterministic resource handling"
  (<https://hackage.haskell.org/package/conduit>).
- **pipes**: composable streaming components with `await`/`yield`, "Bidirectionality" (duplex
  channels), and "shortcut fusion" in the implementation (<https://hackage.haskell.org/package/pipes>).
- **streaming**: `Stream (Of a) m r`, "a sort of effectful version of ([a],r)", designed to stay
  as close to `Data.List` as possible (<https://hackage.haskell.org/package/streaming>).

All three exist to give effectful streams deterministic resource handling, which lazy lists
cannot.

**F17. Terminology.**

- `Foldable` corresponds to "internal iteration" or "reducible".
- `Traversable` means effectful map preserving shape; it has nothing to do with C++'s
  "traversal category".
- "Stream" in fusion means a step function; in the streaming libraries it means an effectful
  producer.
- `Data.Sequence` (finger tree) exists but was not surveyed.

---

## 8. Clojure

**F1. Names and hierarchy.** The seq abstraction is `ISeq` (`first`, `next`, `more`, `cons`) and
`Seqable.seq()`. The capability interfaces are Java interfaces, not Clojure protocols:

- `Counted { int count(); }` (`clj:src/jvm/clojure/lang/Counted.java:16`);
- `Indexed extends Counted { nth(int), nth(int, notFound) }` (`Indexed.java:15`);
- `Reversible { ISeq rseq(); }` (`Reversible.java:15`);
- `Sorted { comparator(); entryKey(); seq(boolean ascending); seqFrom(key, ascending) }`
  (`Sorted.java:17`);
- `Associative extends IPersistentCollection, ILookup { containsKey; entryAt; assoc }`
  (`Associative.java:12`);
- `Sequential` is an empty marker (`Sequential.java`);
- `IChunkedSeq` exposes chunks (`IChunkedSeq.java`).

The reduce protocols are Clojure protocols: `CollReduce` ("Protocol for collection types that can
implement reduce faster than first/next recursion"; `clj:src/clj/clojure/core/protocols.clj:13-17`),
`InternalReduce` (`:19-22`), and `CollFold` in reducers (`clj:src/clj/clojure/core/reducers.clj:48-49`).
The Java interfaces `IReduceInit` and `IReduce` provide self-reduction.

**F3. Positions.** A seq value acts as a persistent cursor. "Seqs differ from iterators in that they
are persistent and immutable, not stateful cursors into a collection"
(<https://clojure.org/reference/sequences>, introduction). Seqs have no equality-as-position or
ordering. `Sorted.seqFrom(key, ascending)` lets a key act as a position in sorted collections.

**F4. Traversal model.**

- Seqs are pull with `first` (read) and `next` (returns a new seq), so read and advance are
  separate and non-destructive. Multipass is free because an old seq can be kept.
- A seq over a Java `Iterable` "will represent a single pass across the data" but is itself
  immutable and persistent, since elements are cached. It may see later changes and can raise
  `ConcurrentModificationException` (sequences reference).
- `reduce`, reducers and transducers are push.
- Early termination: `reduced` wraps a value to stop the reduction. Processes "must check for and
  stop when the step function returns a reduced value"
  (<https://clojure.org/reference/transducers>, "Early termination").

**F5. Direction.** `Reversible.rseq()`. Vectors "support rseq, which returns the items in reverse
order" (<https://clojure.org/reference/data_structures>, "Vectors").

**F6–F7. Jumps and complexity.** `Indexed.nth`. On vectors "access to items by index [takes]
log32N hops", and `count` is O(1) for lists and vectors (data structures reference). So `Indexed`
does not mean O(1). Capabilities are queried at run time through the Java interfaces (predicates
such as `counted?` and `reversible?`; **unverified** individually) and through protocol dispatch
with fallbacks. `CollReduce`'s "Baseline implementation [is] defined in terms of Iterable"
(`protocols.clj:16`). `fold` falls back: "If a collection does not support folding, it will fall
back to non-parallel reduce" (<https://clojure.org/reference/reducers>).

**F8. Size and finiteness.** `Counted` signals a cheap count. Lazy seqs may be infinite (`cycle`,
listed in the seq library).

**F9. Mutation axes.** Persistent collections; `assoc` and `conj` return new values. Transients
(used by `into`) are mutable builders (transducers reference, "into").

**F12. Laziness and ownership.**

- "Most of the sequence library functions are lazy" (sequences reference).
- **Transducers** are reducing-function transformers,
  `(whatever, input -> whatever) -> (whatever, input -> whatever)`. "They are independent from the
  context of their input and output sources". They have init, step and completion arities, and
  stateful transducers hold state "created each time the transducible process applies the
  transducer" (transducers reference).
- **Stated rationale** (Rich Hickey, "Transducers are Coming", 2014,
  <https://clojure.org/news/2014/08/06/transducers-are-coming>): the reducing-function
  transformers inside reducers were "never exposed a la carte". Work on core.async convinced him
  of "the superiority of reducing function transformers over channel→channel functions", "a better
  way to do many things for which we normally create bespoke replicas of map, filter etc." Their
  power is "fundamental decoupling" from the job, the context and the source of inputs, plus
  composition by ordinary `comp`.
- `sequence` with a transducer gives incremental results but "fully realize[s] intermediate
  operations", unlike lazy seqs. `eduction` re-applies on each `reduce` or iteration (transducers
  reference).
- **Reducers** eliminate "intermediate results and lazy evaluation". `fold` partitions (default
  512), reduces each partition and combines the results with fork/join (reducers reference).

**F17. Terminology.**

- "seq" is a persistent logical list or cursor.
- "Reducible" means the collection reduces itself.
- "Transducer" or "xform" is a transformer of reducing functions.
- "Eduction" is a re-runnable application of a transducer. The 2014 post called this
  `(iteration xform data)`; the reference now says `eduction`.
- `Indexed` is not O(1).
- The interfaces the brief calls "capability protocols" are Java interfaces, not `defprotocol`s.

---

## 9. Elixir

**F1. Names and hierarchy.** One protocol, `Enumerable`, with four required functions: `reduce/3`,
`count/1`, `member?/2` and `slice/1`. "The core of the protocol is the reduce/3 function. All other
functions exist as optimizations paths for data structures that can implement certain properties
in better than linear time" (<https://hexdocs.pm/elixir/Enumerable.html>, module doc). `Enum` is
the eager library and `Stream` the lazy one. `Collectable` is the sink protocol.

**F3. Positions.** Only in `slice`. A `slicing_fun` receives `(start, length, step)`, and the start
position "is guaranteed to exist" (Enumerable, type `slicing_fun`).

**F4. Traversal model.** Push with three control signals.

- The reducer returns `{:cont, acc}`, `{:halt, acc}` or `{:suspend, acc}`.
- `reduce` returns `{:done, acc}`, `{:halted, acc}` or `{:suspended, acc, continuation}`. The
  continuation, of type `(acc() -> result())`, "is the closure returned as a result when the
  enumeration is suspended".
- "If the function is tail recursive, all the state is passed as arguments, so the continuation
  is the reducing function partially applied" (Enumerable, types `acc`, `continuation`,
  `result`).
- The list implementation:
  `def reduce(list, {:suspend, acc}, fun), do: {:suspended, acc, &reduce(list, &1, fun)}`
  (Enumerable, `reduce/3` example; `ex:lib/elixir/lib/enum.ex:5166`).
- The stated purposes: resources such as files can be enumerated "while also guaranteeing the
  resource will be closed at the end", and suspension "is useful when interleaving between many
  enumerables is required (as in the zip/1 and zip/2 functions)" (module doc).
- `Enum.zip` on non-lists goes through `Stream.Reducers.zip_with` (`ex:enum.ex:4132-4161,4272-4280`).

**Comparison with a resumable iteration context** (Flux's `iteration_context.run_while`, seed
digest):

- Both are internal iteration that can stop and later resume after the element that stopped it,
  and both give one-at-a-time pulls as a special case. Elixir's `Stream.zip` is pull-by-suspend.
- Elixir **reifies** the paused traversal as a first-class closure value. Flux's context is a
  non-copyable, non-movable object that is resumed in place.
- The Elixir obligation: "the caller must always call the continuation, eventually halting or
  continuing until the end" (`result` type doc). The closure is linear by convention only. For
  lists it is pure, so calling it twice would re-run the remaining list; for resources it would
  not be safe (**unverified**: inference from the doc, not tested).
- Elixir separates `:halt` (stop and clean up) from `:suspend` (pause). Flux's `run_while`
  returning `incomplete` conflates the two, and cleanup happens at context destruction (seed
  digest).

**F5–F6. Direction and jumps.** No direction in the protocol. `slice` is the jump primitive.

**F7. Complexity.** `count` and `member?` return `{:ok, _}` only if they beat a full traversal, and
`{:error, __MODULE__}` otherwise, which selects a linear default. `slice` must return `:ok` only
if the size is "cheap, fast, and takes constant time. Otherwise the simplest of operations, such
as `Enum.at(enumerable, 0)`, will become too expensive", because the size is used for bounds
checks (Enumerable, `count/1`, `member?/2`, `slice/1`, "Differences to count/1"). `slice` has a
middle option `{:ok, size, to_list_fun}`: known size but no direct access.

**F8. Size and finiteness.** `count` is optional and exact. Streams may be infinite ("large (or
even infinite) collections"; <https://hexdocs.pm/elixir/Stream.html>).

**F9. Mutation axes.** Immutable data. `Collectable.into/1` returns `{initial_acc, collector_fun}`,
and the collector takes `{:cont, elem}`, `:done` or `:halt`. It exists because "the functions
provided by the Enumerable protocol do not keep shape" and Enumerable "was designed to support
infinite collections, resources and other structures with fixed shape" such as ranges
(<https://hexdocs.pm/elixir/Collectable.html>, "Why Collectable?").

**F12. Laziness and ownership.** "We say the functions in Stream are lazy and the functions in Enum
are eager". `Enum` chains build intermediate lists, while `Stream` "creates a recipe of
computations" and enumerates the source once (Stream module doc). "Elixir's Range is a stream".

**F17. Terminology.**

- `Enumerable` is a push reduce protocol, unlike C#'s pull `IEnumerable`.
- `Stream` is a lazy recipe, unlike Java's single-use pipeline.
- `Range` is a lazy arithmetic enumerable.
- `slice` is index access (D's slicing returns a range).
- `Collectable` corresponds to an output range or sink.

---

## 10. Python

**F1. Names and hierarchy.** From `collections.abc`
(<https://docs.python.org/3/library/collections.abc.html>, table "Collections Abstract Base
Classes"):

- `Iterable` (`__iter__`);
- `Iterator(Iterable)` (`__next__`);
- `Reversible(Iterable)` (`__reversed__`);
- `Sized` (`__len__`);
- `Collection(Sized, Iterable, Container)`;
- `Sequence(Reversible, Collection)` (`__getitem__`, `__len__`, with mixins `__contains__`,
  `__iter__`, `__reversed__`, `index`, `count`);
- `MutableSequence` (adds `__setitem__`, `__delitem__`, `insert`);
- `Mapping` and `MutableMapping`; `Generator`; and the async counterparts.

The simple ABCs are checked structurally through `__subclasshook__`. Complex ones need
registration or inheritance (footnote [1]).

**F3. Positions.** Integer indices of `Sequence` only. Iterators have none.

**F4. Traversal model.**

- Pull. `__next__` fuses read and advance, and signals the end by raising `StopIteration`.
- "Once an iterator's `__next__()` method raises StopIteration, it must continue to do so on
  subsequent calls. Implementations that do not obey this property are deemed broken"
  (<https://docs.python.org/3/library/stdtypes.html>, "Iterator Types").
- An iterator's `__iter__` returns itself. The glossary warns that code "which attempts multiple
  iteration passes" will see "the same exhausted iterator object ... making it appear like an
  empty container" (<https://docs.python.org/3/glossary.html#term-iterator>).
- Multipass means calling `iter()` again on a container. Nothing in the types distinguishes a
  re-iterable from a one-shot `Iterable`.
- `isinstance(obj, Iterable)` misses classes that iterate via `__getitem__`. "The only reliable
  way to determine whether an object is iterable is to call iter(obj)" (collections.abc footnote
  [2]).
- Generators are written push-style and consumed pull (`Generator` ABC: `send`, `throw`, `close`).

**F5. Direction.** `reversed()` calls `__reversed__`, and "will fall back to using the sequence
protocol (`__len__()` and `__getitem__()`)"
(<https://docs.python.org/3/reference/datamodel.html#object.__reversed__>).

**F6. Jumps.** `__getitem__` with an `int` or a `slice`.

**F7. Complexity.** Sequence mixins "make repeated calls to the underlying `__getitem__()` method.
... if the underlying method is linear (as it would be with a linked list), the mixins will have
quadratic performance" (collections.abc, `Sequence` implementation note). The ABCs therefore
assume O(1) indexing without enforcing it.

**F8. Size and finiteness.**

- `__len__` is exact.
- `__length_hint__` "Should return an estimated length ... (which may be greater or less than the
  actual length)", and it "is purely an optimization and is never required for correctness"
  (datamodel, `object.__length_hint__`).
- The rationale: pre-allocating lists; "CPython has been observed to run some code faster than
  PyPy, purely because of this optimization" (<https://peps.python.org/pep-0424/>, "Rationale").
- Infinite iterators such as `itertools.count` are ordinary.

**F9. Mutation axes.** `MutableSequence` and `MutableMapping` carry mutation; no general sink
protocol exists.

**F12. Laziness and ownership.** `itertools.tee(iterable, n)` returns "n independent iterators"
backed by a shared linked buffer. "This itertool may require significant auxiliary storage ... if
one iterator uses most or all of the data before another iterator starts, it is faster to use
list() instead". tee iterators "are not threadsafe". Tee-of-tee flattens, which makes tee
iterators "efficiently peekable" (<https://docs.python.org/3/library/itertools.html#itertools.tee>).

**F17. Terminology.**

- `Sequence` means indexed and sized. Kotlin's `Sequence` is lazy, Swift's is single-pass.
- `Collection` means sized, iterable and container.
- `Reversible` means it has `__reversed__`.
- "Iterator" is the one-shot cursor; "iterable" is anything `iter()` accepts.

---

## 11. JavaScript (ECMAScript)

**F1. Names and hierarchy.** These are protocols, not types. An *iterable* has `[Symbol.iterator]()`.
An *iterator* has `next()` and optionally `return(value)` and `throw(exception)`
(<https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Iteration_protocols>). The
`Iterator` global and `Iterator.prototype` hold the helpers. "There are two kinds of 'iterators'":
those that follow the protocol and those that inherit from `Iterator`, and "They do not entail
each other" (MDN `Iterator`, "Proper iterators"). Async: `[Symbol.asyncIterator]`, with `next`
returning a promise.

**F3. Positions.** None. Arrays have integer indices.

**F4. Traversal model.**

- Pull. `next()` returns `{value, done}`, fusing test, read and advance.
- `return()` "tells the iterator that the caller does not intend to make any more next() calls
  and can perform any cleanup actions" (MDN iteration protocols).
- Single-pass: an iterator helper "shares the same data source as the underlying iterator ...
  There is no way to 'fork' an iterator" (MDN `Iterator`, "Iterator helper objects").
- Helpers live on iterators, not iterables, "because the only requirement for an object to be
  iterable is just the presence of a `[Symbol.iterator]()` method. There is no shared prototype"
  (MDN `Iterator`).

**Iterator helpers: status and semantics.**

- Sync iterator helpers reached Stage 4 and are listed as ES2025 (`tcp:finished-proposals.md:27`;
  `ih:README.md`).
- Methods: `map`, `filter`, `take`, `drop`, `flatMap`, `reduce`, `toArray`, `forEach`, `some`,
  `every`, `find`, and `Iterator.from` (`ih:README.md`).
- Later finished proposals: Iterator Sequencing and `Array.fromAsync` (ES2026); iterator chunking
  and Joint Iteration (ES2027) (`tcp:finished-proposals.md:9,14,18,22`).
- Async iterator helpers are at Stage 2 and "in the process of being revised", split off "to
  resolve design questions related to concurrency" (`tcp:README.md:46-59`; proposal-async-iterator-helpers README).
- Spec semantics: `Iterator.prototype.map` builds an abstract-closure generator that calls
  `IteratorStepValue`, and on an abrupt completion of the mapper it calls `IteratorClose` on the
  underlying iterator. `%IteratorHelperPrototype%.return()` closes all underlying iterators
  (ECMA-262 §27.1.3.3.11 and §27.1.2.1.2,
  <https://tc39.es/ecma262/multipage/control-abstraction-objects.html>).

**F5–F8.** No direction, jumps, complexity or size in the protocol. Helpers allow infinite
iterators, which is "the main advantage of iterator helpers over array methods" (MDN
`Iterator.prototype.map`).

**F9. Mutation axes.** None in the protocol. Arrays are the mutable, indexed, eager alternative.

**F12. Laziness.** Helpers are lazy and only "produce the next value when requested". `Array`
methods are eager and allocate intermediate arrays (MDN `Iterator.prototype.map`, description).

**F17. Terminology.**

- An "iterator helper" is either a method or the runtime "Iterator Helper" object; MDN separates
  the two.
- "Iterable" is anything with `Symbol.iterator`.
- `return()` is the close or cleanup hook (compare Go's `stop` and Elixir's `:halt`).

---

## 12. Short notes: OCaml and Ruby

- **OCaml `Seq`.** `type 'a t = unit -> 'a node`, a "delayed list". The opaque type does not
  reveal whether a sequence is *persistent* (reusable), *ephemeral* (querying has side effects),
  or *affine* ("must be queried at most once"). It also does not reveal whether elements are
  precomputed, memoised or recomputed. "Calling ys() twice causes f x0 to be called twice"
  unless `memoize` is used. Dispensers (`unit -> 'a option`) "are always ephemeral"
  (<https://ocaml.org/manual/latest/api/Seq.html>, module doc). The design point: OCaml names
  three restartability levels and three evaluation strategies explicitly, then puts none of them
  in the type.
- **Ruby `Enumerator`.** Supports both "internal iteration" (an iterator method "drives the
  iteration", as `each` does) and "external iteration" (`next`, `peek`, `rewind`). External
  iteration is implemented with `Fiber`: "Using Fiber adds some overhead compared to internal
  enumeration" (<https://docs.ruby-lang.org/en/master/Enumerator.html>, sections "Internal
  Iteration", "External Iteration", "External Iteration and Fiber"). This is push converted to
  pull by a coroutine, like Go's `iter.Pull`. `Enumerable` is a mixin over `each` ("Virtually all
  methods in Enumerable call method #each"; Enumerable docs). `Enumerator::Lazy` "redefines most
  of Enumerable methods so that they just construct another lazy enumerator", and `force`
  materialises (Enumerator::Lazy docs).
- Zig and Nim were not researched.

---

## 13. Cross-language synthesis

### (a) Traversal model per protocol

Notes on the columns:

- "Read/advance": *separate* means read and advance are distinct operations; *fused* means one
  call delivers the element and moves on.
- "Positions": whether the protocol has a first-class position separate from the traversal
  state.

| Protocol | Pull / push | Read/advance | Positions |
|---|---|---|---|
| D input/forward range | pull | separate (`front` / `popFront`, plus `empty`) | no; a range is both ends, and a single position is a suffix range |
| D `opApply` | push (delegate, nonzero return stops) | fused | no |
| Java `Iterator` | pull | test separate (`hasNext`); read and advance fused (`next`) | no |
| Java `ListIterator` | pull | as `Iterator` | cursor between elements, exposed as `int` index |
| Java `Spliterator` | per-element callback (`tryAdvance`) and bulk push (`forEachRemaining`) | fused test, read and advance | no (splitting instead) |
| Java `Stream` | push pipeline; `iterator()` is a pull escape hatch | fused | no |
| C# `IEnumerator<T>` | pull | test and advance fused (`MoveNext`); read separate and repeatable (`Current`) | no (`int` index and `Index`/`Range` only on lists and spans) |
| C# `IAsyncEnumerator<T>` | async pull | as above, async | no |
| Kotlin `Iterator` / `Sequence` | pull (`sequence {}` builder: push-written, suspended) | test separate, read and advance fused | no (`ListIterator` index) |
| Scala `Iterator` / `IterableOnce` | pull | test separate, read and advance fused | no; `duplicate` iterators compare by position |
| Scala `LinearSeq` (`head`/`tail`) | pull | separate, non-destructive | the sequence value is a persistent cursor |
| Scala `Stepper` | pull plus split | test separate, read and advance fused | no |
| Go `iter.Seq` | push, early exit via `yield` returning false | fused | no (recommended position types valid only during `yield`) |
| Go `iter.Pull` | pull (coroutine) | fused (`next() (V, bool)`) | no |
| Haskell `Foldable` | push (fold) | fused | no |
| Haskell list | pull by forcing | separate, non-destructive (`head`/`tail`) | the list value is a persistent cursor |
| `vector` fusion `Stream` | pull (step function) | fused, with explicit `Skip` | no |
| Clojure seq | pull | separate, non-destructive (`first`/`next`) | the seq value is a persistent cursor |
| Clojure reduce / transducers | push, early exit via `reduced` | fused | no |
| Elixir `Enumerable.reduce` | push with `:cont`/`:halt`/`:suspend`; suspension gives a resumable continuation | fused | only `slice`'s integer start |
| Python iterator | pull (`StopIteration` ends) | fused | no (`Sequence` int index) |
| JS iterator | pull (`{value, done}`) | fused | no |
| OCaml `Seq` | pull (`unit -> node`) | fused, tail is a new value | the sequence value is a cursor if persistent |
| Ruby `each` / `Enumerator#next` | push / pull via Fiber | fused | no |

Observations:

- D is the only surveyed protocol with fully separate `front`/`popFront` and no fused primitive.
  Java's API note on `Spliterator` names the cost of separation ("the inherent race involved in
  having separate methods for hasNext() and next()").
- Every push design has an early-exit signal: Go `yield` returning false, Elixir `:halt`, Clojure
  `reduced`, D `opApply`'s nonzero return. Two also have a pause: Elixir `:suspend` and Flux's
  resumable `run_while`.
- Persistent-cursor designs (Haskell, Clojure, Scala `LinearSeq`, OCaml persistent `Seq`) get
  multipass for free, but have no position equality or ordering.

### (b) How capabilities beyond single pass are recovered

| Language | Static refinement hierarchy | Capability flags or traits | Runtime type tests | Separate eager or contiguous types |
|---|---|---|---|---|
| D | yes: input → forward → bidirectional → random access, as structural compile-time predicates | yes: `hasLength`, `isInfinite`, `hasSlicing`, four element-mutation traits, all compile-time | no (`static if` on traits) | arrays are ranges; containers separate |
| Java | yes: `Collection` → `List`/`Deque`, `SequencedCollection` | `RandomAccess` marker; `Spliterator` characteristic bit set at run time | yes: `instanceof RandomAccess` plus size thresholds in `Collections` | `Stream` (lazy, single-use) separate from collections |
| C# | yes: `IEnumerable` → `ICollection` → `IList`; separate read-only line | "countable" pattern for `Index`/`Range` (compile-time duck typing) | yes: LINQ tests `ICollection<T>`, `IList<T>`, internal `Iterator<T>`, exact array/`List<T>` type | `Span<T>`/`Memory<T>` for contiguity |
| Kotlin | yes: `Iterable` → `Collection` → `List`, read-only and mutable twins | `RandomAccess` marker | not checked | `Iterable`/`List` (eager) vs `Sequence` (lazy) |
| Scala | yes: `IterableOnce` → `Iterable` → `Seq` → `IndexedSeq`/`LinearSeq` | `knownSize` (-1 if unknown); `Stepper` characteristics; `EfficientSplit` marker | yes: pattern matches on `IndexedSeq`/`LinearSeq` in library code | `View` (lazy), `LazyList` (lazy, memoised), strict collections |
| Go | no | no | no | built-in slices, maps, strings carry indexing and `len`; `slices.Backward` |
| Haskell | no (one class) | overridable class methods (`length`, `elem`, `null`); `vector` `Size` hints | no | `Vector`, `Set` and others with their own APIs |
| Clojure | no | Java interfaces `Counted`, `Indexed`, `Reversible`, `Sorted`, `Associative` | yes: interface checks; protocol dispatch with fallback (`CollReduce`, `CollFold`) | persistent collections vs lazy seqs vs reducers |
| Elixir | no | per-call optional answers (`count`, `member?`, `slice` return `{:ok, _}` or `{:error, module}`) | effectively yes (protocol dispatch, then a fallback chosen by return value) | `Enum` (eager) vs `Stream` (lazy) |
| Python | partly: ABCs `Iterable` → `Collection` → `Sequence` | optional dunders `__len__`, `__length_hint__`, `__reversed__` | yes: `isinstance` on ABCs; hasattr-style fallbacks (`reversed` to the sequence protocol) | list, tuple and others vs iterators |
| JavaScript | no | no | no | `Array` (eager) vs iterator helpers (lazy) |
| OCaml | no | no (persistence documented only) | no | lists and arrays vs `Seq` |

Patterns:

1. **Static hierarchy plus orthogonal static traits**: D, and partly C# through patterns.
2. **Nominal hierarchy plus a run-time marker test**: Java and Kotlin `RandomAccess`, Scala's
   matches, LINQ's `is` tests. This silently misses types that do not use the expected nominal
   interface; LINQ and `IReadOnlyList<T>` is the example (§3 F7).
3. **Per-call capability answers with a linear fallback**: Elixir, Python `__length_hint__`, Java
   `estimateSize`/characteristics, Scala `knownSize`, Haskell overridable methods. Elixir's design
   is the most explicit: the core protocol is `reduce`, and everything else is an optional
   "optimization path".
4. **No recovery at all**: Go and JavaScript. Capability lives in concrete types, and the protocol
   is a pure single-shape traversal.

### (c) Terminology collisions and synonyms

**Same word, different meaning.**

| Word | Meanings across languages |
|---|---|
| sequence / seq | Kotlin `Sequence`: lazy, usually re-iterable producer. Scala `Seq`: ordered collection with `apply`, possibly linear-time. Python `Sequence`: sized, indexed, reversible ABC. OCaml `Seq`: delayed list, persistent or ephemeral. Clojure seq: persistent logical list or cursor. Go `iter.Seq`: push function. Flux `sequence` (seed digest): the old single concept. |
| stream | Java `Stream`: single-use lazy pipeline. Elixir `Stream`: lazy re-enumerable recipe. `vector` fusion `Stream`: state plus step function. Haskell `streaming`: effectful producer `Stream (Of a) m r`. |
| iterator | Java, Kotlin, Scala, Python, JS: stateful pull object. Go: the push function itself. Ruby "iterator method": a method that takes a block (internal iteration). D: absent by design. |
| range | D: the iteration primitive, both ends in one object. C# `Range`: a pair of `Index` values, not iterable. Elixir `Range`: a lazy arithmetic enumerable ("a stream"). Scala `Range`: a collection with constant-time `apply`. |
| enumerable | C# `IEnumerable`: pull source. Elixir `Enumerable`: push reduce protocol with four functions. Ruby `Enumerable`: mixin over `each`. |
| collection | Java `Collection`: sized, iterable, with optional mutators. Kotlin `Collection`: read-only, sized. C# `ICollection<T>`: mutable plus `Count`. Python `Collection`: Sized, Iterable and Container. Elixir `Collectable`: a sink. Flux `collection` (seed digest): multipass and position-based. |
| forward | D "forward range": saveable (multipass), not a direction. Elsewhere "forward" means direction. |
| indexed / index | Clojure `Indexed`: `nth` plus count, log32 N on vectors. C# `Index`: a from-start or from-end value. Python `index()`: a linear search method. |
| view | Scala `View`: lazy, non-strict collection. Java "view collection" (`subList`, `reversed()`): a live window onto the backing collection. |
| immutable | Java `IMMUTABLE` characteristic: the *source* cannot be structurally modified. Kotlin "read-only": no mutators through this interface, not immutable. Java "unmodifiable": mutators throw, contents may still change. |
| slice | D: same-type subrange (`hasSlicing`). Elixir `slice/1`: a function for indexed access to the protocol. C#: the range operator copies on arrays and strings but shares on spans. Go: the built-in window type. |
| lazy | Kotlin `Sequence`, Scala `View`, OCaml `Seq`: recompute on each traversal. Scala `LazyList`, Haskell lists, Clojure lazy seqs: memoise. |
| reduce | Clojure and Elixir: the *core traversal primitive* that collections implement. JS and Java: a terminal convenience operation. |
| reversible | Python `Reversible`: has `__reversed__`. Clojure `Reversible`: `rseq()`. Java `SequencedCollection`: "reversible" via a `reversed()` view. D: requires bidirectional (hence multipass). |

**Different words, same meaning.**

- *Single pass*: input range (D); `Iterator`/`IterableOnce` (Java, Scala); `Stream` (Java);
  "single-use iterator" (Go); `constrainOnce` (Kotlin); ephemeral or affine (OCaml); exhausted
  iterator (Python).
- *Multipass*: forward range with `save` (D); `Iterable` with a fresh `iterator()` (Java, Kotlin,
  Scala); re-callable `iter.Seq` (Go); persistent `Seq` (OCaml); persistent seq or list (Clojure,
  Haskell); deferred query re-enumeration (C#).
- *Early exit*: `yield` returns false (Go); `{:halt, acc}` (Elixir); `reduced` (Clojure);
  `return()` (JS); short-circuiting operation (Java); nonzero return from the `opApply` delegate
  (D); `stop()` for pull (Go).
- *Pause and resume*: `{:suspend, acc}` plus continuation (Elixir); `iter.Pull` coroutine (Go);
  `Enumerator#next` via Fiber (Ruby); generators (Python, JS, Kotlin `sequence {}`); Flux
  `iteration_context` (seed digest).
- *Size hint*: `__length_hint__` (Python); `estimateSize` (Java); `knownSize` (Scala, cheap and
  exact or -1); `TryGetNonEnumeratedCount` (C#); `Size = Exact | Max | Unknown` (`vector`);
  `count/1 -> {:ok, n}` (Elixir); `hasLength` (D, static).
- *Reverse traversal*: `retro` (D); `reversed()` (Java, Python); `rseq` (Clojure); `Backward`
  (Go); `reverseIterator` (Scala); `foreach_reverse` (D).
- *Random access*: `isRandomAccessRange` (D); `RandomAccess` marker (Java, Kotlin); `IndexedSeq`
  (Scala); `IList<T>`/`IReadOnlyList<T>` (C#); `Sequence` (Python); `Indexed` (Clojure); `slice/1`
  returning a slicing function (Elixir).
- *Splitting*: `trySplit` (Java `Spliterator`, Scala `Stepper`); `CollFold`/`fold` (Clojure).
- *Sink*: output range with `put` (D); `Collectable` (Elixir); `slices.Collect`/`maps.Insert`
  (Go); `ICollection<T>.Add` (C#).
- *Internal iteration*: `Foldable` (Haskell); `forEachRemaining`/`Stream` (Java); `reduce`
  (Clojure, Elixir); `opApply` (D); `each` (Ruby); `iter.Seq` (Go).

### (d) Capability axes outside the single-pass / forward / bidirectional / random-access ladder

1. **Sized**, in several strengths:
   - exact and cheap: `hasLength`, `Counted`, `ICollection.Count`, `knownSize`;
   - exact but maybe expensive: Elixir `count`;
   - estimate: `__length_hint__`, `estimateSize`;
   - upper bound: `vector` `Max`;
   - sized-after-split: `SUBSIZED`.

   Elixir separates *size for bounds checks* (must be O(1)) from *count* (anything sublinear).
2. **Finiteness**: static infinity (D `isInfinite`); `Long.MAX_VALUE` estimate (Java); documented
   only (Kotlin, Scala `LazyList`).
3. **Ordered or encounter order**: Java `ORDERED`, `SequencedCollection`; Go map order explicitly
   unspecified.
4. **Sorted**: Java `SORTED`, Clojure `Sorted` (with `seqFrom` key positioning). Haskell
   `Foldable.elem` shows that without it sorted structures lose their advantage.
5. **Distinct** and **nonnull**: Java `DISTINCT`, `NONNULL`.
6. **Source mutability and interference policy**: Java `IMMUTABLE`, `CONCURRENT`, late-binding,
   fail-fast. This describes the source rather than the traversal.
7. **Splittable**, with balance and cost: `trySplit`, `SUBSIZED`, Scala `EfficientSplit` (O(log N),
   roughly even), Clojure `CollFold`.
8. **Restartable or re-iterable**, as a separate axis from multipass-by-copying: Java `Stream`
   single-use; Kotlin `constrainOnce`; Go single-use iterators; C# `Reset` (optional, may throw);
   OCaml persistent, ephemeral or affine.
9. **Memoising**: Scala `LazyList`, Clojure seqs, Haskell lists, OCaml `memoize`, versus
   recomputing Kotlin `Sequence`, Scala `View` and C# deferred queries. This decides whether a
   second pass costs CPU or memory.
10. **Suspendable or resumable**: Elixir `:suspend`, Go `iter.Pull`, Ruby `Enumerator#next`, Flux
    contexts.
11. **Closeable**, with cleanup on early exit: JS `return()`, Go `stop`/`defer`, Elixir `:halt`
    ("guaranteeing the resource will be closed"), conduit's "deterministic resource handling".
12. **Lending or transient elements**: D `byLine` front (documented, untracked); Go position
    objects "only valid during the yield call".
13. **Element access mode**: D's four element traits (assignable, swappable, lvalue, mobile).
14. **Contiguous**: C# `Span<T>` (and `TryGetSpan`'s exact-type fast path).
15. **Primitive specialisation**: `Spliterator.OfInt`, Scala `IntStepper`, Java primitive streams.
16. **Shape-preserving rebuild**: Haskell `Traversable`. Elixir explicitly lacks it (Enumerable
    does "not keep shape"), so it has `Collectable`.
17. **Async**: `IAsyncEnumerable`, JS async iterators, Python `AsyncIterator`.
18. **Copy semantics as capability**: the Phobos v3 proposal makes "copyable" mean forward and
    "move-only" mean input.
19. **Read-only versus mutable interface** as a type-level axis: Kotlin, C#.

---

## 14. Surprises

1. **LINQ ignores the read-only interfaces in its fast paths.** `Count()`, `TryGetNonEnumeratedCount`,
   `ElementAt` and `Last` test `ICollection<T>` and `IList<T>`, never `IReadOnlyCollection<T>` or
   `IReadOnlyList<T>` (`linq:Count.cs`, `ElementAt.cs`, `Last.cs`). `IList<T>` does not extend
   `IReadOnlyList<T>`. `Reverse()` always copies to an array, even for lists (`linq:Reverse.cs:89`).
2. **Java already gave Flux's reason for fusing read and advance.** The `Spliterator` API note
   rejects separate `hasNext`/`next` because of "the inherent race" and per-element overhead.
3. **Go's design discussion proposed `range` over both push and pull functions; only push
   shipped.** Pull exists only through `iter.Pull`, which is implemented on runtime coroutines.
4. **D's random access is not above bidirectional.** An infinite forward range with `opIndex` is
   random access. Alexandrescu argues length is orthogonal to category (circular buffer).
5. **Elixir's `slice` requires an O(1) size** but tolerates O(n) element access via `to_list_fun`.
   The size is used for bounds checks, which echoes Flux's stated reason for totally ordered
   positions (bounds checking).
6. **Several "indexed" abstractions are not O(1)**: Clojure `Indexed` on vectors is log32 N,
   Scala `Vector` is "effectively constant", and Java says the random/sequential line "is often
   fuzzy". Java and Python state no indexing complexity at all; Python only warns that the
   mixins turn quadratic.
7. **Scala documents position equality on iterators** (`duplicate`: "equal if they are positioned
   at the same element"), the closest thing to comparable positions in a pull-iterator language.
8. **D's own container docs still speak of "iterators"** being invalidated.
9. **Go recommends position objects that are only valid during one `yield` call.** That is a
   lending position, the push-world analogue of a mutable cursor.

## 15. Disagreements between sources

1. **JS iterator helpers.** The proposal's `DETAILS.md` says "`it.map(fn).next(5)` will call
   `it.next(5)`" (`ih:DETAILS.md`, "Passing the protocol"). In the standard,
   `%IteratorHelperPrototype%.next()` takes no argument and resumes with `undefined`, and `map`
   steps the underlying iterator via `IteratorStepValue` (ECMA-262 §27.1.2.1.1, §27.1.3.3.11).
   The design note is stale relative to the spec.
2. **Clojure.** The 2014 announcement calls the reusable transducer application
   `(iteration xform data)`; the current reference calls it `eduction`.
3. **Kotlin.** Sequences "can be iterated multiple times" in the docs, yet some stdlib sequences
   (`generateSequence` overloads) are single-use. The rule is per-implementation documentation,
   so the type promises nothing.
4. **D.** The bidirectional trait doc specifies only `back` semantics (`phobos:...primitives.d:1072-1077`).
   The `foreach_reverse` spec supplies `popBack` semantics ("move the right edge ... left by one").
   The Phobos v3 proposal contradicts current behaviour (`save`, transient fronts, copyable input
   ranges) and is not adopted as of the fetch date (status not checked further).
5. **Scala `LazyList`.** The class doc warns that `++` is strict in its parameter. Whether this
   matches the implementation was not tested.
6. Not a disagreement, but a gap: the C# tutorial says `List<T>` "supports indices but doesn't
   support ranges", even though it is countable. The C# 8 proposal page that defines the
   implicit-support rules returned 404, so the reason could not be confirmed. The likely cause is
   that `List<T>` lacks a `Slice` method (**unverified**).

## 16. Questions usage data could answer

1. How often is a traversal source re-traversed (multipass actually *needed*) in languages where
   multipass is only a convention (C# `IEnumerable`, Python iterables, Kotlin `Sequence`, Go
   `iter.Seq`)? How often does a second traversal hit a single-use source (Java
   `IllegalStateException`, Python silently empty)?
2. How often are `Count()`, `ElementAt()` and `Last()` called on sources that implement only
   `IReadOnlyList<T>`, which LINQ does not fast-path? How often is `TryGetNonEnumeratedCount`
   used at all?
3. How common are `RandomAccess`/`IndexedSeq`/`IList` runtime tests outside standard libraries?
   Do user algorithms specialise on capability, or just index?
4. How often do push-style iterators (Go `iter.Seq`, Clojure `reduce`, Elixir `Enum`) get
   converted to pull (`iter.Pull`, `Stream.zip`, `Enumerator#next`)? This measures the demand
   for Flux-style resumable contexts and the cost of choosing push.
5. How often is early exit used in push loops (Go `break` in range-over-func, Clojure `reduced`,
   Elixir `:halt`), versus full traversal?
6. How often are Spliterator characteristics other than `SIZED`/`ORDERED` reported by user
   spliterators, and how often are `SORTED`/`DISTINCT` consumed?
7. How often does D code call `save`, compared with copying ranges that happen to be forward?
   This is the bug class the Phobos v3 proposal cites. How often are transient-front ranges
   (`byLine`) fed to algorithms that retain elements?
8. How often are reverse traversals applied to non-random-access sources? In Python that means
   `reversed()` on custom sequences; in C# it means `Reverse()` buffering; in Go, `Backward`
   methods on non-slice containers.
9. Within lazy pipelines, how often is the result traversed more than once without
   materialisation (Kotlin `Sequence`, Scala `View`, C# deferred query)? This is the
   recomputation cost that the memoising designs avoid.
10. How often are `ListIterator.set`/`add`, Go position-object mutation, or D element-swap traits
    used? This measures demand for mutation through traversal, as opposed to index-based
    mutation.

## 17. What was not done

- The stream fusion paper (ICFP 2007) PDF could not be fetched. Claims rest on the slides and
  the Hackage package description; the role of `Skip` is from memory (marked).
- The GitHub REST API was blocked, so Go proposal #61405 was not read. Discussion #56413 was read
  through a summarising fetch tool; its quotes need re-checking.
- The caching behaviour of D `filter`, Kotlin stdlib's use of `RandomAccess`, Clojure's `counted?`
  family, C# `List<T>` enumerator modification checks and Java Gatherers were not checked.
- Zig and Nim were not surveyed. Haskell `Data.Sequence` and Python `range` were not examined.
