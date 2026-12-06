# Measurement spec: changelog

## Version 2 (2026-12-06) — frozen for the main study

Inputs (decision D-023): the sixteen labellers' gaps files (`pilot/labels/pilot-sites/<language>/<L1|L2>/part<1|2>/gaps.md`), the four adjudications (`pilot/analysis/adjudication/<language>/adjudication-notes.md`, `decisions.jsonl`: 167 items), the four error analyses (`pilot/analysis/error-analysis/<language>.md` and `cases.jsonl`, codebook-class cases), the engine builder's open views (`analyzers/common/codebook-issues.md` §C and §G3), `analyzers/common/docs/validation.md` §7, and decisions D-017 to D-024 (`reports/decisions.md`). Every question was settled on the definition of required capability in R-REQ-0 or, for unit and context questions, on the definitions in schema §1 and the decisions; no conflict was settled by a special case for one idiom, and no rule was chosen to agree with one labeller (where the adjudicator had chosen one labeller's reading by analogy, v2 sometimes decides the other way: listed in §3 with effect B).

### 0. Summary

- **Input items processed: 137 distinct gaps-file items** (75 reported by two or more of the sixteen labeller sessions), **167 adjudicated disagreements**, **31 codebook-class root-cause codes** of the error analyses (110 cases including P3/F repeats), **8 engine-builder views** and the **22 validation ambiguities** of `validation.md` §7.
- **Resolution of the gaps-file items:** rule changed 68, rule added 55, kept with reason 10, deferred with reason 4 (all four deferrals are procedure items for the labelling guide and task generation, not spec rules). Changed and added rules are illustrated by the worked examples W21-W30 and by conformance idioms (column "How"); the few without an idiom are listed in `catalogue.md` with the reason.
- **Effect on the 167 pilot disagreements** (adjudication decisions, §3): **92 would have been removed** (every codebook gap 58, every contradiction 9, and 25 of the 28 judgement cases now have a mechanical rule); **42 labeller errors are addressed** by a v2 rule that states the case explicitly or by a new validator check (18 of them are skipped retraversal steps that the RETRAV check catches); 33 are unchanged (24 labeller errors on rules v1 already stated, 6 anchor or format slips, 3 judgement cases that stay on the judgement list: J1, J4/J6, J20).
- **Error-analysis codebook causes:** all 31 codes now have a rule (§4); in 26 the rule agrees with the labellers (C-EXCL7 as `not_site` or `undetermined`), in 4 with the engine (C-PYAPI, C-EXCL8CURSOR, C-UNIT2SLICE, C-ASSERTEXIT), and one (CB-zero-arg-subscript) ends `undetermined`.
- **Main rule changes:** site status with three values and one rule for all (R-STATUS, §0.1, §6.2; D-021); access classes and index kinds (R-ACCESS; D-020); per-file language (R-LANG); loop bounds by creation length (R-LOOP-4); standalone and local slices (R-UNIT-2, R-UNIT-9); raw views (`position`, ISO C known callees, implicit conversions); one order principle (positional vs enumerative); retraversal as a recorded procedure with a validator-checkable trace (R-PASS-2 P1-P5); continuation of cursors (R-PASS-3a); loop variables, substitution and secondary cursors (R-UNIT-3a-i); generic context by the sequence type (R-CTX-GENERIC); classes of types not in the tables (R-PROV-6, `raw_buffer`, `float_range`, `sparse_array`); repository and unlisted third-party callees (R-EXCL-7, R-EXCL-11); escapes of loops (R-SCOPE); strings (R-SCOPE-TEXT, R-CANON-20-22); exits (R-EXIT); element mutation (R-MUT); case-insensitive roles, conditional compilation, macros.
- **Record format** (`schema.md`, `record.schema.json`): additive only. `schema_version` accepts `"2"` (and `"1"`, `"0"`); new optional site fields `site_status`, `status_basis`, `status_checked`, `low_confidence_fields`, `access_class`, `retraversal_with`, `rerun`, `continues`, `language_basis`; `language` gains `c`, `objc`, `objcpp`; `structure.extent`; `context.conditional`; consumption mode `view`; ops `trim`, `resize`; classes `raw_buffer`, `float_range`, `sparse_array`; stage `args` keys `from_end`, `lo`, `hi`, `ends`, `unordered`; a third record type `file`. Every v0 and v1 record stays schema-valid (checked on the sixteen pilot label files: 0 schema errors).
- **Conformance corpus:** 88 new idioms (I111-I207; nine numbers unused), 101 new expected lines (91 records and 10 traps), 287 new (record, language) pairs, taken from pilot cases where possible (each idiom cites its task ids); 5 existing lines (11 (record, language) pairs) changed in value (I35, I69, I75 Julia, I80 Julia, I94 Rust); 12 existing access-site lines gained only the additive `access_class`/`args.k` fields (§6). The corpus now has 198 idioms and 210 expected records.
- **Checks:** `tools/gen_expected.py` (schema validation and the codebook checks, extended for v2: 0 findings), `tools/check_markers.py` (0 errors), compile and load checks of every implementation (clang 18 C++23 and C11, rustc 1.97 lib and `--test`, swiftc 6.3.2 `-typecheck`, Julia 1.13.4 `check.jl`: 165 calls, 0 failures), `analyzers/common/validate.py` on the records synthesised from the expected file (0 errors in all four languages; warnings: the pre-existing `RES-PARTLY-UNKNOWN` and one `ESCAPE-MODE` per language for I175, which v2 makes correct: validator change V-3), and `analyzers/common/compare.py conformance` with those records: **C++ 167/167, Rust 158/158, Swift 139/139, Julia 166/166 idioms**. The validator and comparator were not edited; the v2 fields they do not yet check are listed in §8.

### 1. Changes (V01-V35) and the pilot disagreements each would have removed

Columns A and B count adjudicated disagreements (§3): A = removed (the v2 rule decides the disputed field mechanically), B = labeller error addressed (the v2 rule states the case or a new validator check flags it). Compatibility for v1 labels is detailed in `relabel-map.md`.

| Id | Rules | Change | Reason | A | B | v1 labels |
|---|---|---|---|---|---|---|
| V01 | R-STATUS-1..5, §0.1, §6.2; schema `site_status`, `status_basis`, `status_checked` | Three site statuses with one rule for labellers and every analyzer level; type knowledge only from the repository, the standard libraries and the tables; an ordered receiver test (type first, then uses); a four-step checklist before `undetermined`; what each level reports | D-021; v1 §6 made labellers drop and analyzers keep unconfirmed receivers, the largest codebook cause of false detections (C-EXCL7: 16 C++, 7 Rust) | 4 | 4 | additive; v1 labels: `site` unless the receiver fails R-STATUS-1 (relabel) |
| V02 | R-ACCESS (§1), schema `access_class`, stage `args.k`/`from_end` | Closed access classification (`const_index`, `computed_index`, `slice`, `size_query`, `raw_view`, `structural`), decided from the canonical op and the index kind; index kind for every index read and write; when a site is in the access family | D-020; constant-index access is 10-39% of syntax-level access sites and shapes the random and bidirectional classes | 0 | 2 | additive; mechanical from v1 records (relabel-map) |
| V03 | R-LANG-1..3 (§0.3); schema `language` values, `language_basis`, `file` records | Per-file language from an extension table; `.h` decided per file; C, Objective-C/C++ and CUDA files outside the population | D-023; the pilot facts check found 140,378 LANGUAGE-EXTENSION warnings from `.c` files analysed as C++ | 0 | 0 | additive |
| V04 | R-LOOP-4 (rewritten), R-PROV-6d | A loop reaches the end when its bound is a size query (or a listed derived form), the source's creation length spelled the same way, or a lockstep partner's size; otherwise a prefix. Raw pointers are `raw_buffer` without a size | R-EXIT defines `count` as stopping after a number of elements not equal to the length; the creation-length test decides that equality mechanically; a raw pointer has no length to equal (J27) | 1 | 2 | values change for loops with creation-length bounds (relabel) |
| V05 | R-UNIT-2 (slices), R-UNIT-9, R-EXIT (access), R-OP slice rows | Slices bound to locals are their own access sites; standalone slices are access sites with `early_exit: none`; slices that feed stages keep R-CANON-7 | a slice does its work at the binding and its uses traverse a view with the base's capabilities; a standalone slice traverses nothing, so nothing can stop early (settles R-EXIT vs the slice row) | 3 | 1 | relabel for merged slice locals; mechanical for standalone slices (early_exit none) |
| V06 | R-OP raw_view, R-RESULT (v2 sentence), R-SCOPE known callees, R-ACC-3 implicit conversions, R-ANCHOR-8 | Every raw view has consumption `position`; no R-RESULT addition; ISO C functions are known callees; implicit array-to-pointer conversions are raw views | a pointer is a contiguous iterator; contiguous access already provides ordered positions (R-POS-2 analogue); the callee's use of the buffer is unknown unless it is a library function with a documented contract | 8 | 1 | mechanical (mode -> position) |
| V07 | R-ORDER principle, O2 (all broadcasts, same index), O3 (sites only, positional sources), O5 (split, trim, end selection in pipelines), O6 (unordered by contract, closed list) | Order questions decided by one principle: positional operations are order-free, enumerative ones are sequenced | R-REQ-0's order clause asks whether the result changes when the enumeration order changes; positional operations address by index, enumerative ones by rank | 4 | 0 | I80 Julia changes; split-last pipelines mechanical (sequenced) |
| V08 | R-PASS-2 P1-P5, schema `retraversal_with`, `rerun`, validator RETRAV-* | Retraversal as a recorded procedure: which sites count (traversal families, no sinks), when two expressions are the same value, a trace of the matched sites, re-run by an enclosing loop | the pilot's most frequent labeller error (18 of 66); a re-run inner traversal needs a fresh traversal per outer element or O(n) memory (R-REQ-0) | 2 | 18 | additive trace; `restartable` added for nested re-runs (relabel) |
| V09 | R-PASS-3a, R-POS-0, R-POS-3, R-UNIT-6 | A continued cursor is not a held position; integer offsets from parameters are offsets; sub-range delimiters with a held iterator are positions | a single forward pass split over two loops needs only single pass; an offset is decided by R-ACC | 1 | 0 | relabel (multi/equality dropped on continuations) |
| V10 | R-UNIT-3a-3i, sink rule | Loop variables (element, pattern, destructured, secondary cursors), substitution of single-assignment locals, element accesses only, header subscripts, comprehension variables, worklist, re-sliced and draining loops | makes 'through the loop's induction variable' one syntactic test | 6 | 2 | relabel where a subscript moves between sites |
| V11 | R-CTX-GENERIC (condition), Julia clause | Generic iff the sequence type depends on a type parameter; element-only generics are concrete; converting stages start concrete sources | `provided` describes the sequence type; an element parameter does not change it | 0 | 0 | mechanical for element-only cases (generic false, class kept) |
| V12 | R-PROV-6..8; classes `raw_buffer`, `float_range`, `sparse_array`; schema §7.4b | Class order (tables incl. third-party rows, aliases, repository types, raw pointers, unknown); projections are lazy adaptors; three classes added | no class may be guessed from outside knowledge; the new classes have provided vectors that differ from every existing class | 17 | 3 | relabel for classes guessed from library knowledge; mechanical for raw pointers |
| V13 | R-EXCL-7 (rewritten), R-EXCL-11, R-EXCL-12 | Calls resolving to repository functions are never sites; unlisted third-party calls are not sites; whole-range identity views that feed no stage are not sites | the callee's traversal is its own site (no double count); an unlisted operation has no R-OP row | 5 | 0 | relabel (wrapper calls labelled as sites removed) |
| V14 | R-SCOPE additions | Loops and recursion keep their consumption mode when they escape; multi_use keeps its mode; escaping reverse keeps finite; external macros | removes the R-SCOPE/validator conflict; R-SIZE-2 is a need of the reverse stage itself | 1 | 0 | mechanical |
| V15 | R-SCOPE-TEXT (rewritten), R-CANON-1/20/21/22, R-OP trim/replace rows | Pattern operands are sources, constant operands are not; regex; closed text_op list; concatenation, appending, text transforms, trimming | settles which string operations are sites and how without per-call judgement | 1 | 1 | relabel for concatenation sites missed in v1; mechanical text_op |
| V16 | R-EXCL-3 boundary | Conversion of a named value to the same class and element unit is excluded; decoding and conversions of pipeline results are collect | a mechanical boundary in place of 'without traversal at the site' | 0 | 0 | relabel for decoding constructors |
| V17 | R-CTX-ROLE (case-insensitive, playground), R-CTX-VENDOR, R-CTX-GEN, R-CTX-COND | Context rules that the pilot found incomplete | repository layouts in the pilot | 4 | 0 | mechanical (path rules) |
| V18 | R-CTX-MACRO (external macros, expansion-time code) | External macros by table lists; Julia unlisted macros undetermined; expansion-time code is ordinary code | macro arguments are evaluated in C++/Rust/Swift but reinterpreted by Julia DSL macros | 0 | 0 | relabel (Julia macro functions) |
| V19 | R-EXIT (element-dependent exits; assertions; eager before short-circuit) | Only exits after which the program continues normally, and only when element-dependent | R-REQ-0 excludes safety checks from observable behaviour; an abort is not a traversal outcome | 0 | 0 | mechanical (assert-only exits -> none, finite) |
| V20 | R-MUT (element storage rule) | Writes through reference elements are not mutations of the container; mutating calls by declaration | mutation capability concerns the container's storage | 3 | 0 | relabel for class/pointer elements |
| V21 | R-CANON-7 (two constant bounds, variable offset from the back, whole-range identity) | Slice forms the pilot found uncovered | settles the R-CANON-7 vs drop_last contradiction | 1 | 0 | mechanical |
| V22 | R-CANON-12 (nth(0), writes, named constants, prev(end), slabs, Julia v[1]) | End-element forms extended | D-020 classification needs every constant-index form | 2 | 0 | mechanical |
| V23 | R-CANON-14 (axes, lastindex, ncodeunits, rows/cols, size()[k], compare with zero) | Size forms extended; size compared with zero is is_empty | R-REQ-0: an emptiness test needs no count | 1 | 1 | mechanical |
| V24 | R-CANON-15 (joins, mapreduce vcat, extend on maps); schema 5.2 fold row | A join is always flatten; mapreduce(f, vcat) is flat_map; extend into a hash container is set_algebra | settles the fold/flatten contradiction of schema 5.2 | 3 | 0 | mechanical |
| V25 | R-OP rows (pop finite, resize, find with a set, trim, replace eager, merge difference, set_algebra bulk, copy order and stream sinks, flatten inner order, back by provided direction) | Rows the pilot found missing or inconsistent | each row derived from R-REQ-0 (cited in the row) | 6 | 3 | mixed: mechanical for pop finite; relabel for new rows |
| V26 | R-CANON-2/5/11/16/17/18/19/23, R-CANON-0 additions | Canonical forms for two-statement erase-remove, mapped copy-then-sort, Option flat_map, substrings, gather/scatter, findall, splats, destination slices, reshape | same algorithm, one spelling | 9 | 2 | relabel where the unit changes |
| V27 | R-UNIT-5 (three absorption cases) | Size locals absorbed into every site that uses them; last-element tests in loops; bounds-check guards | settles J21 | 1 | 0 | relabel |
| V28 | R-UNIT-10/11/12, R-ANCHOR-9 | Straight-line cursors, destructuring, conditional data flow | units the pilot met without a rule | 1 | 0 | relabel |
| V29 | R-EXCL-1/2/4/5/8/9 refinements | Key-range erase, map sizes and clear, publishers and one-element boxes, tuple homogeneity, parsing, counting for_each, index passed with the source, linear algebra in all languages | exclusions the pilot found incomplete | 4 | 0 | mixed |
| V30 | R-REC (finite with a data exit), R-IDIOM (map for sequence appends, recursion list, parallel loops) | Recursion and idiom rules completed | R-SIZE-1 applies to recursion as to loops; settles the I75 Julia idiom | 1 | 0 | mechanical |
| V31 | R-DIR-5/6, R-ACC-5/6, R-LOOP-3a, R-ZIP-REV (lockstep loops), R-SIZE-1 (infinite), R-DISJ (order), R-PASS-4a, R-PAR list | Axis rules for cases the pilot met | each derived from R-REQ-0 in the rule text | 1 | 1 | mixed |
| V32 | Record format: schema_version 2 and the additive fields | `site_status`, `status_basis`, `status_checked`, `low_confidence_fields`, `access_class`, `retraversal_with`, `rerun`, `continues`, `language` values, `language_basis`, `structure.extent`, `context.conditional`, mode `view`, ops `trim`/`resize`, three classes, `file` records | decisions D-020, D-021, D-023 and the labellers' confidence notes | 0 | 0 | additive; v0/v1 records stay valid |
| V33 | R-ELEM (sub-slices) | Borrowed sub-sequences are value | no element identity is used | 1 | 1 | relabel |
| V34 | schema 5.4 `materialize` | A new container passed on directly is materialize | settles rust adjudication item 4 | 1 | 0 | mechanical |
| V35 | R-ANCHOR-7 extension | Implicit constructions anchor on the enclosing call | a spelled token is needed for matching | 0 | 0 | mechanical |
| total | | | | 92 | 42 | |

### 2. Labellers' gaps (distinct items of the sixteen gaps files)

Sources are labeller sessions `<language>-<L1|L2>p<part>`; *n* is the number of independent sessions that reported the item (repetition across independent labellers is the strongest signal). Items reported in more than one way were merged; per-task details stay in the gaps files.

| Id | Gap | n | Sources | Resolution | Change | How |
|---|---|---|---|---|---|---|
| P01 | Sample-B tasks carry `commit: null` | 16 | all 16 | deferred | guide | Task generation, not the spec: tasks must carry the pinned commit (labelling-guide-changes item 1) |
| P02 | Confidence: guide's `conf=` header vs schema v1 field; `low=` convention | 14 | cpp-L1p1, cpp-L2p1, cpp-L2p2, rust-L1p1, rust-L1p2, rust-L2p1, rust-L2p2, swift-L1p1, swift-L1p2, swift-L2p2, julia-L1p1, julia-L1p2, julia-L2p1, julia-L2p2 | rule changed | V32 | `confidence` field only; new `low_confidence_fields`; guide updated |
| P03 | One site in two tasks (sample A anchor inside a sample B range) | 12 | cpp-L1p2, cpp-L2p2, rust-L1p1, rust-L2p1, swift-L1p1, swift-L2p1, swift-L1p2, swift-L2p2, julia-L1p1, julia-L2p1, julia-L1p2, julia-L2p2 | deferred | guide | Removed by design: D-019 regions do not overlap; guide rule for any residual overlap |
| P04 | Task anchor on a wrong line or on a non-site token | 3 | rust-L1p1, rust-L2p1, rust-L1p2 | kept | guide | Anchor rules unchanged; the guide's anchor-differs procedure stands |
| P05 | Shared scratch folder (independence) | 16 | all 16 | deferred | guide | Procedure (D-016, D-024): isolated folders; not a spec matter |
| P06 | Task skeleton says schema 0 / codebook v0 | 1 | swift-L1p1 | deferred | guide | Task generation writes schema 2 |
| P07 | Validator ESCAPE-MODE for escaping loops and multi_use sites | 8 | cpp-L1p1, cpp-L1p2, cpp-L2p2, rust-L1p2, rust-L2p1, rust-L2p2, julia-L1p1, julia-L2p1 | rule changed | V14 | R-SCOPE: loops keep `loop`, multi_use keeps `multi_use`; validator change V-3 |
| P08 | LANGUAGE-EXTENSION warning for `.ino` | 2 | cpp-L1p2, cpp-L2p2 | rule added | V03 | R-LANG-1 extension table (`.ino` is C++) |
| G01 | R-LOOP-4: bounds that are not size queries but equal the length (declared length, allocation count, VLA, constructor dimension) and raw buffers | 10 | cpp-L1p1, cpp-L2p1, cpp-L1p2, cpp-L2p2, julia-L1p1, julia-L2p1, julia-L1p2, rust-L1p2, rust-L2p2, swift-L1p1 | rule changed | V04 | R-LOOP-4.2 creation-length test; raw pointers are `raw_buffer` with no size; I111, I112, W21 |
| G02 | Raw views (`c_str`, `data`, `&v[0]`, `as_ptr`) passed to callees: escape, consumption, position | 10 | cpp-L1p1, cpp-L2p1, cpp-L1p2, cpp-L2p2, rust-L1p1, rust-L1p2, rust-L2p1, swift-L1p2, swift-L2p2, julia-L2p1 | rule changed | V06 | consumption `position` always; no R-RESULT addition; ISO C callees known; I69 changed, I117, W22 |
| G03 | R-CTX-GENERIC when only the element type is generic | 12 | cpp-L1p1, cpp-L2p1, cpp-L1p2, rust-L1p1, rust-L2p1, rust-L1p2, swift-L1p1, swift-L1p2, swift-L2p1, swift-L2p2, julia-L2p1, julia-L2p2 | rule changed | V11 | condition on the sequence type; I139, I140, W28 |
| G04 | How widely R-CTX-GENERIC reads in Julia (locals computed from untyped arguments; parametric struct fields) | 1 | julia-L2p2 | rule changed | V11 | Julia clause of R-CTX-GENERIC v2 |
| G05 | R-CTX-GEN misses "Generated by Cython" | 3 | cpp-L1p1, cpp-L1p2, cpp-L2p2 | rule changed | V17 | "Generated by <tool>"; I178 |
| G06 | R-CTX-VENDOR misses bundled copies under `contrib/` or versioned directories | 2 | cpp-L1p2, cpp-L2p2 | rule changed | V17 | `contrib`, `3rdparty`, versioned segment pattern; I179 |
| G07 | Reversed lockstep index loop: R-ZIP-REV vs W3 | 1 | cpp-L1p1 | rule added | V31 | R-ZIP-REV v2 descending lockstep loops; I173 |
| G08 | Descending loop from a variable interior start | 2 | cpp-L1p1, cpp-L2p1 | rule added | V31 | R-DIR-6; I171 |
| G09 | Modulo index `a[(i+1) % n]` | 2 | cpp-L1p1, cpp-L2p1 | rule added | V31 | R-LOOP-3a (wrap buffer, no exact); I172 |
| G10 | R-CANON-1 vs R-SCOPE-TEXT for `s.find("lit") != npos` | 2 | cpp-L1p1, cpp-L2p1 | rule changed | V15 | R-CANON-1 never turns a substring search into contains |
| G11 | Positional accesses through next/prior; length test by stepping; straight-line cursor | 2 | cpp-L1p1, cpp-L2p1 | rule added | V28 | R-UNIT-10, R-CANON-12 v2, R-ANCHOR-9; I160, I161 |
| G12 | Erase of an `equal_range` of a multimap | 2 | cpp-L1p1, cpp-L2p1 | rule changed | V29 | R-EXCL-1 v2: key-range erase is keyed; I181 |
| G13 | Constant index spelled with a macro or enumerator; literal writes to `v[0]`; `sizeof(a)-1` | 4 | cpp-L1p1, cpp-L1p2, cpp-L2p1, cpp-L2p2 | rule changed | V22 | R-CANON-12 v2 (writes, named constants stay index_*, `sizeof`); `args.k`; I151 |
| G14 | Element-field mutation of nested rows (`dp[i][j]`) | 1 | cpp-L1p1 | kept | V20 | kept: assign on the row and, by the field rule, on the outer container (stated in R-MUT v2) |
| G15 | Implicit constructor inside `emplace_back(b, e)` has no anchor token | 2 | cpp-L1p1, cpp-L2p1 | rule added | V35 | R-ANCHOR-7 extension |
| G16 | Receiver types from external libraries (Poco, Qt, ROS, crates): class and whether a site | 5 | cpp-L1p1, cpp-L1p2, cpp-L2p1, rust-L1p1, swift-L1p2 | rule changed | V01 | R-STATUS (undetermined), R-PROV-6, third-party table rows; W29 |
| G17 | Loop sites with a position result or an escaping position: consumption | 5 | cpp-L1p2, cpp-L2p1, cpp-L2p2, julia-L1p1, julia-L2p1 | rule changed | V14 | loops keep `loop`; I175, W24 |
| G18 | `resize` has no op id | 3 | cpp-L1p2, cpp-L2p2, julia-L1p2 | rule added | V25 | op `resize`, R-OP row; I137 |
| G19 | Copy into an `ostream_iterator` | 2 | cpp-L1p2, cpp-L2p2 | rule added | V25 | R-OP copy: stream sink `io`, `append`, `in_place`; I174 |
| G20 | Erase-remove written as two statements | 2 | cpp-L1p2, cpp-L2p2 | rule changed | V26 | R-CANON-2 v2; I136 |
| G21 | Escaping lazy reverse: R-SCOPE size none vs R-SIZE-2 finite | 1 | cpp-L1p2 | rule changed | V14 | R-SCOPE v2: R-SIZE-2's finite stays |
| G22 | Subscripts through locals derived from induction variables; body counters | 2 | cpp-L1p2, cpp-L2p2 | rule added | V10 | R-UNIT-3a/3b; I131, I133 |
| G23 | Loop over a helper accessor `char_at(word, i)` | 1 | cpp-L1p2 | rule changed | V29 | R-EXCL-8 v2: an index passed with the source positions it; the loop escapes |
| G24 | Second loop continuing the cursor left by the first (R-PASS-3, R-POS-1) | 2 | cpp-L1p2, cpp-L2p2 | rule added | V09 | R-PASS-3a continuation; I130, W25 |
| G25 | Inner loop over a different source re-run by the outer loop | 3 | cpp-L1p2, rust-L1p1, rust-L2p1 | rule added | V08 | R-PASS-2 P4; I129, W26 |
| G26 | Library-like calls outside std: CPython `PyList_SET_ITEM`, GLib, a project `split`, Eigen | 2 | cpp-L1p2, cpp-L2p2 | rule added | V13 | R-EXCL-7a (repository), R-EXCL-11 (unlisted third-party) |
| G27 | Kind of an append of a whole sequence (`s.append(t)`): access or call | 3 | cpp-L2p2, swift-L1p1, swift-L2p1 | rule added | V02 | R-ACCESS: a site with an input sequence is library; I121 |
| G28 | Index received from a parameter: R-OP index_read vs R-POS-1 | 1 | cpp-L2p2 | rule changed | V09 | R-POS-0 / R-UNIT-6 v2: offsets are not positions |
| G29 | Order of sources read at computed positions in loops | 1 | cpp-L2p2 | rule changed | V07 | O3 v2: positionally addressed sources are `none`; I132 |
| G30 | `std::string::compare(pos, len, str)` | 1 | cpp-L1p2 | rule added | V26 | R-CANON-16; I182 |
| G31 | Member of a class template whose type ignores the parameter | 1 | cpp-L1p2 | rule changed | V11 | sequence-type condition of R-CTX-GENERIC |
| G32 | Dimension queries on matrices (`rows()`, `cols()`) | 1 | cpp-L2p1 | rule changed | V23 | R-CANON-14 v2 list |
| G33 | A map subscript and vector subscripts on one line: which bracket is the task anchor | 1 | cpp-L2p1 | kept | guide | anchor rule unchanged (each subscript its own token); guide |
| G34 | `find_first_of` has no R-OP row; is the set a source | 1 | cpp-L2p1 | rule added | V25 | R-OP find with a set; I138 |
| G35 | `std::string` `operator+` as concat | 1 | cpp-L2p1 | rule added | V15 | R-CANON-20; I119 |
| G36 | Order of `split` followed by `last`/`back` | 5 | cpp-L2p1, swift-L1p1, swift-L2p1, swift-L1p2, swift-L2p2 | rule changed | V07 | O5 v2: split and back in a pipeline; I126, W27 |
| G37 | Structure classes missing for Qt, Eigen, raw `T*`, project containers | 2 | cpp-L2p1, rust-L1p1 | rule added | V12 | R-PROV-6, `raw_buffer`, table rows; I112 |
| G38 | Repository function named like a sequence operation called on a sequence | 2 | cpp-L1p1, cpp-L2p1 | rule changed | V13 | R-EXCL-7a; I147 |
| G39 | Pixel channel indexing and get/put_pixel on external image types | 2 | rust-L1p1, rust-L2p1 | rule changed | V01 | external receiver: undetermined (R-STATUS-3); J29 |
| G40 | Mutating method call on an element (`v[i].f()`, `back().addData()`) | 2 | rust-L1p1, rust-L2p1 | rule changed | V20 | R-MUT v2 element-storage rule |
| G41 | Computed index on a constant-size array: R-ACC-1 definition vacuous | 2 | rust-L1p1, rust-L2p2 | kept | V31 | kept mechanical (R-ACC-6, J28); `structure.extent` lets analyses filter |
| G42 | Slice bound to a local: merge (R-UNIT-2) or access site | 4 | rust-L1p1, rust-L2p1, rust-L1p2, rust-L2p2 | rule changed | V05 | R-UNIT-2 v2: slices are not merged; I113, W23 |
| G43 | Lazy pipeline consumed by an external macro (`quote!`) | 3 | rust-L1p1, rust-L1p2, rust-L2p1 | rule added | V18 | R-CTX-MACRO / R-SCOPE v2: escape `passed_unknown` |
| G44 | `flat_map` with an Option-returning closure | 2 | rust-L1p1, rust-L2p1 | rule changed | V26 | R-CANON-11 v2; I149 |
| G45 | Standalone slice: kind and early exit (R-EXIT vs R-OP slice) | 4 | rust-L1p1, julia-L1p1, julia-L2p1, julia-L2p2 | rule added | V05 | R-UNIT-9: access, early none; I114 |
| G46 | Raw pointer kept for later pointer arithmetic: R-RESULT vs raw_view row | 2 | rust-L1p1, rust-L2p1 | rule changed | V06 | raw_view row complete, no R-RESULT addition |
| G47 | Assertions and panics in loop bodies as early exits | 3 | rust-L1p1, rust-L2p1, rust-L1p2 | rule changed | V19 | R-EXIT v2: not exits; I142, J31 |
| G48 | Throwing calls (`try`) in loop bodies as early exits | 2 | swift-L1p1, swift-L2p1 | rule changed | V19 | R-EXIT v2: element-dependent throws are data exits; I143 |
| G49 | Index through a variable bound by a for-each pattern | 1 | rust-L1p1 | rule added | V10 | R-UNIT-3a: element and pattern variables are loop variables; I132, J32 |
| G50 | futures `buffer_unordered` (no row; completion order) | 2 | rust-L1p1, rust-L2p1 | rule added | V07 | O6 v2 unordered-by-contract; futures rows requested for the tables |
| G51 | Wrappers not in schema 5.3 (TinyVec, Zeroizing, Bytes, project types) | 1 | rust-L1p1 | rule added | V12 | R-PROV-6 order; table rows |
| G52 | `declared` for `S: AsRef<[T]>` | 1 | rust-L1p1 | rule changed | V11 | as_ref() yields a concrete slice; I140; I94 Rust rewritten |
| G53 | Whole-range slices `&v[..]` | 1 | rust-L1p2 | rule changed | V21 | R-CANON-7/R-CANON-0 identity, R-EXCL-12; I115 |
| G54 | Slices with two constant bounds / a const range | 2 | rust-L1p2, rust-L2p2 | rule changed | V21 | R-CANON-7 v2 drop+take; I116 |
| G55 | Slice patterns `match v[..] { [a, b] => .. }` | 2 | rust-L1p2, rust-L2p2 | rule added | V28 | R-UNIT-11; I183 |
| G56 | Slice local with several uses one of which escapes (multi_use + escape) | 2 | rust-L1p2, rust-L2p2 | rule changed | V05 | R-UNIT-2 v2: the slice site records the escape |
| G57 | Third-party stream state returned (tokio `try_unfold`) | 1 | rust-L1p2 | rule added | V13 | R-EXCL-11 / table rows |
| G58 | Loops over sources that never end (`listener.incoming()`) | 2 | rust-L1p2, rust-L2p2 | rule changed | V31 | R-SIZE-1 v2: provided infinite gets none; I144 |
| G59 | Channel `recv` loops | 2 | rust-L1p2, rust-L2p2 | rule added | V10 | R-UNIT-3i draining loops; channel row; I145 |
| G60 | R-OP pop row vs R-SIZE-2 (`finite`); its `required_min` | 3 | rust-L1p2, swift-L1p1, julia-L1p2 | rule changed | V25 | erase row: +reverse_only, finite; required_min by M1-M6 |
| G61 | Eager `str::replace` / Julia `replace` has no row | 4 | rust-L1p2, rust-L2p2, julia-L1p1, julia-L2p1 | rule added | V25 | R-OP replace (eager); I125 |
| G62 | `BTreeSet::difference` | 2 | rust-L1p2, rust-L2p2 | rule added | V25 | merge row: difference, symmetric difference, includes; I189 |
| G63 | R-CANON-5 when the local is a mapped collect | 2 | rust-L1p2, rust-L2p2 | rule changed | V26 | R-CANON-5 v2 (before R-CANON-4) |
| G64 | `str::len()` is a byte length (exact) while the String row says finite | 1 | rust-L1p2 | rule changed | V12 | schema 7.4b: len and byte slicing select the byte view |
| G65 | `len() > 0` as an emptiness test | 1 | rust-L1p2 | rule added | V23 | R-CANON-14 v2: is_empty; I165 |
| G66 | `acc.extend(zip.map)` into a cleared accumulator: O2 or O4 | 2 | rust-L1p2, rust-L2p2 | rule changed | V07 | order principle: appending is enumerative (O4) |
| G67 | Hash map collected into a Vec recorded sequenced (J11) | 1 | rust-L1p2 | kept | - | kept (J11): the result's order is observable |
| G68 | Collected `&str` pieces: element reference? | 1 | rust-L1p2 | rule changed | V33 | R-ELEM v2: sub-slices are value; I186 |
| G69 | `chars().nth(0)` not in R-CANON-12 | 1 | rust-L2p2 | rule changed | V22 | nth(0) is front; I150 |
| G70 | `[String]::join`: inner order and text_op | 1 | rust-L2p2 | rule changed | V24 | flatten inner_required +sequenced (I35 changed); text_op false for joins |
| G71 | Idiom of `push_str(f(x))` in a loop: fold or map | 1 | rust-L2p2 | rule changed | V30 | R-IDIOM v2: map; fold only for scalar accumulators |
| G72 | `String::from_utf8` validating conversions not labelled | 1 | rust-L2p2 | rule changed | V16 | R-EXCL-3 v2: decoding is collect; I122 |
| G73 | `Iterator::last` on a forward-only iterator | 2 | rust-L1p1, rust-L2p1 | rule added | V31 | R-DIR-5 (back by provided direction); I153 |
| G74 | Do sink-only writes count for retraversal groups | 3 | rust-L2p1, julia-L1p1, julia-L1p2 | rule added | V08 | R-PASS-2 P1: sinks are not traversals |
| G75 | Size of a keyed collection from an external crate | 1 | rust-L2p1 | rule changed | V29 | map sizes are size sites (R-EXCL-1 v2); external type undetermined |
| G76 | Task token is a non-sequence method after the site (`span` after `last`, `and_then` after `get`) | 1 | rust-L2p1 | kept | guide | R-UNIT-1 unchanged (the site ends at the last sequence stage); guide's anchor-differs |
| G77 | `path[4..].copy_from_slice(..)`: drop stage or copy offset | 1 | rust-L2p1 | rule added | V26 | R-CANON-23; I163 |
| G78 | R-CTX-ROLE case sensitivity (`Example/`, `Demo/`) | 3 | swift-L1p2, swift-L2p1, swift-L2p2 | rule changed | V17 | case-insensitive; I177 |
| G79 | `joined()`: fold (join-to-string) or flatten | 3 | swift-L1p1, swift-L1p2, swift-L2p2 | rule changed | V24 | flatten; `fold` row of schema 5.2 edited |
| G80 | Counting `forEach` over a range | 2 | swift-L1p1, swift-L2p1 | rule changed | V29 | R-EXCL-8 v2; I146 |
| G81 | Recursion idiom other than fold (compare) | 1 | swift-L1p1 | rule changed | V30 | R-IDIOM recursion list; I169 |
| G82 | `while true` loop refilled from `popLast()` | 1 | swift-L1p1 | rule added | V10 | R-UNIT-3f worklist loops; I170 |
| G83 | Implicit `&array` to pointer bridging | 4 | swift-L1p1, swift-L2p1, swift-L1p2, swift-L2p2 | rule added | V06 | R-ACC-3 v2, R-ANCHOR-8; I118 |
| G84 | `hasPrefix`/`hasSuffix`: text_op and pattern source | 1 | swift-L1p1 | rule changed | V15 | R-SCOPE-TEXT v2 pattern operands, text_op list |
| G85 | Combine publishers, NIO futures | 2 | swift-L1p1, swift-L2p1 | rule changed | V29 | R-EXCL-2 v2 |
| G86 | `.playground` paths | 1 | swift-L1p1 | rule added | V17 | R-CTX-ROLE v2 |
| G87 | Value returned through `queue.sync { dict.values }`; class of `Dictionary.Values` | 2 | swift-L1p1, swift-L2p1 | rule added | V12 | R-PROV-7 projection views; R-UNIT-2 unchanged (not a direct binding) |
| G88 | Field writes through class-typed elements | 2 | swift-L1p2, swift-L2p2 | rule changed | V20 | R-MUT v2: not a mutation; I141, J37 |
| G89 | Conditional compilation (inactive branch) | 1 | swift-L1p2 | rule added | V17 | R-CTX-COND, `context.conditional`; I176, J34 |
| G90 | String `+` as concat | 2 | swift-L1p2, swift-L2p2 | rule added | V15 | R-CANON-20; I119, I120 |
| G91 | `CharacterSet.remove(charactersIn:)` | 1 | swift-L1p2 | rule added | V25 | set_algebra bulk row |
| G92 | `Array(s.utf8CString)`, `String(cString:)`, `String(data:)`, `String(x)`: conversion or collect | 3 | swift-L1p2, swift-L2p2, swift-L2p1 | rule changed | V16 | R-EXCL-3 v2 boundary; I122, I123, J33 |
| G93 | No op for percent-encoding | 2 | swift-L1p2, swift-L2p2 | rule added | V15 | R-CANON-21 (flat_map, text_op); I187 |
| G94 | Size query guarding a subscript or compared with the index in a loop body | 2 | swift-L1p2, swift-L2p2 | rule changed | V27 | R-UNIT-5 v2; I135, I197, I198 |
| G95 | Cursor loop over a re-sliced Substring | 2 | swift-L1p2, swift-L2p2 | rule added | V10 | R-UNIT-3g |
| G96 | Receiver test vs library return types (two halves of section 6) | 1 | swift-L1p2 | rule changed | V01 | R-STATUS-1 one ordered test |
| G97 | R-PASS-2 "same value" (conditional mutation, keyed subscript re-evaluated) | 1 | swift-L1p2 | rule changed | V08 | R-PASS-2 P2 |
| G98 | One-character string literal argument (`contains(".")`) | 2 | swift-L1p1, swift-L2p1 | rule changed | V15 | R-SCOPE-TEXT v2: a string literal is a sequence |
| G99 | `back` with a write (`ops[ops.count-1].index = ..`) | 1 | swift-L2p2 | rule changed | V22 | R-CANON-12 v2 covers writes |
| G100 | SwiftUI `ForEach`, `Chart(data)` | 1 | swift-L2p1 | rule added | V13 | R-EXCL-11 (unlisted third-party) |
| G101 | Single iterator steps outside loops (`peek()`, `next()`) | 1 | swift-L2p1 | rule added | V28 | R-UNIT-10; project iterators are repository calls (R-EXCL-7a) |
| G102 | XCTest subscripts, Combine `store(in:)` treated as keyed | 1 | swift-L2p2 | kept | - | kept (R-EXCL-1, R-EXCL-11) |
| G103 | Homogeneous tuples, `size(x)[k]` and 2x2 matrices used as records dominate site counts | 1 | julia-L1p1 | rule changed | V02 | D-020: access family reported apart; `structure.extent`; I156 |
| G104 | Retraversal in test blocks and across exclusive branches (J13) | 1 | julia-L1p1 | kept | V08 | kept as a convention (J13); recorded by the trace |
| G105 | Julia macro-function code that runs at expansion | 2 | julia-L1p1, julia-L2p1 | rule added | V18 | R-CTX-MACRO v2 expansion-time code is `macro: none`; I196 |
| G106 | Ops without id: strip, findall, axes, gather `A[p, p]`, regex `occursin`, implicit ccall pointer | 2 | julia-L1p1, julia-L2p1 | rule added | V26 | trim op, R-CANON-17/18, R-CANON-14, regex rule, R-ANCHOR-8; I124, I162, I166, I200, I207 |
| G107 | O2 (broadcast) vs O5 (window) for `b[1:end-1] .+ b[2:end]` | 1 | julia-L1p1 | rule changed | V07 | O2 v2 same-index condition; I127 |
| G108 | Float ranges have no class | 4 | julia-L1p1, julia-L2p1, julia-L1p2, julia-L2p2 | rule added | V12 | class `float_range`; I154 |
| G109 | Splats and destructuring (`f(xs...)`, `[xs..., y]`, `a, b = v`) | 2 | julia-L1p1, julia-L1p2 | rule added | V26 | R-CANON-19, R-UNIT-11; I167 |
| G110 | Order of an eager `map` vs a broadcast of the same function | 2 | julia-L1p2, julia-L2p1 | rule changed | V07 | order principle (positional vs enumerative); J23b; I80 Julia changed |
| G111 | Heterogeneous vs homogeneous tuples cannot be told apart | 1 | julia-L1p2 | rule changed | V29 | R-EXCL-4 v2; undetermined `tuple_homogeneity`; I157 |
| G112 | Zero-argument subscript `v[]`, `A[:, end] = ..`, `v[3:4] = x`, scatter, `resize!`, `lastindex`, `prod(size(A))`, `merge!`, splats into Dict | 1 | julia-L1p2 | rule added | V26 | R-EXCL-2 v2, R-CANON-12/14/17/19/23, resize, set_algebra; I163-I168 |
| G113 | Data flow through a conditional into one terminal | 1 | julia-L1p2 | rule added | V28 | R-UNIT-12; I184 |
| G114 | `@distributed` loops | 1 | julia-L1p2 | rule changed | V31 | R-PAR list |
| G115 | Accesses through components of a CartesianIndex induction variable | 2 | julia-L1p2, julia-L2p2 | rule added | V10 | R-UNIT-3a destructured loop variables |
| G116 | Code inside DSL macros (`@sym`) | 2 | julia-L1p2, julia-L2p2 | rule added | V18 | R-CTX-MACRO v2 + table list of non-evaluating macros |
| G117 | Sparse matrices have no class | 1 | julia-L1p2 | rule added | V12 | class `sparse_array`; I155 |
| G118 | Library O(1) specialisation (`range .+ x`) | 1 | julia-L1p2 | kept | - | kept, J36 |
| G119 | Comprehension body indexed through the comprehension variable | 1 | julia-L2p1 | rule added | V10 | R-UNIT-3e; I195 |
| G120 | `size(A)[k]`: one site or two, anchor | 1 | julia-L2p1 | rule changed | V23 | R-CANON-14 v2: one size site on the `[`; I188 |
| G121 | Eager stage followed by a short-circuiting terminal | 1 | julia-L2p1 | rule changed | V19 | R-EXIT v2: none; I192 |
| G122 | SIMD lane reduction | 1 | julia-L2p1 | rule changed | V29 | R-EXCL-9 v2 (lane arithmetic excluded, reductions are folds) |
| G123 | String `*` concatenation and interpolation | 1 | julia-L2p1 | rule added | V15 | R-CANON-20, R-EXCL-5 v2; I119, I120, I201 |
| G124 | `merge!(d1, d2)` and `empty!(dict)` | 1 | julia-L2p2 | rule added | V25 | set_algebra bulk row; map clear is erase (R-EXCL-1 v2); I164 |
| G125 | Fields of parametric struct arguments | 1 | julia-L2p2 | rule changed | V11 | concrete parametric field types are concrete |
| G126 | Outer loop whose index appears only in inner loop headers (`conn[k, :]`) | 1 | julia-L2p2 | rule added | V10 | R-UNIT-3d; I134 |
| G127 | `reshape` transparent in a chain | 1 | julia-L2p2 | rule changed | V26 | R-CANON-0 v2 (reshape, vec identity; adjoint same source) |
| G128 | `push!` inside a counting loop | 1 | julia-L2p2 | kept | V10 | kept: own append site (sink rule clarified in R-UNIT-3) |
| G129 | Julia `v[1]` as front only for visibly 1-based sources | 1 | julia-L2p1 | rule changed | V22 | R-CANON-12 v2; I150 |

### 3. Adjudicated disagreements (all 167 items) and their resolution

| Adjudication cause | Items | A removed | B addressed | C unchanged | Resolution of the cause |
|---|---|---|---|---|---|
| codebook-gap | 58 | 58 | 0 | 0 | every gap now has a rule (rule added or changed) |
| codebook-contradiction | 9 | 9 | 0 | 0 | every contradiction removed by changing one of the two rules (§1: V05, V24, V25, V30, V21, V31 R-DISJ, R-OP copy, R-CANON-15) |
| judgement | 28 | 25 | 0 | 3 | 25 decided by a mechanical rule; J1, J4/J6, J20 stay on the judgement list |
| labeller-error | 66 | 0 | 42 | 24 | 42 rules stated explicitly or checked by the validator; 24 unchanged (the v1 rule was clear) |
| anchor-or-format | 6 | 0 | 0 | 6 | unchanged (anchor rules kept; guide) |

Per item (`item` is the adjudication item id; `change` the v2 change; effect A/B/C as above):

| Item | Cause | Change | Effect | Resolution |
|---|---|---|---|---|
| cpp-T57fcf112b767 | labeller-error (L2) | V31 | B | descending loop from an interior start: R-DIR-6 states count/jump |
| cpp-T16782b4a9bae | codebook-gap | V08 | A | inner loop over another source re-run: R-PASS-2 P4 |
| cpp-Td1bb32263d9a | labeller-error (L2) | V01 | B | external sensor_t field: R-STATUS-3 undetermined / class unknown stated |
| cpp-T06c9cfa8ae64 | codebook-gap | V12 | A | Qt QStringList: table row (T-QT) decides the class |
| cpp-Tfbcb0bb2c872 | codebook-gap | V12 | A | Qt QStringList: table row |
| cpp-T6547a6dcf53b | codebook-gap | V12 | A | Qt QStringList: table row |
| cpp-Taa7649f9835d | codebook-gap | V12 | A | Qt QString: table row |
| cpp-T3521ae248f8d | codebook-gap | V28 | A | next/prior length test and straight-line cursor: R-UNIT-10, R-CANON-12 |
| cpp-T98338bdab2ab | judgement | V13 | A | GLib g_strdupv: R-EXCL-11 unlisted third-party call is not a site |
| cpp-T4dd1860a98aa | codebook-gap | V06 | A | raw_view consumption: position |
| cpp-Tdb6d404f38a4 | labeller-error (L2) | V01 | B | msg->data external: undetermined by R-STATUS-3 |
| cpp-T7bebf0fa4844 | codebook-gap | V25 | A | copy into ostream_iterator: stream sink row |
| cpp-T24516721196b | codebook-gap | V13 | A | repository wrapper cli::detail::split: R-EXCL-7a |
| cpp-T55c6849c2fdc | codebook-contradiction | V21 | A | variable offset from the back: drop_last (R-CANON-7 v2); raw view position |
| cpp-T9828d57c4069 | labeller-error (both) | V04 | B | malloc bounds n, nrhs: R-LOOP-4.2 creation-length test is explicit |
| cpp-T67e9bbb59f05 | judgement | V10 | A | derived-local subscripts (R-UNIT-3b) and resize op |
| cpp-T2375206cef77 | labeller-error (L2) | V12 | C | repository type is user_defined (v1 already) |
| cpp-T5ee7c0e27366 | labeller-error (L2) | - | C | sink role (v1 already) |
| cpp-Tc70e39c5d46e | judgement | - | C | snappy inner loops and raw loads: judgement J4/J6 remains |
| cpp-T31f2ca6dfd74 | judgement | V04 | A | bound = declared length LENGTH: R-LOOP-4.2 |
| cpp-T71a7f4978c1d | codebook-gap | V06 | A | raw_view consumption: position |
| cpp-Tf679f9b75660 | codebook-gap | V13 | A | file-local contains wrapper: R-EXCL-7a |
| cpp-T8a180d640031 | codebook-gap | V13 | A | contains wrapper: R-EXCL-7a (L2 also missed appends) |
| cpp-T0992ec2e4b18 | codebook-gap | V06 | A | raw_view consumption: position |
| cpp-T606c69901a23 | codebook-gap | V25 | A | find_first_of row; offset from a parameter is not a position (R-POS-0); raw view |
| cpp-Ta88cccc1aefb | labeller-error (L2) | V26 | B | two-statement erase-remove: R-CANON-2 v2 fuses (L2's reading becomes the rule) |
| cpp-T44124a6c839b | labeller-error (L2) | V10 | B | subscript through tests[ti].pf: R-UNIT-3b explicit |
| cpp-Taebd9813f71e | codebook-gap | V12 | A | Qt QQueue: table row |
| cpp-Td84cbd999d3c | labeller-error (L2) | V12 | C | repository intrusive list is user_defined (v1 already) |
| cpp-T4998000bbe3c | codebook-gap | V06 | A | raw_view consumption: position |
| cpp-Tc2a76b2136f0 | judgement | V10 | A | derived locals (R-UNIT-3b) and raw int* class raw_buffer |
| cpp-Td037a2729063 | judgement | V10 | A | secondary cursor k (R-UNIT-3a); ndim bound prefix (R-LOOP-4) |
| cpp-T84b135d4e656 | judgement | - | C | J1 (two gotos) remains judgement |
| cpp-Tad72dbd528f5 | labeller-error (L1) | - | C | in_place consumption (v1 already) |
| cpp-T9d5fbb901533 | anchor-or-format | - | C | anchor column slip |
| cpp-T3e9eb0c220e4 | labeller-error (both) | V25 | B | resize op; external fields undetermined (R-STATUS-3) |
| cpp-Tdae6fbdfb5f0 | labeller-error (L1) | - | C | lowercase demo segment matched in v1 already |
| cpp-Tcb925acf4162 | judgement | V09 | A | sub-range delimiters with a held iterator: R-POS-3 v2 |
| cpp-Ted5b622ef1cc | codebook-gap | V06 | A | raw_view consumption: position |
| cpp-T4b9678e606de | codebook-gap | V06 | A | raw_view consumption: position (fprintf known) |
| cpp-T91bc4f289ad7 | codebook-gap | V12 | A | raw double* parameters: class raw_buffer |
| cpp-Te9d623ee0e89 | labeller-error (L1) | V04 | B | while(numBytes--) prefix: R-LOOP-4 explicit list |
| cpp-T535496de61c9 | codebook-gap | V06 | A | raw_view consumption: position |
| cpp-T03d1c7d96679 | codebook-gap | V25 | A | resize op |
| cpp-Tc7ec83765873 | codebook-gap | V12 | A | Rml::String: table row |
| cpp-Tb7c3e409a6c7 | codebook-gap | V06 | A | raw_view consumption: position |
| cpp-T3e74686e7715 | labeller-error (L1) | - | C | missed identical calls |
| cpp-T22dd3d9d5ca2 | judgement | V14 | A | escaping reverse keeps finite (R-SCOPE v2); repository constructor is no collect (R-EXCL-7a) |
| cpp-T01ad3e501812 | codebook-gap | V12 | A | Qt QStringList: table row |
| rust-Tf2071d50536d | labeller-error (L1) | V12 | B | external bs58 value: class unknown / undetermined stated |
| rust-T7b48ee1135a2 | labeller-error (L1) | - | C | held position from a find (v1 already) |
| rust-Tff7345ac5757 | labeller-error (L2) | V01 | B | external collab field: undetermined (R-STATUS-3) |
| rust-T4e6d6c8e31b3 | codebook-gap | V34 | A | eager result passed to a macro argument: materialize (schema 5.4 v2) |
| rust-Tb0f42eabb029 | labeller-error (L1) | V10 | B | subscript by an element variable: R-UNIT-3a (v2 makes it part of the loop: L1's reading) |
| rust-T9be34736e7e5 | labeller-error (L2) | V08 | B | retraversal skipped: RETRAV check |
| rust-Tce57e3d47afc | codebook-gap | V07 | A | buffer_unordered: O6 unordered by contract |
| rust-Tb465164f9084 | codebook-contradiction | V05 | A | standalone constant slice: access site (R-UNIT-9, R-ACCESS) |
| rust-T4e68c6c9baa2 | judgement | V01 | A | duct output external: undetermined |
| rust-Tc7ffc33cb6f7 | labeller-error (L1) | V12 | B | external duct output: class unknown stated |
| rust-Taeefc90d60ec | labeller-error (L2) | - | C | back is an access site (v1 already) |
| rust-T63447b394c80 | codebook-contradiction | V05 | A | standalone constant slice: access site |
| rust-T75522bc73a45 | codebook-gap | V26 | A | flat_map over Option: filter_map (R-CANON-11 v2) |
| rust-T6d2b7444a9e4 | codebook-gap | V26 | A | flat_map over Option: filter_map |
| rust-Tc388b84175b6 | labeller-error (L2) | V33 | B | collected element borrows vs sub-slices: R-ELEM v2 |
| rust-T06862bacbba9 | codebook-gap | V22 | A | nth(0) is front (R-CANON-12 v2) |
| rust-Tacdb86a67b8a | labeller-error (L1) | V12 | B | external solana field: class unknown stated |
| rust-Tc7f85b2645df | codebook-gap | V33 | A | split pieces are value (R-ELEM v2); slice pattern R-UNIT-11 |
| rust-T7513f36f137d | labeller-error (L1) | - | C | anchor-differs procedure |
| rust-Tbdf18cd49100 | judgement | V13 | A | tokio reader: unlisted third-party (R-EXCL-11 / table row) |
| rust-Td43da570c53f | codebook-contradiction | V25 | A | pop needs finite (R-OP erase row v2) |
| rust-Tb1c2b587f839 | codebook-contradiction | V05 | A | slice bound to a local is not merged (R-UNIT-2 v2) |
| rust-T9959d4910ff7 | judgement | V10 | A | conditionally advanced counter is a secondary cursor (R-UNIT-3a); raw view position |
| rust-T00bdbcda5b57 | codebook-gap | V26 | A | R-CANON-5 over a collected pipeline |
| rust-T2323df1b3376 | codebook-gap | V26 | A | R-CANON-5 over a collected pipeline |
| rust-T931207fdf027 | labeller-error (L2) | V26 | B | copy into a constant-offset destination: R-CANON-23 (one copy stage) |
| rust-T69b146b1b046 | codebook-gap | V08 | A | inner loop over another source re-run: R-PASS-2 P4 |
| rust-Td7ea6150c2e3 | labeller-error (L1) | - | C | task anchor not a site |
| rust-T07fcfd25ccf7 | labeller-error (L1) | V01 | B | egui map value external: undetermined |
| swift-T98b57e68b1ff | codebook-gap | V17 | A | case-insensitive role segments |
| swift-Td4375a334729 | codebook-gap | V17 | A | case-insensitive role segments |
| swift-T7481db67c550 | codebook-gap | V17 | A | case-insensitive role segments |
| swift-T3726659293e7 | anchor-or-format | - | C | anchor on a local named like the method |
| swift-T398bd6eb7dcc | codebook-gap | V17 | A | case-insensitive role segments |
| swift-T7e11a939d689 | anchor-or-format | - | C | anchor column slip |
| swift-T7bc96c0d1ac8 | codebook-contradiction | V24 | A | joined is flatten (fold row edited) |
| swift-T7d2194e46fa2 | labeller-error (L2) | V08 | B | retraversal skipped: RETRAV check |
| swift-T8f62bb29e895 | judgement | V20 | A | field write through a class element is not a mutation (R-MUT v2) |
| swift-Te4b3efba614f | codebook-gap | V07 | A | split then last: O5 v2 |
| swift-T1dd75ffe70d2 | codebook-gap | V29 | A | counting forEach over a range: R-EXCL-8 v2 |
| swift-T075fcbe13bd6 | labeller-error (L2) | V08 | B | retraversal skipped: RETRAV check |
| swift-Tf1210de09ee0 | judgement | V12 | A | Dictionary.Values is a lazy_adaptor over hash_map (R-PROV-7) |
| swift-Tcdd108eb2803 | anchor-or-format | - | C | anchor on a local named like the method |
| swift-Tc48941132d15 | codebook-contradiction | V24 | A | joined is flatten |
| swift-T060964e21bdf | labeller-error (L2) | - | C | body accesses not through the cursor (v1 already) |
| swift-T78394ca978c3 | judgement | V01 | A | type shown by a receiving parameter's declaration (R-STATUS-1) |
| swift-T2fb05528b98a | codebook-contradiction | V30 | A | R-REC: no finite with a data exit |
| swift-T844e651b2628 | codebook-gap | V07 | A | split then last: O5 v2 |
| swift-T0e0fe171dbc5 | labeller-error (L2) | V08 | B | retraversal skipped: RETRAV check |
| swift-T8f430309c5c0 | judgement | V25 | A | CharacterSet.remove(charactersIn:): set_algebra bulk row |
| swift-Ta36bace5a63b | judgement | V20 | A | class elements: R-MUT v2 |
| swift-T0e500335beda | judgement | V20 | A | class elements: R-MUT v2 |
| swift-Tef453275c167 | codebook-contradiction | V24 | A | joined is flatten |
| swift-Tff123fb197aa | judgement | V10 | A | re-sliced Substring cursor: R-UNIT-3g |
| swift-T4c27253dae4b | labeller-error (L2) | V06 | B | implicit &arguments raw view (R-ACC-3 v2, R-ANCHOR-8); utf8CString collect (R-EXCL-3) |
| swift-Tbbd780eac281 | labeller-error (L2) | - | C | string literal argument is a sequence (v1 already) |
| swift-T2b0e33162d92 | codebook-gap | V07 | A | split then last: O5 v2 |
| julia-Td04eb21b210b | labeller-error (L2) | V08 | B | retraversal skipped: RETRAV check |
| julia-Td55f89daefc5 | judgement | V29 | A | vararg tuple with visibly different types: R-EXCL-4 v2 |
| julia-Ted3fa2e5eae7 | labeller-error (L1) | - | C | class from a declaration the labeller can open (v1 already) |
| julia-Tde1ec5c5e5c2 | codebook-gap | V26 | A | assignment into a sub-range: R-CANON-23 |
| julia-Tfec3dcd599f3 | codebook-gap | V22 | A | A[:, end] slab (R-CANON-12 v2); bound T tied to the creation (R-LOOP-4.2) |
| julia-Ta0d74f3e88eb | labeller-error (L2) | V08 | B | retraversal skipped: RETRAV check |
| julia-Tfaffee688630 | labeller-error (L1 and L2) | V08 | B | retraversal skipped (RETRAV check); positional broadcast (O2) |
| julia-Te55978d768ce | labeller-error (L2) | V08 | B | retraversal skipped: RETRAV check |
| julia-T9f7c0a9000b6 | judgement | V12 | A | Core.CodeInfo is a standard type: tables row |
| julia-T8504e3196ab5 | labeller-error (L2) | - | C | first(Iterators.filter) is one find (v1 already) |
| julia-T8377d61d194d | labeller-error (L2) | V08 | B | retraversal skipped (RETRAV check); slice without variable end |
| julia-T99cdcd1abf8b | codebook-gap | V10 | A | comprehension variables are loop variables (R-UNIT-3e), body site re-run (P4) |
| julia-T148ba7ac4e31 | labeller-error (L1) | - | C | anchor and missed site (the mapreduce contradiction is settled by R-CANON-15 v2) |
| julia-Tb8fb5a3523f8 | judgement | V01 | A | s::Tuple of invisible element types: undetermined (tuple_homogeneity) |
| julia-Tec7431adb4b9 | labeller-error (L1) | - | C | class from a visible reshape(collect(..)) (v1 already) |
| julia-T9dde10eef05c | codebook-gap | V12 | A | float range: class float_range |
| julia-Tee9667bdaac1 | codebook-gap | V15 | A | strip: op trim |
| julia-Td0169151db69 | judgement | V01 | A | repository getindex(::XLSXFile, ::Integer): positional subscript type is a sequence |
| julia-T4a0d7216416e | judgement | V27 | A | size local feeding two subscripts: absorbed (R-UNIT-5 v2) |
| julia-Ta53e9191704b | anchor-or-format | - | C | anchor on the subscript (copy-row contradiction settled by R-OP copy v2) |
| julia-T3c0ef90ea49b | labeller-error (L1) | V08 | B | retraversal skipped: RETRAV check |
| julia-T3767b6156769 | labeller-error (L1) | V08 | B | retraversal skipped: RETRAV check |
| julia-T756e49c82150 | labeller-error (L1) | - | C | class from a visible constructor (v1 already) |
| julia-T4e400666bf92 | labeller-error (L1) | - | C | resize! through the loop variable is body mutation (v1 already) |
| julia-T1254e735bba3 | labeller-error (L1) | V15 | B | string * is concat (R-CANON-20) |
| julia-Te04566118f25 | labeller-error (L2) | V05 | B | homogeneous Int tuple sites; escaping loop keeps loop (R-SCOPE v2); standalone slice early none |
| julia-T89572976fa6d | labeller-error (L1) | - | C | keyed setindex! on a Dict |
| julia-Td8aa50433a8c | labeller-error (L2) | V08 | B | retraversal skipped: RETRAV check |
| julia-T357342ea01ff | codebook-gap | V25 | A | merge! on dictionaries: set_algebra bulk row |
| julia-T529d55ca0024 | judgement | V29 | A | Lockable [] is a one-element box (R-EXCL-2 v2) |
| julia-T2ea6848e793b | labeller-error (L1) | V08 | B | retraversal skipped: RETRAV check |
| julia-T1ccc9bb7ed3c | judgement | V31 | A | constant-offset write behind the read: R-PASS-4a |
| julia-T9c54fe5a60af | labeller-error (L2) | V08 | B | retraversal skipped: RETRAV check |
| julia-T78d031ea9ffd | labeller-error (L1) | - | C | in_place consumption (v1 already) |
| julia-Ta5b13716cb0f | codebook-gap | V26 | A | outer broadcast of a column against a row: product, map (R-CANON-17 2-D) ; float_range |
| julia-T78065238ea1c | labeller-error (L2) | V25 | B | pop! finite: R-OP erase row v2 |
| julia-T1ddcd8e435d0 | labeller-error (L2) | - | C | class from a visible declaration (v1 already) |
| julia-Te2a002ef9fb5 | judgement | V12 | A | GeometryBasics.decompose: unlisted third-party: unknown/undetermined |
| julia-T5f430ee3ae85 | labeller-error (L1) | - | C | untyped argument is generic, class unknown (v1 already) |
| julia-T30821c1eccf2 | labeller-error (L2) | V23 | B | axes is a size query (R-CANON-14 v2); slice early exit |
| julia-Tdf6080f998e6 | labeller-error (L2) | V02 | B | raw_view is an access site (R-ACCESS table) |
| julia-T437355e79677 | labeller-error (L2) | V02 | B | raw_view is an access site (R-ACCESS table) |
| julia-T53989da3534a | codebook-gap | V23 | A | ncodeunits is a size query |
| julia-Taf524eaf89ee | codebook-gap | V12 | A | float range class (L1 anchor slip as secondary) |
| julia-T464e38cac8ca | codebook-gap | V12 | A | float range class |
| julia-T24bded41d2a8 | codebook-gap | V12 | A | float range class |
| julia-Ta8935fa81e81 | labeller-error (L1) | V08 | B | retraversal skipped (RETRAV check); anchor slip |
| julia-Te90e68b5b0c6 | codebook-gap | V12 | A | float range class |
| julia-T60ebcb743f9c | codebook-gap | V29 | A | tuple with a repository iterate is a sequence (R-EXCL-4 v2) |
| julia-T0514d75df858 | judgement | - | C | restart vs revisit: J20 remains |
| julia-Teaed53399fe8 | codebook-gap | V12 | A | sparse matrix: class sparse_array |
| julia-Tbaf22b9d4f4e | codebook-gap | V26 | A | gather A[p, p]: R-CANON-17; sparse_array |
| julia-T31d70c7268f1 | labeller-error (L2) | V08 | B | retraversal skipped: RETRAV check |
| julia-Tce5d08298e5f | labeller-error (L1) | - | C | jump-read source needs no finite (v1 R-SIZE-1) |
| julia-Te7abef326488 | codebook-gap | V26 | A | A .+ A' is one source (lazy adjoint view, R-UNIT-1 clarification) |
| julia-Tf9485a75c0b7 | labeller-error (L1 and L2) | V08 | B | append kind access (R-ACCESS) and retraversal (RETRAV check) |
| julia-T4ad10eb99568 | labeller-error (L2) | V25 | B | pop! finite: R-OP erase row v2 |
| julia-T0ddfcc25d5ac | anchor-or-format | - | C | anchor on a keyed bracket |
| julia-T5ba9284733c0 | labeller-error (L1) | - | C | size calls as project-function arguments are separate (v1 already) |
| julia-Teb9053d635e1 | labeller-error (L1) | V08 | B | retraversal skipped: RETRAV check |
| julia-T4d9a9d9127f8 | codebook-gap | V26 | A | gather y[discard]: R-CANON-17; Julia A2[1,1] front; float_range |

### 4. Codebook-class causes of the error analyses

Cases are those of `pilot/analysis/error-analysis/<language>/cases.jsonl` with blame `codebook` (C++ 46, Rust 28, Swift 15, Julia 21; P3/F repeats of P2 cases included). "Rule sides with" says whose reading v2 adopts; the disagreement disappears once the engine implements the rule (§8).

| Code | Language | Cases | Issue | v2 resolution | Change | Rule sides with |
|---|---|---|---|---|---|---|
| C-EXCL7 | cpp, rust | 16 + 7 | §6 keeps unconfirmed collisions for analyzers, drops them for labellers | R-STATUS: one rule; listed non-sequences are `not_site`, unlisted external types `undetermined` | V01 | labels (as not_site/undetermined) |
| C-PYAPI | cpp | 17 | CPython `PyList_SET_ITEM` in a Cython file labelled as index writes | R-EXCL-11: unlisted third-party API is not a site; R-CTX-GEN `Generated by` | V13, V17 | engine (no site); the file is generated |
| C-LOOP4 | cpp | 3 | bound = VLA length / allocation count | R-LOOP-4.2 creation length | V04 | labels |
| C-SCOPETEXT-CANON1 | cpp | 3 | `find("lit") != npos`: contains or search_subseq | R-CANON-1 v2: search_subseq | V15 | labels |
| C-MEMBERCALL | cpp, rust | 3 + 2 | mutating member call on an element counted as assign | R-MUT v2: assign for inline elements and a visible mutating declaration | V20 | labels (inline elements) |
| C-PASS2-NEST | cpp, rust | 1 + 2 | inner loop over another source re-run | R-PASS-2 P4 restartable | V08 | labels |
| C-EXCL8CURSOR | cpp | 1 | counter-indexed writes in a loop that traverses no sequence | R-UNIT-3a/R-EXCL-8 v2: a secondary cursor that subscripts a source makes the loop a traversal | V10 | engine |
| C-HELPER | cpp | 1 | loop reads the source only through a helper `char_at(word, i)` | R-EXCL-8 v2: the index passed with the source positions it; the loop escapes | V29 | labels (site), with escape |
| C-CTORSLICE | cpp | 1 | `std::string(&s.c_str()[off], len)` | R-CANON-16: one eager slice site | V26 | labels |
| C-UNIT2SLICE | rust | 2 | slice bound to a local: merged by labellers | R-UNIT-2 v2: not merged | V05 | engine |
| C-RETRAV-LAZY | rust | 2 | unconsumed slice local joined a retraversal group | R-PASS-2 P1: access sites are not traversals | V08 | labels |
| C-GENERIC | rust | 3 | `impl AsRef<[T]>` / element-only generic | R-CTX-GENERIC v2 | V11 | labels |
| C-ASSERTEXIT | rust | 1 | `assert_eq!` in a loop body as a data exit | R-EXIT v2: not an exit | V19 | engine |
| C-FULLSLICE | rust | 3 | `&v[..]` treated as index_read by the engine | R-CANON-7/R-EXCL-12: identity, no site | V21 | labels |
| C-CHANNEL | rust | 2 | mpsc `recv` loop missed | R-UNIT-3i draining loop; channel table row | V10 | labels |
| C-SINKDERIVED | rust | 2 | `extend(vec![x; k])` absorbed as a loop sink | sink rule: the appended value must read a loop element | V10 | labels |
| C-STRREPLACE | rust | 2 | eager `str::replace` missed | R-OP replace (eager) | V25 | labels |
| CB-excl3-vs-collect | swift | 4 | `String(self)` conversion vs `Array(x.utf8CString)` collect | R-EXCL-3 v2 boundary | V16 | labels |
| CB-generic-element | swift | 4 | `[T]` class left unknown | R-CTX-GENERIC v2 | V11 | labels |
| CB-exit-throwing-call | swift | 2 | `try` call in a loop body | R-EXIT v2: data when element-dependent | V19 | labels |
| CB-resliced-cursor-loop | swift | 2 | loop over a re-sliced Substring | R-UNIT-3g cursor_loop | V10 | labels |
| CB-canon10-string-plus | swift | 1 | String `+` | R-CANON-20 concat | V15 | labels |
| CB-no-op-text-transform | swift | 1 | percent-encoding | R-CANON-21 flat_map | V15 | labels |
| CB-implicit-raw-view | swift | 1 | `&ids` to a C pointer parameter | R-ACC-3 v2, R-ANCHOR-8 | V06 | labels |
| CB-dsl-macro | julia | 1 | subscripts inside `@sym` | R-CTX-MACRO v2 (tables list @sym as non-evaluating) | V18 | labels |
| CB-zero-arg-subscript | julia | 2 | `c[]` | R-EXCL-2 v2 / R-CANON-12: Ref is no site, a one-element Vector front; untyped receiver undetermined | V29 | neither (undetermined in this case) |
| CB-loop-header-slice | julia | 1 | outer index used only in inner headers | R-UNIT-3d | V10 | labels |
| CB-splat-constructor | julia | 2 | `Dict(xs..., ys...)`, `Core.svec(xs...)` | R-CANON-19 | V26 | labels |
| CB-no-op-merge | julia | 2 | `merge!` of dictionaries | R-OP set_algebra bulk row | V25 | labels |
| CB-lastindex | julia | 2 | `lastindex` as a size query | R-CANON-14 v2 | V23 | labels |
| CB-string-star-concat | julia | 11 | string `*` | R-CANON-20 concat | V15 | labels |

The error analyses' narrative codebook items are covered by the same rules: the Julia unit question on record-like constant-index access (D-020, `access_class`, `structure.extent`; layout and workbook APIs of unlisted packages are `undetermined`), the Swift §6 asymmetry (V01), the C++ list (C-LOOP4, C-SCOPETEXT-CANON1, C-MEMBERCALL, C-PASS2-NEST, C-GENERIC, C-HELPER, C-CTORSLICE, C-EXCL8CURSOR: rows above), and the comparison items (schema §2.3 items 9-10 and comparator changes K-4, K-7).

### 5. Engine builder's open views and validation ambiguities

| View | Issue | Resolution | Change |
|---|---|---|---|
| C1 (J27, R-LOOP-4) | whether a size-derived bound reaches the end cannot be read from facts | rule changed: R-LOOP-4.1 closes the list of derived bounds that reach the end (size ± compensated constant, `size ÷ k` with inner bound k jointly indexing); creation-length bounds by R-LOOP-4.2 (new fact F2) | V04 |
| C2 (§8.2, Swift laziness) | Swift map/filter are lazy only on a `LazySequenceProtocol` receiver | kept: table matter, already implemented (`lazy_if_lazy_receiver`); codebook §8 item 2 unchanged | - |
| C3 (R-CTX-GENERIC) | `s.as_ref()` with `S: AsRef<[i32]>` vs `reader.lines()` | rule changed: a converting stage starts a concrete source (both become concrete; I94 Rust rewritten to an iterator constraint, I140 added) | V11 |
| C4 (O6) | a loop body statement that is its own site | rule changed: O6 list declared closed; such a body is `sequenced` (the engine's behaviour) | V07 |
| C5 (R-ACC-1) | index outside the normal form reported `unknown` | rule added: R-ACC-5, a non-affine index is a jump (`random` iff provided random), never `access: unknown` | V31 |
| C6 / G3 I44 (comparator) | helper instantiation record on a SITE line | rule added (schema §8): instantiation records whose site_anchor is on a HELPER-SITE line are ignored; comparator change K-2; expected records unchanged | V32 |
| G3 I75 (Julia idiom) | `@threads` loop `out[i] = a[i]^2` expected `idiom: null` | expected record changed to `map` (R-IDIOM v2: parallel execution does not change the idiom) | V30 |
| G3 I95/I96 (declared) | expected records lacked `declared` | kept: resolved in v1 (A10); no change | - |

| `validation.md` §7 | v1 status | v2 |
|---|---|---|
| A1-A11, A19, A20 | adopted in v1 (schema §2.3, §6, §8) | kept; v2 adds §2.3 items 9-10 (status, coverage) and §8 (new compared fields) |
| A21 (no slot for confidence) | v1 added `confidence` | kept; v2 adds `low_confidence_fields` |
| A12-A18, A22 | declared sampling or statistics matters in v1 | kept out of the spec with the same reason (D-019 regions replace the A/B samples; A15 function spans are not needed by any rule) |


### 6. Expected records (conformance corpus)

Old and new values of every changed (record, language) pair (`tools/diff_expected.py`; sources keyed `src[role/class#i]`):

- **I35.a [cpp]**: `src[input/contiguous_growable#0].inner_required`: Δ{finite} → Δ{finite, sequenced}
- **I35.a [rust]**: `src[input/contiguous_growable#0].inner_required`: Δ{finite} → Δ{finite, sequenced}
- **I35.a [swift]**: `src[input/contiguous_growable#0].inner_required`: Δ{finite} → Δ{finite, sequenced}
- **I35.a [julia]**: `src[input/contiguous_growable#0].inner_required`: Δ{finite} → Δ{finite, sequenced}
- **I69.a [cpp]**: `consumption`: ('lazy_escape', None) → ('position', None)
- **I69.a [rust]**: `consumption`: ('lazy_escape', None) → ('position', None)
- **I69.a [swift]**: `consumption`: ('lazy_escape', None) → ('position', None)
- **I69.a [julia]**: `consumption`: ('lazy_escape', None) → ('position', None)
- **I75.a [julia]**: `idiom_field`: None → map
- **I80.a [julia]**: `src[input/contiguous_growable#0].required`: Δ{finite, sequenced} → Δ{finite}; `src[input/contiguous_growable#0].required_min`: Δ{finite, sequenced} → Δ{finite}
- **I94.a [rust]**: `src[input/unknown#0].declared`: Δ{multi, reverse_step, contiguous, exact, ordered, unknown, reference, sequenced} → Δ{double_ended, exact, unknown, unknown}

Lines that gained only the additive v2 fields (`access_class` and, for index stages, `args.k`/`from_end`; no value changed): I06.b, I15.b, I62.a, I67.a, I95.a, I101.a, I102.a, I104.a, I105.a, I106.a, I107.a, I110.a (I69.a gained `access_class` with its value change).

Reasons for the value changes: I35 (flatten's inner order is observable in an order-preserving result: R-OP `flatten` row v2); I69 (raw views have consumption `position`: V06); I75 Julia (the engine builder's view G3: a parallel loop `out[i] = f(a[i])` is idiom `map`: V30); I80 Julia (a broadcast is positional, O2 v2; the other languages' forms are maps: V07, codebook §8.8); I94 Rust (the implementation now uses an iterator constraint, since `S: AsRef<[i32]>` converts to a concrete slice under R-CTX-GENERIC v2 and became I140; `declared` follows the new constraint).

New idioms (88): I111, I112, I113, I114, I115, I116, I117, I118, I119, I120, I121, I122, I123, I124, I125, I126, I127, I128, I129, I130, I131, I132, I133, I134, I135, I136, I137, I138, I139, I140, I141, I142, I143, I144, I145, I146, I147, I148, I149, I150, I151, I153, I154, I155, I156, I157, I158, I159, I160, I161, I162, I163, I164, I165, I166, I167, I168, I169, I170, I171, I172, I173, I174, I175, I176, I177, I178, I179, I180, I181, I182, I183, I184, I185, I186, I187, I188, I189, I191, I192, I195, I196, I197, I198, I200, I201, I202, I207. Each idiom's `covers` entry in `catalogue.md` names the rule and the pilot task ids it comes from. New files: `cpp/Examples/example_sum.cpp`, `cpp/cython/cython_module.cpp`, `cpp/zfp-0.5.5/zfp_sum.cpp`, `cpp/csrc/util.h` and `cpp/csrc/util.c`, `rust/Examples/example_sum.rs`, `swift/Examples/ExampleSum.swift`, `julia/Examples/example_sum.jl`. `julia/check.jl` calls every new Julia idiom except I144 (an endless loop by design). Rules changed or added in v2 that have no idiom, with the reason, are listed at the end of the catalogue's coverage section (third-party-only forms, the `.ino` scan, re-sliced cursors, `findall`, implicit-constructor anchors, `@distributed`, Apple-only publishers). Tool changes: `gen_expected.py` (stage `args`, `access_class`, `site_status`/`status_basis`, generic `false`, new flags and checks, schema version 2), `idioms.py` (records), `make_schema.py` (v2 schema).


### 7. Implementation instructions (v2)

Rule ids refer to `codebook.md` v2, sections to `schema.md` v2. "Fact" names a front-end fact the engine needs (front-end list below).

**Engine (`analyzers/common/engine/`)**

1. **Site status (R-STATUS-1..5, §6.2).** Decide every candidate's status by R-STATUS-1 (type first, then uses) and emit `site_status`, plus `status_basis` for `undetermined`. Never keep a candidate as `site` because a collision is unconfirmed, never drop one because a sequence is unconfirmed. At P0-P2, a receiver whose declaration is in another file is `undetermined` with `declaration_not_read`. At P3/F read `stage.decl` (defect E-DECL): a callee resolved to a repository declaration is `not_site` (R-EXCL-7a), to an unlisted third-party declaration `not_site` (R-EXCL-11), a receiver resolved to a listed non-sequence `not_site`, to an unlisted external type `undetermined` (`external_type`). Fill an `undetermined` record's other fields as for a site with class `unknown` (R-STATUS-4).
2. **Access classes (R-ACCESS).** Set `kind_family: access` only for single-stage sites whose op is in the R-ACCESS table and that have no input sequence besides the accessed container (so a sequence `append` is a library `call`); emit `access_class`; emit `args.k` (and `from_end`) on every `index_read`, `index_write`, `front`, `back`, `swap_elements`, `insert`, `erase` and `nth` stage from the index fact (literal, named constant per the R-ACCESS definition, variable).
3. **R-LOOP-4.** End reached iff (1) a size query or a listed derived form (size ± a constant compensated by the start; `size ÷ k` as the outer bound of a nest indexing `i*k + j` with inner bound k), (2) the creation length (fact F2: same token sequence after whitespace and redundant parentheses are removed and integer literals folded; no assignment to its variables and no structural mutation between creation and loop), or (3) a lockstep partner's size. Every other bound is a prefix (`early_exit: count`). Replace the v1 behaviour "any size-derived bound in a nest is end detection" (C1).
4. **Slices (R-UNIT-2, R-UNIT-9).** Do not merge a slice or positional view bound to a local; emit it as an `access`/`slice` site (`args.lo`/`args.hi`, `early_exit: none`, consumption `view`, or `lazy_escape` when it escapes) and treat the local as a `slice_view` source of later sites and as an alias of the base for R-PASS-2. Apply R-CANON-7 only to slices that feed a stage; whole-range slices and views are R-CANON-0 identities (R-EXCL-12 when nothing remains).
5. **Raw views.** Consumption `position` for every `raw_view`; no R-RESULT position requirement on it; escape only for callees outside the standard libraries, the tables and the ISO C list (table T3). Emit raw views for implicit conversions (fact F5), anchored on the converted argument (R-ANCHOR-8).
6. **Order (R-ORDER principle, O2-O6).** O2 for every broadcast (in place or producing a new array) and only when every input is read at the output's own index; O3 only for access sites, plus `none` for sources read only at computed positions; O5 adds `split`, `trim`, and `back`/`front`/`nth`/`index_read` as a pipeline stage after another stage (propagated through eager intermediates); O6 adds stages with `args.unordered` and treats its list as closed (C4 behaviour kept).
7. **Retraversal (R-PASS-2 P1-P5).** Only library, loop and recursion sites and only `input`/`inout` sources join groups (fixes E-RETRAV: keyed lookups, appends, constant-index accesses no longer join); a call or keyed lookup in a source expression is a fresh value; emit `retraversal_with` (anchors of the matched sites) on every traversal site; P4: a traversal site in a loop body (or per-element closure or comprehension body) whose source is defined outside the enclosing body gets `restartable` and `rerun: true`.
8. **Continuation (R-PASS-3a, R-POS-0).** A cursor resumed by a later site without copy, comparison other than with the end, or revisit (fact F8) adds no `multi`/`equality` to either site; emit `continues`. Integer offsets not produced by a site of the same source are offsets (defect E-RECEIVEDPOS).
9. **Loop variables (R-UNIT-3a-i).** Treat element variables, destructured pattern names, CartesianIndex components and secondary cursors (fact F4) as loop variables; substitute single-assignment locals before deciding which loop a subscript belongs to; absorb only element accesses (range subscripts start body sites); header subscripts by an outer variable make the nested-subscript case; comprehension variables are loop variables; worklist, re-sliced-cursor and draining loops are `cursor_loop`s over the container; an append joins a loop as a sink only if the appended expression reads a loop element or variable (C-SINKDERIVED).
10. **Generic context (R-CTX-GENERIC).** Generic iff the sequence type depends on a type parameter; element-only generics keep their concrete class and get no `declared`; a converting stage (`as_ref()`, `collect`, `lines()`) starts a concrete source (C3); apply the Julia clause (concrete parametric field types are concrete).
11. **Exclusions.** R-EXCL-7 rewritten (repository callees never sites), R-EXCL-11, R-EXCL-12, R-EXCL-8 (an index passed with the source positions it and the loop escapes; counting `for_each` over integer ranges excluded), R-EXCL-1 (key-range erase excluded; map sizes and clear are access sites; bulk insertion is `set_algebra`), R-EXCL-2 (publishers, one-element boxes `r[]`), R-EXCL-3 boundary (same class and element unit of a named value), R-EXCL-4 (homogeneity; `undetermined` with `tuple_homogeneity`), R-EXCL-5 (parsing, interpolation), R-EXCL-9 (linear algebra in every language).
12. **Escapes (R-SCOPE).** Loops and recursion keep their consumption mode when they escape, `multi_use` keeps `multi_use`; an escaping lazy `reverse` keeps `finite`; a lazy value handed to a non-evaluating or (Julia) unlisted external macro escapes `passed_unknown`.
13. **Strings (R-SCOPE-TEXT, R-CANON-20/21/22, R-OP).** Pattern operands are sources, constant operands are not; regex matching is `search_subseq` with the haystack only; `text_op` by the closed list; concatenation, appending, text transforms (`flat_map`), trimming (`trim` with `args.ends`), eager `replace`. R-CANON-1 never maps a substring search to `contains` (C-SCOPETEXT-CANON1, defect E-SCOPETEXT).
14. **Exits (R-EXIT).** Record only exits after which the program continues normally and only element-dependent ones; assertion failures, panics and aborts are not exits; a short-circuiting terminal after an eager stage gives `none`.
15. **Mutation (R-MUT).** Writes through reference elements (class instances, pointers, smart pointers, `Rc`/`Box`/`&T`, Julia mutable structs) are not mutations of the source; a method call mutates when its declaration is non-`const`/`&mut self`/`mutating`; undeclared: no mutation.
16. **Canonical forms.** R-CANON-0 additions (reshape, vec, peekable; transposing views are the same source), R-CANON-1, -2 (two statements), -5 (mapped pipeline, before R-CANON-4), -7 (two constant bounds, variable offset from the back), -11 (Option `flat_map`), -12 (writes, `nth(0)`, `*begin()`, `prev(end())`, `only`, slabs, Julia `v[1]` on 1-based sources, named constants not `front`), -14 (additional size forms, compare with zero is `is_empty`, `size(x)[k]` one site), -15 (joins, `mapreduce(f, vcat)`, `extend` into hash containers), -16, -17, -18, -19, -23.
17. **R-OP rows.** `back` by provided direction (R-DIR-5), `insert`/`erase` at the back with `finite`, `resize`, `find` with a set, `trim`, `replace` (eager), `merge` difference/symmetric difference/includes, `set_algebra` bulk insertion, `copy` order (O2) and stream sinks, `flatten` inner `sequenced`, standalone `slice`.
18. **Sizes and units.** R-UNIT-5 (size locals absorbed into every site that uses them; last-element tests inside loops are end detection; bounds-check guards absorbed with `exact`), R-UNIT-10 (straight-line cursors), R-UNIT-11 (destructuring), R-UNIT-12 (conditional data flow breaks the chain).
19. **Axis rules.** R-DIR-5/6, R-ACC-5 (non-affine index is a jump: replaces `access: unknown`, C5), R-ACC-6, R-LOOP-3a, R-ZIP-REV for descending lockstep loops, R-SIZE-1 (`none` for provided-infinite sources), R-DISJ in the order access > size > axes > direction, R-PASS-4a, R-PAR list (`@distributed`, `pmap`).
20. **Recursion and idioms.** R-REC `finite` only without a data exit; R-IDIOM `map` for sequence appends and secondary-cursor writes, `fold` for scalar accumulators only, recursion idioms from the whole list, parallel execution does not change the idiom.
21. **Element and consumption.** R-ELEM (borrowed sub-sequences are `value`); `materialize` for a new container passed on directly.
22. **Language and files (R-LANG).** Decide the language per file by the table and the `.h` rule; never analyse `c`, `objc`, `objcpp`, `other` files; emit one `file` record per examined file (schema §3.5).
23. **Context.** R-CTX-ROLE case-insensitive (and `.playground`, `Samples`), R-CTX-VENDOR (`contrib`, `3rdparty`, `extlibs`, versioned directories), R-CTX-GEN (`Generated by <tool>`), R-CTX-COND (`context.conditional`), R-CTX-MACRO (table lists of evaluating and non-evaluating external macros; Julia unlisted external macros `undetermined`; expansion-time code is `macro: none`).
24. Write `schema_version: "2"` in site, instantiation and file records; bump the engine's major version (records of v1 and v2 engines must not be pooled).

**Mapping tables (`spec/tables/`, owned by the engine builder; requested changes)**

1. **T1 third-party sequence rows** (class and provided vector, status U unless verified): Qt `QString` (string, UTF-16 code units), `QByteArray`, `QByteArrayView`, `QStringList`/`QList<T>`/`QVector<T>` (contiguous_growable for Qt 6; Qt 5 `QList` of large types is an array of pointers: random, not contiguous), `QQueue`, `QStack`, `QMap`/`QHash`/`QSet` (sorted_map/hash_map/hash_set); methods `isEmpty`, `size`/`count`/`length`, `indexOf`, `contains`, `append`, `split` (eager), `join`; Eigen fixed-size `Matrix<T, R, C>`/`Vector3d` (fixed_array or multidim_array, extent R×C), dynamic `MatrixXd`/`VectorXd` (multidim_array/contiguous_growable without append), `SparseMatrix` (sparse_array), element access `(i)`, `(i, j)`, `[i]`, `rows()`, `cols()`, `size()`, `data()`; Boost `container::small_vector`/`static_vector` (contiguous_growable/fixed_array), `circular_buffer` (deque), `boost::prior`/`boost::next`; LLVM `ArrayRef`/`StringRef` (slice_view/string); Poco `Process::Args` (alias of `std::vector<std::string>`); RmlUi `Rml::String` (alias of `std::string`), `Rml::Vector`; ROS 1/2 message fields (`std_msgs::String::data`: string; `sensor_msgs::JointState` `name`/`position`/`velocity`/`effort`: contiguous_growable); Rust `smallvec::SmallVec`, `tinyvec::TinyVec`/`ArrayVec`, `arrayvec::ArrayVec`, `indexmap::IndexMap`/`IndexSet` (insertion_ordered_*), `bytes::Bytes`/`BytesMut` (slice_view/contiguous_growable), `zeroize::Zeroizing<T>` (transparent: the class of T), `ndarray::Array*`, `dashmap::DashMap` (hash_map), `serde_json::Map` (insertion_ordered_map or sorted_map by feature: keyed), `serde_json::Value` (not a sequence; `Value::as_array()` returns a sequence), `std::sync::mpsc::Receiver`/`crossbeam_channel::Receiver` (generator), futures `stream::iter`, `StreamExt::map`, `buffer_unordered` (`args.unordered`), `collect`; Swift swift-collections `Deque`, `OrderedSet`, `OrderedDictionary`, `Heap`, Foundation `Data` (contiguous_growable of `UInt8`), `String.components(separatedBy:)` (eager split), `trimmingCharacters(in:)` (trim, eager), `replacingOccurrences(of:with:)` (replace, eager), `addingPercentEncoding` (flat_map, text_op); Julia StaticArrays `SVector`/`MVector`/`SMatrix` (fixed_array/multidim_array, extent), OffsetArrays (`firstindex` not 1: `v[1]` is not `front`), DataStructures (`Deque`, `CircularBuffer`, `SortedDict`, `OrderedDict`), SparseArrays stdlib (`SparseMatrixCSC`, `SparseVector`: sparse_array), GeometryBasics `Point`/`Vec` (fixed_array), `Core.CodeInfo` fields `code`, `slotnames`, `slottypes` (contiguous_growable).
2. **T2 non-sequence rows** (types with members named like sequence operations): `std::function`, `boost::function` (`empty`, `clear`, `contains`), smart pointers and `QSharedPointer`/`QScopedPointer` (`get`, `data`, `reset`), `std::error_code`/`boost::system::error_code` (`clear`), Eigen `Transform`/`Isometry3d`/`Quaternion` (`rotate`, `inverse`), Qt model classes (`QSortFilterProxyModel::sort`, `QAbstractItemModel::data`), `QFile`/`QIODevice` (`size`), `std::filesystem::path`/`boost::filesystem::path` members other than iteration (`empty`, `clear`), Rust `Cell`/`RefCell` (`get`, `set`, `take`), `PathBuf` (`push`, `pop`), bitflags types (`contains`, `insert`, `remove`), nom/winnow parsers (`map`), tauri `Store` (`get`, `insert`), Swift Combine `Publisher` and NIO `EventLoopFuture` (`map`, `flatMap`, `compactMap`), SwiftUI `ForEach`, Makie `Figure`/`GridLayout` (`fig[i, j]` is layout), boost accumulators extractors (`max(acc)`, `mean(acc)`).
3. **T3 known C callees:** the ISO C standard library function names (C17 §7), usable from all four languages (C++ `<cstring>`, `<cstdio>`, `<cstdlib>`, `<cwchar>`; Rust `libc::` items of those names; Swift `Glibc`/`Darwin`; Julia `ccall` symbols).
4. **T4 macro lists:** external macros that evaluate their arguments (`log`/`tracing` macros, `anyhow!`, `bail!`, `assert_matches!`, `pretty_assertions`, Julia `Test` macros, `@threads`, `@distributed`, `@inbounds`, `@views`, `@.`, `@simd`, `@time`, `@show`, `@spawn`, BenchmarkTools `@btime`) and non-evaluating template/DSL macros (`quote!`, `html!`, `view!`, `sqlx::query!`, Julia `@sym`, `@variables`, `@formula`, `@model`, JuMP `@constraint`/`@variable`/`@objective`).
5. **T5 new classes:** `raw_buffer` (C/C++ `T*` for non-character `T`, Swift `UnsafePointer`/`UnsafeMutablePointer`, Rust raw pointers, Julia `Ptr`), `float_range` (Julia `StepRangeLen`, `LinRange`, float `StepRange` results; Swift `StrideTo`/`StrideThrough` over floating point), `sparse_array`; the rows of schema §7.4b.
6. **T6 provided-infinite and channel sources:** `TcpListener::incoming`, `UnixListener::incoming`, `RangeFrom`, `iter::repeat`, `cycle`, `Iterators.countfrom`, `Iterators.repeated` (no count), `views::iota(a)` (infinite); channels as `generator`.
7. **T7 Rust string views:** `len()`, byte-range slicing, `as_bytes()`, `is_char_boundary` select the byte view (size `exact`); keep the `chars()` row for the other `str`/`String` methods.
8. **T8 operation rows:** `std::next`/`std::prev`/`std::advance` and `boost::prior`/`boost::next` with literal counts, dereference of `begin()` and `prev(end())`, `std::string::compare(pos, n, t)`, `find_first_of`/`find_last_of`/`find_first_not_of`/`find_last_not_of`, string `operator+=`/`operator+`/`append`/`push_str`/`*`, `resize`/`resize!`, `strip`/`trim*`, eager `replace`, joins, percent-encoding and case mapping, `extend`/`insert(b, e)`/`merge!`/`merge(_:)`/`formUnion` into hash containers (`set_algebra`), `lastindex`, `axes`, `ncodeunits`, `size(A, d)`, `rows()`, `cols()`, `findall`, `only`, `@distributed`, `pmap`.
9. **T9 unordered results:** `buffer_unordered`, rayon `par_iter().collect::<HashSet<_>>()`, Swift `TaskGroup` iteration: `args.unordered: true`.
10. **T10 C++ `char*`:** keep class `string` (schema §7.1); a `char*` allocated as a byte buffer (`new char[n]`, `malloc`) is still `string` (decision kept; the provided size is `none` either way).

**Front ends (facts the v2 rules need)**

1. **F1 language and files:** report each file's language by R-LANG (extension table; for `.h`, the C++-token test and whether the repository has `.c` files) and emit file facts; never parse `.c`, `.m`, `.mm` as C++.
2. **F2 creation lengths:** for each local or field that is a source, the creating expression's length operand as a token sequence (per dimension for multidimensional constructors), declared C array/`std::array`/`[T; N]` lengths, and whether any variable of the operand is assigned, or the source structurally mutated, between creation and each loop.
3. **F3 operand kinds:** for string operations, the kind of each argument (character literal, string literal, string-typed value, character set, predicate, regex literal) and its role (pattern or constant operand).
4. **F4 loop variables:** element variables and destructured pattern names of for-each loops and comprehensions, destructuring of an induction variable in the first statement (`mm, nn = k.I`), secondary cursors (variables changed only by `±=` constant in the body and not reset), and single-assignment locals with their defining expressions.
5. **F5 implicit conversions:** Swift `&x` and array arguments passed to `Unsafe*Pointer` parameters, Julia `ccall` arguments with their declared C types, C array decay to pointer arguments; with the converted argument's first token.
6. **F6 resolution:** for every call, whether the callee is defined in the repository (file, line), in a standard library, or in a third-party module (name), and for every receiver the declared type and its origin (P3/F; at P2 when the declaration is in the same file).
7. **F7 conditional compilation:** at P0/P1 every branch, marked `conditional`; at P3/F which branches were compiled (the others are reported as not seen).
8. **F8 cursor continuation:** for an iterator, index or iteration-state variable used as a loop cursor, whether a later loop resumes it without reinitialisation and whether it is copied, compared other than with the end, or used to revisit in between.
9. **F9 guards:** comparisons of a size query with an index that subscripts the same source inside the guarded expression or block.
10. Defects of the error analyses that v2 rules depend on and that remain front-end work: C++ member-expression types at P3/F (F-P3MEMBER) and undecayed arrays (F-P3DECAY), cursors through casts and aliases (F-ALIAS); Rust macro-argument line offsets (F-MACROLINE) and unique binding ids (F-BINDID); Swift typed facts for `readLine()` (E12) and per-file coverage of the typed dump.

**Validator (`analyzers/common/validate.py`; requested changes, not made)**

1. **V-1** Accept `schema_version` `"2"` (read from `record.schema.json`; no code change needed) and the `file` record type: skip site checks for it; check `path` (ANCHOR-PATH rules) and `language`.
2. **V-2** `LANGUAGE-EXTENSION`: use the R-LANG table (accept `.ino`, `.cp`, `.h++`, `.ixx`, `.cppm`, `.inl` for `cpp`); new error `LANGUAGE-SCOPE` for a `site` record whose `language` is `c`, `objc`, `objcpp` or `other`.
3. **V-3** `ESCAPE-MODE`: no warning when `kind_family` is `loop` or `recursion` or the mode is `multi_use`.
4. **V-4** `ACCESS-CLASS` (error, v2 records): `access_class` present iff `kind_family` is `access`, and equal to the R-ACCESS table's value for the single stage's op and `args.k`.
5. **V-5** `INDEX-KIND` (error, v2 records): every `index_read`, `index_write`, `swap_elements`, `nth`, `insert`, `erase` stage of an access site has `args.k`; `front`/`back` may omit it (literal implied).
6. **V-6** `ACCESS-EARLY-EXIT` (error): access sites have `early_exit: none`. `RAW-VIEW-MODE` (error, v2): a `raw_view` site has consumption `position`.
7. **V-7** `STATUS` (error): `status_basis` present iff `site_status` is `undetermined`; for `analyzer.level` `L`, `undetermined` needs all four `status_checked` steps and a basis other than `declaration_not_read`; P3/F never use `declaration_not_read`. `not_site` records are exempt from `ANCHOR-DUP` against nothing but must not share an anchor with a `site`/`undetermined` record.
8. **V-8** `RETRAV-*` (compact profile, level L, v2): `RETRAV-TRACE` (error): every site of `kind_family` library/loop/recursion has `retraversal_with`; `RETRAV-MISSED` (warning): two traversal sites with the same `repo`, `commit`, `path` and `function` and an `input`/`inout` source with the same normalised `expr` (whitespace removed) do not share a `retraversal_group` and neither names the other in `continues`; `RETRAV-SINGLE` (error): a group with one member in the file whose `retraversal_with` names no anchor outside the file; `RETRAV-SYMMETRY` (warning): an anchor in `retraversal_with` that is in the file and is not in the same group; `RETRAV-PASSES` (error): a grouped `input`/`inout` source with `passes: single`.
9. **V-9** Compact profile (v2 labeller records): `function` and `sources[].expr` required (the RETRAV checks need them).
10. **V-10** `LOW-CONF-FIELDS` (warning): entries of `low_confidence_fields` name fields of the record.
11. **V-11** Report counts by `site_status` and by `access_class` in the JSON report.

**Comparator (`analyzers/common/compare.py`; requested changes, not made)**

1. **K-1** Conformance: compare `site_status` (absent = `site`), `access_class` (when the expected record has it), the `args.k` and `args.from_end` of index stages (paired by stage position), and treat `not_site` records as absent (also on `NOSITE` lines).
2. **K-2** Conformance: ignore instantiation records whose `site_anchor` lies on a `HELPER-SITE` line (I44, engine builder's view G3).
3. **K-3** Scan corpus files with the R-LANG table (`.ino` etc. for C++; never `.c`), so that a future `.ino` idiom can be marked; `synth-expected` writes `schema_version: "2"`.
4. **K-4** Pairwise: schema §2.3 item 9 (drop `not_site`; report detection `site`-only, `undetermined`-as-site, and the 3×3 status table; field agreement on `site`/`site` pairs and on pairs with an `undetermined` side) and item 10 (coverage misses from `file` records and, at F, files outside the compile database: X-FCOVER).
5. **K-5** Pairwise: report the primary population (traversal families) and the access family separately, the latter by `access_class`; report structure-class agreement with and without `unknown`.
6. **K-6** The legacy-label converter applies the mechanical rules of `relabel-map.md` when reading v1 labels, and marks the records whose fields need relabelling.
7. **K-7** `pilot/analysis` (owned elsewhere) must recompute the pilot figures with v2-converted labels and report them as in-sample (D-023).

### 8. Checks run for v2

- `python3 -I spec/conformance/tools/make_schema.py spec/record.schema.json`; the v1 snapshot's records and all sixteen pilot label files validate against the v2 schema (0 schema errors; warnings unchanged).
- `python3 -I spec/conformance/tools/gen_expected.py`: 198 idioms, 210 expected records, 0 check findings (schema validation of every expected record wrapped as a full v2 record, and the codebook checks listed in `catalogue.md`).
- `python3 -I spec/conformance/tools/check_markers.py`: C++ 178 site and 11 NOSITE markers, Rust 171 and 8, Swift 148 and 8, Julia 178 and 10; 0 errors.
- Compile and load: clang 18.1.3 `-std=c++23 -Wall -Wextra -fsyntax-only` on every `.cpp` and `-std=c11` on `cpp/csrc/util.c`; rustc 1.97 `--crate-type lib --emit=metadata` on every `.rs` and `--test` on `idioms.rs` (1 test passed); swiftc 6.3.2 `-typecheck -swift-version 6` on every `.swift`; Julia 1.13.4 `check.jl` (165 calls, 0 failures). No warnings.
- `analyzers/common/compare.py synth-expected` then `validate.py`: 0 errors (C++ 178, Rust 171, Swift 148, Julia 178 records); then `compare.py conformance`: all idioms pass (C++ 167/167, Rust 158/158, Swift 139/139, Julia 166/166).
- `python3 -I -m unittest discover -s analyzers/common/tests/validation`: the validator's 42 unit tests pass against the v2 schema.
- The sixteen pilot label files validate against the v2 schema unchanged (0 errors), and also after the mechanical conversion of `relabel-map.md` §2 (0 errors).

## Version 1 (2026-12-06) — frozen for the pilot

Inputs: the engine builder's `analyzers/common/codebook-issues.md` (33 issues A1–A26, B1–B7,
and table issues D1–D4), the two blind labellers' notes
(`pilot/labels/conformance/L1/notes.md`, `L2/notes.md`) with `agreement.md` and
`agreement-details.json`, and `analyzers/common/docs/validation.md` §7 (A1–A22).
Adjudication followed the coordinator's rule: where both labellers and the engine agreed
against an expected record, the record changed unless all three misread the rule text (then
the text was rewritten); a rule-versus-example conflict was decided on R-REQ-0 and the other
side fixed; no conflict was settled by a special case for one idiom.

### 0. Summary

- **Record format** (`schema.md`, `record.schema.json`): only additive changes, all backward
  compatible: `schema_version` accepts `"1"` (v1 records) and still `"0"`; new optional site
  field `confidence` (`high`/`medium`/`low`). No field was removed, renamed or narrowed. v0
  records stay schema-valid; some of their *values* differ from what v1 rules give (§5).
- **Notation**: the Δ notation allows at most one value per axis (`exact` implies finite);
  `tools/gen_expected.py` now rejects two values on one axis. This was the cause of five
  wrong expected records (B1).
- **Rules changed** (codebook v1): R-REQ-MIN rewritten as steps M1–M6, and the R-OP
  `required_min` column re-derived from it; R-ORDER rewritten as ordered steps O1–O7
  (positional outputs order-free, access sites order-free, count-based selection sequenced,
  unknown accumulator types sequenced for library folds as for loops, nested order-free loops
  order-free); R-UNIT-3 (accesses through an inner loop's variable after the loop),
  R-UNIT-6 (both producer and consumer carry the position requirement; "held position"
  defined), new R-UNIT-8 (position arithmetic inside a subscript is one access site),
  R-CANON-6 (binary transform and multi-source broadcast are `zip, map`), R-CANON-14
  (Julia one-argument `count`), R-EXIT (binary search and sorted intersection `data`;
  variable-end slice `count`; access sites `none`), R-PROP (eager stages inside a site),
  R-PAR (all sources, sinks included), R-LOOP-4 (size-derived bounds; reversed index
  ranges), R-IDIOM (`count` includes unconditional counters; recursion idioms),
  R-CTX-GENERIC (`declared` for unconstrained parameters; inline generic lambdas),
  R-SCOPE (container itself and collected element references are not escapes),
  R-SCOPE-TEXT (decided by the argument's kind; pattern is a source), §6 (P0/P1 versus
  labellers), worked examples W11, W14, W15 fixed. Schema: anchor of constructor stages
  (`R-ANCHOR-7`), meaning of "drives" for `comprehension`/`broadcast`, roles, `form:
  in_place` for writes into existing sink storage, `materialize` for back-inserted locals,
  resolution keys and `L`, needed-capability class (§4.5), matching details (§2.3 items
  5–8), conformance file conventions (§8), table rows D1–D4.
- **Expected records**: 25 of 119 lines of `expected.jsonl` changed, i.e. 78 (record,
  language) pairs (§5 lists every one with old and new values). For C++ and Julia, 43 of the
  changed pairs touch fields both labellers recorded; **30 of those 43 now agree with both
  labellers**. The other 13 pairs are: six from the generator bug, where L1 had copied the
  ill-formed notation and L2 agrees with v1 (I11, I28, I75, I96 C++; I28, I75 Julia); two
  for I12, where the labellers split on `required_min.order`; and five (I31 C++, I66 C++ and
  Julia, I103 C++ and Julia) where v1 deliberately follows the literal order rule against
  both labellers (J24, explained under B5).
- Checks: `tools/gen_expected.py` (schema validation and codebook checks: 0 findings),
  `tools/check_markers.py` (0 errors), `analyzers/common/validate.py` on the records
  synthesised from the expected file (0 errors in all four languages; one pre-existing
  `RES-PARTLY-UNKNOWN` warning per language from the all-unknown `declared` vectors, two
  in Swift), `analyzers/common/compare.py conformance` with those records: C++ 105/105,
  Rust 96/96, Swift 85/85, Julia 95/95 idioms pass; the validator's unit tests (41) still
  pass against the v1 JSON schema. The implementation files were not changed.

### 1. Engine builder's codebook issues (A1–A26)

| # | Issue (short) | Resolution | Expected records changed |
|---|---|---|---|
| A1 | Δ notation with two size values; generator kept the last | **Rule changed** (Δ notation: one value per axis; five rows rewritten to `exact`) and **generator fixed** (rejects two values per axis) | I11, I28, I75, I78, I96 (`finite` → `exact`) |
| A2 | R-REQ-MIN derivation vs R-OP `required_min` column | **Rule changed**: R-REQ-MIN rewritten as M1–M6 so that the derivation reproduces the table's intent (rearrangements keep `multi` and need only `swap`; algorithmic `exact` drops to `none` when the site is not exhaustive; `raw_view` keeps `exact`); the column was re-derived (it changes for `ends_with`, stable partition, buffered sort with a key, index read with an absorbed size). The engine's `ENGINE-REQMIN-TABLE` behaviour is now the rule, except that the column follows M6 for order (buffered sort with a key keeps `sequenced`) | I11 (Swift, Julia), I12, I14, I15, I54, I68.b, I69, I75 (sink), I96 (Julia) |
| A3 | Loop nest bounded by `size/cols` (I57/I58) | **Rule changed** (R-LOOP-4): a bound derived from the source's size that reaches the end is end detection (`early_exit: none`, `finite`). Engine: switch on the `bound.from_size_of` reading | none (the expected records already used this reading; the engine's literal reading changes) |
| A4 | Insertion-sort write after the inner loop | **Kept, text clarified** (R-UNIT-3: an access whose subscript uses a loop's induction variable belongs to that loop, also after it ends) | none |
| A5 | Position requirement on producer and consumer | **Kept, text clarified** (R-UNIT-6: both sites carry it; not double counting; "held position" defined) | none |
| A6 | W14 vs R-ORDER positional writes; zip-for-each | **Example changed** (W14 now `none`), rule rewritten (O2: positional element-wise outputs are order-free for all inputs, zip partners included; O5: zip into a non-positional result, e.g. I26, stays `sequenced`) | none |
| A7 | R-IDIOM `count` (I65 vs C++ I91) | **Rule changed**: `count` covers conditional and unconditional counters | I91 (C++, Swift: `idiom` null → `count`) |
| A8 | `drop` before an order-free fold (I66) | **Rule kept and made explicit** (O5: selection by count or from an end makes the site `sequenced` whatever the terminal; R-REQ-0: a different multiset reaches the fold); applied consistently to `step` and `slice` | I31, I66, I103 (`none` → `sequenced`); see B5 |
| A9 | Two searches of one string share a retraversal group | **Expected changed** (literal R-PASS-2) | I72.a, I72.b |
| A10 | `declared` for unconstrained parameters | **Rule clarified, expected changed**: `declared` (all `unknown`) and `declared_native: "unconstrained"` | I95 (C++, Julia; Swift gets its `RandomAccessCollection` vector), I96 (C++, Julia) |
| A11 | R-CANON-13 on Rust I91 | **Expected changed** (override removed: `count`) | I91 (Rust) |
| A12 | Order with unknown element type | **Rule changed** (O6): not shown integer/boolean → `sequenced`, for library folds as for loops. **Engine change**: library folds/min_max with unknown element type give `sequenced`, not `unknown` | I94 (Julia: `none` → `sequenced`) |
| A13 | §6 "not a site" applied to P0/P1 | **Rule clarified**: the §6 rule is for labellers; P0/P1 keep unconfirmed candidates (the engine's behaviour) | none |
| A14 | R-PAR on sinks | **Rule changed** to "every source, sinks included" (as the engine and the expected records) | none |
| A15 | Escaping lazy pipelines and size | **Rule clarified** (R-SCOPE: `size: none` unless a stage of the site exhausts the source) | none |
| A16 | R-PROP vs R-UNIT-1 for eager stages | **Rule changed**: one expression is one site; an eager intermediate absorbs downstream capability needs except order, and contributes `finite` and its own row. **Engine change**: do not stop at the first eager stage for order; propagate the downstream order dependence through it | none (Julia I31 changes for O5, not for this) |
| A17 | `early_exit` for variable-end slices | **Rule clarified** (R-EXIT lists it: `count`) | none |
| A18 | Binary search with unknown provided access | **Kept** (R-ACC-CONV applies, as the engine does) | none |
| A19 | Idiom for recursion | **Rule clarified** (R-IDIOM: `fold` for head ⊕ recursion on the rest, `null` for split recursion; one `for_each` terminal stage) | none |
| A20 | Julia `count(itr)` | **Rule changed** (R-CANON-14 exception by meaning) | none |
| A21 | Anchor of constructor stages | **Schema changed** (`R-ANCHOR-7`: type-name token) | none |
| A22 | `find` vs `search_subseq` needs the argument | **Rule changed** (R-SCOPE-TEXT: decided by the argument's kind; front ends report it; the pattern is a second source) | I72 (pattern source added) |
| A23 | Collected element references and escapes | **Rule clarified** (R-SCOPE: not an escape; `element: reference`) | none |
| A24 | Anchor of body accesses that are method calls | **Rule clarified** (R-UNIT-3 refers to §2.2: name token) | none |
| A25 | Kind after canonicalisation and merging | **Kept, text clarified** (§5.1: after R-UNIT-2 and canonicalisation) | none |
| A26 | Outer loop driving an order-free inner loop | **Rule changed** (O6: an inner loop whose body is order-insensitive keeps the outer body order-insensitive, recursively). **Engine change** accordingly | I56.a, I109.a (`sequenced` → `none`) |

### 2. Engine builder's suspected expected-record errors (B1–B7)

| # | Idioms | Resolution |
|---|---|---|
| B1 | I11, I28, I75, I78, I96 `required.size` | **Expected wrong (generator bug)** → corrected to `exact` (A1) |
| B2 | I12, I14, I15, I54, I69 `required_min` | **Codebook** reconciled (A2); expected records now equal the re-derived column and the engine's output, and agree with both labellers except I12's `order` (L1 kept `sequenced`, L2 dropped it; M6 keeps it) |
| B3 | Rust I91 ops | **Expected wrong** → `count` (A11) |
| B4 | I65 / C++ I91 idiom | **Codebook** (A7): both are `count`; C++ and Swift I91 changed; I65 unchanged |
| B5 | I66 `required.order` | **Expected wrong under the literal rule; rule confirmed** (A8). Both labellers had recorded `none`, agreeing with v0's expected record. Decided on R-REQ-0: if the source enumerated its elements in another order, dropping the first and last would sum a different multiset. Extended to `step` (I31) and `slice` (I103) for consistency (O5). Listed as judgement J24 so that the pilot measures agreement on it |
| B6 | I72 `retraversal_group` | **Expected wrong** → group `g1` (A9) |
| B7 | I95/I96 `declared`; I57/I58 bounds | I95/I96: **expected incomplete** → `declared` added (A10). I57/I58: **codebook** clarified in favour of the expected records and both labellers' main reading (A3) |
| note | I35 `inner_required` | The engine note says the expected record lacks it; it is present in v0 and v1 (`inner_required: Δ{finite}`). No change |

### 3. Mapping-table issues (D1–D4) — corrections requested in `spec/tables/` (owned by the engine builder)

| # | Entry | Requested table value (schema §7 updated accordingly) |
|---|---|---|
| D1 | C++ `const char*` | mutation `[]` (a pointer to `const char` permits no writes); `char*` keeps `swap, assign` |
| D2 | Rust `String`/`&str` methods selecting neither `chars()` nor `bytes()` | the `chars()` row (element unit `scalar`), as the table already does; now stated in schema §7.2 |
| D3 | C++ `std::ranges::subrange` of contiguous iterators | class `slice_view`, values of the `std::span` row, status U (schema §7.1 row added) |
| D4 | Adaptor rows missing from the schema | keep the table's U rows; schema §7.2 now points to the probe table and states that missing adaptor rows are filled with status U (`chunk_by_view`: size `finite`, not sized) |

### 4. Labeller-reported conflicts

Items are the numbered points of `L1/notes.md` (L1-n) and `L2/notes.md` (L2-n).

| Items | Conflict | Resolution |
|---|---|---|
| L1-1, L2-2 | W14 vs R-ORDER-1/3; zip; eager broadcast `v .+ 1` | W14 changed (O2, `none`); zip partners in positional outputs order-free (O2, J23); an eager map whose output is the site's result is `sequenced` (O4) while `out[i] = f(a[i])` is not: different results (a new sequence in source order vs. positional writes), kept and explained in O2/O4 |
| L1-2, L2-1 | R-OP `required_min` vs R-REQ-MIN (buffered sort, reverse, raw view, binary search, absorbed size) | R-REQ-MIN rewritten (M1–M6), column re-derived (A2). In-place reverse keeps `multi` in `required_min` although `required` is `single` + `double_ended`: stated explicitly (alternative lattice points) |
| L1-3, L2-7 | Escapes when the container is returned; collected element pointers | R-SCOPE and schema `escapes` reworded: neither is an escape (both labellers' choice; no record changed) |
| L1-4, L2-17 | Position requirement counted twice (I06, I15) | R-UNIT-6: both sites carry it by design (A5); no record changed |
| L1-5, L2-19 | Julia `s[nextind(s, 0, k)]`: one site or two | New R-UNIT-8: one access site (L2's reading, v0's expected record); L1 recorded two |
| L1-6, L2-5 | R-PASS-2 on nested loops; insertion sort split; `restartable` in `required_min` | R-UNIT-3 clarified (A4); outer loop of a nest over the same source gets `restartable` (literal R-PASS-2, both labellers); M4 keeps `restartable` for write-behind (both labellers) → I68.b changed |
| L1-7, L2-4 | Eager row gives `finite` to `take` over an infinite source | R-OP eager row: `+finite` only if exhaustive (both labellers' reading; no record changed) |
| L1-8, L2-6 | R-ORDER-2 with unknown element types (I93, I94) | O6: `sequenced` when not shown integer/boolean, library and loops alike (A12); Julia I94 changed; codebook §8.6 records the language difference as a property of the code |
| L1-9, L2-20 | R-CANON-14 and Julia `count(itr)` | Exception by meaning (A20) |
| L1-10, L2-9 | Anchor of constructor-collect stages | `R-ANCHOR-7` (type name; both labellers' choice) |
| L1-11, L2-3 | I57/I58 bounds from `size/cols` | R-LOOP-4 (A3) |
| L1-12, L2-10, L2-11 | Kind of generator pipelines; kind with `uses` | §5.1 defines "drives" (the comprehension's value is the result); `uses` ⇒ `pipeline` stated |
| L1-13 | Vocabulary gaps: form for writes into existing sink storage (I75), consumption for back_inserter (I74), sink vs inout, recursion op/idiom/order, `early_exit` for binary search and accesses, raw pointer consumption, reversed index range | `form: in_place` covers sink storage (schema §3.1); `materialize` for back-inserted locals (I74 changed); roles defined (schema §3.2); recursion: one `for_each` terminal stage, R-IDIOM recursion clause, order by R-ORDER; binary search `early_exit: data` (I14, I15 changed), access sites `none`; raw view passed on: `lazy_escape` (kept); reversed index range = shape (R-LOOP-4) |
| L1-14 | I61 W9 vs R-POS-1; I26 zip; Julia I31 eager; Julia I87 key; generic lambdas; `slide` contiguous; I36; idiom matches | R-POS-1 and R-UNIT-6 define a held position (W9 stands); I26 stays `sequenced` (O5); Julia I31 by R-PROP + O5 (`sequenced`, same as C++ now); I87: a key is a scalar (J19 stands; R-RESULT concerns positions); inline generic lambdas take the stage's class (R-CTX-GENERIC, J25); `slide` passed to a folding lambda is not "passed on as a slice" (kept); I36 kept; idiom for I17 etc. kept as labelled |
| L1-15 | Non-sites | Agree with expected; no change |
| L2-8 | Raw view passed to a project function: `lazy_escape` or `position` | `lazy_escape` (schema §5.4 unchanged; L1's reading) |
| L2-12 | `early_exit` for bisection and single accesses | R-EXIT: `data` for every binary search; access sites `none` (I14, I15 changed) |
| L2-13 | Role for write-only targets | Schema §3.2 defines `sink` (written without reading, or appended to) vs `inout` (read and modified, and every structural operation); both labellers' usage |
| L2-14 | Form for transform into an existing output | `in_place` (L2's choice) |
| L2-15 | Stage op and idiom for recursion | One `for_each` terminal stage; R-IDIOM recursion clause (`fold` for I77: the labellers' `null` differs, see open-questions Q24) |
| L2-16 | R-PAR scope | All sources, sinks included (A14); both labellers had applied it to inputs only; the expected records are unchanged on this point |
| L2-18 | I61 W9 vs R-POS-1 | As L1-14 |
| L2-21 | Julia I31 eager vs C++ lazy | R-PROP (eager intermediate) + O5: both now `Δ{finite, sequenced}` |
| L2-22 | I72 pattern as a source | R-SCOPE-TEXT: the pattern is a second source (both labellers) → I72 changed |
| L2-23 | Generic lambdas (I32/I34) class `unknown`; comprehension body as closure | R-CTX-GENERIC: inline generic lambdas take the stage's class (`slice_view`, expected unchanged; both labellers wrote `unknown`: J25); a comprehension body is a closure for R-UNIT-4 (L2's reading, now stated) |
| L2-24 | `slide(k)` and `+contiguous` | Kept: only a window passed on as a slice (to a callee that needs contiguous storage) adds `contiguous` |
| L2-25 | W15 / R-ZIP-REV notation | Notation fixed (A1); W15 rewritten |
| both (agreement-details) | I74 `early_exit` | `data` (R-EXIT: sorted intersection stops when the data exhaust one input) → I74 changed |
| both (agreement-details) | I79 ops `zip, map` (C++ binary transform, Julia broadcast) | R-CANON-6 extended → I79 changed |
| both (agreement-details) | I82 sink | R-UNIT-3 already makes the pushed-to array a sink of the loop; v0's expected record omitted it → I82 changed (also `idiom: map`) |
| both (agreement-details) | I106 Julia `pop!` returns the element | Consumption `scalar` (also Rust `pop`); codebook §8.7 → I106 changed |
| both (agreement-details) | I75 sink requirement (R-PAR) | Kept (A14); the engine agrees with the expected record, so the adjudication rule did not apply; text rewritten |
| both (agreement-details) | I12 / I11 / I96 Julia `required_min` (`swap`, `multi`) | Changed (A2) |

### 5. Validation ambiguities (validation.md §7)

| # | Ambiguity | Resolution in the spec |
|---|---|---|
| A1 | Forms compared for whose stages | Schema §8 item 2: positions where either side is `terminal` or `in_place`; length mismatch disagrees (tool's resolution adopted) |
| A2 | Place of `L` among levels | Schema §6: `L` is off the ladder; labellers report `L` or `unknown`; ladder analyzers never `L` (adopted) |
| A3 | Resolution keys; unknown for vectors | Schema §6 lists the keys and defines unknown for multi-valued fields (adopted) |
| A4 | Placement of instantiation records | Schema §2.3 item 5: by `instantiated_at`, fallback `site_anchor` (adopted) |
| A5 | Records on unmarked lines | Schema §2.3 item 8: reported, attributed to the enclosing idiom (adopted; failing them stays a tool option) |
| A6 | Several markers on one line | Schema §2.3 item 8: pairing that maximises agreeing fields (adopted) |
| A7 | Needed-capability classes vs axes | Schema §4.5 (new) defines the derivation (adopted unchanged) |
| A8 | Whose context filters | Schema §2.3 item 6: each side its own (adopted) |
| A9 | Per-family precision/recall on family disagreement | Schema §2.3 item 6 (adopted) |
| A10 | Duplicate anchors | Schema §2.3 item 7 (adopted) |
| A11 | Absent optional fields | Schema §8: defaults listed (adopted) |
| A12 | `site_id` byte offset vs line/column | Kept out of the spec: a sampling-design matter (`design.md`); records keep line and byte column only |
| A13 | Equal allocation with small classes | Sampling design, not the spec; no change |
| A14 | Cross-sample duplicate files | Sampling design, not the spec; vendored/generated flags as defined in R-CTX-VENDOR/GEN |
| A15 | Function spans for sample B | Records carry the optional `function` name only; spans are out of the v1 record format (not needed by any rule); no change |
| A16 | Agreement statistics | Not a spec matter; open-questions points to `prior-work` S9 |
| A17 | Variance formula details | Not a spec matter |
| A18 | `repo` canonicalisation | Schema §3 `repo` unchanged; the tool's convention (registry units use `unit_key`) is recorded here as accepted |
| A19 | Mutation summary with an unknown source | Schema §6 "Unknown" paragraph (adopted) |
| A20 | `kind_family: null` with `kind` in I79; `idiom_field` key | Schema §8 file conventions (adopted) |
| A21 | No slot for confidence | New optional field `confidence` (record format, additive) |
| A22 | Build status in sample A | Sampling design, not the spec; no change |

### 6. Instructions for the engine (v1)

1. Δ parsing: one value per axis; treat any `exact, finite` in older tables as `exact`.
2. `required_min`: implement M1–M6 (codebook R-REQ-MIN) for every site; drop
   `ENGINE-REQMIN-TABLE`. "Semantic exact" = op `size`, or a size absorbed into an index or
   offset (R-UNIT-5); every other `exact` is algorithmic. Rearrangement = op in {`sort`,
   `partition`, `rotate`, `reverse`, `shuffle`, `select`, `heap`} with form `in_place`.
3. Order: implement O1–O7 in that order; unknown accumulator/element type → `sequenced`
   (library and loops); nested loops recursive order-freeness; access sites `none`;
   count-based selection stages (`take`, `drop`, `drop_last`, `step`, `slice`, `window`,
   `chunk`, `group`, adjacent `dedup`, `take_while`, `drop_while`) `sequenced`; `nth` used
   as "element at offset" is an access-like terminal (`none`).
4. Eager intermediates: do not stop requirement propagation for order at the first eager
   stage; do stop it for the other axes; add `finite` for the eager stage.
5. `early_exit`: `data` for every `binary_search` and sorted `merge` intersection; `count`
   for slices with a variable upper bound; `none` for access sites.
6. R-LOOP-4: bounds whose expression contains the source's size query (directly or via a
   local) and that reach the end → end detection.
7. R-IDIOM `count`: conditional or unconditional counters.
8. R-CANON-6: binary transform and multi-source broadcast/map → `zip, map`.
9. R-CANON-14: Julia one-argument `count` is `count` with a predicate.
10. R-SCOPE-TEXT: decide `find` vs `search_subseq` from the argument kind; emit the pattern
    as a second source with `Δ{multi, sequenced}`.
11. R-CTX-GENERIC: emit `declared` (all unknown) + `declared_native: "unconstrained"` for
    unconstrained parameters; inline generic lambdas take the stage's element class and are
    not generic definitions.
12. R-PAR: all sources (unchanged behaviour). R-UNIT-6: both sites (unchanged).
13. Write `schema_version: "1"`.

### 7. Expected records changed (old → new), per idiom, record and language

Format: field path, then old → new. Source keys are `src[role/class#i]` with sources sorted
by role, class and required vector; `n_sources` is the number of sources. "both labellers
agree" / "not both labellers" is given for C++ and Julia pairs where both labellers
recorded the changed fields (`tools/diff_expected.py`).

- **I11.a [cpp]** — not both labellers: `src[inout/contiguous_growable#0].required`: Δ{multi, reverse_step, random, finite, swap} → Δ{multi, reverse_step, random, exact, swap}
- **I11.a [rust]**: `src[inout/contiguous_growable#0].required`: Δ{multi, reverse_step, random, finite, swap} → Δ{multi, reverse_step, random, exact, swap}
- **I11.a [swift]**: `src[inout/contiguous_growable#0].required_min`: Δ{finite, assign} → Δ{multi, finite, swap}
- **I11.a [julia]** — both labellers agree: `src[inout/contiguous_growable#0].required_min`: Δ{finite, assign} → Δ{multi, finite, swap}
- **I12.a [cpp]** — not both labellers: `src[inout/contiguous_growable#0].required_min`: Δ{finite, sequenced, assign} → Δ{multi, finite, sequenced, swap}
- **I12.a [rust]**: `src[inout/contiguous_growable#0].required_min`: Δ{finite, sequenced, assign} → Δ{multi, finite, sequenced, swap}
- **I12.a [swift]**: `src[inout/contiguous_growable#0].required_min`: Δ{finite, sequenced, assign} → Δ{multi, finite, sequenced, swap}
- **I12.a [julia]** — not both labellers: `src[inout/contiguous_growable#0].required_min`: Δ{finite, sequenced, assign} → Δ{multi, finite, sequenced, swap}
- **I14.a [cpp]** — both labellers agree: `early_exit`: none → data; `src[input/contiguous_growable#0].required_min`: Δ{finite, sorted} → Δ{sorted}
- **I14.a [rust]**: `early_exit`: none → data; `src[input/contiguous_growable#0].required_min`: Δ{finite, sorted} → Δ{sorted}
- **I14.a [julia]** — both labellers agree: `early_exit`: none → data; `src[input/contiguous_growable#0].required_min`: Δ{finite, sorted} → Δ{sorted}
- **I15.a [cpp]** — both labellers agree: `early_exit`: none → data; `src[input/contiguous_growable#0].required_min`: Δ{multi, finite, equality, sorted} → Δ{multi, equality, sorted}
- **I15.a [rust]**: `early_exit`: none → data; `src[input/contiguous_growable#0].required_min`: Δ{multi, finite, equality, sorted} → Δ{multi, equality, sorted}
- **I15.a [julia]** — both labellers agree: `early_exit`: none → data; `src[input/contiguous_growable#0].required_min`: Δ{multi, finite, equality, sorted} → Δ{multi, equality, sorted}
- **I28.a [cpp]** — not both labellers: `src[input/contiguous_growable#0].required`: Δ{reverse_only, finite, sequenced} → Δ{reverse_only, exact, sequenced}; `src[input/contiguous_growable#1].required`: Δ{reverse_only, finite, sequenced} → Δ{reverse_only, exact, sequenced}
- **I28.a [rust]**: `src[input/contiguous_growable#0].required`: Δ{reverse_only, finite, sequenced} → Δ{reverse_only, exact, sequenced}; `src[input/contiguous_growable#1].required`: Δ{reverse_only, finite, sequenced} → Δ{reverse_only, exact, sequenced}
- **I28.a [julia]** — not both labellers: `src[input/contiguous_growable#0].required`: Δ{reverse_only, finite, sequenced} → Δ{reverse_only, exact, sequenced}; `src[input/contiguous_growable#1].required`: Δ{reverse_only, finite, sequenced} → Δ{reverse_only, exact, sequenced}
- **I31.a [cpp]** — not both labellers: `src[input/contiguous_growable#0].required`: Δ{finite} → Δ{finite, sequenced}; `src[input/contiguous_growable#0].required_min`: Δ{finite} → Δ{finite, sequenced}
- **I31.a [rust]**: `src[input/contiguous_growable#0].required`: Δ{finite} → Δ{finite, sequenced}; `src[input/contiguous_growable#0].required_min`: Δ{finite} → Δ{finite, sequenced}
- **I31.a [julia]** — both labellers agree: `src[input/contiguous_growable#0].required`: Δ{finite} → Δ{finite, sequenced}; `src[input/contiguous_growable#0].required_min`: Δ{finite} → Δ{finite, sequenced}
- **I54.a [cpp]** — both labellers agree: `src[input/contiguous_growable#0].required_min`: Δ{finite, sorted} → Δ{sorted}
- **I54.a [rust]**: `src[input/contiguous_growable#0].required_min`: Δ{finite, sorted} → Δ{sorted}
- **I54.a [swift]**: `src[input/contiguous_growable#0].required_min`: Δ{finite, sorted} → Δ{sorted}
- **I54.a [julia]** — both labellers agree: `src[input/contiguous_growable#0].required_min`: Δ{finite, sorted} → Δ{sorted}
- **I56.a [cpp]** — both labellers agree: `src[input/contiguous_growable#0].required`: Δ{finite, sequenced} → Δ{finite}; `src[input/contiguous_growable#0].required_min`: Δ{finite, sequenced} → Δ{finite}
- **I56.a [rust]**: `src[input/contiguous_growable#0].required`: Δ{finite, sequenced} → Δ{finite}; `src[input/contiguous_growable#0].required_min`: Δ{finite, sequenced} → Δ{finite}
- **I56.a [swift]**: `src[input/contiguous_growable#0].required`: Δ{finite, sequenced} → Δ{finite}; `src[input/contiguous_growable#0].required_min`: Δ{finite, sequenced} → Δ{finite}
- **I56.a [julia]** — both labellers agree: `src[input/contiguous_growable#0].required`: Δ{finite, sequenced} → Δ{finite}; `src[input/contiguous_growable#0].required_min`: Δ{finite, sequenced} → Δ{finite}
- **I66.a [cpp]** — not both labellers: `src[input/contiguous_growable#0].required`: Δ{finite} → Δ{finite, sequenced}; `src[input/contiguous_growable#0].required_min`: Δ{finite} → Δ{finite, sequenced}
- **I66.a [rust]**: `src[input/contiguous_growable#0].required`: Δ{finite} → Δ{finite, sequenced}; `src[input/contiguous_growable#0].required_min`: Δ{finite} → Δ{finite, sequenced}
- **I66.a [swift]**: `src[input/contiguous_growable#0].required`: Δ{finite} → Δ{finite, sequenced}; `src[input/contiguous_growable#0].required_min`: Δ{finite} → Δ{finite, sequenced}
- **I66.a [julia]** — not both labellers: `src[input/contiguous_growable#0].required`: Δ{finite} → Δ{finite, sequenced}; `src[input/contiguous_growable#0].required_min`: Δ{finite} → Δ{finite, sequenced}
- **I68.b [cpp]** — both labellers agree: `src[inout/contiguous_growable#0].required_min`: Δ{sequenced, assign} → Δ{restartable, sequenced, assign}
- **I68.b [rust]**: `src[inout/contiguous_growable#0].required_min`: Δ{sequenced, assign} → Δ{restartable, sequenced, assign}
- **I68.b [swift]**: `src[inout/contiguous_growable#0].required_min`: Δ{sequenced, assign} → Δ{restartable, sequenced, assign}
- **I68.b [julia]** — both labellers agree: `src[inout/contiguous_growable#0].required_min`: Δ{sequenced, assign} → Δ{restartable, sequenced, assign}
- **I69.a [cpp]** — both labellers agree: `src[input/contiguous_growable#0].required_min`: Δ{contiguous, finite, reference} → Δ{contiguous, exact, reference}
- **I69.a [rust]**: `src[input/contiguous_growable#0].required_min`: Δ{contiguous, finite, reference} → Δ{contiguous, exact, reference}
- **I69.a [swift]**: `src[input/contiguous_growable#0].required_min`: Δ{contiguous, finite, reference} → Δ{contiguous, exact, reference}
- **I69.a [julia]** — both labellers agree: `src[input/contiguous_growable#0].required_min`: Δ{contiguous, finite, reference} → Δ{contiguous, exact, reference}
- **I72.a [cpp]** — both labellers agree: `consumption`: ('position', None) → ('scalar', None); `n_sources`: 1 → 2; `retraversal_group`: None → g1; `src[input/string#1].required`: None → Δ{multi, sequenced}; `src[input/string#1].required_min`: None → Δ{sequenced}
- **I72.a [rust]**: `consumption`: ('position', None) → ('scalar', None); `n_sources`: 1 → 2; `retraversal_group`: None → g1; `src[input/string#1].required`: None → Δ{multi, sequenced}; `src[input/string#1].required_min`: None → Δ{sequenced}
- **I72.a [swift]**: `consumption`: ('position', None) → ('scalar', None); `n_sources`: 1 → 2; `retraversal_group`: None → g1; `src[input/string#1].required`: None → Δ{multi, sequenced}; `src[input/string#1].required_min`: None → Δ{sequenced}
- **I72.a [julia]** — both labellers agree: `consumption`: ('position', None) → ('scalar', None); `n_sources`: 1 → 2; `retraversal_group`: None → g1; `src[input/string#1].required`: None → Δ{multi, sequenced}; `src[input/string#1].required_min`: None → Δ{sequenced}
- **I72.b [cpp]** — both labellers agree: `consumption`: ('position', None) → ('scalar', None); `n_sources`: 1 → 2; `retraversal_group`: None → g1; `src[input/string#1].required`: None → Δ{multi, sequenced}; `src[input/string#1].required_min`: None → Δ{sequenced}
- **I72.b [rust]**: `consumption`: ('position', None) → ('scalar', None); `n_sources`: 1 → 2; `retraversal_group`: None → g1; `src[input/string#1].required`: None → Δ{multi, sequenced}; `src[input/string#1].required_min`: None → Δ{sequenced}
- **I72.b [swift]**: `consumption`: ('position', None) → ('scalar', None); `n_sources`: 1 → 2; `retraversal_group`: None → g1; `src[input/string#1].required`: None → Δ{multi, sequenced}; `src[input/string#1].required_min`: None → Δ{sequenced}
- **I72.b [julia]** — both labellers agree: `consumption`: ('position', None) → ('scalar', None); `n_sources`: 1 → 2; `retraversal_group`: None → g1; `src[input/string#1].required`: None → Δ{multi, sequenced}; `src[input/string#1].required_min`: None → Δ{sequenced}
- **I74.a [cpp]** — both labellers agree: `consumption`: ('in_place', None) → ('materialize', 'contiguous_growable'); `early_exit`: none → data
- **I74.a [rust]**: `early_exit`: none → data
- **I75.a [cpp]** — not both labellers: `src[input/contiguous_growable#0].required`: Δ{multi, random, finite} → Δ{multi, random, exact}; `src[sink/contiguous_growable#1].required_min`: Δ{finite, assign} → Δ{assign}
- **I75.a [julia]** — not both labellers: `src[input/contiguous_growable#0].required`: Δ{multi, random, finite} → Δ{multi, random, exact}; `src[sink/contiguous_growable#1].required_min`: Δ{finite, assign} → Δ{assign}
- **I78.a [cpp]** — both labellers agree: `src[input/slice_view#0].required`: Δ{multi, random, finite} → Δ{multi, random, exact}
- **I78.a [rust]**: `src[input/slice_view#0].required`: Δ{multi, random, finite} → Δ{multi, random, exact}
- **I78.a [swift]**: `src[input/slice_view#0].required`: Δ{multi, random, finite} → Δ{multi, random, exact}
- **I78.a [julia]** — both labellers agree: `src[input/contiguous_growable#0].required`: Δ{multi, random, finite} → Δ{multi, random, exact}
- **I79.a [cpp]** — both labellers agree: `forms`: ('in_place',) → ('lazy', 'in_place'); `ops`: ('map',) → ('zip', 'map')
- **I79.a [julia]** — both labellers agree: `forms`: ('in_place',) → ('lazy', 'in_place'); `ops`: ('map',) → ('zip', 'map')
- **I82.a [julia]** — both labellers agree: `idiom_field`: None → map; `mutation`: none → append; `n_sources`: 1 → 2; `src[sink/contiguous_growable#1].required`: None → Δ{append}; `src[sink/contiguous_growable#1].required_min`: None → Δ{append}
- **I91.a [cpp]** — both labellers agree: `idiom_field`: None → count
- **I91.a [rust]**: `forms`: ('lazy', 'terminal') → ('terminal',); `ops`: ('filter', 'count') → ('count',)
- **I91.a [swift]**: `idiom_field`: None → count
- **I94.a [julia]** — both labellers agree: `src[input/unknown#0].required`: Δ{finite} → Δ{finite, sequenced}; `src[input/unknown#0].required_min`: Δ{finite} → Δ{finite, sequenced}
- **I95.a [cpp]**: `src[input/unknown#0].declared`: None → Δ{unknown, unknown, unknown, unknown, unknown, unknown, unknown, unknown, unknown}
- **I95.a [swift]**: `src[input/unknown#0].declared`: None → Δ{multi, reverse_step, random, exact, ordered, unknown, unknown, unknown}
- **I95.a [julia]**: `src[input/unknown#0].declared`: None → Δ{unknown, unknown, unknown, unknown, unknown, unknown, unknown, unknown, unknown}
- **I96.a [cpp]** — not both labellers: `src[inout/unknown#0].declared`: None → Δ{unknown, unknown, unknown, unknown, unknown, unknown, unknown, unknown, unknown}; `src[inout/unknown#0].required`: Δ{multi, reverse_step, random, finite, swap} → Δ{multi, reverse_step, random, exact, swap}
- **I96.a [julia]** — both labellers agree: `src[inout/unknown#0].declared`: None → Δ{unknown, unknown, unknown, unknown, unknown, unknown, unknown, unknown, unknown}; `src[inout/unknown#0].required_min`: Δ{finite, assign} → Δ{multi, finite, swap}
- **I103.a [cpp]** — not both labellers: `src[input/contiguous_growable#0].required`: Δ{random} → Δ{random, sequenced}; `src[input/contiguous_growable#0].required_min`: Δ{} → Δ{sequenced}
- **I103.a [rust]**: `src[input/contiguous_growable#0].required`: Δ{random} → Δ{random, sequenced}; `src[input/contiguous_growable#0].required_min`: Δ{} → Δ{sequenced}
- **I103.a [swift]**: `src[input/contiguous_growable#0].required`: Δ{random} → Δ{random, sequenced}; `src[input/contiguous_growable#0].required_min`: Δ{} → Δ{sequenced}
- **I103.a [julia]** — not both labellers: `src[input/contiguous_growable#0].required`: Δ{random} → Δ{random, sequenced}; `src[input/contiguous_growable#0].required_min`: Δ{} → Δ{sequenced}
- **I106.a [rust]**: `consumption`: ('in_place', None) → ('scalar', None)
- **I106.a [julia]** — both labellers agree: `consumption`: ('in_place', None) → ('scalar', None)
- **I109.a [cpp]** — both labellers agree: `src[input/contiguous_growable#0].required`: Δ{restartable, finite, sequenced} → Δ{restartable, finite}; `src[input/contiguous_growable#0].required_min`: Δ{finite, sequenced} → Δ{finite}
- **I109.a [rust]**: `src[input/contiguous_growable#0].required`: Δ{restartable, finite, sequenced} → Δ{restartable, finite}; `src[input/contiguous_growable#0].required_min`: Δ{finite, sequenced} → Δ{finite}
- **I109.a [swift]**: `src[input/contiguous_growable#0].required`: Δ{restartable, finite, sequenced} → Δ{restartable, finite}; `src[input/contiguous_growable#0].required_min`: Δ{finite, sequenced} → Δ{finite}
- **I109.a [julia]** — both labellers agree: `src[input/contiguous_growable#0].required`: Δ{restartable, finite, sequenced} → Δ{restartable, finite}; `src[input/contiguous_growable#0].required_min`: Δ{finite, sequenced} → Δ{finite}

changed (record, language) pairs: 78; with labeller comparison on the changed fields: 43; of those agreeing with both labellers: 30

## Version 0 (2026-12-06)

First draft: schema, codebook, conformance corpus, open questions.
