# C++ deep-tier protocol survey (workstream A)

> **Errata (from the independent re-check, `survey/verification.md` §0 and (a)).**
> - **R1, refuted.** Family 2 field 7(a) item 3 and surprise 4 say the standard specifies
>   its complexity caches (filter, drop, drop_while, split, reverse, slide, chunk_by) with
>   `non-propagating-cache`, so a copy loses the cache. The draft does not name the member
>   type of those caches; `non-propagating-cache` appears only for iteration state of
>   single-pass views. Whether a copied view keeps its cache is unspecified. libstdc++ 13
>   keeps it for random-access bases and drops it otherwise (0 versus 1,000,000 predicate
>   calls in the probe). "One device, two purposes" is a libstdc++ fact, not a fact about
>   the standard.
> - **C3.** The terminology table calls Swift `Sequence` "internal-ish"; it is external
>   pull iteration (`IteratorProtocol.next()`).

Scope: five protocol families, each with the 17-field template from `CONVENTIONS.md`.

1. Classic STL iterator categories (the Cpp17 named requirements)
2. C++20/23/26 iterator and range concepts, including standard views
3. range-v3, where it differs from the standard
4. Flux: released sequence/cursor model, devel branch, and the proposed 1.0 model
5. Other C++ designs and the WG21 debates (reduced template)

## Sources and pins

| Source | Pin | How read |
|---|---|---|
| C++ working draft, LaTeX source | `github.com/cplusplus/draft` commit `b43bf1d20967edad7773e2cb6b5f0a47a4624f09` (2026-11-30; previous document N5054) | cloned; section labels are the same as `https://eel.is/c++draft/<label>` |
| C++20 text | same repository, tag `n4861`, `source/ranges.tex` | raw download |
| C++23 text | tag `n4950`, `source/ranges.tex` | raw download |
| Flux, released | tag `v0.4.0` = `43c09af5cc2e89e32b98ddc3507247f593ec2642` (2024-08-15) | clone of `github.com/tcbrindle/flux` |
| Flux, `main` (unreleased, same model as v0.4.0) | `307be642aad317c4d13427950c1822587b10edbf` (2026-09-15) | same clone |
| Flux, `devel` | `c4a5513990b52335fe443fe24379525e7a3a4a09` (2025-10-24) | same clone |
| Flux 1.0 proposal | discussion 242, posted 2025-05-29 | read through a page-fetch tool (summary plus short quotes); raw HTML returned 403 |
| range-v3 | `5ba39112d2eafbb3c851a16a537f29b445022998` (2026-10-10) | clone |
| think-cell library | `9b334a494d66c76352e66d6440c0116be7bce8a1` (2024-04-26) | clone |
| Boost.Range / Boost.Iterator | `develop` at `7481e429` / `9340e6eb` | raw download of two headers |
| WG21 papers | open-std.org, numbers below | downloaded and read |
| Implementation probe | `survey/cpp/conformance.cpp`, output in `survey/cpp/conformance-gcc13-libstdcxx.txt` | g++ 13.3, libstdc++ 13, `-std=c++23` |

Not reachable: `en.cppreference.com` returned 403 to this environment, so nothing here comes
from cppreference. All standard citations come from the draft source, which is primary.
`eel.is/c++draft` answered (200) but I read the same text from the LaTeX source at the pin above.

Status legend: **verified** = I read the primary source in this session; **secondary** = from a
secondary source; **unverified** = from memory. Claims about the standard, Flux, range-v3,
think-cell and Boost below are verified unless marked.

Abbreviations: "draft" = the working draft at the pin; `[label]` = a stable section label in it.

---

## Family 1: Classic STL iterator categories (Cpp17 named requirements)

**1. Names and hierarchy.**
*Cpp17Iterator* → {*Cpp17InputIterator*, *Cpp17OutputIterator*}; *Cpp17InputIterator* →
*Cpp17ForwardIterator* → *Cpp17BidirectionalIterator* → *Cpp17RandomAccessIterator*
([iterator.cpp17], [iterator.iterators], [input.iterators], [output.iterators],
[forward.iterators], [bidirectional.iterators], [random.access.iterators]). A mutable forward
iterator that also meets output requirements is called a *mutable iterator*. "Contiguous
iterator" exists as a term in [iterator.requirements.general] but has no Cpp17 table and no
pre-C++20 tag. Categories are announced by `iterator_traits<X>::iterator_category` tags
(`input_iterator_tag` ... `random_access_iterator_tag`; `contiguous_iterator_tag` was added in
C++20). Ranges are not a concept at all in this family: a range is a pair `[i, j)` of iterators
([iterator.requirements.general]).

**2. Required operations.**
- *Cpp17Iterator*: CopyConstructible, CopyAssignable, Swappable, Destructible; `*r`; `++r` returning `X&`
  ([iterator.iterators], table "Cpp17Iterator requirements").
- Input: adds EqualityComparable, `a != b`, `*a` (returns `reference`, convertible to `T`), `a->m`,
  `(void)r++`, `*r++` ([input.iterators]).
- Output: `*r = o`, `++r`, `r++`, `*r++ = o` ([output.iterators]).
- Forward: DefaultConstructible, multi-pass guarantee, `r++` returns something convertible to `const X&`,
  `*r++` returns `reference` ([forward.iterators]).
- Bidirectional: `--r`, `r--`, `*r--` ([bidirectional.iterators]).
- Random access: `r += n`, `a + n`, `n + a`, `r -= n`, `a - n`, `b - a`, `a[n]`, `<`, `>`, `<=`, `>=`
  ([random.access.iterators]).
- Derived free functions: `std::advance`, `std::distance`, `std::next`, `std::prev` dispatch on the tag.

**3. Positions.** The iterator is the position. It is self-contained: it dereferences and advances
without the container. Equality is required from input upward, but "the domain of `==`" for input
iterators "can change over time" ([input.iterators] p2). For forward iterators the domain of `==` is
"iterators over the same underlying sequence", and value-initialized iterators compare equal
([forward.iterators] p2). A total order exists only for random access (`a < b` defined as
`b - a > 0`). Iterators may be *singular* (not associated with any sequence); most operations on
them are undefined ([iterator.requirements.general]). Invalidation rules live with each
container (summary in family 2, field 3). A position is not meaningful without its container
in the sense that it points into it, but it is usable without a reference to it, which is why
it can dangle.

**4. Traversal model.** Pull, external iteration. Read (`*i`) and advance (`++i`) are separate. Single
pass: after `++r`, "any copies of the previous value of `r` are no longer required to be
dereferenceable nor to be in the domain of `==`" ([input.iterators], table row `++r`).
Multipass is expressed by copying the iterator; the *multi-pass guarantee* is "`a == b` implies
`++a == ++b`" and "`X` is a pointer type or the expression `(void)++X(a), *a` is equivalent to
the expression `*a`" ([forward.iterators] p3). Single pass and multipass have the same syntax (input
iterators must be copyable too), so the difference is purely semantic and announced by the tag.

**5. Direction.** Backward movement of a position (`--r`), bidirectional and above. There is no
double-ended consumption protocol. Reversal is `std::reverse_iterator`, whose `operator*` is
"`Iterator tmp = current; return *--tmp;`" ([reverse.iter.elem]), so it needs a bidirectional,
multipass base.

**6. Jumps and distance.** `+=`, `-`, `[]` on random access iterators. `std::advance`/`distance`
are linear for weaker categories.

**7. Complexity requirements.** Quoted: "All the categories of iterators require only those functions
that are realizable for a given category in constant time (amortized). Therefore, requirement tables
and concept definitions for the iterators do not specify complexity." ([iterator.requirements.general]).
Note the operational semantics of `r += n` in the random-access table are written as a loop; the
constant-time obligation comes only from the sentence above. Container `begin()`/`end()`/`size()`
are "Constant" ([container.reqmts]). No caches are needed in this family because there are no
lazy adaptors in the classic library.

**8. Size and finiteness.** Not part of iterator requirements. Infinite ranges are not excluded
syntactically, but a range is defined by an end iterator reachable in finitely many increments
([iterator.requirements.general]), so a range in this sense is finite.
`istream_iterator` reaches end at stream exhaustion.

**9. Mutation axes.** In-place element mutation through mutable iterators (`*i = v`). Swap via
`iter_swap`. Structural change only through container member functions (`insert`, `erase`), never
through an iterator alone. Output/sink protocol: *Cpp17OutputIterator* (`back_insert_iterator`,
`ostream_iterator`); "Assignment through the same value of the iterator happens only once"
([output.iterators] note).

**10. Element access.** Forward and above must return a true reference: "if `X` is a mutable iterator,
`reference` is a reference to `T`; if `X` is a constant iterator, `reference` is a reference to
`const T`" ([forward.iterators] p1), and "If `a` and `b` are both dereferenceable, then `a == b` if
and only if `*a` and `*b` are bound to the same object" ([forward.iterators], last paragraph).
**This is the known wart:** a proxy or prvalue-returning iterator (`vector<bool>::iterator`, a
transform iterator, a zip iterator) can be at most a *Cpp17InputIterator*, however strong its
movement. The draft keeps this visible: `transform_view::iterator::iterator_category` is
`input_iterator_tag` whenever the function returns a non-reference, while `iterator_concept` can be
`random_access_iterator_tag` ([range.transform.iterator] p2-p3). `vector<bool>` is the classic
case: its `reference` is a nested proxy class ([vector.bool]) yet libstdc++ tags its iterator
random access (verified by the probe: random_access_range Y, "true ref" -). Input iterators may
return prvalues. "Destruction of an iterator may invalidate pointers and references previously
obtained from that iterator if its type does not meet the *Cpp17ForwardIterator* requirements and
does not model `forward_iterator`" ([iterator.requirements.general]).

**11. Slices and subsequences.** A subsequence is just another iterator pair into the same
container; positions are shared with the base. Nesting is free.

**12. Laziness and ownership.** No lazy adaptors except iterator adaptors (`reverse_iterator`,
`move_iterator`, `istream_iterator`). Iterators borrow; containers own. Const iteration uses
`const_iterator`. Data races: library const member functions must not modify objects reachable
by other threads except through non-const arguments ([res.on.data.races] p3).

**13. Safety.** Undefined behaviour for dereferencing past-the-end, singular or invalidated iterators,
and "The result of the application of library functions to invalid ranges is undefined"
([iterator.requirements.general]). No checked mode in the standard; vendors offer debug modes.

**14. Other axes.** Contiguity is a term only. No parallel splitting in the iterator protocol
(C++17 parallel algorithms take forward iterators and an execution policy). No async. Segmentation
(deque) is invisible to the protocol.

**15. Conformance table** (Cpp17 category of `X::iterator`, from the container clauses; "Cpp17
contiguous" means the container is a *contiguous container* ([container.reqmts])).

| Type | Cpp17 category | Note |
|---|---|---|
| `T[N]`, `T*` | random access, contiguous | pointer is the archetype |
| `array`, `vector<T>`, `basic_string`, `inplace_vector` | random access, contiguous container | [array.overview], [vector.overview], [inplace.vector.overview] |
| `vector<bool>` | tagged random access, but fails *Cpp17ForwardIterator* (proxy `reference`) | [vector.bool]; probe |
| `deque` | random access, not contiguous | [deque.overview] |
| `list` | bidirectional | [list.overview] |
| `forward_list` | forward; no `size()` | [forward.list.overview] |
| `set`, `map`, `multiset`, `multimap` | bidirectional | [associative.reqmts.general] |
| `unordered_*` | "at least the forward iterator category" | [unord.req.general] |
| `hive` (C++26) | meets *Cpp17BidirectionalIterator* "but also model `three_way_comparable<strong_ordering>`" | [hive.overview]: an ordered, non-random-access position |
| `flat_map` and friends | random access (adaptors over two sequence containers) | [flat.map.overview]; they do not meet the container iterator-invalidation requirements |
| `basic_string_view`, `span` | random access, contiguous | [string.view.iterators], [span.iterators] |
| `istream_iterator` | input | [istream.iterator] |
| `istreambuf_iterator` | input | [istreambuf.iterator] |
| `ostream_iterator`, `back_insert_iterator` | output | [ostream.iterator], [back.insert.iterator] |

**16. Pain points and debates.**
- True-reference requirement for forward iterators (field 10). Proxy iterators are demoted to input.
- Same syntax for single and multi pass: nothing stops an algorithm from copying an input iterator.
- Iterators know nothing about their end, so every step past the end is undefined, and bounds
  checking needs extra state.
- `erase(iterator)` on unordered containers returning an iterator was argued to be unimplementable
  in the required complexity for singly linked implementations; LWG 579, closed NAD
  (https://cplusplus.github.io/LWG/issue579; verified via page fetch). This is the only primary
  trace I found of the "unordered iteration cost" concern; the standard requires `begin()` to be
  constant ([container.reqmts]).

**17. Terminology.**

| Native term | Neutral term | False friends |
|---|---|---|
| iterator | position + cursor state, self-contained | Rust/Java/Python "iterator" = a consuming stream with fused read-and-advance, not a position |
| input iterator | single-pass source | D "input range" is a range, not a position |
| forward iterator | multipass forward position | Swift "forward" is not a term; Swift `Collection` is multipass |
| output iterator | sink | |
| past-the-end iterator | end position | Flux "last" means past-the-end, not last element |
| singular | invalid position | |
| range `[i, j)` | sequence denoted by two positions | C++20 "range" is a type, not a pair |

---

## Family 2: C++20/23/26 iterator and range concepts

**1. Names and hierarchy.**
Iterator side ([iterator.concepts]): `indirectly_readable`, `indirectly_writable`,
`weakly_incrementable` → `incrementable`; `input_or_output_iterator` → {`input_iterator`,
`output_iterator`}; `input_iterator` → `forward_iterator` → `bidirectional_iterator` →
`random_access_iterator` → `contiguous_iterator`. Sentinels: `sentinel_for<S, I>` →
`sized_sentinel_for<S, I>`.
Range side ([range.req]): `range` → {`borrowed_range`, `approximately_sized_range` → `sized_range`,
`view`, `input_range`, `output_range`, `common_range`, `viewable_range`, `constant_range`};
`input_range` → `forward_range` → `bidirectional_range` → `random_access_range` →
`contiguous_range`. `approximately_sized_range` (with `ranges::reserve_hint`) is new in the draft
([range.approximately.sized]); it comes from P2846 (title "reserve_hint: Eagerly reserving memory for
not-quite-sized lazy ranges", verified title only).
Category announcement: `ITER_CONCEPT(I)` reads `iterator_concept` first, then `iterator_category`,
so a type can be a C++20 random access iterator and a Cpp17 input iterator at once
([iterator.concepts.general]; see family 1 field 10).

**2. Required operations.**
- `range`: `ranges::begin(t)`, `ranges::end(t)` ([range.range]).
- `sized_range`: `ranges::size(t)`; `approximately_sized_range`: `ranges::reserve_hint(t)`.
- `view`: `range<T> && movable<T> && enable_view<T>` ([range.view]).
- `borrowed_range`: `range<T> && (is_lvalue_reference_v<T> || enable_borrowed_range<remove_cvref_t<T>>)`.
- `viewable_range`: a view constructible from `T`, or a non-view that is an lvalue or a movable
  non-`initializer_list` rvalue ([range.refinements]).
- `weakly_incrementable`: `movable<I>`, signed-integer-like `iter_difference_t`, `++i` returning
  `I&`, `i++` ([iterator.concept.winc]). `input_or_output_iterator` adds `*i` that can be referenced
  ([iterator.concept.iterator]).
- `forward_iterator`: adds `incrementable<I>` (copyable, equality-preserving `++`) and
  `sentinel_for<I, I>` ([iterator.concept.forward]).
- `bidirectional_iterator`: `--i`, `i--`; `random_access_iterator`: `totally_ordered<I>`,
  `sized_sentinel_for<I, I>`, `+=`, `+`, `-=`, `-`, `j[n]`; `contiguous_iterator`: lvalue reference,
  `to_address(i)` ([iterator.concept.bidir], [iterator.concept.random.access],
  [iterator.concept.contiguous]).
- `output_iterator<I, T>`: `*i++ = t` equivalent to `*i = t; ++i;` ([iterator.concept.output]).
- Customisation point objects: `ranges::iter_move`, `ranges::iter_swap` ([iterator.cust]); these
  make proxy iterators workable (zip, `vector<bool>`).
- Derived: `ranges::next/prev/advance/distance`, `ranges::cbegin` (returns a constant iterator,
  P2278), `view_interface` supplies `empty`, `front`, `back`, `operator[]`, `size` from iterators.

**3. Positions.** Iterators remain positions; the end of a range may be a *sentinel* of a different
type, compared to the iterator with `==` ([iterator.concept.sentinel]). Equality is required only
from `forward_iterator` upward; `input_iterator` "does not need equality comparison since iterators
are typically compared to sentinels" ([iterator.concept.input] note). Total order only for
`random_access_iterator` (`totally_ordered<I>`). "The domain of `==` is not static": after
incrementing another iterator equal to `i`, `i == s` need not be well-defined
([iterator.concept.sentinel] p2). Value-initialized forward iterators compare equal
([iterator.concept.forward] p2). Positions are still self-contained and can outlive their range;
`borrowed_range` and `dangling` handle that statically (field 13 and (e) below).

**(e) Invalidation, dangling, borrowed.**
- Forward iterators: "Pointers and references obtained from a forward iterator into a range `[i, s)`
  shall remain valid while `[i, s)` continues to denote a range" ([iterator.concept.forward] p3).
- Containers (verified in [container.reqmts], [sequence.reqmts], [vector.capacity],
  [vector.modifiers], [deque.modifiers], [list.modifiers], [forward.list.modifiers],
  [associative.reqmts.general], [unord.req.general], [hive.modifiers]): `vector` reallocation
  invalidates all iterators, references and pointers, and `erase` invalidates "at or after the point
  of the erase"; `deque` insertion in the middle invalidates all iterators and references, insertion
  at either end invalidates all iterators but no references; `list`/`forward_list`/associative
  containers invalidate only iterators to erased elements; unordered containers: rehashing
  "invalidates iterators, changes ordering between elements, and changes which buckets elements
  appear in, but does not invalidate pointers or references to elements" ([unord.req.general]);
  `hive` insertion invalidates only the past-the-end iterator; `end()` "can be invalidated"
  generally ([container.reqmts]).
- Borrowed: `T` models `borrowed_range` only if "the validity of iterators obtained from `u` is not
  tied to the lifetime of that variable" ([range.range]). Standard borrowed types: `subrange`,
  `span`, `basic_string_view`, `empty_view`, `iota_view`, `ref_view`, and, conditionally on the
  base, `owning_view`, `take_view`, `drop_view`, `drop_while_view`, `reverse_view`, `common_view`,
  `as_const_view`, `as_rvalue_view`, `as_input_view`, `elements_view`, `enumerate_view`,
  `zip_view`, `adjacent_view`, `chunk_view` (forward only), `slide_view`, `stride_view`
  ([ranges.syn] specialisations; list extracted from the draft source).
- Dangling: range algorithms called with an rvalue non-borrowed range return `ranges::dangling`
  instead of an iterator ([range.dangling]).
- Ownership of rvalues: `views::all(E)` is a decayed copy if `E` is a view, otherwise `ref_view{E}`
  if well-formed, otherwise `owning_view{E}` ([range.all.general]). `owning_view` came from P2415R2
  "What is a view?" (Revzin, Song).
- Views and invalidation: cached iterators (table (b)) make a view hold an iterator into the base.
  The range concept requires `begin` to be "non-modifying" and, for forward ranges,
  equality-preserving; Tim Song (P3613R0 §3) argues this already forbids mutating the underlying
  container while a `filter_view` that has cached `begin` is still used. range-v3 states the same
  rule in prose (family 3 field 3).

**4. Traversal model.** Pull, external, read and advance separate, as in family 1. Multipass is still
"copy the iterator" plus repeated `ranges::begin`: "Equality preservation of both `ranges::begin`
and `ranges::end` enables passing a range whose iterator type models `forward_iterator` to multiple
algorithms and making multiple passes over the range by repeated calls" ([range.range] note).
Single pass is now syntactically distinguishable: `input_iterator` need not be copyable (move-only
iterators; P1207R4 "Movability of Single-pass Iterators", verified title) and
`input_or_output_iterator` "does not require copyability" ([iterator.concept.iterator] note).
For input ranges `begin` need not be equality-preserving: "it is possible for repeated calls to not
return equal values or to not be well-defined" ([range.range] note). `std::generator::begin()`
has the precondition that the coroutine is "suspended at its initial suspend point"
([coro.generator.members]), so calling it twice is undefined.

**5. Direction.** `bidirectional_iterator` (`--`). `views::reverse` needs `bidirectional_range`;
for a non-common base it must first walk to the end and cache (table (b)). No double-ended
consumption; no reversal without multipass.

**6. Jumps and distance.** `random_access_iterator` gives constant-time `+=` and `-`.
`sized_sentinel_for` gives constant-time `s - i` without random access: "allow the use of the `-`
operator to compute the distance between them in constant time" ([iterator.concept.sizedsentinel]).
`ranges::distance(r)` is constant for `sized_range`.

**7. Complexity requirements.**

**(a) The amortized-constant-time requirement.** Exact wording, [range.range] p2: "Given an expression
`t` such that `decltype((t))` is `T&`, `T` models `range` only if
- `[ranges::begin(t), ranges::end(t))` denotes a range,
- both `ranges::begin(t)` and `ranges::end(t)` are amortized constant time and non-modifying, and
- if the type of `ranges::begin(t)` models `forward_iterator`, `ranges::begin(t)` is equality-preserving."

Parallel wording: `ranges::size(t)` "is amortized O(1), does not modify `t`" ([range.sized]);
`ranges::reserve_hint(t)` likewise ([range.approximately.sized]). For iterators, all operations are
"constant time (amortized)" ([iterator.requirements.general]). `view` adds O(1) move construction,
move assignment no more complex than destruction plus move construction, O(N+M) destruction of N
copies of a view of M elements, and O(1) copy if copyable ([range.view] p2).

What it forces (verified from the draft unless noted):
1. Any adaptor whose first element (or end) needs a search must compute it on the first call and
   cache it, in the view object. Every such cache is introduced in the draft by the phrase "In order
   to provide the amortized constant time complexity required by the `range` concept ... this
   function caches the result" (filter, drop, drop_while, split, reverse, slide, chunk_by).
   Song reads "amortized" as "every call after the first is constant" (P3613R0 §6).
2. The cache is written by `begin()`, which therefore cannot be `const` under [res.on.data.races]
   p3 without synchronisation. Result: those views are not const-iterable (table (c)).
3. Caches must not survive copies: they are specified with `non-propagating-cache`, whose copy
   constructor leaves the copy empty and whose move resets the source ([range.nonprop.cache]).
   So copying a view after iteration silently discards the cache.
4. The cache pins a position in the base, so changing the base after the first `begin()` can leave
   the view yielding stale results (Josuttis's P3329R0 lists this among "filters cache different").
5. The draft's note on `drop_view` gives the rationale: "Without this, applying a `reverse_view` over a
   `drop_view` would have quadratic iteration complexity" ([range.drop.view]); identical note for
   `drop_while_view`.
6. P3329R0 proposed relaxing the requirement for `filter_view` (no caching, forward-only); P3613R0
   argued against changing the `range` concept, citing `ranges::size` computing `end() - begin()`,
   `view_interface::operator[]` doing `begin()[n]`, and `join_view::iterator::operator--` as code that
   calls `begin` repeatedly. The requirement stands in the draft.

**(b) Which standard views cache, what, and why** (all from the draft at the pin).

| View | What is cached (member) | When | Why (draft wording or structure) | Section |
|---|---|---|---|---|
| `filter_view` | iterator returned by first `begin()` = `find_if(base, pred)` | when `filter_view` models `forward_range` | amortized O(1) `begin` | [range.filter.view] |
| `drop_view` | `ranges::next(begin, count, end)` | first overload only, i.e. unless `simple-view<V>` and `const V` is random access and sized | amortized O(1); reverse over drop would be quadratic | [range.drop.view] |
| `drop_while_view` | `find_if_not(base, pred)` | when forward | same, plus the reverse note | [range.drop.while.view] |
| `reverse_view` | `ranges::next(begin(base), end(base))` | when `V` is not common (the common overload computes `end(base)` directly) | amortized O(1) | [range.reverse.view] |
| `split_view` | first `find-next` result | always (requires forward) | amortized O(1) | [range.split.view] |
| `lazy_split_view` | `current_`: the base iterator, stored in the view | only if `V` is not forward | an input base's single position must be shared by outer and inner iterators | [range.lazy.split.view] |
| `join_view` | `outer_`: outer base iterator | only if `V` is not forward | same reason as lazy_split | [range.join.view] |
| `join_view` | `inner_`: the materialised inner range | only if the inner range is a prvalue (`!is_reference_v<InnerRng>`) | the inner range must outlive the iterators into it | [range.join.view]; P2328R1 "join_view should join all views of ranges" |
| `join_with_view` | `outer_it_`, `inner_` | same conditions as `join_view` | same | [range.join.with.view] |
| `chunk_view` (input base) | `current_` (base iterator) and `remainder_` (count left in current chunk) | input-only `V` | outer and inner iterators share one single-pass position | [range.chunk.view.input] |
| `chunk_by_view` | `begin` (end of first chunk via `find-next`) | always (requires forward) | amortized O(1) | [range.chunk.by.view] |
| `slide_view` | `begin` (caches first) or `end` (caches last) | `slide-caches-first` = not (random access and sized) and not (bidirectional and common); `slide-caches-last` = bidirectional and common but not random access and sized | amortized O(1) | [range.slide.view] |
| `cache_latest_view` (C++26) | last dereferenced element (pointer if reference, else value) | always; result is input-only | "so that the element does not have to be recomputed on repeated access" | [range.cache.latest.overview]; P3138 (titled "views::cache_last" in R0, "views::cache_latest" in R5) |
| `basic_istream_view` | `value_`, the last value read | always | the stream itself is the single position; `begin` performs the first read | [range.istream.view] |
| `generator` | coroutine frame state | always | `begin` resumes the coroutine | [coro.generator.members] |

Views verified not to cache: `ref_view`, `owning_view`, `as_rvalue`, `transform`, `take`,
`take_while`, `concat`, `common`, `as_const`, `elements`, `enumerate`, `zip`, `zip_transform`,
`adjacent`, `adjacent_transform`, `chunk` (forward base), `stride`, `cartesian_product`,
`as_input`, `iota`, `repeat`, `single`, `empty`. (I checked the class synopses for members and
for "caches" remarks; `concat` and `cartesian_product` hold no cache members.)

The `non-propagating-cache` note says it "enables an input view to temporarily cache values as it
is iterated over" ([range.nonprop.cache] p2). So the standard uses one device for two different
things: complexity caches on forward views, and iteration state of single-pass views kept in the
view because move-only or single-pass iterators cannot carry it.

**(c) Views that are not const-iterable, and why.** "Const-iterable" = `range<const V>`. From the
`begin() const` overloads in the draft, cross-checked by the probe (libstdc++ 13).

| View | `begin() const` exists when | Reason it is missing otherwise |
|---|---|---|
| `filter_view` | only if `const V` is input but not forward (P3725R3, in the draft; not in libstdc++ 13) | complexity cache |
| `drop_view` | `const V` random access and sized | complexity cache |
| `drop_while_view` | never | complexity cache |
| `reverse_view` | `const V` common | cache for non-common bases |
| `split_view`, `chunk_by_view` | never | complexity cache |
| `slide_view` | `slide-caches-nothing<const V>` (random access and sized) | complexity cache |
| `lazy_split_view` | `V` and `const V` forward | state in view for input bases |
| `join_view`, `join_with_view` | `const V` forward and its reference type is a reference | outer state for input bases; inner materialisation for prvalue inners |
| `chunk_view` | `const V` forward | input specialisation keeps state in view |
| `cache_latest_view` | never | element cache |
| `basic_istream_view`, `generator` | never | consuming `begin` |
| `as_input_view`, `take_view`, `transform_view`, etc. | `range<const V>` | propagate the base |

Non-const-iterability propagates through any adaptor stacked on top (probe: `reverse_view<filter_view<vector>>`
and `slide_view<filter_view<vector>>` are not const-iterable). Two papers attack this from opposite
ends: P3725R3 (Josuttis, "Filter View Extensions for Safer Use") adds a const `begin` for
input-only filter, recommended by SG9 at Kona 2025 as a DR against C++20 (quoted in the paper)
and present in the draft; P3431R0 (Müller, "Deprecate `const`-qualifier on begin/end of views",
2025-01-13, SG9) proposes deprecating const `begin` on all views because a generic `const Rng&`
parameter is wrong for views anyway. P3431R0's own header says "P4331R0", a typo in the paper.
I found no evidence that P3431 was adopted (status **unverified**).

**(d) Mutating elements through `filter_view` so the predicate changes.**
- C++20 (N4861) and C++23 (N4950), normative [range.filter.iterator] p1: "Modification of the element
  a `filter_view::iterator` denotes is permitted, but results in undefined behavior if the resulting
  value does not satisfy the filter predicate."
- Current draft, now a note: "Modification of the element a `filter_view::iterator` denotes can
  result in undefined behavior if the underlying range is a `forward_range` and the resulting value
  does not satisfy the filter predicate when the predicate is next evaluated for that element
  ([concepts.equality])." This is P3725R3's change b), made "According to LWG feedback: Convert
  paragraph for undefined modifying filter iterators into a note, so that it is now still well
  defined to modify elements breaking the predicate as long as these elements are not reevaluated
  anymore" (P3725R3, revision history).
- So the rule went from "UB whenever the new value fails the predicate" to "UB only if the predicate
  is evaluated again on that element and the base is forward". The motivating use case in P3725R3 is
  `for (auto& m : monsters | views::filter(dead)) m.bringBackToLive();` (example credited to Patrice
  Roy), formally UB under C++20/23; the recommended fix is `views::as_input | views::filter(...)`.
- Underlying argument (P3613R0 §2, Song): no lazy filter can be both multipass and allow mutation
  that flips the predicate, because multipass means repeated traversals see the same elements.
  Revzin makes the same point and adds that caching "isn't really relevant to this problem" and that
  `as_const` is insufficient (https://brevzin.github.io/c++/2023/04/25/mutating-filter; verified via
  page fetch). The Flux 1.0 post draws the same conclusion and makes `filter` single-pass (family 4).

**8. Size and finiteness.** `sized_range` (exact, amortized O(1)), `approximately_sized_range`
(a hint, C++26), `sized_sentinel_for` (distance without random access). Infinite ranges are
allowed: `iota_view<int>` with `unreachable_sentinel_t` is random access, not sized, not common
(probe). There is no "infinite" concept; the type of the sentinel is the only signal.
`sized_range` "is well-defined regardless of the evaluation of `ranges::begin(t)`" only for forward
iterators; for input ranges `size` may only be valid before the first `begin` ([range.sized]).

**9. Mutation axes.** `indirectly_writable`, `output_iterator`, `output_range`; `permutable<I>`
(forward + `indirectly_movable_storable` + `indirectly_swappable`) and `sortable` for algorithms
([alg.req.permutable]). No structural mutation through ranges; containers gained
range members (`insert_range`, `append_range`, `assign_range`) and `ranges::to` builds containers
(P1206). Sinks: output iterators only; no push protocol.

**10. Element access.** `iter_reference_t` may be a prvalue or proxy at every level up to random access;
`contiguous_iterator` requires an lvalue reference ([iterator.concept.contiguous]). `iter_move` and
common-reference requirements (`indirectly_readable`) support proxies. Elements of an input range may
be invalidated when the iterator is incremented or destroyed ([iterator.requirements.general]);
`views::join` on input ranges of stashing iterators needed P2770R0 ("Stashing stashing iterators for
proper flattening"). `std::generator<Ref>` yields `Ref` (default `T&&`), valid until the next resume
(**unverified** detail).

**11. Slices and subsequences.** `subrange<I, S>` holds an iterator and sentinel of the base; it is
borrowed and shares positions with the base. `views::counted`, `views::take`, `views::drop`
return `span`/`string_view`/`subrange`/`iota_view` when the input is one of those, otherwise a
`take_view`/`drop_view`. Nesting a `subrange` of a `subrange` gives the same type.

**12. Laziness and ownership.** Views are lazy. Since P1456R1 ("Move-only views", Carter) views need
only be movable; since P2325R3 they need not be default constructible; since P2415R2 a view may own
its elements (`owning_view`) as long as moves are O(1) and destruction is O(N+M). Range adaptor
pipelines take rvalue containers by moving them into `owning_view`. Const iteration: table (c).
Thread safety: a const `begin` must be safe to call concurrently ([res.on.data.races]); the
caching views simply have no const `begin`. `views::as_input` (C++26; P3137 "views::to_input",
renamed by P3828R0 "Rename the to_input view to as_input") demotes to input, avoiding the cost of
stronger categories ([range.as.input.overview]).

**13. Safety.** Undefined behaviour on invalid iterators, as in family 1. Static protection only
against one class of dangling (rvalue ranges passed to algorithms: `ranges::dangling`). Hardened
standard library preconditions (C++26) exist for some container operations; I did not check which
range operations they cover (**not checked**).

**14. Other axes.** Contiguity: `contiguous_iterator`, `contiguous_range`, `ranges::data`.
Library functions may replace contiguous iterators by pointers, so side effects of dereferencing or
incrementing them cannot be relied on ([iterator.requirements.general] p after the invalid-range
paragraph). No parallel-splitting protocol in ranges; no async ranges in the standard; segmentation
not modelled (`deque`, `hive`, `join_view` are flat to the protocol). `std::execution` (C++26) is a
separate push-based sender model (not surveyed here).

**15. Conformance table.** Probe: `survey/cpp/conformance.cpp`, g++ 13.3 / libstdc++ 13,
`-std=c++23` (syntactic satisfaction). in = input, fw = forward, bi = bidirectional, ra = random
access, ct = contiguous, sz = sized, cm = common, bo = borrowed, vw = view, cI = const-iterable,
ref = `iter_reference_t` is a reference, cp = iterator copyable.

| Type | in | fw | bi | ra | ct | sz | cm | bo | vw | cI | ref | cp |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `int[4]`, `array`, `vector<int>`, `string` | Y | Y | Y | Y | Y | Y | Y | - | - | Y | Y | Y |
| `vector<bool>` | Y | Y | Y | Y | - | Y | Y | - | - | Y | **-** | Y |
| `deque<int>` | Y | Y | Y | Y | **-** | Y | Y | - | - | Y | Y | Y |
| `list<int>` | Y | Y | Y | - | - | Y | Y | - | - | Y | Y | Y |
| `forward_list<int>` | Y | Y | - | - | - | **-** | Y | - | - | Y | Y | Y |
| `set`, `map` | Y | Y | Y | - | - | Y | Y | - | - | Y | Y | Y |
| `unordered_set`, `unordered_map` | Y | Y | - | - | - | Y | Y | - | - | Y | Y | Y |
| `string_view`, `span<int>` | Y | Y | Y | Y | Y | Y | Y | Y | Y | Y | Y | Y |
| `istream_view<int>` | Y | - | - | - | - | - | - | - | Y | - | Y | **-** |
| `iota_view<int>` (unbounded) | Y | Y | Y | Y | - | - | - | Y | Y | Y | - | Y |
| `iota_view<int,int>` | Y | Y | Y | Y | - | Y | Y | Y | Y | Y | - | Y |
| `filter_view<vector>` | Y | Y | Y | - | - | - | Y | - | Y | **-** | Y | Y |
| `transform_view<vector>` | Y | Y | Y | Y | - | Y | Y | - | Y | Y | - | Y |
| `take_view`, `drop_view` over `ref_view<vector>` | Y | Y | Y | Y | Y | Y | Y | Y | Y | Y | Y | Y |
| `drop_view<list>` | Y | Y | Y | - | - | Y | Y | Y | Y | **-** | Y | Y |
| `drop_while_view<vector>` | Y | Y | Y | Y | Y | Y | Y | Y | Y | **-** | Y | Y |
| `take_while_view<vector>` | Y | Y | Y | Y | Y | - | - | - | Y | Y | Y | Y |
| `reverse_view<vector>` | Y | Y | Y | Y | - | Y | Y | Y | Y | Y | Y | Y |
| `reverse_view<filter_view<vector>>` | Y | Y | Y | - | - | - | Y | - | Y | **-** | Y | Y |
| `join_view<vector<vector>>` | Y | Y | Y | - | - | - | Y | - | Y | Y | Y | Y |
| `join_view` of prvalue inner ranges | Y | **-** | - | - | - | - | - | - | Y | **-** | Y | Y |
| `split_view<string>` | Y | Y | - | - | - | - | Y | - | Y | **-** | - | Y |
| `lazy_split_view<string>` | Y | Y | - | - | - | - | Y | - | Y | Y | - | Y |
| `chunk_view<vector>` | Y | Y | Y | Y | - | Y | Y | Y | Y | Y | - | Y |
| `chunk_view<istream_view>` | Y | - | - | - | - | - | - | - | Y | - | - | - |
| `slide_view<vector>` | Y | Y | Y | Y | - | Y | Y | Y | Y | Y | - | Y |
| `slide_view<filter_view<vector>>` | Y | Y | Y | - | - | - | Y | - | Y | **-** | - | Y |
| `chunk_by_view<vector>` | Y | Y | Y | - | - | - | Y | - | Y | **-** | - | Y |
| `zip_view<vector,vector>` | Y | Y | Y | Y | - | Y | Y | Y | Y | Y | - | Y |
| `stride_view`, `enumerate_view`, `cartesian_product_view` over vector | Y | Y | Y | Y | - | Y | Y | (Y,Y,-) | Y | Y | (Y,-,-) | Y |
| `as_const_view<vector>`, `common_view<ref_view<vector>>` | Y | Y | Y | Y | Y | Y | Y | Y | Y | Y | Y | Y |
| `join_with_view<vector<string>>` | Y | Y | Y | - | - | - | Y | - | Y | Y | Y | Y |
| `std::generator<int>` | from the draft: input, view, move-only, not const-iterable ([coroutine.generator.overview]); not probed (libstdc++ 13 lacks it) |
| `cache_latest_view`, `as_input_view`, `concat_view` | from the draft only: cache_latest is input and never const-iterable; as_input is input, non-common, const-iterable if the base is; concat is not probed |

Notable cases:
- `vector<bool>`: random access but not contiguous and not a true reference (Cpp17: not even forward).
- `deque`: random access, not contiguous; segmented storage invisible to the protocol.
- `forward_list`: the only standard container that is not `sized_range` (no `size()`), forward only.
- Unordered containers: forward only; `begin()` must be constant ([container.reqmts]); iteration
  order changes on rehash ([unord.req.general]).
- `string`/`string_view`: contiguous; `string_view` is a borrowed view, `string` is neither.
- `hive`: bidirectional but totally ordered with `strong_ordering` ([hive.overview]): a standard
  example of ordered positions without random access, the property Flux 1.0 wants for collections.
- `split_view`'s elements are `subrange` prvalues, so its reference is not a language reference.
- istream views and generator: input, move-only iterators, consuming `begin`.

**16. Pain points and debates.** (Paper numbers verified by downloading the paper unless marked.)
- `filter_view` caching, const iteration and mutation: P3329R0 (Josuttis, "Healing the Filter View",
  2024-11-13), P3613R0 (Song, "On the beating of horses, and other matters", 2025-02-15), P3725R0-R3
  (Josuttis, R0/R1 "Filter View Extensions for Input Ranges", R2/R3 "... for Safer Use"; adopted text
  in the draft), P3431R0 (Müller). P3329R0 calls the filter view "considered to be unusable and
  dangerous for many companies and projects and more and more banned from being used"; that is a
  claim, not data.
- What a view is: P2415R2 ("What is a view?"), P1456R1 ("Move-only views"), P2325R3 ("Views should
  not be required to be default constructible").
- Input-range-only adaptors and demotion: P3137 ("views::to_input", R3 2025) renamed by P3828R0
  ("Rename the to_input view to as_input"); P3138 (`cache_latest`); Revzin's 2023 post proposes a
  `views::demote_to_input`.
- `take(n)` on input ranges reads one element too many through `counted_iterator`: P2406R5 ("Add
  `lazy_counted_iterator`"; I read its contents list, not its conclusion). `lazy_counted_iterator`
  is not in the draft (grep: 0 hits). This matches symptom 6 of the Flux post.
- Splitting: P2210R2 ("Superior String Splitting") renamed the old `split` to `lazy_split` and added
  the forward-only `split`.
- Joining prvalue ranges: P2328R1. Stashing iterators: P2770R0.
- Non-copyable iterators in adaptors: P1862R0 (Jabot, "Ranges adaptors for non-copyable iterators"),
  which states "Caching of move-only iterators is not supported either, which is sensible given
  single-pass iterators are invalided by reading from the range."
- Windowing and grouping: P2442R1 ("Windowing range adaptors: views::chunk and views::slide"), P2443R1
  ("views::chunk_by").

**17. Terminology.**

| Native term | Neutral term | False friends |
|---|---|---|
| range | iterable/collection with begin and end | Rust `Range` is `a..b`; D "range" is the cursor itself |
| view | cheap-to-move, usually non-owning lazy range | SQL view; Swift has no `view` protocol; `string_view` is a slice |
| sentinel | end marker of a different type | |
| common range | begin and end of the same type | |
| borrowed range | iterators outlive the range object | Rust "borrow" is a static lifetime relation, not a trait of a type |
| sized range | O(1) exact count | Rust `ExactSizeIterator`, Swift `count` (O(n) allowed for non-RA) |
| input range | single pass | D input range |
| forward range | multipass | D forward range (`save()`); Swift `Collection` |
| contiguous | elements adjacent in memory | |
| const-iterable | `range<const V>` | deep const |

---

## Family 3: range-v3, where it differs from the standard

Pinned at `5ba3911` (2026-10-10). Field values that equal family 2 are written "as standard".

**1. Names and hierarchy.** As standard, with emulated concepts for C++14/17 (`CPP_concept`).
Additional concept `view_` = `range<T> && copyable<T> && enable_view<T>`
(`include/range/v3/range/concepts.hpp:252-255`): views must be **copyable**, where the standard
requires only `movable` (P1456R1). `viewable_range` = `range<T> && (borrowed_range<T> ||
view_<uncvref_t<T>>)` (`concepts.hpp:259-262`): an rvalue container is not viewable (no
`owning_view`). Extra cardinality axis: `enum cardinality { infinite = -3, unknown = -2, finite = -1 }`
plus non-negative static sizes (`include/range/v3/range_fwd.hpp:510-515`).

**2. Required operations.** As standard, except `weakly_incrementable` requires `copyable<I>`
(`include/range/v3/iterator/concepts.hpp:271-275`), so there are no move-only iterators.
Views are usually written with `view_facade`/`view_adaptor` (cursor-based helpers: a cursor with
`read`, `next`, `equal`, optional `prev`, `advance`, `distance_to`), which range-v3 turns into
iterators. Actions: callables `container -> container`.

**3. Positions.** Iterators, as standard. Documentation, "View validity": "Any operation on the
underlying range that invalidates its iterators or sentinels will also invalidate any view that refers
to any part of that range. Additionally, some views (_e.g._, `views::filter`), are invalidated when the
underlying elements of the range are mutated" (`doc/index.md:229-235`).

**4. Traversal model.** As standard (pull). `views::for_each` + `yield_from` provide a monadic
bind (`doc/index.md`, example near line 195). `views::cache1` "is always single-pass"
(`doc/index.md:255-256`).

**5. Direction.** As standard.

**6. Jumps and distance.** As standard.

**7. Complexity requirements.** As standard in intent. Caches, all `detail::non_propagating_cache`
(an `optional` that resets on copy, `include/range/v3/utility/optional.hpp:953-985`):
`remove_if_view` (= `filter`, caches `begin`, `view/remove_if.hpp:137`), `drop_view` (only when the
base is **not random access**, `view/drop.hpp:47-48`; the standard caches for any non-RA-and-sized
base), `reverse_view`, `cycled_view`, `drop_last_view` (caches `end`), `trim_view` (caches `begin`
and `end`), `sliding_view`, `chunk_by_view`/`group_by_view` (caches second position), `join_view`
(inner), `generate_view` (caches the generated value), `adjacent_remove_if_view`, `cache1_view`.
`trim`, `drop_last`, `cycle` and `generate` have no standard counterpart with a cache.

**8. Size and finiteness.** `range_cardinality` gives a static finite/infinite/unknown/known-size
classification (field 1), which the standard lacks.

**9. Mutation axes.** **Actions** are the main difference: "_actions_, or composable components that
operate eagerly on containers and return the mutated container for further actions"
(`doc/index.md:40-42`); "with actions each step in the pipeline ... accepts a container _by value_,
mutates it in place" (`doc/index.md:140-141`); usage `vi |= actions::sort | actions::unique;`
(`doc/index.md:393`). Actions present (`include/range/v3/action/`): `adjacent_remove_if, drop,
drop_while, erase, insert, join, push_back, push_front, remove, remove_if, reverse, shuffle, slice,
sort, split, split_when, stable_sort, stride, take, take_while, transform, unique,
unstable_remove_if`. The standard has no eager composable mutators (only `ranges::to` and
container `*_range` members).

**10. Element access.** As standard, plus `views::cache1` to stop recomputation in
`transform | filter` (`doc/index.md:255-256`); the standard adopted the same idea as
`views::cache_latest` (P3138).

**11. Slices and subsequences.** `views::slice(rng, from, to)` and `subrange`, plus `end - n`
style relative indices (**unverified** detail).

**12. Laziness and ownership.** Views lazy, actions eager. Const: "many views lack a `const`-qualified
`begin()`/`end()`. When `const` versions of `begin()`/`end()` are provided, they are truly `const`;
that is, thread-safe" and "Use non-`const` views whenever possible. If you need thread-safety, work
with view copies in threads; don't share" (`doc/index.md:205-227`). Type erasure: `any_view<Ref, Cat>`
(`view/any_view.hpp:549`), no standard counterpart.

**13. Safety.** As standard (UB); `RANGES_ASSERT` in debug.

**14. Other axes.** None beyond the standard.

**15. Conformance table.** Same category results as the standard for containers. Differences:
rvalue containers are not `viewable_range` (no `owning_view`); move-only views and iterators do not
satisfy range-v3's concepts; `views::filter` is spelled `remove_if_view` internally and is
bidirectional at most, not const-iterable.

**16. Pain points and debates.** range-v3 is the reference implementation from which C++20 ranges
came (N4128, quoted in P2415R2). Divergence since C++20 (copyable views, no owning view, no move-only
iterators) means range-v3 code and standard code differ in what can be piped. The const and
validity rules above are documented, not enforced.

**17. Terminology.** "action" = eager in-place container transformation (no standard term);
"cardinality" = static size class; `bounded` was range-v3's earlier name for `common`
(**unverified**); `view_facade`'s "cursor" is a helper for implementing iterators, unrelated to the
Flux cursor.

---

## Family 4: Flux

Three states, kept separate below:

- **Released**: tag `v0.4.0` (2024-08-15). `main` at `307be64` has 182 more commits but the same
  sequence/cursor model (directory renamed `op/` → `adaptor/`, the `sequence` concept now also
  requires `read_at_unchecked`, `move_at`, `move_at_unchecked`, `for_each_while`, with defaults).
  README: "Flux is still pre-1.0 and in rapid development".
- **devel** (`c4a5513`, 2025-10-24; 66 commits not on `main`, 33 `main` commits not on `devel`):
  adds the **iterable** model (`include/flux/core/iterable_concepts.hpp`) next to the unchanged
  cursor `sequence` model. The **collection** model is **not** on devel: no file on `main`, `devel`
  or `pr/iterable` mentions `begin_pos`, `inc_pos` or `collection` (git grep).
- **Proposed only**: the `collection` concept with totally ordered positions, `filter` as
  single-pass only, `filter_collection`, pipe syntax. Source: discussion 242.

Paths are relative to the Flux clone; "main:" = `main` at `307be64`, "v0.4:" = tag `v0.4.0`,
"devel:" = `devel` at `c4a5513`.

**1. Names and hierarchy.**
- Released: `sequence` → `multipass_sequence` → `bidirectional_sequence` → `random_access_sequence`
  → `contiguous_sequence`; orthogonal `bounded_sequence`, `sized_sequence`, `infinite_sequence`,
  `read_only_sequence`, `const_iterable_sequence`, `writable_sequence_of`, `adaptable_sequence`.
  Cursor concepts `cursor` (movable) → `regular_cursor` → `ordered_cursor`
  (main: `include/flux/core/concepts.hpp:35-47, 160-316`). `contiguous_sequence` requires
  `bounded_sequence` (`concepts.hpp:243-247`).
- devel adds: `iteration_context` (has `element_type` and `run_while(pred) -> iteration_result`),
  `iterable`, `sized_iterable`, `reverse_iterable`, `adaptable_iterable`
  (devel: `iterable_concepts.hpp:28-33, 344-353, 397-400, 506-509, 515-517`). Every `sequence` and
  every `std::ranges::input_range` is iterable (`iterable_concepts.hpp:133-135`).
- Proposed 1.0 (discussion 242): `iterable` (single pass, internal iteration) and `reverse_iterable`;
  `collection` (multipass, positions) with refinements permutable, bidirectional, random access,
  contiguous. `sequence` is replaced. `bounded` dropped: "All collections are finite and bounded".

**2. Required operations.**
- Released: `sequence_traits<S>` (or nested `flux_sequence_traits`) supplies `first(seq)`,
  `is_last(seq, cur)`, `read_at(seq, cur)`, `inc(seq, cur)`; optional `read_at_unchecked`,
  `move_at`, `for_each_while` (defaults in `default_sequence_traits`, `concepts.hpp:370-438`);
  `dec` for bidirectional; `inc(seq, cur, offset)` and `distance(seq, from, to)` for random access;
  `last(seq)` for bounded; `size(seq)` for sized (defaulted from `distance(first, last)` for
  random-access bounded sequences); `data(seq)` for contiguous (`concepts.hpp:126-262`).
- devel iterable: `iterate(it)` returns a context; `ctx.run_while(pred)` returns `complete` or
  `incomplete`; derived `step(ctx, fn)` and `next_element(ctx)` returning `flux::optional`
  (`iterable_concepts.hpp:35-92`); `reverse_iterate(it)`; `iterable_size(it)`. Customisation via
  member `iterate()` or `iterable_traits<T>` (`iterable_concepts.hpp:98-135`).
- Proposed collection: `begin_pos`, `end_pos`, `inc_pos`, `read_at_unchecked` (the first three take the
  collection by const reference); derived `next_pos`, `is_valid_position`, `is_readable_position`,
  checked `read_at`, `try_read_at`; refinements `swap_at_unchecked`/`swap_at`, `dec_pos`/`prev_pos`,
  `distance`/`offset_pos`, `as_span` (discussion 242).

**3. Positions.**
- Released: the cursor. README: "Flux cursors are a generalisation of array *indices*, whereas STL
  iterators are a generalisation of array *pointers*" (main: `README.md:87`); every operation takes
  the sequence and the cursor. Equality only for `regular_cursor` (multipass); total order for
  random access via `ordered_cursor`. **Disagreement:** the docs define `ordered_cursor` as
  `regular_cursor<C> && std::three_way_comparable<C, std::strong_ordering>`
  (main: `docs/reference/concepts.rst:110-117`; same in v0.4), the header as
  `regular_cursor<Cur> && std::totally_ordered<Cur>` (main: `concepts.hpp:43-47`; v0.4:
  `concepts.hpp:37-39`). Invalidation: README claims "dangling cursors are not possible by design"
  and invalidation "will be caught by the bounds check at the next attempted read"
  (`README.md:103-104`). This holds for index cursors. It does not hold for `from_range` adaptors,
  whose cursor wraps a `std::ranges::iterator_t` (main: `include/flux/sequence/range.hpp`, class
  `range_sequence::cursor_type`), nor for subsequences, which store a raw `Base* base_`
  (main: `include/flux/core/slice.hpp:32`) and can outlive the base.
- devel iterable: no positions. Contexts are `immovable` and hold a pointer or iterator into the
  iterable (`iterable_concepts.hpp:137-261`).
- Proposed collection: positions `std::regular` and `three_way_comparable<P, strong_ordering>`.
  Stated reason: bounds checking, "including for slices passed to different threads" (discussion
  242, via page fetch).

**4. Traversal model.**
- Released: pull with separate read (`read_at`) and advance (`inc`), plus an internal-iteration
  customisation `for_each_while` used by algorithms (`concepts.hpp:412-436`). Single pass vs
  multipass: multipass iff the cursor is `regular` and `disable_multipass` is not set
  (`concepts.hpp:176-180`); docs recommend move-only cursors for single-pass sequences
  (`docs/reference/concepts.rst`, `multipass_sequence`). Multipass is expressed by copying cursors.
- devel iterable: internal iteration with resumption. `run_while` calls `pred` on each element until it
  returns false; the next call continues after the element that stopped it. For a single-pass
  sequence the adapter delays the increment (`inc_next_` flag) so that stopping does not consume an
  extra element (`iterable_concepts.hpp:199-232`); for input ranges the same with `increment_next_`
  (`iterable_concepts.hpp:137-170`). Read and advance are fused.
- Proposed: iterables for single pass; collections for multipass; the post calls the iterable model
  equivalent to Rust's iterator (seed digest; not re-confirmed in the fetched summary).

**5. Direction.**
- Released: `dec` on bidirectional sequences; reverse iteration needs bidirectional and bounded
  (`docs/reference/concepts.rst:221`).
- devel: `reverse_iterable` with its own context; default for bidirectional bounded sequences and
  bidirectional common ranges (`iterable_concepts.hpp:406-509`). Iterables can be reversible
  without being multipass: devel `filter` provides `reverse_iterate()` whenever the base is
  reverse-iterable (devel: `include/flux/adaptor/filter.hpp:64-77`), and infinite `repeat()` is
  iterable-only but reverse-iterable (commits `069050b`, `4fb7903`; devel:
  `include/flux/factory/repeat.hpp:42-44`).
- Proposed: open question whether `bidirectional` still pulls its weight given `reverse_iterable`.

**6. Jumps and distance.** Released: `inc(seq, cur, n)` and `distance` "in constant time"
(`docs/reference/concepts.rst:199`). Proposed: `offset_pos`, `distance`, constant time; open question
whether an out-of-range `offset_pos` is an error or unspecified (seed digest).

**7. Complexity requirements.**
- Released docs: `first`: "Constant if `multipass_sequence<Seq>`, otherwise linear";
  `is_last`, `last`, `read_at`: "Constant" (`docs/reference/sequence_access.rst:6-108`); bounded:
  past-the-end cursor "in constant time"; sized: size "in constant time" (`concepts.rst:221, 240`).
- **Disagreement between docs and implementation:** `filter_adaptor::first` is
  `cursor_type{flux::find_if(self.base_, std::ref(self.pred_))}`, linear and **not cached**
  (v0.4: `include/flux/op/filter.hpp:50-53`; main: `include/flux/adaptor/filter.hpp:48-51`), while
  the filter adaptor is multipass for a multipass base (`disable_multipass = !multipass_sequence<Base>`).
  So the documented "constant if multipass" does not hold for `filter`. Likewise `drop::first`
  advances `count` cursors each call (main: `include/flux/adaptor/drop.hpp:36-41`). This is the
  behaviour the 1.0 post wants to make official for `filter_collection` ("documentation will warn
  that complexity requirements may not be met"). It supports the post's claim that nobody noticed
  the missing cache, but it also means released Flux already violates its own documented
  guarantee.
- Released caches: only `cache_last` (caches the last cursor so a non-bounded sequence becomes
  bounded; "because this adaptor uses internal caching it is not const-iterable",
  `docs/reference/adaptors.rst:170-182`; main: `include/flux/adaptor/cache_last.hpp:20`), and
  single-pass `chunk` (`adaptor/chunk.hpp:23`) and `flatten` (inner cursor, `adaptor/flatten.hpp:42`)
  keep iteration state in the adaptor.
- Proposed: no caching in `filter_collection`; a `mutable` cache would need a mutex for const thread
  safety, rejected for performance (discussion 242).

**8. Size and finiteness.** Released: `sized_sequence`, `bounded_sequence`, and `infinite_sequence`
(trait `is_infinite`); "a sequence cannot be both a `bounded_sequence` and an `infinite_sequence`"
(`concepts.rst`, bounded section). devel: `sized_iterable`. Proposed: collections always finite;
infinite sequences become iterables only (devel already made infinite `repeat` and `unfold`
iterable-only, commits `069050b`, `2e6719f`). Open question: infinite collections with ordered
positions without a big integer.

**9. Mutation axes.** Released: `writable_sequence_of`, `read_only_sequence`, `swap_at`/`move_at`
(`concepts.hpp:264-293`); no structural mutation. Proposed: separate *permutable* refinement with
`swap_at` for proxy-element collections such as `zip`.

**10. Element access.** `element_t` may be a reference, prvalue or proxy; `rvalue_element_t`,
`const_element_t`, `common_element_t` (`concepts.hpp:67-109`). devel: `generator<T>` element type
`T&&` (commit `8ae756d`). Proposed `filter_collection` yields const elements as a deterrent, "not a
hard guarantee, since `const_cast` exists" (discussion 242).

**11. Slices and subsequences.** Released: `flux::slice(seq, from, to)` gives `subsequence<Base>`
whose cursors are the base's cursors (`include/flux/core/slice.hpp:29-134`), so positions are shared;
nested slices store a pointer to the inner subsequence (**unverified** whether they collapse).
Proposed: ordered positions make slice bounds checkable.

**12. Laziness and ownership.** Adaptors are lazy and own their base; an lvalue is accepted only if it
is trivially copyable (`adaptable_sequence`, `concepts.hpp:341-346`), otherwise `flux::ref` /
`mut_ref` (released). Const iteration: `const_iterable_sequence`; "Single-pass sequences are typically
not const-iterable. Multipass and higher sequences which cache elements for performance or correctness
reasons are not const-iterable" (`concepts.rst:322`). Because released `filter` does not cache, it is
const-iterable. devel: `filter::iterate() const` exists when the base is const-iterable
(devel `adaptor/filter.hpp:57-62`). Proposed: pipe syntax replacing member chaining; `std::ref`
replacing `flux::ref`; contexts borrow from the parent under an "exclusivity" rule; `as_range`
converts iterables to input-only ranges and is immovable, so it cannot be passed as an rvalue into
C++20 views (discussion 242). devel implements range-for over plain iterables through
"pseudoiterators" that "won't work with standard library algorithms" (commit `2259b11` message).

**13. Safety.** Released: checked `read_at` with "inexpensive universal bounds checking"
(`README.md:102`) for index-based sequences (`indexed_bounds_check`, main:
`include/flux/core/default_impls.hpp:27-31, 192-196`); error policy terminate (default), unwind or
fail-fast (`include/flux/core/config.hpp:15-30`); integer overflow checked in debug, wrapping in
release by default (`config.hpp:32`). `read_at_unchecked` is the opt-out. Proposed: checked
`read_at` fail-fast, optional-returning `try_read_at`.

**14. Other axes.** Contiguous sequences expose `data`; proposed `as_span`. No parallel or async
protocol. Segmentation not modelled.

**15. Conformance table.**

| Source | Released Flux | devel | Proposed 1.0 (discussion 242) |
|---|---|---|---|
| C array, contiguous sized std ranges (`vector`, `array`, `string`, `span`) | contiguous, bounded, sized sequence, index cursor (`default_impls.hpp:20, 170-196`) | same, plus iterable | contiguous collection |
| `deque` | via `from_range`: random access sequence, iterator cursor | same, plus iterable | random access collection ("sized random-access ranges become random-access collections") |
| `list`, `set`, `map`, `unordered_*` | via `from_range`: bidirectional or multipass sequence, iterator cursor | iterable (any `input_range`), reverse-iterable if bidirectional and common | iterable only ("Node-based containers are iterable only") |
| `forward_list` | via `from_range`: multipass | iterable | iterable only |
| istream | `from_istream`, `from_istreambuf`: single-pass sequence | iterable only (commits `3a1a09b`, `a0d34df`) | iterable |
| `flux::generator` | single-pass sequence | iterable only (commit `87c23f6`) | iterable |
| `filter` | multipass if base multipass, bidirectional if base bidirectional, not cached, const-iterable | same sequence behaviour plus iterable and reverse-iterable | `filter` iterable and reverse-iterable only; `filter_collection` multipass, const elements, uncached |
| `repeat` (infinite) | infinite sequence | iterable-only, reverse-iterable | iterable |
| `cache_last` | bounded, not const-iterable | unchanged | not mentioned |

**16. Pain points and debates.** From discussion 242 (read via page fetch) and the seed digest:
- Symptoms blamed on separating read from advance for single-pass sources: poor code generation for
  filter, `transform | filter` double evaluation, `take(n)` on stream wrappers (seed digest; the last
  matches P2406R5).
- Mutation through filter (shared with C++ ranges, D, Rust per the post; Revzin's post shows the
  Rust case).
- Public replies visible: vittorioromeo (2025-05-29) objects to following the standard library's
  design; pkasting (2025-06-02) says pipelines hurt compile times and binary size and suggests Rappel's
  continuation-style free functions, preferring "one opinionated API"; tcbrindle (2025-06-01/02) offers
  a `flux::compose` alternative to `|`; spinicist (2025-06-03) prefers member functions; Limezero
  (2025-06-03) argues Flux's identity was "ranges with normal syntax"; SidneyCogdill (2025-06-04)
  gives diagnostics advice for `operator|`. Four replies in the thread under vittorioromeo's comment
  are collapsed ("Show 4 previous replies") and I could not read them; raw HTML and the API returned
  403. In the page summary I obtained, no visible reply discusses the collection/position model,
  caching or filter semantics; the visible public debate was about syntax.
- Open questions listed in the post: bidirectional's value given reverse_iterable; infinite collections
  without BigInt; teaching range-for about iterables; `as_range`/pseudoiterator trade-offs.

**17. Terminology.**

| Flux term | Neutral term | False friends |
|---|---|---|
| sequence | iterable with external cursor | Swift `Sequence` is single-pass and internal-ish (`makeIterator`) |
| cursor | position that needs its sequence | range-v3 `view_facade` cursor; database cursor |
| `last` | past-the-end position | "last element" |
| bounded | end position available in O(1) | C++ `common_range` is the nearest; D "bounded" not used |
| iterable (devel) | single-pass internal-iteration source | Java `Iterable`, Python iterable (both external, pull) |
| iteration context | resumable internal iterator | Rust `Iterator` (pull, but similar role) |
| collection (proposed) | finite multipass with ordered positions | Swift `Collection` (positions need only `Comparable` indices; Swift indices are `Comparable`, so close), Java `Collection` (no positions) |
| position (proposed) | index-like position | C++ iterator (self-contained) |

---

## Family 5: Other C++ designs and the WG21 debates (reduced template)

Fields 1, 3, 4, 7, 12 and 16 only.

**Boost.Range / Boost.Iterator** (develop heads `7481e429`, `9340e6eb`). (1) Ranges as iterator pairs
(`iterator_range`), adaptors via `|` (`filtered`, `transformed`). (3, 4) Positions are Boost
iterators; pull. (7) `filtered_range` is an `iterator_range<filter_iterator<...>>`
(`include/boost/range/adaptor/filtered.hpp:25-31`); `filter_iterator`'s constructor calls
`satisfy_predicate()`, which skips to the first match (`include/boost/iterator/filter_iterator.hpp:93-103,
125-129`). So the linear search happens once, eagerly, at construction; `begin()` is then O(1) and
const. (12) Eager first-element search instead of lazy caching: constructing a filtered range costs a
search even if it is never iterated.

**think-cell library** (`9b334a4`). (1) Ranges with iterators, index-based ranges, and "generator
ranges" (callables taking a sink). (4) `tc::for_each` dispatches on the range kind, with overloads
named `CHUNK`, `ADL`, `INVOKERNG`, `INDEX`, `ITERATOR` (`tc/algorithm/for_each.h:140-167`); sinks
return `tc::break_or_continue` (`tc/algorithm/break_or_continue.h:21`), i.e. internal iteration with
early exit, like Flux's devel `run_while`. (3) Index ranges: positions plus the range, like Flux
cursors (`tc/range/index_iterator.h`, `index_range.h`). (7, 12) `filter_adaptor::begin_index()` is
a `const` member that searches from the base begin each call, with no cache
(`tc/range/filter_adaptor.h:106-117`); the predicate sees `tc::as_const(element)`. So think-cell
already does what the Flux post proposes for `filter_collection`: uncached, const-iterable, const
elements to the predicate.

**Rappel** (C++Now 2024, Bandela and Philip, "Rappel: Compose Algorithms, not Iterators - Google's
Alternative to Ranges"; talk metadata via web search, **secondary**). (1, 4) Composition based on a
generalisation of `<algorithm>` rather than of iterators; continuation-passing (push) style according
to a third-party summary (**secondary**). I found no public source repository to pin; the related
open-source library mentioned by the search is Bandela's "SPL" (**secondary**, not read). (16)
Cited in discussion 242 by pkasting as a lower-risk alternative to pipes.

**Revzin and Brindle on iteration models.** Revzin: P2415R2 (with Song) on what a view is; the 2023
mutating-filter post (field (d) above); "Iterators and Ranges: Comparing C++ to D, Rust, and Others"
(CPPP or C++Now 2021; venue inconsistent across secondary sources, talk not watched); a 2022 post on
output iterators (https://brevzin.github.io/c++/2022/02/06/output-iterators, not read). Brindle:
the talk "Iteration Revisited: A Safer Iteration Model for C++" (C++ on Sea 2023), listed in Flux
`README.md:126`; a CppCon 2023 version exists according to a search result (**secondary**);
discussion 242.
Josuttis: P3329R0 and P3725 series. Song: P3613R0. Müller (think-cell): P3431R0.

**WG21 papers relevant to these debates** (all verified by downloading unless marked).

| Paper | Title | Topic |
|---|---|---|
| P1207R4 | Movability of Single-pass Iterators | move-only input iterators |
| P1456R1 | Move-only views | views need only be movable |
| P1862R0 | Ranges adaptors for non-copyable iterators | adaptors over move-only iterators; no caching of them |
| P2210R2 | Superior String Splitting | `split` vs `lazy_split` |
| P2214R0 | A Plan for C++23 Ranges | roadmap |
| P2325R3 | Views should not be required to be default constructible | view concept |
| P2328R1 | join_view should join all views of ranges | `join` caching of prvalue inners |
| P2415R2 | What is a view? | `owning_view`, view semantics |
| P2442R1, P2443R1 | Windowing range adaptors: views::chunk and views::slide; views::chunk_by | caching in chunk/slide/chunk_by |
| P2406R5 | Add `lazy_counted_iterator` | `take` on input ranges over-reads |
| P2770R0 | Stashing stashing iterators for proper flattening | input iterators and join |
| P2846 (R2 read) | reserve_hint: Eagerly reserving memory for not-quite-sized lazy ranges | approximately sized ranges |
| P3137 (R0, R3) | views::to_input | input-only adaptor |
| P3828R0 | Rename the to_input view to as_input | renaming |
| P3138 (R0, R5) | views::cache_last / views::cache_latest | element cache |
| P3329R0 | Healing the Filter View | remove filter caching, relax `begin` complexity |
| P3613R0 | On the beating of horses, and other matters | rebuttal of P3329 |
| P3431R0 | Deprecate `const`-qualifier on begin/end of views | const iteration |
| P3725R0-R3 | Filter View Extensions for Input Ranges / for Safer Use | const begin for input-only filter; relaxed mutation rule (in the draft) |
| P2278 (R1; title from a search result, **secondary**; R4 not found at the 2021 URL) | cbegin should always return a constant iterator | constant ranges |
| P2502R2 | std::generator: Synchronous Coroutine Generator for Ranges | generator |
| LWG 579 | erase(iterator) for unordered containers should not return an iterator | unordered iteration cost (NAD) |

---

## Surprises

1. The draft already changed `filter_view` (P3725R3): const `begin` for input-only bases and a
   relaxed mutation rule, now only a note. The C++20/23 normative sentence "results in undefined
   behavior if the resulting value does not satisfy the filter predicate" is gone. The direction
   matches the Flux 1.0 proposal: the safe filter is the single-pass one.
2. Released Flux's `filter` (and `drop`) recompute `first` on every call with no cache, contradicting
   Flux's own documented "Constant if `multipass_sequence<Seq>`". think-cell's filter does the same,
   and Boost does the search eagerly at construction. Among the four C++ libraries, only the standard
   and range-v3 cache lazily.
3. The collection/position model of Flux 1.0 is not on `devel`. `devel` has only the iterable layer,
   on top of the unchanged cursor model; `filter` is still multipass there.
4. The standard uses one device (`non-propagating-cache`) for two unrelated purposes: complexity
   caches on forward views and iteration state on single-pass views. These are distinct causes of
   non-const-iterability, and usage data should keep them apart.
5. `std::hive` (C++26) has bidirectional iterators that are also `strong_ordering`-comparable,
   ordered positions without random access, which is exactly the Flux 1.0 position requirement.
6. Revzin's argument (2023), Song's (2025) and the Flux post (2025) agree on the substance: a lazy,
   multipass, mutable filter cannot be made safe. They disagree on which capability to give up.

## Disagreements between sources

1. Flux docs vs header: `ordered_cursor` is `three_way_comparable<C, strong_ordering>` in the docs,
   `totally_ordered<Cur>` in the code (v0.4.0 and main).
2. Flux docs vs implementation: documented O(1) `first` for multipass sequences vs linear, uncached
   `filter::first` and `drop::first`.
3. Flux README ("dangling cursors are not possible by design") vs `subsequence` holding a raw
   `Base*` and `from_range` cursors wrapping STL iterators.
4. C++23 normative filter mutation rule vs the draft's note (field (d)).
5. P3329R0 (caching is the root cause of filter's problems) vs P3613R0 and Revzin ("caching isn't
   really relevant"); P3329R0 wants linear `begin`, P3613R0 calls that change to the `range` concept
   breaking.
6. P3431R0's file name and title say P3431R0, its header says "P4331R0".
7. Revzin's comparison talk is dated CPPP 2021 by one forum source and C++Now 2021 by another.
8. The seed digest says the post calls the iterable model isomorphic to Rust's iterator; the page
   summary I obtained did not repeat that, so I could not confirm it.

## Questions that usage data could answer

1. How often is a `filter_view` (or Flux `filter`, range-v3 `remove_if_view`) iterated more than once
   (two range-for loops on one named view; passing it to a multipass algorithm such as
   `adjacent_find`, `max_element` over a view used again, `ranges::distance` then a loop)?
2. How often is a filter view stored in a named variable at all, as opposed to used once inline in a
   range-for or a single algorithm call? (A one-shot inline use would be unaffected by making
   filter single-pass.)
3. How often is an element mutated through a filter view (non-const reference binding in the loop,
   assignment through the iterator, a mutating algorithm on the view), and how often does the
   mutated member appear in the predicate?
4. How often is `filter` followed by an adaptor that needs bidirectional or multipass traversal
   (`reverse`, `slide`, `adjacent`, `chunk_by`, `drop_last`, `views::common` feeding a legacy
   algorithm)? This is the case P3725 makes fail to compile once `as_input` is inserted.
5. How often is a view passed to a function taking `const R&` (the P3431 pattern), and how many of
   those calls involve a non-const-iterable view (compile error today) versus a const-iterable one?
6. For `drop`, `drop_while`, `reverse`, `split`, `chunk_by`, `slide`: how often is `begin()` called
   more than once on the same view object (directly, or via `size()`, `empty()`, `front()`,
   `operator[]`)? This measures whether the amortized-O(1) caches are ever exercised.
7. How often is the underlying container modified after a caching view over it has been iterated
   and before the view is used again (the stale-cache case)?
8. What share of traversal sources are `vector`/`array`/`string`/`span` (contiguous) versus
   `deque`, `list`/`forward_list`, ordered and unordered associative containers, istreams and
   generators? This decides how much code falls on the "iterable only" side of Flux 1.0.
9. How often is `--` or `std::prev`/`reverse` applied to a non-random-access source, and how often
   could it be replaced by double-ended consumption (`reverse_iterable`) without multipass?
10. How often do index loops over random-access containers use non-monotonic or computed indices,
    versus `for (i = 0; i < n; ++i) a[i]` that needs only single pass?
11. How often are `transform | filter` pipelines written, and how often is `cache_latest`/`cache1`
    used to avoid the double evaluation?
12. How often is `views::take(n)` applied to an input range (istream view, generator), where the
    over-read of P2406 matters?
13. How often are infinite sources (`iota(0)`, `repeat(x)`, generators) followed by an operation that
    needs multipass or positions (`reverse`, slicing, storing iterators)? This bounds the cost of
    "collections are finite".
14. How often do range-v3 users use actions (`|=` with `actions::`), and what do they translate to in
    standard C++ code bases (hand-written erase-remove, `ranges::sort` then `unique`)?
15. How often do code bases pass a `const` filter or other caching view between threads, which would
    motivate a mutex-protected cache?
