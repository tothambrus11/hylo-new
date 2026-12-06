# 03. Reverse of `filter`, and reversal of single-pass sources

Demonstration: [demos/03-reverse-filter/](demos/03-reverse-filter/),
[output.txt](demos/03-reverse-filter/output.txt).

## 1. The problem

Reversing a filtered sequence needs the filter to step backwards, and every backward step
re-runs the predicate. Position-based reversal (a reverse position wraps a base position that
is one past the element) can run that backward search twice per element, and the test for the
end of the reversed sequence compares against the base's first position, which for a filter is
itself a search. Separately, some sources can be read from the back without being multipass:
lines of a seekable file.

```cpp
for (int x : v | std::views::filter(p) | std::views::reverse) ...   // how many calls of p?
```

## 2. Why it strains a protocol

- **Complexity of a step.** Each reverse step costs a backward predicate search; a
  `reverse_iterator`-style read (`*prev(base)`) doubles it.
- **Cost of the end test.** If "is this the end?" is answered by comparing with
  `first(base)` and the base's first position is computed on demand (uncached filter, case 01),
  every step pays a forward search from the start.
- **Reversal without multipass.** Bidirectional positions require multipass in C++, Swift, D
  and EoP; double-ended consumption does not [rust §1.5; shallow §1 F5; julia surprise 2].

## 3. How each design handles it

| Design | Reverse of filter | Reversible single-pass source | Source |
|---|---|---|---|
| C++ std | `reverse_view` over the bidirectional `filter_view`; `reverse_iterator::operator*` does `*--tmp`, so each element is searched for twice; `begin` of the filter is cached, so the end test is cheap | not expressible: `reverse` requires `bidirectional_range`, which requires forward | [cpp F2.5, F2.7(b)] |
| range-v3 | same as std | same | [cpp F3.5] |
| Flux as released | `reverse_adaptor::read_at` reads at `prev(base, cur)` (`include/flux/op/reverse.hpp:67-70`), and **`is_last` compares with `flux::first(base)` on every call** (`:61-64`); range-for compares with a `last()` computed once (`op/begin_end.hpp:194-195`) and internal iteration (`for_each_while`, `reverse.hpp:121-136`) avoids both costs | not expressible (reverse needs bidirectional and bounded) | primary |
| Flux devel / 1.0 as proposed | `reverse_iterable`: a single-pass filter can be reverse-iterable (devel `adaptor/filter.hpp:64-77`) | yes, by design | [cpp F4.5], [seed] |
| Rust std | `rev()` needs only `DoubleEndedIterator`; `Filter::next_back` is `rfind` on the base: one predicate call per element | expressible: `DoubleEndedIterator` does not require `Clone`; std's `BufRead::lines()` does not implement it | [rust §1.5] |
| rs-stl | `ReversedCollection::at` calls `base.prior(p)` on each read (reverse-iterator scheme); no filter | not applicable | [rust §6 field 3] |
| Swift stdlib | `ReversedCollection` subscript calls `index(before:)`; its iterator compares with `_base.startIndex` on **every** `next()` (`Reverse.swift:97-101`), and `LazyFilterCollection.startIndex` rescans (case 01) | not expressible lazily: `Sequence.reversed()` returns an `Array` | [swift D.5], primary |
| Julia Base | `reverse(f::Filter) = Filter(f.flt, reverse(f.itr))` (`base/iterators.jl:563`): one call per element | yes: `Iterators.reverse(eachline(io))` on a seekable stream; `EachLine` is single-pass | [julia F1.5, surprise 2] |
| D ranges | `retro` swaps `front`/`back`; `filter` gives `back`/`popBack` for bidirectional bases | not expressible: bidirectional requires forward (`save`) | [shallow §1 F5] |
| EoP | `BidirectionalIterator` refines `ForwardIterator`; `reverse` algorithms need bidirectional (or forward with buffers) | not expressible | [eop F1.1, algorithm table] |
| Shallow tier | Python `reversed()` needs `__reversed__` or the sequence protocol; C# `Reverse()` always buffers; Go `slices.Backward` only for slices | — | [shallow §14 surprise 1, §13(c)] |

## 4. Demonstration

Full traversal, one element in ten passes (`output.txt`, section A of each language):
predicate calls for forward / reverse traversal.

| N | std | range-v3 | Flux (range-for) | Flux (`for_each`) | Rust `rev()` | Swift for-in | Swift index loop | Julia |
|---|---|---|---|---|---|---|---|---|
| 1 000 | 1 000 / 1 992 | 1 992 | 1 992 | 1 001 | 1 000 / 1 000 | 1 000 / 2 001 | 2 992 | 1 000 / 1 000 |
| 100 000 | 100 000 / 199 992 | 199 992 | 199 992 | 100 001 | 100 000 / 100 000 | 100 000 / 200 001 | 299 992 | 100 000 / 100 000 |

Section B, the costly case: a rejected prefix of P elements followed by 10 passing elements,
reverse traversal.

| P | std | range-v3 | Flux range-for | Flux `first/is_last/inc` loop | Flux `zip(reverse(f), ints()).for_each` | Swift for-in over `reversed()` | Julia |
|---|---|---|---|---|---|---|---|
| 1 000 | 1 021 | 1 021 | 1 021 | **11 031** | **11 031** | **11 021** | 1 010 |
| 10 000 | 10 021 | 10 021 | 10 021 | **110 031** | **110 031** | **110 021** | 10 010 |
| 100 000 | 100 021 | 100 021 | 100 021 | **1 100 031** | **1 100 031** | **1 100 021** | 100 010 |

In Flux (explicit cursor loop, or any adaptor that calls `is_last` on the reversed sequence)
and in Swift (the reversed iterator), the cost is (K + 1)·P for K passing elements: every step
re-runs the uncached forward search for the filter's first position. With 10 passing elements
it is 11 times the forward cost; it grows with K.

Single-pass reversal, section B (Rust) and C (Julia): finding the last line containing a word
in files of 1 000, 10 000 and 100 000 lines reads 802, 805 and 808 bytes with a 40-line
`DoubleEndedIterator` over a seekable `File` (Rust, not `Clone`), independent of file size.
Julia's `eachline` gives the lines once (the second pass is empty) and still reverses on a file;
on a pipe, reversal fails with `MethodError: no method matching position(::PipeEndpoint)`, so it
relies on seeking, not on multipass. Swift's `Sequence.reversed()` reads all N elements into
an `Array<Int>` before yielding the first. Compile checks: C++ rejects
`views::istream<int>(s) | views::reverse`; Rust rejects `lines().rev()`.

Confirmed: [swift D.5]'s analysis that `filter(...).reversed()` pays the filter's scan on each
access, now quantified as (K + 1)·P; [rust §1.5] that `rev()` on filter needs no multipass;
[julia surprise 2]. **New:** the same quadratic pattern in released Flux's `reverse` adaptor
through `is_last` (not mentioned in [cpp F4]).

## 5. Design positions

| Position | Designs |
|---|---|
| Reverse = backward positions (needs multipass); double search per element | C++ std, range-v3, Flux v0.4 (range-for), Swift index loop, rs-stl |
| End test re-derives the base's first position; quadratic with uncached filters | Flux v0.4 (`is_last`), Swift `ReversedCollection.Iterator` |
| Reverse = double-ended consumption (no multipass, one search per element) | Rust, Julia, Flux devel/1.0 `reverse_iterable`, D `back`/`popBack` (but D requires forward) |
| Reverse of single-pass sources by buffering | Swift `Sequence.reversed()`, C# `Reverse()` |

## 6. What usage data could tell us

The deciding frequencies are **(a) the share of reversals (`views::reverse`, `.reversed()`,
`.rev()`, `Iterators.reverse`) applied to filter, drop-while or flatten adaptors** (where the
backward search and, in Flux and Swift, the end test cost extra) [swift question 4; cpp
question 4], and **(b) the share of reversals applied to sources that are single-pass but
seekable or double-ended** (files, buffered readers), which only the double-ended designs can
serve without buffering [julia question 6; cpp question 9]. For (a), the length of rejected
prefixes cannot be observed statically.
