# 06. `zip` of sources with different capabilities; proxy elements; in-place algorithms

Demonstration: [demos/06-zip-proxies/](demos/06-zip-proxies/),
[output.txt](demos/06-zip-proxies/output.txt).

## 1. The problem

`zip(a, b)` yields pairs that do not exist in memory. Its capability is at most the weakest of
its parts, its length is the shortest, and its element is a proxy (a tuple of references) rather
than a reference to a stored pair. Sorting two parallel arrays by one of them is the standard
use that needs all of this at once.

```cpp
std::vector<int> keys{3, 1, 2}; std::vector<std::string> vals{"c", "a", "b"};
std::ranges::sort(std::views::zip(keys, vals), {}, [](auto&& t) { return std::get<0>(t); });
```

## 2. Why it strains a protocol

- **Capability intersection and length**: random access only if all parts are; double-ended
  consumption needs the length of each part to align the back ends [rust §1.5].
- **Proxy elements**: in-place algorithms need to swap and move elements through the proxy;
  designs that require a true reference (EoP `Mutable`, Cpp17 iterators) exclude zip
  [eop surprise 6; cpp F1.10]. C++20 added `iter_swap`/`iter_move` customisation and
  `indirectly_swappable`; Flux 1.0 proposes a separate *permutable* level with `swap_at` for
  this reason [seed].
- **Positions**: a zip position is a tuple of positions; comparison and distance must be
  defined component-wise and agree.

## 3. How each design handles it

| Design | Capability of zip | In-place algorithms on zip | Source |
|---|---|---|---|
| C++ std (C++23 `views::zip`) | weakest part; reference is a `pair`/`tuple` of references | `permutable`/`sortable` satisfied; `ranges::sort` with a key projection works; with the default comparator it **does not compile with libstdc++ 13** (pair of values versus pair of references), although `std::sortable` reports true | [cpp F2.9-10], demo |
| range-v3 `views::zip` | weakest part | `ranges::sort` with projection works | demo |
| Flux as released | `zip` random access if all parts are; element is a `std::pair` of references | `flux::sort` with a comparator works; an rvalue zip of non-trivially-copyable parts is rejected because `from_fwd_ref` forwards an rvalue as an lvalue (`include/flux/op/from.hpp:42`), so the zip must be a named variable | primary, demo |
| Flux 1.0 as proposed | collections with a *permutable* refinement (`swap_at`) for proxy-element collections such as `zip` | yes, by design | [seed] |
| Rust std | `Zip` is `ExactSizeIterator` if both are, `DoubleEndedIterator` only if both are double-ended **and** exact-size; internally `TrustedRandomAccess` lets zip index both slices with one counter | not expressible: no positions; sorting parallel vectors goes through a permutation vector | [rust §1.5, §1.14] |
| rs-stl | `ReorderableCollection` (swap-only) is the right level, but the library has no zip | not applicable | [rust §6] |
| Swift stdlib | `Zip2Sequence` is only a `Sequence` (SE-0312, which would make it a collection, was returned for revision) | not expressible; `zip(a, b).sorted` copies pairs into a new array | [swift B.15-16] |
| Julia Base | `zip` iterates with `HasShape`/`HasLength`; it is not an `AbstractArray` and has no indices | `sort!(zip(..))` is a `MethodError`; `sortperm` + `permute!` | [julia F1] |
| D ranges | `zip` offers swappable elements when its parts do; `hasSwappableElements` is a separate trait from lvalue elements | expressible (D `sort` on `zip` is idiomatic, unverified here) | [shallow §1 F9] |
| EoP | `Mutable` requires `deref : T → ValueType(T)&`; proxies are excluded from all mutative algorithms | not expressible | [eop F4, surprise 6] |
| Hylo | projections (`inout` access) are meant to replace proxy references; no zip exists | not applicable | [hylo synthesis] |

## 4. Demonstration

From `output.txt`:

- Capabilities of `std::views::zip`: `(vector, vector)` random access and sized;
  `(vector, list)` bidirectional, sized; `(vector, iota(0))` random access, not sized. Its
  reference type is never a language reference.
- Sorting 1 000, 10 000 and 100 000 key/value pairs through zip: std (projection), range-v3
  (projection) and Flux (comparator) all keep the pairs together and sorted.
  `std::ranges::rotate` on zip works.
- Compile checks: `std::ranges::sort(views::zip(k, v))` with the default comparator is rejected
  by g++ 13 and clang++ 18 (both with libstdc++ 13): `no match for 'operator<'` between
  `std::pair<int,int>` and `std::pair<int&,int&>`; classic `std::sort` on zip iterators fails
  the same way. Rust rejects `zip(v.iter(), s.chars()).rev()` (`Chars` is not exact-size).
  Swift rejects subscripting a `Zip2Sequence`.
- Rust, Swift and Julia sort parallel arrays by permutation (Rust, Julia) or by sorting a copied
  array of tuples and unzipping (Swift); each needs O(N) extra storage.

Confirmed: capability intersection; proxy-based in-place sorting in C++ and Flux; absence of
in-place zip algorithms in Rust, Swift, Julia. **Not as the concepts promise:** in libstdc++ 13
`std::sortable` holds for the zip iterator but the default-comparator `ranges::sort` fails to
instantiate (a library-version gap; recorded under disagreements in the README).

## 5. Design positions

| Position | Designs |
|---|---|
| Proxy references plus customisation points; in-place algorithms run on zip | C++20/23, range-v3, Flux v0.4, D |
| Separate swap-only (permutable) level for proxy collections | Flux 1.0 (proposed), rs-stl `ReorderableCollection` |
| Zip is iteration only; in-place work needs an index permutation or a copy | Rust, Swift, Julia, Python, Java |
| True references required; proxies excluded by definition | EoP, Cpp17 iterator requirements |

## 6. What usage data could tell us

The deciding frequency is **the share of zip sites whose result is passed to a mutating
algorithm (sort, partition, rotate, reverse, swap) as opposed to iterated**, and, in languages
without that option, the frequency of the sort-a-permutation idiom (`sortperm`, sorting a
`Vec<usize>` of indices, `zip(..).sorted` followed by unzipping) [eop question 7; hylo
question 6; swift question 8]. A second frequency: how often zip combines sources of different
capability (vector with list, finite with infinite), which decides whether capability
intersection matters beyond the common all-arrays case.
