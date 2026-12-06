# Summary report: sequence and collection protocols in practice

Status 2026-12-06. A summary of every result so far, for a reader new to the documents. Every
number is copied from a file in this repository, named in parentheses or in the table caption.
Each statement is one of three kinds, and the text says which:

- **Verified**: established from specifications, library source, the literature, or small programs
  run during the surveys (`survey/`, `casebook/`).
- **Pilot (exploratory)**: measured in the 160-repository pilot. Small samples, wide intervals; they
  show what the method can do and what the main study may see. They are not findings.
- **Planned**: designed and pre-registered, not yet done. No main-study outcome has been computed.

## Terms used throughout

- **Traversal site**: a place where code traverses a sequence: a library algorithm or adaptor
  pipeline, a for-each, index or iterator loop, a comprehension, a Julia broadcast, or recursion
  over a sequence. One pipeline or one loop is one site (`spec/schema.md` section 1).
- **Access site**: a single positional access, size query or single structural operation (`v[0]`,
  `v.size()`, `push_back`); recorded, but reported apart from traversal sites (decision D-020 in
  `reports/decisions.md`).
- **Provided versus needed capability**: what the source type offers versus what the code uses. An
  index loop reading `a[i]` with increasing `i` uses random-access syntax but needs a single
  forward pass (`PLAN.md` D1). Need is judged within the enclosing function (D-003).
- **Needed class**: a summary of need: `single` (one forward pass), `multipass` (same elements
  traversed again), `bidirectional` (backward steps or reverse traversal), `random` (jumps by
  offset), or `unknown` (`spec/schema.md` section 4.5).
- **Levels P0 to F** (`analyzers/README.md`): **P0** token scanning; **P1** syntax tree, no name or
  type resolution; **P2** syntax tree plus same-file declared types and a table of library types;
  **P3** a compiler front end run without building the project; **F** (full) project built, every
  type resolved. P0 to P3 are the cheap proxies; F is the type-checking analyzer.
- **Labels**: sites marked by reading source against the written codebook, by independent
  labellers, who in this project are automated agents (D-002). The adjudicated reference built
  from two labels is called **ADJ**.
- **Region**: the unit labelled in the main study, a function or a 50-line block of top-level code
  in which every site is labelled (`main-study/region-frame.md` section 1).
- **Take-all stratum**: the registry libraries with the most dependents, included with certainty
  (`main-study/sampling-plan.md` section 4.2).
- **Weightings**: per repository (each counts once; primary), per line of code, per dependents, and
  pooled per site. Site-weighted figures are dominated by large repositories.

## 1. What we know so far

- **Verified.** No published study has measured how often traversal sites *need* single pass,
  multipass, bidirectional or random access, in any language (`prior-work/bibliography.md`,
  headline answer).
- **Verified.** The classic ladder hides real differences: the surveys separate four designs for
  comparing positions, four distinct "backwards" capabilities, and six ways of handling an
  operation that is naturally linear but promised constant (`survey/matrix.md` b1, b5, b8).
- **Verified.** A lazy `filter` cannot be multipass, constant-time at its first position,
  const-iterable and cache-free at once. Released Flux and Swift's lazy filter skip the cache:
  100 first-position requests over 10,000 elements cost 1,000,000 and 1,000,100 predicate calls;
  the C++ standard view caches (10,000 calls) and loses const iteration (`survey/verification.md`
  V2, V30).
- **Pilot (exploratory).** Cheap analyzers are not accurate enough to measure with. Pooled, the
  syntax level P1 reached detection precision 0.618 and recall 0.807 against adjudicated labels,
  and the right needed class on 0.640 of matched sites. The full analyzer F built only 3 of 19
  C++, 9 of 16 Rust, 11 of 18 Swift and 11 of 18 Julia repositories and was no better where it
  ran (`pilot/analysis/README.md`, pooled; D-017).
- **Pilot (exploratory).** The codebook works on real code: two labellers agreed on site versus no
  site in 0.976 of 543 tasks and on all nine capability axes in 0.889 of 396 sites; an upper
  bound, since the labellers are automated agents (`pilot/analysis/README.md`, pooled).
- **Pilot (exploratory), not a finding.** In every language most traversal sites seem to need only
  one forward pass (pooled per site, share needing more: C++ 0.42, Rust 0.17, Swift 0.16, Julia
  0.32), and most run on random-access sources. Intervals are 0.4 to 0.9 wide; no language
  difference is supported (`main-study/pilot-estimates.md` sections 2, 7).
- **Planned.** The main study therefore estimates from labels on random code regions, using the
  analyzers only to stratify. It is frozen: 792 repositories in the primary population, expected
  95% half-width 0.073 for the primary outcome, about 3,000 labelling tasks
  (`main-study/preregistration.md` sections 0, 6).

## 2. Status at a glance

| Owner's question or demand | State today |
|---|---|
| Q1 structures traversed; Q2 distribution over categories | Pilot figures only (section 5); main study labelling under way |
| Q3 terminologies; Q4 requirement differences and Flux questions | Answered by surveys and casebook (sections 3, 4) |
| One methodology | One schema, codebook and shared engine for all languages and levels (D-004, D-014) |
| Bias-aware sampling | Designed, piloted, main sample drawn and walked (section 7) |
| Proxy accuracy against full analyzers | Measured in the pilot (section 6); main-study comparison arm running |
| Breakdowns by ecosystem, industry, covariates | Not possible from the pilot; pre-registered as exploratory; covariates being collected |

## 3. Question 3: terminologies and protocol families (verified)

The deep surveys cover C++ (iterators, ranges, range-v3, Flux released and proposed 1.0),
Rust (std, rayon, itertools, rs-stl), Swift (standard library and companion packages), Julia,
Hylo and *Elements of Programming* (EoP); a shallow tier covers D, Java, C#, Kotlin, Scala, Go,
Haskell, Clojure, Elixir, Python, JavaScript, OCaml and Ruby (`survey/matrix.md` section a).

**The same word means different things** (`survey/glossary.md` Part 10; `survey/verification.md` b):

| Word | Meanings found |
|---|---|
| iterator | a position (C++, EoP); a consuming traversal state (Rust, Java, Python, Swift, Hylo); the whole iterable (Julia); a push function (Go) |
| sequence | single-pass source (Swift); the one multipass-capable concept (released Flux); an owning container (EoP); a push function (Go) |
| collection | multipass, finite, position-based (Swift, Flux 1.0, rs-stl, Hylo, each with different position rules); sized and iterable (Java, Python); a sink (Elixir); absent in Rust std |
| index | a position (Swift); integer or byte offset (Julia); subscript syntax with no cost promise (Rust `Index`, also on hash maps) |
| bidirectional | backward stepping of a position (C++, Swift, EoP, rs-stl) versus consuming from both ends (D) |
| multipass | a semantic guarantee (C++, EoP, Swift); "a `Clone` exists" (Rust); "re-running `iterate` happens to work" (Julia) |
| cache | complexity cache, iteration-state storage, acceleration index, look-ahead buffer, memoisation, element cache |

**How the families map.** A *position* (names an element independently of any traversal) is a C++
or EoP iterator, a Swift index, a Flux cursor, a Hylo or rs-stl position, a Julia index or token;
Rust, Java and Python iterators are not positions. Positions are *self-contained* in C++ and EoP
(usable without the container, so they can dangle) and *collection-relative* elsewhere
(`survey/glossary.md` Part 1). A *second traversal* is obtained by copying a position (C++, EoP,
released Flux), an explicit `save` (D), a clone with no replay guarantee (Rust), re-deriving from
the source (Swift `Collection`, Java, Python), persistent values (Haskell, Clojure), or not at all
(Julia `iterate`) (`survey/matrix.md` b4). *Backwards* is four capabilities: stepping a position
back (C++, Swift, EoP, rs-stl, Julia `prevind`); consuming from both ends of one range (Rust
`DoubleEndedIterator`, D); an independent reverse traversal (Julia `Iterators.reverse`, Flux
development `reverse_iterable`, Python); and materialising a reversed copy (Swift
`Sequence.reversed()`) (`survey/matrix.md` b5).

**Axes beyond the ladder**, each reified somewhere as protocol, flag, runtime test or documentation
(`survey/matrix.md` section c): exact cheap size; size estimates; finite versus infinite; sorted;
distinct; defined order; splittable; contiguous; segmented; lending (transient) elements;
resumable; cleanup on early exit; asynchronous; swap-only (permutable) versus mutable;
const-iterable; borrowed positions; restartable sources; memoising versus recomputing laziness;
checkable position validity; O(1) jump without backward step (EoP `IndexedIterator`).

## 4. Question 4: how the requirements differ (verified)

### 4.1 Positions and their comparison (`survey/matrix.md` b1)

| Design | Who | Stated reason | Known cost |
|---|---|---|---|
| No positions | Rust `Iterator`, Swift `Sequence`, Julia `iterate`, Flux development `iterable`, Java, Python, Go; D by design | simplicity | D's `find` cannot return the prefix |
| Equality only | earlier Hylo (`Regular`); swift-collections `Container` draft proposal | plain values; lets linked lists conform | no generic bounds check; Hylo's slice sketch still needs an order |
| Equality from forward, order only at random access | C++, released Flux, EoP | order must agree with traversal; linked positions cannot be compared cheaply (EoP 6.3) | no bounds checks below random access |
| Arbitrary default order on every type | EoP 12.1; Stepanov's Notes call omitting it "a mistake" | positions usable as keys | cannot check slice bounds |
| Traversal-consistent order on every collection | Swift `Comparable` indices, rs-stl `Ord`, Flux 1.0, C++26 `hive` | slice bounds checks, `distance` between any positions, slices sent to threads | node structures must encode order: Swift `TreeSet` indices carry path and version and trap across trees; Julia tokens compare in O(log n); Flux 1.0 excludes `std::list` and unordered containers |

rs-stl requires `Ord` but only its integer-indexed slices use it; its generic slice checks nothing
(`survey/verification.md` V24, V25).

### 4.2 Complexity guarantees and caching (`survey/matrix.md` b7, b8)

Promises: every required operation amortized O(1) (C++, EoP); "expected O(1)", departures to be
documented (Swift `Collection`); "recommended" (Julia `getindex`, D); per concrete type (Rust
collections, Scala); none in the protocol (Rust traits, Go, Python, JavaScript, Hylo). The
pressure point is the first position (`begin`, `startIndex`, `first`) of `filter`,
`drop_while`, `chunk_by`, `split` and `reverse` over a non-common range:

| Strategy | Who | Cost |
|---|---|---|
| Lazy cache on first call | C++ standard (exactly seven views, V12), range-v3 | no const iteration; stale after base mutation; survival on copy unspecified (libstdc++ 13 keeps it only for random-access bases; R1, V3) |
| Cache published atomically | Swift `String` UTF-16 breadcrumbs (V34) | needs an idempotent value behind one pointer word; racing threads may compute twice |
| Eager work at construction | Boost `filter_iterator`; swift-algorithms `chunked`, `windows`, `split` | paid even if never iterated |
| No cache, documented | Swift `LazyFilterCollection` (V30); Flux 1.0 proposal | each first-position request is linear |
| No cache, undocumented | released Flux `filter`, `drop` (V2); think-cell; Swift `Dictionary.startIndex` (V32: 15 ns per call at capacity 1, 5,216 ns at 1,572,864) | generic code calling `begin` repeatedly goes quadratic |
| No guarantee | Rust (`Filter` caches nothing), Julia (`Iterators.filter` "not cached", V47), Go, Python | re-iteration recomputes |

The casebook measured more (`casebook/README.md`): reverse views in released Flux and Swift re-test
the end against the base's first position on every step, so reversing an uncached filter costs
(K + 1)·P predicate calls (case 03); `std::views::join` has no first-position cache for forward
outer ranges (case 07); rs-stl `reverse` is quadratic on bidirectional collections (case 16).

### 4.3 Other requirement differences (`survey/matrix.md` sections a, b)

| Aspect | C++ | Flux (released; 1.0) | Rust | Swift | Julia | Hylo | EoP |
|---|---|---|---|---|---|---|---|
| Drive | pull | pull plus internal loop; 1.0 iterables internal | pull, internal `try_fold` hooks | pull | pull | pull | pull |
| Read and advance | separate | separate; 1.0 iterables fused | fused | fused (`Sequence`), separate (`Collection`) | fused | fused when consuming | separate |
| Backwards | step a position | step; 1.0 adds reverse-only iterables | both-ends consumption | step a position | reverse-only wrapper | none | `predecessor` |
| Size | `sized_range` exact O(1) | `sized`; 1.0 collections finite | `size_hint`; exact-size trait may lie | `count`, may be O(n) | trait whose default can be wrong (V42) | `count` O(n) | may be linear |
| Mutation | assignment; `permutable` for algorithms | 1.0 adds swap-only `permutable` | `iter_mut`; no swap-only trait | `MutableCollection`, no swap-only level | `setindex!`, found at run time | `inout` plus `swap_at` | swap needs a true reference |
| Element | reference or proxy | reference, value or proxy | value (may be a reference) | value | value | projection | true reference |
| Slices | share positions | share cursors | re-based `[T]` | share indices | views mostly re-based | projections | share positions |
| Out of range | undefined behaviour | checked, fail-fast | panic or `Option` | trap | `BoundsError` | trap | precondition |

**Refuted survey claims** (`survey/verification.md` section 0; errata blocks now head the affected
reports): R1, cpp.md said the standard specifies the filter cache so that copies lose it, which
the standard does not say; R2, rust.md said mutation through a filter cannot recur within one
Rust traversal, but it does with `Cell` elements and a cloned filter; R3, Swift `StrideTo` is a
`Sequence` only; R4, LINQ `Reverse` buffers only on enumeration. Of 64 re-checked claims 60 were
confirmed, 3 refuted, 1 partly refuted, 1 could not be checked (section c). The matrix also lists
ten designs found in no language, such as a complexity contract per whole traversal instead of per
call (`survey/matrix.md` section d).

### 4.4 The Flux 1.0 discussion's questions (`survey/flux-questions.md`)

The page was read only through a summarising fetch (raw page: HTTP 403) and four collapsed replies
were never read, so statements about the post itself are secondary.

| Question | Conclusion so far | Still needs |
|---|---|---|
| Q1 Keep `bidirectional` beside reverse-only iterables? | Reverse-only covers `last`, `rfind`, `foldr`; interior backward steps, reversed views with positions and backward copy need true backward positions; Rust lives without them | usage data (core) |
| Q2 Infinite ordered collections without big integers? | Possible: fixed-width counters with a stated bound, or (lap, position) pairs for `cycle` | usage data: does it matter |
| Q3 Out-of-range offsets | Precedents: undefined behaviour, panic or `Option`, trap, clamping, Julia's arithmetic checked only on read | benchmark; usage data |
| Q4, Q11 Uncached `filter_collection`; "nobody noticed" | Quadratic factor is real (V2, V30); the stale Flux documentation shows only that nobody fixed it | usage data: repeated traversal or first-position requests (core) |
| Q5 Would a cache need a mutex? | No, for a deterministic one-word cache (Swift publishes lock-free) | benchmark |
| Q6, Q16 Mutation through `filter` | Settled: no lazy, multipass, mutable filter can be safe; C++ narrowed its undefined behaviour (P3725R3) | usage data on cost of single pass |
| Q7 Single-pass reversible sources | Already exist (Julia `EachLine`, Rust double-ended iterators) | usage data on demand |
| Q8, Q9 Ordered positions; node containers only iterable | Swift and rs-stl chose ordered positions for the same reason; Swift keeps `Dictionary`, `Set`, `String` as collections | usage data on position use and node sources (core) |
| Q10 Fused read and advance | Java `Spliterator`, Rust `try_fold`, C++ `cache_latest` all answer the cost of separation | code-generation experiment |
| Q12 Swap-only `permutable` | Precedents in rs-stl, Hylo, swift-collections, D | usage data |
| Q14, Q15 Isomorphic to Rust; immovable contexts | Inter-expressible by argument; differ in loop placement and movability | little or none |

Four usage questions cannot be answered from labels at all: repeated `begin` evaluation,
out-of-range offsets, caches shared across threads, mixing library models
(`main-study/preregistration.md` sections 4, 11).

## 5. Questions 1 and 2: what the pilot shows (exploratory only)

From pilot sample B: two random 50-line regions per eligible repository, labelled in full; 32 to
37 eligible repositories and 39 to 189 traversal sites per language; codebook version 1; pilot
repositories are excluded from the main study (`main-study/pilot-estimates.md` section 1).

**Share of traversal sites needing more than one forward pass** (the main study's primary outcome;
95% intervals; `main-study/pilot-estimates.md` section 2):

| Language | Sites (repositories with one) | Per repository | Per line of code | Pooled per site |
|---|---|---|---|---|
| C++ | 39 (16 of 37) | 0.66 [0.18, 1.00] | 0.33 [0.00, 0.75] | 0.42 [0.08, 0.76] |
| Rust | 67 (20 of 32) | 0.24 [0.03, 0.46] | 0.10 [0.00, 0.29] | 0.17 [0.00, 0.44] |
| Swift | 41 (17 of 37) | 0.36 [0.00, 0.87] | 0.19 [0.00, 0.39] | 0.16 [0.00, 0.37] |
| Julia | 189 (28 of 34) | 0.35 [0.10, 0.61] | 0.40 [0.04, 0.76] | 0.32 [0.00, 0.67] |

Per-repository figures are higher in C++ and Swift because a few small, heavily weighted
host-level repositories contribute two or three sites each; per-dependents cells rest on 1 to 8
repositories and are unreadable. Needed class pooled per site (section 3): single 0.58 (C++),
0.83 (Rust), 0.84 (Swift), 0.68 (Julia); multipass 0.19, 0.17, 0.16, 0.17, almost all of it
re-traversal of the same value in a function; random 0.23 in C++ and 0.12 in Julia, none in the
Rust and Swift samples; bidirectional only 3 C++ and 4 Julia sites. Where the source class is
known, it provides more than is needed at 0.77 (C++, thin), 1.00, 0.93 and 0.83 of traversal
sites; random access provided but only sequential needed at 0.71, 0.96, 0.81 and 0.60 (section 7).
In C++ and Julia 0.73 and 0.68 of index loops need only a forward pass, from 15 loops each, too
few to size (section 5).

**Which structures are traversed** (question 1; pooled per site; section 6):

| Source class | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| growable contiguous array (`vector`, `Vec`, `Array`) | 0.25 | 0.72 | 0.80 | 0.09 |
| fixed array | 0.37 | 0.01 | – | 0.02 |
| string | 0.30 | 0.00 | 0.11 | 0.12 |
| slice or view | – | 0.22 | – | 0.01 |
| integer range | – | – | 0.01 | 0.15 |
| multidimensional array | 0.00 | – | – | 0.09 |
| hash map | 0.06 | 0.04 | – | 0.02 |
| unknown | 0.02 | 0.01 | – | 0.47 |

Julia's unknown share reflects labellers declining to guess untyped receivers, as instructed.
Access sites are 43% to 78% of all labelled sites (C++ 137 of 176, Rust 50 of 117, Swift 42 of 83,
Julia 164 of 353), mostly size queries and constant-index accesses (section 4); escaping sites
are 0% to 2.6% of traversal sites; test code holds 12% to 33% (section 8).

**What the pilot cannot support** (section 8): any language difference, any per-dependents figure,
the rare classes in Rust and Swift, index-loop shares, node-based and hash sources, and every
covariate slice (ecosystem, organisation type, age). A model-assisted variant came out higher in
seven of eight cells, so the main study keeps the design-based estimator primary (section 2).

## 6. Methodology results (pilot, exploratory)

### 6.1 Labeller agreement

814 doubly labelled tasks: 543 proxy-detected sites (sample A) and 271 random regions (sample B)
(D-015; `pilot/analysis/README.md`, data status and pooled section):

| Measure | C++ | Rust | Swift | Julia | Pooled [95% interval] |
|---|---|---|---|---|---|
| site versus no site (A) | 0.980 | 0.961 | 0.986 | 0.977 | 0.976 [0.963, 0.989], kappa 0.938 |
| identical site sets in regions, Dice (B) | 0.882 | 0.974 | 0.982 | 0.939 | 0.935 [0.901, 0.964] |
| needed class (A, both labelled) | 0.955 | | | | 0.944 [0.921, 0.966], kappa 0.92 |
| all nine axes equal (A) | 0.902 | | | | 0.889 [0.855, 0.918] |

Blank cells are in the file's language sections. Of 167 adjudicated disagreements, 58 were
codebook gaps, 66 labeller errors, 28 judgement calls, 9 codebook contradictions and 6 format
problems (D-017). The sixteen labelling runs shared a scratch folder; the audit found no run that
read the other labeller's output, but four Rust labels share a wrong anchor column traced to a
shared helper script (`pilot/labels/pilot-sites/independence-audit.md`; D-016).

### 6.2 Analyzer accuracy against labels

Pooled with each language weighted equally, against ADJ (`pilot/analysis/README.md`, pooled).
Precision is measured on sites that P1 also detects; recall on all labelled sites in random
regions; "class" and "axes" are shares of matched sites with the right needed class and with all
six core axes right. Site-weighted, then repository-weighted:

| Level | Precision | Recall | Class right | Axes right |
|---|---|---|---|---|
| P0 | 0.623 [0.387, 0.829]; 0.675 | 0.781 [0.670, 0.874]; 0.708 | 0.439; 0.522 | 0.362; 0.414 |
| P1 | 0.618 [0.393, 0.814]; 0.655 | 0.807 [0.690, 0.909]; 0.752 | 0.640; 0.719 | 0.552; 0.548 |
| P2 | 0.629 [0.402, 0.829]; 0.672 | 0.807 [0.690, 0.909]; 0.752 | 0.606; 0.683 | 0.553; 0.548 |
| P3 | 0.649 [0.386, 0.876]; 0.666 | 0.808 [0.674, 0.922]; 0.819 | 0.626; 0.643 | 0.569; 0.561 |
| F (built only) | 0.599 [0.353, 0.886]; 0.772 | 0.574 [0.245, 0.918]; 0.595 | 0.442; 0.545 | 0.390; 0.486 |

P1 by language (ADJ, site-weighted; language sections of the same file): C++ precision 0.905,
recall 0.836, class 0.882; Rust 0.195 (repository-weighted 0.515), 0.718, 0.359; Swift 0.877
(repository-weighted 0.523), 0.834, 0.711; Julia 0.495, 0.842, 0.609. In Rust one repository
carries 62% of the site weight and three false detections 69% of the precision weight (D-018).
By build status, the only clear difference was P0's needed-class error in C++ (p = 0.008) and
Julia (p = 0.018) (differential-error tables).

**Full level.** Under a fixed generic build procedure without manual fixes (D-012), F built 3 of
19 C++, 9 of 16 Rust, 11 of 18 Swift and 11 of 18 Julia repositories (D-017). Where it built, P1
found 0.994 to 1.000 of F's sites; P1's precision against F was 0.270 (C++), 0.863, 0.926 and 0.972
on primary-scope code, the C++ figure reflecting that F sees only files its compile database
reaches ("Proxy versus full" sections; `pilot/analysis/error-analysis/cpp.md`).

### 6.3 Root causes (`pilot/analysis/error-analysis/<language>.md`)

Each disagreement on which both labellers agreed was traced to one cause. Shares at P2:

| Language | Cases | Analyzer defects | Codebook | Information P2 lacks | Label errors |
|---|---|---|---|---|---|
| C++ | 158 | 49% | 27% | 24% | 0% |
| Rust | 111 | 53% | 20% | 23% | 5% |
| Swift | 106 | 62% | 10% | 27% | 0% |
| Julia | 136 | 71% | 15% | 15% | 0% |

Typical defects: missing library table rows (C++ `std::next`, `std::prev`, Qt containers), a
codebook rule that told analyzers and labellers to treat unconfirmed name collisions differently
(17 of 29 C++ false detections), and engine rules for constant indices and re-traversal. In C++
76% of P2 cases would not be fixed by more type information. Misses cluster: two C++ regions hold
34 of 51 misses, one Julia block 22 of 46.

### 6.4 What changed for the main study

Estimates come from labels; analyzers only stratify the sample and feed a model-assisted
estimator reported alongside, so their error cannot bias the estimates (D-018). The labelled unit
is a region with a known inclusion probability, drawn in proxy-defined strata (R: predicted
multipass or bidirectional site; T: other predicted traversal; Q: the rest), because proxies miss
20% to 40% of sites (D-019). Traversal sites are the primary population, since constant-index
accesses are 10% to 39% of access sites and about 90% of Julia's weighted bidirectional class was
`x[end]` (D-020). Candidates whose receiver cannot be shown to be a sequence are "undetermined"
and reported as a bound (D-021). The full level becomes a comparison arm (D-022). Codebook,
engine and front ends were repaired once and frozen; post-repair accuracy on pilot labels counts
as in-sample only (D-023). Each region is labelled once, a random quarter twice, by fresh,
isolated labellers audited per batch (D-024, D-029).

## 7. Main-study design (planned and pre-registered)

**Population and frames.** Per language, public repositories eligible under fixed rules, reached
through frames made disjoint by priority: registries (crates.io, Swift Package Index, Julia
General, Conan Center and vcpkg), C++ catalogues (Spack, Arduino, ROS 2), application lists, and
a 2022 host-level snapshot (H1). Strata are frame domain times popularity tier plus the take-all
stratum. Repositories created after mid-2022 outside registries proved too costly to sample except
in C++, so they are outside the primary population everywhere; the C++ sample of them and two
C++ check strata (language unknown; labelled as C) are labelled separately and used only in
sensitivity analyses (D-027, D-028; `main-study/sampling-plan.md` section 4.1).

**Sample and weights** (`main-study/preregistration.md` section 0.2; `main-study/units-final.md`):

| | C++ | Rust | Swift | Julia |
|---|---|---|---|---|
| Eligible repositories, primary population (plan) | 227 (227) | 194 (196) | 213 (214) | 158 (163) |
| of which take-all | 33 | 28 | 30 | 25 |
| Full-level comparison arm | 120 | 101 | 112 | 84 |
| Weight range | 1.00 to 2216.97 | 1.00 to 1593.50 | 1.00 to 454.68 | 1.00 to 165.40 |
| Kish design effect of the weights, with take-all | 1.57 | 1.45 | 1.34 | 1.51 |
| Size-capped (eligible, not analysed) | 9 | 1 | 1 | 2 |

The 823 eligible repositories of `main-study/units-final.csv` are these 792 plus 31 C++
supplementary and check units. Allocation is proportional to stratum size to the power 0.75, at
least 5 per stratum; weights are inverse inclusion probabilities adjusted for ineligible units
(D-025). Three regions per repository, one per proxy stratum; about 2,400 regions and 3,000 tasks.

**Primary outcome** (section 3): per language, the share of traversal sites in source code (not
test, example or benchmark code) whose needed class is above single, weighted per repository.
Other confirmatory estimands: the needed-class distribution, each core axis, index loops on
random-access sources needing only a forward pass, the source-structure distribution, and needed
capability on node-based and hash sources. All are estimates with 95% intervals, no hypothesis
tests, languages never pooled. Other weightings, build status, test code and the "undetermined"
bound are reported beside them; covariate slices are exploratory with false-discovery control
(sections 7.3 to 7.7).

**Expected precision** (`main-study/sampling-plan.md` section 3): half-width 0.073 in every
language under conservative planning values, 0.038 to 0.069 under the pilot's variances; about 0.12
for index loops; 0.16 to 0.42 for per-line and per-dependents weightings. A target of 0.05 would
need about 5,900 tasks; one extension is allowed if the realised half-width exceeds 0.07 (D-025).

**State and next steps.** The pre-registration was frozen before any region was drawn
(section 0, D-029). For Rust, Swift and Julia the regions are drawn and batched: 582, 639 and 474
regions, 728, 799 and 593 tasks in 43 batches (`main-study/labels/_manifests/<language>/draw.json`);
the first nine batches are being labelled. The C++ syntax-level engine run is finishing, and its
region draw follows. In parallel: the full-level arm in all four languages, processed in a fixed
random order under a time budget (deviation DV-1); the analysis code, written and tested on
synthetic data before any label is read; covariate collection (domain, organisation type, age,
build system, key dependencies, expert involvement). A labeller-model trial was added at the
owner's request (DV-2, `main-study/model-trial/protocol.md`): a smaller model labels 50 doubled
regions per language, scored against the adjudicated reference with a decision rule fixed in
advance; its labels enter no estimate. Then: adjudication of the doubled quarter, an interim check
after 40% of regions that counts only sites per region, and the analysis as registered.

## 8. Limits and open debts

- **Labellers are automated agents** of one model family, the same as the codebook author's.
  Agreement figures are upper bounds and cannot reveal correlated errors. A human spot-check has
  been owed since D-002 and is not done (D-011, D-024; preregistration section 11).
- **Open source is not industry.** Closed code is out of reach; company-owned public repositories
  are a weak proxy, reported as a covariate slice.
- **The host-level frame is a 2022 snapshot** that seems to hold only starred repositories (bias
  register B33, B34, `sampling/design.md`). Recent and unstarred repositories, most C++
  repositories by count, are outside the primary population (D-027); C++ and Swift per-repository
  estimates are dominated by host-level repositories.
- **Size-capped repositories** (13 above 300 MB) are eligible non-respondents; per-line estimates
  miss them. Eight large C++ repositories hit the time limit and are only partly analysed
  (preregistration section 0.5).
- **Pilot estimates are not findings**: small samples, codebook version 1, intervals 0.4 to 0.9
  wide (`main-study/pilot-estimates.md`).
- **Static sites are not execution frequency.** Need is judged within one function (D-003);
  escaping sites give lower bounds.
- **The Flux discussion was read through a summarising fetch only**, four collapsed replies unread;
  whether its iterable is "isomorphic" to Rust's stays open (`survey/verification.md` C11, d).
- **Refuted survey claims** R1 to R4 are flagged by errata blocks at the top of `cpp.md`, `rust.md`,
  `swift.md` and `shallow.md`; the report bodies were not edited, and the casebook was not
  updated (section 9).
- **Analyzer issues filed after the freeze stay open**; they touch accuracy figures and stratum
  efficiency, not the label-based estimates.
- **Freeze order**: promised before the unit draw, done after the draw and walks but before any
  region draw or label (D-029).
- **Survey gaps**: no D compiler (D statements from reading source); the Flux 1.0 model is on no
  branch and was not built (`casebook/README.md`, "Not done").

## 9. Where the documents disagree

- `casebook/README.md` (disagreement 1) calls cache loss on copy "the standard's specification";
  `survey/verification.md` R1 refutes this. This report follows R1.
- `casebook/README.md` (disagreement 5) says mutation through a filter cannot recur within one Rust
  pipeline; R2 reproduced it with `Cell` elements and a cloned filter, and rust.md's erratum
  accepts R2. This report follows R2 (the casebook holds for `iter_mut()` pipelines only).
- Planned sizes differ: D-025 (227/196/214/163, Swift take-all 31), preregistration section 6
  (227/194/214/159), section 0.2 (realised 227/194/213/158, Swift take-all 30). Section 0.2 is used.
- Preregistration section 0.3 cites `main-study/in-sample-repair-check.md`, which is still being
  produced; no post-repair accuracy is reported here.
- D-017's "precision about 0.62 to 0.75" is the pooled figure; per language P1 precision ranges
  from 0.195 (Rust) to 0.905 (C++).

## 10. Where to read more

- `PLAN.md`; `reports/decisions.md` (D-001 to D-029)
- `survey/matrix.md`, `survey/glossary.md`, `survey/flux-questions.md`, `survey/verification.md`,
  `survey/usage-questions.md`; per language `survey/cpp.md`, `rust.md`, `swift.md`, `julia.md`,
  `hylo.md`, `eop.md`, `shallow.md`
- `casebook/README.md` and the seventeen case files; `prior-work/bibliography.md`,
  `prior-work/methods-lessons.md`
- `spec/schema.md`, `spec/codebook.md`, `analyzers/README.md`
- `pilot/analysis/README.md`, `pilot/analysis/error-analysis/*.md`,
  `pilot/labels/pilot-sites/independence-audit.md`
- `main-study/preregistration.md`, `sampling-plan.md`, `variance.md`, `pilot-estimates.md`,
  `region-frame.md`, `units-final.md`, `runs/*/README.md`, `deviations.md`,
  `model-trial/protocol.md`; `sampling/design.md`
