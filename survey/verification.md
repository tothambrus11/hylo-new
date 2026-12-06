# Survey consolidation: independent verification

Workstreams A and B, consolidation step. Written after reading all seven survey reports
in full (`cpp.md`, `rust.md`, `swift.md`, `hylo.md`, `julia.md`, `eop.md`, `shallow.md`)
plus `seed-flux-242.md` and, at the end, `spec/schema.md` (draft v0, which appeared
while this work was in progress). This file records problems; the seven reports were
not edited.

Status words: **confirmed** (re-derived from the primary source or by running code in
this session), **refuted** (the primary source or a run contradicts the claim),
**partly refuted** (the claim is true in part and false as stated), **could not
check**. Toolchains used: g++ 13.3 with libstdc++ 13 and clang 18 (`-std=c++23`),
rustc 1.97.0 (`2d8144b78`), Swift 6.3.2 (Linux x86_64), Julia 1.13.4, Python 3.13.
Probe sources are in the scratch directory `/home/user/research-work/consolidation/`
(not committed; the essential code is reproduced in the appendix so the checks can be
re-run from this file alone).

Report section references: `cpp F2.7` = cpp.md family 2, field 7; `rust §1.5` =
rust.md section 1, field 5; `swift B.7` = swift.md section B, field 7; `julia F1.4`;
`eop F1.6`; `hylo B.3`; `shallow §3 F7` = shallow.md section 3, field F7.

---

## 0. Refuted claims (summary)

| # | Claim | Report | Outcome |
|---|---|---|---|
| R1 | Complexity caches in standard views "are specified with `non-propagating-cache` ... So copying a view after iteration silently discards the cache"; and surprise 4, "the standard uses one device (`non-propagating-cache`) for two unrelated purposes" | cpp F2.7(a) item 3; cpp surprise 4 | **Refuted.** The draft never names the member type of the seven complexity caches (filter, drop, drop_while, split, reverse, slide, chunk_by): it says only "caches the result within the X_view" (`ranges.tex` lines 4837, 6516, 6630, 8414, 9886, 14668, 14717, 15331 at the cpp.md pin). `non-propagating-cache` appears in the draft only as members of `join_view`, `join_with_view`, `lazy_split_view`, input `chunk_view` and `cache_latest_view` (lines 6687-6689, 7181-7183, 7788, 13532, 16933), i.e. iteration state. Whether the complexity cache survives a copy is unspecified, and libstdc++ 13 does both: for a random-access base it stores an offset that *is* copied (`_CachedPosition` specialisation, `/usr/include/c++/13/ranges` lines ~1434-1476, comment "Propagate the cached offset"); for other forward bases it uses `__non_propagating_cache`. Run (V3): copying a `filter_view` over `vector` 100 times then calling `begin()` costs 0 predicate calls; over `list` it costs 1,000,000. The "one device, two purposes" observation is a libstdc++ implementation fact, not a fact about the standard. |
| R2 | The "mutate through filter" hazard "cannot recur within one traversal; it could arise only across two traversals of a re-borrowed collection" in Rust | rust disagreement 9 (marked [A]) | **Refuted.** Revzin's 2023 post (which cpp F2.7(d) cites) gives a Rust program by r/cpp user CUViper: `v.iter().filter(\|x\| x.get() % 2 == 0)` over `Cell`s, iterated as `evens.clone().zip(evens.skip(1))` while setting `j`. Run with rustc 1.97 it prints `(2, 4)` then `(6, 6)`: the clone of one pipeline (multipass by `Clone`) sees the mutated element differently. The rust.md argument covered only `iter_mut()`; interior mutability plus a `Clone` of the adaptor reproduces the C++ hazard. cpp.md is right on this point. |
| R3 | `StrideTo`, `StrideThrough` conform to `Collection`, `BidirectionalCollection` and (conditionally) `RandomAccessCollection` | swift B.15 conformance table, row "StrideTo, StrideThrough" | **Refuted.** The cited lines (`Stride.swift:440, 658`) are inside `#if false ... #endif` blocks (lines 439-481 and 657-715) under "FIXME(conditional-conformances): This does not yet compile". Both types are `Sequence` only. Swift 6.3.2 rejects `stride(from: 0, to: 10, by: 2)` as a `RandomAccessCollection` and as a `Collection`. `spec/schema.md` §7.3 has this right (`StrideTo`: single, Sequence). |
| R4 | LINQ `Reverse` "always buffers ... even for an `IList<T>`" | shallow §3 F5; shallow surprise 1 | **Partly refuted.** Enumeration does buffer (`Reverse.cs`, `MoveNext` case 1: `_source.ToArray()`), but `Reverse.SpeedOpt.cs` at the same pin gives the `ReverseIterator` `TryGetElementAt`, `TryGetFirst` and `TryGetLast` overrides that index an `IList<T>` directly (lines 30-40, 54-66, 92-102), so `ElementAt`, `First`, `Last` on a reversed list do not copy. "Always buffers" holds for enumeration only. |

No other checked claim was refuted. Two of the four refutations concern cells the matrix
relies on (R1: cache semantics; R2: mutation-through-filter precedent).

---

## (a) Contradictions between reports

| # | Fact | Report A says | Report B says | Resolution |
|---|---|---|---|---|
| C1 | Does the mutate-through-filter hazard exist in Rust? | cpp F2.7(d), F4.16: yes, "Revzin's post shows the Rust case" | rust disagreement 9: it cannot recur within one traversal [A] | cpp is right (R2). |
| C2 | What Flux's `reverse_iterable` is | cpp F4.5: a separate `reverse_iterate()` context; julia F1.5 treats `Iterators.reverse` as "the same split Flux 1.0 proposes" | swift B.17: "Flux `reverse_iterable` is different: double-ended consumption without positions" | Checked in Flux `devel`: `filter::reverse_iterate()` and `repeat::reverse_iterate()` return a *new* context over the base's reverse context (`include/flux/adaptor/filter.hpp` lines ~64-77, `factory/repeat.hpp` ~42-44). It is reverse-only traversal, not consumption from both ends of one shrinking range (Rust `DoubleEndedIterator`, D bidirectional ranges). swift.md uses "double-ended" in the wrong sense. |
| C3 | Is Swift `Sequence` internal or external iteration? | cpp F4.17 term table: "Swift `Sequence` is single-pass and internal-ish (`makeIterator`)" | swift A.4: "Pull; read and advance are fused in `next()`" | swift.md is right (`IteratorProtocol.next()` is external pull). "internal-ish" is wrong. |
| C4 | Does rs-stl require `Position: Ord`? | hylo "Lineage": "positions are (possibly) `Ord`" (from the secondary seed) | rust §6.3: "`type Position: Regular + Ord;` (`core.rs:34`)" | rust.md is right; confirmed (V24). hylo.md relied on the seed digest. |
| C5 | Does Swift lack a permutable (swap-only) level? | hylo synthesis: swap-only gives "a natural 'permutable' level that Swift lacks" | swift G.1-2: swift-collections prototype has `PermutableContainer` with `swapAt` | Both partly right: the shipped `Collection` hierarchy lacks it (swift B.9), the `Container` prototype has it (confirmed V37 area, `PermutableContainer.swift`). |
| C6 | Is an EoP `IndexedIterator` level (O(1) offset, no backward step) absent everywhere? | eop surprise 1: "no counterpart in the STL, C++20, Swift or Rust"; spec §4.2 repeats "no mainstream library names" | shallow §1 F1: D's `isRandomAccessRange` admits "an infinite forward range that offers `opIndex`" (not bidirectional) | Confirmed in Phobos (`primitives.d:1151-1156`, V56). True for the four languages EoP names; D is a partial counterpart (infinite ranges only, no distance). |
| C7 | Who has single-pass reversible sources? | shallow §1 F5: D has none; contrasts with Flux | julia F1.5: `EachLine` (single-pass, reversible on seekable streams); rust §1.5: `rev()` on any `DoubleEndedIterator`, including consuming `vec::IntoIter` | Not a contradiction of fact, but shallow's framing implies Flux is novel; Julia and Rust already ship this. |
| C8 | Is D the only protocol with separate read and advance and no fused primitive? | shallow §13(a) observations: "D is the only surveyed protocol with fully separate `front`/`popFront`" | cpp F1.4, F4.4 (C++ `*i`/`++i`; released Flux `read_at`/`inc`), eop F1.4 (`source`/`successor`), hylo B.4 (non-consuming loop), swift B.2 (`subscript`/`index(after:)`) | True only within the shallow tier's table. Across all reports many families separate read and advance. |
| C9 | Hylo checkout path | CONVENTIONS: `/home/user/tothambrus11/hylo-new` | hylo Sources: "the path given in the brief was not accessible", used `/home/user/hylo-new` | Both paths are accessible now and both are at commit `2f1f9211...`; no content difference. |
| C10 | Julia version | julia Sources: Base read at `v1.12.7` | julia F5.5: coordinator check "on Julia 1.13.4" | Different versions mixed in one report; my probes used 1.13.4. Not a contradiction of fact, but behaviour claims should name the version. |
| C11 | Flux iterable "isomorphic to Rust's iterator" | seed digest | cpp disagreement 8: not confirmed in the fetched summary | Open; the primary was not re-read by anyone with full access (raw HTML returned 403 to cpp.md). |
| C12 | Swift index invalidation documentation | swift B.3: `Collection` sends readers to `MutableCollection` for invalidation rules, which has none | (no other report) | Internal to swift.md; recorded as a finding there. |

## (b) One term, several senses across reports

| Term | Senses found | Where |
|---|---|---|
| double-ended | (1) consumption from both ends of one shrinking range (rust §1.5, shallow §1 F5 "the article's word"); (2) used by swift B.17 for Flux `reverse_iterable`, which is reverse-only traversal | C2 |
| bidirectional | backward stepping of a position (cpp, swift, eop, rs-stl) versus double-ended consumption (D, shallow §1 F5) | all reports flag this correctly except swift B.17 (C2) |
| multipass | semantic guarantee (cpp F1.4, eop F1.4, swift A.4) versus "the code re-runs `iterate` from scratch without visible consumption; not promised" (julia F1.15) versus "a `Clone` exists" (rust §1.4) | julia defines its own sense explicitly; fine, but the matrix must not merge them |
| position | value naming an element independent of traversal state (rust intro, spec §4.1) versus "position + cursor state, self-contained" (cpp F1.17) versus private iteration state (julia F1.3 "state ... often a position") versus suffix range (shallow §1 F3) | glossary entry "position" |
| sized / exact size | O(1) count of the whole range (cpp `sized_range`), remaining count that may lie (rust `ExactSizeIterator`), count that may be O(n) (swift `count`), `HasLength` with no cost promise (julia F1.7), "cheap" (Clojure `Counted`) | glossary "sized" |
| cache | complexity cache (cpp F2.7(b)), iteration-state storage (cpp F2.7(b) second half), acceleration index (swift C.7 breadcrumbs), look-ahead buffer (rust §7a: "multipeek, tee, put back are look-ahead caches"), memoisation (shallow §5 F12 `LazyList`), element cache (`cache_latest`) | matrix axis 8 keeps these apart |
| lazy | recompute on access (swift D.17, shallow Kotlin/Scala `View`) versus memoise (Scala `LazyList`, Clojure seqs) versus "nothing happens until `next`" (rust §1.7) | glossary "lazy" |
| iterable | Swift 2026 borrowing single-pass (swift G), Hylo spec re-iterable (hylo C.1), Flux devel single-pass internal iteration (cpp F4.1), Java/Python re-iterable source (shallow) | both swift.md and hylo.md flag it |
| slice | position-sharing (swift B.11, rs-stl) versus re-based (rust §2.11, julia F2.11 views, `SubString`) versus copy (julia `s[i:j]`, C# range on arrays) | glossary "slice" |
| view | C++ cheap-to-move lazy range (cpp F2.17), Julia `view` = slice (julia F2.11), Scala `View` = lazy non-memoising collection, Java "view collection" = live window | glossary "view" |
| permutable | C++ `permutable<I>` is an *algorithm* requirement (forward + swappable, cpp F2.9) versus Flux/rs-stl/Hylo/swift-collections swap-only *collection* level | glossary "permutable" |
| random access | O(1) offset and distance (all deep reports) versus subscript syntax (rust §2.7: `HashMap: Index`; julia preliminary point 4) versus "effectively constant" (Scala `Vector`) versus log32 N (Clojure `Indexed`) | glossary "random access" |
| unverified marker style | rust.md uses [V]/[S]/[U]/[A]; others use words; julia.md says "nothing was executed" yet includes a coordinator run | presentation only |

## (c) Independent re-check of high-impact claims

64 claims checked; selection weighted toward claims the matrix and the Flux questions rely
on, claims marked inference or unverified, and surprises. "V#" ids are cited from the
other consolidation files.

| V# | Claim | Location | What I did | Outcome |
|---|---|---|---|---|
| V1 | Complexity caches use `non-propagating-cache`; copying discards them | cpp F2.7(a)3, surprise 4 | read draft `ranges.tex`; read libstdc++ 13 `<ranges>`; ran copy probe | **refuted** (R1) |
| V2 | `filter_view::begin()` is amortized O(1) by caching; released Flux `filter::first` is uncached (linear every call) | cpp F2.7(b), F4.7 | ran probe: 10,000-element vector, only the last element passes, 100 calls | **confirmed**: std 10,000 predicate calls in total; Flux (main `307be64`) 1,000,000 |
| V3 | Cache survival on copy | (follow-up to V1) | ran probe over `vector` and `list` | libstdc++: kept for random-access base, dropped for list (implementation-defined) |
| V4 | `reverse_view<filter_view>` begin repeatedly | cpp F2.7(b) | ran probe | 100 calls, 100 predicate calls (reverse's begin uses the filter's end then one backward step; cache of `end` not needed for common base) — consistent with cpp table |
| V5 | Released Flux `filter` is multipass, bidirectional and const-iterable | cpp F4.12, F4.15 | `static_assert` on `multipass_sequence`, `bidirectional_sequence`, `const_iterable_sequence` | **confirmed** |
| V6 | `transform_view::iterator::iterator_category` is `input_iterator_tag` for non-reference results while it models `random_access_iterator` | cpp F1.10 | `static_assert` with g++ and clang | **confirmed** |
| V7 | `vector<bool>::iterator` is tagged random access but its reference is not a language reference | cpp F1.10, F1.15 | `static_assert` | **confirmed** |
| V8 | Unbounded `iota_view` is random access, not sized, not common; `filter_view<vector>` is bidirectional, not random access, not const-iterable | cpp F2.15 | `static_assert` | **confirmed** |
| V9 | `hive` iterators meet Cpp17Bidirectional "but also model `three_way_comparable<strong_ordering>`" | cpp F1.15, surprise 5 | read draft `containers.tex:8029-8031` | **confirmed** |
| V10 | Draft turned the filter-mutation UB sentence into a note conditional on forward base and re-evaluation | cpp F2.7(d) | read `ranges.tex:4914-4921` | **confirmed** |
| V11 | `[range.range]`: begin/end "amortized constant time and non-modifying" | cpp F2.7(a) | read `ranges.tex:1356` | **confirmed** |
| V12 | Exactly seven views carry the "caches the result" remark | cpp F2.7(a)1 | grep | **confirmed** (filter, drop, drop_while, split, reverse, slide ×2 overloads, chunk_by) |
| V13 | Flux docs define `ordered_cursor` with `three_way_comparable<strong_ordering>`, header with `totally_ordered` | cpp disagreement 1 | read `docs/reference/concepts.rst:110-117`, `include/flux/core/concepts.hpp:45-47` | **confirmed** |
| V14 | The collection/position model is on no Flux branch | cpp F4 intro, surprise 3 | `git grep -E 'begin_pos\|inc_pos'` on main, devel, origin/pr/iterable | **confirmed** (0 files each) |
| V15 | devel `filter` and infinite `repeat` provide `reverse_iterate()` | cpp F4.5 | read devel sources | **confirmed**; also established that it is a separate context (C2) |
| V16 | think-cell `filter_adaptor::begin_index()` is const and searches from the base begin every call | cpp F5 | read `tc/range/filter_adaptor.h:104-117` | **confirmed** (comment: "always call operator() const, which is assumed to be thread-safe") |
| V17 | range-v3 `view_` requires `copyable` | cpp F3.1 | read `concepts.hpp:250-255` | **confirmed** |
| V18 | Revzin's post contains a Rust version of the hazard | cpp F2.7(d) | fetched the post (brevzin.github.io, 2023-04-25) | **confirmed**; program reproduced (V22) |
| V19 | A `Clone` iterator need not replay; module docs say nothing about `Clone` | rust §1.4, surprise 3 | ran a `from_fn` with shared state; grepped `core/src/iter/mod.rs` | **confirmed** (clone yields `[1, 2, 3]`, original then `[]`; the only "Clone" in the module file is the `Cloned` re-export at line 390) |
| V20 | `iter::repeat` is `DoubleEndedIterator`; `RangeFrom` is not; `HashMap::iter` is `ExactSizeIterator` but not DE; `Range<u64>`, `RangeInclusive<i32>` and `Chain` are not `ExactSizeIterator`; `Range<i32>` is | rust §1.15 | compile-accept and compile-reject probes, rustc 1.97 | **confirmed** (all six) |
| V21 | `filter(..).rev()` works on a single-pass double-ended source; `Filter::next_back` is `rfind` | rust §1.5 | ran `vec.into_iter().filter(even).rev()` → `[6, 4, 2]`; read `filter.rs:175-177` | **confirmed** |
| V22 | Stateful predicate: `filter(..).last()` and `filter(..).next_back()` differ | rust §1.5 | ran: `Some((2,'a'))` vs `Some((2,'b'))` | **confirmed** |
| V23 | Mutation-through-filter cannot recur within one traversal in Rust | rust disagreement 9 | ran CUViper's program | **refuted** (R2) |
| V24 | rs-stl `Position: Regular + Ord` | rust §6.3 | read `src/core.rs:34` at `3ae8e0f` | **confirmed** |
| V25 | rs-stl generic `UnsafeSlice` does no bounds check | rust §6.3 | read `src/unsafe_slice.rs:180-200` | **confirmed** |
| V26 | rs-stl `reverse` is O(n²) on non-random-access bidirectional collections (inference) | rust §6.7 [A] | read `bidirectional_collection_ext/mod.rs:15-41` and `core.rs:161-163` (`count` = `distance(start, end)`, O(n) default) | **confirmed by reading** (not run: no non-RA reorderable bidirectional collection ships) |
| V27 | rayon indexed `Chain::len` uses `checked_add(..).expect("overflow")`; `par_bridge` uses a `Mutex<Fuse<Iter>>` | rust §4.8, §4.14 | read `chain.rs:71-73`, `par_bridge.rs` | **confirmed** |
| V28 | `Skip<I>: TrustedLen` only when `I: TrustedRandomAccess` | rust §1.8 | read `skip.rs:284-289` | **confirmed** |
| V29 | Std's `ExactSizeIterator` impls for `Range<u32>/<i32>` are documented as incorrect | rust §1.7 | read `range.rs:1068, 1104` | **confirmed** |
| V30 | `LazyFilterCollection.startIndex` rescans on every access, no cache | swift B.7, D.7 | ran: 100 `lf[lf.startIndex]` over 10,001 elements | **confirmed**: 1,000,100 predicate calls; read `Filter.swift:145-153` |
| V31 | `LazyFilterCollection` is at most `BidirectionalCollection` and not `MutableCollection` | swift B.7, D.9 | typecheck probes (explicitly typed to avoid eager-overload resolution) | **confirmed** |
| V32 | `Dictionary.startIndex` rescans the occupancy bitmap each call; cost grows with capacity (stated as *analysis*, "I did not measure this") | swift B.7, surprise 1 | measured 20,000 calls per dictionary, `-O` | **confirmed**: one-element dictionaries, mean ns per `startIndex`: capacity 1 → 15; 6,144 → 52; 98,304 → 277; 1,572,864 → 5,216. After `removeAll(keepingCapacity: true)` and one insertion at capacity 1,572,864: 1,849 ns per call. 1,000 × `d[d.startIndex]` took 6.2 ms. The cost per call is proportional to capacity/64 bitmap words, not O(1); "amortized" has no sequence of operations over which it holds for repeated reads |
| V33 | `Set.startIndex` has no complexity documented | swift B.7 | read `Set.swift:323-339` | **confirmed** |
| V34 | String breadcrumbs are published atomically, not under a mutex | swift C.7, surprise 7 | read `StringStorage.swift:873-925`, `Runtime.swift:131-152` | **confirmed**: built outside any lock, then `_stdlib_atomicInitializeARCRef` does a compare-and-swap of a pointer; the loser releases its copy. Two racing threads may both build breadcrumbs. Note (my analysis): this works because the cache is idempotent and lives in a heap object reachable by a single pointer word; see flux-questions Q5 |
| V35 | `zip` is a `Sequence` only; `enumerated()` is a `Collection` and `RandomAccessCollection` over an array (SE-0459) | swift B.15 | typecheck probes | **confirmed** |
| V36 | `InlineArray` is not a `Sequence`; `Dictionary` is not `BidirectionalCollection`; `String.UTF8View` is not `RandomAccessCollection` | swift B.15, C | typecheck probes | **confirmed** |
| V37 | `Container.Index: Equatable, Comparable, Hashable` with a FIXME about dropping `Comparable` for linked lists | swift G.3 | read `Container.swift:25-44` | **confirmed** |
| V38 | `TreeSet` deliberately not `BidirectionalCollection` | swift F.5 | read `TreeSet+Collection.swift:343-350` | **confirmed** |
| V39 | Foundation adds random-access `String.UTF16View` on Apple platforms (unverified) | swift C.1 | typechecked with `import Foundation` on Linux | **could not check** on Apple; on Linux with Foundation it is *not* `RandomAccessCollection` |
| V40 | `StrideTo`/`StrideThrough` conformances | swift B.15 | read source, typecheck | **refuted** (R3) |
| V41 | `collect(Iterators.reverse(Dict(...)))` throws `MethodError` | julia F5.5 | ran | **confirmed** |
| V42 | `IteratorSize` defaults to `HasLength` for a bare user type | julia F1.16, preliminary 2 | ran; `length` on that type then throws `MethodError` | **confirmed** |
| V43 | `skipmissing` shares parent indices and throws `MissingException` at a filtered-out index | julia F2.11, surprise 3 | ran: `keys` = `[1, 3]`, `sm[3] == 3`, `sm[2]` → `MissingException` | **confirmed** |
| V44 | `view(v, 2:3)` is re-based; `SubString` re-based | julia F2.11, F4.3 | ran: `axes(view(v,3:5)) == (OneTo(3),)`; `SubString("hello world",7,11)[1] == 'w'` | **confirmed** (the colon case was not discriminated by my test: parent rows were already `1:3`) |
| V45 | `cycle` of an empty iterator reports `IsInfinite` | julia disagreement 1 | ran | **confirmed**, with a consequence the report does not mention: `collect(Iterators.cycle(Int[]))` throws `MethodError` (no `_collect` method for `IsInfinite`) although `isempty` is `true` |
| V46 | `EachLine` is single-pass yet reversible on a seekable stream | julia F1.5, surprise 2 | ran on `IOBuffer`: second pass empty; `Iterators.reverse(eachline(io))` → `["c","b","a"]` | **confirmed** |
| V47 | `Iterators.filter` caches nothing | julia F1.7 | read docstring (`base/iterators.jl:504-508`); ran two `first()` calls over `1:1000` with the match at the end | **confirmed** (2,000 predicate calls) |
| V48 | `Array` iteration re-checks length, so appended elements are visited | julia F1.4 | ran | **confirmed** (`[1,2,3,10,20,30]`) |
| V49 | Invalid string byte index throws `StringIndexError`; `prevind("ab", 2, 3) == -1` | julia F4.3, F4.13 | ran | **confirmed** |
| V50 | Reversing a `zip` of unequal lengths throws `ArgumentError`; broadcast collects a generator and rejects a `Dict` | julia F1.8, F3.4 | ran | **confirmed** |
| V51 | hylo-new has no `for` statement and a 19-file, 832-line standard library | hylo A.1, A.4 | listed `Sources/FrontEnd/Syntax/Statements/`; lexer line 187; counted files | **confirmed** (18 `.hylo` files, 832 lines, plus `shims.c`) |
| V52 | Earlier Hylo `Collection.Position: Regular` (equality only) | hylo B.3 | read `[HO] Collection.hylo:1-27` at `432a834` | **confirmed** |
| V53 | EoP Theorem 6.1 (indexed suffices whenever the range start is known) | eop F1.1 | read `eop.txt` from the pinned PDF | **confirmed** |
| V54 | EoP distinguishes a default total order (§12.1) from the traversal order `≺`, and says there is "no efficient way" to compare linked positions (§6.3) | eop Foundations | grep in `eop.txt` | **confirmed** |
| V55 | Stepanov, Notes p.28: omitting relational operators on all iterators "was a mistake" | eop "Related" | read `notes.txt:1424-1430` | **confirmed** |
| V56 | D random access = bidirectional + `opIndex` OR infinite forward + `opIndex` | shallow §1 F1 | fetched `primitives.d` at the pin, lines 1151-1170 | **confirmed** |
| V57 | Java `Spliterator` API note: fused `tryAdvance` avoids "the inherent race" of `hasNext()`/`next()` | shallow §2 F4 | fetched `Spliterator.java` at the pin, line 134 | **confirmed** |
| V58 | LINQ `Count()` and `TryGetNonEnumeratedCount` never test `IReadOnlyCollection<T>`; `ElementAt` tests only `IList<T>` | shallow §3 F7 | fetched `Count.cs`, `ElementAt.cs` at the pin | **confirmed** |
| V59 | LINQ `Reverse` always buffers | shallow §3 F5 | fetched `Reverse.cs`, `Reverse.SpeedOpt.cs` | **partly refuted** (R4) |
| V60 | Go: re-calling an iterator walks again by convention; single-use iterators must say so; position objects valid only during `yield` | shallow §6 F3-F4 | fetched `iter.go` at the pin, lines 98-117, 188 | **confirmed** |
| V61 | Scala `Iterator.duplicate`: "considered equal if they are positioned at the same element" | shallow §5 F3 | fetched `Iterator.scala` at the pin, line 859 | **confirmed** |
| V62 | Clojure `CollReduce` docstring | shallow §8 F1 | fetched `protocols.clj` lines 13-17 | **confirmed** |
| V63 | Python: `reversed()` falls back to `__len__`+`__getitem__`; `isinstance(x, Iterable)` misses `__getitem__` iterables; a second pass over an iterator is empty | shallow §10 F4-F5 | ran Python 3.13 | **confirmed** |
| V64 | Swift `Collection` "must document the departure" sentence | swift B.7 | read `Collection.swift:322-329` | **confirmed** |

Count: 64 claims; 60 confirmed (one of them only by reading, V26), 3 refuted (V1, V23,
V40), 1 partly refuted (V59), 1 could not check (V39 on Apple platforms).

## (d) Template fields left empty, merged or vague

| Report | Place | Problem |
|---|---|---|
| shallow.md | all sections | Fields 2, 10, 11, 13-16 omitted by design (declared at the top). The matrix marks these cells "—" (not covered), not "n/a". Go and JS merge F5-F8 into one line. Kotlin F7 "not checked" for `RandomAccess` use. D F7: `filter` caching "not checked", which leaves the Flux post's claim that D shares the mutation hazard unexamined. |
| rust.md | §5 lending/async | Fields 2-14 condensed into one block; positions, jumps, complexity, size, mutation, slices, laziness are not individually answered. |
| rust.md | §7a itertools | "3, 6-14, 16. As family 1" — vague for adaptors that buffer (their memory complexity is not stated). |
| rust.md | §7b ndarray | "Other fields: not surveyed in this phase." |
| rust.md | §4.13 rayon, §3.8, §3.13 | key facts marked [U] (`panic_fuse` semantics, `LinkedList` O(1) len, `str::get`, `VecDeque` index panic). |
| hylo.md | A | Fields 5-9 and 11-14 merged into two "not applicable" lines (acceptable: no protocol exists). |
| hylo.md | C.5-C.8 | "Not specified" (accurate; design writing silent). |
| swift.md | E.15, E.16 | "Not surveyed". |
| swift.md | B.15 | Column `It` uses "—" for most rows without saying whether that means "no" or "not checked". The `StrideTo` row is wrong (R3). |
| julia.md | F3.13, F6.5 | "not studied in detail", "Transducers: not studied". |
| julia.md | F2.15 | `OffsetArray` row unverified, `CircularBuffer` `IndexStyle` "not checked". |
| julia.md | F1.15 | "Dict, Set: fallback path not exercised; outcome unverified" in the table, while F5.5 records the coordinator's run showing the failure. The table cell should point to F5.5. |
| cpp.md | F3 | Most fields "As standard" (acceptable). F3.11 relative indices [unverified]. F2.10 `std::generator` reference validity [unverified]. F2.13 hardened preconditions "not checked". |
| cpp.md | F5 | Reduced template (declared). Rappel rests on secondary sources only. |
| eop.md | Reproduction notes | Says the `requires`-extraction script is "scratch, not committed", but a copy is committed at `survey/julia/eop_requires.py` (in the Julia folder). |
| all | Flux 1.0 claims | Every report's statement about the Flux 1.0 post rests on the coordinator's secondary digest or on cpp.md's page-fetch summary; four collapsed replies remain unread. flux-questions.md inherits this status. |

## Spec versus survey (`spec/schema.md` draft v0, read 2026-12-06)

The spec has nine capability axes: passes, direction, access, size, position,
stability, mutation, element, order. Laziness is deliberately a stage property, not an
axis (§4.4). Mismatches with the survey and with matrix.md:

| # | Spec location | Mismatch | Survey evidence |
|---|---|---|---|
| S1 | §4.1 direction `reverse_consume` | Merges two different capabilities: double-ended consumption of one shrinking range (Rust `next_back`, D `back`/`popBack`; needed for a converging two-pointer) and reverse-only traversal (Julia `Iterators.reverse`, Flux devel `reverse_iterate`, `EachLine`), which cannot serve a converging two-pointer on a single-pass source. The spec's own example list puts both under one value. | rust §1.5; julia F1.5; cpp F4.5; shallow §1 F5; C2 above |
| S2 | §4.1 position `ordered` | Does not say whether the order must agree with traversal order. EoP and Stepanov separate a default total order (any order, for sorting positions) from a traversal-consistent order (needed for bounds checks); Flux 1.0, Swift and rs-stl rely on the latter. | eop Foundations; eop "Related" (Notes p.28); V54-V55 |
| S3 | §4.1 passes | One axis for two things the survey separates: re-deriving a fresh traversal from the source (Java `Iterable.iterator()`, Go re-call, Kotlin `Sequence`) and copying a traversal state (C++ forward iterators, Rust `Clone`, D `save`). Single-use-but-re-derivable versus restartable sources (Java `Stream`, Kotlin `constrainOnce`, OCaml persistent/ephemeral/affine) have no value. | shallow §13(d) item 8; rust §1.4 |
| S4 | §4 (missing) | No axis or field for complexity departures or caching: a source can be `multi`/`reverse_step` while its `begin`/`startIndex` is O(n) per call (Swift `LazyFilterCollection`, `Dictionary.startIndex` V32, released Flux `filter`, Julia `Iterators.filter`). Since `required` is defined by worst-case time (§3.2), such sources need a provided-side marker or the gap statistic will misreport them. | swift B.7, D.7; cpp F4.7; julia F1.7 |
| S5 | §4 (missing) | Memoising versus recomputing laziness is not recorded anywhere (laziness is only `form: lazy`). The survey identifies it as what decides whether a second pass costs CPU or memory, which is exactly the Flux filter question. | shallow §13(d) item 9; julia F1.7 |
| S6 | §4.1 element | No value for lending/transient elements (valid only until the next advance: D `byLine`, Rust lending iterators, Swift `Span` from `nextSpan`, Go positions valid during `yield`) or for projections (Hylo). | shallow §1 F4; rust §5; swift G.10; hylo C.10 |
| S7 | §4 (missing) | Splittability (Java `Spliterator`, rayon indexed/unindexed, SplittablesBase `halve`, Clojure `CollFold`) is absent as a provided capability; only `execution: parallel` on the site. | rust §4; julia F6.14; shallow §13(d) item 7 |
| S8 | §4 (missing) | Segmentation (Austern; Swift `nextSpan`; `VecDeque::as_slices`) and const-iterability (cpp F2.7(c)) are not recorded. Const-iterability is the C++ side of the caching question. | eop "Related"; swift G.14; rust §3; cpp F2.7(c) |
| S9 | §4.1 size | No value for a size *estimate* or bounds (Rust `size_hint`, Python `__length_hint__`, Java `estimateSize`, Swift `underestimatedCount`); `exact` maps Rust `ExactSizeIterator`, which is safe and may lie (only `TrustedLen` is trusted). | rust §1.7-1.8; shallow §13(d) item 1 |
| S10 | §4.1 order | Distinctness without sortedness (Java `DISTINCT`, hash sets) is not representable; `sorted_unique` covers only the sorted case. | shallow §2 F9 |
| S11 | §7.1 `filter_view` mutation "assign (UB if predicate changes)" | States the C++20/23 rule; the current draft makes it a note: UB only for a forward base when the predicate is re-evaluated on that element (P3725R3). | cpp F2.7(d); V10 |
| S12 | §7.2 `Range<i32>` "access random (O(1) `nth`)" | rust.md marks the list of `nth` overrides [U] and states no complexity for `nth`. The spec value is plausible but not supported by the survey. | rust §1.6 |
| S13 | §7.3 `String.UTF8View` size `exact` | The documented contract is O(n) count for every view (`String.swift:247-249`); only the native-string implementation is O(1). The spec's own `access` cell for the same row uses the documented contract; `size` uses the implementation. | swift C.16 |
| S14 | §4.2 EoP relation | "EoP has no double-ended-consumption concept (Rust's `DoubleEndedIterator` is the precedent)": D bidirectional ranges are an older precedent. "no swap-only concept (Flux's `permutable` and C++ `indirectly_swappable` are)": rs-stl `ReorderableCollection`, Hylo `swap_at`, D `hasSwappableElements`, swift-collections `PermutableContainer` are also precedents. "IndexedIterator ... a combination no mainstream library names": D infinite random-access ranges are close (C6). | shallow §1; rust §6; hylo B.9; swift G |
| S15 | §7.2 `Iterator + Clone` over a borrowed collection: multi because the clone copies a borrow | True for the elements' identity, but with interior mutability the clone can see different elements (R2). The rule is fine for pure pipelines; the codebook should note the exception. | V23 |
| S16 | §7.3 `StrideTo` single | Consistent with source; swift.md is wrong (R3). Listed so that nobody "fixes" the spec from swift.md. | V40 |
| S17 | §4.1 stability | Survey support: no surveyed language reifies stability as a protocol; it exists only in documentation (C++ container clauses, EoP §12.2). Consistent with the spec's `provided_basis: doc`. | cpp F2.3(e); eop F5.3 |

## Appendix: probe code (abridged, sufficient to re-run)

C++ (g++ 13.3, `-std=c++23 -O1 -I<flux>/include`, Flux main `307be64`):

```cpp
static long calls=0; struct Pred{ bool operator()(int x) const {++calls; return x==1;} };
std::vector<int> v(10000,0); v.back()=1;
auto f = v | std::views::filter(Pred{});
for (int r=0;r<100;++r) sink += *f.begin();              // 10000 calls in total
for (int r=0;r<100;++r) { auto g=f; sink += *g.begin(); } // vector: 0; std::list base: 1000000
auto ff = flux::filter(flux::ref(v), Pred{});
for (int r=0;r<100;++r) { auto c=ff.first(); sink += ff[c]; } // 1000000
```

Rust (rustc 1.97): CUViper's program from Revzin's post (R2); trait probes of the form
`fn es<I: ExactSizeIterator>(_: &I) {}  es(&(0..10u64));` (expected to fail to compile).

Swift (6.3.2, `-O`): `let lf = base.lazy.filter { calls += 1; return $0 == 1 }` then
`lf[lf.startIndex]` 100 times; `[Int:Int](minimumCapacity: cap)` with one key, timing
20,000 reads of `startIndex` per dictionary, 20 dictionaries per capacity.

Julia (1.13.4): the one-line expressions quoted in V41-V50.
