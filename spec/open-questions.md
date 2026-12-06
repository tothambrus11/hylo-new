# Open questions for the measurement spec v0

The design decisions I am least sure of, the alternatives considered, and the pilot
evidence that would settle each. Ordered by how much I expect them to move the headline
distributions. "J<n>" refers to the judgement list in `codebook.md` §7; "S<n>" to the
spec-versus-survey table in `survey/verification.md`, whose resolution is in §2 below.

## 1. Design questions

| Id | Decision taken | Alternatives | Why unsure | Pilot evidence that settles it |
|---|---|---|---|---|
| Q1 | **Resources in `required`**: worst-case asymptotic time plus asymptotic auxiliary memory (excluding output storage, which may serve as workspace); element moves and cache behaviour do not count (codebook R-REQ-0). | (a) time only: then every read-only site needs only a single pass (buffer everything) and `reverse_step` almost vanishes; (b) total memory including output; (c) expected rather than worst-case time (changes `R-RW-11` and the insertion-sort record); (d) count element moves (EoP Table 10.1) | EoP shows that the choice of resource decides the weakest concept (`survey/eop.md`, "What this means…" items 1–2). Worst case makes `R-RW-11` generous (nested loops restart) | Recompute `required` under (a)–(c) on the pilot labels and report how many sites change class; if fewer than ~5% move, the choice is immaterial; if many, report all variants side by side |
| Q2 | Three vectors per source: `required` (headline), `used` (as written / library implementation), `required_min` (possible at all) | only `required`; or `required` plus the EoP minimum per operation | Labeller burden; `used` for library calls depends on implementations a labeller cannot see | Inter-rater agreement per vector; time per labelled site. Drop `used` for library calls if agreement is poor |
| Q3 | In-place unstable sort requires `Δ{multi, reverse_step, random, exact}` (conventional introsort, O(n log n) worst case, O(log n) memory); buffer-based sorts require `Δ{multi, finite, assign}` (EoP `sort_n_with_buffer`) (J7) | `multi` forward for all sorts | I know of no forward-iterator unstable sort meeting both bounds; not proved impossible | Literature check, not pilot data; until settled, report sort sites separately |
| Q4 | Library memory choices make records differ by language (Swift and Julia default sorts are stable with a buffer; C++ and Rust unstable sorts are in place; codebook §8) | define `required` from the neutral operation only, ignoring the library's algorithm | Cross-language comparisons then partly measure library design, not code | Share of sort sites per language; sensitivity analysis with the neutral-operation variant |
| Q5 | `R-ACC-1`: a jump requires `random` only if the provided source has O(1) jumps; on a sequential source (Swift `String.index(offsetBy:)`) `required` stays `sequential`, so `required` ≤ `provided` for jumps | the "intent" reading: a subscript or offset always requires `random` (then Swift `String` sites show unmet requirements, which is the known pain point) | Both are defensible; the first makes `required` depend on provided type information, which labellers may lack (`R-ACC-CONV` is the fallback) | Count jump sites on sequential sources; if common, report both readings |
| Q6 | `passes` has three values: `single` < `restartable` < `multi` (S3); retraversal and restarts need only `restartable` | two values (draft v0) | Static analyzers cannot see the difference between a restartable and a copyable source in Julia and in most Rust code (basis `assumption`) | Share of sites whose requirement is exactly `restartable`; if tiny, merge back |
| Q7 | `direction` has four values: `forward` < `reverse_only` < `double_ended` < `reverse_step` (S1, mandatory) | three values (draft v0) | Whether `double_ended` sites (converging two-pointer, in-place reverse) are common enough to matter | Count sites requiring `double_ended` vs `reverse_only` vs `reverse_step`; Flux's question whether `bidirectional` pulls its weight once `reverse_iterable` exists is exactly this distribution |
| Q8 | `position: ordered` means a traversal-consistent order; a default order is recorded as `equality` plus a note (S2) | a fourth value `default_ordered` | Default orders (sets of positions, Stepanov's Notes p.28) may be rare in practice | Count sites that sort or key positions without comparing them to traversal order |
| Q9 | Loops are `sequenced` unless the body is on a closed list of order-insensitive updates; floating point counts as order-sensitive (J1); `find` on a hash map is `sequenced` (J11) | treat floating-point reductions as order-insensitive (programmer intent) | `order` will be dominated by this convention | Agreement on `order` per class; share of float reductions; report `order` with and without float reductions |
| Q10 | Scope rule (PLAN D5): requirement judged in the enclosing function; escaping lazy values, iterators, views and positions set `escapes` and make `required` a lower bound; passing the container itself to another function does not | follow one level of calls inside the repository | Escaping pipelines may be where multipass and reverse needs hide (Flux's filter question) | Share of escaping sites; on a subsample, follow callees by hand and measure how often the lower bound is raised |
| Q11 | Unit decisions: size queries and single positional accesses are sites; keyed lookups, whole-container copies, container operators (`==`), non-dotted array arithmetic and doc-tests are not; string operations are sites with `text_op` | exclude size queries (they will be the most frequent `access` sites); include keyed lookups as their own family | The site count, and every per-site share, depends on these | Report shares with and without `access` sites and `text_op` sites; check how often excluded constructs appear in the pilot (a count of keyed lookups by a P1 proxy suffices) |
| Q12 | `R-PAR`: parallel sites require `Δ{multi, random, exact}` (span as the time resource) (J10) | the operation's sequential requirement plus `multi` only (C++ parallel algorithms accept forward iterators; EoP `reduce_balanced` is single pass) | A convention, not derived | Parallel sites are probably rare; report them separately |
| Q13 | `R-DISJ`: incomparable alternatives resolved by fewest axes above baseline, then lower `direction` | record both alternatives as a list | Arbitrary; affects `drop_last` with variable k, in-place partition, `back` | Count affected sites; if non-trivial, add a `required_alternatives` field in v1 |
| Q14 | Element: `transient` is provided-only; Hylo projections are not represented (S6; Q-ELEM) | an axis value `projection` | Hylo is outside the four analysed languages; Swift `borrow` accessors (SE-0507) may bring projections into Swift code | Revisit if Swift code using `borrowing`/`Span` appears in the pilot sample |
| Q15 | Splittability, segmentation, const-iterability, size hints, distinctness and complexity departures are `provided_traits`, not axes (S4, S7–S10) | promote some to axes with a required side (e.g. `splittable` for parallel sites) | None changes what a sequential site needs, but `costs` changes the time computation of R-REQ-0 | Frequency of sites over sources with `costs ≠ []` that traverse twice; if they matter, `costs` must be decided at P2 and by labellers |
| Q16 | Retraversal groups include sites in different branches (J13) | only sites on one control-flow path | Overstates `restartable` | Count branch-only groups in the pilot |
| Q17 | Julia methods with untyped or abstract arguments are generic definitions, counted once per definition, with instantiations from inference/tracing | treat Julia methods as concrete when only one concrete type reaches them | Most Julia sites will be "generic", making Julia's `provided` mostly `unknown` at the definition | Share of Julia sites with exactly one observed instantiation; report Julia by definition and by instantiation |
| Q18 | Macro bodies defined in the repository: one record per definition; macros from dependencies: none | one record per expansion | Rust and Julia code generated by macros could hide many loops | Count macro-body sites and expansions per definition in the pilot |
| Q19 | Canonicalisation rules (R-CANON-0…15) that need local data flow (copy-then-sort fusion, lazy bindings, self-zip) | purely syntactic stage lists | P0/P1 proxies cannot apply the data-flow rules; their errors will concentrate there | Proxy error rates on the canonicalised idioms of the corpus (I13, I33, I39, I42, I63, I66, I73) |
| Q20 | Anchor columns in UTF-8 bytes; anchor token = last data-flow stage, loop keyword, opening bracket, broadcast dot | first stage; statement start | Near-match rate between tools | The near-match diagnostic of schema §2.3 on the pilot; a rate above ~2% means anchors need redefinition |
| Q21 | Conformance comparator ignores `form` of non-terminal stages and compares sources as a multiset; idioms without a prescribed construct compare only `kind_family` (or nothing) | stricter comparison | Lenient comparison may hide analyzer differences | Run the four analyzers on the corpus and inspect disagreements the comparator ignored |

## 2. Resolution of the seventeen spec-versus-survey mismatches (`survey/verification.md`)

| # | Resolution |
|---|---|
| S1 | **Changed.** `direction` now separates `reverse_only` (Julia `Iterators.reverse`, Flux `reverse_iterable`), `double_ended` (Rust `DoubleEndedIterator`, D bidirectional ranges) and `reverse_step` (C++, Swift, EoP, rs-stl), ordered `forward < reverse_only < double_ended < reverse_step` (schema §4.1); codebook R-DIR, R-RW-5/6, R-OP and every expected record updated (in-place reverse and the converging two-pointer require `double_ended`; reverse loops, `back`, `pop` and reversing a zip require `reverse_only`). |
| S2 | **Changed.** `position: ordered` is defined as a traversal-consistent order; a default order counts as `equality` with a note (schema §4.1). Whether a separate value is needed is Q8. |
| S3 | **Changed.** `passes` gained `restartable` between `single` and `multi` (schema §4.1, codebook R-PASS-2, R-RW-11); retraversal, `cycle`, `product` and `multi_use` now require `restartable`. |
| S4 | **Changed.** `provided_traits.costs` records `linear_first`, `cached_first`, `linear_end`, `departure`; R-REQ-0 computes time with these costs (schema §4.2). |
| S5 | **Changed.** Lazy stages carry `evaluation: recompute | memoize` (schema §3.1, §4.2). |
| S6 | **Partly changed.** `element` gained `transient` (provided only; codebook R-ELEM-2 says when it satisfies `value`). Projections are kept out of v0 (Q14). |
| S7 | **Changed.** `provided_traits.splittable: none | unbalanced | balanced`. Kept off the axes (Q15). |
| S8 | **Changed.** `provided_traits.segmented` and `provided_traits.const_iterable`. |
| S9 | **Changed.** `provided_traits.size_hint`; schema §4.1 notes that Rust `ExactSizeIterator` may lie and maps it to `exact` with basis `doc`. A size estimate is never required. |
| S10 | **Changed.** `sorted_unique` removed from `order`; distinctness is `provided_traits.distinct`, so hash sets (distinct, unordered) are representable. |
| S11 | **Changed.** The `filter_view` row now states both the C++20/23 rule and the current draft's P3725R3 note. |
| S12 | **Kept, with evidence.** `Range<i32>` keeps `access: random`; I verified that `Range::nth` is O(1) by implementation (`Step::forward_checked`, `core/src/iter/range.rs:832-842, 1007` at rustc 1.97.0), while no complexity is documented, so the row now says `provided_basis.access = assumption`. |
| S13 | **Changed.** `String.UTF8View` size is `finite` (documented O(n) contract), with the O(1) native implementation noted. |
| S14 | **Changed.** The EoP paragraph now names D bidirectional ranges (double-ended consumption), rs-stl `ReorderableCollection`, Hylo `swap_at`, D `hasSwappableElements`, swift-collections `PermutableContainer` (swap-only), and D infinite random-access ranges (close to `IndexedIterator`). |
| S15 | **Changed.** Schema §7.2 and codebook R-PROV-2 note the interior-mutability exception (rule tag `R-PROV-2-INTERIOR`). |
| S16 | **Kept.** `StrideTo`/`StrideThrough` stay non-`Collection` (refuted survey claim R3). With the new `passes` value they are `restartable` by implementation (basis `assumption`), not `multi`. |
| S17 | **Kept.** `stability` stays an axis with `provided_basis: doc` always (schema §4.1 now says so). |

Refuted survey claims (verification.md §0): no mapping table relies on R1 (the
`cached_first` trait says copy behaviour of C++ complexity caches is unspecified), R2 (the
Rust `Clone` exception is recorded), R3 (Swift strides are `Sequence` only) or R4 (LINQ is
not in the tables).

## 3. What the conformance corpus could not settle

- Expected records were written by me from the codebook; no second labeller has derived
  them independently. The first inter-rater exercise should be the corpus itself.
- Swift and Julia files were compile-checked (Swift: typecheck only; Julia: every idiom
  executed once), but no analyzer exists yet, so the records' derivability has been
  checked only by me and by the mechanical checks in `conformance/tools/gen_expected.py`.
