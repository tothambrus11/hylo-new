# Elements of Programming (Stepanov and McJones): iterator and coordinate concepts

Workstream A, deep tier. Template: `CONVENTIONS.md`, adapted. EoP is a book of concepts
and algorithms, not a library, so fields about libraries, safety mechanisms and
conformance of real data structures are answered from the book's text where it speaks
to them, and marked "not applicable" or "not specified" otherwise.

## Sources

| Short name | Source | Version / checksum |
|---|---|---|
| EoP | A. Stepanov, P. McJones, *Elements of Programming*, authors' edition, Semigroup Press, first printing June 2019; free PDF `https://elementsofprogramming.com/eop.pdf` | SHA-256 `3393c7b5c90ad86ee16b5c827282d7f78ae7c4250840842c13e52e51483aa33f`; PDF created 2019-06-28 |
| Errata | `https://elementsofprogramming.com/eop-errata.pdf` | last edited 2019-06-17; "Authors' Edition, June 2019: None known" |
| Concepts | `https://elementsofprogramming.com/eop-concepts.pdf` (concept definitions extracted from the book) | used only to cross-check names |
| Notes | A. Stepanov, *Notes on Programming*, `http://stepanovpapers.com/notes.pdf` | page footer dated 12/24/2018 |
| Austern | M. H. Austern, "Segmented Iterators and Hierarchical Algorithms", `http://lafstern.org/matt/segmented.pdf` (6 pages; published in *Generic Programming*, LNCS 1766, 2000; the publication details are **unverified**, the PDF carries none) | |
| FM2GP | A. Stepanov, D. Rose, *From Mathematics to Generic Programming*, 2015 | **not accessed**: not freely available; `fm2gp.com` has only front matter |

Citation style: "§6.6 p.103" gives the section and the printed page number of the
authors' edition (the 2009 Addison-Wesley printing has different page numbers). All EoP,
Notes and Austern claims below are **verified** against those PDFs (converted with
`pdftotext -layout`) in this session, unless marked otherwise. Statements labelled
**analysis** are my own reading, not the authors'.

## Foundations: regular types and equality (EoP chapter 1)

- A type is regular "if and only if its basis includes equality, assignment, destructor,
  default constructor, copy constructor, total ordering, and underlying type" (§1.5 p.7;
  footnote 2: total ordering "or default total ordering"; footnote 3: underlying type is
  defined in chapter 12).
- "A procedure is regular if and only if replacing its inputs with equal objects results in
  equal output objects" (§1.6 p.8). The listed reasons for nonregular procedures include
  "A procedure returns a value depending on own state" (§1.6 p.9). An input stream's
  `successor` is the iterator instance of that reason.
- Concepts carry three kinds of requirement: "A procedure using a type depends on
  syntactic, semantic, and complexity properties of the computational basis of the type"
  (§1.7 p.10). This is why EoP can define concepts that differ only by an axiom or a cost
  (below).

**Role of equality in the iterator concepts (analysis, from the cited definitions).**
Every iterator concept starts from `Regular(T)` (§6.1 p.88, §6.2 p.89), so iterators always
have equality. Equality does three jobs:

1. **Range termination.** A bounded range `[f, l)` is traversed with `while (f != l)`; its
   definition requires `successor^k(f) = l` for some k (§6.3 p.91). The limit is a value of
   the same type as `f`: there is no separate sentinel type.
2. **Distinguishing single pass from multipass.** For `Iterator`, "i = j does not imply
   successor(i) = successor(j)" (§6.2 p.89); `ForwardIterator` adds exactly
   "regular unary function(successor)" (§6.6 p.103). The single-pass/multipass split is
   stated *in terms of equality*.
3. **Cycle-freedom and identity of positions.** A counted range requires
   `successor^i(f) ≠ successor^j(f)` for `0 ⩽ i < j ⩽ n` (§6.3 p.91). For bidirectional
   iterators equality is injective under `successor` (Lemma 6.14, §6.8 p.108).

Total ordering is part of regularity, yet the iterator order `<` is required only for
`RandomAccessIterator`, where it must agree with traversal order (§6.9 p.109). Weaker
iterators have the specification-only relation `≺` ("precedes"), and "there is often no
effective way to write code implementing ≺ ... there is no efficient way to determine
whether one node precedes another in a linked structure" (§6.3 p.93). Separately, "Even
when an iterator type has no natural total ordering, it should provide a default total
ordering: for example, by treating the bit pattern as" an integer (§12.1 p.213). EoP thus
distinguishes a *default* order (any total order, for sorting and sets) from a
*traversal-consistent* order (`<` coinciding with `≺`). Stepanov's Notes make the same
distinction, quoted under "Related Stepanov/Austern material".

---

## Family 1: chapter 6 iterator concepts

1. **Names and hierarchy.**
   `Readable` (access) and the traversal concepts `Iterator` → `ForwardIterator` →
   {`IndexedIterator`, `BidirectionalIterator`} → `RandomAccessIterator`, where
   `RandomAccessIterator(T) ≜ IndexedIterator(T) ∧ BidirectionalIterator(T) ∧
   TotallyOrdered(T) ∧ ...` (§6.9 p.109; Figure 6.1 p.111 draws It → FI → {II, BI} → RI).
   Range properties: weak range `⟦f, n⟧`, counted range, bounded range `[f, l)`, each
   half-open or closed, and their "readable" variants (§6.3 p.90-92, §6.4 p.93).
   Access concepts `Writable` and `Mutable` come in chapter 9 (family 4 here).
   **Why `IndexedIterator` and `BidirectionalIterator` are independent refinements.**
   `IndexedIterator` adds constant-time `+` and `−` (§6.7 p.107); `BidirectionalIterator`
   adds constant-time `predecessor` (§6.8 p.107-108). Neither implies the other. The
   text's motivation for bidirectional is "There are situations in which indexing is not
   possible, but we have the ability to go backward" (§6.8 p.107), with doubly linked
   lists as the model (§12.2 p.216). For indexed iterators the motivation is that
   `partition_point`, `lower_bound` and `upper_bound` "dominate linear search" only if
   adding an integer and subtracting iterators "are fast" (§6.7 p.107). Theorem 6.1
   (§6.9 p.110) says random access adds nothing beyond indexed whenever the range start is
   known: "For any procedure defined on an explicitly given range of random-access
   iterators, there is another procedure defined on indexed iterators with the same
   complexity", by pairing a base iterator with an integer; "In practice, we have found
   that there is no performance penalty for using the weaker concept" (p.110). The cost
   shows up concretely in rotate, where the indexed version "costs an extra addition or
   two" (§10.4 p.177). The book names no model that is indexed but not bidirectional
   (**analysis**: I found none in the text; an iterator over a computed sequence that
   offers `f + n` but not `predecessor` would be one).

2. **Required operations.**

   | Concept | Adds | Source |
   |---|---|---|
   | `Readable(T)` | `Regular(T)`, `ValueType(T)` regular, `source : T → ValueType(T)` (partial) | §6.1 p.88 |
   | `Iterator(T)` | `Regular(T)`, `DistanceType(T)` integer, `successor : T → T`, "successor is not necessarily regular" | §6.2 p.89 |
   | `ForwardIterator(T)` | `regular unary function(successor)`: no new operations | §6.6 p.103 |
   | `IndexedIterator(T)` | `+ : T × DistanceType → T`, `− : T × T → DistanceType`, both constant time | §6.7 p.107 |
   | `BidirectionalIterator(T)` | `predecessor : T → T`, constant time, inverse of `successor` where defined | §6.8 p.108 |
   | `RandomAccessIterator(T)` | Indexed ∧ Bidirectional ∧ `TotallyOrdered(T)`, `i < j ⇔ i ≺ j`, `DifferenceType`, `+`/`−` with negative offsets, constant-time `<` and iterator−integer | §6.9 p.109-110 |

   Derived for every `Iterator`: `increment(x)`, `f + n` on a weak range (linear), `l − f`
   on a bounded range (linear), both "defined inductively in terms of successor"
   (§6.2 p.89, §6.3 p.90-92); `l − n` for bidirectional (§6.8 p.108). The text cautions
   that "Because successor may not be regular, subtraction should be used only in
   preconditions or in situations in which we only want to compute the size of a bounded
   range" (§6.3 p.91).

3. **Positions.**
   The iterator *is* the position: "Iterators are a family of concepts that abstract
   different aspects of addresses" (§6.1 p.87). Type: any regular type. Equality always;
   traversal-consistent `<` only for random access (see Foundations). Validity is not
   checkable: "The concept does not provide a definition-space predicate to determine
   whether successor is defined for a particular object ... Validity of the use of
   successor in an algorithm must be derivable from preconditions" (§6.2 p.89; the same for
   `source`, §6.1 p.88). For single-pass iterators, after `successor(i)` "i and any iterator
   equal to it may no longer be well formed" (§6.2 p.89). Operations on two iterators are
   "defined only when they belong to the same range" (§6.9 p.110). Whether a position is
   meaningful without its container: not specified in chapter 6, which deliberately
   separates iterators from ownership ("Collections themselves were not viewed as
   objects", ch. 12 intro p.207). Invalidation by structural change is discussed only for
   composite objects (family 5).

4. **Traversal model.**
   Pull, with read (`source`) and advance (`successor`) separate. **Single pass**
   (`Iterator`): `successor` is a pseudotransformation, "some one-pass algorithms do not
   require regularity of traversal, and some models, such as input streams, do not
   provide regularity of traversal" (§6.2 p.88-89). Practical consequences spelled out in
   the text: `find_adjacent_mismatch` must copy the previous value "because we cannot apply
   source to an iterator after successor has been applied to it" (§6.4 p.100);
   `for_each_n` must return the final iterator "because the lack of regularity of
   successor means that it could not be recomputed" (§6.4 p.98). **Multipass**
   (`ForwardIterator`): "Making successor regular allows us to pass through the same range
   more than once and to maintain more than one iterator into the range" (§6.6 p.103).
   Multipass is expressed by copying an iterator (regular types copy) and relying on the
   regularity axiom. "Iterator and ForwardIterator differ only by an axiom; there are no
   new operations" (§6.6 p.103), so the distinction is not checkable from signatures.

5. **Direction.**
   Backward movement of a position (`predecessor`). Double-ended consumption is not a
   separate concept. Reversal requires `BidirectionalIterator`: the reverse adapter maps
   `successor` to `predecessor` and `source` to `source ∘ predecessor` (§6.8 p.109,
   footnote 10: "In STL this is called a reverse iterator adapter"). Reversal without
   multipass is not modelled.

6. **Jumps and distance.**
   `f + n` and `l − f` exist for all iterators (linear) and are constant time from
   `IndexedIterator` on (§6.7 p.107). Negative offsets and `<` only for
   `RandomAccessIterator` (§6.9 p.109-110). `DistanceType` is required even of single-pass
   iterators (§6.2 p.89). For forward iterators, bisection still pays off when predicates
   are expensive: "the total number of successor operations performed by the algorithm is
   less than or equal to the size of the range" (Lemma 6.12, §6.7 p.107), and Lemma 6.13
   gives the break-even cost ratio (corrected in the errata).

7. **Complexity requirements.** Quoted:
   - `source`: "as fast as any other way of accessing this data ... approximately equal to
     the cost of dereferencing an ordinary pointer" (§6.1 p.88).
   - `successor`: "An iterator provides as fast a linear traversal through an entire
     collection of data as any other way of traversing that data" (§6.2 p.90).
   - `IndexedIterator`: "+ takes constant time", "− takes constant time"; "This concept
     differs from ForwardIterator only by strengthening complexity requirements"
     (§6.7 p.107).
   - `BidirectionalIterator`: "predecessor takes constant time" (§6.8 p.108).
   - `RandomAccessIterator`: "< takes constant time", "− between an iterator and an integer
     takes constant time" (§6.9 p.110).
   - Summary: "the three concepts iterator, forward iterator, and indexed iterator differ
     not by their operations but only by their semantics and complexity" (§6.10 p.111).
   No documented exceptions and no caches: adaptors such as filter are not in the book.

8. **Size and finiteness.**
   No size concept on iterators. A weak range `⟦f, n⟧` permits cycles; counted and bounded
   ranges forbid them (§6.3 p.90-91). Infinite traversals appear only as weak ranges whose
   orbit is cyclic, as in chapter 2. Size of a range is `n` or `l − f` (Lemma 6.7, §6.3
   p.93). Collections and their `size` appear in chapter 12.

9. **Mutation axes.** Covered by chapter 9 (family 4) and chapter 8 (family 3).
   Structural change is not an iterator concept; it belongs to composite objects
   (chapter 12).

10. **Element access.** `source` returns a value or constant reference ("its result can be
    passed to a procedure by value or by constant reference", §6.1 p.88). Proxies are not
    discussed. For single-pass iterators `source` may not be applied after `successor`
    (§6.4 p.93).

11. **Slices and subsequences.** A subrange is a pair of iterators of the same type
    ("If i ∈ [f, l), both [f, i) and [i, l) are bounded ranges", Lemma 6.4, §6.3 p.92), so
    sub-ranges always share positions with the whole and nest freely. `bounded_range<I>`
    in chapter 12 packages such a pair (family 5).

12. **Laziness and ownership.** Not applicable: no adaptors other than the reverse adapter
    (§6.8 p.109) and the indexed-to-random-access adapter (§6.9 p.110). Iterators do not
    own data. Thread safety is not discussed.

13. **Safety.** Out-of-range use is outside the definition space; the book states
    preconditions and provides no checks (field 3).

14. **Other axes.** Contiguity: no concept (**analysis**: the random-access iterator
    "provide[s] the full power of computer addresses", §6.9 p.109, but nothing promises
    adjacent memory). Segmentation: none (see Austern below). Parallel splitting: none;
    balanced reduction (§11.2) is sequential.

15. **Conformance table.** From the book's own examples:

    | Model | Concept | Source |
    |---|---|---|
    | input stream | `Iterator` (single pass) | §6.1 p.87-88, §6.2 p.89 |
    | singly linked list | `ForwardIterator` (linked) | §6.1 p.88, §12.2 p.216 |
    | doubly linked list | `BidirectionalIterator` (linked) | §6.1 p.88, §12.2 p.216 |
    | array, pointer | `RandomAccessIterator` | §6.1 p.88, §12.1 p.209 |
    | unsigned integer type | `Iterator` (its own distance type) | §6.2 p.90 |
    | extent-based sequences (single-extent, segmented) | random access ("provide random access") | §12.2 p.218 |

16. **Pain points and debates.** Within the book: "Our treatment of iterators is a further
    refinement of the one in Stepanov and Lee [1995] but differs from it in several
    aspects" (§6.1 p.87, footnote 1). Gaps relative to later designs (**analysis**): no
    sentinel type distinct from the iterator; no output-only or proxy-reference story beyond
    `Writable`; `Mutable` requires `deref : T → ValueType(T)&` (§9.1 p.148), which excludes
    proxy iterators (zip, packed bits) from every mutative algorithm; no contiguity, no
    segmentation, no sized-but-not-indexed level.

17. **Terminology.**

    | EoP term | Neutral term | False friends |
    |---|---|---|
    | iterator | position (address-like) | Rust/Python/Julia "iterator" = a whole single-pass sequence |
    | `Iterator` (weakest) | single-pass position | C++ `input_iterator` (also has `*`); EoP splits reading into `Readable` |
    | `ForwardIterator` | multipass position | identical name in C++ but C++ adds reference-type requirements |
    | `IndexedIterator` | O(1) offset and distance, no backward step, no order | absent from C++/STL; Swift `RandomAccessCollection` requires bidirectional |
    | `source`, `sink`, `deref` | read, write, read-write reference | C++ `*it` merges all three |
    | weak / counted / bounded range | (f, n) maybe cyclic / (f, n) acyclic / [f, l) | C++20 "counted range" (`views::counted`) ≈ EoP counted; C++ "bounded range" sometimes means sized |
    | limit | end position | Flux `end_pos`, Swift `endIndex` |

---

## Family 2: chapter 7 coordinate structures

1. **Names and hierarchy.** `BifurcateCoordinate` → `BidirectionalBifurcateCoordinate`
   (§7.1 p.113, §7.2 p.117); mentioned but not defined: `WeakBifurcateCoordinate`, for
   structures where "application of left successor and right successor change the shape of
   the underlying binary tree" (§7.1 p.114). Chapter 8 adds `LinkedBifurcateCoordinate` →
   `EmptyLinkedBifurcateCoordinate` (§8.4 p.142). "Coordinate structure" is a *concept
   schema*: "one or more coordinate types, zero or more value types, one or more traversal
   functions, and zero or more access functions" (§7.3 p.122). Iterators are one instance;
   a readable indexed iterator is a coordinate structure with two coordinate types
   (iterator and distance type), traversal functions `+` and `−`, and access function
   `source` (§7.3 p.122).

2. **Required operations.** `BifurcateCoordinate`: `Regular`, `WeightType`, `empty`,
   `has_left_successor`, `has_right_successor`, `left_successor`, `right_successor`, and the
   axiom that a successor is never empty (§7.1 p.113). Bidirectional: `has_predecessor`,
   `predecessor`, with axioms tying it to the successors (§7.2 p.117).

3. **Positions.** The coordinate is the position; regular, with equality. Termination uses
   the `has_*` predicates rather than a limit: "With bifurcate coordinates, there are many
   positions at which branches end. Therefore it is more natural to introduce the
   predicates" (§7.1 p.114). Shape property `tree(x)` (finite, acyclic, unique paths)
   "serves the same purpose for the algorithms in this chapter as the properties of being
   a bounded or counted range served in Chapter 6" (§7.1 p.115).

4. **Traversal model.** Recursive (stack) traversal for `BifurcateCoordinate`; iterative
   constant-space traversal via the `traverse_step` machine for the bidirectional
   refinement (§7.2 p.118-121). All operations are regular in the book ("This is different
   from the Iterator concept, where the most fundamental algorithms, such as find, do not
   require regularity of successor", §7.1 p.114), so multipass is assumed.

5. **Direction.** `predecessor` (parent link). Linearising a tree into an iterator in a
   chosen order is left as Project 7.2 (§7.2 p.121).

6. **Jumps and distance.** Not applicable.

7. **Complexity requirements.** Not stated for the bifurcate operations.

8. **Size and finiteness.** `weight` and `height` computed by traversal; finiteness is part
   of `tree(x)` (§7.1 p.114-115).

9. **Mutation axes.** Relinking in §8.4 (`set_left_successor`, `set_right_successor`);
   values via the access concepts.

10. **Element access.** `source` on `Readable` coordinates (`readable tree`, §7.2 p.121).

11. **Slices and subsequences.** A subtree is a coordinate.

12. **Laziness and ownership.** Coordinates do not own; "Coordinate structures abstract the
    navigational aspects of data structures, whereas composite objects ... abstract storage
    management and ownership. Multiple coordinate structures can describe the same set of
    objects" (§7.3 p.122).

13. **Safety.** Preconditions only.

14. **Other axes.** Not applicable.

15. **Conformance table.** Binary trees with or without parent links (§7.2 p.117).

16. **Pain points and debates.** Recursive traversal needs stack proportional to height
    and cannot traverse two trees concurrently (§7.2 p.117), which motivates parent links;
    link reversal (§8.4) avoids both at the price of temporary mutation.

17. **Terminology.** "Coordinate" generalises "iterator"; Stepanov's Notes say his Ada-era
    iterator-like abstraction was "called coordinate at the time" (Notes, Lecture 13
    p.131).

---

## Family 3: chapter 8 linked iterators

1. **Names and hierarchy.** `ForwardLinker`, `BackwardLinker`, `BidirectionalLinker =
   ForwardLinker ∧ BackwardLinker` (§8.1 p.132). The concept is on a *linker object*, not on
   the iterator, "to allow different linkings of the same data structure", for example
   omitting predecessor maintenance until a final pass (§8.1 p.131-132).

2. **Required operations.** A forward linker `s : I × I → void` with `s(i, j)` establishing
   `successor(i) = j`; a backward linker establishes `i = predecessor(j)` (§8.1 p.132).
   `IteratorType(S)` is a `ForwardIterator` or `BidirectionalIterator`.

3. **Positions.** Linked iterators; "disjointness and all other properties of ranges can
   change over time on linked iterators" (§8.1 p.132). Disjoint singly linked ranges may
   share the limit `nil` (p.132).

4. **Traversal model.** As for forward/bidirectional iterators, plus relinking. A *link
   rearrangement* takes pairwise disjoint linked ranges and returns pairwise disjoint
   ranges with the same iterators, each designating the same object with the same value
   (§8.2 p.133).

5. **Direction.** `BackwardLinker` maintains predecessors. Stepanov's Notes: "most
   algorithms for linked iterators do not benefit from a set_predecessor function"
   (Notes, Lecture 22 p.184).

6. **Jumps and distance.** Not applicable.

7. **Complexity requirements.** Not stated for linkers; link rearrangements perform no
   element assignments.

8. **Size and finiteness.** Counted or bounded ranges.

9. **Mutation axes.** Structural change of *traversal* (relinking) without changing values;
   this is a third mutation axis beside value mutation (chapter 9) and composite-object
   insert/erase (chapter 12).

10. **Element access.** `source`/`deref` unchanged by relinking: objects stay in place.

11. **Slices and subsequences.** Ranges.

12. **Laziness and ownership.** Not applicable.

13. **Safety.** Preconditions only.

14. **Other axes.** Not applicable.

15. **Conformance table.** Singly linked lists (forward linker), doubly linked lists
    (bidirectional linker, or forward-only relinking with a final predecessor fix-up)
    (§8.1 p.131-132).

16. **Pain points and debates.** Not discussed.

17. **Terminology.** "Linker" has no common counterpart elsewhere; C++ `splice` is the
    nearest library operation (§12.2 p.217 names splicing as a link rearrangement).

---

## Family 4: chapter 9 access concepts (`Readable`, `Writable`, `Mutable`)

1. **Names and hierarchy.** Three kinds of access: "reading, writing, or both" (§6.1
   p.87). `Readable` (§6.1 p.88), `Writable`, `Mutable ≜ Readable ∧ Writable ∧ ...`
   (§9.1 p.147-148). Orthogonal to traversal.

2. **Required operations.** `Writable`: `ValueType`, and `sink(x) ← v` is well formed;
   "The only use of sink(x) justified by the concept Writable is on the left side of an
   assignment" (§9.1 p.147). `Mutable`: `sink` defined iff `source` defined, `aliased(x, x)`,
   and `deref : T → ValueType(T)&` (§9.1 p.148).

3. **Positions.** Same as the traversal concept they combine with.

4. **Traversal model.** **Asymmetry between reading and writing**: `source` is regular and
   repeatable, but "assignment to sink(j) is not repeatable: A call to successor must
   separate two assignments through an iterator. The asymmetry ... allows models, such as
   output streams, that are not buffered" (§9.1 p.148-149). "Only multipass algorithms both
   read from and write to the same range. Thus for mutable ranges we require at least
   forward iterators" (§9.1 p.149).

5. **Direction.** Copying backward requires bidirectional input and output (field 15 of
   the algorithm table).

6. **Jumps and distance.** Not applicable.

7. **Complexity requirements.** "For a mutable iterator, replacing source(x) or sink(x)
   with deref(x) does not affect a program's meaning or performance" (§9.1 p.148).

8. **Size and finiteness.** Not applicable.

9. **Mutation axes.** In-place value mutation (`Mutable`); write-only output (`Writable` +
   `Iterator`); swap via `exchange_values`, which requires `Mutable` (§9.4 p.162). There
   is no swap-only ("permutable") concept: every rearrangement needs `Mutable`, hence a
   real reference. Overlap rule for copying: "if an iterator within an input range is
   aliased with an iterator within an output range, the algorithm may not apply source to
   the input iterator after applying sink to the output iterator" (§9.2 p.149).

10. **Element access.** `deref` returns a true reference (`ValueType(T)&`).

11. **Slices and subsequences.** Not applicable.

12. **Laziness and ownership.** Not applicable.

13. **Safety.** Preconditions only.

14. **Other axes.** Not applicable.

15. **Conformance table.** Output streams: `Writable` + `Iterator` (§9.1 p.149); pointers to
    non-const objects: `Mutable` + `RandomAccessIterator`.

16. **Pain points and debates.** Jerry Schwarz's suggestion of `store(v, x)` instead of
    `sink(x) ← v` is recorded as "potentially more elegant" (§9.1 p.148, footnote 1).
    **Analysis**: requiring `deref` to return `ValueType&` rules out proxy references, the
    problem Flux's `swap_at`/permutable level addresses (`survey/seed-flux-242.md`).

17. **Terminology.** `source`/`sink`/`deref` map onto Rust's `&T`/write-only/`&mut T` and
    C++'s `*it` used as rvalue/lvalue.

---

## Family 5: chapter 12 composite objects

1. **Names and hierarchy.** `Linearizable` → `Sequence` (a composite-object concept whose
   range elements are its parts) (§12.1 p.211, p.214). Composite object is a concept
   *schema* defined by connectedness, noncircularity, disjointness and ownership
   (§12.1 p.214). Dynamic sequences are classified, not given concepts: "we do not define a
   corresponding concept for constant-size sequences ... Similarly, we do not define a
   concept for a fixed-size sequence" (§12.2 p.214-215). Type function
   `UnderlyingType(T)` (§12.3 p.221).

2. **Required operations.** `Linearizable(W)`: `Regular`, `IteratorType`, `ValueType`,
   `SizeType`, `begin`, `end`, `size = end − begin`, `empty = (begin = end)`, and
   `w[i] = deref(begin(w) + i)` (§12.1 p.211). `Sequence` adds that every `deref(i)` in
   `[begin, end)` is a part of `s`, and lexicographic `=` and `<` (§12.1 p.214).

3. **Positions.** Iterators of `IteratorType(W)`. Invalidation by category: linked
   structures have permanently placed parts, and constant-time insert/erase "do not
   invalidate iterators" (§12.2 p.216); in extent-based structures "Insert and erase
   invalidate certain iterators following specific rules for each implementation; in other
   words, no element is permanently placed" (§12.2 p.218), and reallocation "invalidates all
   the iterators pointing into the array" (§12.2 p.219).

4. **Traversal model.** Via the iterator type.

5. **Direction.** Via the iterator type; singly linked lists: forward; doubly linked:
   bidirectional (§12.2 p.216).

6. **Jumps and distance.** `w[i]` is "linear for forward and bidirectional iterators and
   constant for indexed and random-access iterators" (§12.1 p.211).

7. **Complexity requirements.** "empty always takes constant time, even when size takes
   linear time" (§12.1 p.211). Insert/erase costs per category (§12.2 p.216-219): singly
   linked O(1) after an iterator, linear before; doubly linked O(1) anywhere;
   extent-based O(n) in the middle, amortized O(1) at the back (and front for double-ended
   or circular). Growth by a multiplicative factor; "Our experiments suggest a factor of 2"
   (§12.2 p.219).

8. **Size and finiteness.** Finite; `size` possibly linear (see 7).

9. **Mutation axes.** Insertion and erasure specified by index arithmetic on the value
   (§12.2 p.215); splicing as a cross-list link rearrangement (p.217); capacity and
   `reserve` for single-ended/circular arrays (p.219).

10. **Element access.** Parts are owned; equal but not identical sequences have different
    `begin` but equal `source(begin)` ("projection regularity", §12.1 p.214).

11. **Slices and subsequences.** `bounded_range<I>` models `Linearizable` but is not a
    container; its equality compares the iterator pair, not the elements (§12.1 p.211-213):
    "If W is not a container but just a description of a range owned by another data
    structure, range equality is its correct equality" (p.213).

12. **Laziness and ownership.** Ownership is the defining difference between a
    `Sequence` and a `Linearizable` view. `UnderlyingType(T)` has the same layout as `T`'s
    header but does not own remote parts, so rearrangements can move headers without
    copying (§12.3 p.221-223).

13. **Safety.** Preconditions (`0 ⩽ i < size(w)` for `w[i]`, §12.1 p.211).

14. **Other axes.** **Container classification** (§12.2 p.215-220):

    | Category | Variety | Iterator | Notes |
    |---|---|---|---|
    | linked | singly: basic, circular, first-last | linked forward | trade-offs: one-word header, simple iterator, back insert (table p.216) |
    | linked | doubly: circular, dummy node, two-pointer header | linked bidirectional | header size, simple iterator, remote-to-local links, permanent limit (table p.217) |
    | extent-based | single-extent: single-ended, double-ended, circular | random access ("provide random access", p.218) | circular has a larger, slower iterator (table p.219) |
    | extent-based | segmented: single-extent index, segmented index, slanted index | random access | "Checking for the end of the extent makes the iterator traversal functions slower" (p.219) |

    Segmentation is acknowledged as a cost but not exposed in the iterator interface (see
    Austern).

15. **Conformance table.** `array_k<k, T>` models `Sequence` (§12.1 p.211, p.214);
    `bounded_range<I>` models `Linearizable` only (p.211).

16. **Pain points and debates.** "We do not know how to implement a proper initializing
    constructor that avoids the automatically generated default construction of every
    element of the array" (§12.1 p.209). Links from remote parts to the header make
    rearrangement costly (§12.2 p.217, §12.3 p.221 footnote 7).

17. **Terminology.** EoP "sequence" means an owning container with linear coordinate
    structure; Flux/Swift "sequence" means a (possibly single-pass) traversable;
    "linearizable" ≈ a range/view with `begin`/`end`.

---

## Algorithm families against the weakest concept they require

This is the input the measurement spec asked for. "Weakest concept" is taken from the
`requires` clauses of the book's code. Pages are the authors' edition. "Buffer" means an
extra buffer iterator type `B`. Where several algorithms solve the same problem, each is
listed with its concept and cost, because the book treats that choice as the important one.

| Family | Algorithm(s) | Weakest traversal | Access | Range kind | Notes | Source |
|---|---|---|---|---|---|---|
| Visit | `for_each`, `for_each_n` | `Iterator` | `Readable` | bounded / weak | `_n` returns the final iterator because it "could not be recomputed" | §6.4 p.93-98 |
| Linear search | `find`, `find_if`, `find_if_not`, quantifiers, `find_n`, `find_if_unguarded` | `Iterator` | `Readable` | bounded / weak / sentinel | unguarded: sentinel precondition removes one test | §6.4 p.94-99 |
| Count | `count_if`, `count` | `Iterator` | `Readable` | bounded | counter may be any iterator | §6.4 p.95 |
| Reduce | `reduce_nonempty`, `reduce`, `reduce_nonzeroes` | `Iterator` | none (`fun` takes the iterator) | bounded | partially associative op | §6.4 p.96-98 |
| Balanced reduce | `reduce_balanced` (binary counter) | `Iterator` | none | bounded | single pass yet balanced tree; may add linear extra work when n ≠ 2^k | §11.2 p.197-198 |
| Pairwise compare | `find_mismatch`, `lexicographical_equal/compare/less` | `Iterator` (both) | `Readable` | bounded | | §6.4 p.99; §7.4 p.124-127 |
| Adjacent compare | `find_adjacent_mismatch`, `relation_preserving`, `increasing_range`, `partitioned` | `Iterator` | `Readable` | bounded | copies previous value | §6.4 p.100; §6.5 p.100-102 |
| Adjacent compare (no copy) | `find_adjacent_mismatch_forward` | `ForwardIterator` | `Readable` | bounded | can return both iterators of the pair | §6.6 p.103 |
| Bisection | `partition_point_n`, `lower_bound_n`, `upper_bound_n` | `ForwardIterator` | `Readable` | counted | O(log n) predicate calls, ≤ n successors; pays off on forward iterators only if predicates cost more than successor (Lemma 6.13) | §6.6 p.104-107 |
| Bisection on bounded range | `partition_point` | `ForwardIterator` | `Readable` | bounded | adds n successors for `l − f` | §6.6 p.104, §6.7 p.107 |
| Bisection dominating linear search | same | `IndexedIterator` | `Readable` | | "we need to ensure that adding an integer to an iterator and subtracting an iterator from an iterator are fast" | §6.7 p.107 |
| Backward search | `find_backward_if`, palindrome (ex. 6.9) | `BidirectionalIterator` | `Readable` | bounded | | §6.8 p.108-109 |
| Random-access-only algorithms | none needed when range start known | `IndexedIterator` suffices | | | Theorem 6.1 | §6.9 p.110 |
| Tree traversal (recursive) | `weight_recursive`, `height_recursive`, `traverse_nonempty`, `bifurcate_isomorphic_nonempty`, `bifurcate_equivalent_nonempty` | `BifurcateCoordinate` | `Readable` for equivalence | tree | stack ∝ height | §7.1 p.115-116; §7.4 |
| Tree traversal (iterative, O(1) space) | `traverse_step`, `reachable`, `weight`, `height`, `traverse`, `bifurcate_isomorphic`, `bifurcate_equivalent`, `bifurcate_compare` | `BidirectionalBifurcateCoordinate` | `Readable` for equivalence/compare | tree | | §7.2 p.118-121; §7.4 p.123-129 |
| Link rearrangement | `split_linked`, `combine_linked_nonempty`, `reverse_append`, `partition_linked`, `merge_linked_nonempty`, `sort_linked_nonempty_n` | `ForwardIterator` + `ForwardLinker` | `Readable` for partition/merge/sort | bounded / counted | no element assignments | §8.2-8.3 p.133-141 |
| Tree link reversal | `tree_rotate`, `traverse_rotating`, `traverse_phased_rotating` | `EmptyLinkedBifurcateCoordinate` | | tree | O(1) extra space, temporary relinking | §8.4 p.142-146 |
| Copy forward | `copy`, `copy_bounded`, `copy_n` | `Iterator` in, `Iterator` out | `Readable` in, `Writable` out | bounded / counted | | §9.2 p.150-152 |
| Copy backward | `copy_backward` | `BidirectionalIterator` both | `Readable` / `Writable` | bounded | overlap direction | §9.2 p.153 |
| Reverse copy | `reverse_copy` / `reverse_copy_backward` | Bidirectional in + Iterator out / Iterator in + Bidirectional out | `Readable` / `Writable` | bounded | | §9.2 p.154-155 |
| Predicate copy | `copy_select`, `copy_if`, `split_copy`, `partition_copy` | `Iterator` | `Readable` / `Writable` | bounded | | §9.3 p.155-158 |
| Merge copy | `combine_copy`, `merge_copy` / `..._backward` | `Iterator` / `BidirectionalIterator` | `Readable` / `Writable` | bounded | | §9.3 p.158-162 |
| Swap ranges | `swap_ranges`, `_bounded`, `_n` | `ForwardIterator` both | `Mutable` | bounded / counted | | §9.4 p.162-164 |
| Reverse swap ranges | `reverse_swap_ranges...` | Bidirectional + Forward | `Mutable` | | | §9.4 p.164-166 |
| Permutation cycles | `cycle_to`, `cycle_from` | **none** (traversal by a transformation) | `Mutable` | orbit | "we do not need any traversal functions, because the transformation f performs the traversal" | §10.2 p.170-171 |
| Reverse in place | `reverse_n_indexed` / `reverse_indexed` | `IndexedIterator` | `Mutable` | counted / bounded | | §10.3 p.172; §10.5 p.183 |
| | `reverse_bidirectional`, `reverse_n_bidirectional` | `BidirectionalIterator` | `Mutable` | bounded | | §10.3 p.173 |
| | `reverse_n_with_buffer` | `ForwardIterator` + bidirectional buffer | `Mutable` | counted | 2n assignments | §10.3 p.173-174 |
| | `reverse_n_forward` | `ForwardIterator` | `Mutable` | counted | divide and conquer, log stack, O(n log n) | §10.3 p.174-175 |
| | `reverse_n_adaptive`, `reverse_n_with_temporary_buffer` | `ForwardIterator` + buffer | `Mutable` | counted | memory adaptive | §10.3 p.175; §10.5 p.184 |
| Rotate | `rotate_indexed_nontrivial` / `rotate_random_access_nontrivial` | `IndexedIterator` / `RandomAccessIterator` | `Mutable` | bounded | n + gcd(n, k) assignments | §10.4 p.177-179; Table 10.1 p.186 |
| | `rotate_bidirectional_nontrivial` | `BidirectionalIterator` | `Mutable` | | 3n or 3(n − 1) | §10.4; Table 10.1 |
| | `rotate_forward_nontrivial` | `ForwardIterator` | `Mutable` | | 3(n − gcd(n, k)) | §10.4; Table 10.1 |
| | `rotate_with_buffer_nontrivial` / `_backward_` | Forward / Bidirectional + buffer | `Mutable` | | n + (n − k) / n + k | §10.4 p.182-183; Table 10.1 |
| Partition | `partition_semistable` | `ForwardIterator` | `Mutable` | bounded | | §11.1 p.190-191 |
| | `partition_bidirectional` | `BidirectionalIterator` | `Mutable` | bounded | fewer assignments | §11.1 p.191-192 |
| Stable partition | `partition_stable_with_buffer`, `partition_stable_n`, `partition_stable_iterative` | `ForwardIterator` (+ buffer) | `Mutable` | counted / bounded | n log n assignments; iterative via `reduce_balanced` | §11.1 p.193-195; §11.2 p.195-199 |
| Merge, stable sort | `merge_n_with_buffer`, `sort_n_with_buffer`, `merge_n_adaptive`, `sort_n_adaptive`, `sort_n` | `ForwardIterator` (+ buffer) | `Mutable` | counted | "stable sort that works for forward iterators: the weakest concept that allows rearrangements" | §11 intro p.189; §11.3 p.199-205 |
| Sequence ops | `size`, `w[i]` on `Linearizable` | `Iterator` | | | linear unless indexed | §12.1 p.211 |

**What this means for "capability required by the operation" (analysis).**

1. The weakest concept is a property of an *algorithm*, not of an *operation*. Reverse has
   five algorithms (indexed, bidirectional, forward with buffer, forward divide and
   conquer, adaptive) and rotate four. A call site that "needs reverse" needs only
   `ForwardIterator` + `Mutable` in EoP's sense, but pays a log factor or a buffer. The
   measurement spec should record the needed capability *and* the complexity class
   assumed, or define "needed" as "needed for the complexity the code relies on".
2. Stronger is not always faster. Table 10.1 and the text: when the range does not fit in
   cache, "the 3n assignments of the bidirectional algorithm or the 3(n − gcd(n, k))
   assignments of the forward algorithm are faster", and "Concept dispatch does not take
   into consideration factors other than type requirements" (§10.5 p.185-186). Usage data
   cannot judge an algorithm choice from concepts alone.
3. Three of EoP's levels differ only in axioms or costs (§6.10 p.111). An analyzer can see
   operations but not axioms: it can tell whether code calls `predecessor`, not whether it
   relies on regular `successor`. Multipass need must be inferred from usage (two passes,
   saved copies), not from the operations called.
4. Single pass suffices for most of chapter 6 and all of chapter 9's forward copying;
   multipass (forward) suffices for bisection, all rearrangements and stable sort;
   bidirectional appears only for backward search, backward copy, and cheaper
   reverse/rotate/partition variants; indexed for O(log n) search and cycle-based
   rotation. Random access is never strictly required (Theorem 6.1).
5. `cycle_from` needs no traversal concept at all, only `Mutable` positions and a
   transformation; permutation application is a capability axis (position-generating
   function) that the linear hierarchy does not capture.

---

## Related Stepanov/Austern material

**Austern, segmented iterators.** "Generic algorithms that ignore that feature, and that
treat every data structure as a uniform range of elements, are unnecessarily inefficient"
(abstract). A `fill` through a flattening iterator on a segmented array measured "20%
slower than the straightforward nested loop" on a 150 MHz MIPS R5000 (section 3). The
fix: a segmented iterator decomposes into a *segment iterator* and a *local iterator*,
with `segment`, `local`, `compose`, `begin(segment)` and `end(segment)` in a
`segmented_iterator_traits` specialisation flagged `is_segmented_iterator` (section 4).
"The distinction between segmented and nonsegmented iterators is orthogonal to the
distinction between Forward Iterators, Bidirectional Iterators, and Random Access
Iterators", and "A segmented iterator type can be no stronger than the weaker of its
associated segment iterator and local iterator types" (section 4). Multiple levels nest
"with no extra effort", and segmentation "provides a natural decomposition for parallel
computation" (sections 4-5). Examples named: deque, hash tables "typically implemented as
arrays of buckets", two-dimensional matrices, graphs, record-based files, NUMA memory
(section 3). Footnote 2 lists alternative names: "NUMA iterator", "bucket iterator",
"cluster iterator". This is the main published gap in the linear category hierarchy, and
EoP §12.2 acknowledges the cost without adding a concept.

**Stepanov, *Notes on Programming* (2018 version).**
- Input versus forward: "The combined concept is called forward iterator when the action
  is regular and input iterator when it is not ... Input iterators cannot guarantee that if
  we increment equal positions we will get to equal positions. They are good only for
  single pass algorithms" (Lecture 13 p.131). Same definition as EoP §6.2/§6.6.
- Ordering of iterators: "One of the omissions that I made in STL was the omission of
  relational operators on iterators ... It makes it impossible to have a set of iterators
  into a list. Yes, it is impossible to assure the topological ordering of such iterators
  ... but such a property is unneeded for sorting". He had omitted them to prevent
  `i < mylist.end()` loops: "It was a mistake" (Lecture 3 pp.27-28). This separates a
  default order (for containers of iterators) from a traversal-consistent order (needed
  for bounds checks of the kind Flux wants).
- Regular types: "One of the most shameful mistakes of my technical career is that I did
  not insist on inclusion of the requirements of regular types into the C++ standard"
  (Lecture 6 p.52).
- Memory-adaptive algorithms: hiding the buffer inside `stable_sort` and providing
  `get_temporary_buffer` "was a mistake ... I should have insisted that the adaptive versions
  taking an explicit buffer were included" (Lecture 18 p.153). EoP §10.3/§11.3 present the
  adaptive versions with explicit buffers accordingly.
- Linked iterators: "most algorithms for linked iterators do not benefit from a
  set_predecessor function" (Lecture 22 p.184).
- Reduction: left-most reduction is the default because "it allows us to reduce ranges
  with the weakest kind of iterators. Input iterators are sufficient" (Lecture 24 p.199).
- "Trivial iterator" (dereference only, no movement) appears as the bottom of the
  hierarchy in Lecture 13 (p.129-131); EoP replaces it with the separate `Readable`
  concept.

**From Mathematics to Generic Programming.** Not accessed. From memory (**unverified**),
it has a chapter on fundamental programming concepts covering iterator categories, ranges
and linear/binary search; I could not check whether it says anything about category gaps.

---

## Surprises

1. `IndexedIterator` (O(1) offset and distance without `predecessor` or `<`) has no
   counterpart in the STL, C++20, Swift or Rust, and EoP shows by Theorem 6.1 that it, not
   random access, is the level algorithms need (§6.7, §6.9).
2. `reduce_balanced` achieves a balanced reduction tree with a *single-pass* iterator by a
   binary counter (§11.2 p.197-198). Balance does not require splitting.
3. `cycle_from` needs no traversal concept at all (§10.2 p.171).
4. The book's stable sort needs only forward iterators, and EoP calls forward "the weakest
   concept that allows rearrangements" (§11 p.189). Single-pass ranges cannot be
   rearranged at all in EoP.
5. Extent-based sequences provide random access, while their segmented variant's iterator
   cost is admitted (§12.2 p.219), but EoP keeps segmentation out of the concepts.
6. `Mutable` requires a true reference (`ValueType(T)&`), so proxy-element collections
   cannot use any mutative algorithm in EoP (§9.1 p.148).

## Disagreements between sources

1. EoP requires no order on positions below random access (§6.3 p.93, §6.9 p.109); Notes
   p.27-28 calls the omission of relational operators on all STL iterators a mistake (as a
   default order); Flux 1.0 requires a traversal-consistent total order on all collection
   positions (`survey/seed-flux-242.md`). Three positions on the same question.
2. EoP keeps `DistanceType` on single-pass `Iterator` (§6.2 p.89); C++20 also has
   `difference_type` on input iterators, while Flux and Rust have no distance on single-pass
   sequences. Not a contradiction within EoP, but a design split for the glossary.
3. EoP's `bounded_range` equality compares iterators (§12.1 p.212-213); Swift and C++
   range-equality algorithms compare elements. Same word, two equalities, which EoP
   explains by ownership.
4. The errata correct the Lemma 6.13 inequality and the range-property signatures on the
   2009 printing's pp.93 and 110 (errata, "Sixth printing" section). The authors' edition
   incorporates them ("None known").

## Questions that usage data could answer

1. Using the algorithm table as the "needed" side: at call sites of standard algorithms
   (C++ `std::reverse`, `rotate`, `stable_partition`, `lower_bound`, Rust/Swift/Julia
   equivalents), what is the iterator category *provided* by the argument, and how often
   is it stronger than the EoP-weakest requirement? (Share of `std::lower_bound` on
   `std::list`/forward ranges, for example.)
2. How often do traversal sites need multipass (two passes over the same source, or a
   saved position used later) versus a single pass? This tests EoP's claim that "many
   important algorithms ... are single-pass" (§6.2 p.89) on real code.
3. How often is backward movement needed (`--it`, `prev`, `rbegin`, `.rev()`,
   `Iterators.reverse`) and on which structures? Is bidirectional ever needed where
   random access is not available (lists, trees, strings)?
4. How often are constant-time jumps or distances used on positions (`it + n`, `distance`,
   `index(_:offsetBy:)`, `nth`) without also using `<` or backward steps? That would be
   real-world demand for an EoP-style `IndexedIterator` level.
5. How often is `<` applied to positions, and is it for traversal order (loop conditions,
   bounds checks) or for storage in ordered containers (default order)? This splits the
   Notes/EoP/Flux disagreement into measurable parts.
6. How common are counted-range idioms (`for_each_n`, `take(n)`, `copy_n`) relative to
   bounded ranges, per language?
7. How often do rearrangement call sites (sort, partition, rotate, reverse) operate on
   proxy-element ranges (zipped ranges, `vector<bool>`, struct-of-arrays) that EoP's
   `Mutable` excludes?
8. How often are segmented containers (deque, hash tables, `Vec<Vec<T>>` flattened,
   chunked buffers) traversed through a flattening iterator in hot loops, and how often by
   explicit nested loops (Austern's two styles)?
9. Do memory-adaptive or buffer-taking algorithm variants see use when offered
   (`stable_sort` with an explicit buffer, `inplace_merge`)?

## Reproduction notes

PDFs downloaded on 2026-12-06 with `curl` from the URLs above into
`/home/user/research-work/survey-julia/eop/` and `.../stepanov/`, converted with
`pdftotext -layout`. The `requires` clauses in the algorithm table were extracted by a
small script that prints each `requires(...)` clause with its section and the following
function name, then checked by reading the text; the script is at
`/home/user/research-work/survey-julia/scripts/eop_requires.py` (scratch, not committed;
rerunning it needs only Python and the text file).
