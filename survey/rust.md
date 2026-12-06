# Rust: sequence and collection protocols (deep-tier survey)

> **Errata (from the independent re-check, `survey/verification.md` §0).**
> - **R2, refuted.** Disagreement 9 says the mutate-through-filter hazard cannot recur
>   within one traversal in Rust. It can: with `Cell` elements, a `filter` adaptor cloned
>   and zipped with itself prints `(2, 4)` then `(6, 6)` on rustc 1.97 (the program in
>   Revzin's 2023 post). Interior mutability plus a `Clone` of the adaptor reproduces the
>   C++ hazard.

Workstream A. Preliminary phase. Accessed 2026-12-06.

## How to read this report

- **Pins.** Standard library: rustc 1.97.0, commit
  `2d8144b7880597b6e6d3dfd63a9a9efae3f533d3` (2026-07-07), read from the
  toolchain's `rust-src` component. A citation such as
  `core/src/iter/traits/marker.rs:66` is relative to `library/` at that commit.
  rs-stl `3ae8e0f`, rayon `599425d` (1.12.0), itertools `bd1ca63` (0.15.0),
  ndarray `53df84a` (0.17.2). Every pin, and how each file was obtained, is in
  [`rust/sources.md`](rust/sources.md).
- **Status marks.** **[V]** verified: I read the primary source (or compiled a
  probe) in this session. **[S]** secondary. **[U]** unverified, from memory.
  **[A]** my own analysis or inference from verified facts (not a claim made by
  any source). Where no mark is given in a field, the citations in that field
  are [V].
- **Probes.** [`rust/trait-probe-results.md`](rust/trait-probe-results.md) is a
  compiler-checked table of which std iterator sources and adaptors implement
  `DoubleEndedIterator`, `ExactSizeIterator`, `TrustedLen`, `FusedIterator`
  and `Clone` (generator: `rust/probe_traits.py`).
  [`rust/probe_semantics.rs`](rust/probe_semantics.rs) demonstrates three
  behaviours cited below. No third-party code was built or run.
- **Neutral vocabulary** used in field 17: *single pass*, *multipass*,
  *double-ended consumption* (taking from both ends of a shrinking range) versus
  *bidirectional positions* (moving a position backwards), *random access*
  (constant-time offset and distance), *position* (a value that names an
  element independent of traversal state).

Family overview:

| # | Family | Position concept | Stability |
|---|---|---|---|
| 1 | std `Iterator` family | none (the iterator is the state) | stable core; several refinements unstable/internal |
| 2 | Slices and indexing | `usize` index into `[T]` | stable |
| 3 | Position-like APIs in std collections | cursors, keys, byte offsets | mixed, see table in §3 |
| 4 | rayon | split index inside `Producer` | stable crate (1.x) |
| 5 | Lending/streaming and async iteration | none | crates; std parts unstable |
| 6 | rs-stl | `Collection::Position: Regular + Ord` | 0.0.1, experimental |
| 7 | itertools, ndarray (reduced) | none / n-d index | stable crates |

---

## 1. The std `Iterator` family

**1. Names and hierarchy.**
`IntoIterator` (the `for` loop entry point) produces an `Iterator`. The
refinements of `Iterator` are *independent* subtraits, not a chain:

```
IntoIterator ──into_iter──▶ Iterator
                              ├── DoubleEndedIterator        (stable)
                              ├── ExactSizeIterator          (stable, safe: may lie)
                              ├── FusedIterator              (stable marker)
                              ├── TrustedLen                 (unstable, unsafe marker, #37572)
                              └── internal, #[doc(hidden)], no tracking issue:
                                  TrustedFused, TrustedRandomAccess(NoCoerce),
                                  InPlaceIterable, SourceIter
Consumers: FromIterator<A>, Extend<A>, Sum<A>, Product<A>
Range positions: Step (unstable, #42168) ⊂ TrustedStep (unstable, unsafe, #85731)
Adaptor with a cache: Peekable<I> (a struct, not a trait)
```

- `Iterator` is declared `pub const trait Iterator` (`core/src/iter/traits/iterator.rs:42`),
  `DoubleEndedIterator: [const] Iterator` (`double_ended.rs:43`).
- `ExactSizeIterator: Iterator` (`exact_size.rs:86`), `FusedIterator: Iterator`
  (`marker.rs:32`), `unsafe trait TrustedLen: Iterator` (`marker.rs:64-66`),
  `InPlaceIterable` (`marker.rs:87-101`), `TrustedStep: Step + Copy` (`marker.rs:114-116`),
  `TrustedFused` (`marker.rs:10-13`).
- `TrustedRandomAccess: TrustedRandomAccessNoCoerce` (`core/src/iter/adapters/zip.rs:507-576`),
  `SourceIter` (`core/src/iter/adapters/mod.rs:105`).
- `IntoIterator` (`collect.rs:283`), with a blanket impl for every `Iterator`
  (`collect.rs:317`); `FromIterator` (`collect.rs:134`), `Extend` (`collect.rs:397`),
  `Sum`/`Product` (`accum.rs:18`, `accum.rs:40`).
- `Step: Clone + PartialOrd + Sized` (`core/src/iter/range.rs:34`).
- Independence is observable: `Range<u64>` is `TrustedLen` but not
  `ExactSizeIterator`; `str::Chars` is double-ended but not exact-size;
  `HashMap::iter` is exact-size but not double-ended (probe table).

**2. Required operations.**
- `Iterator`: `type Item; fn next(&mut self) -> Option<Self::Item>` (`iterator.rs:46`, `:78`).
  Important provided methods: `size_hint(&self) -> (usize, Option<usize>)` (default
  `(0, None)`, `:189`), `try_fold(&mut self, init, f) -> R where R: Try` (`:2486`),
  `fold(self, init, f)` (`:2664`), `nth`, `count`, `last`, `by_ref` (`:1954`),
  `collect` (`:2077`), `rev` (requires `DoubleEndedIterator`, `:3443`), `cycle`
  (requires `Clone`, `:3590`), `rposition` (requires `ExactSizeIterator +
  DoubleEndedIterator`, `:3200`), `partition_in_place` (unstable; requires
  `DoubleEndedIterator<Item = &mut T>`, `:2334`), `advance_by` (unstable, `:310`).
- `DoubleEndedIterator`: `fn next_back(&mut self) -> Option<Self::Item>` (`double_ended.rs:96`);
  provided `try_rfold` (`:234`), `rfold` (`:305`), `nth_back`, `rfind`,
  `advance_back_by` (unstable, `:139`).
- `ExactSizeIterator`: `len(&self) -> usize`, provided; the default asserts
  `upper == Some(lower)` on `size_hint` (`exact_size.rs:116-123`). `is_empty`
  is unstable (`exact_size_is_empty`, #35428, `exact_size.rs:147`).
- `FusedIterator`, `TrustedLen`: no methods (markers).
- `IntoIterator`: `type Item; type IntoIter: Iterator<Item = Self::Item>; fn into_iter(self)`
  (`collect.rs:287-312`). `FromIterator::from_iter<T: IntoIterator<Item = A>>(iter: T) -> Self`
  (`:152`). `Extend::extend` (`:416`), with unstable `extend_one`/`extend_reserve`
  (`:420`, `:428`). `Sum::sum<I: Iterator<Item = A>>(iter: I) -> Self`, same for
  `Product` (`accum.rs:22`, `:44`).
- `Step`: `steps_between(&a, &b) -> (usize, Option<usize>)`, `forward_checked`,
  `backward_checked`, with provided `forward`/`backward` (`range.rs:49-162`).
- `Peekable`: `peek`, `peek_mut` (`peekable.rs:256`), `next_if` (`:287`),
  `next_if_eq` (`:313`), `next_if_map` (`:410`).
- Internal: `TrustedRandomAccess` exposes the hidden method
  `Iterator::__iterator_get_unchecked(&mut self, idx)` (used in `zip.rs:105`);
  `SourceIter::as_inner` (`adapters/mod.rs:105`).

**3. Positions.**
No position concept in the protocol. The iterator object *is* the traversal
state; it has no equality (`slice::Iter` does not implement `PartialEq`) [V by
absence in `core/src/slice/iter.rs`]. Escape hatches that recover a position-like
value from an iterator, all concrete, none generic:
- `slice::Iter::as_slice` (stable 1.4, `core/src/slice/iter.rs:135`),
  `slice::IterMut::into_slice` (`:274`), `vec::IntoIter::as_slice` (1.15,
  `alloc/src/vec/into_iter.rs:88`), `Chars::as_str` (`core/src/str/iter.rs:156`),
  `CharIndices::offset` (stable 1.82, `core/src/str/iter.rs:270`).
- `Range<A: Step>` is the one place where std iterates over position values:
  `Step` gives successor, predecessor and distance (`range.rs:20-66`). Its
  invariants require `steps_between(a, b) == (n, Some(n))` iff
  `forward_checked(a, n) == Some(b)` (`range.rs:43-48`). This is an
  Elements-of-Programming-style integral position; it is unstable to implement.
- `enumerate()` produces `usize` counts which users often treat as indices [A].

Validity: iterators that borrow a collection carry the borrow's lifetime
(`slice::Iter<'a, T>`), so the borrow checker forbids structural mutation of
the collection while the iterator is alive [A, follows from the type
signatures; the iterator docs do not state an invalidation rule].

**4. Traversal model.**
- Pull, with read and advance fused in `next` (`iterator.rs:78`). The `for`
  loop is defined by the Reference as `IntoIterator::into_iter` followed by
  repeated `Iterator::next` (Reference `expr.loop.for.desugar`,
  `src/expressions/loop-expr.md:193-224` at reference `8ae7bb4`).
- Internal iteration: `try_fold`/`fold` are push-style. The docs ask
  implementors to forward to inner parts: "try to have this call `try_fold()` on
  the internal parts from which this iterator is composed" (`iterator.rs:2424`);
  same for `fold` (`:2595`). Override
  status in `core/src/iter/adapters/` [V by grep]:
  - override both `try_fold` and `fold` (and `try_rfold`/`rfold` where
    double-ended): `Map`, `Filter`, `FilterMap`, `Enumerate`, `Chain`, `Flatten`,
    `FlatMap`, `Fuse`, `Inspect`, `Peekable`, `Rev`, `Skip`, `StepBy`, `Take`,
    `Cloned`, `Copied`, `ArrayChunks`, `ByRefSized`, `SkipWhile`
    (`SkipWhile` has no `try_rfold` since it is not double-ended).
  - `fold` obtained from `try_fold` by macro `impl_fold_via_try_fold!`:
    `MapWhile` (`map_while.rs:69`), `Scan` (`scan.rs:79`), `TakeWhile`
    (`take_while.rs:99`), `GenericShunt` (`adapters/mod.rs:205`).
  - partial: `Cycle` overrides `try_fold` (`cycle.rs:56`) but not `fold`;
    `Zip` overrides `fold` (specialised, `zip.rs:97`, `:242`) but not
    `try_fold`; `Intersperse` overrides `fold` only (`intersperse.rs:61`).
  - none: `MapWindows` (unstable).
- Single pass is the default meaning of `Iterator`. **Multipass** has two
  expressions, neither of which is a trait:
  1. *Clone the iterator.* `cycle` is the only std adaptor whose signature
     demands it (`iterator.rs:3590`); `Cycle` stores `orig` and `iter` and
     re-clones `orig` on exhaustion (`cycle.rs:15-43`). There is **no
     documented contract** that a clone replays the same sequence: the module
     docs do not mention `Clone` at all [V by grep of `core/src/iter/mod.rs`],
     and `rust/probe_semantics.rs` shows a `Clone` `from_fn` iterator whose
     clone yields `[1, 2, 3]` while the original then yields `[]`. Clone is
     also not cheap in general: `vec::IntoIter::clone` copies the remaining
     elements into a new allocation (`alloc/src/vec/into_iter.rs:534-537`).
     Mutable-reference iterators cannot be cloned (`iter_mut().filter(..)` is
     not `Clone`, probe table).
  2. *Re-borrow the collection.* Call `.iter()` again, or iterate `&v` again
     via `impl IntoIterator for &Vec<T>` (`alloc/src/vec/mod.rs:3970`). Here
     multipass is a property of the *source* (a re-derivable `IntoIterator`),
     not of the iterator.
  `by_ref` (`iterator.rs:1954`) gives partial consumption followed by
  continuation (resumption, not multipass).

**5. Direction.**
`DoubleEndedIterator` is **consumption from both ends of one shrinking range**,
not a position moving backwards: "both back and forth work on the same range,
and do not cross: iteration is over when they meet in the middle"
(`double_ended.rs:11-12`). There is no way to step back over an element already
yielded. Consequences:
- Reversal needs no multipass: `rev()` only requires `DoubleEndedIterator`
  (`iterator.rs:3443`), and `Filter::next_back` is simply `rfind` on the base
  (`filter.rs:175-177`), so `filter(..).rev()` works on a single-pass,
  double-ended source.
- The docs warn that back and front may disagree for stateful closures:
  `filter(..).last()` and `filter(..).next_back()` can return different
  elements (`double_ended.rs:73-94`; reproduced in `rust/probe_semantics.rs`:
  `Some((2, 'a'))` versus `Some((2, 'b'))`).
- Several adaptors need `ExactSizeIterator` to be double-ended, because the back
  end must know how far it is from the front: `Enumerate`, `Skip`, `Take`,
  `StepBy`, `Zip`, `ArrayChunks` (where clauses at `enumerate.rs:175`,
  `skip.rs:191`, `take.rs:151`, `step_by.rs:102`, `zip.rs:116`,
  `array_chunks.rs:112`). `Zip::next_back` first trims the longer side with
  `len()` and repeated `next_back` (`zip.rs:174-199`).
- An in-place reordering algorithm exists in this model: unstable
  `partition_in_place` works on any `DoubleEndedIterator<Item = &mut T>` by
  swapping elements taken from the front and back (`iterator.rs:2334-2337`) [A:
  this is a permutation algorithm expressed with double-ended consumption and no
  positions, relevant to Flux open question 1].

**6. Jumps and distance.**
`nth(n)`, `advance_by(n)` (unstable) and `nth_back`/`advance_back_by`
(unstable) skip elements. Their default is `n` calls to `next`; slice iterators
override them [U for exact override list]. There is no distance operation
between two iterators. `Step::steps_between` is a distance on range values
(`range.rs:49`). No complexity is stated for `nth` [V: no complexity text in
its doc; the only explicit complexity statement in `iterator.rs` is
"Time complexity: *O*(*n*)" for `partition_in_place`, `iterator.rs:2311`].

**7. Complexity requirements.**
- None in the traits. Quoted guarantees are about laziness and termination, not
  cost: "Iterators (and iterator adapters) are *lazy*. This means that just
  creating an iterator doesn't _do_ a whole lot. Nothing really happens until
  you call `next`." (`core/src/iter/mod.rs:275-277`); "`fold()`, and similar
  methods that traverse the entire iterator, might not terminate for infinite
  iterators" (`iterator.rs` doc of `fold`).
- `size_hint`: "It is not enforced that an iterator implementation yields the
  declared number of elements … must not be trusted to e.g., omit bounds checks
  in unsafe code. An incorrect implementation of `size_hint()` should not lead
  to memory safety violations." (`iterator.rs:130-140`).
- `ExactSizeIterator` is safe, so "`unsafe` code **must not** rely on the
  correctness of `Iterator::size_hint`"; `TrustedLen` gives the extra guarantee
  (`exact_size.rs:16-20`).
- `TrustedRandomAccess` is the only place where cost appears: "The iterator's
  `size_hint` must be exact and cheap to call" (`zip.rs:511`).
- Caches: std iterator adaptors need no cache to uphold a complexity guarantee
  because none is promised. `Peekable` stores one look-ahead item,
  `peeked: Option<Option<I::Item>>` (`peekable.rs:20`). `Skip` stores the
  pending count `n` and applies it lazily (`skip.rs:21-23`). `Filter` caches
  nothing (`filter.rs`).
- Documented exceptions where the implementation is knowingly wrong:
  `ExactSizeIterator` for `Range<u32>`/`Range<i32>` and `RangeInclusive<u16>`/`<i16>`
  "are incorrect per the reasoning above, but removing them would be a breaking
  change … `(0..66_000_u32).len()` … on 16-bit platforms, … continue to give a
  wrong result" (`range.rs:1068-1073`, `:1104-1109`).
- Specialisation can change asymptotic cost: the in-place-collect module notes
  that with `TrustedRandomAccessNoCoerce` "This can turn some iterators into a
  noop, i.e. it reduces them from O(n) to O(1). This particular optimization is
  quite fickle" (`alloc/src/vec/in_place_collect.rs:80-87`).

**8. Size and finiteness.**
- Infinite iterators are allowed: "Iterators do not have to be finite"
  (`core/src/iter/mod.rs:317-319`); `0..` has `size_hint` `(usize::MAX, None)`
  (`iterator.rs` doc of `size_hint`).
- `size_hint` is lower bound plus optional upper bound; `None` means unknown or
  larger than `usize` (`iterator.rs:121-128`).
- `ExactSizeIterator`: exact, must fit in `usize`. Adaptors that lengthen do not
  get it: "This is why `Chain<A, B>` isn't `ExactSizeIterator`" (`exact_size.rs:24-32`).
- `TrustedLen`: exact *or* upper bound `None` only when the length exceeds
  `usize::MAX`, with lower bound `usize::MAX` (`marker.rs:37-47`). Shortening
  adaptors usually cannot have it: "This is why `Skip<I>` isn't `TrustedLen`,
  even when `I` implements `TrustedLen`" (`marker.rs:49-58`). But `Skip<I>` *is*
  `TrustedLen` when `I: TrustedRandomAccess` (`skip.rs:285-289`), so the trait
  doc is true only for the bound it names [V; a nuance, not a contradiction].
- `FusedIterator`: after the first `None`, always `None` (`marker.rs:15-19`).
  Without it, `next` may return `Some` again ("Individual iterators may choose
  to resume iteration", `core/src/iter/mod.rs:43-46`, e.g. `mpsc::TryIter`).

**9. Mutation axes.**
- In-place element mutation via `iter_mut()` yielding `&mut T` (one of "the
  three forms of iteration", `core/src/iter/mod.rs:60-69`).
- Permutation: no swap protocol on iterators; the exception is unstable
  `partition_in_place` (field 5).
- Structural change: not expressible through `Iterator`; collections provide
  `drain`, `retain`, `extract_if` (e.g. `LinkedList::extract_if`, stable 1.87,
  `alloc/src/collections/linked_list.rs:1164`; `HashMap::extract_if`, stable
  1.88, `std/src/collections/hash/map.rs:816`).
- Sinks: `FromIterator` (build a new collection) and `Extend` (append).
  `Vec::extend` specialises on `TrustedLen` to reserve exactly
  (`alloc/src/vec/spec_extend.rs:24-26`, `alloc/src/vec/mod.rs:4049`).
- In-place sink: `collect::<Vec<_>>()` on a pipeline whose source is
  `vec::IntoIter` (or `Box<[T]>`, `BinaryHeap`) reuses the source allocation
  when every adaptor is `InPlaceIterable + SourceIter` and layouts fit
  (`alloc/src/vec/in_place_collect.rs:6-13`). `InPlaceIterable` promises that
  "for each step at least one value of the iterator's underlying source has been
  moved out and the result of the iterator chain could be inserted in its place"
  (`marker.rs:74-78`); `EXPAND_BY`/`MERGE_BY` constants bound one-to-many and
  many-to-one adaptors such as `flatten` and `array_chunks` (`marker.rs:91-100`).

**10. Element access.**
By value: `next` returns `Option<Item>`, where `Item` may be `&'a T`,
`&'a mut T` or an owned value (`core/src/iter/mod.rs:60-69`). Items cannot
borrow from the iterator itself because `Item` has no lifetime parameter tied
to `&mut self` (`iterator.rs:46`, `:78`) — this is why lending iterators exist
(§5). A yielded `&'a T` stays valid for the source borrow `'a`, independent of
further `next` calls [A from the signature].

**11. Slices and subsequences.**
No subsequence type in the protocol. `take`, `skip`, `step_by` produce new
iterator types (`Take<I>`, …); they nest (`Take<Skip<I>>`) and share no
positions with the base [A]. Contiguous subsequences are a slice concern (§2).

**12. Laziness and ownership.**
Adaptors are lazy and take `self` by value, owning the inner iterator
(`iterator.rs:831` for `map`, etc.). Whether the underlying data is owned or
borrowed is decided by the source (`iter()` borrows, `into_iter()` owns).
Iterating needs `&mut self`, so there is no "const iteration" of an adaptor;
re-iteration of borrowed data is done by re-deriving (field 4) [A]. Thread
safety: ordinary auto traits; no `Sync` obligation is placed on adaptors [A].
If an adaptor panics, the iterator is "in an unspecified (but memory safe)
state" (`core/src/iter/mod.rs:264-267`).

**13. Safety.**
Exhaustion is `None`, not an error. Calling `next` after `None` on a non-fused
iterator is permitted, result unspecified by the trait (`double_ended.rs:14-17`).
Out-of-range `nth` returns `None`. `size_hint` misuse must not cause unsoundness
(field 7). The unsafe markers (`TrustedLen`, `TrustedRandomAccess`,
`InPlaceIterable`, `SourceIter`) shift the burden to implementors; the
`TrustedRandomAccess` contract has five numbered call-order conditions and a
history of a soundness fix ("created in PR #85874 to fix soundness issue
#85873", `zip.rs:569`).

**14. Other axes.**
- Parallel splitting: not in std (see rayon, §4).
- Async: `AsyncIterator` unstable (`core/src/async_iter/async_iter.rs:13-17`, §5).
- Contiguity: recoverable only by concrete escape hatches (`as_slice`, field 3)
  and internally by `TrustedRandomAccess`.
- Segmentation: none generic; `VecDeque::as_slices` (§3) and `Chain` are the
  practical patterns [A].
- **Internal specialisation traits** recover capabilities that the public
  protocol erases:
  - `TrustedRandomAccess(NoCoerce)` — "An iterator whose items are
    random-accessible efficiently" (`zip.rs:507`). Implemented by slice
    iterators, `Windows`, `Chunks*`, `RChunks*` (`core/src/slice/iter.rs:1446-3001`),
    `str::Bytes` (`core/src/str/iter.rs:405`), `VecDeque` iterators
    (`alloc/src/collections/vec_deque/iter.rs:226`), integer `Range`s up to
    pointer width (`range.rs:1076-1094`), `vec::IntoIter` for `T: NonDrop`
    (NoCoerce only, `alloc/src/vec/into_iter.rs:525-530`). Preserved by `Map`,
    `Enumerate`, `Zip`, `Skip`, `Fuse`, `Cloned`, `Copied`. Used by `Zip` to
    index both sides with one counter (`zip.rs:268-269`), and by `Skip`/`StepBy`
    to become `TrustedLen`.
  - `InPlaceIterable` + `SourceIter` — allocation reuse in `collect` (field 9).
  - `TrustedLen` — exact reservation in `Vec::extend`/`collect`.
  - `TrustedStep` — makes `Range<A>` `TrustedLen` (`range.rs:1150`, `:1180`,
    `:1539`).
  - `TrustedFused` — specialises `Fuse`.
  In effect std has a hidden random-access iterator protocol that user types
  cannot implement on stable [A].

**15. Conformance table.**
Compiler-verified for sources and for adaptors applied to `slice::Iter`
(full table: `rust/trait-probe-results.md`):

| source | DE | ES | TL | Fused | Clone |
|---|---|---|---|---|---|
| `Vec`/slice `iter`, `into_iter`; `VecDeque::iter`; `BTreeMap::iter` | yes | yes | yes | yes | yes |
| `LinkedList::iter`, `BinaryHeap::iter` | yes | yes | no | yes | yes |
| `HashMap::iter`, `HashSet::iter` | **no** | yes | no | yes | yes |
| `BTreeMap::range` | yes | no | no | yes | yes |
| `str::chars`, `char_indices`, `split` | yes | no | no | yes | yes |
| `str::bytes` | yes | yes | yes | yes | yes |
| `Range<i32>` | yes | yes | yes | yes | yes |
| `Range<u64>`, `Range<i64>`, `RangeInclusive<i32>` | yes | **no** | yes | yes | yes |
| `RangeFrom<i32>` (infinite) | no | no | yes | yes | yes |
| `slice::windows`, `chunks` | yes | yes | yes | yes | yes |
| `slice::chunk_by` | yes | no | no | yes | yes |
| `iter::repeat` (infinite) | **yes** | no | yes | yes | yes |
| `iter::from_fn` | no | no | no | no | yes* |

\* `Clone` because the closure is `Clone`; the clone need not replay (field 4).

Adaptor preservation rules, from the `impl` where clauses (source references in
field 5 and `core/src/iter/adapters/*.rs`):

| adaptor | DE if | ES if | TL if | Clone |
|---|---|---|---|---|
| `map`, `copied`, `cloned` | I: DE | I: ES | I: TL | derived |
| `inspect` | I: DE | I: ES | **never** (no impl in `inspect.rs`) | derived |
| `filter`, `filter_map` | I: DE | never | never | derived |
| `enumerate` | I: DE + ES | I: ES | I: TL | derived |
| `zip` | A, B: DE + ES | A, B: ES | A, B: TL | derived |
| `chain` | A, B: DE | never | A, B: TL | derived |
| `rev` | I: DE | I: ES | I: TL + DE | derived |
| `skip` | I: DE + ES | I: ES | I: TrustedRandomAccess | derived |
| `take` | I: DE + ES | I: ES | I: TL | derived |
| `step_by` | I: DE + ES | I: ES | I: TrustedRandomAccess | derived (not Fused) |
| `skip_while`, `take_while`, `map_while`, `scan` | never | never | never | derived |
| `peekable`, `fuse` | I: DE | I: ES | I: TL | derived |
| `flatten`, `flat_map` | outer and inner DE | never | only if inner items are arrays (`flatten.rs:697-711`) | derived |
| `cycle` | never | never | never | requires I: Clone |
| `&mut I` (`by_ref`) | I: DE | I: ES | I: TL | not Clone |

`Clone` is `#[derive(Clone)]` on almost all adaptors (`chain.rs`, `map.rs`, … one
`derive(Clone)` each), so a chain is `Clone` iff the source and closures are.

**16. Pain points and debates.**
- No collection traits at all: RFC 235 removed the old `Collection`/`Mutable`
  traits "rather than reform them, we should eliminate them altogether -- *for
  now*", because without higher-kinded types a trait cannot declare `iter()`
  (RFC 235 §"Removing the traits", `text/0235-collections-conventions.md:266-290`,
  and §"Lack of iterator methods"). GATs (RFC 1598) later made the lifetime
  family expressible, but no std collection trait followed [V for RFC text; [A]
  that none followed, by absence in `library/`].
- `ExactSizeIterator` is safe and therefore untrustworthy; `TrustedLen` has been
  unstable since issue #37572 (`marker.rs:64`).
- Specialisation-based internal traits give std types capabilities that user
  types cannot opt into on stable (field 14) [A].
- Known wrong `ExactSizeIterator` impls kept for compatibility (field 7).
- `Chain` is not `ExactSizeIterator` (overflow argument, `exact_size.rs:24-32`),
  while rayon's indexed `Chain` panics on overflow instead (§4) — a different
  answer to the same problem.

**17. Terminology.**

| Rust term | neutral term | false friends |
|---|---|---|
| iterator | single-pass cursor-plus-range (a *generator* of values) | C++ "iterator" is a position; Rust's is closer to a C++20 input *range* or D *InputRange* |
| `DoubleEndedIterator` | double-ended consumption | C++ "bidirectional iterator" (moves a position backwards); Swift `BidirectionalCollection` |
| `ExactSizeIterator` / `len` | exact remaining count | C++ `sized_range` (size of the whole range, not the remainder) |
| `TrustedLen` | trusted exact count | — |
| `Step` | integral position / successor | EoP "Iterator" (successor function) |
| `size_hint` | count bounds | Swift `underestimatedCount` (lower bound only) |
| "fused" | idempotent exhaustion | — |
| "adapter" | lazy view / transducer stage | Java "Spliterator" (splittable source) |

---

## 2. Slices and indexing: the de facto random-access and multipass protocol

**1. Names and hierarchy.**
- The built-in dynamically sized types `[T]` and `str`, borrowed as `&[T]`,
  `&mut [T]`, `&str`.
- `ops::Index<Idx>` / `ops::IndexMut<Idx>` (`core/src/ops/index.rs`) give
  `a[i]` syntax.
- `SliceIndex<T: ?Sized>` (sealed, unsafe trait, stable 1.28,
  `core/src/slice/index.rs:145-163`) is implemented for `usize`, the range types,
  `(Bound<usize>, Bound<usize>)`, the new `core::range` types and two unstable
  wrappers `core::index::Clamp` and `Last` (`sliceindex_wrappers`, #146179,
  `core/src/index.rs:1-40`; `index.rs:109-142`).
- `Deref<Target = [T]>` on `Vec<T>` (`alloc/src/vec/mod.rs:3782`) and
  `Deref<Target = str>` on `String` (`alloc/src/string.rs:2831`) make all slice
  methods available on the owners. This was an explicit design decision: "the
  proposal is for `Vec<T>` to implement `Deref<[T]>` … In this scheme, `Vec` and
  `String` are really 'smart pointers' around the corresponding slice types"
  (RFC 235, `text/0235-collections-conventions.md:1313-1326`).
- Arrays `[T; N]` coerce to slices.

**2. Required operations.**
- `Index::index(&self, idx: Idx) -> &Self::Output`; `IndexMut::index_mut`
  (`ops/index.rs:73`, `:179`).
- `SliceIndex`: `get`, `get_mut` (returning `Option`), `get_unchecked`,
  `get_unchecked_mut` (unsafe, raw pointers), `index`, `index_mut`
  (`slice/index.rs:171-208`).
- On `[T]`: `len`, `get`, `get_unchecked`, `split_at(_mut)`, `iter`,
  `iter_mut`, `swap`, plus the algorithm table below.

Algorithm placement — what std puts on `[T]` (needs a contiguous slice) versus
on `Iterator` (single pass). "Minimum capability" is my classification in
EoP/STL terms [A]; locations and stability are [V] (`core/src/slice/mod.rs` and
`alloc/src/slice.rs` unless noted; "U" = unstable).

| operation | where in std | minimum capability actually needed [A] | iterator-based counterpart in std |
|---|---|---|---|
| `sort`, `sort_by`, `sort_by_key`, `sort_by_cached_key` | `[T]` (alloc) | random access + mutation (stable merge-type sort) | none |
| `sort_unstable*` | `[T]` (core) | random access + swap | none |
| `partial_sort_unstable*` (U) | `[T]` | random access + swap | none |
| `select_nth_unstable*` | `[T]` | random access + swap | none |
| `binary_search*`, `partition_point` | `[T]`, `VecDeque` | random access (forward with O(n) steps would do) | none (`Iterator::position` is linear) |
| `reverse` | `[T]` | double-ended + swap | `Iterator::rev` is a *view*, not in-place |
| `rotate_left/right` | `[T]`, `VecDeque` | forward + swap (rs-stl's `rotate` needs only this, §6) | none |
| `swap`, `swap_with_slice`, `fill`, `copy_from_slice`, `copy_within` | `[T]` | random access / contiguity | `for x in iter_mut()` for `fill` |
| `windows`, `array_windows` | `[T]` | multipass forward | `Iterator::map_windows` (U), buffers N items; itertools `tuple_windows` (clones items) |
| `chunks*`, `rchunks*`, `as_chunks` | `[T]` | multipass / slicing | `Iterator::array_chunks` (U) |
| `chunk_by(_mut)` | `[T]` | multipass forward | itertools `chunk_by` (buffers) |
| `split*`, `splitn*`, `split_inclusive*` | `[T]` | multipass forward (subslices) | none generic |
| `split_at(_mut)`, `split_first/last`, `split_off*` | `[T]` | slicing at a position | none |
| `get_disjoint_mut` | `[T]` (stable), `HashMap` (1.86) | random access, disjointness check | none |
| `contains`, `starts_with`, `ends_with` | `[T]` | single pass (`ends_with`: double-ended) | `Iterator::any`, `eq` |
| `is_sorted*` | `[T]` and `Iterator` (1.82) | single pass | `Iterator::is_sorted` |
| `partition_dedup*` (U), `dedup*` (Vec), `retain` (Vec) | `[T]`/`Vec` | forward + mutation | `filter` + `collect` (allocates) |
| `concat`, `join`, `to_vec`, `repeat` | `[T]` (alloc) | single pass | `flatten().collect()` |
| `partition_in_place` (U) | `Iterator` | double-ended over `&mut T` | — |
| `max`, `min`, `fold`, `position`, `find`, `count`, `sum` | `Iterator` only | single pass | — |
| `rposition` | `Iterator` | double-ended + exact size | — |

This is the standard library's answer to "what needs more than single pass":
every such algorithm is on the concrete type `[T]`, never on a trait [A]. The
rs-stl README states the same diagnosis: "rust implements algorithms like
`sort` on inbuilt slice type `[T]` and use implicit conversion trick for
maintaining ergonomics" (rs-stl `README.md:11-13`).

**3. Positions.**
`usize` indices, totally ordered, meaningful without the container (plain
integers) and never invalidated in a tracked way: inserting into a `Vec`
silently shifts what index `i` means [A]. Range indices are `Range<usize>` etc.
`str` indices are byte offsets that must lie on char boundaries (§3).

**4. Traversal model.**
Random access by index, or by borrowing an iterator from the slice. Multipass is
free: a `&[T]` is `Copy`, so any number of traversals can be derived from it [A].

**5. Direction.**
Both directions by index arithmetic; `iter()` is double-ended.

**6. Jumps and distance.**
Index arithmetic on `usize`; O(1). `Index`/`SliceIndex` do not state a
complexity [V, no complexity text in `ops/index.rs` or `slice/index.rs`];
O(1) is a property of `[T]` (a pointer plus length) and of the collections table
in `std/src/collections/mod.rs:111-118` (`get(i)` O(1) for `Vec`, `VecDeque`).

**7. Complexity requirements.**
- Stated: `sort_unstable` "*O*(*n* \* log(*n*)) worst-case" (`slice/mod.rs:3083`,
  `:3145`, `:3200`); stable `sort` "*O*(*n* \* log(*n*)) worst-case"
  (`alloc/src/slice.rs:72`); `sort_by_cached_key` "*O*(*m* \* *n* + *n* \*
  log(*n*)) worst-case" (`alloc/src/slice.rs:258-259`); `select_nth_unstable`
  "runs in *O*(*n*) time" (`slice/mod.rs:3467`), with a median-of-medians
  fallback that "guarantees linear runtime for all inputs" (`:3480-3483`);
  `partial_sort_unstable` "*O*(*n* + *k* \* log(*k*)) worst-case" (`:3260`);
  `rotate_left` "Takes linear (in `self.len()`) time" (`:3864-3866`); `contains`
  "This operation is *O*(*n*)" (`:2564`).
- **Not stated**: `binary_search*` (doc at `slice/mod.rs:2850-2920` has no
  complexity), `partition_point` (`:4790-4855`, says only "performs a kind of
  binary search"), `reverse` [V, by reading those doc blocks].
- `Index` makes no promise: `HashMap` implements `Index<&Q>`
  (`std/src/collections/hash/map.rs:1501`) at expected O(1), `BTreeMap`
  implements `Index<&Q>` (`alloc/src/collections/btree/map.rs:2638`) at
  O(log n) (`std/src/collections/mod.rs:116-118`), `VecDeque` `Index<usize>`
  (`vec_deque/mod.rs:3808`) at O(1). `LinkedList` has no `Index` [V by grep].
  So `a[i]` syntax is not a random-access signal [A].

**8. Size and finiteness.** Always finite, exact `len()`.

**9. Mutation axes.**
`&mut [T]`: element mutation, swap, in-place algorithms; no structural change
(a slice cannot grow). Structural change is on `Vec` (`insert`, `remove`,
`drain`, `splice`, `retain`, `dedup`, `extract_if`) [U for the full Vec list;
`dedup`/`retain` names V].

**10. Element access.** `&T`/`&mut T` references into contiguous memory.

**11. Slices and subsequences.**
A subslice is again `[T]` — slices nest to the same type, and positions are
*re-based* (index 0 of `&v[3..]` is `v[3]`), so subslice indices do not share
positions with the base [A, from the definition of slicing]. `split_at_mut`
yields two disjoint `&mut [T]`, the basis of safe parallel mutation.

**12. Laziness and ownership.**
Slice methods are eager; iterators over slices are lazy. A slice borrows; `Vec`
owns.

**13. Safety.**
- Index out of range: panic. The Reference: "a check will be performed at
  run-time that will put the thread in a _panicked state_ if it fails"
  (`src/expressions/array-expr.md:107-108`); `Index::index` "May panic if the
  index is out of bounds" (`ops/index.rs:67-69`).
- `get`/`get_mut` return `Option`; RFC 235 made this a convention: "Any
  collection implementing `Index` … should also provide a `get` method … as a
  non-failing variant that returns an `Option` value"
  (`text/0235-collections-conventions.md:1109-1113`).
- `get_unchecked`: undefined behaviour out of range (unsafe).
- Unstable `Clamp` index saturates instead of panicking (`core/src/index.rs:9-29`).
- `binary_search` on unsorted input: "the returned result is unspecified and
  meaningless" (`slice/mod.rs:2851-2852`) — not UB.

**14. Other axes.** Contiguity is the defining property; `as_simd` (U),
`align_to`, `as_chunks` exploit it. Parallel splitting via `split_at_mut` and
`chunks_mut`; rayon builds on these (§4).

**15. Conformance table.**

| type | slice methods via | `Index<usize>` | contiguous | notes |
|---|---|---|---|---|
| `[T; N]` | unsizing | yes | yes | |
| `Vec<T>` | `Deref` | yes (`SliceIndex`, `vec/mod.rs:3859`) | yes | |
| `Box<[T]>`, `Rc<[T]>`, `Arc<[T]>` | `Deref` | yes [U for Rc/Arc] | yes | |
| `VecDeque<T>` | **no**; `make_contiguous()` returns `&mut [T]` | yes (`vec_deque/mod.rs:3808`) | no (ring buffer) | re-implements `binary_search*`, `partition_point`, `rotate_*`, `swap` itself (`vec_deque/mod.rs:3203-3359`, `:3075`, `:1031`) |
| `String`/`str` | `Deref<str>`; byte slice via `as_bytes` | ranges only; `usize` rejected with a dedicated diagnostic (`slice/index.rs:150-160`) | yes | |
| `LinkedList`, `HashMap`, `BTreeMap` | no | no / key / key | no | |

**16. Pain points and debates.**
- Algorithms tied to contiguity: a ring buffer must either linearise
  (`make_contiguous`, "this can be used to sort a deque",
  `vec_deque/mod.rs:2842-2847`) or duplicate algorithms (`VecDeque::binary_search_by`
  splits into `as_slices()` halves, `vec_deque/mod.rs:3249-3263`) [V for code; A
  that this is a cost of the missing abstraction].
- No user-defined random-access type can reuse `sort`, `binary_search` etc.
  unless it can produce a real `&mut [T]` (rs-stl's motivation, §6).
- Index validity across mutation is untracked (field 3).

**17. Terminology.**

| Rust | neutral | false friends |
|---|---|---|
| slice `[T]` | contiguous random-access view | Python/Go "slice" (Go slices own capacity and can grow); C++20 `std::span` is the closest; Swift `Slice` shares indices with its base, Rust subslices do not |
| `Index` | subscript syntax | not "random access" — `HashMap: Index` |
| "chunks" | fixed-size partition | — |
| "windows" | sliding window | — |

---

## 3. Position-like APIs in std collections

**1. Names and hierarchy.** Concrete APIs, no shared trait:

| API | type | stability |
|---|---|---|
| `LinkedList::cursor_front/back(_mut)` → `Cursor`, `CursorMut` | element-pointing cursor with ghost | unstable `linked_list_cursors` #58533 (`alloc/src/collections/linked_list.rs:579-589`), RFC 2570 |
| `BTreeMap::lower_bound/upper_bound(_mut)` → `Cursor`, `CursorMut`, `CursorMutKey` (also `BTreeSet`) | gap cursor | unstable `btree_cursors` #107540 (`alloc/src/collections/btree/map.rs:2892`, `:2945`, `:3015`) |
| `BTreeMap::range(_mut)` | ordered range query → DE iterator | stable 1.17 (`btree/map.rs:1429`, `:1469`) |
| `BTreeMap::first_key_value`, `pop_first` … | ends | stable 1.66 (`btree/map.rs:810`, `:872`) |
| `BTreeMap::split_off`, `extract_if(range, pred)` | split / structural | stable 1.11 / 1.91 (`btree/map.rs:1561`, `:1624`) |
| `HashMap::entry` → `Entry` | key as position, single lookup | stable 1.0 (`hash/map.rs:1013`), RFC 216 |
| `BTreeMap::entry` | same | stable 1.0 (`btree/map.rs:1501`) |
| `HashSet::entry`, `BTreeSet::entry` | same | unstable (#60896, #133549) |
| `HashMap::get_disjoint_mut` | several keys at once | stable 1.86 (`hash/map.rs:1172`) |
| `HashMap::try_insert` | | unstable #82766 |
| `HashMap` raw-entry API | | **absent** from std 1.97 [V by grep: no `raw_entry` in `std/src/collections/hash/map.rs`]; its removal history is [U] |
| `VecDeque::as_slices(_mut)`, `make_contiguous`, `range(_mut)` | segment access | stable 1.5 / 1.48 / 1.51 (`vec_deque/mod.rs:1635`, `:2898`, `:1791`) |
| `vec_deque::Iter::as_slices` | segments of a partially consumed iterator | unstable #123947 (`vec_deque/iter.rs:53`) |
| `str::is_char_boundary` | byte-offset validity | stable 1.9 (`core/src/str/mod.rs:373`) |
| `str::floor_char_boundary`, `ceil_char_boundary` | round a byte offset | stable 1.91 (`str/mod.rs:422`, `:465`) |
| `str::char_indices` → `(usize, char)`; `CharIndices::offset` | byte position of next char | stable 1.0 / 1.82 (`str/mod.rs:1120`, `str/iter.rs:270`) |

**2. Required operations.**
- `linked_list::Cursor`: `index() -> Option<usize>`, `move_next`, `move_prev`,
  `current`, `peek_next`, `peek_prev`, `front`, `back`, `as_list`;
  `CursorMut` adds `insert_after/before`, `remove_current(_as_list)`,
  `split_after/before`, `splice_after/before`, `push_/pop_front/back`
  (`linked_list.rs`, impl blocks after `:1325`).
- `btree_map::Cursor`: `next`, `prev`, `peek_next`, `peek_prev` (each returns
  `Option<(&K, &V)>`); `CursorMut` adds `insert_after/before` (returning
  `Result<(), UnorderedKeyError>`), unsafe `*_unchecked` variants,
  `remove_next/prev`, `as_cursor`, unsafe `with_mutable_key`.
- `Entry`: `or_insert`, `or_insert_with`, `and_modify`, `key` … [U for full list].

**3. Positions.**
- `LinkedList` cursor: the doc says "Cursors always rest between two elements in
  the list, and index in a logically circular way … there is a 'ghost'
  non-element that yields `None` between the head and tail"
  (`linked_list.rs:1325-1333`), but the struct holds
  `current: Option<NonNull<Node<T>>>` and an `index` (`:1340-1342`) and the API
  has `current()` returning "the element that the cursor is currently pointing
  to" (`:1443-1447`). The implementation is element-pointing with a ghost; the
  "between two elements" sentence describes the ghost case only [V; recorded as
  a doc/implementation disagreement].
- `BTreeMap` cursor: genuinely gap-based: "Cursors always point to a gap between
  two elements in the map, and can operate on the two immediately adjacent
  elements" (`btree/map.rs:3103-3104`); the field is an edge handle
  (`:3108-3111`).
- Both cursors carry the collection's borrow lifetime, so they cannot outlive or
  observe mutation by others; there is no equality or ordering on cursors [V
  for absence of `PartialEq` impls in these files; A for the consequence].
- Keys (`HashMap`, `BTreeMap`) are value positions meaningful without the
  container; `BTreeMap` keys are totally ordered (`K: Ord`).
- `str` byte offsets: `usize`, totally ordered, valid only on char boundaries:
  `is_char_boundary` "Returns `false` if `index` is greater than `self.len()`"
  (`str/mod.rs:345-351`).

**4. Traversal model.** Cursors are pull-style with separate move and read
(`move_next` then `current`), unlike `Iterator::next`. BTree cursor `next()`
fuses read and move. Range queries return ordinary iterators.

**5. Direction.** Both cursors move both ways (`move_prev`, `prev`): these are
the only bidirectional *positions* in std [A].

**6. Jumps and distance.** `LinkedList` cursor `index()` reports a position
number; no jump. `BTreeMap::lower_bound(Bound<&Q>)` is a logarithmic seek
[U for the cost statement; the collections table gives `range` O(log n),
`std/src/collections/mod.rs:118`].

**7. Complexity requirements.** Per collection in the module table
(`std/src/collections/mod.rs:74-122`), e.g. `LinkedList` `get(i)`
O(min(i, n-i)), `HashMap` O(1)~ expected, `BTreeMap` O(log n), `VecDeque`
`rotate_left` "*O*(min(n, len() - n))" (`vec_deque/mod.rs:3054-3056`). No cache
is needed by cursors [A].

**8. Size and finiteness.** All finite with O(1) `len()` [U for `LinkedList`
O(1) len; it stores a length field — not re-checked].

**9. Mutation axes.** `CursorMut` (both) does structural insert/remove at the
cursor; BTree insertion checks ordering and returns `UnorderedKeyError`, or is
unsafe-unchecked. `Entry` performs insert-or-update with one lookup.
`extract_if` (all four collections, stable 1.87-1.91) is a structural filter.

**10. Element access.** References; BTree `CursorMutKey` hands out `&mut K`
behind an `unsafe` constructor.

**11. Slices and subsequences.** `LinkedList::split_off`, cursor
`split_after/before` return new lists; `BTreeMap::range` is a borrowed view as an
iterator; `VecDeque::as_slices` returns two slices (segmented view).

**12. Laziness and ownership.** Cursors and range iterators borrow the
collection.

**13. Safety.** Cursor ghost yields `None`; out-of-range `str` slicing panics
(`slice_error_fail`, `str/mod.rs:68-83`); `str::get` returns `Option` [U];
`VecDeque` index out of range panics [U].

**14. Other axes.** `VecDeque` is segmented (two slices); `make_contiguous`
linearises in place without allocating (`vec_deque/mod.rs:2842-2847`).

**15. Conformance table.**

| collection | iterator DE/ES (probe) | bidirectional position | random access | ordered positions |
|---|---|---|---|---|
| `Vec`, `[T]` | yes/yes | index | yes | yes (`usize`) |
| `VecDeque` | yes/yes | index | yes (not contiguous) | yes |
| `LinkedList` | yes/yes | cursor (unstable) | no | cursor `index()` only |
| `BTreeMap`/`Set` | yes/yes (`range`: yes/no) | cursor (unstable), key | no | yes (keys) |
| `HashMap`/`Set` | **no**/yes | key only | no | no |
| `BinaryHeap` | yes/yes | none | no | no |
| `String`/`str` (chars) | yes/no | byte offset | bytes only | yes (`usize`) |

**16. Pain points and debates.** Both cursor APIs have been unstable for years
(tracking issues #58533, #107540) [V for issue numbers in source; [U] for the
reasons]. String indexing by `usize` is rejected at compile time with a pointer
to `.chars().nth()` (`slice/index.rs:150-160`), which is linear [A].

**17. Terminology.**

| Rust | neutral | false friends |
|---|---|---|
| cursor (LinkedList) | element position with sentinel | C++ iterator with `end()` |
| cursor (BTreeMap) | gap position | Swift index (element), Rust LinkedList cursor (element) |
| entry | key position with pending insertion | Java `Map.Entry` (a key-value pair, no insertion state) |
| char boundary | valid code-point offset | Swift `String.Index` (opaque) |

---

## 4. rayon: `ParallelIterator` and `IndexedParallelIterator`

**1. Names and hierarchy.**
`IntoParallelIterator` (`rayon/src/iter/mod.rs:222`) → `ParallelIterator:
Sized + Send` (`:359`) → `IndexedParallelIterator: ParallelIterator`
(`:2449`). Plumbing (`src/iter/plumbing/mod.rs`): `Producer` (`:56`),
`UnindexedProducer` (`:231`), `Consumer` (`:123`), `UnindexedConsumer` (`:208`),
`Folder` (`:154`), `Reducer` (`:197`), `ProducerCallback` (`:17`). Sinks:
`FromParallelIterator` (`mod.rs:3290`), `ParallelExtend` (`:3343`).

**2. Required operations.**
- `ParallelIterator`: `type Item: Send`; `drive_unindexed<C: UnindexedConsumer>`
  (`mod.rs:2410`); optional `opt_len() -> Option<usize>` (`:2428`).
- `IndexedParallelIterator`: `len()` (`:3220`), `drive<C: Consumer>` (`:3236`),
  `with_producer<CB: ProducerCallback>` (`:3253`). Indexed-only adaptors include
  `zip`, `enumerate`, `rev`, `skip`, `take`, `step_by`, `chunks`, `interleave`,
  `fold_chunks`, `collect_into_vec`, `position_first`, `cmp` (`mod.rs:2532-3148`).
- `Producer`: `type IntoIter: Iterator + DoubleEndedIterator + ExactSizeIterator`;
  `into_iter`, `split_at(self, index) -> (Self, Self)`, `min_len`, `max_len`,
  `fold_with` (`plumbing/mod.rs:56-103`).
- `UnindexedProducer`: `split(self) -> (Self, Option<Self>)`, `fold_with`
  (`plumbing/mod.rs:231-240`).

**3. Positions.** An index exists only inside `Producer::split_at` ("one
produces items `0..index`, the other `index..N`", `plumbing/mod.rs:95-97`). It is
not exposed to users and "each producer will always produce a fixed number of
items N. However, this number N is not queryable through the API; the consumer
is expected to track it" (`:44-46`).

**4. Traversal model.** Push (consumer-driven) with recursive splitting;
leaves run a sequential `Iterator`. Single pass per split.

**5. Direction.** `rev()` is indexed-only; the producer's sequential iterator
must be double-ended (`plumbing/mod.rs:63`).

**6. Jumps and distance.** `split_at(index)` is the jump. Rayon does not state
its cost; the design assumes it is cheap [A].

**7. Complexity requirements.** Not stated as requirements. Splitting is
adaptive ("Rayon automatically normally attempts to adjust the size of parallel
splits", `plumbing/mod.rs:73-76`).

**8. Size and finiteness.** Indexed iterators have exact `len()`. Rayon's indexed
`Chain` adds lengths with `checked_add(..).expect("overflow")`
(`rayon/src/iter/chain.rs:71-73`), i.e. it panics where std refuses
`ExactSizeIterator` for `Chain` (§1 field 8). Infinite: `repeat` is unindexed;
`repeat_n` indexed [V by the conformance lists below].

**9. Mutation axes.** `par_iter_mut`, `par_chunks_mut` (slice-based, via
`split_at_mut`). Sinks `collect`, `collect_into_vec` (indexed: writes into
pre-sized vector), `ParallelExtend`.

**10. Element access.** Items must be `Send`; references to slice elements.

**11. Slices and subsequences.** Producers are subsequences (split halves).

**12. Laziness and ownership.** Lazy until a consumer drives it.

**13. Safety.** Panics propagate; `panic_fuse` adaptor stops work early (exists
as `PanicFuse`, list below) [U for exact semantics].

**14. Other axes.** What the *source* must provide:
- **Indexed**: a `Producer` that can split at an arbitrary index in a known
  length and whose sequential part is double-ended and exact-size — in effect a
  random-access range [A]. Slices, `Vec`, ranges, `VecDeque` (as a `Chain` of
  its two slices, `rayon/src/collections/vec_deque.rs:40-56`).
- **Unindexed**: something that can split "somewhere": "you just ask them to
  split 'somewhere'" (`plumbing/mod.rs:223-230`); e.g. `str::par_chars` splits at
  a char midpoint (`rayon/src/str.rs:49-56`, `:488-496`).
- **Anything else**: `par_bridge` wraps any `Iterator + Send` in
  `Mutex<Fuse<Iter>>` and hands items out under the lock
  (`rayon/src/iter/par_bridge.rs:92`, `:102-106`).
- `HashMap`, `HashSet`, `BTreeMap`, `BTreeSet`, `LinkedList` are made parallel
  "by first collecting into a temporary `Vec`, then iterating that"
  (`rayon/src/collections/mod.rs:7-20`; uses at `hash_map.rs:19`,
  `btree_map.rs:18`, `linked_list.rs:18`).

**15. Conformance table.** From `impl … IndexedParallelIterator for` versus
`impl … ParallelIterator for` in `rayon/src` [V by grep]:
- Indexed: `Chain`, `Chunks*`, `Cloned`, `Copied`, `Enumerate`, `Inspect`,
  `Interleave(Shortest)`, `Intersperse`, `Map`, `MapInit`, `MapWith`, `MinLen`,
  `MaxLen`, `MultiZip`, `Once`, `Empty`, `PanicFuse`, `RepeatN`, `Rev`, `Skip`,
  `StepBy`, `Take`, `Update`, `Windows`, `ArrayWindows`, `Zip`, `ZipEq`,
  `FoldChunks(With)`, slice/vec `Iter`, `IterMut`, `IntoIter`, `Drain`.
- Unindexed only: `Filter`, `FilterMap`, `FlatMap(Iter)`, `Flatten(Iter)`,
  `Fold(With)`, `TryFold(With)`, `SkipAny(While)`, `TakeAny(While)`,
  `WhileSome`, `Positions`, `ChunkBy(Mut)`, `Repeat`, `IterBridge`, `WalkTree*`,
  all `str` iterators (`Chars`, `CharIndices`, `Bytes`, `Split*`, `Lines`,
  `Matches`, …), `UnzipA/B`, `UniformBlocks`, `ExponentialBlocks`.
- Note: `str::Bytes` is `TrustedRandomAccess` in std but unindexed in rayon [A:
  rayon derives byte iteration from the unindexed `str` splitting].

**16. Pain points and debates.** `Producer` inlines `IntoIterator` because
"rust-lang/rust#20671 prevents us from declaring the DoubleEndedIterator and
ExactSizeIterator constraints on a required IntoIterator trait"
(`plumbing/mod.rs:48-55`). `UnindexedProducer` is not a supertrait of
`Producer` "because to do so would require producers to carry their own length"
(`plumbing/mod.rs:227-230`).

**17. Terminology.**

| rayon | neutral | false friends |
|---|---|---|
| indexed | random-access splittable, exact size | Java `Spliterator.SUBSIZED` is closest |
| producer | splittable source | — |
| consumer / folder / reducer | sink tree | Clojure reducer (no splitting) |

---

## 5. Lending/streaming iterators and async iteration (brief)

**1. Names and hierarchy.**
- GAT lending pattern [A, standard formulation since GATs; RFC 1598
  `text/1598-generic_associated_types.md` is the language basis]:
  `trait LendingIterator { type Item<'a> where Self: 'a; fn next<'a>(&'a mut self) -> Option<Self::Item<'a>>; }`
  — not in std [V by grep: no `LendingIterator` in `library/core`].
- `streaming-iterator` crate: `trait StreamingIterator { type Item: ?Sized;
  fn advance(&mut self); fn get(&self) -> Option<&Self::Item>; fn next(&mut self)
  -> Option<&Self::Item> }` (`src/lib.rs:67-91` at `69069dc`), plus
  `DoubleEndedStreamingIterator`, `StreamingIteratorMut`.
- `lending-iterator` crate 0.1.7: a hand-rolled, GAT-agnostic `LendingIterator`
  with `Item<'lt>` emulated through a helper trait (`src/lending_iterator/_mod.rs:73-97`).
- `futures_core::Stream`: `poll_next(self: Pin<&mut Self>, cx) -> Poll<Option<Item>>`,
  `size_hint`; `FusedStream`, `TryStream` (`futures-core/src/stream.rs:39-179`).
- std `AsyncIterator` (unstable `async_iterator`, #79024, RFC 2996): same shape
  as `Stream` (`core/src/async_iter/async_iter.rs:13-80`).
- `gen` blocks (RFC 3513, #117078): unstable. With rustc 1.97 edition 2024,
  `gen { yield 1; }` fails with "gen blocks are experimental"; in edition 2021
  `gen` is not a keyword (probe in this session) [V].

**2-14 (condensed).**
- *Element access/lifetimes* — the reason for this family: `Item<'a>` may borrow
  from the iterator, so the item is invalidated by the next `next`/`advance`.
  `StreamingIterator` **separates advance from read** (`advance` + `get`), the
  opposite of std's fused `next` [V for the signatures; A for the comparison to
  Flux's §6 question on separated read/advance].
- *Multipass, positions, random access*: none.
- *Direction*: `DoubleEndedStreamingIterator` exists in the crate.
- *Async*: pull via `poll_next` with pinning; read and advance fused.
- *Generators*: RFC 3513 notes `gen` blocks cannot hold borrows across `yield`
  because `Iterator::next` takes `&mut self`, not `Pin<&mut Self>`
  (`text/3513-gen-blocks.md:161-171`), and leaves `size_hint` as an open
  question (`:708-714`).
- *Safety*: ordinary `Option` termination; `Stream` after completion is
  unspecified unless `FusedStream` [U for exact wording].

**15. Conformance table.** Not applicable (no std implementors of a lending
trait). `std::io::Lines`/`BufRead::read_line` are the std-side workaround
(allocate or reuse a caller buffer) [U].

**16. Pain points and debates.** Adaptors on GAT lending iterators hit
higher-ranked bound limits (e.g. closures returning borrows from their argument);
rs-stl's author describes the same limitation for lifetime GATs (§6 field 16)
[A for the general claim; V for the rs-stl text].

**17. Terminology.** "streaming iterator" (crate) = "lending iterator" (GAT
community term) = item borrows from the iterator; false friend: Java/Scala
"Stream" (a lazy, possibly parallel pipeline, not lending), futures "Stream"
(async iterator).

---

## 6. rs-stl (position-based `Collection` hierarchy)

Pinned at `3ae8e0f7c689bcfe855634a6b5adb5548026a621` (2026-02-25), crate `stl`
0.0.1; 6.5 kLOC of Rust in `src/` [V by `wc`]. Read, not built.

**1. Names and hierarchy (as implemented, `src/core.rs`).**

```
SemiRegular = Send + Eq         Regular = SemiRegular + Clone      (core.rs:12-21)

Collection ─┬─ BidirectionalCollection ── RandomAccessCollection   (traversal)
            ├─ ReorderableCollection ── MutableCollection           (mutation)
            ├─ LazyCollection                                       (laziness)
            └─ UnsafeSubSequence ── UnsafeMutableSubSequence        (slice machinery)
Safe wrappers: Slice<'a, C>, SliceMut<'a, C>       (src/slice.rs, src/slice_mut.rs)
```

Every refinement repeats its bound on the subsequence type, e.g.
`trait BidirectionalCollection: Collection where Self::SubSequence:
BidirectionalCollection` (`core.rs:196-199`); `MutableCollection:
ReorderableCollection<SubSequence: UnsafeMutableSubSequence>` (`core.rs:314-318`).

**2. Required operations.**
- `Collection` (`core.rs:32-184`): associated types `Position: Regular + Ord`,
  `Element`, `ElementRef<'a>: Deref<Target = Element>`, `SubSequence:
  UnsafeSubSequence<Position = .., Element = .., SubSequence = Self::SubSequence>`.
  Required: `start`, `end`, `form_next(&self, &mut Position)`,
  `at(&self, &Position) -> ElementRef<'_>`, `slice(&self, from, to) -> Slice<'_,
  Self::SubSequence>`. Provided (O(n) defaults): `form_next_n`,
  `form_next_n_limited_by`, `next`, `next_n`, `next_n_limited_by`, `distance`,
  `count`, `underestimated_count`.
- `BidirectionalCollection`: required `form_prior`; provided `form_prior_n`,
  `form_prior_n_limited_by`, `prior`, `prior_n`, `prior_n_limited_by`
  (`core.rs:196-283`).
- `RandomAccessCollection`: no methods; a promise that the `_n`/`distance`
  methods are O(1): "Random access collections can move any position any
  distance and measure distance between positions in O(1) time"
  (`core.rs:285-293`).
- `ReorderableCollection`: `swap_at(&mut self, &i, &j)`, `slice_mut`
  (`core.rs:296-311`). `MutableCollection`: `at_mut` (`core.rs:314-321`).
- `LazyCollection`: `compute_at(&self, &i) -> Element` (`core.rs:187-193`).
- `UnsafeSubSequence`: unsafe `unsafe_at<'a>`, `unsafe_slice`, `set_start`,
  `set_end` (`core.rs:327-363`); `UnsafeMutableSubSequence::unsafe_at_mut`
  (`core.rs:369-382`).

**3. Positions.**
- **`Position` requires `Ord` in the code**: `type Position: Regular + Ord;`
  (`core.rs:34`). This settles the seed's question. The design document is
  internally inconsistent: `docs/design.md:33` shows `Regular + Ord`, while
  `docs/design.md:270` shows `type Position: Regular;`.
- `Regular` includes `Send` (`core.rs:12`), so positions must be sendable.
- Stated reason for `Ord`: "`Ord` so that bounds checks are possible for slices"
  (`design.md:64`); "`Collection` mandates its `Position` to be `Ord` so that
  slices can provide bounds check and eliminate any chances for data races"
  (`design.md:238-239`).
- Where `Ord` is actually used: the array slice type asserts
  `start_position <= i < end_position` with `assert!` (always on) in `at`,
  `swap_at`, `unsafe_slice`, `set_start`, `set_end`
  (`src/std_impl/array/array_slice.rs:125-175`), and `Vec`/array `slice`
  assert `from <= to && to <= len` (`vec_impl.rs:58`, `array_impl.rs:83`).
  The generic `UnsafeSlice<C>` for user collections performs **no** bounds
  check at all; `unsafe_at` forwards to the whole collection's `at`
  (`src/unsafe_slice.rs:180-200`), and the safe `Slice::at` calls `unsafe_at`
  directly (`src/slice.rs:424`). So the `Ord` requirement is
  only exploited by concrete integer-indexed slices [V for code; A for the
  conclusion]. The library's `precondition!` macro is `debug_assert!`
  (`src/util.rs:5-12`), so documented preconditions are unchecked in release.
- Positions are plain values independent of the collection's lifetime (README:
  "Because Positions doesn't depend on lifetime of collection, they are suitable
  for memory safe programming languages like rust", `README.md:28-29`).
  Invalidation is not tracked [A].
- `ReversedCollection` positions wrap the base position and invert `Ord`
  (`src/collections/reversed.rs:25-55`); `start` is the base `end`, and `at`
  calls `base.prior(p)` each time (`:86-101`) — the C++ `reverse_iterator`
  offset-by-one scheme [V].

**4. Traversal model.** Position-based, read (`at`) separate from advance
(`form_next`). Multipass by copying positions (`Regular: Clone`). Iteration
adaptors turn a slice into a Rust `Iterator`: `CollectionIter::next` pops the
first element of a `Slice` (`src/iterators/collection_iterator.rs`, `next`), and
is double-ended for bidirectional collections.

**5. Direction.** `BidirectionalCollection::form_prior` moves a position
backwards — true bidirectional positions, unlike std. `reversed()` is an O(1)
lazy view (`algo/bidirectional_collection_ext/mod.rs:49`).

**6. Jumps and distance.** `next_n`, `prior_n`, `distance`, with `_limited_by`
variants that clamp at a limit position (`core.rs:80-142`). O(1) only for
`RandomAccessCollection` by convention (no enforcement).

**7. Complexity requirements.** Stated per method ("O(1) for
`RandomAccessCollection`; O(`n`) otherwise", e.g. `core.rs:71-72`) and per
algorithm. Disagreement found by reading: `reverse` claims "O(n)"
(`algo/bidirectional_collection_ext/mod.rs:18-19`) but loops
`while s.count() > 1 { … drop_first(); drop_last(); }` (`:35-39`), and `count`
defaults to an O(n) walk, so it is O(n²) for a bidirectional, non-random-access
reorderable collection; all such collections shipped in the library are random
access, so the gap is latent [V for code; A for the complexity]. `partition_point`
claims "O(log n) for RandomAccessCollection, O(n) otherwise"
(`algo/collection_ext/mod.rs:742-743`) and implements the classic halving
binary search, which matches [A]. No caches.

**8. Size and finiteness.** `count()` (O(n) default); `underestimated_count`
(Swift-style). Collections are finite by construction (`end()` must exist) [A].
`CollectionIter::size_hint` returns `(underestimated_count(), None)`
(`collection_iterator.rs:42-44`), i.e. never exact.

**9. Mutation axes.** Two separate tiers: `ReorderableCollection` (swap only,
"internally reordering", `core.rs:295-301`) and `MutableCollection` (`&mut
Element`). No structural mutation. `MutableCollection` requires
`ReorderableCollection` (`core.rs:314-315`).

**10. Element access.** `at` returns `ElementRef<'_>`, a `Deref` proxy so that
computed elements (e.g. `Range<i32>`, `String` chars as `ValueRef<char>`) can be
collections (`src/std_impl/string/string_impl.rs:6-12`). `LazyCollection::compute_at`
returns by value. The author documents this proxy as a workaround (field 16).

**11. Slices and subsequences — the Slice/Whole design.**
- *Design doc* (`docs/design.md:36-40`, `:74-81`, `:269-291`): an associated type
  `Whole` "always denotes the original collection", `slice` returns
  `Slice<'_, Self::Whole>`, "This way slices never nest".
- *Code*: the associated type is named **`SubSequence`**, not `Whole`; it must be
  an `UnsafeSubSequence` whose own `SubSequence` is itself
  (`core.rs:47-51`); `slice` returns `Slice<'_, Self::SubSequence>`
  (`core.rs:179-183`). For arrays and `Vec` the subsequence is the raw-pointer
  type `ArraySlice<T>` (`array_slice.rs:9-35`), for `String` it is
  `StringSlice` (`string_slice.rs`), for user types the generic
  `UnsafeSlice<C>` holding `*const C` plus two positions (`unsafe_slice.rs:9-18`).
  `Slice<'a, C>` is a lifetime-carrying safe wrapper around one such value
  (`slice.rs:9-18`). Slices therefore never nest
  (`Slice<'_, ArraySlice<T>>::slice` returns `Slice<'_, ArraySlice<T>>`) and
  **share positions with the base**: "The slice share positions with `self`"
  (`core.rs:178`) [V].
- Slice operations (inherent on `Slice`/`SliceMut`): `pop_first`, `pop_last`,
  `pop_prefix_upto`, `pop`, `pop_while`, `pop_end`, `pop_suffix_from`,
  `pop_prefix_through`, the `drop_*` family, `split_at`, `split_after`,
  `split_where`, `split_evenly_in(_with_min_size)` (`slice.rs:50-367`).
- So the doc's `Whole` was replaced by an unsafe subsequence abstraction; the
  docs (`design.md`, `how_to_use.md:126`) still use `Whole` [V; doc/code
  disagreement].

**12. Laziness and ownership.** `reversed()` and slices are lazy views; `slice`
borrows; `Slice` and `SliceMut` are `unsafe impl Send` with no bound on
`Element: Sync` (`slice.rs:367-370`, `slice_mut.rs:406-409`). A shared `Slice`
of `Cell<T>` elements sent to a scoped thread while the owner keeps a shared
borrow would allow unsynchronised access [A, possible unsoundness; not tested,
because building the crate was out of scope].

**13. Safety.** Array-like slices panic on out-of-range positions (`assert!`,
field 3). Preconditions elsewhere are `debug_assert!` only. `String` positions
are not validated as char boundaries: `char_len_for` returns 0 for a
continuation byte (`src/std_impl/string/util.rs:5-12`), so `form_next` at a
non-boundary would not advance and `at` would `unwrap` an empty decode
(`string_impl.rs:27-38`) [A by reading; not run]. `UnsafeSlice::count` returns
the *whole* collection's count (`unsafe_slice.rs:112-114`); it is shadowed by
`Slice`'s default `count` in safe use [V for code; A that it is a latent bug].

**14. Other axes.** Parallelism: `ParallelCollectionExt` splits a collection
with `splitting_evenly_in_with_min_size(threads, 512)` and runs tasks on a
`rayon_core::ThreadPool` (`algo/collection_ext/parallel.rs:9-50`;
`src/exec/mod.rs`). Only find/predicate algorithms are parallel. No async,
no segmentation.

**15. Conformance table** (`src/std_impl/`, `src/collections/` [V]):

| type | Coll. | Bidir. | RA | Reorderable | Mutable | Lazy |
|---|---|---|---|---|---|---|
| `[T; N]` | yes | yes | yes | yes | yes | — |
| `&[T]` | yes | yes | yes | — | — | — |
| `&mut [T]` | yes | yes | yes | yes | yes | — |
| `Vec<T>` | yes | yes | yes | yes | yes | — |
| `Range<int>`, `RangeInclusive<int>` | yes | yes | yes | — | — | yes |
| `String`, `&str`, `StringSlice` | yes | **no** | no | — | — | yes |
| `ArraySlice<T>` | yes | yes | yes | yes | yes | — |
| `ReversedCollection<C>` | yes | if C | if C | if C | if C | if C |
| `EmptyCollection<E>` | all | | | | | |

The README and design doc also list `Option<T>` and `[T]` (`README.md:75-77`,
`design.md:246-253`); there is no `Option<T>` impl, and impls are for `&[T]`/
`&mut [T]` rather than `[T]` (`slice_impl.rs:9`, `:100`) [V; doc/code
disagreement]. The README's sample `count_if` does not exist; the code has
`count_where` (`README.md:54`, `algo/collection_ext/mod.rs:699`).

**Every algorithm implemented** (extension traits in `src/algo/`, plus `Slice`
inherent methods above):
- `CollectionExt` (`collection_ext/mod.rs`): `is_empty`, `first`, `full`,
  `prefix`, `prefix_upto`, `prefix_through`, `prefix_while`, `dropping_while`,
  `dropping_prefix`, `dropping_suffix`, `suffix`, `suffix_from`, `splitting_at`,
  `splitting_after`, `iter`, `for_each`, `splitting_where`,
  `splitting_evenly_in_with_min_size`, `splitting_evenly_in`, `equals_by`,
  `equals`, `first_position_where`, `first_position_of`, `last_position_where`,
  `last_position_of`, `all_satisfy`, `any_satisfy`, `none_satisfy`,
  `count_where`, `count_of`, `partition_point`, `partitioned`, `fold_left`,
  `to_vec`.
- `ParallelCollectionExt` (`collection_ext/parallel.rs`):
  `first_position_where_par(_on)`, `first_position_of_par(_on)`,
  `last_position_where_par(_on)`, `last_position_of_par(_on)`,
  `all_satisfy_par(_on)`, `any_satisfy_par(_on)`, `none_satisfy_par(_on)`.
- `BidirectionalCollectionExt`: `reverse` (needs Reorderable), `reversed`,
  `fold_right`.
- `RandomAccessCollectionExt`: `sort_unstable_by`, `sort_unstable` (introsort
  with heap-sort and insertion-sort helpers, `random_access_collection_ext/sort.rs`).
- `ReorderableCollectionExt`: `full_mut`, `prefix_mut`, `prefix_upto_mut`,
  `prefix_through_mut`, `prefix_while_mut`, `dropping_while_mut`,
  `dropping_prefix_mut`, `dropping_suffix_mut`, `suffix_mut`, `suffix_from_mut`,
  `splitting_at_mut`, `splitting_after_mut`, `splitting_where_mut`,
  `splitting_evenly_in_with_min_size_mut`, `splitting_evenly_in_mut`, `rotate`
  (forward-only, swap-based, `:436`), `partition` (`:501`), `stable_partition`
  (O(n log n), `:546`, `stable_partition.rs:19`).
- `MutableCollectionExt`: `for_each_mut`, `iter_mut`.
- `LazyCollectionExt`: `lazy_first`, `lazy_last`, `lazy_iter`, `lazy_for_each`,
  `lazy_partitioned`, `lazy_fold_left`, `lazy_fold_right`.
- Iterators: `CollectionIter`, `MutableCollectionIter`, `LazyCollectionIter`,
  `SplitEvenlyIterator`, `SplitWhereIterator` (`src/iterators/`).
Notably absent: binary search returning a found position, stable sort,
`nth_element`, merge, `lower_bound`/`upper_bound` by value, unique/dedup,
mismatch, search [A from the list].

**16. Pain points and debates — language limitations documented by the author**
(`docs/design.md:299-362`):
1. *Lack of yield-once coroutines*: `ElementRef` proxies are needed because `at`
   cannot `yield` a reference to an element not in memory; "`ElementRef` is ugly
   and hurts ergonomics of API … If rust community chooses to pick one thing from
   here, please pick yield-once coroutines" (`:304-324`).
2. *"Lifetime GATs are useless right now"*: a per-collection `Slice<'a>`
   associated type would need `for<'a>` bounds that make the borrow checker
   require `'static`; hence the separate `Whole` type (`:326-335`) — now
   `SubSequence` in the code.
3. *Recursive trait conditionals*: `trait LazyCollection: Collection<Whole:
   LazyCollection>` does not compile, so the bound must be repeated at every use
   (`:337-348`) — visible throughout `core.rs` as `where Self::SubSequence: …`.
4. *No `extension` keyword*: algorithms live in blanket-implemented `*Ext`
   traits, which hurts discoverability (`:350-362`).

**17. Terminology.**

| rs-stl | neutral | false friends |
|---|---|---|
| `Collection` | multipass sequence with positions | Swift `Collection` (whose `Index` is `Comparable` [U], so close in meaning); Rust std has no `Collection` trait (removed by RFC 235); Flux 1.0 `collection` |
| `Position` | position (EoP iterator value) | C++ iterator (carries the container) |
| `ReorderableCollection` | permutable | Swift `MutableCollection` (element assignment) |
| `Slice<C>` | position-sharing subsequence | Rust `[T]` slice (re-based indices) |
| `form_next` | in-place successor | EoP `successor` |

---

## 7. Briefly: itertools and ndarray (reduced template)

### 7a. itertools 0.15.0 (`bd1ca63`)

1. **Names.** `trait Itertools: Iterator` (extension trait) plus `PeekingNext`
   (`src/peeking_take_while.rs:15`), a "peek and conditionally advance"
   capability between single pass and buffered look-ahead.
4. **Traversal / what needs more than single pass** (signatures in `src/lib.rs`
   [V by extracting every method with `Clone` in its bounds]):
   - *Require the iterator itself to be `Clone`* (multipass by cloning):
     `cartesian_product` (`J::IntoIter: Clone`), `multi_cartesian_product`
     (inner `IntoIter: Clone`), `circular_tuple_windows` (`Self: Clone +
     ExactSizeIterator`), `take_while_ref` (`Self: Clone`, used for one-step
     look-ahead).
   - *Require `Item: Clone` and buffer items*: `tuple_windows`, `array_windows`,
     `circular_array_windows` (buffers, no `Self: Clone`), `tee` (shared
     `Rc<RefCell<TeeBuffer>>` with a `VecDeque` backlog, `src/tee.rs:9-39`),
     `combinations*`, `tuple_combinations`, `array_combinations*`,
     `permutations`, `powerset` (lazy buffer, `src/lazy_buffer.rs`), `unique`
     (hash set), `intersperse`.
   - *Buffer without `Clone`*: `multipeek` (`VecDeque` buffer,
     `src/multipeek_impl.rs:16`), `peek_nth` (`src/peek_nth.rs:14`),
     `put_back_n`, `chunk_by` (renamed from `group_by`, deprecated since 0.13.0,
     `lib.rs:732-744`; `RefCell` with buffered groups,
     `src/groupbylazy.rs:55-74`), `chunks`, `kmerge` (heap).
   - *Eager*: `sorted*` collects into a `Vec` and returns its `IntoIter`
     (`lib.rs:3372-3379`); `k_smallest` (heap).
   - `Itertools::get(range)` (`lib.rs:588`) indexes an iterator by skipping.
5. **Direction.** 16 `DoubleEndedIterator` impls in `src/` [V by count].
3, 6-14, 16. As family 1 (no positions, no complexity requirements stated);
   buffering adaptors trade memory for look-ahead [A].
15. See item 4.
17. "multipeek", "tee", "put back" are look-ahead caches; false friend:
   itertools `chunk_by` (consecutive runs) versus SQL/`GROUP BY` (global).

### 7b. ndarray 0.17.2 (`53df84a`) — materially different traversal protocol

1. **Names.** `NdProducer` and `IntoNdProducer`, driven by `Zip` and `azip!`
   (`src/zip/ndproducer.rs:57`, `src/zip/mod.rs:117`).
2. **Operations.** `type Item; type Dim: Dimension; type Ptr: Offset; type
   Stride`; `layout`, `raw_dim`, `as_ptr`, unsafe `as_ref`, unsafe `uget_ptr(&Dim)`,
   `stride_of(Axis)`, `contiguous_stride`, `split_at(self, Axis, usize)`
   (`ndproducer.rs:57-100`).
3. **Positions.** n-dimensional index `Dim` plus raw pointer/stride positions.
4. **Traversal.** Push (`for_each`, `fold_while`). "Most `NdProducers` are
   *iterable* … but not directly iterators. This separation is needed because the
   producer represents a multidimensional set of items, it can be split along a
   particular axis for parallelization, and it has no fixed correspondence to a
   sequence" (`ndproducer.rs:43-49`).
7. **Order.** "The order elements are visited is not specified"
   (`src/zip/mod.rs:132`); a layout-matched zip "performs much" better
   (`:129`). [V]
14. Parallel splitting along an axis (`split_at`); `Zip` "can be split, which
   allows parallelization" (`:136`).
Other fields: not surveyed in this phase.

---

## Surprises

1. Std's real random-access iterator protocol exists but is hidden:
   `TrustedRandomAccess` (with a five-condition unsafe contract and a soundness
   history) lets `zip`, `skip`, `step_by` and in-place `collect` index directly
   into slices, ranges, `VecDeque` and `str::Bytes`; no user type can implement
   it on stable (§1 fields 13-14).
2. `DoubleEndedIterator` needs no multipass, and std even has an in-place
   permutation algorithm (`partition_in_place`) over double-ended `&mut T`
   consumption (§1 field 5).
3. Multipass via `Clone` has no semantic contract; a cloned iterator need not
   replay (probe), and cloning an owning iterator copies its remaining elements
   (§1 field 4).
4. `binary_search`, `partition_point` and `reverse` state no complexity, while
   `sort`, `select_nth_unstable` and `rotate_left` do (§2 field 7).
5. `VecDeque` re-implements `binary_search`, `partition_point` and `rotate` on
   its two segments, and offers `make_contiguous` to reach slice algorithms (§2).
6. rayon makes `HashMap`, `BTreeMap` and `LinkedList` parallel by copying into a
   temporary `Vec` (§4 field 14).
7. rs-stl requires `Position: Ord` (and `Send`), but only its integer-indexed
   array slices use the order for checks; the generic `UnsafeSlice` checks
   nothing (§6 field 3).
8. `iter::repeat` is `DoubleEndedIterator`; `Inspect` loses `TrustedLen` while
   `Map` keeps it (probe table).

## Disagreements between sources

1. `TrustedLen` docs: "`Skip<I>` isn't `TrustedLen`, even when `I` implements
   `TrustedLen`" (`marker.rs:57-58`) versus `impl TrustedLen for Skip<I> where
   I: TrustedRandomAccess` (`skip.rs:289`). Consistent on careful reading, but
   the doc sentence is incomplete.
2. std `ExactSizeIterator` impls for `Range<u32>`, `Range<i32>`,
   `RangeInclusive<u16>`, `<i16>` are documented in source comments as
   incorrect on 16-bit targets and kept for compatibility (`range.rs:1068-1073`,
   `:1104-1109`).
3. `LinkedList` cursor doc ("always rest between two elements") versus
   element-pointing implementation and `current()` API (`linked_list.rs:1325-1347`,
   `:1443-1447`).
4. std refuses `ExactSizeIterator` for `Chain` because of overflow; rayon's
   indexed `Chain` computes `len` with `checked_add(..).expect("overflow")`
   (§1 field 8, §4 field 8).
5. rs-stl `docs/design.md:33` (`Position: Regular + Ord`) versus
   `docs/design.md:270` (`Position: Regular`); code: `Regular + Ord`
   (`core.rs:34`).
6. rs-stl docs describe an associated type `Whole`; the code uses
   `SubSequence: UnsafeSubSequence` (`core.rs:47-51`).
7. rs-stl README/design list `Option<T>` and `[T]` as supported; the code has no
   `Option<T>` impl and implements `&[T]`/`&mut [T]`; README sample `count_if`
   does not exist (`count_where` does).
8. rs-stl `reverse` documents O(n) but calls O(n) `count()` in its loop (latent
   O(n²) for non-random-access bidirectional collections).
9. Seed digest (secondary) says the Flux post claims the
   "mutate-through-filter" hazard exists in Rust. For std iterators each element
   is tested once and `iter_mut().filter(..)` is not `Clone` (probe), so the
   hazard cannot recur within one traversal; it could arise only across two
   traversals of a re-borrowed collection, which is a different pipeline [A;
   the primary post was not re-read here].

## Questions that usage data could answer

Each is phrased so that a static analyzer (rust-analyzer semantic index, or a
syntax proxy) can count it.

1. What share of `.iter()`/`.into_iter()` chains whose source is a `Vec` or
   slice end in `.collect()` into another `Vec`? Of those, how many are
   `into_iter()` chains eligible for in-place collect (source is `vec::IntoIter`,
   only `map`/`filter`/`enumerate`/`zip`-style adaptors)?
2. How often is an index loop (`for i in 0..v.len()` or `while i < n`) used where
   the body reads only `v[i]` with monotonically increasing `i` (single pass
   needed, random access expressed)? How often does the body use `i ± k`,
   `v[j]` with an unrelated `j`, or `swap(i, j)` (random access needed)?
3. What fraction of traversal sites need more than single pass at all, measured
   as: calls to slice-only algorithms (table in §2), `.clone()` of an iterator,
   `cycle`, itertools `tee`/`cartesian_product`/`multipeek`, or iterating the
   same binding twice?
4. How often is `.rev()` applied, and over which sources and adaptors (`filter`,
   `chars`, `enumerate`, `zip`)? This bounds the demand for double-ended
   consumption versus bidirectional positions.
5. How often do `.rev()`, `.skip()`, `.take()`, `.zip()`, `.enumerate()`,
   `.len()` appear on iterators that are *not* `ExactSizeIterator`/
   `DoubleEndedIterator` — i.e. compile errors avoided by restructuring? (Proxy:
   `collect::<Vec<_>>()` immediately followed by `.iter().rev()` or `.len()`.)
6. How often is `Peekable` used, and is `peek` called more than once per `next`
   (demand for multi-element look-ahead, itertools `multipeek`/`peek_nth`)?
7. Distribution of traversal sources by structure: `Vec`/slice/array, `VecDeque`,
   `HashMap`/`HashSet`, `BTreeMap`/`BTreeSet`, `LinkedList`, `String`/`str`,
   ranges, I/O and channels. How often is `HashMap::iter` (not double-ended,
   arbitrary order) followed by `collect` + `sort` (re-imposing order)?
8. How often is `VecDeque::make_contiguous()` or `as_slices()` called, and
   what follows (sort, binary search, I/O)?
9. How often do `str` sites use byte offsets (`find`, slicing with `&s[a..b]`,
   `char_indices`, `is_char_boundary`) versus pure `chars()` traversal, and how
   often are `.chars().nth(k)` / `.chars().count()` used (linear "random access")?
10. How often does `BTreeMap::range` appear, versus full iteration plus filter
    (range query not used)? Are the unstable cursor APIs used in published crates
    (nightly-only crates)?
11. How often is `Entry` used versus `contains_key` + `insert`/`get_mut`
    (double lookup)?
12. In rayon code, what share of `par_iter` sites are indexed versus unindexed,
    and how often is `par_bridge` used (a sequential source forced into
    parallelism)? How often is `par_iter` called on `HashMap`/`BTreeMap`
    (hidden `Vec` copy)?
13. How often do users write their own `impl Iterator` and also implement
    `DoubleEndedIterator`, `ExactSizeIterator`, `size_hint`, `fold`/`try_fold`?
    (Measures how much of the protocol custom sources actually provide.)
14. How many crates depend on rs-stl, `streaming-iterator`, `lending-iterator`,
    or define a GAT `type Item<'a>` iterator trait of their own (demand for
    lending iteration)?
15. How often is an iterator `Clone`d, and is the clone then traversed in full
    (true multipass) or used for one-step look-ahead (`take_while_ref` style)?

## Not done / limits

- rs-stl, rayon, itertools and ndarray were read, not compiled; behavioural
  claims about them are code-reading inferences, marked [A].
- The Flux discussion was not re-read; references to it go through the
  coordinator's secondary digest.
- `hashbrown`'s raw/`HashTable` API, `smallvec`, `arrayvec`, `indexmap` and
  `im` were not surveyed.
- The `rust-src` component was installed into the toolchain's own directory
  (`~/.rustup`), not under the workstream directory.
