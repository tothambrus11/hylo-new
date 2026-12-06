# 04. `take` and `drop` on single-pass sources

Demonstration: [demos/04-take-single-pass/](demos/04-take-single-pass/),
[output.txt](demos/04-take-single-pass/output.txt).

## 1. The problem

When reading and advancing are separate operations, a loop over `take(n)` advances after the
n-th element before it learns that it is finished. On a single-pass source the advance is a
read: the element after the n-th is consumed and lost to whoever reads the source next, and on
an interactive stream the loop waits for an element it does not need.

```cpp
std::istringstream s("1 2 3 4 5 6");
for (int x : std::views::istream<int>(s) | std::views::take(3)) use(x);
int next; s >> next;     // 4 or 5?
```

## 2. Why it strains a protocol

- **Read and advance separated** (`*it` / `++it`, `read_at` / `inc`, `front` / `popFront`):
  the generic loop advances once more than it reads. For multipass sources this is free; for
  single-pass sources the extra advance is an observable side effect [cpp F2.16, P2406R5;
  seed, open question 6].
- **Finiteness of the source is irrelevant**; what matters is that the source's position *is*
  its state (stream, generator, channel).
- A related cost of fused designs: `take_while` must consume the first failing element to test
  it, unless it can peek.

## 3. How each design handles it

| Design | `take(n)` on a single-pass source | Source |
|---|---|---|
| C++ std | `take_view` uses `counted_iterator`; the final `++` advances the underlying input iterator, which reads the next value; `lazy_counted_iterator` (P2406R5) is not in the draft | [cpp F2.16] |
| range-v3 | same behaviour (`views::take` over `istream`) | demo |
| Flux as released | `take::inc` increments the base before decrementing the count (`include/flux/op/take.hpp:57-61`); `from_istream`'s `inc` reads (`include/flux/source/istream.hpp:79-85`) | primary |
| Flux devel / 1.0 as proposed | iterables with fused, resumable `run_while`; the single-pass adapter "delays the increment" so that stopping does not consume an extra element (devel `iterable_concepts.hpp:199-232`) | [cpp F4.4] |
| Rust std | `next()` fuses read and advance; `Take::next` checks the count before calling the inner `next`; `by_ref()` lets the caller continue | [rust §1.4] |
| Swift stdlib | `next()` fuses read and advance; `prefix(n)` stops without an extra read. Value-type iterators are copied into the prefix sequence, so the original replays from the start | [swift A.4] |
| Julia Base | `iterate` fuses read and advance; `Take` checks `n <= 0` before iterating the source (`base/iterators.jl:792-798`). `Iterators.Stateful` reads one element ahead and keeps it (`iterators.jl:1520-1575`), so the underlying source is one element further than the consumer | primary |
| D ranges | `front`/`popFront` separate; `Take.popFront` always pops the source (`std/range/package.d:2792-2799` at Phobos `af1f667`), so the source is advanced past the n-th element; whether that reads depends on the source (`File.byLine` loads the next line in `popFront`, analysis) | primary + analysis |
| EoP | counted ranges `⟦f, n⟧` are first-class; `for_each_n` applies `successor` after reading each element, including the n-th, and returns the final iterator "because the lack of regularity of successor means that it could not be recomputed" (§6.4; book text read in this session). On a single-pass `Iterator` that last `successor` is the same extra advance | [eop algorithm table], primary |
| Shallow tier | Java `Spliterator` notes "the inherent race involved in having separate methods for hasNext() and next()" as the reason for `tryAdvance` | [shallow §14 surprise 2] |

## 4. Demonstration

Stream `1 2 3 4 5 6`, take 3 in a loop, then read the stream (`output.txt`):

| Design | Next value from the stream | Elements read by the adaptor |
|---|---|---|
| C++ `std::views::take` | **5** | 4 |
| range-v3 `views::take` | **5** | 4 |
| Flux `take` (range-for, `for_each`, cursor loop) | **5** in all three forms | 4 |
| hand-written loop that does not advance after the last element | 4 | 3 |
| Rust `by_ref().take(3)` (counting source; also `lines()`) | 4 / `"l4"` | 3 |
| Swift `prefix(3)` over a reference-backed iterator | 4 | 3 |
| Julia `take(eachline(io), 3)`, then `readline(io)` | `"l4"` | 3 |
| Julia `take(Stateful(src), 3)` | the Stateful object yields 4 next, but the source was read 4 times | 4 |

`take_while(< 3)`: Rust, Swift and Julia (over `Stateful`) consume the element 3 that stopped
it; the next element is 4 (the failing element is lost, in all three). Swift: with a
value-type iterator, `prefix(3)` consumed a copy and the original then yields 1.

Confirmed: the P2406 over-read in std, and the same in range-v3 and released Flux, in all three
Flux iteration styles (including internal iteration, so `for_each_while` does not avoid it for
`take`); no over-read in the fused designs. Not run: D (no toolchain), Flux devel (not the
released version).

## 5. Design positions

| Position | Designs |
|---|---|
| Separate read/advance: `take(n)` reads n + 1 elements from a single-pass source | C++ std, range-v3, Flux v0.4, D (pops the source n times; the last pop may read) |
| Fused read/advance: exactly n reads | Rust, Swift, Julia `Take`, Flux devel/1.0 iterables, Java `tryAdvance` |
| Fused but with look-ahead caching | Julia `Stateful`, Rust `Peekable` (the source is ahead of the consumer, nothing is lost if one keeps using the wrapper) |
| Copying the iterator replays (value semantics) | Swift value-type iterators |

## 6. What usage data could tell us

The deciding frequency is **the share of `take(n)` / `views::counted` / `prefix(n)` uses whose
source is single-pass (stream view, generator, channel, `eachline`, stdin wrapper) and whose
source is read again after the loop** (only then is the lost element observable), plus the
share on interactive sources, where the over-read blocks [cpp question 12]. Usage of
`views::take` on `istream_view` and generator results is directly countable in C++ with type
resolution; in Rust the analogue to count is `by_ref().take(..)` followed by further use.
