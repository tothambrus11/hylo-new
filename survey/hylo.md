# Hylo: collection and iteration protocols (deep tier)

> **Erratum (from the independent re-check, `survey/verification.md` (a) C4).** The
> lineage section says rs-stl positions are "(possibly) `Ord`". The rs-stl source requires
> `Position: Regular + Ord` (`core.rs:34`).

Workstream A. Template: `CONVENTIONS.md`. Every claim was **verified** in this
session against the pinned sources below unless marked **secondary** or
**unverified**; *analysis* marks my own reasoning from a cited source.

## Sources and pins

| Key | Source | Pin |
|---|---|---|
| `[HN]` | The read-only hylo-new compiler checkout named in `CONVENTIONS.md`. In this session it was mounted at `/home/user/hylo-new` (the path given in the brief was not accessible); paths below are relative to its root. Shallow clone, one commit visible. | `2f1f9211114c7c98b0da4cd555076ee99cacf99b` (2026-12-05) |
| `[HO]` | <https://github.com/hylo-lang/hylo> (the earlier compiler), paths relative to the root | `432a834b46f670b2d023c6ca413c6855e0f5b09e` (2026-11-20) |
| `[HO-hist]` | Same repository, blobless clone with full history and all 76 remote branches, used for `git log` path searches | same `HEAD` |
| `[HS]` | <https://github.com/hylo-lang/specification>, `spec.md` | `6f4c645101bac80dbb7bd5833cf07c8cbf699bd1` (2024-07-19) |
| `[HD]` | <https://github.com/hylo-lang/hylo-lang.github.io> (docs site source), `src/content/` | `e898214784f841104de749e706a3e2de5c971ec4` (2026-12-04) |
| `[P2676]` | D. Abrahams, S. Parent, D. Racordon, D. Sankel, *The Val Object Model*, WG21 P2676R0, 2022-10-13, <https://www.open-std.org/jtc1/sc22/wg21/docs/papers/2022/p2676r0.pdf> (Val is Hylo's former name) | — |
| `[DLL]` | D. Racordon, "Who Owns the Contents of a Doubly-Linked List?", Programming 2025 Companion, OASIcs, <https://doi.org/10.4230/OASIcs.Programming.2025.25> | — |
| `[RS]` | <https://github.com/RishabhRD/rs-stl> | `3ae8e0f7c689bcfe855634a6b5adb5548026a621` (2026-02-25) |

Clones live under `/home/user/research-work/survey-swift/`. Conference talks listed
on the docs site (`[HD] talks.yml`) are videos; I did not watch them, so nothing
below relies on their content.

**Bottom line.** The hylo-new standard library has **no** collection or iteration
protocol and the hylo-new compiler has no `for` statement. The earlier compiler's
library has a small forward-only `Collection`, a `MutableCollection` and an
`Iterator`; it has **no** `BidirectionalCollection`, `RandomAccessCollection` or
`Slice`, and none ever existed in its history. Bidirectional and random-access
levels, slices and position comparability exist only in design writing.

---

## A. hylo-new standard library (current compiler)

1. **Names and hierarchy.** No collection, sequence or iterator trait. The whole
   library is 19 files, 832 lines of Hylo (`[HN] StandardLibrary/Sources/Core/`):
   `Bool`, `Comparable`, `Copyable`, `Deinitializable`, `Equatable`, `Movable`,
   `MemoryLayout`, `Optional`, `Pointer`, numeric traits and types, `Assert`,
   `Prelude`, a runtime helper. A search for "collection", "iterat", "sequence",
   "slice" finds only comments. There is no array or buffer type, and no `Regular`
   trait (`Comparable.hylo:15` refines `Equatable`; `Copyable.hylo:3` refines
   `Movable`).
   The only collection protocol in the checkout is an illustration in a design
   note on generics (`[HN] Docs/State-of-Generics.md:341-349`):
   ```hylo
   trait Collection<Element> {
     type Position is Regular
     fun start() -> Position
     fun end() -> Position
     fun position(after p: Position) -> Position
     subscript(p: Position) -> Element
   }
   ```
   used to explain associated types versus trait parameters ("one typically
   constrains the type of a collection's elements more often than the type of its
   positions", `:339`) and conditional conformances (`:382-393,438-441`). The
   same note builds a dictionary-passing `IntegerCollection<T, U>` with `read` and
   `advance` closures (`:121-160`) and remarks "I'm not using slices on purpose"
   (`:89`). Its examples use `Int[]` and array literals, which this standard library
   does not define.

2. **Required operations.** Not applicable (no trait). Sketch above: `start`, `end`,
   `position(after:)`, subscript.

3. **Positions.** Not applicable in code. Sketch: `Position is Regular`, equality
   only, no order.

4. **Traversal model.** No `for` statement: the statement syntax directory holds
   `Assignment`, `Block`, `Discard`, `LoopControl`, `Return`, `While`, `Yield`
   (`[HN] Sources/FrontEnd/Syntax/Statements/`), and the lexer's keyword switch has
   `while` (`Sources/FrontEnd/Parser/Lexer.swift:187`) and no `for`. Loops are
   `while` loops (for example `Tests/CompilerTests/positive/while-project.hylo`).

5.–9. **Direction; jumps; complexity; size; mutation.** Not applicable.

10. **Element access.** The building block exists: subscripts are projections with
    per-capability bodies that `yield`. `Pointer.unsafe` has a `let` body yielding
    an immutable projection and an `inout` body yielding a mutable one, each with an
    exclusivity precondition ("while this projection is active, no other projection
    that includes the pointee is active", `[HN] StandardLibrary/Sources/Core/Pointer.hylo:14-22`).
    The compilation strategy (ramp and slide, no heap allocation) is in
    `[HN] Docs/SubscriptDecomposition.md:1-30`.

11.–14. **Slices; laziness; safety; other.** Not applicable.

15. **Conformance table.** Empty: no type conforms to any collection protocol.

16. **Pain points and debates.** Not applicable yet; the generic-programming design
    is being rebuilt first (`Docs/State-of-Generics.md`).

17. **Terminology.** "Position" (not "index") in the sketch, as in the earlier library.

---

## B. The earlier compiler's standard library (`[HO]`)

1. **Names and hierarchy.**
   - `Iterator` (`[HO] StandardLibrary/Sources/Core/Iterator.hylo:13-21`).
   - `Collection` (`Core/Collection.hylo:2-27`).
   - `MutableCollection: Collection` (`Core/MutableCollection.hylo:2-14`; note: not
     `public`).
   - Nothing else. `[HO-hist]`: `git log --all -- '*BidirectionalCollection*'
     '*RandomAccessCollection*' '*Slice*.hylo' '*Collection*.hylo'` lists only
     commits touching `Collection.hylo`, `MutableCollection.hylo` and
     `CollectionOfOne.hylo`, from 2023-09-28 to 2024-08-31. History notes:
     `Collection.Index` renamed to `Position` (commit `8f92dab7`, 2023-10-20),
     `Position` constrained to `Regular` (`be6c5615`, 2023-10-22),
     `MutableCollection` added (`2a69049e`, 2023-10-21), `count` and `is_empty`
     added as requirements (`69941b4a`, `01eeae0f`, 2023-09-28) but not requirements
     at the pin, `Range` made an `Iterator` (`a7c8c1b5`, 2024-01-06), consuming
     `for` loops lowered (`57433751`, 2024-09-03).

2. **Required operations.**
   - `Iterator`: `type Element`; `fun next() inout -> Optional<Element>`
     (`Iterator.hylo:16-19`).
   - `Collection`: `type Element`; `type Position: Regular`;
     `start_position()`, `end_position()`, `position(after:)`, and
     `subscript(_ i: Position): Element { let }` (`Collection.hylo:5-25`).
     Derived: `count()` (O(n), iterates, `:34-38`), `first_position(where:)`,
     `reduce`, `contains(where:)`, `all_satisfy`, `first_position(of:)`
     (`:44-97`).
   - `MutableCollection`: `subscript(_ i: Position): Element { inout }` and
     `swap_at(_:_:) inout` (`MutableCollection.hylo:7-12`). Derived:
     `rotate(regions_separated_by:)` (`:23-88`), with comments comparing it to the
     STL's loop structure (`:68-70`).

3. **Positions.** `Position: Regular`, where `Regular` is `SemiRegular` (=
   `Deinitializable`, `Movable`, `Equatable`) plus `Copyable`, described as
   "Regular types (roughly per Stepanov)" (`Core/Regular.hylo:6-11`). **No ordering
   is required** (contrast Swift's `Comparable` indices and Flux's total order).
   Validity: "`i` is a valid position in `self` different from `end_position()`"
   (`Collection.hylo:24`); no invalidation rules stated. Concrete positions: `Int`
   for `Array` (`Array.hylo:246`), `BoundedArray` (`BoundedArray.hylo:236`),
   `UTF8Array` (`Core/String/UTF8Array.hylo:257`); `Bool` for `CollectionOfOne`
   (`false` is the element, `true` the end, `Core/CollectionOfOne.hylo:16-22`).
   A position is meaningless without its collection (only the collection can
   advance it).

4. **Traversal model.** Two loop forms, chosen by the binding introducer
   (`[HO] Sources/IR/Emitter.swift:1277-1283`; `Sources/FrontEnd/AST/AST.swift:529-532`):
   - **Consuming** (`for var x in …` or `for sink let x in …`; `isConsuming` is
     true for `var` and `sinklet`, `Sources/FrontEnd/AST/Pattern/BindingPattern.swift:12-23`):
     requires `Iterator` on the loop's domain and calls `next()` (`Emitter.swift:1286-1290`).
     Single pass; read and advance fused; elements are owned ("algorithms that take
     ownership of the values on which they iterate", `Iterator.hylo:7-8`).
   - **Non-consuming** (`for let x in c`): requires `Collection` and `Equatable`
     positions; the loop compares the current position with `end_position()`,
     projects `c[p]` with a `let` projection, and advances with `position(after:)`
     (`Emitter.swift:1341-1418`). Read and advance are separate; multipass is
     implied by re-deriving from `start_position()`.
   - `for inout` falls into the non-consuming path, which only forms a `let`
     projection (`Emitter.swift:1388-1394`); *analysis:* mutating iteration is not
     lowered. Loop filters (`where`) are not implemented (`:1404`).
   - "An `Iterator` typically does not model a `Collection`" (`Iterator.hylo:12`);
     `Collection` does not provide an iterator (no `make_iterator`).

5. **Direction.** None (no bidirectional trait). `Array.reverse()` is a concrete
   method using integer positions (`Array.hylo:188-199`).

6. **Jumps and distance.** None in the traits.

7. **Complexity requirements.** Only on derived operations and concrete members:
   `count()` "O(n), where n is the number of elements in `self`"
   (`Collection.hylo:33`); `Array.position(after:)` "O(1)" (`Array.hylo:255`).
   No requirement on `start_position`, `end_position` or the subscript.

8. **Size and finiteness.** `count()` is an extension, O(n); finiteness not
   specified. `Iterator` describes "a possibly unbounded list" (`Iterator.hylo:4`).

9. **Mutation axes.** In place: `MutableCollection` (inout subscript,
   `swap_at`). Swap is a separate requirement because two simultaneous `inout`
   projections of `x[i]` and `x[j]` would violate exclusivity
   (`[P2676]` §3.3 example: "`swap(&x[i], &x[j])` // ERROR: x[i] and x[j] may
   overlap; use index_swap"). Structural change: concrete methods only
   (`Array.append`, `pop_last`), no trait. Output/sink: none.

10. **Element access.** Through projections, never references. The `Collection`
    subscript is a `let` projection; `Array` implements `let` and `inout` bodies
    that `yield` the element in place after a bounds precondition
    (`Array.hylo:261-269`); `CollectionOfOne` yields its stored element
    (`CollectionOfOne.hylo:24-29`). A projection lasts until its last use at the
    call site; "Control comes back to the subscript once after the last use of the
    yielded projection" (`[HS] spec.md:1901`). The projected element cannot
    outlive the access to the collection, so there are no dangling element
    references to invalidate. *Analysis:* this is the C++ "reference" access
    category without storable references; it also covers notional parts (no proxy
    types needed, `[P2676]` §3.6.2).

11. **Slices and subsequences.** None in the library. The docs site's language
    tour nevertheless says "Passing a range of indices to any collection's
    subscript creates a slice. A slice is a projection of a sub-part of a
    collection that can be accessed for reading and or writing"
    (`[HD] docs/docs/user/language-tour/basic-types.mdx:195`) and shows
    `numbers[2 ..< 4]` (`:200`); no `Range` subscript exists in `[HO]`
    (a search for `Range<` in the library finds only `Range.hylo` and
    `Comparable.hylo:43`). See section C for the design.

12. **Laziness and ownership.** No adaptors. Collections are values; the
    non-consuming loop takes a fresh `let` access to the domain in each iteration,
    once to project the element and once to advance the position
    (`Emitter.swift:1356,1388,1413`).

13. **Safety.** `Array` subscript and `swap_at` trap via `precondition`
    ("position is out of bounds", `Array.hylo:263,267,277-278`); `CollectionOfOne`
    likewise (`CollectionOfOne.hylo:26`); `UTF8Array`'s checks are commented out
    pending a compiler issue (`UTF8Array.hylo:280-286`).

14. **Other axes.** None (no async, contiguity or segmentation traits). The C++
    interop notes aim to present a C++ range in Hylo "as a thing with Collection
    APIs rather than iterators" (`[HO] Docs/CPlusPlus.org:19-22`).

15. **Conformance table.**

    | Type | `Iterator` | `Collection` | `MutableCollection` | Position | Source |
    |---|---|---|---|---|---|
    | `Array<Element: SemiRegular>` | no | yes | yes | `Int` | `Array.hylo:2,244,274` |
    | `BoundedArray` | no | yes | yes (if `Element: Movable`) | `Int` | `BoundedArray.hylo:234,264` |
    | `UTF8Array` | no | yes | no | `Int` | `Core/String/UTF8Array.hylo:254` |
    | `CollectionOfOne` | no | yes | no | `Bool` | `Core/CollectionOfOne.hylo:14` |
    | `Range<Bound>` (strideable bound) | yes | no | no | — | `Core/Range.hylo:48-61` |
    | `String` | no | no | no | — | `Core/String.hylo:2,16,18` |
    | `BitArray` | no | no ("TODO: Make 'BitArray' conform to 'MutableCollection'") | no | — | `BitArray.hylo:67` |

    No lazy adaptors exist.

16. **Pain points and debates.** The library is small and the compiler that hosts
    it is being replaced by hylo-new, whose library has none of it yet (section A).
    `Range` is an `Iterator` rather than a `Collection`, so `for let i in 0 ..< n`
    is not the non-consuming form (*analysis* from `Range.hylo:48` and
    `Emitter.swift:1277-1283`; I did not check whether the type checker rewrites
    the introducer).

17. **Terminology.** *Position* (deliberately renamed from "Index" in 2023,
    `8f92dab7`); *Collection* = forward multipass with positions; *Iterator* =
    consuming single-pass generator (Rust sense, not C++ sense). `start_position`,
    `end_position`, `position(after:)` mirror Swift's `startIndex`, `endIndex`,
    `index(after:)`.

---

## C. Design writing: positions, projections and slices under mutable value semantics

This section reports what the Hylo authors' design documents say, which goes beyond
both implementations.

1. **Names and hierarchy.** The specification defines `for` over an `Iterable`
   trait with `make_iterator` (`[HS] spec.md:1827`); neither implementation has
   `Iterable` (`[HO]` uses `Collection`/`Iterator`, `[HN]` has no `for`). P2676R0
   mentions `ZipCollection`, `Slice<C>` and a `Dictionary` projection as
   applications of projections (`[P2676]` §3.6.2). `Docs/RemoteParts.md` sketches
   `Slice<Base: Collection, base_access: access = sink>` (`[HO] Docs/RemoteParts.md:46-53`).

2. **Required operations.** `Iterable.make_iterator()` and an iterator `next()`
   that yields `nil` at the end (`[HS] spec.md:1827`). Slicing subscript
   `subscript (in range: Range<Int>) : var Slice<Self, yielded>` with `let` and
   `inout` bodies (`[HO] Docs/RemoteParts.md:66-77`).

3. **Positions.** The new-compiler sketch keeps `Position is Regular` (equality
   only, `[HN] Docs/State-of-Generics.md:343`). The slice sketch's region is a
   `Range<Base.Index>` (`RemoteParts.md:51`), which in the earlier library requires
   `Comparable` bounds (`[HO] Core/Range.hylo:2`), so the design tacitly needs
   ordered positions for slicing while `Collection` does not require them
   (*analysis*). The doubly-linked-list paper argues for positions over
   references: replace pointers with "values that uniquely identify objects without
   conferring access to them", for example array offsets, and keep "stable element
   positions" (`[DLL]` §3 and Conclusion).

4. **Traversal model.** Specification: pull through an iterator; the head of the
   loop "tests whether the latest object projected by the loop's iterator matches
   the pattern" (`spec.md:1829`), i.e. the iterator projects rather than returns.
   Its example mutates elements with `for inout x: Int in things where x < 3`
   and desugars it to `var iterator = things.make_iterator()` and
   `if inout x: Int = iterator.next(), x < 3` (`spec.md:1836-1858`). *Analysis:* an
   iterator that projects `inout` elements of `things` while `things` is a separate
   `var` needs the iterator to hold a remote (projected) part of `things`; the
   specification does not say how.

5. **Direction.** Not specified in any design document I found.

6. **Jumps and distance.** Not specified.

7. **Complexity requirements.** Not specified.

8. **Size and finiteness.** Not specified.

9. **Mutation axes.** `inout` projections of elements and of slices; independent
   slices: "A collection can be projected into a pair of independent Slices that
   divide it at some position and can be mutated in distinct threads"
   (`[P2676]` §3.6.2). The concurrency tour sorts `inout ArraySlice<Element>`
   halves concurrently (`[HD] docs/docs/user/language-tour/concurrency.md:84-110`;
   `ArraySlice` does not exist in `[HO]`).

10. **Element access.** The core of the design. P2676R0: "A projection is an
    abstraction for access to a part of an object ... To support that sort of
    access without exposing references, Val provides projections in two forms:
    subscripts and computed properties" (§3.6). Accessor kinds and lifetimes:
    `inout` and `let` yield a part of `self` with result lifetime "bounded by
    lifetime of self"; `set` writes without exposing the previous value; `sink`
    consumes `self` and exposes an independent part (§3.6.1, table). The mechanism
    is inversion of control: the accessor calls the use site as a continuation, an
    idea the paper credits to John McCall of the Swift project (§3.6). The
    specification: "The yielded object is projected immutably in a `let` subscript
    implementation and mutably in an `inout` subscript implementation"
    (`[HS] spec.md:1923`). Projections can expose parts that are not stored
    ("ephemeral notional parts", the `Angle.degrees` example, §3.6.2), which the
    paper offers as the replacement for C++ proxy references: zip collections,
    matrix columns, slices, dictionary entries (§3.6.2 list). Conclusion: "Projections
    allow access to parts, including ephemeral ones, without introducing references"
    (§5).

11. **Slices and subsequences.** Slices are projections, not stored views: "A
    collection type C can have a slicing subscript that safely projects a region as
    an ephemeral Slice<C>. The slice contains the region's bounds and a projection
    of the collection itself" (`[P2676]` §3.6.2). The 2022-07-28 design session
    notes make the slice generic over the access to its base (`var base: remote
    base_access Base`), conditionally `Movable` only when the base is owned
    (`base_access == sink`), and let a `var` output type give a mutable slice even
    from an immutable array (`[HO] Docs/RemoteParts.md:1,43-61,63-94`). "Remote
    part (previously stored projection)" is the term for such a stored projection
    (`:3`). Nesting and position sharing are not specified.

12. **Laziness and ownership.** A slice or projection cannot escape the access it
    was derived from (lifetime "bounded by lifetime of self", `[P2676]` §3.6.1);
    only `sink` gives an independent result. *Analysis:* lazy adaptors over
    borrowed collections would therefore have to be projections or own their base;
    no design document discusses lazy adaptors.

13. **Safety.** Exclusivity ("Law of Exclusivity") is enforced statically, with
    unsafe constructs available behind an explicit `unsafe` marker (`[P2676]` §3.7,
    §5). Bounds behaviour of positions: not specified.

14. **Other axes.** Thread-splitting of slices (field 9).

15. **Conformance table.** Not applicable (design only).

16. **Pain points and debates.**
    - Specification, implementation and docs disagree on the loop protocol
      (`Iterable` versus `Collection`/`Iterator` versus nothing) and on whether
      slices exist (field 1; section B field 11).
    - A stored projection ("remote part") is needed for slices and iterators over
      borrowed collections, and its rules were still being worked out in 2022
      (`RemoteParts.md:21-22` lists warnings "the compiler should emit").

17. **Terminology.** *Projection* (neutral: borrowed access to a part, possibly
    computed); *remote part* (stored projection; nearest Swift analogue is a
    nonescapable `Span` or `Ref`); *position*. False friend: the specification's
    `Iterable` (makes an iterator over a re-iterable domain) versus Swift's 2026
    `Iterable` (borrowing, bulk, single-pass; `survey/swift.md` section G).

---

## How mutable value semantics changes protocol design (synthesis)

From the sources above (*analysis* except where cited):

- **No stored references, so no iterator-as-reference.** A C++ iterator both
  identifies a position and grants access. Hylo separates the two: positions are
  plain `Regular` values with no access rights (`Collection.hylo:8`), and access is
  granted only for the duration of a projection (`[P2676]` §3.6.1). This is the
  same separation SE-0065 made in Swift for performance (`survey/swift.md` section B,
  field 3), here required for safety. `[DLL]` generalises it to data structures:
  identify peers by values, not references.
- **Yield-once accessors replace reference returns.** `let`/`inout` subscript
  bodies `yield` exactly once (`[HO] Docs/Subscripts.md:3-4`); the element cannot
  outlive the access, so element invalidation by mutation is ruled out by
  exclusivity rather than documented.
- **Slices as projections.** A slice holds a projection of its base, not a copy or
  a pointer (`[P2676]` §3.6.2; `RemoteParts.md:46-53`). Mutable slices and
  disjoint slice pairs for threads follow from the same exclusivity rule.
- **Swap needs its own requirement.** Two overlapping `inout` projections are
  illegal, so permutation is a primitive (`swap_at`; `[P2676]` §3.3), giving a
  natural "permutable" level that Swift lacks.
- **Proxy types are unnecessary.** Computed parts are projected like stored ones
  (`[P2676]` §3.6.2), which removes the C++ proxy-reference problem (for example in
  `zip`).

## Lineage

- rs-stl: "Dave Abrahams ... Current design of library specially slice first design
  was his idea only" (`[RS] README.md:93-97`); it lists Swift's standard library,
  Hylo and Flux as motivations (`README.md:85-91`).
- Hylo sources: no file in `[HO]`, `[HN]`, `[HS]` or `[HD]` attributes the slice
  design to anyone. Searching for "Abrahams" finds only the contributor list
  ("interpreter, backend, language design", `[HD] docs/docs/contributing/community.mdx:58`).
  The slice-as-projection idea appears in P2676R0, whose first author is Abrahams
  (`[P2676]` header and §3.6.2), and in the 2022 session notes (`RemoteParts.md`),
  which name no authors.
- Swift's position model (SE-0065) also lists Abrahams as a co-author
  (`[SE]` `0065-collections-move-indices.md` header, see `survey/swift.md`). The
  rs-stl credit is therefore consistent with the documents, but no Hylo source
  states it.
- Difference from rs-stl as described in the seed digest (**secondary**,
  `survey/seed-flux-242.md`): rs-stl's `Slice<Whole>` never nests and positions are
  (possibly) `Ord`; Hylo's sketch does not address nesting and does not require
  ordered positions in `Collection`.

---

## Surprises

1. The current Hylo compiler has no `for` loop and its standard library has no
   collection, iterator or array type.
2. The earlier library never had bidirectional or random-access traits or a slice
   type, although the docs site's language tour describes slicing.
3. Positions need only equality (`Regular`), not order, unlike Swift and the
   proposed Flux model; yet the slice design uses `Range`, which needs order.
4. The earlier compiler chooses the protocol by binding introducer: `for let` uses
   `Collection`, `for var`/`for sink let` use `Iterator`.

## Disagreements between sources

1. Specification (`for` requires `Iterable.make_iterator`, `spec.md:1827`) versus
   the earlier implementation (`Collection` or `Iterator`, `Emitter.swift:1277-1290`)
   versus hylo-new (no `for`).
2. Specification example mutates through `for inout` (`spec.md:1803-1811`); the
   earlier implementation forms only `let` projections in non-consuming loops.
3. Docs site says any collection supports range subscripts producing slices
   (`basic-types.mdx:195`); no implementation provides one.
4. `Collection.Position` needs only equality, while the slice sketch's
   `Range<Base.Index>` needs `Comparable` bounds.

## Questions that usage data could answer

Hylo has no corpus of user code to measure, so these are questions for the other
languages' data that would inform Hylo's design:

1. What share of `Collection`-constrained generic functions (Swift) or
   forward-range templates (C++) compare positions with `<` (would `Regular`-only
   positions suffice)?
2. How often is an element mutated in place during a loop over a collection
   (`for inout` need), versus read-only loops and consuming loops?
3. How often do slices nest (a slice of a slice), and how often is a slice stored
   beyond the expression that created it (would a non-escaping projection suffice)?
4. How often is `swap` (or `swapAt`, `iter_swap`) called with two positions of the
   same collection, the case that needs a dedicated permutable primitive?
5. How often do generic algorithms need backward stepping or O(1) jumps, i.e.
   would Hylo's missing bidirectional and random-access levels be used?
6. How often are proxy-reference adaptors (`zip`, C++ `vector<bool>`) mutated
   through, the case projections are meant to replace?
7. How often is a collection split into two disjoint mutable parts (C++ two
   iterators into one container, Rust `split_at_mut`, Swift slicing then
   `withContiguousMutableStorage`)?
