# 14. Generators and infinite sequences

Demonstration: [demos/14-generators-infinite/](demos/14-generators-infinite/),
[output.txt](demos/14-generators-infinite/output.txt).

## 1. The problem

`0, 1, 2, ...` and `repeat(x)` never end; a generator's sequence ends when its code says so and
may not be restartable. Protocols must say whether such sequences are allowed, how finiteness and
size are reported, what happens to operations that need the end (reverse, `count`, `collect`),
whether a second traversal replays the elements, and whether ordered positions can exist on an
unbounded sequence when positions are machine integers.

```cpp
auto r = std::views::iota(0) | std::views::reverse;   // compiles; what does begin() do?
```

## 2. Why it strains a protocol

- **Finiteness**: algorithms that need the end must be rejected statically or fail at run time.
- **Size knowledge**: "unknown", "infinite", "at least n" are different answers [rust §1.8;
  julia F1.8; shallow §13(d) item 2].
- **Ordered positions on an unbounded sequence**: an integer position wraps or overflows; the
  Flux 1.0 post asks whether infinite collections with totally ordered positions are possible
  without arbitrary-precision integers [seed, open question 2].
- **Restartability**: multipass by copying an iterator has no semantic contract in Rust
  [rust surprise 3]; Swift and Kotlin give a second traversal by re-creating the iterator, which
  replays only if the state is a value [shallow §13(d) item 8].

## 3. How each design handles it

| Design | Infinite allowed? | Static finiteness / size | Reverse of infinite | Restart | Source |
|---|---|---|---|---|---|
| C++ std | yes: `iota(0)` is random access, unbounded (sentinel `unreachable_sentinel_t`), not sized, not common | only the sentinel type signals it; no "infinite" concept | **compiles**; `reverse_view::begin` computes `next(begin, end)` and never returns | input views (`istream`, `generator`) consume on `begin` | [cpp F2.8] |
| range-v3 | yes | `range_cardinality`: `infinite`, `unknown`, finite | as std | — | [cpp F3.8] |
| Flux as released | yes: `infinite_sequence` trait; "cannot be both bounded and infinite" | trait | rejected (`reverse` needs bounded) | single-pass `generator` | [cpp F4.8] |
| Flux devel / 1.0 as proposed | infinite sequences are iterables only; "All collections are finite and bounded"; devel's infinite `repeat` is reverse-iterable | — | `repeat` reverse-iterable | — | [cpp F4.5, F4.8], [seed] |
| Rust std | yes: "Iterators do not have to be finite"; `(0..).size_hint()` is `(usize::MAX, None)` | `size_hint`, `TrustedLen` (upper bound `None` only beyond `usize::MAX`) | `RangeFrom` not double-ended (rejected); `iter::repeat` **is** double-ended | `Clone` has no replay contract | [rust §1.8, surprise 8] |
| Swift stdlib | yes: `PartialRangeFrom` and `UnfoldSequence` are `Sequence`s only | `underestimatedCount` only | `reversed()` on a sequence buffers everything first, so it would not terminate (analysis) | new iterator per `for`; replays iff the state is a value | [swift A.8] |
| Julia Base | yes: `IteratorSize` `IsInfinite` | trait; `collect` of an infinite iterator is refused (with a `MethodError`, not a clear message) | no method | `Channel` single pass; generators over ranges replay | [julia F1.8, disagreement 1] |
| D ranges | yes: `enum bool empty = false` makes `isInfinite` true | static | `retro` needs bidirectional | `save` | [shallow §1 F8] |
| EoP | weak ranges `⟦f, n⟧` may be cyclic; no infinite concept | — | — | `Iterator` single-pass, `ForwardIterator` regular successor | [eop F1.8] |
| Shallow tier | Java `Long.MAX_VALUE` estimate; Kotlin `constrainOnce`; Python exhausted iterators silently yield nothing on a second pass | — | — | [shallow §13(d) items 2, 8] |

## 4. Demonstration

From `output.txt`:

- **C++**: `views::reverse(views::iota(0))` compiles; running `*r.begin()` under a 3-second limit
  ends with status 124 (killed): `begin()` does not return. `iota(0) | take(5) | reverse` is
  fine. range-v3 reports cardinality `infinite` for `iota(0)` and also for `generate(f)`. Flux:
  `ints()` is infinite and not bounded; `reverse(ints())` is rejected.
- **Ordered positions on an unbounded sequence of a narrow type**: `iota(uint8_t(254))`, positions
  `a` (255) and `b = a + 1` (0): `a < b` is false and `b - a` is −255.
- **Overflow when stepping past the type's maximum**: Rust `(126i8..).take(4)` gives
  `[126, 127, -128, -127]` in an optimised build and panics in a debug build; Julia
  `take(countfrom(Int8(126)), 4)` wraps silently; **Swift traps before yielding 127**: the loop
  prints only 126 (exit status 132), because `PartialRangeFrom.Iterator.next()` advances in a
  `defer` before returning (`Range.swift:720-721` at the survey pin), so `Int8.max` is never
  produced.
- **Size traits**: Rust `(0..).size_hint()` = `(18446744073709551615, None)`, `repeat(7).rev()`
  works, `(0..).rev()` and `(0..).take(5).rev()` are rejected. **Julia
  `IteratorSize(cycle(Int[]))` is `IsInfinite()`, `isempty` is true, and
  `collect(take(cycle(Int[]), 3))` returns `[0, 0, 0]`; for `String[]` it returns three
  `#undef` entries**: the false trait makes `collect` allocate three slots and never fill them.
- **Restartability**: Rust `from_fn` over shared state: the clone yields `[0, 1, 2]`, the
  original then `[]`; a `map` over a range replays. Swift `sequence(state:)` replays with a value
  state, not with a class instance. Julia `Channel` gives `[1, 2, 3]` then `[]`. C++
  `istream_view`: two `begin()` calls read 1 and then 2.

Confirmed: [rust surprise 3, surprise 8], [cpp F2.8], [julia disagreement 1]. **Stronger than
the survey:** the Julia `cycle` disagreement is not only a wrong trait; it yields uninitialised
elements from `collect(take(...))`. New: C++ accepts `reverse(iota(0))` and it hangs; Swift's
partial range never yields the type's maximum. Not run: `std::generator` (missing from
libstdc++ 13), D, Flux devel.

## 5. Design positions

| Position | Designs |
|---|---|
| Infinite sequences are full members of the multipass/positional protocol | C++ (`iota`), Flux v0.4, D |
| Infinite sequences only in the single-pass layer; collections are finite | Flux 1.0, Swift (`Sequence` only) |
| Finiteness as a static property | Flux (`infinite_sequence`), range-v3 (cardinality), D (`isInfinite`), Julia (`IsInfinite`) |
| Size as a run-time hint | Rust `size_hint`, Swift `underestimatedCount`, Java estimates |
| Overflow at the end of the position type: wrap / trap / panic in debug | C++ unsigned, Julia / Swift / Rust |
| Restart by copying state (no contract) / by re-creating from a value / not at all | Rust `Clone` / Swift, Kotlin / Java `Stream`, Julia `Channel`, C++ input views |

## 6. What usage data could tell us

The deciding frequencies are **how often infinite sources (`iota(0)`, `0..`, `countfrom`,
`repeat`, `cycle`, generators) are followed by an operation that needs positions, the end, or a
second pass** (reverse, slicing by position, storing iterators, `count`, a second loop) rather
than by `take`/`zip`/`take_while` [cpp question 13], and **how often a generator or iterator
object is traversed twice** (Rust `clone` of iterators followed by full traversal [rust question
15]; Swift sequences iterated twice [swift question 12]). Narrow integer types at the end of
their range are rare; the frequency to measure is unbounded integer ranges over types narrower
than the platform word.
