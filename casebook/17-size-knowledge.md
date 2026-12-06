# 17. Size knowledge when materialising a pipeline (extra case)

Demonstration: [demos/17-size-knowledge/](demos/17-size-knowledge/),
[output.txt](demos/17-size-knowledge/output.txt).

Added from the candidate "runtime type tests used to recover constant-time count or indexing":
collecting a lazy pipeline into an array is the most common place where a library tries to
recover a size the protocol does not promise. It separates designs by **how size is obtained**
(static refinement, a hint, a specialisation, or a second pass) and shows that the C++ legacy and
C++20 iterator categories can disagree in a way that costs reallocations.

## 1. The problem

To allocate the result once, the collecting code needs the number of elements. A filter cannot
know it; a transform over a sized source can. The library can ask for an exact size, ask for a
hint, specialise on known types, traverse twice (only for multipass sources), or grow
geometrically.

```cpp
auto f = v | std::views::filter(p) | std::views::common;
std::vector<int> out(f.begin(), f.end());   // forward iterators: count first, then copy
```

## 2. Why it strains a protocol

- **Size as a capability**: exact and O(1) (`sized_range`, `ExactSizeIterator`, `HasLength`),
  a lower or upper bound (`size_hint`, `underestimatedCount`), or nothing; adaptors must
  propagate it correctly [rust §1.8; swift A.8; julia F1.8; shallow §13(d) item 1].
- **Multipass used to compute a size**: a forward-iterator constructor may traverse twice, which
  doubles predicate calls for a filter.
- **Category announcement**: in C++, a `transform_view` iterator is random access by
  `iterator_concept` but `input_iterator_tag` by `iterator_category` when it returns prvalues
  ([range.transform.iterator] p2-p3, [cpp F1.10]); legacy code reads the latter.

## 3. How each design handles it

| Design | How `collect`/construction learns the size | Source |
|---|---|---|
| C++ std (legacy `vector(first, last)`) | by `iterator_category`: forward or better → `std::distance` first (a second pass), input → geometric growth | [cpp F1.10] |
| C++23 `ranges::to` | uses `sized_range` / `reserve` when available (not in libstdc++ 13, not run) | [cpp F2.8] |
| range-v3 / Flux | `ranges::to` with `sized_range`; Flux `to` with `sized_sequence` (not measured) | [cpp F3, F4] |
| Rust std | `size_hint` lower bound for the initial allocation; `TrustedLen` specialisation reserves exactly; `Chain` of `TrustedLen` parts is `TrustedLen` | [rust §1.8-9] |
| Swift stdlib | `underestimatedCount` (lazy filter: 0) then growth; a `Collection` source may use `count` | [swift A.8, D.8] |
| Julia Base | `IteratorSize`: `HasLength`/`HasShape` → preallocate; `SizeUnknown` → `push!` growth | [julia F1.8] |
| D ranges | `hasLength` static trait; `array()` uses it | [shallow §1 F8] |
| EoP | `size` of a bounded range may be linear; no materialisation protocol | [eop F5.7] |
| Shallow tier | run-time type tests: LINQ tests `ICollection<T>` and `IList<T>` (but not the read-only interfaces), Java `RandomAccess` marker, Scala `knownSize`, Python `__length_hint__` | [shallow §13(b), §14 surprise 1] |

## 4. Demonstration

From `output.txt`; N elements, half pass the filter.

| N | C++ `vector(f.begin(), f.end())` over filter: predicate calls / allocations | C++ `push_back` loop: calls / allocations | C++ `vector(t.begin(), t.end())` over transform: allocations | Rust `collect` allocations: map / filter / chain(map, map) / `from_fn` | Swift `Array(lazy.filter)`: predicate calls (capacity) | Julia allocations: `collect(filter)` / `collect(map)` / comprehension with `if` |
|---|---|---|---|---|---|---|
| 1 000 | **1 999** / 1 | 1 000 / 10 | **11** | 1 / 8 / 1 / 9 | 1 000 (511) | 7 / 3 / 8 |
| 10 000 | **19 999** / 1 | 10 000 / 14 | **15** | 1 / 12 / 1 / 13 | 10 000 (8 191) | 13 / 3 / 14 |
| 100 000 | **199 999** / 1 | 100 000 / 17 | **18** | 1 / 15 / 1 / 16 | 100 000 (67 578) | 19 / 3 / 20 |

Findings: the C++ legacy constructor traverses a filter twice (2N − 1 predicate calls) to
allocate once, and grows geometrically over a `transform_view` of a `vector` (a random-access,
sized range in C++20 terms) because its `iterator_category` is `input_iterator_tag`. Rust
reserves exactly for exact-size pipelines, including a chain of two maps; Julia preallocates for
`map` (`HasShape`); Swift does not traverse the lazy filter twice.

Confirmed: [cpp F1.10]'s "known wart" has a measurable cost (11-18 allocations instead of 1);
[rust §1.9] (`TrustedLen` reservation). Not run: `std::ranges::to` (missing from libstdc++ 13),
D, run-time type tests in C# and Java (not installed).

## 5. Design positions

| Position | Designs |
|---|---|
| Static exact-size refinement, propagated by adaptors | C++ `sized_range`, D `hasLength`, Julia `HasLength`/`HasShape`, Rust `ExactSizeIterator`/`TrustedLen` |
| Hint (lower/upper bound), then growth | Rust `size_hint`, Swift `underestimatedCount`, Python `__length_hint__`, Java `estimateSize` |
| Use multipass to count first | C++ legacy forward-iterator constructors |
| Run-time type tests for known concrete types | C# LINQ, Java `RandomAccess`, Scala pattern matches, Julia `isa AbstractArray` |

## 6. What usage data could tell us

The deciding frequency is **the share of materialisation sites (`collect`, `Array(...)`,
`vector(first, last)`, `ranges::to`, `std::vector{r.begin(), r.end()}`) by the size capability of
their source**: exact, hinted, unknown, and in C++ "random access by concept but input by
category". In C++ the count of legacy two-iterator constructors over views (as opposed to
`ranges::to`) measures exposure to the double traversal and to the category mismatch
[rust question 1; shallow question 2].
