# 05. `map` followed by `filter`: evaluating the transformation twice

Demonstration: [demos/05-map-then-filter/](demos/05-map-then-filter/),
[output.txt](demos/05-map-then-filter/output.txt).

## 1. The problem

A filter over a lazily transformed sequence reads each element once to test it and, for the
elements that pass, once more to hand them to the consumer. If reading is a separate operation
that recomputes the transformation, the transformation runs twice for every passing element.

```cpp
for (int x : v | std::views::transform(expensive) | std::views::filter(p)) use(x);
// expensive() runs N + K times for K passing elements
```

## 2. Why it strains a protocol

- **Read separate from advance, with prvalue elements.** The filter's `operator++` must read
  to test, then `operator*` reads again; nothing in the protocol lets the first read be
  reused unless the adaptor caches the element, which makes the iterator heavier and the
  range input-only [cpp F2.7(b): `cache_latest`; seed, open question 6].
- **Multipass and element identity.** Caching the transformed value means the element is no
  longer a function of the position alone; C++26 `cache_latest` is therefore input-only.
- The cost matters only when the transformation is expensive or has side effects.

## 3. How each design handles it

| Design | Transformation calls for N elements, K passing | Remedy | Source |
|---|---|---|---|
| C++ std | N + K | C++26 `views::cache_latest` (input-only, never const-iterable); not in libstdc++ 13 | [cpp F2.7(b)] |
| range-v3 | N + K | `views::cache1` | [cpp F3.10] |
| Flux as released | N + K with external iteration (range-for, cursors); N with internal iteration, because `filter::for_each_while` reads once and passes the element on (`include/flux/op/filter.hpp:105-115`) | use algorithms (`for_each`, `fold`) | primary |
| Flux 1.0 as proposed | iterables fuse read and advance, so N | by design | [seed] |
| Rust std | N: `Filter::next` receives the item by value from `Map::next` and returns it | not needed | [rust §1.4] |
| Swift stdlib | N with `for-in` (the lazy filter's iterator fuses); N + K with index-based traversal (`startIndex`/`index(after:)`/subscript), and more when reversed (case 03) | use iteration, not indices | [swift D.4] |
| Julia Base | N: `iterate` returns the element and the state together | not needed | [julia F1.4] |
| D ranges | `MapResult.front` calls `fun` on every access (`std/algorithm/iteration.d:766-770`); `FilterResult` tests `pred(_input.front)` and the consumer reads `front` again (`:1545-1590`), so at least N + K by code reading; Phobos offers `cache` | `std.algorithm.iteration.cache` | primary + analysis (not run) |
| EoP | not applicable (no adaptors); `source` is required to be as cheap as a pointer dereference, which a transforming iterator does not meet | — | [eop F1.7] |
| Shallow tier | all fused pull protocols (Java `Iterator.next`, C# `MoveNext`+`Current`, Python, JavaScript) evaluate once; C#'s `Current` is a stored value | — | [shallow §13(a)] |

## 4. Demonstration

Transformation calls for a full traversal, half the elements pass (`output.txt`):

| N | std | range-v3 | range-v3 + `cache1` | Flux range-for | Flux `for_each` | Rust | Swift for-in | Swift index loop | Swift reversed | Julia |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 000 | 1 500 | 1 500 | 1 000 | 1 500 | 1 000 | 1 000 | 1 000 | 1 500 | 2 001 | 1 000 |
| 10 000 | 15 000 | 15 000 | 10 000 | 15 000 | 10 000 | 10 000 | 10 000 | 15 000 | 20 001 | 10 000 |
| 100 000 | 150 000 | 150 000 | 100 000 | 150 000 | 100 000 | 100 000 | 100 000 | 150 000 | 200 001 | 100 000 |

Confirmed: N + K for std, range-v3 and Flux external iteration; `cache1` removes the extra
evaluation; Flux internal iteration already avoids it (a mitigation not mentioned in the
surveys); fused protocols evaluate N times. Rust's reversed traversal also evaluates N times.
Not run: `cache_latest` (missing from libstdc++ 13) and D.

## 5. Design positions

| Position | Designs |
|---|---|
| Separate read: N + K evaluations unless an element cache is inserted | C++ std, range-v3, Flux v0.4 cursors, Swift indices, D |
| Opt-in element cache that demotes the range to input | C++26 `cache_latest`, range-v3 `cache1`, D `cache` |
| Internal iteration inside a position-based library avoids it | Flux v0.4 `for_each_while`, think-cell `for_each` [cpp F5] |
| Fused read/advance: N evaluations | Rust, Julia, Swift iterators, Flux 1.0 iterables, all shallow-tier pull protocols |

## 6. What usage data could tell us

The deciding frequency is **the share of `transform | filter` (and `map(..).filter(..)`)
pipelines that are consumed by external iteration (range-for, index loops) rather than by
algorithms, weighted by whether the transformation is non-trivial** (a function call that is
not an accessor or arithmetic on the element) [cpp question 11]. How often `cache1` /
`cache_latest` is already written next to such pipelines tells whether users notice.
