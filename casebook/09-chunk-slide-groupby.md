# 09. `chunk`, `slide`/`windows` and `group_by`: what must be buffered or cached

Demonstration: [demos/09-chunk-slide-groupby/](demos/09-chunk-slide-groupby/),
[output.txt](demos/09-chunk-slide-groupby/output.txt).

## 1. The problem

These adaptors produce subsequences of the source as elements. A chunk or group is either a
pair of source positions (needs multipass) or a buffer filled from the source (needs storage,
works on single pass). Windows overlap, so each source element belongs to k windows: with
positions it is re-read k times, with buffers it is copied. Group boundaries are found by a
predicate, so the end of the first group is a search (case 01 again).

```text
chunk(3)    [1 2 3 4 5 6 7]  -> [1 2 3] [4 5 6] [7]
slide(3)    [1 2 3 4 5]      -> [1 2 3] [2 3 4] [3 4 5]
chunk_by(=) [1 1 2 2 2 3]    -> [1 1] [2 2 2] [3]
```

## 2. Why it strains a protocol

- **Multipass versus buffering**: a subsequence element made of positions requires the source
  to be multipass; a single-pass source forces either a buffer per element or a shared position
  stored in the adaptor (so outer and inner traversal interfere).
- **Complexity of the first element** for `chunk_by`/`group_by`: the end of the first group is a
  search; C++ caches it, Swift's library precomputes it, Flux recomputes it.
- **Element lifetime**: buffered elements are owned copies; position-based elements are views
  that keep the source borrowed.

## 3. How each design handles it

| Design | `chunk` | `slide`/`windows` | `chunk_by`/`group_by` | Source |
|---|---|---|---|---|
| C++ std | input bases allowed: the shared base iterator and the remaining count live in the view (`chunk_view` input specialisation) | forward required; caches first or last window position | forward required; caches the end of the first group | [cpp F2.7(b)] |
| range-v3 | as std | `sliding` | `chunk_by` caches the end of the first group (`non_propagating_cache second_`, `view/chunk_by.hpp:54-55`) | primary |
| Flux as released | single-pass `chunk` keeps state in the adaptor [cpp F4.7] | `slide` (multipass) | `chunk_by::first` recomputes the first group end on every call (`include/flux/op/chunk_by.hpp:79-84`) | primary, demo |
| Flux 1.0 as proposed | not described | — | — | — |
| Rust std | `slice::chunks`, `windows`, `chunk_by` on slices only (contiguous); `Iterator::array_chunks` and `map_windows` are unstable | slice only | slice only | [rust §2, §1.4] |
| itertools 0.14 | `chunks` (buffered, `RefCell`) | `tuple_windows` clones items into a k-tuple buffer | `chunk_by` buffers every element of a group that the consumer skipped | demo |
| Swift stdlib | none | none | none | [swift F.1] |
| swift-algorithms | `chunks(ofCount:)` on `Collection`, start precomputed | `windows(ofCount:)` on `Collection` only | `lazy.chunked(by:)` precomputes the end of the first chunk at construction; non-lazy `chunked(by:)` is eager and returns `[SubSequence]` | [swift F.7] |
| Julia Base | `Iterators.partition`: `SubArray` views for arrays, freshly filled `Vector`s for other iterators | none in Base 1.13 | none in Base 1.13 | demo |
| D ranges | `chunks` accepts input ranges (`std/range/package.d:8757-8760`) | `slide` requires forward (`:9369-9371`) | `chunkBy` accepts input ranges, with separate input and forward implementations (`std/algorithm/iteration.d:2108, 2292, 2561-2562`) | primary |
| EoP | not applicable | — | — | — |

## 4. Demonstration

From `output.txt`:

- Which std adaptors accept which source: `vector` and `forward_list` all three;
  `istream_view` only `chunk` (requires-expression results 1/0/0).
- `chunk_by` predicate calls, groups of 100:

| N | std 5 × `begin` | std full traversal | range-v3 5 × `begin` | Flux 5 × `first` | Flux full | swift-algorithms `lazy.chunked(by:)`: construction / 5 × `startIndex` / traversal | Rust `slice::chunk_by` full |
|---|---|---|---|---|---|---|---|
| 1 000 | 100 | 899 | 100 | 500 | 999 | 100 / 0 / 899 | 999 |
| 100 000 | 100 | 99 899 | 100 | 500 | 99 999 | 100 / 0 / 99 899 | 99 999 |

- `slide(3)` over a counting transform reads each element 3 times (2 994, 29 994, 299 994 reads
  for N = 1 000, 10 000, 100 000); `chunk(3)` reads each once; itertools `tuple_windows`
  pulls each source element once (it copies into its buffer instead).
- itertools `chunk_by` on a single-pass source, group handles collected first: all N elements
  are pulled at once and N − 100 are held in buffers for the skipped groups (900, 9 900,
  99 900).
- Julia `partition` over a generator: N reads, one new `Vector` per chunk; over a `Vector`: views.
- Compile check: swift-algorithms `windows(ofCount:)` is unavailable on an `UnfoldSequence`.
- `chunk(3)` over `istream_view`: `[1 2 3] [4 5 6] [7]`.

Confirmed: the std/range-v3 cache for `chunk_by` [cpp F2.7(b)], swift-algorithms precomputation
[swift F.7]. New: Flux v0.4 `chunk_by` recomputes its first group (same pattern as its
`filter`, case 01); itertools' `chunk_by` buffering grows with the number of skipped elements.
Not run: D.

## 5. Design positions

| Position | Designs |
|---|---|
| Subsequences are position pairs: need multipass; windows re-read the source | C++ `slide`/`chunk_by`, range-v3, Flux, Rust slices, swift-algorithms, Julia `partition` on arrays, D `slide` |
| Subsequences are buffers: work on single pass; cost memory | itertools, Julia `partition` on iterators, D `chunkBy` input form |
| Shared position stored in the adaptor (single pass, no buffer, outer and inner interleave) | C++ `chunk` on input, Flux single-pass `chunk` |
| First group end cached lazily / precomputed / recomputed | C++ and range-v3 / swift-algorithms / Flux v0.4 |

## 6. What usage data could tell us

The deciding frequencies are **the share of chunk/window/group sites whose source is single
pass** (only these need buffering or a shared position), **the window or chunk size** (which sets
the re-read or copy cost), and, for group-by, **whether groups are consumed in order** (in-order
consumption needs no buffer even in itertools). In Rust, the share of `.collect::<Vec<_>>()`
immediately followed by `.windows(..)` or `.chunks(..)` measures how often users materialise only
to get slice methods [rust question 5].
