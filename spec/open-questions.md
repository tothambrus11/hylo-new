# Open questions for the measurement spec (v2)

Updated for v2 (`CHANGELOG.md` "Version 2", frozen for the main study). Q1–Q21 are from v0,
Q22–Q27 from v1; their v2 status is in the paragraph after the table. Q28–Q40 are new in v2.
Each question names the main-study evidence that settles it; because v2 is frozen (D-023),
answers change the analysis (sensitivity variants, separate reporting), not the rules, until a
later version.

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
| Q22 | **Order axis (v1 O1–O7)**: positional element-wise outputs are order-free for all inputs (O2, J23); selection by count or from an end is `sequenced` even before an order-free terminal (O5, J24); access sites are `none` (O3, J22) | (a) a pure "visit order" notion (then `find`, `collect` would be order-free); (b) a pure "permutation of the source" notion (then positional maps, W14 v0, would be `sequenced`) | The blind labellers recorded `none` for I31/I66/I103 against the literal rule; agreement on `order` is the field most likely to stay low | Per-class agreement on `order` in the pilot, split by O-step; if O5 cases stay below ~0.8 agreement, report `order` with and without them |
| Q23 | **`required_min` derivation (M1–M6)** with "semantic" versus "algorithmic" `exact` (J26) | keep the R-OP column as an independent authority (v0 engine) | Classification of a size need is the one non-syntactic step | Agreement on `required_min.size` in the pilot |
| Q24 | Recursion idioms (`fold` for head ⊕ recursion) | `idiom` null for every recursion | Both labellers wrote `null` for I77 in v0, the engine and the expected record `fold` | Recursion sites are rare; check agreement once in the pilot |
| Q25 | Inline generic lambdas take the stage's element class (J25) | apply R-CTX-GENERIC literally (class `unknown`, as both labellers did) | A labeller must know what the stage yields | Frequency of generic lambdas as stage arguments in C++ pilot repositories |
| Q26 | Size-derived loop bounds that reach the end are end detection (R-LOOP-4, J27) | any bound other than the size makes a prefix (engine's v0 literal reading) | Requires reading arithmetic | Count of size-derived bounds in the pilot and agreement on `early_exit` for them |
| Q27 | Language differences that come from the code, not the library (Julia I94 untyped accumulator; Rust/Julia `pop` returns the element) | normalise them away in the expected records | Cross-language comparisons will show them | Report them separately in cross-language tables |
| Q28 | **Site status (R-STATUS, D-021)**: a candidate whose receiver cannot be shown to be a sequence from the repository, the standard libraries and the tables is `undetermined`, for labellers and analyzers alike | (a) let labellers use general knowledge of third-party libraries (v1 labellers' practice for Qt, ROS); (b) keep v1's asymmetry | Under (a) labeller agreement on classes falls (C++ adjudication: 7 Qt items split by labeller habit) and analyzers cannot match; the cost of v2 is a share of candidates outside the point estimate | Share of `undetermined` per language and basis in the main study's labels; if any language exceeds ~10% of candidates, extend the third-party tables before analysis and report the bound (D-021) |
| Q29 | **Tables as the only source of third-party knowledge** (R-PROV-6) | per-repository manual type notes | The tables' coverage decides the `undetermined` share and the class `unknown` share | Counts of `external_type`/`external_value` by library name; add rows for the most frequent before the confirmatory analysis (a table change, not a rule change) |
| Q30 | **Creation-length test is syntactic** (R-LOOP-4.2: same token sequence, integer literals folded, no algebra) | allow simple algebra (`n+1-1`, `2*k` vs `k*2`) or data-flow equality | Algebraic equality is undecidable in general; a syntactic test is the only one two readers apply identically | Share of `early_exit: count` loops whose bound equals the length by simple algebra but not by spelling, on a labelled subsample; if above ~5% of loops, report a sensitivity variant |
| Q31 | **Access classes (R-ACCESS, D-020)** with record-like fixed containers (tuples, `size(x)` results, 2×2 matrices) kept in `const_index` and marked by `structure.extent` | exclude fixed containers of extent ≤ 4 used only at constant indices | The Julia pilot found ~7% of sites to be such records; whether they belong in the access report at all is a reporting choice | Distribution of `extent` among `const_index` sites; report the access family with and without extent ≤ 4 |
| Q32 | **Order principle: positional vs enumerative** (J23b): Julia `f.(v)` is `none`, `map(f, v)` is `sequenced` | record both as `sequenced` when they produce a new container | Same values, different records; follows the library definitions | Agreement on `order` for Julia broadcasts and maps in the double-labelled quarter; share of Julia `order` decided by this split |
| Q33 | **Assertion failures are not exits** (J31) | treat any element-dependent abort as `data` | Test-heavy repositories (Rust, Julia test blocks) change their `size` requirement with this choice | Share of loops whose only exit is an assertion; report `size` with and without them |
| Q34 | **R-EXCL-3 boundary by class and element unit** (J33) | count every copy and conversion as `collect` | `to_vec()` excluded vs `iter().cloned().collect()` included | Count of excluded conversions found by a P1 query in the main sample; if large, report a variant that includes them |
| Q35 | **Unlisted external macros**: `undetermined` in Julia, user code in C++, Rust and Swift (J35) | the same rule in all languages | Julia DSL macros reinterpret their arguments; Rust DSL macros not in the tables are mis-recorded | Share of Julia candidates with basis `external_macro`; list Rust macros seen in arguments of recorded sites and add DSL macros to the tables |
| Q36 | **For-each element and pattern variables are loop variables** (R-UNIT-3a, J32) | only positional induction variables (v1 adjudication reading) | Moves gather subscripts from separate access sites into loop sites; site counts per family change | Number of subscripts attributed to loops through element variables; report access counts under both attributions |
| Q37 | **Retraversal as a recorded step** (R-PASS-2 P3, `retraversal_with`) | v1's unrecorded rule | Labelling time per site rises; the pilot's most frequent labeller error was the skipped step | `RETRAV-MISSED` findings per batch and labelling minutes per traversal site in the main study |
| Q38 | **R-DISJ order** access > size > axes > direction (J30) | record both alternatives | Affects `back`, variable `drop_last`, in-place partition | Count of sites whose requirement came from an R-DISJ row (they are reported separately if more than ~2%) |
| Q39 | **ISO C functions are known callees** (R-SCOPE) | every C function is unknown (strict) | Raw views passed to `memcpy`/`strlen` would otherwise escape | Share of raw-view sites with ISO C callees; the escape rate with and without them |
| Q40 | **All branches of conditional compilation are recorded** (R-CTX-COND, J34) | only the branch a default build compiles | Platform-specific code would otherwise vanish for labellers and P1 but not for P3/F | Share of sites with `context.conditional`; report the primary estimates with and without them |

**v2 status of Q1–Q27.** Decided by v2: Q11 (D-020: access sites are recorded and reported
separately by `access_class`; size queries are `size_query`; keyed lookups stay out), Q26
(R-LOOP-4.2 settles bounds tied to the creation length; the residue is Q30). Narrowed: Q17 (the
Julia clause of R-CTX-GENERIC v2 makes concretely typed parametric containers concrete; untyped
arguments stay generic), Q22 (the order principle settles split/last, back in pipelines and
broadcast windows; J24 and J23b remain), Q24 (the recursion idiom list is the full loop list),
Q10 (escapes of loops are recorded without changing their mode; the lower-bound question stays).
Unchanged and still open: Q1–Q9, Q12–Q16, Q18–Q21, Q23, Q25, Q27.


**v1 status of Q1–Q21.** Unchanged and still open: Q1, Q3, Q4, Q5, Q6, Q7, Q8, Q10, Q11,
Q13, Q14, Q15, Q16, Q17, Q18, Q20. Q2: `required_min` is now fully derived (Q23); `used`
for library calls remains the weakest field. Q9: superseded by Q22 (order rewritten as
O1–O7). Q12: R-PAR now applies to sinks too (A14); still a convention. Q19: the blind
labellers applied the data-flow canonicalisations (I13, I42, I63, I73) without
disagreement, so the risk is confined to P0/P1. Q21: the comparator's interpretations are
now written into schema §8.

## 2. Resolution of the seventeen spec-versus-survey mismatches (`survey/verification.md`, v0)

| # | Resolution |
|---|---|
| S1 | **Changed.** `direction` separates `reverse_only` (Julia `Iterators.reverse`, Flux `reverse_iterable`), `double_ended` (Rust `DoubleEndedIterator`, D bidirectional ranges) and `reverse_step` (C++, Swift, EoP, rs-stl), ordered `forward < reverse_only < double_ended < reverse_step` (schema §4.1); codebook R-DIR, R-RW-5/6, R-OP and the expected records follow. |
| S2 | **Changed.** `position: ordered` is a traversal-consistent order; a default order counts as `equality` with a note (Q8). |
| S3 | **Changed.** `passes` gained `restartable` between `single` and `multi`. |
| S4 | **Changed.** `provided_traits.costs` (`linear_first`, `cached_first`, `linear_end`, `departure`); R-REQ-0 uses these costs. |
| S5 | **Changed.** Lazy stages carry `evaluation: recompute | memoize`. |
| S6 | **Partly changed.** `element` gained `transient` (provided only, `R-ELEM-2`); projections deferred (Q14). |
| S7 | **Changed.** `provided_traits.splittable`. |
| S8 | **Changed.** `provided_traits.segmented`, `provided_traits.const_iterable`. |
| S9 | **Changed.** `provided_traits.size_hint`; Rust `ExactSizeIterator` maps to `exact` with basis `doc`. |
| S10 | **Changed.** `sorted_unique` removed; distinctness is `provided_traits.distinct`. |
| S11 | **Changed.** The `filter_view` row states the C++20/23 rule and the draft's P3725R3 note. |
| S12 | **Kept, with evidence.** `Range<i32>` access `random`: `Range::nth` is O(1) by implementation (`core/src/iter/range.rs:832-842, 1007`, rustc 1.97.0), undocumented, so basis `assumption`. |
| S13 | **Changed.** `String.UTF8View` size `finite` (documented contract). |
| S14 | **Changed.** EoP paragraph names D, rs-stl, Hylo and swift-collections precedents. |
| S15 | **Changed.** Interior-mutability exception for `Clone` multipass (`R-PROV-2-INTERIOR`). |
| S16 | **Kept.** Swift strides are `Sequence` only; `restartable` by implementation. |
| S17 | **Kept.** `stability` is an axis with `provided_basis: doc` always. |

No mapping table relies on a refuted survey claim (verification.md §0, R1–R4).

## 3. What the conformance corpus could not settle (v2)

- The v2 idioms (I111–I180) were written and checked by one author; no blind labeller has
  labelled them yet. The double-labelled quarter of the main study (D-024) and a blind labelling
  of the v2 idioms before the analyzers are re-run would give the independent check that v1's
  corpus had.
- The corpus is standard-library only, so `undetermined` with basis `external_type` cannot be
  exercised (there is no third-party library in the corpus); I157 and I158 cover the
  `tuple_homogeneity` and `generic_unconstrained` bases. An `.ino` idiom waits for the
  comparator change K-3 (its scanner does not read `.ino` files yet).

## 3a. v1 notes on the corpus

- v1 expected records have been checked by the engine (C++ and Rust, ideal facts) and by two
  blind labellers (C++ and Julia). The Swift records have no independent check yet.
- Five changed (record, language) pairs (I31 C++; I66 and I103 in C++ and Julia) follow the
  literal order rule against both labellers (J24); the pilot must measure agreement on them
  before the main study relies on O5.
