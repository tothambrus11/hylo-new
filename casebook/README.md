# Stress-case casebook (workstream C)

Seventeen adaptors and data structures that strain sequence and collection protocols, each
worked through across the protocols surveyed in [`../survey/`](../survey/) and demonstrated by
runnable programs that print counts, not timings, wherever a count can be obtained.

## Index

| # | Case | What it separates |
|---|---|---|
| 01 | [`filter` as a multipass collection](01-filter-multipass.md) | lazy cache / eager / uncached first position; const iteration |
| 02 | [Mutation through `filter`](02-mutation-through-filter.md) | mutable multipass filter versus single pass, const elements, value semantics |
| 03 | [Reverse of `filter`; reversible single-pass sources](03-reverse-filter.md) | backward positions versus double-ended consumption |
| 04 | [`take`/`drop` on single-pass sources](04-take-single-pass.md) | separate versus fused read and advance |
| 05 | [`map` then `filter`](05-map-then-filter.md) | separate read (double evaluation) versus fused |
| 06 | [`zip`, proxies, in-place algorithms](06-zip-proxies.md) | proxy references and a permutable level versus iteration-only zip |
| 07 | [`flatten`/`join`](07-flatten.md) | pair positions, first-position cost, order of positions |
| 08 | [Concatenation of heterogeneous sources](08-concat.md) | size overflow policy; variant positions |
| 09 | [`chunk`, `slide`, `group_by`](09-chunk-slide-groupby.md) | positions (multipass) versus buffers (single pass) |
| 10 | [Unicode strings](10-unicode-strings.md) | stepping versus offsetting; caches inside value types |
| 11 | [Hash tables](11-hash-tables.md) | cost of the first position; stability; order |
| 12 | [Segmented structures](12-segmented.md) | flat positions versus exposed segments |
| 13 | [Ordered trees](13-ordered-trees.md) | logarithmic jumps; stable ordered positions without random access |
| 14 | [Generators and infinite sequences](14-generators-infinite.md) | finiteness, size knowledge, overflow of positions, restartability |
| 15 | [Erasing while traversing](15-erase-while-traversing.md) (extra) | validity under structural change |
| 16 | [Quadratic library reverse](16-quadratic-reverse.md) (extra) | O(1) subrange size; reversal without positions |
| 17 | [Size knowledge when materialising](17-size-knowledge.md) (extra) | exact size, hints, two passes, category mismatch |

Candidates from the brief that were not made into cases: "a cloned iterator that does not replay"
is covered inside case 14 (restartability); "parallel splitting of non-indexed sources" was not
done (see "Not done").

## Method

Each case file has the six parts the brief fixes: the problem; the requirement at stake; how
each design handles it (C++ standard ranges, range-v3, Flux as released, Flux 1.0 as proposed,
Rust std and rs-stl, Swift standard library and swift-algorithms or swift-collections, Julia
Base, D ranges, *Elements of Programming*, and shallow-tier languages where they differ); a
demonstration; a table of design positions; the frequency that usage data would need to
measure.

**Demonstrations** live in `demos/NN-name/`, one source file per language, a `run.sh` that
builds and runs everything and writes `output.txt` with the compiler versions at the top.
`demos/common/fetch-deps.sh` fetches the pinned third-party code into
`/home/user/research-work/casebook/deps/` (outside the repository); `demos/run-all.sh` reruns
every case. Build products go to `/home/user/research-work/casebook/build/`. Measurements:

1. **Counted calls** (predicate, transformation, outer-element reads, position steps, element
   moves, source reads, allocations) through instrumented callables, wrappers or allocators.
   Deterministic. Complexity claims are shown over three input sizes.
2. **Instruction counts** (Ir) inside one named function under `valgrind --tool=callgrind
   --toggle-collect=<function>`, where the operation is internal to a library and cannot be
   instrumented (cases 10-13, 15). Deterministic for a given binary; they include inlined
   callees. Hardware counters are not available in this VM (`perf_event_open` for instructions
   failed), hence callgrind.
3. **Minimum wall time over 20-50 repetitions**, used only for Julia library internals in cases
   10-13, because no instruction counter was set up for JIT-compiled code. These are timings and
   are labelled as such; the claims drawn from them are asymptotic classes with 10- to 100-fold
   differences, not small ratios.
4. **Compile checks**: negative programs that must be rejected, recorded with the first compiler
   error line (`expect_compile_error` in `demos/common/env.sh`).
5. **Process exit status** for traps and for one non-terminating call run under `timeout 3`
   (case 14).

## Pins and tools

| Item | Version or pin | Use |
|---|---|---|
| g++ / libstdc++ | 13.3.0 / 13 (`-std=c++23 -O2`) | all C++ demos. **Missing in libstdc++ 13:** `views::concat`, `views::cache_latest`, `views::as_input`, `std::generator`, `ranges::to` (probed with feature-test macros) |
| clang++ | 18.1.3 (with libstdc++ 13) | one compile check (case 06) |
| range-v3 | `5ba39112d2eafbb3c851a16a537f29b445022998` | C++ demos |
| Flux as released | tag `v0.4.0` = `43c09af5cc2e89e32b98ddc3507247f593ec2642` | C++ demos |
| rustc / cargo | 1.97.0 | Rust demos; itertools `=0.14.0` from crates.io (case 09) |
| rs-stl | `3ae8e0f7c689bcfe855634a6b5adb5548026a621` | case 16 |
| Swift | 6.3.2 (Linux) | Swift demos |
| swift-algorithms | `8fdd7fe21dc07a4538d6b3b7c873f497ab4d60fe` | compiled into the demo module (all files except `RandomSample.swift`) |
| swift-collections | `1fafba0208bc3daf47ecd707fc41d2f40c4337e7` | `DequeModule` (case 12), `HashTreeCollections` (case 13), built with SwiftPM |
| Julia | 1.13.4; Base sources read from the installed `share/julia/base` | Julia demos (the Julia survey read 1.12.7) |
| DataStructures.jl | 0.19.7 | cases 12, 13 |
| Phobos (D) | `af1f667017bb4f3fffa69a9579d8177d6145ac3d` (sparse clone, read only) | citations; no D compiler is installed, so nothing in D was run |
| valgrind | system package | instruction counts |

## Citations

Survey reports are cited by key and section: `[cpp F2.7(b)]` = `survey/cpp.md`, Family 2, field
7, part (b); `[rust §1.5]` = `survey/rust.md`, section 1, field 5; `[swift B.7]` =
`survey/swift.md`, section B, field 7; `[julia F1.5]`; `[eop F1.7]`; `[hylo ...]`;
`[shallow §1 F4]` = `survey/shallow.md`, section 1 (D), field F4; `[seed]` =
`survey/seed-flux-242.md` (a secondary digest of the Flux 1.0 post). "surprise n",
"disagreement n" and "question n" refer to the numbered closing lists of each report. Primary
sources are cited as `path:line` at the pins above (Swift standard library paths at the Swift
survey's pin `f1c11f0`, Julia paths in the installed 1.13.4 tree, libstdc++ paths under
`/usr/include/c++/13`). Everything marked "confirmed" or "new" was observed in this session's
output files; claims about D are from reading Phobos source and are marked as such.

## Summary: case against protocol

One word per cell; † = from source reading or documentation, not demonstrated; n/a = the design
has no such construct; — = not determined.

| Case | C++ std | range-v3 | Flux v0.4 | Flux 1.0 (proposed) | Rust std | Swift std (+ libs) | Julia Base | D | EoP |
|---|---|---|---|---|---|---|---|---|---|
| 01 filter first position | cached | cached | uncached | single-pass† | positionless | uncached (alg: eager) | positionless | cached† | n/a |
| 02 mutate through filter | stale | stale | re-evaluates | const† | single-pass | inexpressible | re-evaluates | stale† | n/a |
| 03 reverse of filter | 2× | 2× | quadratic | reversible† | 1× | quadratic | 1× | separate† | n/a |
| 03 reverse single-pass source | inexpressible | inexpressible | inexpressible | reversible† | expressible | buffers | supported | inexpressible† | inexpressible† |
| 04 take(n) on a stream | over-reads | over-reads | over-reads | exact† | exact | exact | exact | over-advances† | over-advances† |
| 05 map then filter | N+K | N+K | N+K | N† | N | N (indices N+K) | N | N+K† | n/a |
| 06 zip in-place sort | proxy | proxy | proxy | permutable† | permutation | copy | permutation | proxy† | excluded† |
| 07 flatten first position | uncached | uncached | uncached | — | positionless | uncached | positionless | positionless† | n/a |
| 08 concat size overflow | — | widened | wraps | — | refused | traps | refused | unchecked† | n/a |
| 09 chunk_by first group | cached | cached | uncached | — | slice-only | eager (alg) | absent | input-ok† | n/a |
| 10 character offset | absent | absent | absent | absent† | linear | linear | linear | linear† | n/a |
| 11 hash first position | constant | inherited | inherited | iterable-only† | capacity | capacity | capacity | — | n/a |
| 12 segmented traversal | specialised | flat | flat | flat† | segmented | flat (libs: spans) | flat | flat† | flat† |
| 13 tree count jump | linear | linear | linear | iterable-only† | linear | absent (libs: log) | absent (libs: log) | ranges† | linear† |
| 14 reverse of infinite | hangs | — | rejected | iterable-only† | rejected | sequence-only | rejected | rejected† | n/a |
| 15 erase while traversing | fresh-position | actions† | n/a | n/a | rejected | snapshot | unguarded | forbidden† | rules† |
| 16 reverse, bidirectional | linear | linear† | linear† | — | linear (rs-stl: quadratic) | linear | index-only | linear† | linear† |
| 17 size for collect | two-pass | sized† | sized† | — | hint | hint | trait | trait† | n/a |

## Disagreements with the surveys

Where a demonstration refutes, qualifies or sharpens a survey claim:

1. **Copying a filter view keeps its cache in libstdc++ 13 for random-access bases.**
   [cpp F2.7(a) item 3] says caches "must not survive copies" and "copying a view after iteration
   silently discards the cache". That is the standard's specification (`non-propagating-cache`)
   and holds in libstdc++ for non-random-access bases (case 01: 20 002 predicate calls with a
   `list`), but for random-access bases libstdc++ stores an offset with a defaulted copy
   constructor (`/usr/include/c++/13/ranges:1431-1478`), and the copy reuses it (10 001 calls with
   a `vector`). The survey's statement is right about the standard and wrong about this
   implementation.
2. **DataStructures.jl `advance` is not slower per step than a C++ `set` iterator.**
   [julia surprise 5, F5.3] presents the documented O(log n) `advance` as violating the usual
   O(1) successor. Measured over runs of 1 000 steps it is constant per step (9.2-9.4 ns at
   n = 10⁴ to 10⁶, case 13); the O(log n) is a single-step worst case, which C++
   `set::iterator::operator++` shares (the standard asks only amortized constant time).
3. **The Julia `cycle` trait disagreement has a worse consequence than the survey records.**
   [julia disagreement 1] notes that `IteratorSize(cycle(itr))` is `IsInfinite` even when `itr`
   is empty. Case 14 shows that `collect(take(cycle(Int[]), 3))` returns `[0, 0, 0]` and with
   `String[]` three `#undef` entries: uninitialised elements, not just a wrong trait.
4. **Swift UTF-16 breadcrumb lookup grows, consistent with the O(log n) comment.**
   [swift disagreement 2] records two comments (O(log n) at `StringUTF16View.swift:914`, O(1) at
   `:955`). The second UTF-16 offset costs 808, 920 and 1 144 instructions for 10⁴, 10⁵ and 10⁶
   characters (case 10): slow growth, consistent with a logarithmic lookup, not constant.
5. **Mutation through filter in Rust.** The seed digest reports the Flux post as placing the
   mutate-through-filter hazard in Rust; case 02 agrees with [rust disagreement 9] that within
   one std pipeline it cannot recur (the mutable filter cannot be cloned or re-traversed).

Claims the surveys made by analysis and that the demonstrations confirmed with numbers (not
disagreements, listed so that the matrix can mark them verified): Swift `Dictionary.startIndex`
is O(capacity/64) per call, not amortized O(1) [swift surprise 1, disagreement 7] (case 11);
Swift `filter(...).reversed()` pays the filter's scan per step [swift D.5] (case 03:
(K + 1)·P); rs-stl `reverse` is O(n²) on bidirectional collections [rust disagreement 8] (case
16); released Flux `filter::first` is uncached [cpp F4.7] (case 01); Julia `length(::String)` is
linear although `IteratorSize` says `HasLength` [julia disagreement 3] (case 10).

## Findings not in the surveys

- Released Flux `reverse` tests the end with `flux::first(base)` on every `is_last`
  (`include/flux/op/reverse.hpp:61-64`); over an uncached `filter` an explicit cursor loop or an
  adaptor such as `zip` costs (K + 1)·P predicate calls (case 03). Swift's
  `ReversedCollection.Iterator` does the same against `startIndex` (`Reverse.swift:97-101`),
  over `filter` (case 03) and over `joined()` (case 07).
- `std::views::join` has no first-position cache for forward outer ranges, so `begin()` is linear
  in the number of leading empty inner ranges: the standard's own view does not meet the
  amortized-O(1) `begin` that it caches elsewhere to meet (case 07). Not checked against LWG.
- `std::views::reverse(std::views::iota(0))` compiles and its `begin()` never returns (case 14).
- Swift `PartialRangeFrom` iteration traps before yielding the type's maximum (`Range.swift:720-721`,
  advance in `defer`; case 14).
- Flux v0.4 `chain::size` adds sizes without the library's checked arithmetic and returned −2
  for two `INT64_MAX`-sized parts (case 08); `flux::sort` cannot take an rvalue zip of
  non-trivially-copyable parts because `from_fwd_ref` forwards an rvalue as an lvalue
  (`include/flux/op/from.hpp:42`, case 06).
- libstdc++ 13: `std::sortable` holds for a `zip` iterator but `ranges::sort` with the default
  comparator does not compile (pair of values versus pair of references) (case 06);
  `std::fill` is segment-aware on `deque` but `std::ranges::fill` is not, a 10-fold difference
  per element (case 12); `vector(first, last)` over a `transform_view` reallocates 11-18 times
  because its `iterator_category` is input (case 17).
- Released Flux `chunk_by` recomputes its first group on every `first()` (case 09); Flux's
  internal iteration (`for_each`) avoids the `map | filter` double evaluation (case 05) but not
  the `take` over-read (case 04).
- Julia `Dict` keeps a floor cache (`idxfloor`) that iteration reads but does not advance, so
  `first(d)` after mass deletion stays linear in the slot count (case 11).

## What usage data would decide

Each case ends with the frequency that would decide it. The ones that need the fewest
assumptions to count statically: repeated first-position requests on one filter/flatten/chunk_by
object (01, 07, 09); writes through filter loops whose written member feeds the predicate (02);
reversal of filter-like adaptors and of seekable single-pass sources (03); `take` on single-pass
sources that are read again afterwards (04); `transform | filter` consumed by external iteration
(05); zip results passed to mutating algorithms (06); character-count offsets in loops (10);
`std::ranges::` versus classic algorithms on segmented containers (12); count jumps on trees
(13); infinite sources followed by operations that need the end or positions (14); element-wise
erase loops on arrays (15); legacy two-iterator constructors over views (17).

## Not done

- D: no compiler installed; D statements come from Phobos source at the pin and are marked †.
- C++26/23 library features missing from libstdc++ 13 (`concat`, `cache_latest`, `as_input`,
  `generator`, `ranges::to`) were not run; the cases say so where relevant.
- Flux `devel` and the Flux 1.0 model were not built: the 1.0 model is not in any branch
  [cpp surprise 3], and its description here comes from the secondary seed digest.
- Parallel splitting of non-indexed sources (rayon copying `HashMap` into a `Vec` [rust surprise
  6], Julia `@threads` needing indices [julia surprise 6]) was not made into a case.
- Julia library internals were timed, not counted (cases 10-13).
- C# and Java run-time capability tests (case 17) were not run (no toolchains installed).
