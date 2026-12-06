# 01. `filter` as a multipass collection

Citation keys are explained in [README.md](README.md#citations). Demonstration:
[demos/01-filter-multipass/](demos/01-filter-multipass/), output in
[output.txt](demos/01-filter-multipass/output.txt).

## 1. The problem

A lazy filter over a multipass source can itself be traversed more than once, but its first
position is only known after a search. Either the search is repeated on every request for the
first position, or its result is stored somewhere (in the view, or computed at construction).

```cpp
std::vector<int> v(100000, 0); v.push_back(1);
auto f = v | std::views::filter(is_odd);
if (!f.empty())            // searches 100000 elements
    for (int x : f) use(x); // searches again unless the first result was kept
```

## 2. Why it strains a protocol

- **Complexity bound on the first position.** C++ requires `begin()` in amortized O(1)
  ([range.range] p2, [cpp F2.7(a)]); Swift expects `startIndex` in O(1) unless a departure is
  documented [swift B.7]; released Flux documents `first` as constant for multipass sequences
  [cpp F4.7]. A filter can meet these only with a cache or an eager search.
- **Const and thread-safe iteration.** A cache written by `begin()` makes `begin()` a mutating
  operation, so the view is not iterable through a const reference and not safely shareable
  between threads without synchronisation [cpp F2.7(a) item 2, F2.7(c)]. The Flux 1.0 post
  rejects a mutex-protected cache for this reason [seed].
- **Value semantics of the view.** A cached iterator pins a position in the base; copying the
  view or changing the base raises the question whether the cache travels and whether it is
  still right [cpp F2.7(a) items 3-4].

## 3. How each design handles it

| Design | First position | Const iteration | Source |
|---|---|---|---|
| C++ std (`views::filter`) | lazy cache in the view, filled by the first `begin()`; specified as `non-propagating-cache` (empty after copy) | no: `range<const filter_view>` is false; P3725R3 adds const `begin` only for input-only bases | [cpp F2.7(b),(c)] |
| libstdc++ 13 (the implementation measured) | as above, **but for random-access bases the cache is an offset and is copied with the view** (`/usr/include/c++/13/ranges:1431-1478`: defaulted copy constructor; only the move resets the source) | no | primary, this case |
| range-v3 `views::filter` (`remove_if_view`) | lazy cache, `detail::non_propagating_cache` (`include/range/v3/view/remove_if.hpp:128-137` at `5ba3911`) | no | [cpp F3.7], primary |
| Flux as released (v0.4.0) | **no cache**: `first` runs `find_if` on every call (`include/flux/op/filter.hpp:50-53`), contrary to the documented "constant if multipass" | yes (`const_iterable_sequence`) | [cpp F4.7, disagreement 2] |
| Flux 1.0 as proposed | `filter` becomes single-pass (no first position to cache); a separate `filter_collection` is multipass, uncached, yields const elements, and documents that complexity may not be met | yes | [seed], secondary |
| Rust std | no positions; a second traversal re-derives (`v.iter().filter(..)` again) or clones the iterator; `Filter` caches nothing; `Peekable` stores one look-ahead element | not applicable (iteration needs `&mut`) | [rust §1.4, §1.7] |
| rs-stl | has no filter adaptor | not applicable | [rust §6] |
| Swift stdlib (`lazy.filter`) | **no cache**; `startIndex` rescans on every access (`Filter.swift:147-153`), with a documented departure | yes (values) | [swift B.7, D.7] |
| swift-algorithms | precomputes the first position **at construction** (`compacted()`, `chunked(by:)`, `split`, `joined(by:)`) | yes | [swift F.7] |
| Julia Base (`Iterators.filter`) | no positions and no cache; each `iterate(f)` starts the search again; `skipmissing` is a position-sharing filter view without cache | yes | [julia F1.7, surprise 3] |
| D ranges (`filter`) | the range object *is* the position: the first `empty`/`front` advances the stored base range once (`prime`, `_primed` flag) and `save` copies the primed state (`std/algorithm/iteration.d:1539-1600` at Phobos `af1f667`); `filterBidirectional` searches both ends eagerly in the constructor (`:1767-1777`) | no: a `const` range cannot be iterated (Phobos v3 proposal, problem 9) | primary; [shallow §1 F4] |
| EoP | not applicable: no lazy adaptors. The book's ranges are passed as iterator pairs, so whoever forms the range pays the search once; `successor` must only give "as fast a linear traversal ... as any other way" | not applicable | [eop F1.7] |
| Shallow tier | Kotlin `Sequence`, Scala `View` and C# deferred queries recompute on each traversal; Scala `LazyList` and Clojure seqs memoise; Java `Stream` is single-use, i.e. the Flux 1.0 position | — | [shallow §13(d) items 8-9] |

## 4. Demonstration

Predicate calls, prefix of P rejected elements followed by 10 accepted ones
(`output.txt`, section A):

| P | std (5 × `begin`) | range-v3 | Flux v0.4 (5 × `first`) | Swift (5 × `startIndex`) | Rust (5 × `clone().next()`) | Julia (5 × `first`) |
|---|---|---|---|---|---|---|
| 1 000 | 1 001 | 1 001 | 5 005 | 5 005 | 5 005 | 5 005 |
| 10 000 | 10 001 | 10 001 | 50 005 | 50 005 | 50 005 | 50 005 |
| 100 000 | 100 001 | 100 001 | 500 005 | 500 005 | 500 005 | 500 005 |

Other measurements in the output:
- `if (!empty) for (...)`: std costs N predicate calls, Flux 2N − 10 (section B); Swift and
  Julia likewise pay the prefix twice; Rust with `Peekable` pays N.
- swift-algorithms `compacted()`: P + 1 calls at construction, 0 for five `startIndex` reads.
- **Copying a std view after `begin()`** (section C): with a `vector` base the copy reuses the
  cache (10 001 calls in total); with a `list` base the copy searches again (20 002).
- **Stale cache** (section E): `v = {0,0,1,1}`, `begin()`, then `v[0] = 1`: std and range-v3
  report 2 elements, Flux 3, a fresh view 3. Swift's filter holds a copy of the array and still
  reports 2 (by value semantics, not by a cache); Julia's filter sees the change (3).
- Const iteration (section D): std 0, range-v3 0, Flux 1.

Checked against claims: std and range-v3 cache once (**confirmed**); Flux v0.4 `filter::first`
uncached (**confirmed**, refutes Flux's documentation as [cpp F4.7] said); Swift `startIndex`
uncached (**confirmed**); std filter not const-iterable, Flux filter const-iterable
(**confirmed**); "copying a view after iteration silently discards the cache" [cpp F2.7(a)
item 3] is true of the standard text and of libstdc++ for non-random-access bases but **not**
for random-access bases in libstdc++ 13 (see README, disagreements). Julia `last(::Filter)`
[julia disagreement 2]: it is `first(reverse(f))` (`base/iterators.jl:564` in 1.13.4), so the
cost is linear in the rejected *suffix* (1 call versus P + 1 calls in section B); consistent
with the survey.

## 5. Design positions

| Position | Designs |
|---|---|
| Lazy cache in the view (amortized O(1), not const) | C++ std, range-v3, D (state in the range) |
| Eager search at construction (O(1) later, const, pays even if unused) | swift-algorithms, Boost.Range [cpp F5], D `filterBidirectional` |
| No cache, documented departure | Swift stdlib, Flux 1.0 `filter_collection` (proposed), think-cell [cpp F5] |
| No cache, undocumented (documentation claims O(1)) | Flux v0.4.0 |
| No first position at all (single pass; re-derive the pipeline) | Rust, Julia, Flux 1.0 `filter`, Java `Stream` |

## 6. What usage data could tell us

The deciding frequency is **the share of filter views (C++ `views::filter`, range-v3, Flux,
Swift `lazy.filter`) on which the first position is requested more than once on the same
object**: a second loop, `empty()`/`isEmpty`/`front()`/`first` followed by a loop, or passing
the view to a multipass algorithm. A secondary frequency is the share of filter views that are
copied after first use (where the libstdc++ behaviour differs from the specification) and the
share passed through `const&` (where the cache costs const-iterability) [cpp questions 1, 2, 5,
6; swift question 3; julia question 9]. Static analysis can count these sites; it cannot say
how long the rejected prefixes are, which sets the actual cost.
